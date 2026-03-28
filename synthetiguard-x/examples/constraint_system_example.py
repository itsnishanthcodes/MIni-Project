#!/usr/bin/env python3
"""
Example: Constraint Discovery and Enforcement
============================================

This script demonstrates how to:
1. Discover constraints from real data
2. Apply constraints to synthetic data
3. Validate and measure constraint compliance

Run with: python examples/constraint_example.py
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

# Setup logging
logging.basicConfig(
    level=logging.INFO, 
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_sample_data():
    """Generate realistic sample dataset."""
    np.random.seed(42)
    n = 500
    
    return pd.DataFrame({
        "age": np.random.normal(40, 15, n).astype(int).clip(18, 80),
        "salary": np.random.normal(70000, 25000, n).astype(int).clip(25000, 250000),
        "experience": np.random.normal(12, 8, n).astype(int).clip(0, 50),
        "department": np.random.choice(["Sales", "IT", "HR", "Finance"], n),
        "is_manager": np.random.choice([True, False], n, p=[0.2, 0.8]),
        "satisfaction": np.random.choice([1, 2, 3, 4, 5], n),
    })


def example_1_basic_discovery():
    """Example 1: Basic statistical constraint discovery."""
    print("\n" + "=" * 70)
    print("EXAMPLE 1: Basic Constraint Discovery (Statistical Only)")
    print("=" * 70)
    
    try:
        from app.services.constraint_service import ConstraintService
        
        # Create sample data
        real_df = create_sample_data()
        print(f"\n✓ Created sample data: {real_df.shape}")
        print(real_df.head())
        
        # Discover constraints (no LLM)
        service = ConstraintService()
        constraints = service.discover_constraints(real_df, use_llm=False)
        
        print(f"\n✓ Discovered {len(constraints.constraints)} constraints:")
        for c in constraints.constraints[:10]:
            print(f"  - {c.name}: {c.type.value} on {c.columns}")
            if c.params:
                print(f"    Params: {c.params}")
        
        # Get metadata
        metadata = service.get_constraint_metadata(constraints)
        print(f"\n✓ Metadata:")
        print(f"  Total constraints: {metadata['total_constraints']}")
        print(f"  By type: {metadata['by_type']}")
        print(f"  By severity: {metadata['by_severity']}")
        
        # Save
        saved_path = service.save_constraints(constraints, "example_1_constraints.json")
        print(f"\n✓ Saved to: {saved_path}")
        
    except Exception as e:
        logger.error(f"Example 1 failed: {e}", exc_info=True)


def example_2_discovery_with_llm():
    """Example 2: Discovery with LLM (if available)."""
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Constraint Discovery with LLM")
    print("=" * 70)
    
    try:
        from app.services.constraint_service import ConstraintService, LLMProvider
        
        real_df = create_sample_data()
        
        # Try to create LLM provider (Ollama)
        try:
            print("\n📡 Attempting to connect to Ollama (localhost:11434)...")
            llm = LLMProvider.create("ollama", model="mistral")
            service = ConstraintService(llm_provider=llm)
            use_llm = True
            print("✓ Ollama connected")
        except Exception as e:
            print(f"⚠️  Ollama not available: {e}")
            print("   Falling back to statistical only...")
            service = ConstraintService()
            use_llm = False
            
        # Discover with LLM if available
        constraints = service.discover_constraints(real_df, use_llm=use_llm)
        
        # Show LLM-discovered constraints
        llm_constraints = [c for c in constraints.constraints if c.source == "llm"]
        if llm_constraints:
            print(f"\n✓ LLM discovered {len(llm_constraints)} business logic constraints:")
            for c in llm_constraints[:5]:
                print(f"  - {c.name}: {c.description}")
                print(f"    Rule: {c.params.get('rule', 'N/A')}")
        else:
            print("\n✓ No LLM constraints (using statistical only)")
        
    except Exception as e:
        logger.error(f"Example 2 failed: {e}", exc_info=True)


def example_3_constraint_application():
    """Example 3: Apply constraints to synthetic data."""
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Apply Constraints to Synthetic Data")
    print("=" * 70)
    
    try:
        from app.services.constraint_service import ConstraintService
        
        # Create data
        real_df = create_sample_data()
        service = ConstraintService()
        
        # Discover constraints
        constraints = service.discover_constraints(real_df, use_llm=False)
        print(f"\n✓ Discovered {len(constraints.constraints)} constraints")
        
        # Create synthetic data with violations
        synthetic_df = pd.DataFrame({
            "age": np.random.uniform(10, 150, 100),  # Some out of bounds
            "salary": np.random.uniform(0, 500000, 100),  # Some too high
            "experience": np.random.uniform(-5, 60, 100),  # Some negative
            "department": np.random.choice(["Sales", "IT", "HR", "Finance", "Unknown"], 100),
            "is_manager": np.random.choice([True, False], 100),
            "satisfaction": np.random.uniform(0, 10, 100),  # Some out of 1-5 range
        })
        
        print(f"\n✓ Created synthetic data with violations: {synthetic_df.shape}")
        print(f"  Age range: [{synthetic_df['age'].min():.1f}, {synthetic_df['age'].max():.1f}]")
        print(f"  Salary range: [{synthetic_df['salary'].min():.1f}, {synthetic_df['salary'].max():.1f}]")
        print(f"  Experience range: [{synthetic_df['experience'].min():.1f}, {synthetic_df['experience'].max():.1f}]")
        
        # Apply constraints
        constrained_df = service.apply_constraints(synthetic_df, constraints, hard_only=True)
        
        print(f"\n✓ Applied constraints")
        print(f"  Age range: [{constrained_df['age'].min():.1f}, {constrained_df['age'].max():.1f}]")
        print(f"  Salary range: [{constrained_df['salary'].min():.1f}, {constrained_df['salary'].max():.1f}]")
        print(f"  Experience range: [{constrained_df['experience'].min():.1f}, {constrained_df['experience'].max():.1f}]")
        
    except Exception as e:
        logger.error(f"Example 3 failed: {e}", exc_info=True)


def example_4_constraint_validation():
    """Example 4: Validate and measure constraint compliance."""
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Constraint Validation & Penalty Calculation")
    print("=" * 70)
    
    try:
        from app.services.constraint_service import ConstraintService
        
        # Create data
        real_df = create_sample_data()
        service = ConstraintService()
        
        # Discover
        constraints = service.discover_constraints(real_df, use_llm=False)
        
        # Create synthetic with some violations
        synthetic_df = real_df.copy()
        
        # Introduce violations
        synthetic_df.loc[:50, "age"] = synthetic_df.loc[:50, "age"] + 50  # Too old
        synthetic_df.loc[:20, "salary"] = synthetic_df.loc[:20, "salary"] - 100000  # Too low
        
        print(f"\n✓ Created synthetic data with intentional violations")
        print(f"  - 50 age violations (above max)")
        print(f"  - 20 salary violations (below min)")
        
        # Validate
        validation = service.validate_constraints(synthetic_df, constraints)
        
        print(f"\n✓ Validation Results:")
        print(f"  Valid: {validation['is_valid']}")
        print(f"  Total Violations: {validation['total_violations']}")
        print(f"  DRS Penalty: {validation['penalty']:.4f}")
        
        if validation['violations']:
            print(f"\n  Violations Detected:")
            for v in validation['violations'][:5]:
                print(f"    - {v['constraint']}")
                print(f"      {v['details']}")
                print(f"      Rate: {v['rate']*100:.1f}% ({v['count']} rows)")
        
    except Exception as e:
        logger.error(f"Example 4 failed: {e}", exc_info=True)


def example_5_custom_constraints():
    """Example 5: Add and use custom human-defined constraints."""
    print("\n" + "=" * 70)
    print("EXAMPLE 5: Custom Human-Defined Constraints")
    print("=" * 70)
    
    try:
        from app.services.constraint_service import (
            ConstraintService,
            Constraint,
            ConstraintType,
            ConstraintSeverity,
        )
        
        real_df = create_sample_data()
        service = ConstraintService()
        
        # Discover auto constraints
        constraints = service.discover_constraints(real_df, use_llm=False)
        
        # Add custom business logic constraints
        custom_constraints = [
            Constraint(
                name="manager_salary_rule",
                type=ConstraintType.LOGICAL,
                severity=ConstraintSeverity.HARD,
                columns=["is_manager", "salary"],
                description="Managers should earn more than non-managers",
                params={"rule": "IF is_manager=True THEN salary > 80000"},
                source="human",
                confidence=1.0,
            ),
            Constraint(
                name="experience_salary_correlation",
                type=ConstraintType.RELATIONSHIP,
                severity=ConstraintSeverity.SOFT,
                columns=["experience", "salary"],
                description="Experience should correlate with salary",
                params={"correlation": 0.70, "pvalue": 0.001},
                source="human",
                confidence=1.0,
            ),
        ]
        
        for c in custom_constraints:
            constraints.constraints.append(c)
        
        print(f"\n✓ Added {len(custom_constraints)} custom constraints")
        print(f"  Total constraints now: {len(constraints.constraints)}")
        
        # Save
        saved_path = service.save_constraints(constraints, "example_5_with_custom.json")
        print(f"\n✓ Saved with custom constraints to: {saved_path}")
        
    except Exception as e:
        logger.error(f"Example 5 failed: {e}", exc_info=True)


def example_6_pipeline_integration():
    """Example 6: Full pipeline workflow."""
    print("\n" + "=" * 70)
    print("EXAMPLE 6: Full Pipeline Workflow")
    print("=" * 70)
    
    try:
        from app.integrations.constraint_pipeline import create_constraint_pipeline
        from app.services.ctgan_service import CTGANService
        
        # Setup
        real_df = create_sample_data()
        real_df.name = "employee_data"
        
        constraint_pipeline = create_constraint_pipeline()
        
        print(f"\n✓ Starting full workflow with {len(real_df)} rows")
        
        # Phase 1: Prepare constraints
        print("\n[Phase 1] Discovering constraints...")
        prep = constraint_pipeline.prepare_constraints(
            real_df,
            dataset_name="employees",
            use_llm=False,
        )
        print(f"  Found {len(prep['metadata'].get('by_type', {}))} constraint types")
        
        # Phase 2: Get hints
        print("\n[Phase 2] Generating generation hints...")
        hints = constraint_pipeline.get_generation_hints(prep["constraints"])
        print(f"  Column bounds: {len(hints.get('column_bounds', {}))}")
        print(f"  Relationship hints: {len(hints.get('relationships', []))}")
        
        # Phase 3: Generate synthetic (mock)
        print("\n[Phase 3] Generating synthetic data...")
        synthetic_df = real_df.sample(n=len(real_df), replace=True).reset_index(drop=True)
        synthetic_df = synthetic_df.assign(
            age=synthetic_df["age"] + np.random.normal(0, 2, len(synthetic_df))
        )
        print(f"  Generated {len(synthetic_df)} rows")
        
        # Phase 4: Apply constraints
        print("\n[Phase 4] Applying constraints...")
        synthetic_df = constraint_pipeline.apply_post_generation_constraints(
            synthetic_df,
            constraints=prep["constraints"],
            hard_only=False,
        )
        
        # Phase 5: Validate
        print("\n[Phase 5] Validating...")
        validation = constraint_pipeline.validate_and_penalize(
            synthetic_df,
            constraints=prep["constraints"],
        )
        print(f"  Valid: {validation['is_valid']}")
        print(f"  Violations: {validation['total_violations']}")
        print(f"  Penalty: {validation['penalty']:.4f}")
        
        print("\n✓ Workflow complete!")
        
    except Exception as e:
        logger.error(f"Example 6 failed: {e}", exc_info=True)


def main():
    """Run all examples."""
    print("\n\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 15 + "CONSTRAINT SYSTEM EXAMPLES" + " " * 27 + "║")
    print("╚" + "=" * 68 + "╝")
    
    examples = [
        ("Basic Discovery", example_1_basic_discovery),
        ("LLM-Assisted Discovery", example_2_discovery_with_llm),
        ("Constraint Application", example_3_constraint_application),
        ("Validation & Penalties", example_4_constraint_validation),
        ("Custom Constraints", example_5_custom_constraints),
        ("Full Pipeline", example_6_pipeline_integration),
    ]
    
    for i, (name, func) in enumerate(examples, 1):
        try:
            func()
        except Exception as e:
            logger.error(f"Example {i} ({name}) failed: {e}")
    
    print("\n\n" + "=" * 70)
    print("✅ ALL EXAMPLES COMPLETED")
    print("=" * 70)
    print("\nNext steps:")
    print("1. Review generated constraint JSON files")
    print("2. Try with your own data:")
    print("   from app.services.constraint_service import ConstraintService")
    print("   service = ConstraintService()")
    print("   constraints = service.discover_constraints(your_df)")
    print("3. Check docs/CONSTRAINT_SYSTEM_GUIDE.md for detailed info")


if __name__ == "__main__":
    main()
