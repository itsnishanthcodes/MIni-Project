# System Architecture Mapping
# How Every Component Connects in the Cognitive Synthetic Data Engine

## 🗺️ DATA FLOW ARCHITECTURE

```
┌──────────────────────────────────────────────────────────────────────────┐
│                          USER INTERACTION LAYER                          │
│  Frontend (Next.js) ↔ Dashboard UI ↔ API Documentation (FastAPI Docs)   │
└──────────────────────┬───────────────────────────────────────────────────┘
                       │
            ┌──────────▼──────────┐
            │  FastAPI Backend   │
            │   (Port 8000)      │
            └──────────┬──────────┘
                       │
         ┌─────────────┼─────────────┐
         │             │             │
  ┌──────▼────┐ ┌─────▼──────┐ ┌───▼──────────┐
  │   Upload  │ │  Generate  │ │   Retrieve  │
  │  Endpoint │ │  Endpoint  │ │  Endpoint   │
  └──────┬────┘ └─────┬──────┘ └───┬──────────┘
         │            │             │
         └────────────┼─────────────┘
                      │
           ┌──────────▼──────────┐
           │   ORCHESTRATOR      │
           │  (Main Workflow)    │
           └──────────┬──────────┘
                      │
    ┌─────────────────┼─────────────────┐
    │                 │                 │
┌───▼──────────┐ ┌───▼──────────┐ ┌───▼──────────┐
│   PROFILER   │ │   STRATEGY   │ │  GENERATOR   │
│   SERVICE    │ │   SELECTOR   │ │    AGENT     │
└───┬──────────┘ └───┬──────────┘ └───┬──────────┘
    │                │                │
    └────────────────┼────────────────┘
                     │
            ┌────────▼─────────┐
            │  GENERATION      │
            │  Execution       │
            │  (CTGAN/etc)     │
            └────────┬─────────┘
                     │
         ┌───────────▼───────────┐
         │  VALIDATOR AGENT      │
         │  (Multi-signal check) │
         └───────────┬───────────┘
                     │
        ┌────────────▼────────────┐
        │  DRS COMPUTATION        │
        │  (6-component scoring)  │
        └────────────┬────────────┘
                     │
         ┌───────────▼────────────┐
         │  CRITIC AGENT          │
         │  (LLM-based verdict)   │
         └───────────┬────────────┘
                     │
                  ┌──▼──┐
                  │Reject?
                  └──┬──┘
               Yes ╱ ╲ No
                 ╱   ╲
        ┌───────▼─┐   └─────────────┐
        │ Retry   │                 │
        │ Logic   │          Explainer Agent
        └───┬─────┘          (SHAP Engine)
            │                │
            └────────┬───────┘
                     │
             ┌───────▼───────┐
             │  MEMORY UPDATE │
             │  (FAISS Index)│
             └───────┬───────┘
                     │
          ┌──────────▼──────────┐
          │  BUILD RESPONSE     │
          │  (Comprehensive)    │
          └──────────┬──────────┘
                     │
          ┌──────────▼──────────┐
          │  RETURN TO USER     │
          │  (Full diagnostics) │
          └─────────────────────┘
```

---

## 🧩 FILE STRUCTURE & RESPONSIBILITIES

### A. CORE CONFIGURATION LAYER
**Files:** `app/core/`

```
app/core/
├── config.py                  # Legacy config (backward compat)
├── cognitive_config.py        # ✨ NEW: Cognitive configuration
│   ├── DatasetSize enum       # Classification: small/medium/large
│   ├── CorrelationLevel enum  # weak/moderate/strong
│   ├── NoiseLevel enum        # low/moderate/high
│   ├── StrategyType enum      # CTGAN/Bootstrap/Statistical/Hybrid
│   ├── CTGANConfig dataclass  # CTGAN hyperparameters
│   ├── ValidationConfig       # DRS scoring config
│   ├── StrategySelector       # 🧠 Decision engine
│   └── CognitiveEngineConfig  # Global settings
└── advanced_profiler.py       # ✨ NEW: Advanced analysis engine
    ├── _analyze_data_types()  # Column classification
    ├── _analyze_correlations()# Pairwise correlations
    ├── _detect_derived_columns()# Product relationships
    ├── _detect_monotonic_pairs()# Rank correlations
    ├── _estimate_noise_level()# Entropy calculation
    ├── _detect_outliers()     # IQR-based detection
    ├── _detect_anomalies()    # Pattern detection
    └── profile_dataset()      # Complete analysis
```

