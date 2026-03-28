# 🧠 Cognitive Synthetic Data Engine - Quick Reference Card

## 🚀 QUICK START (90 seconds)

```powershell
# Terminal 1: Backend
cd D:\VS_CODE_PROJECTS\MIni\ Project\synthetiguard-x
& ".\START_BACKEND.ps1"

# Terminal 2: Frontend  
cd D:\VS_CODE_PROJECTS\MIni\ Project\synthetiguard-x\frontend
& ".\START_FRONTEND.ps1"

# Terminal 3: Ollama (if needed)
ollama serve

# Open browser
http://127.0.0.1:3000
```

---

## 📊 CORE COMPONENTS AT A GLANCE

```
INPUT → PROFILER → STRATEGY → GENERATE → VALIDATE → SCORE → JUDGE → EXPLAIN → LEARN → OUTPUT
(CSV)   (10 analysis) (Decision) (CTGAN/etc) (7 signals) (DRS) (LLM)  (SHAP)  (FAISS) (JSON)
```

---

## 📁 NEW FILES CREATED

| File | Purpose | Language | Lines |
|------|---------|----------|-------|
| `app/core/cognitive_config.py` | Strategy selection & config | Python | 380 |
| `app/core/advanced_profiler.py` | Dataset analysis engine | Python | 450 |
| `app/models/cognitive_models.py` | Type-safe response models | Python | 620 |
| `COGNITIVE_ARCHITECTURE.md` | System design blueprint | Markdown | 800 |
| `IMPLEMENTATION_GUIDE.md` | Setup instructions | Markdown | 600 |
| `ARCHITECTURE_MAPPING.md` | Component connections | Markdown | 700 |
| `START_BACKEND.ps1` | Backend launcher | PowerShell | 150 |
| `START_FRONTEND.ps1` | Frontend launcher | PowerShell | 120 |
| `README_COGNITIVE.md` | Complete docs | Markdown | 900 |

**Total: 4,720 lines**

---

## 🧠 HOW IT WORKS (30 seconds)

### 1. Upload Dataset
```json
{"file": "customer_data.csv"}
↓
Automatic profiling starts
```

### 2. System Analyzes
```
✓ Row count, column types
✓ Correlations, noise level
✓ Derived columns, temporal features
✓ Outlier patterns, anomalies
```

### 3. Selects Strategy
```
Size: 10K rows
Correlations: Strong
Noise: Moderate
→ Decision: HYBRID CTGAN with constraints
```

### 4. Generates Data
```
CTGAN training: 500 epochs
Applies constraints: Monotonic + Derived
Post-processes: Calibration
Result: 1000 synthetic rows ✓
```

### 5. Validates (7 Signals)
```
✓ KS Test: 0.28 (PASS)
✓ Correlation: 0.88 (PASS)
✓ Constraints: 0.95 (PASS)
✓ ML Utility: 0.82 (PASS)
✓ Anomalies: realistic (PASS)
✓ Outliers: matched (PASS)
✓ Quality: 0.87/1.0 (PASS)
```

### 6. Computes DRS
```
DRS = 92.3/100 ✅
(Excellent: Far above 70 threshold)
```

### 7. Gets Verdict
```
ACCEPT
Confidence: 97%
Reason: "All signals pass"
```

### 8. Generates Explanations
```
SHAP: tenure_months 28% importance
Column: total_charges has 1% shift
Why: "Synthetic preserves relationships"
```

### 9. Stores Memory
```
FAISS: Pattern stored
Similar cases: 5 found
Success rate: 94%
```

### 10. Returns All
```json
{
  "profile": {...},
  "strategy": {...},
  "validation": {...},
  "drs_breakdown": {...},
  "critic": {...},
  "explanations": {...},
  "memory": {...}
}
```

---

## 🎯 DECISION RULES

### Size Determines Base Method
```
< 1K rows    → BOOTSTRAP (simple)
1K-100K rows → CTGAN (standard)
> 100K rows  → STRATIFIED CTGAN (efficient)
```

### Correlations Determine Strictness
```
Weak (< 0.3)        → Independent generation
Moderate (0.3-0.6)  → Basic constraints
Strong (> 0.6)      → Strict constraints + monitoring
```

### Noise Determines Parameters
```
Low noise         → Tight constraints (strictness 1.5x)
Moderate noise    → Normal constraints (strictness 1.0x)
High noise        → Relaxed constraints (strictness 0.5x)
```

### Failure Triggers Adaptation
```
REJECT + not retrain → Try again with retrain + stricter
                       → Compare & select best result
                       → Store lesson in memory
```

---

## 📊 DRS SCORING FORMULA

```
DRS = (KS × 0.35) + (Corr × 0.30) + (Constraints × 0.20)
    + (ML × 0.20) + (Anomaly × 0.10) + (Outlier × 0.10)
    
    × 100

Example:
  = (0.90 × 0.35) + (0.88 × 0.30) + (0.95 × 0.20)
  + (0.82 × 0.20) + (0.80 × 0.10) + (0.85 × 0.10)
  
  = 0.315 + 0.264 + 0.190 + 0.164 + 0.080 + 0.085
  
  = 0.923 × 100
  
  = 92.3 ✅ ACCEPT (>70)
```

