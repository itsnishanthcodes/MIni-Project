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


class CTGANService:
    """Training and generation service backed by SDV CTGAN."""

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

    def _detect_derived_columns(self, df: pd.DataFrame) -> list[dict[str, Any]]:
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
                    if score >= 0.92:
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
        numeric_cols = [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])]
        pairs: list[dict[str, Any]] = []
        for i, a in enumerate(numeric_cols):
            for b in numeric_cols[i + 1 :]:
                corr = float(df[[a, b]].corr(method="spearman", numeric_only=True).iloc[0, 1])
                if abs(corr) >= 0.85:
                    pairs.append({"a": a, "b": b, "direction": 1 if corr >= 0 else -1, "strength": round(abs(corr), 4)})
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
            calibrated[target] = np.clip(derived, lower, upper)

        return calibrated

    def _apply_monotonic_constraints(self, synthetic_df: pd.DataFrame, rules: dict[str, Any]) -> pd.DataFrame:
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

            order = np.argsort(a.fillna(a.median()).to_numpy())
            sorted_b = np.sort(b.fillna(b.median()).to_numpy())
            if direction < 0:
                sorted_b = sorted_b[::-1]

            adjusted = b.to_numpy(copy=True)
            adjusted[order] = sorted_b
            calibrated[col_b] = adjusted

        return calibrated

    def _is_mode_collapsed(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame) -> bool:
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

        metadata = self._detect_metadata(df)
        derived_rules = self._detect_derived_columns(df)
        monotonic_rules = self._detect_monotonic_pairs(df)
        rules = {"derived": derived_rules, "monotonic": monotonic_rules}

        synthesizer = CTGANSynthesizer(
            metadata=metadata,
            enforce_rounding=False,
            enforce_min_max_values=True,
            epochs=500,
            batch_size=500,
            verbose=False,
        )
        synthesizer.fit(df)

        model_path = self._model_path(dataset_name)
        synthesizer.save(filepath=str(model_path))
        self._metadata_path(dataset_name).write_text(
            json.dumps(metadata.to_dict(), indent=2), encoding="utf-8"
        )
        self._rules_path(dataset_name).write_text(json.dumps(rules, indent=2), encoding="utf-8")

        return {
            "dataset_name": dataset_name,
            "rows_trained": len(df),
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
            if r2 < 0.92:
                continue

            syn_predictors = calibrated[predictors].copy()
            for col in predictors:
                syn_predictors[col] = pd.to_numeric(syn_predictors[col], errors="coerce")
                fill = float(pd.to_numeric(real_df[col], errors="coerce").median())
                syn_predictors[col] = syn_predictors[col].fillna(fill)

            pred = model.predict(syn_predictors[predictors])
            residuals = train_df[target] - model.predict(train_df[predictors])
            residual_std = float(np.std(residuals))
            noise = np.random.normal(0.0, residual_std, size=len(pred)) if residual_std > 0 else 0.0
            adjusted = pred + noise

            lower = float(pd.to_numeric(real_df[target], errors="coerce").min())
            upper = float(pd.to_numeric(real_df[target], errors="coerce").max())
            calibrated[target] = np.clip(adjusted, lower, upper)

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
        rules = self._load_rules(dataset_name)

        if retrain or not self.model_exists(dataset_name):
            training, synthetic_df = self.train_and_generate(real_df=real_df, dataset_name=dataset_name, rows=rows)
            rules = self._load_rules(dataset_name)
            calibrated = self._calibrate_numeric_relationships(real_df=real_df, synthetic_df=synthetic_df)
            calibrated = self._apply_derived_constraints(calibrated, real_df=real_df, rules=rules)
            calibrated = self._apply_monotonic_constraints(calibrated, rules=rules)
            return training, calibrated

        synthetic_df = self.generate(dataset_name=dataset_name, rows=rows)
        calibrated = self._calibrate_numeric_relationships(real_df=real_df, synthetic_df=synthetic_df)
        calibrated = self._apply_derived_constraints(calibrated, real_df=real_df, rules=rules)
        calibrated = self._apply_monotonic_constraints(calibrated, rules=rules)
        mode_collapse = self._is_mode_collapsed(real_df=real_df, synthetic_df=calibrated)
        if mode_collapse:
            training, synthetic_df_retry = self.train_and_generate(real_df=real_df, dataset_name=dataset_name, rows=rows)
            rules = self._load_rules(dataset_name)
            calibrated_retry = self._calibrate_numeric_relationships(real_df=real_df, synthetic_df=synthetic_df_retry)
            calibrated_retry = self._apply_derived_constraints(calibrated_retry, real_df=real_df, rules=rules)
            calibrated_retry = self._apply_monotonic_constraints(calibrated_retry, rules=rules)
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
        if failed_df.empty:
            return

        tagged = failed_df.copy()
        tagged["_dataset_name"] = dataset_name
        if self.feedback_samples_path.exists():
            existing = pd.read_csv(self.feedback_samples_path)
            combined = pd.concat([existing, tagged], ignore_index=True)
        else:
            combined = tagged
        combined.to_csv(self.feedback_samples_path, index=False)

    def retrain_with_feedback(self, dataset_name: str, real_df: pd.DataFrame) -> dict[str, Any]:
        if not self.feedback_samples_path.exists():
            return self.train(real_df, dataset_name)

        feedback_df = pd.read_csv(self.feedback_samples_path)
        feedback_subset = feedback_df[feedback_df.get("_dataset_name", "") == dataset_name].drop(columns=["_dataset_name"], errors="ignore")
        if feedback_subset.empty:
            return self.train(real_df, dataset_name)

        common = [col for col in real_df.columns if col in feedback_subset.columns]
        if not common:
            return self.train(real_df, dataset_name)

        augmented = pd.concat([real_df[common], feedback_subset[common]], ignore_index=True)
        summary = self.train(augmented, dataset_name)
        summary["feedback_rows"] = int(len(feedback_subset))
        self._model_cache.pop(dataset_name, None)
        return summary