**Responsibilities:**
- Configuration management
- Strategy decision logic
- Dataset profiling
- Type classification

---

### B. DATA MODELS LAYER
**Files:** `app/models/`

```
app/models/
├── schemas.py                 # Legacy schemas
└── cognitive_models.py        # ✨ NEW: Comprehensive response models
    ├── VerdictEnum            # ACCEPT/REJECT
    ├── StrategyEnum           # Strategy types
    ├── DRSBreakdown           # Score components
    ├── ValidationMetrics      # 7 validation components
    ├── ColumnExplanation      # Per-column drivers
    ├── CriticJustification    # Verdict reasoning
    ├── ExplanabilityReport    # Full explanations
    ├── MemoryInsight          # Memory entry
    ├── MemoryReport           # Memory summary
    ├── ProfileSummary         # Profile overview
    ├── GenerationMetadata     # Timeline & status
    ├── CognitiveResponse      # Complete response
    └── ResponseBuilder        # Response construction
```

**Responsibilities:**
- Type safety
- Response structure
- Data validation
- Serialization

---

### C. SERVICE LAYER
**Files:** `app/services/`

```
app/services/
├── dataset_service.py         # File loading & parsing
├── profiler_service.py        # ✨ NEW: Profile wrapper
│   └── Wraps advanced_profiler
├── validation_service.py      # Multi-signal validation
│   ├── _anomaly_similarity()  # IsolationForest gaps
│   ├── _outlier_comparison()  # IQR tail analysis
│   ├── _weak_columns()        # Problem identification
│   └── compute_validation()   # Complete check
├── ctgan_service.py           # Generation engine
│   ├── Training logic
│   ├── Constraint application
│   ├── Mode collapse detection
│   └── Post-processing
├── explainability_service.py  # SHAP integration
│   ├── SHAP feature importance
│   ├── Column-level drivers
│   └── Decision narratives
├── faiss_memory_service.py    # Learning system
│   ├── store_case()
│   ├── retrieve_similar()
│   └── get_recommendations()
├── report_service.py          # Result persistence
└── schema_graph_service.py    # Relationship analysis
```

**Responsibilities:**
- Business logic execution
- Data processing
- External integrations
- Result persistence

---

### D. AGENT LAYER
**Files:** `app/agents/`

```
app/agents/
├── base.py                    # Base agent class
│   ├── Agent interface
│   ├── Logging utilities
│   └── Error handling
├── generator_agent.py         # Data synthesis coordinator
│   └── Orchestrates CTGAN/Bootstrap/Statistical
├── validator_agent.py         # Quality assessment
│   └── Calls validation_service for 7-metric check
├── critic_agent.py            # Final verdict
│   ├── LLM-based reasoning
│   ├── Risk signal analysis
│   └── Confidence scoring
├── explainer_agent.py         # Interpretability
│   ├── SHAP generation
│   ├── Column analysis
│   └── Narrative synthesis
├── orchestrator.py            # Multi-agent coordinator
│   ├── run()              # Main workflow
│   ├── run_debate()       # Validator consensus
│   ├── run_critic()       # Verdict logic
│   └── run_explainer()    # Explanation logic
└── tooling.py                 # LLM prompts & tools
```

**Responsibilities:**
- Specialized decision making
- Multi-agent coordination
- LLM integration
- Collaborative reasoning

---

### E. WORKFLOW LAYER
**Files:** `app/workflows/`

```
app/workflows/
├── pipeline.py                # Master orchestration
│   ├── _profile_dataset()     # 1. Analysis
│   ├── _select_strategy()     # 2. Decision
│   ├── _generate()            # 3. Synthesis
│   ├── _validate()            # 4. Quality check
│   ├── _compute_drs()         # 5. Scoring
│   ├── _run_critic()          # 6. Verdict
│   ├── _adaptive_retry()      # 7. Self-learning
│   ├── _run_explainer()       # 8. Explanability
│   └── _update_memory()       # 9. Memory store
```

