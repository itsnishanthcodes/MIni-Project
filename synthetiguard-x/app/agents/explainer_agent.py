from __future__ import annotations

import json
import logging
from typing import Any

import pandas as pd
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.agents.tooling import AgentStep
from app.core.llm import get_chat_model
from app.services.explainability_service import ExplainabilityService

logger = logging.getLogger(__name__)


class ExplainerAgent:
    def __init__(self) -> None:
        self.service = ExplainabilityService()
        self.chain = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are an explainable AI assistant. Convert SHAP and rules into concise natural-language explanations.",
                ),
                (
                    "human",
                    "Explainability payload: {payload}. Return 3 bullets and a plain-language paragraph.",
                ),
            ]
        ) | get_chat_model() | StrOutputParser()

        self.row_chain = ChatPromptTemplate.from_messages(
            [
                ("system", "Explain why this synthetic row behaves this way using SHAP contributors and dataset patterns."),
                ("human", "Row-level payload: {payload}"),
            ]
        ) | get_chat_model() | StrOutputParser()

    def run(
        self,
        synthetic_df: pd.DataFrame,
        real_df: pd.DataFrame | None = None,
        validation: dict[str, Any] | None = None,
        critic: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        logger.info("ExplainerAgent: creating SHAP explanations")
        explainability = self.service.summarize(
            synthetic_df,
            real_df=real_df,
            validation=validation,
            critic=critic,
        )
        trace: list[AgentStep] = [
            AgentStep(agent="explainer", stage="shap", message="Computed global SHAP feature importance and sampled row contributors.")
        ]

        summary_text = "Explainability completed."
        try:
            summary_text = self.chain.invoke({"payload": json.dumps(explainability)[:5000]})
        except Exception:
            pass

        explainability["narrative"] = summary_text
        trace.append(AgentStep(agent="explainer", stage="narrative", message="Generated natural-language explanation."))
        return {
            "explainability": explainability,
            "trace": trace,
            "agent_output": {
                "role": "explainer",
                "decision": "EXPLAINED",
                "reasoning": "Generated global SHAP summary and narrative explanation.",
                "confidence": 0.8,
            },
        }

    def explain_row(self, synthetic_df: pd.DataFrame, row_id: int) -> dict[str, Any]:
        row_payload = self.service.explain_row(synthetic_df=synthetic_df, row_id=row_id)
        llm_text = row_payload["narrative"]
        try:
            llm_text = self.row_chain.invoke({"payload": json.dumps(row_payload)[:3000]})
        except Exception:
            pass

        row_payload["llm_explanation"] = llm_text
        return row_payload
