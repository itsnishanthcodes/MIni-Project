# 🔧 Constraint Discovery & Execution System

## Overview

This system automatically discovers, validates, and enforces real-world constraints on synthetic data. It uses statistical analysis and LLM-assisted pattern recognition to understand your data and generate constraints that keep synthetic data realistic.

### Key Capabilities

✅ **Automatic Discovery**
- Statistical analysis (min/max, types, uniqueness)
- LLM-based pattern recognition (Ollama or OpenAI)
- Relationship detection (correlations, dependencies)
- Business logic extraction

✅ **Intelligent Execution**
- Pre-generation hints for CTGAN
- Post-generation enforcement (clipping, rounding, validation)
- Type conversion (float → integer)
- Categorical restriction

✅ **Comprehensive Validation**
- Constraint violation detection
- DRS penalty calculation
- Human-reviewable JSON format
- Severity levels (HARD, SOFT, WARNING)

---

## 📋 Architecture

### Constraint Types

```
┌─ Type (int, float, categorical)
├─ Range (min, max)
├─ Categorical (allowed values)
├─ Unique (uniqueness requirement)
├─ Relationship (correlation between columns)
├─ Logical (IF-THEN business rules)
├─ Domain (domain-specific)
└─ Temporal (time-based)
```

### System Components

```
Input Data
    ↓
[ConstraintDiscoverer] ← Statistical + LLM Analysis
    ↓
ConstraintSet (JSON) ← Human-Reviewable
    ↓
[Pipeline Integration Layer]
    ├─ Pre-generation: Hints to CTGAN
    ├─ Post-generation: Hard Constraints
    └─ Validation: Detect Violations
    ↓
[ConstraintExecutor] ← Applies to DataFrame
    ↓
[ConstraintValidator] ← Detects Violations → DRS Penalty
    ↓
Enhanced Synthetic Data ✅
```

---

## 🚀 Quick Start

### Basic Usage

```python
from app.services.constraint_service import ConstraintService, LLMProvider
import pandas as pd

# 1. Create service
constraint_service = ConstraintService()

# 2. Load your data
real_df = pd.read_csv("data.csv")

# 3. Discover constraints (statistical only)
constraints = constraint_service.discover_constraints(real_df, use_llm=False)

# 4. Save for review
constraint_service.save_constraints(constraints, "my_dataset_constraints.json")

# 5. Apply to synthetic data
synthetic_df = generate_synthetic_data()  # Your generation function
constrained_df = constraint_service.apply_constraints(synthetic_df, constraints)

# 6. Validate
validation = constraint_service.validate_constraints(constrained_df, constraints)
print(f"Valid: {validation['is_valid']}")
print(f"Violations: {validation['violations']}")
print(f"Penalty: {validation['penalty']}")
```

### With LLM

```python
from app.services.constraint_service import ConstraintService, LLMProvider

# Create with Ollama (local)
llm = LLMProvider.create("ollama", model="mistral")
service = ConstraintService(llm_provider=llm)

# Or with OpenAI
llm = LLMProvider.create("openai", model="gpt-4", api_key="sk-...")
service = ConstraintService(llm_provider=llm)

# Discover with LLM-assisted constraints
constraints = service.discover_constraints(real_df, use_llm=True)
```

---

## 📊 Full Workflow Example

### Step-by-Step

```python
from app.integrations.constraint_pipeline import create_constraint_pipeline
from app.services.ctgan_service import CTGANService
import pandas as pd

# Setup
constraint_pipeline = create_constraint_pipeline()
ctgan = CTGANService()
real_df = pd.read_csv("my_data.csv")

# Option 1: Full automated workflow
result = constraint_pipeline.full_synthesis_workflow(
    real_df=real_df,
    ctgan_generator_fn=lambda hints: ctgan.generate_with_optional_training(
        real_df, "my_dataset", 1000, metadata_hints=hints
    )[1],
    dataset_name="my_dataset",
    use_llm=True
)

synthetic_df = result['synthetic_df']
constraints = result['constraints']
validation = result['validation']

print(f"✅ Generated {len(synthetic_df)} rows")
print(f"✅ Constraints applied: {len(constraints.constraints)}")
print(f"✅ Valid: {validation['is_valid']}")
```

### Step-by-Step Manual