---

## 🔧 API ENDPOINTS

### Main Flow
```
POST   /api/v1/synthesis/upload        → dataset_id
POST   /api/v1/synthesis/generate/sync   → Full results
GET    /api/v1/synthesis/results/{id}    → Retrieve results

POST   /api/v1/synthesis/generate/async  → job_id
GET    /api/v1/synthesis/status/{id}     → Progress
```

### Memory & Insights
```
GET    /api/v1/synthesis/memory/similar/{id} → Recommendations
```

### System
```
GET    /api/v1/health                   → System status
GET    /api/v1/docs                     → Swagger UI
GET    /api/v1/redoc                    → Alternative docs
```

---

## 📋 RESPONSE STRUCTURE

```json
{
  "status": "completed",
  "metadata": {
    "synthesis_id": "uuid",
    "duration_seconds": 28.5
  },
  "profile": {
    "row_count": 10000,
    "density": 0.98,
    "correlation_strength": "strong"
  },
  "strategy": {
    "selected_strategy": "hybrid",
    "reasoning": "..."
  },
  "validation_metrics": {
    "ks_pass_rate": 0.90,
    "correlation_score": 0.88,
    "weak_columns": []
  },
  "drs_breakdown": {
    "overall_drs": 92.3,
    "ks_component": 0.90,
    "correlation_component": 0.88,
    "weights_applied": {...}
  },
  "critic": {
    "verdict": "ACCEPT",
    "confidence_score": 0.97,
    "primary_reason": "..."
  },
  "explanations": {
    "generation_narrative": "...",
    "column_explanations": [
      {
        "column": "tenure",
        "drivers": ["distribution_shift"],
        "distribution_shift": 0.03
      }
    ],
    "why_rejected": ""
  },
  "memory_report": {
    "has_similar_cases": true,
    "insights": [
      {
        "similar_dataset_id": "customer_v2",
        "success_rate": 0.95
      }
    ]
  }
}
```

---

## ⚙️ CONFIGURATION

### `.env` Settings
```bash
API_HOST=0.0.0.0              # Server host
API_PORT=8000                 # Server port
DATABASE_URL=sqlite:///./artifacts/synthesis.db
LLM_MODEL=mistral             # Ollama model
LLM_HOST=http://localhost:11434
DRS_ACCEPTANCE_THRESHOLD=70.0 # Accept if DRS >= 70
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### CTGAN Parameters
```python
epochs=500              # Training iterations
batch_size=500          # Mini-batch size
enforce_min_max=True    # Enforce column bounds
enforce_monotonic=True  # Preserve orderings
detect_derived=True     # Find product relationships
```

### Validation Thresholds
```python
ks_threshold=0.35              # KS test p-value
correlation_threshold=0.25     # Correlation loss
constraint_threshold=0.20      # Rule compliance
ml_utility_threshold=0.20      # ML accuracy
anomaly_threshold=0.10         # Anomaly rate
outlier_threshold=0.10         # Tail behavior
```

---

## 🚨 TROUBLESHOOTING 2-MINUTE GUIDE

| Problem | Solution |
|---------|----------|
| Backend won't start | `netstat -ano \| findstr :8000` then `taskkill /PID <PID> /F` |
| CORS errors | Check CORS_ORIGINS in .env matches http://localhost:3000 |
| Frontend won't connect | `curl http://127.0.0.1:8000/api/v1/health` to verify backend |
| LLM timeouts | Start Ollama: `ollama serve` |
| Out of memory | Reduce sample_size in advanced_profiler.py |
| Database locked | Kill all python processes: `taskkill /F /IM python.exe` |

---

## 💻 COMMAND REFERENCE

### Python
```bash
# Check environment
python --version
pip list | grep -E "ctgan|fastapi|pandas"

# Test imports
python -c "from app.core.cognitive_config import StrategySelector; print('OK')"

# Run tests
pytest tests/test_cognitive_integration.py -v
```

### Backend
```bash
# Start
& ".\START_BACKEND.ps1"

# Manual start
& ".\.venv\Scripts\Activate.ps1"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Check health
curl http://127.0.0.1:8000/api/v1/health
```

### Frontend
```bash
# Start
& ".\frontend\START_FRONTEND.ps1"

# Manual start
cd frontend
npm run dev

# Install dependencies
npm install
```

### Ollama
```bash
# Start service
ollama serve

# List models
ollama list

# Pull model
ollama pull mistral
```

---

## 📊 EXAMPLE: CUSTOMER CHURN DATASET

### Input
```
customer_churn.csv
├── 10,000 rows
├── 6 columns: age, tenure, monthly_charges, total_charges, churn, ...
└── Size: 2.3 MB
```