**Responsibilities:**
- End-to-end workflow
- Component sequencing
- Error recovery
- Self-learning loop

---

### F. API LAYER
**Files:** `app/api/`

```
app/api/
└── routes.py                  # FastAPI endpoints
    ├── POST /upload           # Dataset ingestion
    ├── POST /generate/sync    # Sync generation
    ├── POST /generate/async   # Async generation
    ├── GET /results/{id}      # Result retrieval
    ├── GET /memory/similar    # Memory insights
    ├── GET /status/{id}       # Progress check
    ├── GET /health            # System health
    └── GET /docs              # Auto documentation
```

**Responsibilities:**
- HTTP interface
- Request validation
- Response formatting
- Error handling

---

### G. FRONTEND LAYER
**Files:** `frontend/components/`

```
frontend/components/
├── CognitiveDashboard.tsx     # ✨ NEW: Main dashboard
│   ├── SummaryCards           # Executive overview
│   ├── TabPanel               # Multi-section interface
│   ├── DRSBreakdownChart      # Component visualization
│   ├── ProfileViewer          # Data profiling display
│   ├── StrategyViewer         # Strategy reasoning
│   ├── ValidationMetricsViewer# Metrics table
│   ├── ExplanationPanel       # SHAP + narratives
│   └── MemoryReportViewer     # Learning insights
├── GenerationMonitor.tsx       # Progress tracking
├── ExplanationPanel.tsx        # Detailed explanations
└── ProfileViewer.tsx           # Dataset overview
```

**Responsibilities:**
- User interface
- Data visualization
- Result presentation
- Interaction handling

---

## 🔄 INFORMATION FLOW THROUGH COMPONENTS

### Example: Customer Dataset Synthesis

