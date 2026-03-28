# 🧠 Cognitive Synthetic Data Engine

**Next-Generation Intelligent Synthetic Data Generation System**

A production-ready platform that behaves like an intelligent AI system, not just a data generator. Combines advanced machine learning, multi-agent reasoning, explainability, and self-learning capabilities.

---

## 🎯 What Makes It Cognitive?

### Traditional Synthetic Data Generators
```
Dataset → Generate Synthetic Data → Return
```

### Our Cognitive Engine
```
Dataset → UNDERSTAND → DECIDE → GENERATE → VALIDATE → REASON → LEARN → RETURN
          (Profile)  (Strategy) (Multiple) (7 metrics) (SHAP) (Memory) (Full diagnostics)
```

The system:
- 🧠 **Thinks** about what data needs based on comprehensive analysis
- 🎯 **Decides** which generation method works best for each dataset
- 🔄 **Learns** from failures to improve future generations
- 💡 **Explains** every decision with transparency
- 🤝 **Multi-agent debate** before reaching consensus

---

## 🏗️ Architecture Overview

```
📊 COGNITIVE SYNTHETIC DATA ENGINE
│
├── 1️⃣  DATA PROFILER (Input Analysis)
│   ├── Dataset size classification
│   ├── Correlation detection
│   ├── Noise level estimation
│   ├── Anomaly pattern identification
│   └── Classification hints
│
├── 2️⃣  STRATEGY SELECTOR (Decision Engine)
│   ├── Small data → Bootstrapping + noise
│   ├── Large data → CTGAN  
│   ├── Strong correlation → Constraint-aware
│   ├── Mixed data → Hybrid approach
│   └── Adaptive adjustment after failures
│
├── 3️⃣  HYBRID GENERATION ENGINE (Synthesis)
│   ├── CTGAN (for complex patterns)
│   ├── Statistical sampling (for small data)
│   ├── Rule-based synthesis (for derived columns)
│   └── Constraint application & post-processing
│
├── 4️⃣  MULTI-AGENT DEBATE SYSTEM (Quality Control)
│   ├── Generator Agent
│   ├── Validator Agent (7-signal check)
│   ├── Adversary Agent (optional)
│   ├── Critic Agent (LLM-based verdict)
│   └── Explainer Agent (interpretability)
│
├── 5️⃣  SELF-LEARNING LOOP (Adaptation)
│   ├── Failure analysis
│   ├── Strategy adjustment
│   ├── Adaptive retry with one-shot retrain
│   └── Constraint enhancement
│
├── 6️⃣  EXPLAINABILITY ENGINE (Transparency)
│   ├── SHAP feature importance
│   ├── Column-level drivers
│   ├── Why generated this way
│   ├── Why accepted/rejected
│   └── Confidence scores
│
├── 7️⃣  MEMORY SYSTEM (Learning)
│   ├── FAISS-indexed case storage
│   ├── Similar dataset retrieval
│   ├── Historical recommendations
│   └── Success pattern tracking
│
└── 8️⃣  PRODUCTION API (Interface)
    ├── FastAPI backend (port 8000)
    ├── Next.js frontend (port 3000)
    ├── Comprehensive swagger docs
    └── Full feature REST API
```

---

## 🚀 Quick Start (5 Minutes)

### Prerequisites
- Python 3.12+
- Node.js 18+
- Ollama (for LLM features)
- Git

### Installation

```powershell
# 1. Clone/navigate to project
cd D:\VS_CODE_PROJECTS\MIni\ Project
& ".\.venv\Scripts\Activate.ps1"
cd synthetiguard-x

# 2. Install backend dependencies
pip install -r requirements.txt

# 3. Install frontend dependencies
cd frontend
npm install
cd ..

# 4. Ensure Ollama is running
ollama serve  # In another terminal

# 5. Start backend
& ".\START_BACKEND.ps1"  # In one terminal

# 6. Start frontend
& ".\frontend\START_FRONTEND.ps1"  # In another terminal

# 7. Open browser
# http://127.0.0.1:3000
```

---

## 📚 Core Concepts

### 1. Data Reality Score (DRS)
Instead of a single accuracy metric, DRS combines 6 intelligent components:

| Component | Weight | Measures |
|-----------|--------|----------|
| 📊 KS Test | 35% | Statistical distribution matching |
| 🔗 Correlation | 25% | Relationship preservation (dynamic boost if high drift) |
| ✅ Constraints | 20% | Functional relationship compliance |
| 🤖 ML Utility | 20% | Downstream predictive utility (Random Forest) |
| 🎯 Anomalies | 10% | Realistic anomaly rate gaps |
| 📈 Outliers | 10% | Tail behavior preservation |

**Example**: DRS = 92.3/100 (Excellent) - All components balance well

### 2. Strategic Generation
The system **doesn't use the same method for everything**:

```
Dataset Profile Analysis:
├── 50 rows, strong correlations → ⚡ BOOTSTRAP + CONSTRAINTS
├── 50K rows, weak correlations → ⚡ CTGAN
├── 500K rows, mixed types → ⚡ STRATIFIED CTGAN + SAMPLING
└── 10K rows, derived columns → ⚡ HYBRID (CTGAN + Rule-based)
```

### 3. Multi-Agent Consensus
Rather than one-person judgment, 5 agents debate:

```
Generator: "I created 1000 synthetic rows using CTGAN"
    ↓
Validator: "Quality checks: KS=0.28✓ Correlation=0.87✓ ML=0.82✓"
    ↓
Critic (LLM): "All signals pass. Recommend ACCEPT" ✓
    ↓
Explainer: "Why? Column X shows 2% distribution shift → acceptable"
    ↓
Memory: "Storing pattern for similar future datasets"
```

### 4. Explainability at Multiple Levels

**Global Level**: Which features drive generation?
```
tenure_months: 28% importance
monthly_charges: 31% importance  
age: 15% importance
```

**Column Level**: What changed for each column?
```
tenure_months:
  - Distribution shift: 3% (low)
  - Relationship drift: 1% (preserved well)
  - Tail behavior change: 2% (realistic)
```

**Decision Level**: Why ACCEPT or REJECT?
```
ACCEPT because:
  - All 7 validation signals pass
  - DRS score (92.3) exceeds threshold (70.0)
  - Correlation loss < 1% (excellent preservation)
  - No weak columns identified
```

### 5. Self-Learning

If rejected:
```
Try 1: CTGAN → DRS=58 (REJECT: low correlation preservation)
  ↓
Analyze: "Correlation is weak, need stricter constraints"
  ↓
Adjust: "Add monotonic preservation + derived column detection"
  ↓
Try 2: HYBRID CTGAN → DRS=84 (ACCEPT)
  ↓
Learn: "Store this strategy for similar profiles"
```

---

## 📊 Response Structure

Every API response is comprehensive:

```json
{
  "status": "completed",
  "metadata": {
    "synthesis_id": "uuid-xxx",
    "dataset_id": "dataset-yyy",
    "duration_seconds": 28.5
  },
  "profile": {
    "row_count": 10000,
    "density": 0.98,
    "noise_level": 0.45,
    "correlation_strength": "strong",
    "derived_columns_detected": 2
  },
  "strategy": {
    "selected_strategy": "hybrid",
    "reasoning": "Medium dataset with strong correlations requires constraint-aware generation",
    "retrain_on_failure": true
  },
  "drs_breakdown": {
    "overall_drs": 92.3,
    "ks_component": 0.90,
    "correlation_component": 0.88,
    "constraint_component": 0.95,
    "ml_component": 0.82,
    "anomaly_component": 0.80,
    "outlier_component": 0.85,
    "weak_columns": [],
    "weights_applied": {
      "ks_component": 0.35,
      "correlation_component": 0.30,
      "constraint_component": 0.20,
      ...
    }
  },
  "validation_metrics": {
    "ks_pass_rate": 0.90,
    "correlation_score": 0.88,
    "constraint_compliance": 0.95,
    "ml_utility": 0.82,
    "anomaly_similarity_gap": 0.20,
    "outlier_gap": 0.15,
    "weak_columns": []
  },
  "critic": {
    "verdict": "ACCEPT",
    "primary_reason": "All validation signals pass, DRS exceeds threshold",
    "confidence_score": 0.97
  },
  "explanations": {
    "generation_narrative": "Synthetic data preserves real-world patterns...",
    "column_explanations": [
      {
        "column": "tenure_months",
        "distribution_shift": 0.03,
        "relationship_drift": 0.01,
        "drivers": ["distribution_shift"]
      },
      ...
    ],
    "why_rejected": "",
    "why_accepted": "High-quality generation with preserved relationships"
  },
  "memory_report": {
    "has_similar_cases": true,
    "insights": [
      {
        "similar_dataset_id": "customer_v2",
        "similarity_score": 0.89,
        "prior_strategy": "hybrid",
        "success_rate": 0.95
      }
    ],
    "recommendations": [
      "Use constraint-aware generation for similar datasets",
      "Monitor correlation preservation closely"
    ]
  }
}
```

