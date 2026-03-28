from __future__ import annotations

import logging

import pandas as pd

from app.agents.tooling import AgentStep, AgentToolbox
from app.services.validation_service import ValidationService

logger = logging.getLogger(__name__)


class ValidatorAgent:
    def __init__(self) -> None:
        self.service = ValidationService()
        self.tools = AgentToolbox()
        self.tools.register("validate_distribution", self._tool_validate)

    def _tool_validate(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame) -> dict[str, object]:
        return self.service.validate(real_df=real_df, synthetic_df=synthetic_df)

    def run(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame, memory_cases: list[dict[str, object]] | None = None) -> dict[str, object]:
        logger.info("ValidatorAgent: statistical validation started")
        traces: list[AgentStep] = [
            AgentStep(
                agent="validator",
                stage="plan",
                message="Running KS, correlation, quality, constraints, and utility checks.",
                metadata={"tools": self.tools.names, "memory_cases": len(memory_cases or [])},
            )
        ]

        tool_trace = self.tools.call("validate_distribution", real_df=real_df, synthetic_df=synthetic_df)
        validation = tool_trace.output

        if memory_cases:
            frequent_weak = []
            for case in memory_cases:
                weak_cols = case.get("payload", {}).get("validation", {}).get("weak_columns", [])
                frequent_weak.extend(weak_cols)
            validation["memory_risk_columns"] = sorted(set(frequent_weak))

        traces.append(
            AgentStep(
                agent="validator",
                stage="tool_call",
                message="Validation tool execution completed.",
                metadata={"tool": tool_trace.tool, "passed": validation.get("passed", False)},
            )
        )

        return {
            "validation": validation,
            "trace": traces,
            "agent_output": {
                "role": "validator",
                "decision": "PASS" if bool(validation.get("passed", False)) else "FAIL",
                "reasoning": "Validation completed across KS, correlation, constraints, and utility metrics.",
                "confidence": 0.9,
            },
        }
