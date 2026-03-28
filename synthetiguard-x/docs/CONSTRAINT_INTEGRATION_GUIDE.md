# 🔌 Integration Guide: Adding Constraints to Your Pipeline

## Quick Integration (5 minutes)

### Step 1: Import the Integration Layer

```python
# In your app/workflows/pipeline.py

from app.integrations.constraint_pipeline import create_constraint_pipeline
from app.services.ctgan_service import CTGANService
```

### Step 2: Add to SynthesisPipeline Init

```python
class SynthesisPipeline:
    def __init__(self):
        self.constraint_pipeline = create_constraint_pipeline()
        self.ctgan = CTGANService()
        # ... rest of init
```

### Step 3: Update synthesize() Method

```python
def synthesize(self, real_df: pd.DataFrame, dataset_name: str) -> dict:
    """Synthesize with constraint discovery and enforcement."""
    
    # NEW: Step 1 - Discover constraints
    prep_result = self.constraint_pipeline.prepare_constraints(
        real_df,
        dataset_name=dataset_name,
        use_llm=False  # Set to True if LLM is available
    )
    constraints = prep_result["constraints"]
    
    # NEW: Step 2 - Get generation hints
    hints = self.constraint_pipeline.get_generation_hints(constraints)
    
    # MODIFIED: Step 3 - Generate with hints
    synthetic_df, _ = self.ctgan.generate_with_optional_training(
        real_df,
        dataset_name,
        len(real_df),
        metadata_hints=hints  # ← NEW: Pass hints
    )
    
    # NEW: Step 4 - Apply hard constraints post-generation
    synthetic_df = self.constraint_pipeline.apply_post_generation_constraints(
        synthetic_df,
        constraints=constraints,
        hard_only=True  # Only enforce HARD constraints
    )
    
    # NEW: Step 5 - Validate constraints (affects DRS)
    validation = self.constraint_pipeline.validate_and_penalize(
        synthetic_df,
        constraints=constraints
    )
    
    return {
        "synthetic_df": synthetic_df,
        "constraints": constraints,
        "constraint_penalty": validation["penalty"],
        "constraint_valid": validation["is_valid"],
        # ... rest of result
    }
```

---

## Step-by-Step Integration

### Phase 1A: Optional LLM Setup

If you want to use LLM for discovery:

```python
# Option 1: Ollama (local, free)
from app.services.constraint_service import LLMProvider

llm = LLMProvider.create("ollama", model="mistral")
constraint_pipeline = ConstraintPipeline(llm_provider=llm)

# Option 2: OpenAI (cloud, requires API key)
llm = LLMProvider.create(
    "openai",
    model="gpt-4", 
    api_key="sk-..."  # Or set env var OPENAI_API_KEY
)
constraint_pipeline = ConstraintPipeline(llm_provider=llm)
```

### Phase 1B: Initialize Without LLM

```python
# If no LLM, statistical discovery works fine
constraint_pipeline = create_constraint_pipeline()  # Auto-creates with no LLM
constraints = constraint_pipeline.prepare_constraints(real_df, use_llm=False)
```

### Phase 2: Update CTGAN Generation Call

**Before:**
```python
synthetic_df, _ = ctgan.generate_with_optional_training(
    real_df,
    dataset_name,
    n_samples=1000
)
```

**After:**
```python
# Get hints from constraints
hints = constraint_pipeline.get_generation_hints(constraints)

# Pass hints to CTGAN
synthetic_df, _ = ctgan.generate_with_optional_training(
    real_df,
    dataset_name,
    n_samples=1000,
    metadata_hints=hints  # ← NEW parameter
)
```

### Phase 3: Apply Constraints Post-Generation

```python
# Apply hard constraints to synthetic data
synthetic_df = constraint_pipeline.apply_post_generation_constraints(
    synthetic_df,
    constraints=constraints,
    hard_only=True  # Only enforce HARD constraints
)
```

### Phase 4: Integrate with ValidationService

**Update ValidationService to use constraint penalty:**

