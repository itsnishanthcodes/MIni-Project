from __future__ import annotations

import json
import logging
from typing import Any

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.agents.tooling import AgentStep
from app.core.config import get_settings
from app.core.llm import get_chat_model

logger = logging.getLogger(__name__)


class CriticAgent:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.chain = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are the final arbitration critic in a multi-agent synthetic-data system. Return strict JSON keys: verdict, rationale, confidence."
                    "Ground the rationale in risk signals: weak_columns, ks_pass_rate, correlation.score, anomalies, and outliers.",
                ),
                (
                    "human",
                    "Generator argument: {generator_argument}\n"
                    "Validator argument: {validator_argument}\n"
                    "Validation summary: {validation}\n"
                    "Diagnostic summary: {diagnostic_summary}\n"
                    "DRS score: {drs}\n"
                    "Threshold: {threshold}\n"
                    "If drs < threshold or validation.passed is false, verdict should generally be REJECT unless rationale is very strong.",
                ),
            ]
        ) | get_chat_model() | StrOutputParser()

    def run(
        self,
        validation: dict[str, Any],
        drs: float,
        generator_argument: str,
        validator_argument: str,
    ) -> dict[str, Any]:
        logger.info("CriticAgent: evaluating acceptance decision")
        fallback_verdict = "ACCEPT" if validation.get("passed") and drs >= self.settings.drs_acceptance_threshold else "REJECT"
        weak_columns = validation.get("weak_columns", []) or []
        corr_score = float(((validation.get("correlation", {}) or {}).get("score", 0.0) or 0.0))
        ks_pass_rate = float(validation.get("ks_pass_rate", 0.0) or 0.0)
        anomaly_gap = float(((validation.get("anomalies", {}) or {}).get("anomaly_rate_gap", 0.0) or 0.0))
        outlier_gap = float(((validation.get("outliers", {}) or {}).get("mean_gap", 0.0) or 0.0))
        diagnostic_summary = (
            f"ks_pass_rate={ks_pass_rate:.2f}, corr_score={corr_score:.2f}, "
            f"anomaly_gap={anomaly_gap:.2f}, outlier_gap={outlier_gap:.2f}, "
            f"weak_columns={weak_columns[:8]}"
        )

        fallback = {
            "verdict": fallback_verdict,
            "rationale": (
                f"Rule-based fallback using DRS threshold and validation health. {diagnostic_summary}. "
                f"Decision: {fallback_verdict}."
            ),
            "confidence": 0.6,
        }

        trace: list[AgentStep] = [
            AgentStep(
                agent="critic",
                stage="debate",
                message="Reviewing generator and validator arguments before final verdict.",
                metadata={"drs": drs, "threshold": self.settings.drs_acceptance_threshold},
            )
        ]

        try:
            raw = self.chain.invoke(
                {
                    "generator_argument": generator_argument[:1200],
                    "validator_argument": validator_argument[:1200],
                    "validation": json.dumps(validation)[:4000],
                    "diagnostic_summary": diagnostic_summary,
                    "drs": round(drs, 2),
                    "threshold": self.settings.drs_acceptance_threshold,
                }
            )
            parsed = json.loads(raw)
            verdict = str(parsed.get("verdict", fallback_verdict)).upper()
            if verdict not in {"ACCEPT", "REJECT"}:
                verdict = fallback_verdict

            decision = {
                "verdict": verdict,
                "rationale": parsed.get("rationale", fallback["rationale"]),
                "confidence": float(parsed.get("confidence", fallback["confidence"])),
            }
            trace.append(
                AgentStep(
                    agent="critic",
                    stage="decision",
                    message="Final verdict produced by critic.",
                    metadata={"verdict": decision["verdict"], "confidence": decision["confidence"]},
                )
            )
            return {
                "decision": decision,
                "trace": trace,
                "agent_output": {
                    "role": "critic",
                    "decision": decision["verdict"],
                    "reasoning": decision["rationale"],
                    "confidence": float(decision["confidence"]),
                },
            }
        except Exception:
            trace.append(
                AgentStep(agent="critic", stage="fallback", message="LLM unavailable; using deterministic fallback.")
            )
            return {
                "decision": fallback,
                "trace": trace,
                "agent_output": {
                    "role": "critic",
                    "decision": fallback["verdict"],
                    "reasoning": fallback["rationale"],
                    "confidence": float(fallback["confidence"]),
                },
            }