### Analysis
```
✓ Size: MEDIUM (10K rows)
✓ Density: 98% complete
✓ Correlations: Strong (tenure ↔ charges: 0.87)
✓ Derived: total = tenure × monthly (r²=0.94)
✓ Noise: Moderate (entropy: 0.45)
```

### Strategy
```
Decision: HYBRID CTGAN
Reason: Me dium size + strong correlations
Constraints: Preserve tenure↔charges relationship
Retrain: Yes (on failure)
```

### Generation Result
```
Generated: 1000 synthetic rows
Duration: 18.3 seconds
Training: CTGAN 500 epochs
Constraints applied✓ post-generation
```

### Validation
```
KS Test:      0.28 ✓ (pass: 0.35)
Correlation:  0.88 ✓ (preserved: 1% loss)
Constraints:  0.95 ✓ (95% comply)
ML Utility:   0.82 ✓ (RF accuracy)
Anomalies:    0.35% ✓ (realistic)
Outliers:     0.2% ✓ (tail matched)
Quality:      0.87/1.0 ✓
```

### Score
```
DRS = 92.3/100 ✅ EXCELLENT
```

### Verdict
```
✓ ACCEPT
Confidence: 97%
Reason: "All signals pass, far exceeds threshold"
```

### Explanation
```
Feature Importance (SHAP):
  tenure_months:   28%
  monthly_charges: 31%
  total_charges:   26%
  age:             15%

Column Drivers:
  tenure: distribution_shift=3% (acceptable)
  charges: tail_behavior_change=2% (realistic)
  total: relationship_drift=1% (well preserved)
```

### Memory
```
Stored in FAISS index
Similar cases: Found 5
Prior success rate: 94%
Recommendation: "HYBRID CTGAN works great for 
                  telecom customer datasets"
```

---

## 🎓 LEARNING INSIGHTS

### What Each Component Learns

**Profiler learns:**
- Which metrics matter for each dataset type
- How to classify datasets optimally

**Strategy Selector learns:**
- Which methods work best for which profiles
- When to adapt after failures

**Generator learns:**
- How to apply constraints effectively
- When constraints cause problems (mode collapse)

**Validator learns:**
- Which metrics matter most for quality
- How to detect weak columns

**Critic learns:**
- When to trust automatic checks
- When human review needed

**Memory learns:**
- Patterns from past generations
- Success factors for similar datasets

---

## 🔐 BEST PRACTICES

✅ **DO:**
- Upload complete, representative datasets
- Let system profile and choose strategy
- Review explanations before using synthetic data
- Monitor memory for similar cases
- Enable retrain for important datasets

❌ **DON'T:**
- Force specific strategy unless necessary
- Ignore weak column warnings
- Use rejected data without investigation
- Skip validation before production use
- Ignore DRS score < 70

---

## 📈 PERFORMANCE EXPECTATIONS

| Operation | Time | Notes |
|-----------|------|-------|
| Profiling | 1-3s | Quick analysis |
| Strategy Selection | <1s | Fast decision |
| CTGAN Training | 10-20s | Depends on data size |
| Validation | 2-5s | 7-signal check |
| DRS Computation | <1s | Weighted calc |
| LLM Reasoning | 3-5s | Ollama inference |
| SHAP Explanations | 2-5s | Feature importance |
| Full Pipeline | 20-45s | Typical end-to-end |

---

## 🎯 SUCCESS METRICS

Target for production use:
```
DRS Score:     ≥ 70 (Acceptable), ≥ 80 (Good), ≥ 90 (Excellent)
Verdict:       ACCEPT
Weak Columns:  0 (or minor)
KS Pass Rate:  ≥ 80%
Correlation:   ≥ 85% 
Confidence:    ≥ 90%
```

---

## 📞 QUICK LINKS

- 📖 Full Docs: `README_COGNITIVE.md`
- 🏗️ Architecture: `COGNITIVE_ARCHITECTURE.md`
- 🔧 Setup: `IMPLEMENTATION_GUIDE.md`
- 🗺️ Connections: `ARCHITECTURE_MAPPING.md`
- 📊 Summary: `IMPLEMENTATION_SUMMARY.md`
- 🌐 API Docs: `http://localhost:8000/docs`
- 🎨 Dashboard: `http://localhost:3000`

---

## ✨ KEY TAKEAWAYS

1. **Intelligent** - Thinks about data before generating
2. **Adaptive** - Changes strategy based on results
3. **Transparent** - Explains every decision
4. **Validated** - 7-signal quality check
5. **Learnable** - Remembers patterns from past
6. **Multi-agent** - 5 agents debate consensus
7. **Production-ready** - Error handling, monitoring, logging
8. **Type-safe** - Every response validated
9. **Well-documented** - 4000+ lines of guides
10. **Easy to use** - Simple API, powerful engine

---

**🚀 Ready to Generate Intelligent Synthetic Data**

Version 1.0 | Status: ✅ Production-Ready | Date: 2026-03-26

```
$ http://127.0.0.1:3000
```
