from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

import pandas as pd


@dataclass
class ComputeBudget:
    profile: dict[str, Any]
    epochs: int
    batch_size: int
    max_train_rows: int
    validation_depth: str
    cache_key: str


class ComputeBudgetService:
    """Adaptive compute budgeting based on dataset complexity."""

    def profile_dataset(self, df: pd.DataFrame) -> dict[str, Any]:
        n_rows = int(len(df))
        n_cols = int(len(df.columns))
        numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        categorical_cols = [c for c in df.columns if c not in numeric_cols]
        missing_ratio = float(df.isna().mean().mean()) if n_rows > 0 else 0.0

        complexity = "small"
        if n_rows > 100000 or n_cols > 40:
            complexity = "large"
        elif n_rows > 20000 or n_cols > 20:
            complexity = "medium"

        return {
            "rows": n_rows,
            "columns": n_cols,
            "numeric_columns": len(numeric_cols),
            "categorical_columns": len(categorical_cols),
            "missing_ratio": missing_ratio,
            "complexity": complexity,
        }

    def build_budget(self, profile: dict[str, Any]) -> ComputeBudget:
        rows = int(profile.get("rows", 0))
        complexity = str(profile.get("complexity", "small"))

        if complexity == "large":
            epochs = 60
            batch_size = 512
            max_train_rows = 15000
            validation_depth = "standard"
        elif complexity == "medium":
            epochs = 90
            batch_size = 500
            max_train_rows = 25000
            validation_depth = "deep"
        else:
            epochs = 120
            batch_size = 256 if rows < 5000 else 400
            max_train_rows = max(5000, rows)
            validation_depth = "deep"

        payload = {
            "profile": profile,
            "epochs": epochs,
            "batch_size": batch_size,
            "max_train_rows": max_train_rows,
            "validation_depth": validation_depth,
        }
        cache_key = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

        return ComputeBudget(
            profile=profile,
            epochs=epochs,
            batch_size=batch_size,
            max_train_rows=max_train_rows,
            validation_depth=validation_depth,
            cache_key=cache_key,
        )