```python
# In app/services/validation_service.py
# In the validate() method:

# Get constraint validation (from pipeline)
constraint_validation = constraint_pipeline.validate_and_penalize(
    synthetic_df,
    constraints=constraints
)
constraint_penalty = constraint_validation["penalty"]

# Use in DRS calculation
drs_score = np.mean([
    ks_pass_rate,
    corr_similarity["score"],
    realism["score"],
    quality["overall_quality"],
    1.0 - constraint_penalty,  # ← NEW: Add constraint compliance
    anomalies.get("score", 0.0),
    outliers.get("score", 0.0),
    ml_score,
])
```

---

## Minimal Integration (Backward Compatible)

If you want to add constraints WITHOUT changing existing code:

```python
# New optional helper method
def _apply_constraints_if_available(self, synthetic_df, dataset_name):
    """Optional constraint enforcement - doesn't break if not available."""
    try:
        from app.integrations.constraint_pipeline import create_constraint_pipeline
        
        pipeline = create_constraint_pipeline()
        # Load or discover constraints
        synthetic_df = pipeline.apply_post_generation_constraints(synthetic_df)
        return synthetic_df
    except ImportError:
        # Graceful fallback if constraint system not installed
        logger.warning("Constraint system not available")
        return synthetic_df

# Use in existing code:
synthetic_df = self._apply_constraints_if_available(synthetic_df, dataset_name)
```

---

## Configuration

### Environment Variables

```bash
# .env or in code
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral

OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4

# Model storage
MODEL_DIR=./models
CONSTRAINT_DIR=./models/constraints
```

### Python Configuration

```python
# In app/core/config.py
from pydantic import BaseSettings

class Settings(BaseSettings):
    # Constraint system
    constraint_dir: str = "./models/constraints"
    use_constraint_llm: bool = False  # Enable only if needed
    llm_provider: str = "ollama"  # or "openai"
    ollama_model: str = "mistral"
    openai_model: str = "gpt-4"
    openai_api_key: str = ""
    
    class Config:
        env_file = ".env"
```

---

## Testing Your Integration

### Test 1: Load Constraints Service

```python
from app.services.constraint_service import ConstraintService
import pandas as pd

# Should import without errors
service = ConstraintService()
print("✅ ConstraintService loaded")
```

### Test 2: Discover Constraints

```python
df = pd.read_csv("your_data.csv")
constraints = service.discover_constraints(df, use_llm=False)
print(f"✅ Discovered {len(constraints.constraints)} constraints")
```

### Test 3: Apply Constraints

```python
synthetic_df = pd.read_csv("synthetic_data.csv")
constrained_df = service.apply_constraints(synthetic_df, constraints)
print(f"✅ Applied constraints to {len(constrained_df)} rows")
```

### Test 4: Validate

```python
validation = service.validate_constraints(constrained_df, constraints)
print(f"✅ Valid: {validation['is_valid']}, Penalty: {validation['penalty']:.3f}")
```

---

## Troubleshooting Integration

### Issue: "Cannot import ConstraintService"

**Solution:**
```python
# Make sure constraint_service.py exists
# Check: app/services/constraint_service.py

# Verify imports
import sys
sys.path.insert(0, "/path/to/project/root")
from app.services.constraint_service import ConstraintService
```

### Issue: "LLM not responding"

**Solution:**
```python
# Check Ollama is running
import subprocess
result = subprocess.run(['curl', 'http://localhost:11434'], capture_output=True)

# If not running:
# Windows: Download Ollama from ollama.ai, run ollama serve
# Linux: ollama serve
# Mac: ollama serve

# Then fall back to non-LLM discovery
constraints = service.discover_constraints(df, use_llm=False)
```

### Issue: "Constraint penalty not affecting DRS"

**Solution:**
```python
# Make sure ValidationService integration is updated
# Check that validate() method includes constraint validation
# Verify penalty is in DRS calculation

validation_result = validator.validate(real_df, synthetic_df)
print(validation_result["drs_components"])  # Should show constraint component
```

### Issue: "Performance degradation"

