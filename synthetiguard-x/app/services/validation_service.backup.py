from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.ensemble import IsolationForest
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, r2_score

from app.core.config import get_settings


class ValidationService:
    """Computes distribution and structural quality metrics."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _detect_ignored_columns(self, real_df: pd.DataFrame) -> list[str]:
        ignored: list[str] = []
        n_rows = max(len(real_df), 1)
        for col in real_df.columns:
            series = real_df[col]
            unique_ratio = float(series.nunique(dropna=True)) / n_rows
            col_lower = str(col).lower()
            is_id_name = ("id" in col_lower) or col_lower.endswith("_id")
            is_id_like = unique_ratio >= 0.98 and (is_id_name or not pd.api.types.is_numeric_dtype(series))
            if is_id_like:
                ignored.append(col)
        return ignored

    def _ks_all_columns(
        self,
        real_df: pd.DataFrame,
        synthetic_df: pd.DataFrame,
        ignored_columns: set[str] | None = None,
    ) -> list[dict[str, Any]]:
        ks_results: list[dict[str, Any]] = []
        common_columns = [col for col in real_df.columns if col in synthetic_df.columns]
        ignored_columns = ignored_columns or set()

        for col in common_columns:
            if col in ignored_columns:
                continue
            real_series = real_df[col].dropna()
            syn_series = synthetic_df[col].dropna()
            if real_series.empty or syn_series.empty:
                ks_results.append({"column": col, "statistic": 1.0, "p_value": 0.0, "passed": False})
                continue

            if pd.api.types.is_numeric_dtype(real_series):
                real_values = real_series.astype(float).to_numpy()
                syn_values = syn_series.astype(float).to_numpy()
            else:
                categories = sorted(set(real_series.astype(str).tolist()) | set(syn_series.astype(str).tolist()))
                mapping = {value: idx for idx, value in enumerate(categories)}
                real_values = real_series.astype(str).map(mapping).to_numpy(dtype=float)
                syn_values = syn_series.astype(str).map(mapping).to_numpy(dtype=float)

            ks_statistic, p_value = ks_2samp(real_values, syn_values)
            ks_results.append(
                {
                    "column": col,
                    "statistic": float(ks_statistic),
                    "p_value": float(p_value),
                    "passed": float(p_value) >= self.settings.validation_pvalue_threshold,
                }
            )

        return ks_results

    def _correlation_similarity(
        self,
        real_df: pd.DataFrame,
        synthetic_df: pd.DataFrame,
        ignored_columns: set[str] | None = None,
    ) -> dict[str, Any]:
        real_numeric = real_df.select_dtypes(include=["number"])
        syn_numeric = synthetic_df.select_dtypes(include=["number"])
        ignored_columns = ignored_columns or set()
        common = [col for col in real_numeric.columns if col in syn_numeric.columns and col not in ignored_columns]

        if len(common) < 2:
            return {"score": 1.0, "distance": 0.0, "real": {}, "synthetic": {}}

        real_corr = real_numeric[common].corr(numeric_only=True).fillna(0.0)
        syn_corr = syn_numeric[common].corr(numeric_only=True).fillna(0.0)
        distance = float(np.mean(np.abs(real_corr.to_numpy() - syn_corr.to_numpy())))
        score = max(0.0, 1.0 - distance)

        return {
            "score": score,
            "distance": distance,
            "real": real_corr.round(4).to_dict(),
            "synthetic": syn_corr.round(4).to_dict(),
            "column_loss": {
                col: float(np.mean(np.abs(real_corr[col].to_numpy() - syn_corr[col].to_numpy())))
                for col in common
            },
        }

    def _anomaly_similarity(
        self,
        real_df: pd.DataFrame,
        synthetic_df: pd.DataFrame,
        ignored_columns: set[str] | None = None,
    ) -> dict[str, Any]:
        ignored_columns = ignored_columns or set()
        real_numeric = real_df.select_dtypes(include=["number"])
        syn_numeric = synthetic_df.select_dtypes(include=["number"])
        common = [col for col in real_numeric.columns if col in syn_numeric.columns and col not in ignored_columns]

        if len(common) < 2:
            return {"enabled": False, "score": 1.0, "anomaly_rate_gap": 0.0, "reason": "Not enough numeric columns."}

        real_x = real_numeric[common].copy()
        syn_x = syn_numeric[common].copy()
        for col in common:
            fill = float(pd.to_numeric(real_x[col], errors="coerce").median())
            real_x[col] = pd.to_numeric(real_x[col], errors="coerce").fillna(fill)
            syn_x[col] = pd.to_numeric(syn_x[col], errors="coerce").fillna(fill)

        try:
            model = IsolationForest(contamination=0.1, random_state=42)
            model.fit(real_x)
            real_labels = model.predict(real_x)
            syn_labels = model.predict(syn_x)
            real_rate = float(np.mean(real_labels == -1))
            syn_rate = float(np.mean(syn_labels == -1))
            gap = abs(real_rate - syn_rate)
            score = max(0.0, 1.0 - (2.0 * gap))
            return {
                "enabled": True,
                "score": score,
                "anomaly_rate_gap": gap,
                "real_anomaly_rate": real_rate,
                "synthetic_anomaly_rate": syn_rate,
            }
        except Exception:
            return {"enabled": False, "score": 0.5, "anomaly_rate_gap": 0.5, "reason": "IsolationForest failed."}

    def _outlier_comparison(
        self,
        real_df: pd.DataFrame,
        synthetic_df: pd.DataFrame,
        ignored_columns: set[str] | None = None,
    ) -> dict[str, Any]:
        ignored_columns = ignored_columns or set()
        numeric_columns = [
            col
            for col in real_df.columns
            if col in synthetic_df.columns and pd.api.types.is_numeric_dtype(real_df[col]) and col not in ignored_columns
        ]

        if not numeric_columns:
            return {"score": 1.0, "mean_gap": 0.0, "column_gap": {}}

        column_gap: dict[str, float] = {}
        for col in numeric_columns:
            real_col = pd.to_numeric(real_df[col], errors="coerce").dropna()
            syn_col = pd.to_numeric(synthetic_df[col], errors="coerce").dropna()
            if real_col.empty or syn_col.empty:
                column_gap[col] = 1.0
                continue

            q1 = float(real_col.quantile(0.25))
            q3 = float(real_col.quantile(0.75))
            iqr = max(q3 - q1, 1e-9)
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr

            real_out = float(np.mean((real_col < lower) | (real_col > upper)))
            syn_out = float(np.mean((syn_col < lower) | (syn_col > upper)))
            column_gap[col] = abs(real_out - syn_out)

        mean_gap = float(np.mean(list(column_gap.values()) or [0.0]))
        score = max(0.0, 1.0 - (2.0 * mean_gap))
        return {"score": score, "mean_gap": mean_gap, "column_gap": column_gap}

    def _quality_metrics(
        self,
        real_df: pd.DataFrame,
        synthetic_df: pd.DataFrame,
        ignored_columns: set[str] | None = None,
    ) -> dict[str, Any]:
        ignored_columns = ignored_columns or set()
        common_columns = [col for col in real_df.columns if col in synthetic_df.columns and col not in ignored_columns]
        null_gap: dict[str, float] = {}
        unique_gap: dict[str, float] = {}

        for col in common_columns:
            real_null = float(real_df[col].isna().mean())
            syn_null = float(synthetic_df[col].isna().mean())
            real_unique = float(real_df[col].nunique(dropna=True)) / max(len(real_df), 1)
            syn_unique = float(synthetic_df[col].nunique(dropna=True)) / max(len(synthetic_df), 1)
            null_gap[col] = abs(real_null - syn_null)
            unique_gap[col] = abs(real_unique - syn_unique)

        null_score = max(0.0, 1.0 - float(np.mean(list(null_gap.values()) or [0.0])))
        unique_score = max(0.0, 1.0 - float(np.mean(list(unique_gap.values()) or [0.0])))

        return {
            "null_gap": null_gap,
            "unique_ratio_gap": unique_gap,
            "null_score": null_score,
            "unique_score": unique_score,
            "overall_quality": float(np.mean([null_score, unique_score])),
        }

    def _constraint_penalty(
        self,
        real_df: pd.DataFrame,
        synthetic_df: pd.DataFrame,
        ignored_columns: set[str] | None = None,
    ) -> dict[str, Any]:
        penalty_items: list[dict[str, Any]] = []
        ignored_columns = ignored_columns or set()
        numeric_columns = [
            col
            for col in real_df.columns
            if col in synthetic_df.columns and pd.api.types.is_numeric_dtype(real_df[col]) and col not in ignored_columns
        ]
        for col in numeric_columns:
            lower = float(real_df[col].min())
            upper = float(real_df[col].max())
            syn_col = pd.to_numeric(synthetic_df[col], errors="coerce")
            if syn_col.empty:
                continue
            violations = int(((syn_col < lower) | (syn_col > upper)).sum())
            ratio = violations / max(len(syn_col), 1)
            penalty_items.append({"column": col, "violations": violations, "violation_ratio": ratio})

        avg_violation = float(np.mean([item["violation_ratio"] for item in penalty_items] or [0.0]))
        score = max(0.0, 1.0 - avg_violation)
        return {"items": penalty_items, "score": score}

    def _optional_ml_utility(
        self,
        real_df: pd.DataFrame,
        synthetic_df: pd.DataFrame,
        ignored_columns: set[str] | None = None,
    ) -> dict[str, Any]:
        ignored_columns = ignored_columns or set()
        common_columns = [c for c in real_df.columns if c in synthetic_df.columns and c not in ignored_columns]
        if len(common_columns) < 2:
            return {"enabled": False, "score": None, "reason": "Not enough common columns."}

        target = common_columns[-1]
        X_real = pd.get_dummies(real_df[common_columns[:-1]], drop_first=False)
        X_syn = pd.get_dummies(synthetic_df[common_columns[:-1]], drop_first=False)
        X_syn = X_syn.reindex(columns=X_real.columns, fill_value=0)

        y_real = real_df[target]
        y_syn = synthetic_df[target]

        try:
            if pd.api.types.is_numeric_dtype(y_real):
                model = RandomForestRegressor(n_estimators=100, random_state=42)
                model.fit(X_real, y_real)
                pred = model.predict(X_syn)
                score = float(max(0.0, min(1.0, r2_score(y_syn, pred)))) if len(y_syn) > 1 else 0.0
            else:
                model = RandomForestClassifier(n_estimators=100, random_state=42)
                model.fit(X_real, y_real.astype(str))
                pred = model.predict(X_syn)
                score = float(accuracy_score(y_syn.astype(str), pred))

            return {"enabled": True, "score": score, "target": target}
        except Exception:
            return {"enabled": False, "score": None, "reason": "ML utility estimation failed.", "target": target}

    def _weak_columns(
        self,
        ks_results: list[dict[str, Any]],
        quality: dict[str, Any],
        correlation: dict[str, Any],
        outliers: dict[str, Any],
    ) -> list[str]:
        weak = {item["column"] for item in ks_results if not item.get("passed", False)}
        for col, gap in quality.get("unique_ratio_gap", {}).items():
            if float(gap) > 0.25:
                weak.add(col)
        for col, gap in quality.get("null_gap", {}).items():
            if float(gap) > 0.2:
                weak.add(col)

        for col, loss in correlation.get("column_loss", {}).items():
            if float(loss) > 0.45:
                weak.add(col)

        for col, gap in outliers.get("column_gap", {}).items():
            if float(gap) > 0.15:
                weak.add(col)

        return sorted(weak)

    def validate(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame) -> dict[str, Any]:
        ignored_columns = set(self._detect_ignored_columns(real_df))
        ks_results = self._ks_all_columns(real_df=real_df, synthetic_df=synthetic_df, ignored_columns=ignored_columns)
        ks_mean_p_value = float(np.mean([result["p_value"] for result in ks_results] or [0.0]))
        ks_pass_rate = float(np.mean([1.0 if result["passed"] else 0.0 for result in ks_results] or [0.0]))
        corr_similarity = self._correlation_similarity(
            real_df=real_df,
            synthetic_df=synthetic_df,
            ignored_columns=ignored_columns,
        )
        quality = self._quality_metrics(real_df=real_df, synthetic_df=synthetic_df, ignored_columns=ignored_columns)
        constraints = self._constraint_penalty(real_df=real_df, synthetic_df=synthetic_df, ignored_columns=ignored_columns)
        anomalies = self._anomaly_similarity(real_df=real_df, synthetic_df=synthetic_df, ignored_columns=ignored_columns)
        outliers = self._outlier_comparison(real_df=real_df, synthetic_df=synthetic_df, ignored_columns=ignored_columns)
        ml_utility = self._optional_ml_utility(real_df=real_df, synthetic_df=synthetic_df, ignored_columns=ignored_columns)
        weak_columns = self._weak_columns(
            ks_results=ks_results,
            quality=quality,
            correlation=corr_similarity,
            outliers=outliers,
        )

        ml_score = float(ml_utility.get("score", 0.0) or 0.0)
        composite_score = float(
            np.mean(
                [
                    ks_pass_rate,
                    corr_similarity["score"],
                    quality["overall_quality"],
                    constraints["score"],
                    anomalies.get("score", 0.0),
                    outliers.get("score", 0.0),
                    ml_score,
                ]
            )
        )
        return {
            "ks_mean_p_value": ks_mean_p_value,
            "ks_results": ks_results,
            "ks_pass_rate": ks_pass_rate,
            "correlation": corr_similarity,
            "quality": quality,
            "constraints": constraints,
            "anomalies": anomalies,
            "outliers": outliers,
            "weak_columns": weak_columns,
            "ignored_columns": sorted(ignored_columns),
            "ml_utility": ml_utility,
            "composite_score": composite_score,
            "passed": composite_score >= 0.75,
        }
