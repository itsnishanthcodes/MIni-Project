"""
IMPROVED CTGANService with realism focus and intelligent type handling.

Key improvements:
1. Relaxed correlation thresholds (0.85 instead of 0.92) to reduce overfitting
2. Intelligent type conversions (age → integer, bounded)
3. Calibration with controlled noise injection
4. Less strict monotonic constraint enforcement
5. Natural imperfection preservation
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sdv.metadata import SingleTableMetadata
from sdv.single_table import CTGANSynthesizer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

from app.core.config import get_settings


class ImprovedCTGANService:
    """CTGAN service focused on realistic data generation with reduced overfitting."""

    def __init__(self) -> None:
        settings = get_settings()
        self.settings = settings
        self.model_dir = settings.model_dir_obj
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.feedback_samples_path = Path(settings.feedback_samples_path)
        self.feedback_samples_path.parent.mkdir(parents=True, exist_ok=True)
        self._model_cache: dict[str, CTGANSynthesizer] = {}

    def _model_path(self, dataset_name: str) -> Path:
        return self.model_dir / f"{dataset_name}.ctgan.pkl"

    def _metadata_path(self, dataset_name: str) -> Path:
        return self.model_dir / f"{dataset_name}.metadata.json"

    def _rules_path(self, dataset_name: str) -> Path:
        return self.model_dir / f"{dataset_name}.rules.json"

    def _infer_column_type(self, col_name: str, series: pd.Series) -> str | None:
        """
        Intelligently infer if column should be converted to integer.
        
        Heuristics:
        - Column name contains 'age', 'count', 'quantity', 'id', etc. → integer
        - All values are effectively integers (e.g., 25.0, 26.0) → integer
        - Value range is small (< 200) and appears age-like → integer
        """
        col_lower = str(col_name).lower()
        
        # Name-based heuristics
        age_keywords = ["age", "count", "quantity", "num_", "number_", "years", "duration", "frequency"]
        if any(keyword in col_lower for keyword in age_keywords):
            return "integer"
        
        # If not numeric, skip
        if not pd.api.types.is_numeric_dtype(series):
            return None
        
        # Check if all non-null values are effectively integers
        numeric_series = pd.to_numeric(series, errors="coerce").dropna()
        if len(numeric_series) < 5:
            return None
        
        # Are they all integers?
        all_ints = np.allclose(numeric_series, numeric_series.astype(int), atol=1e-9)
        if all_ints:
            # Check if value range suggests age (0-150) or count (0-1000)
            val_min = float(numeric_series.min())
            val_max = float(numeric_series.max())
            val_range = val_max - val_min
            
            if val_min >= 0 and (val_range < 200 or "age" in col_lower or "count" in col_lower):
                return "integer"
        
        return None

    def _apply_type_conversions(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Apply intelligent type conversions to make data more realistic.
        
        E.g., age 25.7 → 25 (bounded 0-120)
        """
        converted = df.copy()
        
        for col in converted.columns:
            target_type = self._infer_column_type(col, df[col])
            
            if target_type == "integer":
                # Convert to integer with bounds
                numeric_col = pd.to_numeric(converted[col], errors="coerce")
                
                # Infer reasonable bounds
                orig_min = float(df[col].min())
                orig_max = float(df[col].max())
                
                # Special bounds for age-like columns
                if "age" in col.lower():
                    lower_bound = max(0, orig_min - 5)
                    upper_bound = min(120, orig_max + 5)
                elif "count" in col.lower() or "quantity" in col.lower():
                    lower_bound = max(0, orig_min - 1)
                    upper_bound = orig_max + 2
                else:
                    lower_bound = orig_min - 1
                    upper_bound = orig_max + 1
                
                # Round and bound
                converted[col] = np.clip(
                    np.round(numeric_col),
                    lower_bound,
                    upper_bound
                )
        
        return converted

    def _detect_derived_columns(self, df: pd.DataFrame) -> list[dict[str, Any]]:
        """
        Detect product relationships with RELAXED THRESHOLD (0.85 instead of 0.92).
        
        This reduces false positives and avoids over-constraining synthetic data.
        """
        numeric_cols = [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])]
        if len(numeric_cols) < 3:
            return []

        rules: list[dict[str, Any]] = []
        seen_targets: set[str] = set()
        
        for target in numeric_cols:
            if target in seen_targets:
                continue

            y = pd.to_numeric(df[target], errors="coerce")
            if y.isna().mean() > 0.2:
                continue

            found = False
            for i, col_a in enumerate(numeric_cols):
                if col_a == target:
                    continue
                for col_b in numeric_cols[i + 1 :]:
                    if col_b == target:
                        continue

                    a = pd.to_numeric(df[col_a], errors="coerce")
                    b = pd.to_numeric(df[col_b], errors="coerce")
                    product = a * b
                    joined = pd.DataFrame({"target": y, "product": product}).dropna()
                    if len(joined) < 40:
                        continue

                    denom = float(np.var(joined["target"]))
                    if denom <= 1e-9:
                        continue

                    num = float(np.var(joined["target"] - joined["product"]))
                    score = max(0.0, 1.0 - (num / denom))
                    
                    # RELAXED: 0.85 instead of 0.92 to avoid overfitting
                    if score >= 0.85:
                        rules.append(
                            {
                                "type": "product",
                                "target": target,
                                "a": col_a,
                                "b": col_b,
                                "score": round(score, 4),
                            }
                        )
                        seen_targets.add(target)
                        found = True
                        break
                if found:
                    break

        return rules

    def _detect_monotonic_pairs(self, df: pd.DataFrame) -> list[dict[str, Any]]:
        """
        Detect monotonic pairs with RELAXED THRESHOLD (0.80 instead of 0.85).
        
        Avoids enforcing overly-strict relationships.
        """
        numeric_cols = [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])]
        pairs: list[dict[str, Any]] = []
        
        for i, a in enumerate(numeric_cols):
            for b in numeric_cols[i + 1 :]:
                corr = float(df[[a, b]].corr(method="spearman", numeric_only=True).iloc[0, 1])
                # RELAXED: 0.80 instead of 0.85
                if abs(corr) >= 0.80:
                    pairs.append({
                        "a": a,
                        "b": b,
                        "direction": 1 if corr >= 0 else -1,
                        "strength": round(abs(corr), 4)
                    })
        
        return pairs

    def _load_rules(self, dataset_name: str) -> dict[str, Any]:
        path = self._rules_path(dataset_name)
        if not path.exists():
            return {"derived": [], "monotonic": []}
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {"derived": [], "monotonic": []}

    def _apply_derived_constraints(self, synthetic_df: pd.DataFrame, real_df: pd.DataFrame, rules: dict[str, Any]) -> pd.DataFrame:
        """Apply product constraints loosely to preserve natural variation."""
        calibrated = synthetic_df.copy()
        
        for rule in rules.get("derived", []):
            if rule.get("type") != "product":
                continue
            target = rule.get("target")
            col_a = rule.get("a")
            col_b = rule.get("b")
            if not target or not col_a or not col_b:
                continue
            if target not in calibrated.columns or col_a not in calibrated.columns or col_b not in calibrated.columns:
                continue

            a = pd.to_numeric(calibrated[col_a], errors="coerce")
            b = pd.to_numeric(calibrated[col_b], errors="coerce")
            derived = a * b

            lower = float(pd.to_numeric(real_df[target], errors="coerce").min())
            upper = float(pd.to_numeric(real_df[target], errors="coerce").max())
            
            # Allow slight overshoot (±10%) for natural variation
            margin = (upper - lower) * 0.1
            lower_with_margin = lower - margin
            upper_with_margin = upper + margin
            
            calibrated[target] = np.clip(derived, lower_with_margin, upper_with_margin)

        return calibrated

    def _apply_monotonic_constraints(self, synthetic_df: pd.DataFrame, rules: dict[str, Any]) -> pd.DataFrame:
        """
        Apply monotonic constraints LOOSELY to preserve natural variation.
        
        Only reorder extreme values, leave middle values as-is.
        """
        calibrated = synthetic_df.copy()
        
        for pair in rules.get("monotonic", []):
            col_a = pair.get("a")
            col_b = pair.get("b")
            direction = int(pair.get("direction", 1))
            if not col_a or not col_b:
                continue
            if col_a not in calibrated.columns or col_b not in calibrated.columns:
                continue

            a = pd.to_numeric(calibrated[col_a], errors="coerce")
            b = pd.to_numeric(calibrated[col_b], errors="coerce")
            if a.isna().all() or b.isna().all():
                continue

            # RELAXED: Only reorder the top/bottom 30% of values
            order = np.argsort(a.fillna(a.median()).to_numpy())
            sorted_b = np.sort(b.fillna(b.median()).to_numpy())
            if direction < 0:
                sorted_b = sorted_b[::-1]

            # Apply reordering only to extreme values (top/bottom 15%)
            threshold = int(len(order) * 0.15)
            adjusted = b.to_numpy(copy=True, dtype=float)
            if threshold > 0:
                # Extreme low values
                adjusted[order[:threshold]] = sorted_b[:threshold]
                # Extreme high values
                adjusted[order[-threshold:]] = sorted_b[-threshold:]
            
            calibrated[col_b] = adjusted

        return calibrated

    def _is_mode_collapsed(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame) -> bool:
        """Detect mode collapse (variance too low)."""
        common_cols = [c for c in real_df.columns if c in synthetic_df.columns]
        if not common_cols:
            return True

        flags = 0
        checks = 0

        for col in common_cols:
            checks += 1
            if pd.api.types.is_numeric_dtype(real_df[col]):
                real_std = float(pd.to_numeric(real_df[col], errors="coerce").std() or 0.0)
                syn_std = float(pd.to_numeric(synthetic_df[col], errors="coerce").std() or 0.0)
                if real_std > 0 and syn_std < 0.15 * real_std:
                    flags += 1
            else:
                real_ratio = float(real_df[col].astype(str).nunique()) / max(len(real_df), 1)
                syn_ratio = float(synthetic_df[col].astype(str).nunique()) / max(len(synthetic_df), 1)
                if real_ratio > 0.05 and syn_ratio < 0.02:
                    flags += 1

        return checks > 0 and (flags / checks) >= 0.35

    def _detect_metadata(self, df: pd.DataFrame) -> SingleTableMetadata:
        metadata = SingleTableMetadata()
        metadata.detect_from_dataframe(data=df)
        return metadata

    def train(self, df: pd.DataFrame, dataset_name: str) -> dict[str, Any]:
        if df.empty:
            raise ValueError("Cannot train CTGAN on an empty dataframe.")

        train_df = df
        max_train_rows = max(1000, int(self.settings.ctgan_max_train_rows))
        if len(df) > max_train_rows:
            train_df = df.sample(
                n=max_train_rows,
                random_state=int(self.settings.ctgan_sampling_random_state),
            )

        metadata = self._detect_metadata(train_df)
        derived_rules = self._detect_derived_columns(df)
        monotonic_rules = self._detect_monotonic_pairs(df)
        rules = {"derived": derived_rules, "monotonic": monotonic_rules}

        synthesizer = CTGANSynthesizer(
            metadata=metadata,
            enforce_rounding=False,
            enforce_min_max_values=True,
            epochs=int(self.settings.ctgan_epochs),
            batch_size=int(self.settings.ctgan_batch_size),
            verbose=False,
        )
        synthesizer.fit(train_df)

        model_path = self._model_path(dataset_name)
        synthesizer.save(filepath=str(model_path))
        self._metadata_path(dataset_name).write_text(
            json.dumps(metadata.to_dict(), indent=2), encoding="utf-8"
        )
        self._rules_path(dataset_name).write_text(json.dumps(rules, indent=2), encoding="utf-8")

        return {
            "dataset_name": dataset_name,
            "rows_trained": len(train_df),
            "columns": list(df.columns),
            "model_path": str(model_path),
            "derived_columns": [rule["target"] for rule in derived_rules],
            "monotonic_pairs": len(monotonic_rules),
        }

    def load(self, dataset_name: str) -> CTGANSynthesizer:
        if dataset_name in self._model_cache:
            return self._model_cache[dataset_name]

        model_path = self._model_path(dataset_name)
        if not model_path.exists():
            raise FileNotFoundError(
                f"CTGAN model not found for dataset '{dataset_name}'."
            )
        model = CTGANSynthesizer.load(filepath=str(model_path))
        self._model_cache[dataset_name] = model
        return model

    def generate(self, dataset_name: str, rows: int) -> pd.DataFrame:
        if rows < 1:
            raise ValueError("Target rows must be greater than zero.")
        synthesizer = self.load(dataset_name)
        synthetic_df = synthesizer.sample(num_rows=rows)
        return synthetic_df

    def _calibrate_numeric_relationships(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame) -> pd.DataFrame:
        """
        Calibrate relationships with CONTROLLED NOISE INJECTION.
        
        Changes:
        - Relaxed r² threshold: 0.80 instead of 0.92 (reduce overfitting)
        - Increased noise: Add noise equal to residual std (vs. exact prediction)
        - Preserve natural imperfection
        """
        calibrated = synthetic_df.copy()
        numeric_cols = [
            col
            for col in real_df.columns
            if col in calibrated.columns and pd.api.types.is_numeric_dtype(real_df[col])
        ]
        if len(numeric_cols) < 3:
            return calibrated

        for target in numeric_cols:
            predictors = [col for col in numeric_cols if col != target]
            if not predictors:
                continue

            train_df = real_df[predictors + [target]].dropna()
            if len(train_df) < 50:
                continue

            model = LinearRegression()
            model.fit(train_df[predictors], train_df[target])
            pred_train = model.predict(train_df[predictors])
            r2 = float(r2_score(train_df[target], pred_train))
            
            # RELAXED: 0.80 instead of 0.92 to reduce overfitting
            if r2 < 0.80:
                continue

            syn_predictors = calibrated[predictors].copy()
            for col in predictors:
                syn_predictors[col] = pd.to_numeric(syn_predictors[col], errors="coerce")
                fill = float(pd.to_numeric(real_df[col], errors="coerce").median())
                syn_predictors[col] = syn_predictors[col].fillna(fill)

            pred = model.predict(syn_predictors[predictors])
            residuals = train_df[target] - model.predict(train_df[predictors])
            residual_std = float(np.std(residuals))
            
            # NEW: Add controlled noise (not just residual noise, but explicit noise)
            # Noise magnitude = residual_std (natural variation observed in training data)
            noise = np.random.normal(0.0, residual_std * 1.2, size=len(pred)) if residual_std > 0 else 0.0
            adjusted = pred + noise

            lower = float(pd.to_numeric(real_df[target], errors="coerce").min())
            upper = float(pd.to_numeric(real_df[target], errors="coerce").max())
            
            # Allow slight overshoot for natural variation
            margin = (upper - lower) * 0.05
            calibrated[target] = np.clip(adjusted, lower - margin, upper + margin)

        return calibrated

    def train_and_generate(
        self, real_df: pd.DataFrame, dataset_name: str, rows: int
    ) -> tuple[dict[str, Any], pd.DataFrame]:
        training_summary = self.train(real_df, dataset_name)
        self._model_cache.pop(dataset_name, None)
        synthetic_df = self.generate(dataset_name, rows)
        return training_summary, synthetic_df

    def model_exists(self, dataset_name: str) -> bool:
        return self._model_path(dataset_name).exists()

    def generate_with_optional_training(
        self, real_df: pd.DataFrame, dataset_name: str, rows: int, retrain: bool = False
    ) -> tuple[dict[str, Any], pd.DataFrame]:
        """Generate synthetic data with optional retraining and realistic calibration."""
        rules = self._load_rules(dataset_name)

        if retrain or not self.model_exists(dataset_name):
            training, synthetic_df = self.train_and_generate(real_df=real_df, dataset_name=dataset_name, rows=rows)
            rules = self._load_rules(dataset_name)
            
            # Apply improvements
            calibrated = self._calibrate_numeric_relationships(real_df=real_df, synthetic_df=synthetic_df)
            calibrated = self._apply_derived_constraints(calibrated, real_df=real_df, rules=rules)
            calibrated = self._apply_monotonic_constraints(calibrated, rules=rules)
            calibrated = self._apply_type_conversions(calibrated)  # NEW: Type conversions
            
            return training, calibrated

        synthetic_df = self.generate(dataset_name=dataset_name, rows=rows)
        calibrated = self._calibrate_numeric_relationships(real_df=real_df, synthetic_df=synthetic_df)
        calibrated = self._apply_derived_constraints(calibrated, real_df=real_df, rules=rules)
        calibrated = self._apply_monotonic_constraints(calibrated, rules=rules)
        calibrated = self._apply_type_conversions(calibrated)  # NEW: Type conversions
        
        mode_collapse = self._is_mode_collapsed(real_df=real_df, synthetic_df=calibrated)
        if mode_collapse:
            training, synthetic_df_retry = self.train_and_generate(real_df=real_df, dataset_name=dataset_name, rows=rows)
            rules = self._load_rules(dataset_name)
            calibrated_retry = self._calibrate_numeric_relationships(real_df=real_df, synthetic_df=synthetic_df_retry)
            calibrated_retry = self._apply_derived_constraints(calibrated_retry, real_df=real_df, rules=rules)
            calibrated_retry = self._apply_monotonic_constraints(calibrated_retry, rules=rules)
            calibrated_retry = self._apply_type_conversions(calibrated_retry)  # NEW: Type conversions
            
            return {
                **training,
                "retrain_reason": "mode_collapse_guard",
            }, calibrated_retry

        return {
            "dataset_name": dataset_name,
            "rows_trained": len(real_df),
            "columns": list(real_df.columns),
            "model_path": str(self._model_path(dataset_name)),
            "cache_used": True,
            "mode_collapse_guard": False,
        }, calibrated

    def add_feedback_samples(self, dataset_name: str, failed_df: pd.DataFrame) -> None:
        """Store failed samples for future learning."""
        if failed_df.empty:
            return