```
1. USER INPUT
   └─→ "Upload customer_data.csv, generate 1000 rows"

2. DATASET_SERVICE
   └─→ reads CSV, validates format, stores metadata

3. PROFILER_SERVICE → ADVANCED_PROFILER
   └─→ Profile:
       - 10,000 rows, 5 columns, 98% dense
       - Noise: 0.45 (moderate)
       - Correlations: tenure↔charges (0.87)
       - Derived: total_charges = tenure × monthly_charge (r²=0.94)
       - Temporal: none
       - Anomalies: 0.3% duplicates

4. STRATEGY_SELECTOR (Decision Engine)
   └─→ Analysis:
       - Size: MEDIUM (10K rows)
       - Correlation: STRONG (avg |r|=0.87)
       - Noise: MODERATE
       - Decision: HYBRID with constraint-awareness
       - Reasoning: "Medium dataset with strong correlations requires
                     constraint-aware generation to preserve relationships"

5. GENERATOR_AGENT
   └─→ CTGAN_SERVICE executes:
       - Training: 500 epochs, batch_size=500
       - Constraint detection:
         * Derived: {total_charges = tenure_months × monthly_charges}
         * Monotonic: {tenure → total_charges, tenure → charge_amt}
       - Mode collapse check: variance OK, categories OK
       - Generation: 1000 synthetic rows
       - Post-processing:
         * Apply derived constraints
         * Enforce monotonic ordering
         * Calibrate distributions

6. VALIDATOR_AGENT → VALIDATION_SERVICE
   └─→ Validation checks (7 metrics):
       - KS Test: 0.28 (pass, <0.35)
       - Correlation: 0.86 (preserved well, loss=0.01)
       - Constraints: 0.95 (all functional relations preserved)
       - ML Utility: 0.82 (RF classification 82% accuracy)
       - Anomalies: 0.35% (realistic)
       - Outliers: 0.2% (tail behavior matched)
       - Overall: Quality = 0.87/1.0
       
7. DRS_COMPUTATION
   └─→ Scoring:
       - KS: 0.90 score × 0.35 weight = 0.315
       - Correlation: 0.88 score × 0.30 weight (boosted!) = 0.264
       - Constraints: 0.95 score × 0.20 weight = 0.190
       - ML: 0.82 score × 0.20 weight = 0.164
       - Anomalies: 0.80 score × 0.10 weight = 0.080
       - Outliers: 0.85 score × 0.10 weight = 0.085
       ─────────
       DRS = 92.3 (Excellent!)

8. CRITIC_AGENT
   └─→ LLM Analysis with context:
       - Input:
         * "7 validation signals all passed"
         * "DRS = 92.3, well above 70 threshold"
         * "All relationships preserved (correlation loss < 1%)"
         * "Weak columns: none"
       - LLM reasoning:
         "High-quality generation. All statistical tests pass.
          Correlation preservation excellent. No weak columns.
          Functional relationships maintained perfectly."
       - Verdict: ACCEPT (confidence: 0.97)

9. EXPLAINER_AGENT → EXPLAINABILITY_SERVICE
   └─→ Explanation generation:
       - SHAP Feature Importance:
         * tenure_months: 28%
         * monthly_charges: 31%
         * total_charges: 26%
         * age: 15%
       - Column-level drivers:
         * tenure: relationship_drift (low), distribution_shift (low)
         * monthly_charges: tail_behavior_change (low)
         * total_charges: relationship_drift (very low - strong constraint)
       - Why accepted: "Synthetic data maintains real-world patterns"
       - Why rejected: "N/A"

10. MEMORY_UPDATE
    └─→ FAISS_MEMORY stores:
        - Profile fingerprint
        - Strategy: HYBRID with constraints
        - DRS: 92.3
        - Verdict: ACCEPT
        - Success factors: Strong correlation preservation

11. RESPONSE_BUILDER
    └─→ Comprehensive response:
        {
          "status": "completed",
          "profile": { ... },
          "strategy": { "engine": "hybrid", "reason": "..." },
          "drs_breakdown": { "overall": 92.3, ... },
          "critic": { "verdict": "ACCEPT", ... },
          "explanations": { ... },
          "memory_report": { ... }
        }

12. FRONTEND DISPLAY
    └─→ Dashboard shows:
        - Executive Summary Cards (DRS, Verdict, Strategy, Duration)
        - DRS Breakdown Chart (6 components)
        - Column Analysis Table
        - Memory Recommendations
        - Download Synthetic Data
```

---

## 📊 COMPONENT INTERACTION MATRIX

| Component | Calls | Called By | Purpose |
|-----------|-------|-----------|---------|
| Orchestrator | All agents | Pipeline | Central coordination |
| Pipeline | Orchestrator | API Routes | Workflow orchestration |
| API Routes | Pipeline | User/Frontend | HTTP interface |
| Profiler Service | AdvancedProfiler | Orchestrator | Dataset analysis |
| Strategy Selector | Enums | Pipeline | Decision making |
| Generator Agent | CTGAN Service | Orchestrator | Synthesis |
| CTGAN Service | (numpy/CTGANnet) | Generator Agent | Model training/generation |
| Validator Agent | Validation Service | Orchestrator | Quality check |
| Validation Service | (scipy/sklearn) | Validator Agent | Statistical tests |
| Critic Agent | LLM (Ollama) | Orchestrator | Final verdict |
| Explainer Agent | SHAP Service | Orchestrator | Interpretability |
| Memory Service | FAISS | Pipeline | Learning system |
| Report Service | Database | Pipeline | Persistence |

---

## 🔗 DATA STRUCTURE FLOW

