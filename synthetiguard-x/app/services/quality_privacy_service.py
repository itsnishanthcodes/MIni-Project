from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors


class QualityPrivacyService:
    """Realism/diversity/privacy scoring for synthetic datasets."""

    def _entropy(self, s: pd.Series, bins: int = 20) -> float:
        if pd.api.types.is_numeric_dtype(s):
            vals = pd.to_numeric(s, errors="coerce").dropna().to_numpy()
            if len(vals) < 10:
                return 0.0
            hist, _ = np.histogram(vals, bins=bins)
            p = hist[hist > 0] / max(hist.sum(), 1)
        else:
            counts = s.astype(str).value_counts(normalize=True)
            p = counts[counts > 0].to_numpy()
        return float(-(p * np.log(p + 1e-12)).sum())

    def _mode_collapse(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame) -> dict[str, Any]:
        flags = 0
        total = 0
        for col in real_df.columns:
            if col not in synthetic_df.columns:
                continue
            total += 1
            if pd.api.types.is_numeric_dtype(real_df[col]):
                r = pd.to_numeric(real_df[col], errors="coerce")
                s = pd.to_numeric(synthetic_df[col], errors="coerce")
                rstd = float(r.std() or 0.0)
                sstd = float(s.std() or 0.0)
                if rstd > 0 and sstd < 0.2 * rstd:
                    flags += 1
            else:
                r_u = int(real_df[col].astype(str).nunique())
                s_u = int(synthetic_df[col].astype(str).nunique())
                if r_u > 0 and s_u < max(1, int(0.3 * r_u)):
                    flags += 1

        ratio = float(flags / max(total, 1))
        return {
            "collapsed_columns": flags,
            "checked_columns": total,
            "collapse_ratio": ratio,
            "detected": ratio >= 0.3,
            "score": max(0.0, 1.0 - ratio),
        }

    def _noise_similarity(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame) -> float:
        scores: list[float] = []
        for col in real_df.columns:
            if col not in synthetic_df.columns or not pd.api.types.is_numeric_dtype(real_df[col]):
                continue
            r = pd.to_numeric(real_df[col], errors="coerce").dropna()
            s = pd.to_numeric(synthetic_df[col], errors="coerce").dropna()
            if len(r) < 20 or len(s) < 20:
                continue
            r_noise = float((r - r.rolling(5, min_periods=1).median()).std() or 0.0)
            s_noise = float((s - s.rolling(5, min_periods=1).median()).std() or 0.0)
            if r_noise <= 1e-9:
                scores.append(1.0)
            else:
                scores.append(max(0.0, 1.0 - abs(s_noise - r_noise) / r_noise))
        return float(np.mean(scores or [0.5]))

    def _privacy_metrics(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame) -> dict[str, Any]:
        common = [c for c in real_df.columns if c in synthetic_df.columns]
        if not common:
            return {"nn_distance_mean": 0.0, "memorization_rate": 1.0, "score": 0.0}

        real_x = pd.get_dummies(real_df[common], dummy_na=True)
        syn_x = pd.get_dummies(synthetic_df[common], dummy_na=True)
        syn_x = syn_x.reindex(columns=real_x.columns, fill_value=0)

        nn = NearestNeighbors(n_neighbors=1, algorithm="auto")
        nn.fit(real_x)
        distances, _ = nn.kneighbors(syn_x)
        d = distances.reshape(-1)
        nn_mean = float(np.mean(d)) if len(d) else 0.0

        if len(d):
            eps = float(np.quantile(d, 0.01))
            memorization_rate = float(np.mean(d <= eps))
        else:
            memorization_rate = 1.0

        exact_dupes = float(
            pd.merge(
                synthetic_df[common].astype(str),
                real_df[common].astype(str),
                how="inner",
            ).shape[0]
        )
        exact_rate = exact_dupes / max(len(synthetic_df), 1)

        risk = min(1.0, memorization_rate + exact_rate)
        score = max(0.0, 1.0 - risk)
        return {
            "nn_distance_mean": nn_mean,
            "memorization_rate": memorization_rate,
            "exact_match_rate": exact_rate,
            "risk": risk,
            "score": score,
        }

    def evaluate(self, real_df: pd.DataFrame, synthetic_df: pd.DataFrame) -> dict[str, Any]:
        entropies: list[float] = []
        for col in real_df.columns:
            if col not in synthetic_df.columns:
                continue
            er = self._entropy(real_df[col])
            es = self._entropy(synthetic_df[col])
            if er > 1e-9:
                entropies.append(max(0.0, 1.0 - abs(es - er) / er))

        entropy_score = float(np.mean(entropies or [0.5]))
        noise_score = self._noise_similarity(real_df, synthetic_df)
        mode = self._mode_collapse(real_df, synthetic_df)

        diversity_score = float(np.mean([entropy_score, mode["score"]]))
        realism_score = float(np.mean([entropy_score, noise_score, mode["score"]]))

        privacy = self._privacy_metrics(real_df, synthetic_df)

        composite = float(np.mean([realism_score, diversity_score, privacy["score"]]))

        return {
            "realism": {
                "entropy_preservation": entropy_score,
                "noise_similarity": noise_score,
                "mode_collapse": mode,
                "score": realism_score,
            },
            "diversity": {
                "entropy_component": entropy_score,
                "coverage_component": mode["score"],
                "score": diversity_score,
            },
            "privacy": privacy,
            "composite_score": composite,
        }
