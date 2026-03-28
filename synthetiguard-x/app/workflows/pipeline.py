from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd

from app.agents.orchestrator import OrchestratorAgent
from app.core.config import get_settings
from app.models.schemas import (
    GenerateRequest,
    RowExplainResponse,
    SynthesisResponse,
)
from app.services.ctgan_service import CTGANService
from app.services.adaptive_learning_service import AdaptiveLearningService
from app.services.compute_budget_service import ComputeBudgetService
from app.services.constraint_confidence_service import ConstraintConfidenceService
from app.services.constraint_enforcement_service import ConstraintEnforcementService
from app.services.dataset_service import DatasetService
from app.services.faiss_memory_service import FaissMemoryService
from app.services.hybrid_generation_service import HybridGenerationService
from app.services.quality_privacy_service import QualityPrivacyService
from app.services.report_service import ReportService

logger = logging.getLogger(__name__)


class SynthesisPipeline:
    """Runs the full cognitive synthetic data engine pipeline."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.orchestrator = OrchestratorAgent()
        self.dataset_service = DatasetService()
        self.memory_service = FaissMemoryService()
        self.report_service = ReportService()
        self.ctgan_service = CTGANService()
        self.compute_budget_service = ComputeBudgetService()
        self.constraint_confidence_service = ConstraintConfidenceService()
        self.hybrid_generation_service = HybridGenerationService(
            corr_threshold=float(self.settings.graph_corr_threshold)
        )
        self.constraint_enforcement_service = ConstraintEnforcementService()
        self.quality_privacy_service = QualityPrivacyService()
        self.adaptive_learning_service = AdaptiveLearningService(
            policy_path=Path(self.settings.adaptive_policy_path)
        )

        self._profile_cache: dict[str, dict[str, Any]] = {}
        self._strategy_cache: dict[str, dict[str, Any]] = {}

        Path(self.settings.synthetic_output_dir).mkdir(parents=True, exist_ok=True)
        self.memory_service.initialize()

    def _dataset_fingerprint(self, dataset_id: str, real_df: pd.DataFrame) -> str:
        payload = {
            "dataset_id": dataset_id,
            "shape": [int(real_df.shape[0]), int(real_df.shape[1])],
            "columns": [str(c) for c in real_df.columns],
            "dtypes": [str(real_df[c].dtype) for c in real_df.columns],
        }
        raw = json.dumps(payload, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _select_strategy(self, profile: dict[str, Any], constraints: list[dict[str, Any]]) -> dict[str, Any]:
        hard_constraints = sum(1 for c in constraints if c.get("enforcement_level") == "hard")
        complexity = str(profile.get("complexity", "small"))
        numeric_cols = int(profile.get("numeric_columns", 0))

        strategy = "ctgan"
        if hard_constraints >= 5 or complexity in {"medium", "large"}:
            strategy = "hybrid_grouped"
        elif numeric_cols < 2:
            strategy = "statistical"

        return {
            "strategy": strategy,
            "hard_constraints": hard_constraints,
            "complexity": complexity,
        }

    def _compute_drs(self, validation: dict[str, Any]) -> dict[str, Any]:
        ks_component = float(validation.get("ks_pass_rate", 0.0))
        corr_component = float(validation.get("correlation", {}).get("score", 0.0))
        constraint_component = float(validation.get("constraints", {}).get("score", 0.0))
        anomaly_component = float(validation.get("anomalies", {}).get("score", 1.0) or 1.0)
        outlier_component = float(validation.get("outliers", {}).get("score", 1.0) or 1.0)
        ml_component = float(validation.get("ml_utility", {}).get("score", 0.0) or 0.0)

        weights = {
            "ks": float(self.settings.drs_ks_weight),
            "corr": float(self.settings.drs_corr_weight),
            "constraint": float(self.settings.drs_constraint_weight),
            "ml": float(self.settings.drs_ml_weight),
            "anomaly": 0.10,
            "outlier": 0.10,
        }

        # Dynamic weighting: raise correlation pressure when drift is high.
        corr_boost = max(0.0, min(0.25, 0.85 - corr_component))
        if validation.get("weak_columns"):
            corr_boost += min(0.1, 0.01 * len(validation.get("weak_columns", [])))
        weights["corr"] += corr_boost

        # Keep total weight normalized.
        total = sum(weights.values())
        weights = {k: v / total for k, v in weights.items()}

        weighted_score = (
            (weights["ks"] * ks_component)
            + (weights["corr"] * corr_component)
            + (weights["constraint"] * constraint_component)
            + (weights["ml"] * ml_component)
            + (weights["anomaly"] * anomaly_component)
            + (weights["outlier"] * outlier_component)
        )
        drs_score = round(weighted_score * 100, 2)

        weak_columns = validation.get("weak_columns", [])
        weak_text = ", ".join(weak_columns[:8]) if weak_columns else "none"
        explanation = (
            f"Dynamic DRS = KS({ks_component:.2f})*{weights['ks']:.2f} + "
            f"Corr({corr_component:.2f})*{weights['corr']:.2f} + "
            f"Constraint({constraint_component:.2f})*{weights['constraint']:.2f} + "
            f"Anomaly({anomaly_component:.2f})*{weights['anomaly']:.2f} + "
            f"Outlier({outlier_component:.2f})*{weights['outlier']:.2f} + "
            f"ML({ml_component:.2f})*{weights['ml']:.2f}. "
            f"Weak columns: {weak_text}."
        )

        return {
            "score": drs_score,
            "components": {
                "ks_component": round(ks_component * 100, 2),
                "correlation_component": round(corr_component * 100, 2),
                "constraint_component": round(constraint_component * 100, 2),
                "anomaly_component": round(anomaly_component * 100, 2),
                "outlier_component": round(outlier_component * 100, 2),
                "ml_component": round(ml_component * 100, 2),
            },
            "weights": {k: round(v, 4) for k, v in weights.items()},
            "explanation": explanation,
        }

    def run(self, request: GenerateRequest) -> SynthesisResponse:
        run_id = str(uuid4())
        
        dataset_meta, real_df = self.dataset_service.get_dataset(request.dataset_id)
        dataset_name = Path(dataset_meta["file_name"]).stem
        model_dataset_key = f"{dataset_name}_{request.dataset_id}"
        logger.info("Pipeline run started | run_id=%s | dataset=%s", run_id, dataset_name)

        dataset_fp = self._dataset_fingerprint(request.dataset_id, real_df)
        profile = self._profile_cache.get(dataset_fp)
        if profile is None:
            profile = self.compute_budget_service.profile_dataset(real_df)
            if len(self._profile_cache) >= int(self.settings.profile_cache_size):
                self._profile_cache.pop(next(iter(self._profile_cache)))
            self._profile_cache[dataset_fp] = profile

        budget = self.compute_budget_service.build_budget(profile)
        if self.settings.enable_adaptive_budget:
            self.ctgan_service.settings.ctgan_epochs = int(budget.epochs)
            self.ctgan_service.settings.ctgan_batch_size = int(budget.batch_size)
            self.ctgan_service.settings.ctgan_max_train_rows = int(budget.max_train_rows)

        memory_cases = self.memory_service.query_similar(
            text=f"{dataset_name} drift weak columns constraints", top_k=5
        )

        historical_success = 0.5
        if memory_cases:
            passed_count = 0
            observed = 0
            for case in memory_cases:
                payload = case.get("payload", {}) if isinstance(case, dict) else {}
                validation = payload.get("validation", {}) if isinstance(payload, dict) else {}
                if isinstance(validation, dict) and "passed" in validation:
                    observed += 1
                    passed_count += 1 if bool(validation.get("passed")) else 0
            if observed > 0:
                historical_success = passed_count / observed

        constraints = self.constraint_confidence_service.generate_constraints(
            real_df=real_df,
            historical_success=historical_success,
        )
        constraints = [
            c
            for c in constraints
            if float(c.get("confidence", 0.0)) >= float(self.settings.constraint_min_confidence)
        ]

        strategy = self._strategy_cache.get(dataset_fp)
        if strategy is None:
            strategy = self._select_strategy(profile, constraints)
            if len(self._strategy_cache) >= int(self.settings.strategy_cache_size):
                self._strategy_cache.pop(next(iter(self._strategy_cache)))
            self._strategy_cache[dataset_fp] = strategy

        orchestrated = self.orchestrator.run(
            dataset_name=model_dataset_key,
            real_df=real_df,
            target_rows=request.target_rows,
            retrain=request.retrain,
            memory_cases=memory_cases,
        )

        synthetic_df: pd.DataFrame = orchestrated["synthetic_df"]
        hybrid_summary: dict[str, Any] = {"groups": [], "strategy": "ctgan"}
        if strategy.get("strategy") == "hybrid_grouped":
            synthetic_df, hybrid_summary = self.hybrid_generation_service.refine(
                real_df=real_df,
                synthetic_df=synthetic_df,
            )
            hybrid_summary["strategy"] = "hybrid_grouped"
        elif strategy.get("strategy") == "statistical":
            synthetic_df, hybrid_summary = self.hybrid_generation_service.refine(
                real_df=real_df,
                synthetic_df=synthetic_df,
            )
            hybrid_summary["strategy"] = "statistical_grouped"

        hard_constraints = [
            c
            for c in constraints
            if float(c.get("confidence", 0.0)) >= float(self.settings.hard_constraint_min_confidence)
        ]
        synthetic_df, enforcement_summary = self.constraint_enforcement_service.enforce(
            synthetic_df=synthetic_df,
            constraints=hard_constraints,
        )

        revalidation_output = self.orchestrator.validator_agent.run(
            real_df=real_df,
            synthetic_df=synthetic_df,
            memory_cases=memory_cases or [],
        )
        validation = revalidation_output["validation"]
        orchestrated["reasoning_trace"].extend(revalidation_output["trace"])
        orchestrated["agent_logs"].append(revalidation_output["agent_output"])

        quality_privacy = self.quality_privacy_service.evaluate(real_df=real_df, synthetic_df=synthetic_df)
        quality_score = float(quality_privacy.get("composite_score", 0.0))
        privacy_score = float((quality_privacy.get("privacy", {}) or {}).get("score", 0.0))
        mode_collapse = bool(((quality_privacy.get("realism", {}) or {}).get("mode_collapse", {}) or {}).get("detected", False))

        gates = {
            "quality_gate": quality_score >= float(self.settings.quality_min_score),
            "privacy_gate": privacy_score >= float(self.settings.privacy_min_score),
            "mode_collapse_gate": not mode_collapse,
        }
        validation["next_gen_quality"] = quality_privacy
        validation["safeguard_gates"] = gates
        validation["passed"] = bool(validation.get("passed", False) and all(gates.values()))

        drs = self._compute_drs(validation)
        debate_output = self.orchestrator.run_debate_and_critic(
            generation=orchestrated["generation"],
            validation=validation,
            drs_score=drs["score"],
        )
        critic = debate_output["critic"]

        agent_logs = orchestrated["agent_logs"] + [debate_output["agent_log"]]

        # Adaptive feedback: one-shot retry with retraining when initial verdict is reject.
        if critic["verdict"] == "REJECT" and not request.retrain:
            try:
                retry_orchestrated = self.orchestrator.run(
                    dataset_name=model_dataset_key,
                    real_df=real_df,
                    target_rows=request.target_rows,
                    retrain=True,
                    memory_cases=memory_cases,
                )
                retry_validation = retry_orchestrated["validation"]
                retry_drs = self._compute_drs(retry_validation)
                retry_debate = self.orchestrator.run_debate_and_critic(
                    generation=retry_orchestrated["generation"],
                    validation=retry_validation,
                    drs_score=retry_drs["score"],
                )
                retry_critic = retry_debate["critic"]

                improved = (retry_drs["score"] - drs["score"]) >= 5.0
                if retry_critic["verdict"] == "ACCEPT" or improved:
                    orchestrated = retry_orchestrated
                    synthetic_df = retry_orchestrated["synthetic_df"]
                    validation = retry_validation
                    drs = retry_drs
                    debate_output = retry_debate
                    critic = retry_critic
                    agent_logs = retry_orchestrated["agent_logs"] + [retry_debate["agent_log"]]
                    agent_logs.append(
                        {
                            "role": "orchestrator",
                            "decision": "ADAPTIVE_RETRY_APPLIED",
                            "reasoning": "Initial verdict was REJECT; applied one-shot retraining with constraints and selected improved run.",
                            "confidence": 0.88,
                        }
                    )
                else:
                    agent_logs.append(
                        {
                            "role": "orchestrator",
                            "decision": "ADAPTIVE_RETRY_SKIPPED",
                            "reasoning": "Retry did not improve quality enough; kept initial run for stability.",
                            "confidence": 0.8,
                        }
                    )
            except Exception as exc:
                logger.warning("Adaptive retry failed: %s", exc)
                agent_logs.append(
                    {
                        "role": "orchestrator",
                        "decision": "ADAPTIVE_RETRY_FAILED",
                        "reasoning": "Retry attempted but failed due to runtime issue. Returning stable initial run.",
                        "confidence": 0.7,
                    }
                )

        explainability_output = self.orchestrator.run_explainer(
            synthetic_df=synthetic_df,
            real_df=real_df,
            validation=validation,
            critic=critic,
        )
        explainability = explainability_output["explainability"]

        shadow_feedback: dict[str, Any] = {
            "enabled": bool(self.settings.enable_shadow_testing),
            "promotion": {"promoted": False},
        }
        if self.settings.enable_shadow_testing:
            shadow_feedback = self.adaptive_learning_service.record_outcome(
                run_id=run_id,
                strategy={
                    "route": strategy,
                    "budget": {
                        "epochs": budget.epochs,
                        "batch_size": budget.batch_size,
                        "max_train_rows": budget.max_train_rows,
                    },
                },
                quality_score=quality_score,
                privacy_score=privacy_score,
                passed=bool(critic.get("verdict") == "ACCEPT" and validation.get("passed", False)),
            )

        synthetic_path = Path(self.settings.synthetic_output_dir) / f"{run_id}_{dataset_name}_synthetic.csv"
        synthetic_df.to_csv(synthetic_path, index=False)

        reasoning_trace = orchestrated["reasoning_trace"] + debate_output["trace"] + explainability_output["trace"]
        agent_logs = agent_logs + [explainability_output["agent_output"]]

        if critic["verdict"] == "REJECT":
            self.memory_service.add_failure(
                case_id=run_id,
                text=f"Rejected run for {dataset_name}. DRS={drs['score']}. Weak={validation.get('weak_columns', [])}",
                payload={
                    "validation": validation,
                    "drs": drs,
                    "reasoning_trace": [step.__dict__ for step in reasoning_trace],
                },
            )
            self.ctgan_service.add_feedback_samples(dataset_name=model_dataset_key, failed_df=synthetic_df)
            # Stability mode: retraining loop is intentionally disabled.

        similar_cases = self.memory_service.query_similar(
            text=f"{dataset_name} validation quality drift weak columns", top_k=3
        )

        report: dict[str, Any] = {
            "run_id": run_id,
            "dataset": dataset_meta,
            "schema": orchestrated["schema"],
            "graph": orchestrated["graph"],
            "schema_insights": orchestrated["schema_insights"],
            "generation": orchestrated["generation"],
            "validation": validation,
            "drs": drs,
            "critic": critic,
            "debate": debate_output["debate"],
            "explainability": explainability,
            "reasoning_trace": [step.__dict__ for step in reasoning_trace],
            "agent_logs": agent_logs,
            "memory_matches": similar_cases,
            "dataset_profile": profile,
            "compute_budget": {
                "epochs": budget.epochs,
                "batch_size": budget.batch_size,
                "max_train_rows": budget.max_train_rows,
                "validation_depth": budget.validation_depth,
                "cache_key": budget.cache_key,
            },
            "strategy": strategy,
            "constraints": {
                "count": len(constraints),
                "hard_count": len(hard_constraints),
                "top": constraints[:20],
            },
            "hybrid": hybrid_summary,
            "enforcement": enforcement_summary,
            "quality_privacy": quality_privacy,
            "shadow_feedback": shadow_feedback,
            "synthetic_path": str(synthetic_path),
            "synthetic_preview": synthetic_df.head(20).to_dict(orient="records"),
        }
        self.report_service.save_report(run_id=run_id, report=report)

        response = SynthesisResponse(
            run_id=run_id,
            status="completed",
            dataset_id=request.dataset_id,
            dataset_name=dataset_name,
            synthetic_data=report["synthetic_preview"],
            drs_score=drs["score"],
            drs_breakdown=drs["components"],
            validation_metrics={
                "schema_insights": orchestrated["schema_insights"],
                "validation": validation,
                "memory_insights": similar_cases,
                "critic": critic,
                "dataset_profile": profile,
                "compute_budget": {
                    "epochs": budget.epochs,
                    "batch_size": budget.batch_size,
                    "max_train_rows": budget.max_train_rows,
                    "validation_depth": budget.validation_depth,
                },
                "strategy": strategy,
                "constraints": {
                    "count": len(constraints),
                    "hard_count": len(hard_constraints),
                    "top": constraints[:20],
                },
                "hybrid": hybrid_summary,
                "enforcement": enforcement_summary,
                "quality_privacy": quality_privacy,
                "shadow_feedback": shadow_feedback,
            },
            explanations=explainability,
            agent_logs=agent_logs,
        )

        logger.info("Pipeline run completed | run_id=%s | verdict=%s", run_id, critic["verdict"])
        return response

    def explain_row(self, run_id: str, row_id: int) -> RowExplainResponse:
        report = self.report_service.get_report(run_id)
        synthetic_path = report.get("synthetic_path")
        if not synthetic_path:
            raise FileNotFoundError("Synthetic dataset path not found in report.")

        synthetic_df = pd.read_csv(synthetic_path)
        explanation = self.orchestrator.explain_row(synthetic_df=synthetic_df, row_id=row_id)
        return RowExplainResponse(run_id=run_id, row_id=row_id, explanation=explanation)

    def get_agent_logs(self, run_id: str) -> list[dict[str, Any]]:
        report = self.report_service.get_report(run_id)
        return report.get("agent_logs", [])
