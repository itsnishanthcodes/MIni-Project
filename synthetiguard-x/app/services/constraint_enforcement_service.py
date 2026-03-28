from __future__ import annotations

from typing import Any

import pandas as pd


class ConstraintEnforcementService:
    """Apply hard/soft constraints to synthetic data."""

    def enforce(self, synthetic_df: pd.DataFrame, constraints: list[dict[str, Any]]) -> tuple[pd.DataFrame, dict[str, Any]]:
        fixed = synthetic_df.copy()
        actions: list[dict[str, Any]] = []

        for c in constraints:
            level = str(c.get("enforcement_level", "advisory"))
            if level == "advisory":
                continue

            ctype = c.get("type")
            cols = c.get("columns", [])
            rule = c.get("rule", {})

            try:
                if ctype == "numeric_range" and len(cols) == 1 and cols[0] in fixed.columns:
                    col = cols[0]
                    lower = float(rule.get("min")) if rule.get("min") is not None else None
                    upper = float(rule.get("max")) if rule.get("max") is not None else None
                    before = fixed[col].copy()
                    if lower is not None:
                        fixed[col] = pd.to_numeric(fixed[col], errors="coerce").clip(lower=lower)
                    if upper is not None:
                        fixed[col] = pd.to_numeric(fixed[col], errors="coerce").clip(upper=upper)
                    changed = int((before.astype(str) != fixed[col].astype(str)).sum())
                    actions.append({"constraint": ctype, "column": col, "changed": changed, "level": level})

                elif ctype == "categorical_allowed" and len(cols) == 1 and cols[0] in fixed.columns:
                    col = cols[0]
                    allowed = set(str(v) for v in rule.get("allowed", []))
                    if allowed:
                        mask = ~fixed[col].astype(str).isin(allowed)
                        changed = int(mask.sum())
                        if changed:
                            fallback = next(iter(allowed))
                            fixed.loc[mask, col] = fallback
                        actions.append({"constraint": ctype, "column": col, "changed": changed, "level": level})
            except Exception:
                actions.append({"constraint": ctype, "columns": cols, "changed": 0, "level": level, "status": "error"})

        total_changed = int(sum(int(a.get("changed", 0)) for a in actions))
        return fixed, {"actions": actions, "changed_cells": total_changed}