```python
# Phase 1: Discover
prep = constraint_pipeline.prepare_constraints(
    real_df, 
    dataset_name="customers",
    use_llm=False  # Start without LLM
)
print(f"Found: {prep['metadata']}")

# Phase 2: Get hints for generation
hints = constraint_pipeline.get_generation_hints()

# Phase 3: Generate synthetic data
synthetic_df = ctgan.generate_with_optional_training(
    real_df, "customers", 1000,
    metadata_hints=hints  # Pass hints to CTGAN
)[1]

# Phase 4: Apply hard constraints
synthetic_df = constraint_pipeline.apply_post_generation_constraints(
    synthetic_df,
    hard_only=True  # Only enforce HARD constraints
)

# Phase 5: Validate
validation = constraint_pipeline.validate_and_penalize(synthetic_df)
print(f"Violations: {validation['violations']}")
print(f"DRS Penalty: {validation['penalty']}")
```

---

## 📝 Constraints JSON Format

Constraints are stored in JSON and are human-readable/editable:

```json
{
  "dataset_name": "customer_data",
  "constraints": [
    {
      "name": "type_age",
      "type": "type",
      "severity": "hard",
      "columns": ["age"],
      "description": "Column age should be integer",
      "params": {"type": "integer"},
      "source": "auto",
      "confidence": 1.0
    },
    {
      "name": "range_salary",
      "type": "range",
      "severity": "hard",
      "columns": ["salary"],
      "description": "Column salary should be between 20000 and 200000",
      "params": {"min": 20000, "max": 200000},
      "source": "auto",
      "confidence": 1.0
    },
    {
      "name": "categorical_department",
      "type": "categorical",
      "severity": "hard",
      "columns": ["department"],
      "description": "Column department can only take values: ['Sales', 'Marketing', 'IT']",
      "params": {"allowed_values": ["Sales", "Marketing", "IT"]},
      "source": "auto",
      "confidence": 1.0
    },
    {
      "name": "corr_salary_experience",
      "type": "relationship",
      "severity": "soft",
      "columns": ["salary", "experience"],
      "description": "Strong correlation 0.82 between salary and experience",
      "params": {"correlation": 0.82, "pvalue": 0.001},
      "source": "auto",
      "confidence": 0.9
    },
    {
      "name": "salary_over_minimum_wage",
      "type": "logical",
      "severity": "soft",
      "columns": ["salary"],
      "description": "Salary should always be above minimum wage threshold",
      "params": {"rule": "salary > 15000"},
      "source": "llm",
      "confidence": 0.85
    }
  ],
  "created_at": "2026-03-27T10:30:00",
  "llm_model": "OllamaProvider",
  "notes": "Auto-discovered constraints from customer dataset"
}
```

### Constraint Types Explained

| Type | Use Case | Example |
|------|----------|---------|
| **type** | Enforce data types | age must be integer |
| **range** | Set numeric bounds | salary 20k-200k |
| **categorical** | Restrict to allowed values | department in ['Sales', 'IT'] |
| **unique** | Enforce uniqueness | email must be unique |
| **relationship** | Maintain correlations | salary ≈ 0.8 × experience |
| **logical** | Business rules | IF age > 65 THEN retired = true |
| **domain** | Domain logic | email must contain "@" |
| **temporal** | Time constraints | hire_date ≤ today |

### Severity Levels

| Severity | Behavior |
|----------|----------|
| **HARD** | Must enforce. Violations are errors. 50% penalty per violation. |
| **SOFT** | Prefer to enforce. Violations reduce DRS. 20% penalty per violation. |
| **WARNING** | Log violations but don't fail. No penalty. |

---

## 🔌 Integration with SynthesisPipeline

### Adding to Existing Pipeline

```python
# In your pipeline.py
from app.integrations.constraint_pipeline import create_constraint_pipeline

class SynthesisPipeline:
    def __init__(self):
        self.constraint_pipeline = create_constraint_pipeline()
        self.ctgan = CTGANService()
        self.validator = ValidationService()
    
    def synthesize(self, real_df, dataset_name):
        # Step 1: Prepare constraints
        prep = self.constraint_pipeline.prepare_constraints(
            real_df, dataset_name
        )
        
        # Step 2: Get generation hints
        hints = self.constraint_pipeline.get_generation_hints()
        
        # Step 3: Generate with hints
        synthetic_df = self.ctgan.generate_with_optional_training(
            real_df, dataset_name, len(real_df),
            metadata_hints=hints  # Pass hints
        )[1]
        
        # Step 4: Apply hard constraints
        synthetic_df = self.constraint_pipeline.apply_post_generation_constraints(
            synthetic_df, hard_only=True
        )
        
        # Step 5: Validation returns penalty
        validation = self.constraint_pipeline.validate_and_penalize(synthetic_df)
        
        return {
            "synthetic_df": synthetic_df,
            "constraint_penalty": validation["penalty"],
            "validation_valid": validation["is_valid"],
        }
```

