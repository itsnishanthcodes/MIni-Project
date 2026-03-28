# Cognitive Synthetic Data Engine - Implementation Guide

## Step-by-Step Deployment & Integration

### Phase 1: Environment Setup

#### 1.1 Verify Python Environment
```bash
# Activate environment
cd /d "D:\VS_CODE_PROJECTS\MIni Project"
& "D:\VS_CODE_PROJECTS\MIni Project\.venv\Scripts\Activate.ps1"

# Verify Python
python --version  # Should be 3.12+
pip --version
```

#### 1.2 Install/Verify Dependencies
```bash
cd synthetiguard-x

# Install core dependencies
pip install pandas numpy scipy scikit-learn
pip install ctgan sdv
pip install fastapi uvicorn pydantic
pip install sqlalchemy
pip install faiss-cpu
pip install shap
pip install ollama
pip install langchain

# Install frontend dependencies
cd frontend
npm install
npm install recharts # For visualizations
cd ..
```

#### 1.3 Verify .env Configuration
```bash
# Check/create .env file
cat .env.example > .env

# Edit .env with your settings:
# - API_HOST=0.0.0.0
# - API_PORT=8000
# - LLM_MODEL=mistral
# - LLM_HOST=http://localhost:11434
# - DATABASE_URL=sqlite:///./artifacts/synthesis.db
# - CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

#### 1.4 Create Required Directories
```bash
mkdir -p artifacts
mkdir -p data/raw
mkdir -p data/synthetic
mkdir -p logs
```

---

### Phase 2: Core Module Integration

#### 2.1 Update app/core/config.py
Add the new cognitive configuration:
```python
# app/core/config.py

from dotenv import load_dotenv
from app.core.cognitive_config import CognitiveEngineConfig

load_dotenv()

# Load cognitive config
COGNITIVE_CONFIG = CognitiveEngineConfig.from_env()

# Legacy config (for backward compatibility)
API_HOST = COGNITIVE_CONFIG.api_host
API_PORT = COGNITIVE_CONFIG.api_port
DATABASE_URL = COGNITIVE_CONFIG.database_url
CORS_ORIGINS = COGNITIVE_CONFIG.cors_origins
```

#### 2.2 Register New Profiler Service
File: `app/services/profiler_service.py`

```python
from app.core.advanced_profiler import AdvancedProfiler

class ProfilerService:
    """Service wrapper for advanced profiler."""
    
    @staticmethod
    def profile(df, sample_size=10000):
        """Profile dataset."""
        profiler = AdvancedProfiler()
        return profiler.profile_dataset(df, sample_size)
    
    @staticmethod
    def get_profile_summary(profile):
        """Extract summary from profile."""
        from app.models.cognitive_models import ProfileSummary
        
        data_type_distribution = {}
        for dtype in set(profile['data_types'].values()):
            data_type_distribution[dtype] = sum(1 for v in profile['data_types'].values() if v == dtype)
        
        return ProfileSummary(
            row_count=profile['row_count'],
            column_count=profile['column_count'],
            density=profile['density'],
            noise_level=profile['noise_level'],
            correlation_strength=profile['correlation_strength'],
            data_type_distribution=data_type_distribution,
            temporal_features=profile['temporal_features'],
            derived_columns_detected=len(profile['derived_columns']),
            anomalies_detected=profile['anomaly_patterns'],
        )
```

#### 2.3 Update Pipeline with Strategy Selector
File: `app/workflows/pipeline.py` (enhancement)

```python
from app.core.cognitive_config import StrategySelector

