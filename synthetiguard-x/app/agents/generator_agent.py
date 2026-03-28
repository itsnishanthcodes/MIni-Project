from __future__ import annotations

import logging
from typing import Any

import pandas as pd

from app.agents.tooling import AgentStep, AgentToolbox
from app.services.ctgan_service import CTGANService

logger = logging.getLogger(__name__)


class GeneratorAgent:
    def __init__(self) -> None:
        self.service = CTGANService()
        self.tools = AgentToolbox()
        self.tools.register("generate_with_optional_training", self._tool_generate)

    def _tool_generate(self, dataset_name: str, real_df: pd.DataFrame, target_rows: int, retrain: bool) -> dict[str, Any]:
        training, synthetic_df = self.service.generate_with_optional_training(
            real_df=real_df,
            dataset_name=dataset_name,
            rows=target_rows,
            retrain=retrain,
        )
        return {
            "training": training,
            "synthetic_df": synthetic_df,
            "generated_rows": int(len(synthetic_df)),
        }

    def run(self, dataset_name: str, real_df: pd.DataFrame, target_rows: int, retrain: bool = False) -> dict[str, Any]:
        logger.info("GeneratorAgent: generating synthetic data | dataset=%s", dataset_name)
        traces: list[AgentStep] = [
            AgentStep(
                agent="generator",
                stage="plan",
                message="Preparing generation strategy with model-cache and optional retraining.",
                metadata={"tools": self.tools.names, "retrain": retrain},
            )
        ]

        tool_trace = self.tools.call(
            "generate_with_optional_training",
            dataset_name=dataset_name,
            real_df=real_df,
            target_rows=target_rows,
            retrain=retrain,
        )
        synthetic_df = tool_trace.output.pop("synthetic_df")

        traces.append(
            AgentStep(
                agent="generator",
                stage="tool_call",
                message="Executed generation tool.",
                metadata={"tool": tool_trace.tool, "output": {k: v for k, v in tool_trace.output.items() if k != "training"}},
            )
        )
        
        return {
            "training": tool_trace.output["training"],
            "synthetic_df": synthetic_df,
            "trace": traces,
            "agent_output": {
                "role": "generator",
                "decision": "GENERATED",
                "reasoning": "Synthetic rows were produced with CTGAN using cached or retrained model.",
                "confidence": 0.85,
            },
        }