### DRS Integration

The constraint violation penalty is automatically included in DRS calculation:

```python
# In ValidationService.validate()
constraint_violations, constraint_penalty = validator.validate_constraints(
    synthetic_df, constraints
)

# Added to DRS components
drs_score = np.mean([
    distribution_similarity,
    correlation_score,
    realism_score,
    quality_score,
    constraint_score,  # ← NEW: Can be (1.0 - constraint_penalty)
    anomaly_score,
    outlier_score,
    ml_utility_score
])
```

---

## 🛠️ Advanced Usage

### Custom Constraints

Add human-defined constraints to the JSON:

```python
from app.services.constraint_service import Constraint, ConstraintType, ConstraintSeverity

# Create custom constraint
custom = Constraint(
    name="business_rule_premium_members",
    type=ConstraintType.LOGICAL,
    severity=ConstraintSeverity.HARD,
    columns=["member_type", "annual_spending"],
    description="Premium members must have annual_spending > 5000",
    params={"rule": "IF member_type='premium' THEN annual_spending > 5000"},
    source="human",
    confidence=1.0
)

# Add to constraints
constraints.constraints.append(custom)

# Save updated
constraint_service.save_constraints(constraints)
```

### Conditional Constraints

Use the logical constraint type for IF-THEN patterns:

```json
{
  "name": "retirement_rule",
  "type": "logical",
  "columns": ["age", "retirement_status"],
  "params": {
    "rule": "IF age >= 65 THEN retirement_status = 'retired'"
  }
}
```

### Relationship Preservation

Constraints automatically detect and preserve correlations:

```python
# Relationships discovered automatically
result = service.discover_constraints(real_df, use_llm=False)

# See relationships
for c in result.constraints:
    if c.type == ConstraintType.RELATIONSHIP:
        print(f"{c.columns[0]} ↔ {c.columns[1]}: {c.params['correlation']:.2f}")
```

---

## 📊 Monitoring & Debugging

### Inspect Constraints

```python
# Load saved constraints
constraints = service.load_constraints("path/to/constraints.json")

# Get metadata
metadata = service.get_constraint_metadata(constraints)
print(f"Total: {metadata['total_constraints']}")
print(f"By type: {metadata['by_type']}")
print(f"By severity: {metadata['by_severity']}")
print(f"Avg confidence: {metadata['avg_confidence']:.2f}")

# Inspect individual constraints
for c in constraints.constraints[:5]:
    print(f"{c.name}: {c.type} on {c.columns}")
```

### Validation Report

```python
validation = service.validate_constraints(synthetic_df, constraints)

print(f"Valid: {validation['is_valid']}")
print(f"Violations: {validation['total_violations']}")
print(f"Penalty: {validation['penalty']:.3f}")

for v in validation['violations']:
    print(f"  - {v['constraint']}: {v['rate']*100:.1f}% ({v['count']} rows)")
    print(f"    {v['details']}")
```

### Debugging Failed Constraints

```python
# Check which constraint caused penalty
violations, penalty = validator.validate(synthetic_df, constraints)

# Filter by severity
hard_violations = [v for v in violations if v.severity == ConstraintSeverity.HARD]
soft_violations = [v for v in violations if v.severity == ConstraintSeverity.SOFT]

print(f"Hard violations (must fix): {len(hard_violations)}")
print(f"Soft violations (preferred): {len(soft_violations)}")

# Sample violating values
for v in violations[:3]:
    print(f"\n{v.constraint_name}:")
    print(f"  Samples: {v.sample_values[:5]}")
```

---

## ⚙️ Configuration

### LLM Setup

**Ollama (Local, Free)**
```python
from app.services.constraint_service import LLMProvider

llm = LLMProvider.create(
    provider="ollama",
    model="mistral"  # or "llama2", "neural-chat", etc.
)
```

**OpenAI (Cloud)**
```python
llm = LLMProvider.create(
    provider="openai",
    model="gpt-4",
    api_key="sk-..."  # Or use env var OPENAI_API_KEY
)
```

### Environment Variables

```bash
# .env
OPENAI_API_KEY=sk-...
OLLAMA_BASE_URL=http://localhost:11434

# Or in Python
import os
os.environ["OPENAI_API_KEY"] = "sk-..."
```