class EnhancedPipeline:
    """Enhanced pipeline with cognitive strategy selection."""
    
    async def run(self, request):
        # 1. Profile dataset
        profile = await self._profile_dataset(request.dataset_id)
        
        # 2. Select strategy based on profile
        previous_verdict = self._get_previous_verdict(request.dataset_id)
        previous_drs = self._get_previous_drs(request.dataset_id)
        
        strategy_decision = StrategySelector.select_strategy(
            profile=profile,
            previous_verdict=previous_verdict,
            previous_drs=previous_drs,
        )
        
        print(f"🧠 Strategy Selected: {strategy_decision.reason}")
        
        # 3. Generate with strategy
        synthetic_data = await self._generate_with_strategy(
            dataset_id=request.dataset_id,
            strategy=strategy_decision,
            target_rows=request.target_rows,
        )
        
        # 4. Validate
        validation = await self._validate(synthetic_data)
        
        # 5. Compute DRS
        drs_breakdown = self._compute_drs(
            profile=profile,
            validation=validation,
            strategy=strategy_decision,
        )
        
        # 6. Critic verdict
        critic = await self._run_critic(validation, drs_breakdown)
        
        # 7. Adaptive retry if needed
        if critic['verdict'] == 'REJECT' and not request.retrain:
            print("🔄 Adaptive Retry Triggered")
            synthetic_data, validation, drs_breakdown, critic = await self._retry_with_retrain()
        
        # 8. Explainability
        explanations = await self._generate_explanations(
            profile=profile,
            validation=validation,
            critic=critic,
        )
        
        # 9. Memory update
        await self._update_memory(profile, strategy_decision, drs_breakdown, critic)
        
        return {
            "profile": profile,
            "strategy": strategy_decision,
            "validation": validation,
            "drs_breakdown": drs_breakdown,
            "critic": critic,
            "explanations": explanations,
        }
```

---

### Phase 3: API Enhancement

#### 3.1 Import New Models
File: `app/api/routes.py`

```python
from app.models.cognitive_models import (
    CognitiveResponse,
    ResponseBuilder,
    ProfileSummary,
    StrategySummary,
    VerdictEnum,
)
```

#### 3.2 Update Response Building
```python
@router.post("/api/v1/synthesis/generate/sync")
async def generate_synthetic_sync(request: GenerationRequest) -> Dict:
    """Enhanced sync generation with cognitive features."""
    
    try:
        synthesis_id = str(uuid.uuid4())
        start_time = datetime.now()
        
        # Run enhanced pipeline
        result = await pipeline.run(request)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Build comprehensive response
        response = {
            "status": "completed",
            "metadata": {
                "synthesis_id": synthesis_id,
                "dataset_id": request.dataset_id,
                "duration_seconds": duration,
            },
            "profile": result["profile"],
            "strategy": result["strategy"].to_dict(),
            "validation_metrics": result["validation"],
            "drs_breakdown": result["drs_breakdown"],
            "critic": result["critic"],
            "explanations": result["explanations"],
        }
        
        # Save to database
        await save_synthesis_result(response)
        
        return response
        
    except Exception as e:
        return ResponseBuilder.error_response(
            dataset_id=request.dataset_id,
            synthesis_id=synthesis_id,
            error=str(e),
        )
```

---

### Phase 4: Frontend Dashboard Enhancement

#### 4.1 Create Dashboard Component
File: `frontend/components/CognitiveDashboard.tsx`

```typescript
import React, { useState } from 'react';
import { PIE_CHART, LINE_CHART, BAR_CHART } from 'recharts';

export const CognitiveDashboard = ({ result }) => {
  const [activeTab, setActiveTab] = useState('overview');
  
  return (
    <div className="cognitive-dashboard">
      {/* Executive Summary */}
      <div className="summary-cards">
        <SummaryCard 
          title="DRS Score" 
          value={result.drs_breakdown.overall_drs}
          target={70}
          icon="📊"
        />
        <SummaryCard 
          title="Verdict" 
          value={result.critic.verdict}
          color={result.critic.verdict === 'ACCEPT' ? 'green' : 'red'}
          icon="✓"
        />
        <SummaryCard 
          title="Strategy" 
          value={result.strategy.selected_strategy}
          icon="🎯"
        />
        <SummaryCard 
          title="Duration" 
          value={`${result.metadata.duration_seconds}s`}
          icon="⏱️"
        />
      </div>
      
      {/* Tab Navigation */}
      <Tabs activeTab={activeTab} onTabChange={setActiveTab}>
        
        {/* Profile Tab */}
        <TabPanel name="profile">
          <ProfileViewer profile={result.profile} />
        </TabPanel>
        
        {/* Strategy Tab */}
        <TabPanel name="strategy">
          <StrategyViewer strategy={result.strategy} />
        </TabPanel>
        
        {/* DRS Breakdown */}
        <TabPanel name="drs">
          <DRSBreakdownChart breakdown={result.drs_breakdown} />
        </TabPanel>
        
        {/* Validation Metrics */}
        <TabPanel name="validation">
          <ValidationMetricsViewer metrics={result.validation_metrics} />
        </TabPanel>
        
        {/* Explanations */}
        <TabPanel name="explanations">
          <ExplanationPanel explanations={result.explanations} />
        </TabPanel>
        
        {/* Memory Insights */}
        <TabPanel name="memory">
          <MemoryReportViewer memory={result.memory_report} />
        </TabPanel>
        
      </Tabs>
    </div>
  );
};