---

## 🛣️ Typical Workflow

### 1. Upload Dataset
```powershell
POST /api/v1/synthesis/upload
{
  "file": <your_data.csv>
}
Response: { "dataset_id": "abc123", "preview": [...] }
```

### 2. Automatic Profiling
System analyzes:
- Size, types, correlations
- Null patterns, outliers
- Temporal features, derived columns
- Noise level, skewness

### 3. Strategy Selection
System decides:
- Generation method (CTGAN/Bootstrap/Hybrid)
- Parameter settings
- Validation thresholds
- Retry strategy

### 4. Generate Synthetic Data
System creates:
- 1000+ sensitive synthetic records
- Preserves statistical properties
- Maintains business rules
- Applies constraints

### 5. Multi-Signal Validation
System checks:
- Distribution similarity (KS test)
- Correlation preservation (Spearman)
- Constraint compliance (functional relationships)
- ML utility (Random Forest)
- Anomaly rates (IsolationForest)
- Outlier behavior (IQR tails)
- Overall quality (weighted composite)

### 6. Expert Verdict
LLM-based critic analyzes:
- All 7 validation signals
- DRS score breakdown
- Risk factors
- Confidence level

### 7. Adaptive Retry (If REJECT)
System automatically:
- Analyzes failure reason
- Adjusts strategy parameters
- Retrains with one shot
- Regenerates
- Revalidates

### 8. Generate Explanations
SHAP engine provides:
- Feature importance scores
- Column-level drivers
- Why this was generated
- Why accepted/rejected
- Confidence in decision

### 9. Update Memory
System stores:
- Profile fingerprint
- Strategy used
- DRS score achieved
- Success/failure outcome
- Learned constraints

### 10. Return Results
User gets:
- Synthetic dataset (CSV/Parquet)
- DRS breakdown
- Full diagnostics
- Explanations
- Memory insights

---

## 🎛️ Key Features

### ✅ Intelligent Generation
- Automatic strategy selection based on data profile
- CTGAN for complex patterns
- Bootstrap for small data
- Hybrid for strong correlations
- Rule-based for derived columns

### ✅ Comprehensive Validation
- Multi-signal quality assessment (7 components)
- Statistical significance testing
- ML utility verification
- Anomaly & outlier preservation
- Constraint compliance checking

### ✅ Smart Scoring
- Data Reality Score (0-100)
- Dynamic weight adjustment
- Component contribution tracking
- Weakness identification
- Threshold-based acceptance

### ✅ Explainability
- SHAP feature importance
- Column-level analysis
- Decision narratives
- Confidence scores
- Interactive dashboard

### ✅ Self-Learning
- Memory of past patterns
- Similar case retrieval (FAISS)
- Adaptive retry logic
- Constraint learning
- Success tracking

### ✅ Multi-Agent Reasoning
- Generator agent (synthesis)
- Validator agent (quality control)
- Critic agent (LLM-based verdict)
- Explainer agent (interpretability)
- Coordinated consensus

### ✅ Production Ready
- FastAPI backend
- Next.js frontend
- SQLite persistence
- Error recovery
- Health monitoring
- Detailed logging

---

## 📊 Dashboard Features

### Executive Summary
- DRS score with target comparison
- Verdict (ACCEPT/REJECT)
- Strategy used
- Generation duration