**Solution:**
```python
# Constraint discovery takes time. Options:
# 1. Cache constraints:
constraints = service.load_constraints("cached_constraints.json")

# 2. Disable LLM:
constraints = service.discover_constraints(df, use_llm=False)

# 3. Skip soft constraint validation:
hard_only_constraints = [
    c for c in constraints.constraints 
    if c.severity == ConstraintSeverity.HARD
]
```

---

## API Integration (if using FastAPI)

### Add Endpoint for Constraint Discovery

```python
# In app/api/v1/endpoints/constraints.py

from fastapi import APIRouter, UploadFile
from app.services.constraint_service import ConstraintService

router = APIRouter()
service = ConstraintService()

@router.post("/discover")
async def discover_constraints(file: UploadFile):
    """Discover constraints from uploaded dataset."""
    df = pd.read_csv(file.file)
    constraints = service.discover_constraints(df, use_llm=False)
    return constraints.to_dict()

@router.get("/constraints/{dataset_name}")
async def get_constraints(dataset_name: str):
    """Load saved constraints."""
    constraints = service.load_constraints(f"{dataset_name}_constraints.json")
    return constraints.to_dict()

@router.post("/validate")
async def validate(file: UploadFile, constraints_file: UploadFile):
    """Validate synthetic data against constraints."""
    synthetic_df = pd.read_csv(file.file)
    constraints = ConstraintSet.from_dict(await constraints_file.read())
    validation = service.validate_constraints(synthetic_df, constraints)
    return validation
```

### Register in Router

```python
# app/api/v1/router.py

from app.api.v1.endpoints import constraints

api_router.include_router(constraints.router, tags=["constraints"])
```

---

## Monitoring & Observability

### Log Key Metrics

```python
# After synthesis
logger.info(f"Synthesis completed")
logger.info(f"  Constraints: {len(constraints.constraints)}")
logger.info(f"  Constraint penalty: {validation['penalty']:.3f}")
logger.info(f"  Valid: {validation['is_valid']}")
logger.info(f"  Violations: {validation['total_violations']}")
```

### Track in Database

```python
# Store results for monitoring
synthesis_result = {
    "dataset_name": dataset_name,
    "timestamp": datetime.now(),
    "constraint_count": len(constraints.constraints),
    "constraint_penalty": validation["penalty"],
    "drs_score": drs_score,
    "is_valid": validation["is_valid"],
}

# Store in database for dashboards
db.synthesis_results.insert_one(synthesis_result)
```

### Dashboard Metrics

```python
# Track over time:
- Average constraint penalty
- Constraint violations per dataset
- Discovery time (if LLM enabled)
- Constraint reuse rate
- DRS improvement from constraints
```

---

## Performance Tuning

### For Large Datasets

```python
# Option 1: Sample for discovery
sample_df = real_df.sample(n=10000, random_state=42)
constraints = service.discover_constraints(sample_df, use_llm=False)

# Option 2: Skip expensive operations
constraints.constraints = [
    c for c in constraints.constraints 
    if c.type != ConstraintType.RELATIONSHIP  # Skip correlation checks
]

# Option 3: Cache constraints
saved_path = service.save_constraints(constraints, dataset_name)
# Reuse cached for future runs
```

### For Speed-Critical Paths

```python
# Minimal constraints (hardcoded essentials)
essential_only = [
    c for c in constraints.constraints
    if c.severity == ConstraintSeverity.HARD and 
       c.type in [ConstraintType.RANGE, ConstraintType.TYPE]
]
```

---

## Next Steps

1. ✅ Import constraint_pipeline.py
2. ✅ Add to SynthesisPipeline.__init__()
3. ✅ Update synthesize() method
4. ✅ Run tests with sample data
5. ✅ Monitor DRS changes
6. ✅ Enable LLM if desired
7. ✅ Add API endpoints
8. ✅ Set up monitoring

---

## Support

- 📖 Full docs: `docs/CONSTRAINT_SYSTEM_GUIDE.md`
- 🏗️ Architecture: `docs/CONSTRAINT_ARCHITECTURE.md`
- 💡 Examples: `examples/constraint_system_example.py`
- 📝 Code: `app/services/constraint_service.py`

**Status**: Ready for integration
**Effort**: 5-15 minutes
**Risk**: Low (backward compatible)