---

## 📈 Performance Notes

| Operation | Time | Scale |
|-----------|------|-------|
| **Discovery (statistical)** | <1s | 100k rows |
| **Discovery (+ LLM)** | 5-30s | 100k rows |
| **Apply constraints** | <100ms | 100k rows |
| **Validate constraints** | <500ms | 100k rows |
| **Save/Load constraints** | <100ms | - |

### Optimization Tips

1. **Reuse constraints** - Discover once, reuse for multiple generations
2. **Cache constraints** - Constraints are JSON, store in DB/cache layer
3. **Control sample size** - Discovery uses only 5 sample rows (configurable)
4. **Batch validation** - Validate multiple batches in parallel
5. **Lazy LLM** - Only use LLM for first-time discovery, not every run

---

## 🔍 Troubleshooting

### Problem: LLM not generating constraints

**Solution:**
```python
# Check LLM connectivity
response = llm.query("Say 'test'")
if not response:
    print("LLM not responding")
    
# Fall back to statistical
constraints = service.discover_constraints(df, use_llm=False)
```

### Problem: Constraints too strict

**Solution:**
```python
# Change severity or modify confidence
for c in constraints.constraints:
    if c.source == "llm":
        c.severity = ConstraintSeverity.SOFT  # Less strict

# Or remove constraints with low confidence
constraints.constraints = [
    c for c in constraints.constraints 
    if c.confidence > 0.7
]
```

### Problem: Violations not detected

**Solution:**
```python
# Validate individual constraint
v = validator._check_constraint(synthetic_df, constraint)
if v:
    print(f"Violation: {v.violation_rate*100:.1f}%")
else:
    print("No violation detected for this constraint")
    
# Check constraint parameters
print(constraint.params)
```

---

## 🎓 Examples

### Example 1: Customer Dataset

```python
# Real data: customer_id, age, salary, department
real_df = pd.read_csv("customers.csv")

# Discover constraints
constraints = service.discover_constraints(real_df, use_llm=True)

# Result:
# - age: type=integer, range=[18-80]
# - salary: range=[20000-200000], correlation with experience=0.82
# - department: categorical=["Sales", "IT", "HR", "Finance"]
# - customer_id: unique=true
```

### Example 2: Time Series

```python
# Data: date, value, moving_avg
# LLM discovers:
# - date: temporal, monotonic increasing
# - value: numeric, range-dependent on date
# - moving_avg: derived column, smooth relationship to value
```

### Example 3: Multi-constraint Business Logic

```python
# E-commerce transactions
# Auto-discovered + human-added constraints:
# 1. quantity > 0 AND price > 0
# 2. total_price ≈ quantity * price (with ±2% tolerance)
# 3. shipping_cost = 0 IF total_price > 100
# 4. IF international THEN shipping_cost > 15
```

---

## 📚 API Reference

### ConstraintService

```python
class ConstraintService:
    def discover_constraints(df, use_llm=True) -> ConstraintSet
    def apply_constraints(df, constraints, hard_only=False) -> DataFrame
    def validate_constraints(df, constraints) -> dict
    def save_constraints(constraints, name) -> Path
    def load_constraints(filepath) -> ConstraintSet
    def get_constraint_metadata(constraints) -> dict
```

### ConstraintPipelineIntegration

```python
class ConstraintPipelineIntegration:
    def prepare_constraints(df, dataset_name, use_llm=True) -> dict
    def get_generation_hints(constraints=None) -> dict
    def apply_post_generation_constraints(df, constraints, hard_only=True) -> DataFrame
    def validate_and_penalize(df, constraints) -> dict
    def full_synthesis_workflow(df, generator_fn, dataset_name, use_llm=True) -> dict
```

### LLMProvider

```python
class LLMProvider:
    @staticmethod
    def create(provider: str, model: str = "", api_key: str = "") -> LLMProvider
    def query(prompt: str) -> str
```

---

## 🎯 Next Steps

1. ✅ **Try basic discovery**: Run `service.discover_constraints(your_data)`
2. ✅ **Review constraints**: Open generated JSON, edit if needed
3. ✅ **Test application**: `service.apply_constraints(synthetic_data, constraints)`
4. ✅ **Integrate with pipeline**: Use in `SynthesisPipeline.synthesize()`
5. ✅ **Monitor DRS**: Track constraint penalties in validation

---

**Status**: ✅ Production-Ready
**Version**: 1.0
**Last Updated**: 2026-03-27