const DRSBreakdownChart = ({ breakdown }) => {
  const data = [
    { name: 'KS Test', value: breakdown.ks_component, weight: 0.35 },
    { name: 'Correlation', value: breakdown.correlation_component, weight: 0.25 },
    { name: 'Constraints', value: breakdown.constraint_component, weight: 0.20 },
    { name: 'ML Utility', value: breakdown.ml_component, weight: 0.20 },
    { name: 'Anomalies', value: breakdown.anomaly_component, weight: 0.10 },
    { name: 'Outliers', value: breakdown.outlier_component, weight: 0.10 },
  ];
  
  return (
    <div className="drs-breakdown">
      <h3>DRS Component Contribution (Total: {breakdown.overall_drs.toFixed(2)})</h3>
      <BarChart data={data} dataKey="value" />
      <div className="weights">
        <h4>Dynamic Weights Applied:</h4>
        {Object.entries(breakdown.weights_applied).map(([component, weight]) => (
          <div key={component} className="weight-item">
            <span>{component}</span>
            <span className="weight-value">{(weight * 100).toFixed(1)}%</span>
          </div>
        ))}
      </div>
    </div>
  );
};
```

#### 4.2 Add Cognitive UI Components
```typescript
// frontend/components/ExplanationPanel.tsx
export const ExplanationPanel = ({ explanations }) => {
  return (
    <div className="explanations">
      <h3>Generation Narrative</h3>
      <p>{explanations.generation_narrative}</p>
      
      <h3>Column-Level Analysis</h3>
      <table>
        <thead>
          <tr>
            <th>Column</th>
            <th>Distribution Shift</th>
            <th>Relationship Drift</th>
            <th>Tail Behavior</th>
            <th>Drivers</th>
          </tr>
        </thead>
        <tbody>
          {explanations.column_explanations.map((col) => (
            <tr key={col.column}>
              <td>{col.column}</td>
              <td>{col.distribution_shift.toFixed(3)}</td>
              <td>{col.relationship_drift.toFixed(3)}</td>
              <td>{col.tail_behavior_change.toFixed(3)}</td>
              <td>{col.drivers.join(', ')}</td>
            </tr>
          ))}
        </tbody>
      </table>
      
      {explanations.why_rejected && (
        <div className="rejection-box">
          <h3>Why Rejected</h3>
          <p>{explanations.why_rejected}</p>
        </div>
      )}
    </div>
  );
};
```

---

### Phase 5: Testing & Validation

#### 5.1 Integration Test
File: `tests/test_cognitive_integration.py`

```python
import pytest
import pandas as pd
from app.core.cognitive_config import StrategySelector
from app.core.advanced_profiler import AdvancedProfiler
from app.services.profiler_service import ProfilerService

class TestCognitiveIntegration:
    
    @pytest.fixture
    def sample_dataset(self):
        return pd.DataFrame({
            'customer_id': range(5000),
            'age': np.random.randint(18, 80, 5000),
            'tenure_months': np.random.randint(1, 120, 5000),
            'monthly_charges': np.random.uniform(20, 200, 5000),
            'churn': np.random.choice([0, 1], 5000),
        })
    
    def test_profiler(self, sample_dataset):
        """Test advanced profiler."""
        profile = AdvancedProfiler.profile_dataset(sample_dataset)
        
        assert profile['row_count'] == 5000
        assert profile['column_count'] == 5
        assert 0 <= profile['density'] <= 1
        assert 0 <= profile['noise_level'] <= 1
        print("✓ Profiler test passed")
    
    def test_strategy_selector(self, sample_dataset):
        """Test strategy selection."""
        profile = AdvancedProfiler.profile_dataset(sample_dataset)
        
        strategy = StrategySelector.select_strategy(profile)
        
        assert strategy.primary_engine in [str(s) for s in StrategyType]
        assert strategy.reason != ""
        print(f"✓ Strategy selected: {strategy.primary_engine}")
    
    def test_pipeline_flow(self, sample_dataset):
        """Test complete pipeline flow."""
        # This would integrate all components
        pass

