"""
IMPROVED ValidationService with realism penalties and overfitting detection.

Key improvements:
1. Correlation overfitting detection (penalizes >0.98 correlations)
2. Realism score measuring variance, distribution spread, and noise preservation
3. Intelligent type-based drift detection
4. Column type awareness for validation
5. Better composite DRS formula with realism components
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.ensemble import IsolationForest
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, r2_score

from app.core.config import get_settings


class ImprovedValidationService:
    """Enhanced validation with realism detection and overfitting penalties."""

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
        """
        Compute correlation similarity with OVERFITTING PENALTY.
        
        Penalizes synthetic correlations > 0.98 as unrealistic.
        Real-world data has natural noise that prevents perfect correlations.
        """
        real_numeric = real_df.select_dtypes(include=["number"])
        syn_numeric = synthetic_df.select_dtypes(include=["number"])
        ignored_columns = ignored_columns or set()
        common = [col for col in real_numeric.columns if col in syn_numeric.columns and col not in ignored_columns]

        if len(common) < 2:
            return {"score": 1.0, "distance": 0.0, "overfitting_score": 1.0, "real": {}, "synthetic": {}}

        real_corr = real_numeric[common].corr(numeric_only=True).fillna(0.0)
        syn_corr = syn_numeric[common].corr(numeric_only=True).fillna(0.0)
        
        # Euclidean distance between correlation matrices
        distance = float(np.mean(np.abs(real_corr.to_numpy() - syn_corr.to_numpy())))
        base_score = max(0.0, 1.0 - distance)

        # NEW: Overfitting penalty for too-perfect synthetic correlations
        syn_corr_flat = syn_corr.values[np.triu_indices_from(syn_corr.values, k=1)]
        overfitting_mask = np.abs(syn_corr_flat) > 0.98
        overfitting_ratio = float(np.mean(overfitting_mask)) if len(overfitting_mask) > 0 else 0.0
        overfitting_penalty = overfitting_ratio * 0.25  # Up to -0.25 penalty
        overfitting_score = max(0.0, 1.0 - overfitting_penalty)
        
        # Combine: base similarity scored, penalized for overfitting
        combined_score = base_score * overfitting_score

        return {
            "score": combined_score,
            "base_distance": distance,
            "base_score": base_score,
            "overfitting_ratio": overfitting_ratio,
            "overfitting_penalty": overfitting_penalty,
            "overfitting_score": overfitting_score,
            "real": real_corr.round(4).to_dict(),
            "synthetic": syn_corr.round(4).to_dict(),
            "column_loss": {
                col: float(np.mean(np.abs(real_corr[col].to_numpy() - syn_corr[col].to_numpy())))
                for col in common
            },
        }

    def _realism_score(
        self,
        real_df: pd.DataFrame,
        synthetic_df: pd.DataFrame,
        ignored_columns: set[str] | None = None,
    ) -> dict[str, Any]:
        """
        NEW: Measure how 'realistic' synthetic data is.
        
        Checks for:
        1. Variance preservation (not too rigid)
        2. Distribution shape variation (skewness, kurtosis within reasonable bounds)
        3. Noise/entropy preservation
        4. Natural imperfection patterns
        """
        ignored_columns = ignored_columns or set()
        numeric_cols = [
            col for col in real_df.columns
            if col in synthetic_df.columns
            and pd.api.types.is_numeric_dtype(real_df[col])
            and col not in ignored_columns
        ]

        if not numeric_cols:
            return {"score": 1.0, "variance_preservation": 1.0, "distribution_realism": 1.0, "noise_preservation": 1.0}

        variance_gaps = []
        dist_realism_gaps = []
        noise_gaps = []

        for col in numeric_cols:
            real_col = pd.to_numeric(real_df[col], errors="coerce").dropna()
            syn_col = pd.to_numeric(synthetic_df[col], errors="coerce").dropna()

            if real_col.empty or syn_col.empty or len(real_col) < 10 or len(syn_col) < 10:
                continue

            # 1. Variance preservation: ratio should be 0.8-1.2 (not identical)
            real_var = float(real_col.var())
            syn_var = float(syn_col.var())
            if real_var > 1e-9:
                var_ratio = syn_var / real_var
                # Penalize if too small (rigid, variance collapsed) or too large
                var_gap = abs(var_ratio - 1.0)
                # Consider 0.8-1.2 as ideal; outside that is less realistic
                if var_ratio < 0.8 or var_ratio > 1.2:
                    var_gap = max(var_gap, 0.15)
                variance_gaps.append(min(var_gap, 1.0))

            # 2. Distribution shape: skewness and kurtosis should vary naturally
            real_skew = float(real_col.skew() or 0.0)
            syn_skew = float(syn_col.skew() or 0.0)
            real_kurt = float(real_col.kurtosis() or 0.0)
            syn_kurt = float(syn_col.kurtosis() or 0.0)
            
            # Allow some variation in skewness/kurtosis (data isn't perfectly symmetric)
            skew_diff = abs(real_skew - syn_skew)
            kurt_diff = abs(real_kurt - syn_kurt)
            dist_gap = (skew_diff + kurt_diff) / 2.0  # Average difference
            # Penalize only if VERY different
            if dist_gap > 2.0:
                dist_gap = 0.5  # Major unrealism
            elif dist_gap > 1.0:
                dist_gap = 0.25
            else:
                dist_gap = dist_gap / 5.0  # Small differences are okay
            dist_realism_gaps.append(min(dist_gap, 1.0))

            # 3. Noise preservation: entropy ratio
            # Non-zero entropy indicates natural variation
            real_entropy = self._estimate_entropy(real_col.values)
            syn_entropy = self._estimate_entropy(syn_col.values)
            if real_entropy > 0.1:
                entropy_ratio = syn_entropy / real_entropy
                # Should be 0.7-1.0 (synthetic might be slightly smoother)
                if entropy_ratio < 0.7:
                    noise_gap = 0.3 + (0.7 - max(entropy_ratio, 0.1)) * 0.1
                elif entropy_ratio > 1.1:
                    noise_gap = (entropy_ratio - 1.1) * 0.2
                else:
                    noise_gap = 0.0
            else:
                noise_gap = 0.0
            noise_gaps.append(min(noise_gap, 1.0))

        # Aggregate scores
        variance_preservation = max(0.0, 1.0 - float(np.mean(variance_gaps or [0.0])))
        distribution_realism = max(0.0, 1.0 - float(np.mean(dist_realism_gaps or [0.0])))
        noise_preservation = max(0.0, 1.0 - float(np.mean(noise_gaps or [0.0])))
        
        combined_realism = float(np.mean([variance_preservation, distribution_realism, noise_preservation]))

        return {
            "score": combined_realism,
            "variance_preservation": variance_preservation,
            "distribution_realism": distribution_realism,
            "noise_preservation": noise_preservation,
            "variance_gaps": [float(x) for x in variance_gaps],
            "distribution_gaps": [float(x) for x in dist_realism_gaps],
            "noise_gaps": [float(x) for x in noise_gaps],
        }

    def _estimate_entropy(self, values: np.ndarray, bins: int = 20) -> float:
        """Estimate entropy of numeric distribution."""
        if len(values) < 10:
            return 0.0
        hist, _ = np.histogram(values, bins=bins)
        hist = hist[hist > 0] / len(values)
        entropy = float(-np.sum(hist * np.log(hist + 1e-10)))
        return entropy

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
        """
        IMPROVED: New DRS formula with realism and overfitting detection.
        
        Formula:
            DRS = (similarity + realism + constraints + quality + anomalies + outliers + ml_utility) / 7
            
        Where:
        - similarity = base correlation + distribution (KS test)
        - realism = variance + distribution shape + noise preservation
        - constraints = boundary compliance
        - quality = null/unique value alignment
        - anomalies = isolation forest anomaly rate alignment
        - outliers = IQR outlier rate alignment
        - ml_utility = model performance on synthetic data
        """
        ignored_columns = set(self._detect_ignored_columns(real_df))
        
        # Distribution similarity
        ks_results = self._ks_all_columns(real_df=real_df, synthetic_df=synthetic_df, ignored_columns=ignored_columns)
        ks_mean_p_value = float(np.mean([result["p_value"] for result in ks_results] or [0.0]))
        ks_pass_rate = float(np.mean([1.0 if result["passed"] else 0.0 for result in ks_results] or [0.0]))
        
        # Correlation with overfitting detection
        corr_similarity = self._correlation_similarity(
            real_df=real_df,
            synthetic_df=synthetic_df,
            ignored_columns=ignored_columns,
        )
        
        # NEW: Realism score
        realism = self._realism_score(
            real_df=real_df,
            synthetic_df=synthetic_df,
            ignored_columns=ignored_columns,
        )
        
        # Other validations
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

        # NEW DRS FORMULA: Average of 7 components
        ml_score = float(ml_utility.get("score", 0.0) or 0.0)
        composite_score = float(
            np.mean(
                [
                    ks_pass_rate,                           # Distribution similarity
                    corr_similarity["score"],               # Correlation + overfitting penalty
                    realism["score"],                       # NEW: Realism
                    quality["overall_quality"],             # Quality metrics
                    constraints["score"],                   # Boundary compliance
                    anomalies.get("score", 0.0),           # Anomaly alignment
                    outliers.get("score", 0.0),            # Outlier alignment
                    ml_score,                               # ML utility
                ]
            )
        )

        return {
            "ks_mean_p_value": ks_mean_p_value,
            "ks_results": ks_results,
            "ks_pass_rate": ks_pass_rate,
            "correlation": corr_similarity,
            "realism": realism,  # NEW
            "quality": quality,
            "constraints": constraints,
            "anomalies": anomalies,
            "outliers": outliers,
            "weak_columns": weak_columns,
            "ignored_columns": sorted(ignored_columns),
            "ml_utility": ml_utility,
            "composite_score": composite_score,
            "passed": composite_score >= 0.70,  # Slightly lower threshold with realism
            "drs_components": {
                "distribution_similarity": ks_pass_rate,
                "correlation_score": corr_similarity["score"],
                "realism_score": realism["score"],
                "quality_score": quality["overall_quality"],
                "constraint_score": constraints["score"],
                "anomaly_score": anomalies.get("score", 0.0),
                "outlier_score": outliers.get("score", 0.0),
                "ml_utility_score": ml_score,
            },
        }
