from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestRegressor

from app.core.config import get_settings


logger = logging.getLogger(__name__)


class ExplainabilityService:
    """Generates global and row-level explainability with SHAP."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _prepare_features(self, df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
        numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
        if not numeric_cols:
            encoded = pd.get_dummies(df.astype(str), drop_first=False)
            target = encoded.columns[-1]
            return encoded, target

        target = numeric_cols[-1]
        working = df.copy()
        for col in working.columns:
            if col == target:
                continue
            if not pd.api.types.is_numeric_dtype(working[col]):
                working[col] = working[col].astype(str)
        encoded = pd.get_dummies(working, drop_first=False)
        return encoded, target

    def _column_level_explanations(
        self,
        real_df: pd.DataFrame | None,
        synthetic_df: pd.DataFrame,
        validation: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        if real_df is None or real_df.empty:
            return []

        common_cols = [col for col in real_df.columns if col in synthetic_df.columns]
        ks_lookup = {
            item.get("column"): item
            for item in (validation or {}).get("ks_results", [])
            if isinstance(item, dict) and item.get("column")
        }
        corr_loss = ((validation or {}).get("correlation", {}) or {}).get("column_loss", {})
        outlier_gap = ((validation or {}).get("outliers", {}) or {}).get("column_gap", {})

        explanations: list[dict[str, Any]] = []
        for col in common_cols:
            entry: dict[str, Any] = {"column": col, "drivers": []}
            ks = ks_lookup.get(col)
            if ks:
                entry["ks_p_value"] = float(ks.get("p_value", 0.0))
                if not ks.get("passed", True):
                    entry["drivers"].append("distribution_shift")

            loss = float(corr_loss.get(col, 0.0) or 0.0)
            entry["correlation_loss"] = loss
            if loss > 0.35:
                entry["drivers"].append("relationship_drift")

            gap = float(outlier_gap.get(col, 0.0) or 0.0)
            entry["outlier_gap"] = gap
            if gap > 0.12:
                entry["drivers"].append("tail_behavior_change")

            if pd.api.types.is_numeric_dtype(real_df[col]):
                real_mean = float(pd.to_numeric(real_df[col], errors="coerce").mean())
                syn_mean = float(pd.to_numeric(synthetic_df[col], errors="coerce").mean())
                entry["mean_shift"] = float(abs(real_mean - syn_mean))

            explanations.append(entry)

        explanations.sort(
            key=lambda x: (
                len(x.get("drivers", [])),
                float(x.get("correlation_loss", 0.0)) + float(x.get("outlier_gap", 0.0)),
            ),
            reverse=True,
        )
        return explanations[:20]

    def _why_rejected_summary(self, validation: dict[str, Any] | None, critic: dict[str, Any] | None) -> str:
        if not validation or not critic:
            return ""
        if str(critic.get("verdict", "")).upper() != "REJECT":
            return ""

        weak = validation.get("weak_columns", []) or []
        corr_score = float(((validation.get("correlation", {}) or {}).get("score", 0.0) or 0.0))
        ks_pass = float(validation.get("ks_pass_rate", 0.0) or 0.0)
        anomaly_gap = float(((validation.get("anomalies", {}) or {}).get("anomaly_rate_gap", 0.0) or 0.0))
        outlier_gap = float(((validation.get("outliers", {}) or {}).get("mean_gap", 0.0) or 0.0))

        return (
            f"Rejected because distribution and structure diverged from real data. "
            f"KS pass={ks_pass:.2f}, correlation score={corr_score:.2f}, anomaly gap={anomaly_gap:.2f}, "
            f"outlier gap={outlier_gap:.2f}. Most impacted columns: {', '.join(weak[:6]) or 'none'}."
        )

    def summarize(
        self,
        synthetic_df: pd.DataFrame,
        real_df: pd.DataFrame | None = None,
        validation: dict[str, Any] | None = None,
        critic: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if synthetic_df.empty or len(synthetic_df.columns) < 2:
            return {"top_features": [], "feature_importance": [], "row_explanations": [], "column_explanations": [], "why_rejected": ""}

        prepared_df, target_col = self._prepare_features(synthetic_df)
        if target_col not in prepared_df.columns:
            return {"top_features": [], "feature_importance": [], "row_explanations": [], "column_explanations": [], "why_rejected": ""}

        y = prepared_df[target_col].astype(float)
        X = prepared_df.drop(columns=[target_col])

        if X.empty:
            return {"top_features": [], "feature_importance": [], "row_explanations": [], "column_explanations": [], "why_rejected": ""}

        model = RandomForestRegressor(n_estimators=150, random_state=42)
        model.fit(X, y)

        sample_size = min(self.settings.explainability_sample_size, len(X))
        sample = X.head(sample_size)

        # Use robust defaults for TreeExplainer: interventional perturbation and
        # relaxed additivity checks to avoid known numeric instability failures.
        try:
            explainer = shap.TreeExplainer(model, feature_perturbation="interventional")
            shap_values = explainer.shap_values(sample, check_additivity=False)
        except Exception as ex:
            logger.warning("SHAP TreeExplainer failed; falling back to impurity importance: %s", ex)
            importance_pairs = sorted(
                zip(sample.columns.tolist(), model.feature_importances_.tolist()),
                key=lambda x: x[1],
                reverse=True,
            )
            top_features = [name for name, _ in importance_pairs[:5]]
            column_explanations = self._column_level_explanations(real_df=real_df, synthetic_df=synthetic_df, validation=validation)
            return {
                "top_features": top_features,
                "feature_importance": [{"feature": name, "score": float(score)} for name, score in importance_pairs[:15]],
                "row_explanations": [],
                "column_explanations": column_explanations,
                "why_rejected": self._why_rejected_summary(validation=validation, critic=critic),
            }

        shap_array = np.asarray(shap_values)
        if shap_array.ndim == 3:
            # Multi-output shape: pick first output channel for summary.
            shap_array = shap_array[:, :, 0]
        if shap_array.ndim != 2 or shap_array.shape[1] != len(sample.columns):
            logger.warning(
                "Unexpected SHAP output shape %s; falling back to impurity importance.",
                getattr(shap_array, "shape", None),
            )
            importance_pairs = sorted(
                zip(sample.columns.tolist(), model.feature_importances_.tolist()),
                key=lambda x: x[1],
                reverse=True,
            )
            top_features = [name for name, _ in importance_pairs[:5]]
            column_explanations = self._column_level_explanations(real_df=real_df, synthetic_df=synthetic_df, validation=validation)
            return {
                "top_features": top_features,
                "feature_importance": [{"feature": name, "score": float(score)} for name, score in importance_pairs[:15]],
                "row_explanations": [],
                "column_explanations": column_explanations,
                "why_rejected": self._why_rejected_summary(validation=validation, critic=critic),
            }

        mean_abs = np.abs(shap_array).mean(axis=0)
        importance_pairs = sorted(zip(sample.columns.tolist(), mean_abs.tolist()), key=lambda x: x[1], reverse=True)
        top_features = [name for name, _ in importance_pairs[:5]]

        row_explanations: list[dict[str, Any]] = []
        for idx in range(min(5, sample_size)):
            row_values = shap_array[idx]
            row_pairs = sorted(zip(sample.columns.tolist(), row_values.tolist()), key=lambda x: abs(x[1]), reverse=True)[:3]
            row_explanations.append(
                {
                    "row_index": int(sample.index[idx]),
                    "top_contributors": [{"feature": name, "shap_value": float(value)} for name, value in row_pairs],
                }
            )

        column_explanations = self._column_level_explanations(real_df=real_df, synthetic_df=synthetic_df, validation=validation)
        return {
            "top_features": top_features,
            "feature_importance": [{"feature": name, "score": float(score)} for name, score in importance_pairs[:15]],
            "row_explanations": row_explanations,
            "column_explanations": column_explanations,
            "why_rejected": self._why_rejected_summary(validation=validation, critic=critic),
        }

    def explain_row(self, synthetic_df: pd.DataFrame, row_id: int) -> dict[str, Any]:
        summary = self.summarize(synthetic_df)
        selected = next((item for item in summary.get("row_explanations", []) if int(item.get("row_index", -1)) == row_id), None)
        if selected is None:
            return {
                "row_index": row_id,
                "top_contributors": [],
                "narrative": "Requested row is outside explainability sample window.",
            }

        driver_text = ", ".join(
            [f"{entry['feature']} ({entry['shap_value']:.4f})" for entry in selected.get("top_contributors", [])]
        )
        return {
            "row_index": row_id,
            "top_contributors": selected.get("top_contributors", []),
            "narrative": f"Row {row_id} is mainly driven by: {driver_text}.",
        }