@pytest.mark.asyncio
async def test_api_endpoint():
    """Test API endpoint with full response."""
    client = TestClient(app)
    
    # Upload dataset
    response = client.post("/api/v1/synthesis/upload", files={...})
    dataset_id = response.json()['dataset_id']
    
    # Generate with all cognitive features
    response = client.post("/api/v1/synthesis/generate/sync", json={
        "dataset_id": dataset_id,
        "target_rows": 1000,
    })
    
    assert response.status_code == 200
    result = response.json()
    
    # Verify cognitive response structure
    assert "profile" in result
    assert "strategy" in result
    assert "drs_breakdown" in result
    assert "critic" in result
    assert "explanations" in result
    assert "memory_report" in result
    
    print("✓ Full cognitive API test passed")
```

#### 5.2 Run Tests
```bash
# Run all tests
pytest tests/test_cognitive_integration.py -v

# Run specific test
pytest tests/test_cognitive_integration.py::TestCognitiveIntegration::test_profiler -v
```

---

### Phase 6: Running the System

#### 6.1 Terminal 1: Start Backend
```powershell
# Activate environment
cd /d "D:\VS_CODE_PROJECTS\MIni Project"
& "D:\VS_CODE_PROJECTS\MIni Project\.venv\Scripts\Activate.ps1"

# Start backend
cd synthetiguard-x
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Expected output:
# INFO:     Uvicorn running on http://0.0.0.0:8000
# INFO:     Cognitive Synthetic Data Engine initialized
```

#### 6.2 Terminal 2: Start Frontend
```powershell
# In another terminal
cd /d "D:\VS_CODE_PROJECTS\MIni Project\synthetiguard-x\frontend"

# Start frontend
npm run dev

# Expected output:
# ▲ Next.js 14.2.5
# - Local: http://127.0.0.1:3000
```

#### 6.3 Start Ollama (if not running)
```powershell
# In another terminal
ollama serve

# Or if already running as service, skip this
```

#### 6.4 Access the System
- **Dashboard**: http://127.0.0.1:3000
- **API Docs**: http://127.0.0.1:8000/docs
- **API Redoc**: http://127.0.0.1:8000/redoc

---

### Phase 7: Usage Examples

#### 7.1 Complete Workflow
```python
import requests
import pandas as pd

BASE_URL = "http://127.0.0.1:8000/api/v1/synthesis"

# 1. Upload dataset
with open('data/raw/customer_data.csv', 'rb') as f:
    response = requests.post(
        f"{BASE_URL}/upload",
        files={'file': f}
    )
    dataset_id = response.json()['dataset_id']
    print(f"📁 Dataset uploaded: {dataset_id}")

# 2. Generate synthetic data (sync)
response = requests.post(
    f"{BASE_URL}/generate/sync",
    json={
        "dataset_id": dataset_id,
        "target_rows": 1000,
        "retrain": True,
    }
)

result = response.json()

# 3. Access comprehensive results
print("\n=== COGNITIVE SYNTHETIC DATA ENGINE RESULTS ===\n")

print(f"📊 Profile Summary:")
print(f"  - Rows: {result['profile']['row_count']}")
print(f"  - Columns: {result['profile']['column_count']}")
print(f"  - Density: {result['profile']['density']:.2%}")

print(f"\n🎯 Strategy Selected:")
print(f"  - Engine: {result['strategy']['selected_strategy']}")
print(f"  - Reasoning: {result['strategy']['reasoning']}")

print(f"\n📈 DRS Breakdown:")
print(f"  - Overall Score: {result['drs_breakdown']['overall_drs']:.2f}")
print(f"  - KS Component: {result['drs_breakdown']['ks_component']:.2f}")
print(f"  - Correlation: {result['drs_breakdown']['correlation_component']:.2f}")