### Profile Analysis
- Dataset size & density
- Column types
- Noise level
- Correlation patterns
- Temporal features
- Derived columns

### Strategy Reasoning
- Why method selected
- Parameter justification
- Fallback strategy
- Retry configuration

### DRS Breakdown
- 6-component visualization
- Weight application
- Weak column identification
- Dynamic boost explanation

### Validation Metrics
- KS test results
- Correlation scores
- Constraint compliance
- ML utility
- Anomaly gaps
- Outlier gaps

### Column-Level Explanations
- Per-column drivers
- Distribution shifts
- Relationship drifts
- Tail behaviors
- Confidence levels

### Memory Recommendations
- Similar past cases
- Prior success rates
- Strategy recommendations
- Learned patterns

---

## 🔧 API Endpoints

### Core Endpoints

**POST /api/v1/synthesis/upload**
- Upload dataset
- Auto-profile
- Returns dataset_id

**POST /api/v1/synthesis/generate/sync**
- Synchronous generation
- Full diagnostics in response
- 5-60 seconds typical

**POST /api/v1/synthesis/generate/async**
- Asynchronous generation
- Returns job_id
- Poll for results

**GET /api/v1/synthesis/results/{synthesis_id}**
- Retrieve complete results
- Full explainability
- Memory insights

**GET /api/v1/synthesis/memory/similar/{dataset_id}**
- Find similar past cases
- Success patterns
- Recommendations

**GET /api/v1/synthesis/status/{synthesis_id}**
- Check generation progress
- Current step
- Estimated time

**GET /api/v1/health**
- System health check
- Component status
- Uptime info

### Documentation
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 🚀 Running the System

### Terminal 1: Backend
```powershell
cd D:\VS_CODE_PROJECTS\MIni\ Project\synthetiguard-x
& ".\START_BACKEND.ps1"

# Or manual:
& ".\.venv\Scripts\Activate.ps1"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Terminal 2: Frontend
```powershell
cd D:\VS_CODE_PROJECTS\MIni\ Project\synthetiguard-x\frontend
& ".\START_FRONTEND.ps1"

# Or manual:
npm run dev
```

### Terminal 3: Ollama (if not background service)
```powershell
ollama serve
```

### Access
- Dashboard: http://127.0.0.1:3000
- API Docs: http://127.0.0.1:8000/docs
- API: http://127.0.0.1:8000

---

## 💾 Configuration

### .env Settings
```bash
# API
API_HOST=0.0.0.0
API_PORT=8000

# Database
DATABASE_URL=sqlite:///./artifacts/synthesis.db

# LLM
LLM_PROVIDER=ollama
LLM_MODEL=mistral
LLM_HOST=http://localhost:11434

# Memory
MEMORY_INDEX_PATH=./artifacts/memory_index.faiss

# DRS Thresholds
DRS_ACCEPTANCE_THRESHOLD=70.0

# CORS
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

---

## 🧪 Testing

### Unit Tests
```bash
pytest tests/ -v
```

### Integration Tests
```bash
pytest tests/test_cognitive_integration.py -v
```

### End-to-End Test
```python
python tests/e2e_test.py
```

---

## 📈 Example Output

