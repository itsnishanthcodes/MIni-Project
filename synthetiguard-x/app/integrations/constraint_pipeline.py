"""
Pipeline Integration for Constraint-Based Synthetic Data Generation.

This module integrates the ConstraintService with the SynthesisPipeline,
enabling automatic constraint discovery and enforcement during synthesis.

Workflow:
1. DISCOVERY: Analyze real dataset to discover constraints
2. PRE-GEN: Pass constraints as metadata to CTGAN (hints)
3. POST-GEN: Apply hard constraints to synthetic data
4. VALIDATION: Check compliance and penalize DRS for violations
"""

from __future__ import annotations

import logging
from typing import Any, Optional

import pandas as pd

logger = logging.getLogger(__name__)


class ConstraintPipelineIntegration:
    """Orchestrates constraint discovery and enforcement in synthesis pipeline."""

    def __init__(self, constraint_service=None, validation_service=None):
        """
        Initialize pipeline integration.

        Args:
            constraint_service: ConstraintService instance
            validation_service: ValidationService instance (for DRS integration)
        """
        self.constraint_service = constraint_service
        self.validation_service = validation_service
        self.current_constraints = None

    def prepare_constraints(
        self,
        real_df: pd.DataFrame,
        dataset_name: str = "default",
        use_llm: bool = True,
    ) -> dict[str, Any]:
        """
        Phase 1: Discover and prepare constraints from real data.

        Returns:
            - constraints: ConstraintSet object
            - metadata: Human-readable metadata
            - saved_path: Where constraints were saved
        """
        if not self.constraint_service:
            logger.warning("ConstraintService not configured, skipping constraint discovery")
            return {
                "constraints": None,
                "metadata": {},
                "saved_path": None,
            }

        logger.info(f"📋 Discovering constraints for dataset: {dataset_name}")

        # Phase 1: Discovery
        constraints = self.constraint_service.discover_constraints(real_df, use_llm=use_llm)
        self.current_constraints = constraints

        # Metadata
        metadata = self.constraint_service.get_constraint_metadata(constraints)
        logger.info(f"  Found {len(constraints.constraints)} constraints")
        logger.info(f"  - By type: {metadata['by_type']}")
        logger.info(f"  - By severity: {metadata['by_severity']}")
        logger.info(f"  - Average confidence: {metadata['avg_confidence']:.2f}")

        # Save for reference
        saved_path = self.constraint_service.save_constraints(constraints, f"{dataset_name}_constraints.json")

        return {
            "constraints": constraints,
            "metadata": metadata,
            "saved_path": saved_path,
        }

    def get_generation_hints(self, constraints=None) -> dict[str, Any]:
        """
        Phase 2: Extract hints for CTGAN pre-generation.

        These are soft guidance that can help CTGAN generate more realistic data.
        """
        constraints = constraints or self.current_constraints
        if not constraints:
            return {}

        hints = {
            "column_bounds": {},
            "column_types": {},
            "relationships": [],
        }

        for constraint in constraints.constraints:
            if constraint.type.value == "range":
                col = constraint.columns[0]
                hints["column_bounds"][col] = {
                    "min": constraint.params.get("min"),
                    "max": constraint.params.get("max"),
                }

            elif constraint.type.value == "type":
                col = constraint.columns[0]
                hints["column_types"][col] = constraint.params.get("type")

            elif constraint.type.value == "relationship":
                hints["relationships"].append(
                    {
                        "columns": constraint.columns,
                        "correlation": constraint.params.get("correlation"),
                    }
                )

        logger.info(f"✨ Generated {len(hints['column_bounds'])} bound hints, {len(hints['relationships'])} relationship hints")
        return hints

    def apply_post_generation_constraints(
        self,
        synthetic_df: pd.DataFrame,
        constraints=None,
        hard_only: bool = True,
    ) -> pd.DataFrame:
        """
        Phase 3: Apply constraints to synthetic data post-generation.

        Args:
            synthetic_df: Generated synthetic data
            constraints: ConstraintSet to apply
            hard_only: Only apply HARD constraints (mandatory)

        Returns:
            DataFrame with constraints applied
        """
        constraints = constraints or self.current_constraints
        if not constraints or not self.constraint_service:
            return synthetic_df

        logger.info(f"🔧 Applying {len(constraints.constraints)} constraints to {len(synthetic_df)} rows")

        # Apply constraints
        constrained_df = self.constraint_service.apply_constraints(
            synthetic_df, constraints, hard_only=hard_only
        )

        return constrained_df

    def validate_and_penalize(
        self,
        synthetic_df: pd.DataFrame,
        constraints=None,
    ) -> dict[str, Any]:
        """
        Phase 4: Validate constraints and compute DRS penalty.

        Returns:
            {
                "violations": [...],
                "penalty": 0.0-1.0,
                "is_valid": bool,
            }
        """
        constraints = constraints or self.current_constraints
        if not constraints or not self.constraint_service:
            return {
                "violations": [],
                "penalty": 0.0,
                "is_valid": True,
            }

        logger.info(f"✔️  Validating constraints on synthetic data")

        validation_result = self.constraint_service.validate_constraints(synthetic_df, constraints)

        if validation_result["total_violations"] > 0:
            logger.warning(f"  ⚠️  Found {validation_result['total_violations']} violations")
            for v in validation_result["violations"][:3]:  # Show first 3
                logger.warning(f"    - {v['constraint']}: {v['details']}")
        else:
            logger.info("  ✅ No violations detected")

        return validation_result

    def full_synthesis_workflow(
        self,
        real_df: pd.DataFrame,
        ctgan_generator_fn,  # Function that takes hints and returns synthetic_df
        dataset_name: str = "default",
        use_llm: bool = True,
    ) -> dict[str, Any]:
        """
        Complete workflow: Discover → Generate → Constrain → Validate.

        Args:
            real_df: Real dataset
            ctgan_generator_fn: Function like generator(hints) -> synthetic_df
            dataset_name: Name for saving constraints
            use_llm: Whether to use LLM for discovery

        Returns:
            Complete result with constraints, synthetic data, and validation
        """
        logger.info("=" * 70)
        logger.info("🎯 CONSTRAINT-BASED SYNTHESIS WORKFLOW")
        logger.info("=" * 70)

        # Phase 1: Discovery
        logger.info("\n[1/4] DISCOVERY PHASE")
        prep_result = self.prepare_constraints(real_df, dataset_name, use_llm=use_llm)
        constraints = prep_result["constraints"]

        # Phase 2: Generation hints
        logger.info("\n[2/4] GENERATION PHASE")
        hints = self.get_generation_hints(constraints)
        synthetic_df = ctgan_generator_fn(hints) if constraints else ctgan_generator_fn(None)
        logger.info(f"  Generated {len(synthetic_df)} synthetic rows")

        # Phase 3: Apply constraints
        logger.info("\n[3/4] CONSTRAINT APPLICATION PHASE")
        synthetic_df = self.apply_post_generation_constraints(synthetic_df, constraints)

        # Phase 4: Validate
        logger.info("\n[4/4] VALIDATION PHASE")
        validation = self.validate_and_penalize(synthetic_df, constraints)

        logger.info("=" * 70)
        logger.info(f"✅ WORKFLOW COMPLETE - {'PASSED' if validation['is_valid'] else 'FAILED'}")
        logger.info("=" * 70)

        return {
            "synthetic_df": synthetic_df,
            "constraints": constraints,
            "hints": hints,
            "validation": validation,
            "metadata": prep_result["metadata"],
            "saved_path": prep_result["saved_path"],
        }


# ============================================================================
# QUICK INTEGRATION HELPER
# ============================================================================


def create_constraint_pipeline(
    constraint_service=None,
    validation_service=None,
) -> ConstraintPipelineIntegration:
    """Factory to create pipeline integration with services."""
    if not constraint_service:
        try:
            from app.services.constraint_service import ConstraintService

            constraint_service = ConstraintService()
        except ImportError:
            logger.warning("Could not import ConstraintService")

    if not validation_service:
        try:
            from app.services.validation_service import ValidationService

            validation_service = ValidationService()
        except ImportError:
            logger.warning("Could not import ValidationService")

    return ConstraintPipelineIntegration(constraint_service, validation_service)
