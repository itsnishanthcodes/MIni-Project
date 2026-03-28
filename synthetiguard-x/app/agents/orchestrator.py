from __future__ import annotations

import logging
from typing import Any

import pandas as pd
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.agents.critic_agent import CriticAgent
from app.agents.explainer_agent import ExplainerAgent
from app.agents.generator_agent import GeneratorAgent
from app.agents.tooling import AgentStep
from app.agents.validator_agent import ValidatorAgent
from app.core.llm import get_chat_model
from app.services.schema_graph_service import SchemaGraphService

logger = logging.getLogger(__name__)


class OrchestratorAgent:
    """Coordinates the full multi-agent synthetic data lifecycle with debate rounds."""

    def __init__(self) -> None:
        self.schema_service = SchemaGraphService()
        self.generator_agent = GeneratorAgent()
        self.validator_agent = ValidatorAgent()
        self.critic_agent = CriticAgent()
        self.explainer_agent = ExplainerAgent()

        self.generator_debate_chain = ChatPromptTemplate.from_messages(
            [
                ("system", "You are Generator Agent defending synthetic data quality."),
                (
                    "human",
                    "Training summary: {training}. Validation summary: {validation}. Provide one concise defense statement.",
                ),
            ]
        ) | get_chat_model() | StrOutputParser()

        self.validator_debate_chain = ChatPromptTemplate.from_messages(
            [
                ("system", "You are Validator Agent identifying synthetic data risk."),
                (
                    "human",
                    "Validation summary: {validation}. Provide one concise risk statement focusing on weak columns and constraints.",
                ),
            ]
        ) | get_chat_model() | StrOutputParser()

    def run(
        self,
        dataset_name: str,
        real_df: pd.DataFrame,
        target_rows: int,
        retrain: bool = False,
        memory_cases: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        trace: list[AgentStep] = []

        trace.append(
            AgentStep(agent="schema", stage="analysis", message="Inferring schema and relation graph.")
        )
        schema = self.schema_service.infer_schema(real_df)
        graph = self.schema_service.build_graph_from_df(real_df)
        schema_insights = self.schema_service.graph_insights(graph)

        generation_output = self.generator_agent.run(
            dataset_name=dataset_name,
            real_df=real_df,
            target_rows=target_rows,
            retrain=retrain,
        )
        trace.extend(generation_output["trace"])
        synthetic_df = generation_output["synthetic_df"]

        validation_output = self.validator_agent.run(
            real_df=real_df,
            synthetic_df=synthetic_df,
            memory_cases=memory_cases or [],
        )
        trace.extend(validation_output["trace"])
        validation = validation_output["validation"]

        return {
            "schema": schema,
            "graph": self.schema_service.serialize_graph(graph),
            "schema_insights": schema_insights,
            "generation": generation_output["training"],
            "synthetic_df": synthetic_df,
            "validation": validation,
            "reasoning_trace": trace,
            "agent_logs": [generation_output["agent_output"], validation_output["agent_output"]],
        }

    def run_debate_and_critic(self, generation: dict[str, Any], validation: dict[str, Any], drs_score: float) -> dict[str, Any]:
        generator_argument = "Generation successful with stable training."
        validator_argument = "Validation found no critical risk."

        try:
            generator_argument = self.generator_debate_chain.invoke(
                {"training": str(generation)[:2500], "validation": str(validation)[:2500]}
            )
        except Exception:
            pass

        try:
            validator_argument = self.validator_debate_chain.invoke({"validation": str(validation)[:3000]})
        except Exception:
            pass

        critic_output = self.critic_agent.run(
            validation=validation,
            drs=drs_score,
            generator_argument=generator_argument,
            validator_argument=validator_argument,
        )

        debate_trace = [
            AgentStep(agent="generator", stage="debate", message=generator_argument),
            AgentStep(agent="validator", stage="debate", message=validator_argument),
        ]

        return {
            "critic": critic_output["decision"],
            "trace": debate_trace + critic_output["trace"],
            "agent_log": critic_output["agent_output"],
            "debate": {
                "generator_argument": generator_argument,
                "validator_argument": validator_argument,
            },
        }

    def run_explainer(
        self,
        synthetic_df: pd.DataFrame,
        real_df: pd.DataFrame | None = None,
        validation: dict[str, Any] | None = None,
        critic: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.explainer_agent.run(
            synthetic_df=synthetic_df,
            real_df=real_df,
            validation=validation,
            critic=critic,
        )

    def explain_row(self, synthetic_df: pd.DataFrame, row_id: int) -> dict[str, Any]:
        return self.explainer_agent.explain_row(synthetic_df=synthetic_df, row_id=row_id)