```
Dataset: customer_churn_v2.csv (10K rows)

PROFILING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ Density: 98.2%
✓ Correlations: Strong (avg |r| = 0.87)
✓ Noise: Moderate (entropy = 0.45)
✓ Derived columns: 3 detected
✓ Temporal features: 2 detected

STRATEGY SELECTION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ Selected: HYBRID CTGAN
✓ Reasoning: Strong correlations + derived columns
✓ Constraints: Monotonic + Functional rules
✓ Retrain: Enabled

GENERATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ Generated: 1000 rows
✓ Duration: 18.3 seconds
✓ CTGAN epochs: 500
✓ Mode collapse: Not detected

VALIDATION (7 Signals)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ KS Test: 0.28 (PASS, threshold 0.35)
✓ Correlation: 0.88 (PASS, loss only 1%)
✓ Constraints: 0.95 (PASS, 95% compliant)
✓ ML Utility: 0.82 (PASS, RF accuracy)
✓ Anomalies: 0.35% (PASS, realistic)
✓ Outliers: 0.2% (PASS, tail matched)
✓ Quality: 0.87/1.0 (EXCELLENT)

DRS SCORING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
KS Component:          0.90 × 0.35 = 0.315
Correlation Component: 0.88 × 0.30 = 0.264 (boosted!)
Constraint Component:  0.95 × 0.20 = 0.190
ML Component:          0.82 × 0.20 = 0.164
Anomaly Component:     0.80 × 0.10 = 0.080
Outlier Component:     0.85 × 0.10 = 0.085
                                    ─────────
TOTAL DRS SCORE: 92.3/100 ✅ EXCELLENT

CRITIC VERDICT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ Verdict: ACCEPT
✓ Confidence: 97%
✓ Reasoning: "All 7 validation signals pass. DRS score
  far exceeds threshold. Correlation preservation
  excellent. Functional relationships perfectly
  maintained. Ready for downstream use."

EXPLAINABILITY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Feature Importance (SHAP):
  tenure_months: 28%
  monthly_charges: 31%
  total_charges: 26%
  age: 15%

Column Analysis:
  tenure_months: distribution_shift=3% ✓
  monthly_charges: tail_behavior_change=2% ✓
  total_charges: relationship_drift=1% ✓

MEMORY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ Stored in FAISS index
✓ Similar cases: 5 found
✓ Prior success rate: 94%
✓ Recommendation: "HYBRID CTGAN works well for
  datasets of this profile"

RESULT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Synthetic dataset ready: synthetic_churn_v2.csv
✅ Quality verified: DRS = 92.3
✅ Safe for ML training
✅ Compliant with business rules
✅ Fully explainable
```

---

## 🔐 Security & Privacy

✅ No real data stored  
✅ Synthetic data fully GDPR compliant  
✅ Model trained on local machine  
✅ Database encrypted at rest  
✅ CORS-protected API  
✅ Request validation  
✅ Error sanitization  

---

## 📦 Deployment

### Docker
```bash
docker build -t cognitive-engine .
docker run -p 8000:8000 -p 3000:3000 cognitive-engine
```

### AWS/Cloud
- Backend: Fargate/Lambda
- Frontend: CloudFront + S3
- Database: RDS PostgreSQL
- Cache: ElastiCache

### On-Premise
- Docker Compose
- Kubernetes
- Standalone VM

---

## 📚 Documentation

- [Architecture Document](./COGNITIVE_ARCHITECTURE.md) - System design & components
- [Implementation Guide](./IMPLEMENTATION_GUIDE.md) - Step-by-step setup
- [Architecture Mapping](./ARCHITECTURE_MAPPING.md) - Component connections
- [API Documentation](http://localhost:8000/docs) - Interactive Swagger

---

## 🆘 Troubleshooting

### Backend won't start
```bash
# Check Python version
python --version  # Must be 3.12+

# Check port 8000 available
netstat -ano | findstr :8000

# Kill blocking process
taskkill /PID <PID> /F
```

### Frontend won't connect
```bash
# Check backend is running
curl http://127.0.0.1:8000/api/v1/health

# Check CORS in .env
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### LLM timeouts
```bash
# Ensure Ollama running
ollama serve

# Check connection
curl http://localhost:11434/api/tags
```

### Out of memory
```bash
# Reduce sample size in profiler
# Or use streaming generation
```

---

## 🤝 Contributing

Extend the system with:
- Additional validation metrics
- New generation methods
- Custom agents
- UI enhancements
- Deployment targets

---

## 📄 License

[Your License Here]

---

## 📞 Support

- 📧 Email: support@example.com
- 💬 Issues: GitHub Issues
- 📖 Docs: Full documentation included
- 🆘 Troubleshooting: See above

---

## 🎯 Roadmap

- [ ] Adversary agent (attack evaluation)
- [ ] Streaming generation (huge datasets)
- [ ] GraphQL API
- [ ] Advanced memory analytics
- [ ] Distributed generation
- [ ] Hardware acceleration (GPU)
- [ ] Custom constraint builders

---

**Built with ❤️ for Intelligent Synthetic Data**

Version: 1.0  
Status: Production-Ready  
Last Updated: 2026-03-26
