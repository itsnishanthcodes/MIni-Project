from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np
import pandas as pd


class HybridGenerationService:
    """Refine generated data using correlated-feature-group strategy."""

    def __init__(self, corr_threshold: float = 0.35) -> None:
        self.corr_threshold = corr_threshold

    def _correlated_groups(self, real_df: pd.DataFrame) -> list[list[str]]:
        numeric_cols = [c for c in real_df.columns if pd.api.types.is_numeric_dtype(real_df[c])]
        if len(numeric_cols) < 2:
            return [[c] for c in real_df.columns]

        corr = real_df[numeric_cols].corr(numeric_only=True).fillna(0.0)
        edges: dict[str, set[str]] = defaultdict(set)
        for i, a in enumerate(numeric_cols):
            for b in numeric_cols[i + 1 :]:
                if abs(float(corr.loc[a, b])) >= self.corr_threshold:
                    edges[a].add(b)
                    edges[b].add(a)

        groups: list[list[str]] = []
        seen: set[str] = set()
        for c in numeric_cols:
            if c in seen:
                continue
            stack = [c]
            comp: list[str] = []
            while stack:
                n = stack.pop()
                if n in seen:
                    continue
                seen.add(n)
                comp.append(n)
                stack.extend(edges.get(n, set()) - seen)
            groups.append(sorted(comp))

        used = {c for g in groups for c in g}
        for c in real_df.columns:
            if c not in used:
                groups.append([c])
        return groups

    def _stat_sample_column(self, real_col: pd.Series, n: int) -> pd.Series:
        sampled = real_col.sample(n=n, replace=True, random_state=42).reset_index(drop=True)
        if pd.api.types.is_numeric_dtype(real_col):
            std = float(pd.to_numeric(real_col, errors="coerce").std() or 0.0)
            if std > 0:
                noise = np.random.default_rng(42).normal(0.0, std * 0.01, size=n)
                sampled = pd.to_numeric(sampled, errors="coerce").fillna(real_col.median()) + noise
        return sampled

    def refine(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
        refined = synthetic_df.copy()
        groups = self._correlated_groups(real_df)
        decisions: list[dict[str, Any]] = []

        corr = real_df.select_dtypes(include=["number"]).corr(numeric_only=True).fillna(0.0)

        for group in groups:
            if len(group) > 1 and all(col in corr.columns for col in group):
                vals = []
                for i, a in enumerate(group):
                    for b in group[i + 1 :]:
                        vals.append(abs(float(corr.loc[a, b])))
                avg_corr = float(np.mean(vals or [0.0]))
            else:
                avg_corr = 0.0

            strategy = "ctgan_group" if avg_corr >= self.corr_threshold else "statistical_group"
            if strategy == "statistical_group":
                for col in group:
                    if col in real_df.columns and col in refined.columns:
                        refined[col] = self._stat_sample_column(real_df[col], len(refined))

            decisions.append(
                {
                    "group": group,
                    "avg_abs_corr": round(avg_corr, 4),
                    "strategy": strategy,
                }
            )

        return refined, {"groups": decisions, "corr_threshold": self.corr_threshold}