print(f"\n✓ Verdict:")
print(f"  - Decision: {result['critic']['verdict']}")
print(f"  - Reasoning: {result['critic']['primary_reason']}")

print(f"\n💡 Explanations:")
print(f"  - Generation Narrative: {result['explanations']['generation_narrative'][:100]}...")
print(f"  - Column Explanations: {len(result['explanations']['column_explanations'])} columns analyzed")

print(f"\n🧠 Memory Insights:")
print(f"  - Similar Cases Found: {result['memory_report']['has_similar_cases']}")
print(f"  - Recommendations: {len(result['memory_report']['recommendations'])}")
```

#### 7.2 Dashboard Usage
```
1. Navigate to http://127.0.0.1:3000
2. Click "Upload Dataset"
3. Select CSV file
4. Click "Generate"
5. View comprehensive dashboard with:
   - Profile overview
   - Strategy reasoning
   - DRS component breakdown
   - Validation metrics
   - Column-level explanations
   - Memory recommendations
```

---

### Phase 8: Monitoring & Maintenance

#### 8.1 Health Check Endpoint
```python
@app.get("/api/v1/health")
async def health_check():
    return {
        "status": "healthy",
        "components": {
            "database": check_database(),
            "memory_index": check_memory_index(),
            "llm_service": check_llm_service(),
            "ctgan_service": check_ctgan_service(),
        },
        "timestamp": datetime.now().isoformat(),
    }
```

#### 8.2 Logging
```python
import logging

logger = logging.getLogger("cognitive_engine")
logger.setLevel(logging.INFO)

# Log key decisions
logger.info(f"🧠 Strategy Selected: {strategy.selected_strategy}")
logger.info(f"📊 DRS Computed: {drs_breakdown.overall_drs:.2f}")
logger.info(f"✓ Verdict: {critic.verdict}")
```

#### 8.3 Backup & Recovery
```bash
# Backup database
cp artifacts/synthesis.db artifacts/synthesis_backup_$(date +%Y%m%d_%H%M%S).db

# Backup memory index
cp artifacts/memory_index.faiss artifacts/memory_index_backup_$(date +%Y%m%d_%H%M%S).faiss
```

---

### Phase 9: Production Deployment

#### 9.1 Docker Setup (Optional)
```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
COPY frontend ./frontend

EXPOSE 8000 3000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### 9.2 Environment Configuration
```bash
# Production .env
API_HOST=0.0.0.0
API_PORT=8000
DATABASE_URL=postgresql://user:pass@host:5432/cognitive_db
LLM_MODEL=mistral
LOG_LEVEL=INFO
CORS_ORIGINS=https://yourdomain.com
```

---

## ✅ Implementation Checklist

- [ ] Phase 1: Environment setup complete
- [ ] Phase 2: Core modules integrated
- [ ] Phase 3: API endpoints enhanced
- [ ] Phase 4: Frontend dashboard updated
- [ ] Phase 5: Tests passing (✓ critical tests)
- [ ] Phase 6: System running (backend + frontend + Ollama)
- [ ] Phase 7: End-to-end workflow tested
- [ ] Phase 8: Monitoring configured
- [ ] Phase 9: Production ready (optional)

---

## 🚀 Quick Start (5 minutes)

```powershell
# Terminal 1: Backend
cd /d "D:\VS_CODE_PROJECTS\MIni Project"
& ".\.venv\Scripts\Activate.ps1"
cd synthetiguard-x
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal 2: Frontend
cd /d "D:\VS_CODE_PROJECTS\MIni Project\synthetiguard-x\frontend"
npm run dev

# Terminal 3: Ollama (if needed)
ollama serve

# Open browser
http://127.0.0.1:3000
```

---

## 📞 Support & Troubleshooting

### Common Issues

**Issue**: CORS errors
**Solution**: Check CORS_ORIGINS in .env matches your frontend URL

**Issue**: LLM timeouts
**Solution**: Ensure Ollama is running: `ollama serve`

**Issue**: Database locked
**Solution**: Kill all python instances and restart

**Issue**: Out of memory
**Solution**: Reduce sample_size in profiler or use streaming mode

---

**Version:** 1.0  
**Date:** 2026-03-26  
**Status:** Production-Ready