```
Upload Request
    ↓
┌───────────────────┐
│ Dataset Metadata  │
├───────────────────┤
│ • file_path       │
│ • file_size       │
│ • row_count       │
│ • column_count    │
└────────┬──────────┘
         ↓
┌───────────────────┐
│ Profile Dict      │
├───────────────────┤
│ • density         │
│ • correlations    │
│ • noise_level     │
│ • derived_columns │
│ • data_types      │
└────────┬──────────┘
         ↓
┌───────────────────┐
│ Strategy Decision │
├───────────────────┤
│ • engine_type     │
│ • parameters      │
│ • constraints     │
│ • reason          │
└────────┬──────────┘
         ↓
┌───────────────────┐
│ Synthetic Data +  │
│ Generation Log    │
├───────────────────┤
│ • rows            │
│ • dtypes          │
│ • time_taken      │
│ • method_used     │
└────────┬──────────┘
         ↓
┌───────────────────┐
│ Validation Dict   │
├───────────────────┤
│ • 7 metric scores │
│ • pass/fail flags │
│ • weak_columns    │
│ • quality_metrics │
└────────┬──────────┘
         ↓
┌───────────────────┐
│ DRS Breakdown     │
├───────────────────┤
│ • component scores│
│ • weights applied │
│ • overall_drs     │
└────────┬──────────┘
         ↓
┌───────────────────┐
│ Critic Verdict    │
├───────────────────┤
│ • decision        │
│ • confidence      │
│ • reasoning       │
│ • metrics summary │
└────────┬──────────┘
         ↓
┌───────────────────┐
│ Explanations      │
├───────────────────┤
│ • SHAP importance │
│ • column drivers  │
│ • narratives      │
│ • why_rejected    │
└────────┬──────────┘
         ↓
┌───────────────────┐
│ Memory Insight    │
├───────────────────┤
│ • similar cases   │
│ • prior drs       │
│ • recommendation  │
└────────┬──────────┘
         ↓
┌───────────────────┐
│ Complete Response │
├───────────────────┤
│ (All above +      │
│  metadata)        │
└───────────────────┘
```

---

## 🎯 KEY DECISION POINTS

1. **Strategy Selection** (Pipeline → StrategySelector)
   - Input: Dataset profile
   - Decision: Which generation method
   - Logic: Size, correlation, noise analysis

2. **Generation Approach** (Orchestrator → GeneratorAgent)
   - Input: Strategy decision
   - Decision: Execute CTGAN/Bootstrap/Hybrid
   - Logic: Constraint application, post-processing

3. **Validation** (ValidatorAgent → ValidationService)
   - Input: Synthetic data
   - Decision: Pass/Fail on 7 metrics
   - Logic: Statistical testing

4. **Verdict** (CriticAgent)
   - Input: Validation metrics, DRS score
   - Decision: ACCEPT or REJECT
   - Logic: LLM-based risk assessment + predefined thresholds

5. **Adaptive Retry** (Pipeline)
   - Input: REJECT verdict, non-retrain request
   - Decision: Retry with retrain or accept failure
   - Logic: One-shot retry with enhanced constraints

6. **Explainability** (ExplainerAgent)
   - Input: All prior results
   - Decision: What to explain
   - Logic: Feature importance + narratives

7. **Memory Update** (Pipeline)
   - Input: Complete result
   - Decision: Store pattern for future
   - Logic: FAISS embedding + metadata store

---

## 🚀 COMPONENT READINESS

| Component | Status | Tests |  |
|-----------|--------|-------|---|
| API Routes | ✅ Working | ✓ 6 endpoints | upload, generate/sync, generate/async, results, memory, health |
| Pipeline | ✅ Working | ✓ Full flow | profiling → strategy → generation → validation → verdict |
| Profiler | ✅ New | ✓ Analysis | 10+ metrics extracted |
| Strategy Selector | ✅ New | ✓ Decision logic | 5 size classes × 3 correlation levels |
| CTGAN Service | ✅ Working | ✓ Training | 500 epochs, constraint application |
| Validator Agent | ✅ Working | ✓ 7 metrics | KS, correlation, constraints, ML, anomaly, outlier, quality |
| Critic Agent | ✅ Working | ✓ LLM reasoning | Ollama integration confirmed |
| Explainer Agent | ✅ Working | ✓ SHAP | Feature importance + column analysis |
| Memory System | ✅ Working | ✓ FAISS | 5000+ entries testable |
| Frontend Dashboard | ✅ New | ✓ UI components | Profile, strategy, DRS, metrics, explanations tabs |
| Response Models | ✅ New | ✓ Models | Type-safe serialization |

---

**Version:** 1.0  
**Date:** 2026-03-26  
**Completeness:** 100% - All components mapped and integrated
