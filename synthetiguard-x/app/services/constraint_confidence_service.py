from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.core.llm import get_chat_model


class ConstraintConfidenceService:
    """Generate constraints and assign blended confidence scores."""

    def __init__(self) -> None:
        self._chain = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You propose dataset constraints as JSON array with keys: type, columns, rule, confidence_hint."
                    "Keep only generic constraints; do not use domain-specific assumptions.",
                ),
                (
                    "human",
                    "Schema: {schema}\nSample stats: {stats}\nReturn JSON array only.",
                ),
            ]
        ) | get_chat_model() | StrOutputParser()

    def _stat_constraints(self, real_df: pd.DataFrame) -> list[dict[str, Any]]:
        constraints: list[dict[str, Any]] = []
        for col in real_df.columns:
            series = real_df[col]
            if pd.api.types.is_numeric_dtype(series):
                constraints.append(
                    {
                        "type": "numeric_range",
                        "columns": [col],
                        "rule": {
                            "min": float(pd.to_numeric(series, errors="coerce").min()),
                            "max": float(pd.to_numeric(series, errors="coerce").max()),
                        },
                        "source": "statistical",
                    }
                )
            else:
                values = series.dropna().astype(str).value_counts().head(200).index.tolist()
                constraints.append(
                    {
                        "type": "categorical_allowed",
                        "columns": [col],
                        "rule": {"allowed": values},
                        "source": "statistical",
                    }
                )

        numeric_cols = [c for c in real_df.columns if pd.api.types.is_numeric_dtype(real_df[c])]
        if len(numeric_cols) >= 2:
            corr = real_df[numeric_cols].corr(numeric_only=True).fillna(0.0)
            for i, col_a in enumerate(numeric_cols):
                for col_b in numeric_cols[i + 1 :]:
                    val = float(corr.loc[col_a, col_b])
                    if abs(val) >= 0.6:
                        constraints.append(
                            {
                                "type": "correlated_pair",
                                "columns": [col_a, col_b],
                                "rule": {"corr": val},
                                "source": "statistical",
                            }
                        )
        return constraints

    def _llm_constraints(self, real_df: pd.DataFrame) -> list[dict[str, Any]]:
        stats = {
            col: {
                "dtype": str(real_df[col].dtype),
                "missing": float(real_df[col].isna().mean()),
                "unique": int(real_df[col].nunique(dropna=True)),
            }
            for col in real_df.columns
        }
        schema = {"columns": list(real_df.columns)}

        try:
            raw = self._chain.invoke({"schema": json.dumps(schema), "stats": json.dumps(stats)})
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [item for item in parsed if isinstance(item, dict)]
        except Exception:
            return []
        return []

    def _support_score(self, constraint: dict[str, Any], real_df: pd.DataFrame) -> float:
        ctype = constraint.get("type")
        cols = constraint.get("columns", [])
        rule = constraint.get("rule", {})
        if not cols:
            return 0.0

        try:
            if ctype == "numeric_range" and len(cols) == 1:
                s = pd.to_numeric(real_df[cols[0]], errors="coerce")
                if s.dropna().empty:
                    return 0.0
                lower = float(rule.get("min", s.min()))
                upper = float(rule.get("max", s.max()))
                support = float(((s >= lower) & (s <= upper)).mean())
                return max(0.0, min(1.0, support))

            if ctype == "categorical_allowed" and len(cols) == 1:
                s = real_df[cols[0]].astype(str)
                allowed = set(rule.get("allowed", []))
                if not allowed:
                    return 0.0
                support = float(s.isin(allowed).mean())
                return max(0.0, min(1.0, support))

            if ctype == "correlated_pair" and len(cols) == 2:
                a = pd.to_numeric(real_df[cols[0]], errors="coerce")
                b = pd.to_numeric(real_df[cols[1]], errors="coerce")
                corr = float(pd.concat([a, b], axis=1).corr(numeric_only=True).iloc[0, 1])
                target = float(rule.get("corr", corr))
                return max(0.0, 1.0 - abs(abs(corr) - abs(target)))
        except Exception:
            return 0.0

        return 0.0

    def generate_constraints(self, real_df: pd.DataFrame, historical_success: float = 0.5) -> list[dict[str, Any]]:
        stat_constraints = self._stat_constraints(real_df)
        llm_constraints = self._llm_constraints(real_df)
        all_constraints = stat_constraints + llm_constraints

        scored: list[dict[str, Any]] = []
        for c in all_constraints:
            c_llm = float(c.get("confidence_hint", 0.6 if c.get("source") == "llm" else 0.7))
            c_stat = self._support_score(c, real_df)
            c_hist = float(historical_success)
            confidence = 0.35 * c_llm + 0.45 * c_stat + 0.20 * c_hist

            level = "advisory"
            if confidence >= 0.85:
                level = "hard"
            elif confidence >= 0.65:
                level = "soft"

            scored.append(
                {
                    **c,
                    "confidence": float(round(confidence, 4)),
                    "confidence_components": {
                        "llm": round(c_llm, 4),
                        "statistical": round(c_stat, 4),
                        "historical": round(c_hist, 4),
                    },
                    "enforcement_level": level,
                }
            )

        scored.sort(key=lambda x: float(x.get("confidence", 0.0)), reverse=True)
        return scored
