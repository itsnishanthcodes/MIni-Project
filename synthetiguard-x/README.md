# SynthetiGuard-X: Cognitive Synthetic Data Engine

Production-grade multi-agent synthetic data platform with FastAPI backend, LangChain agent orchestration, CTGAN generation, explainability, FAISS memory, and a Next.js dashboard.

## Folder Structure

```text
synthetiguard-x/
├── app/
│   ├── agents/
│   │   ├── critic_agent.py
│   │   ├── explainer_agent.py
│   │   ├── generator_agent.py
│   │   ├── orchestrator.py
│   │   └── validator_agent.py
│   ├── api/v1/endpoints/
│   │   ├── health.py
│   │   └── synthesis.py
│   ├── core/
│   │   ├── config.py
│   │   ├── llm.py
│   │   └── logging.py
│   ├── models/schemas.py
│   ├── services/
│   │   ├── ctgan_service.py
│   │   ├── dataset_service.py
│   │   ├── explainability_service.py
│   │   ├── faiss_memory_service.py
│   │   ├── report_service.py
│   │   ├── schema_graph_service.py
│   │   └── validation_service.py
│   └── workflows/pipeline.py
├── frontend/
│   ├── app/
│   │   ├── dashboard/page.tsx
│   │   ├── explainability/page.tsx
│   │   ├── globals.css
│   │   ├── layout.tsx
│   │   └── page.tsx
│   ├── components/
│   ├── lib/api.ts
│   └── Dockerfile
├── tests/unit/test_health.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Backend Features

- FastAPI endpoints for upload, generation, and reports.
- Multi-agent orchestration:
  - Generator Agent (CTGAN training + synthesis)
  - Validator Agent (KS, quality, correlation)
  - Critic Agent (LLM + rule-backed accept/reject)
  - Explainer Agent (SHAP + narrative)
- Schema graph reasoning via NetworkX.
- Data Reality Score (DRS) on 0-100 scale.
- FAISS memory for failed run retrieval.
- JSON report persistence and synthetic CSV export.

## Frontend Features

- Next.js App Router + Tailwind + Axios.
- Upload page for CSV ingestion.
- Dashboard page for pipeline execution and metrics.
- Correlation heatmaps and synthetic preview.
- Explainability page with SHAP feature importance and row-level explanations.

## 1. Local Setup (Backend)

```bash
cd synthetiguard-x
python -m venv .venv
. .venv/Scripts/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Create `.env` from `.env.example` and adjust:

- `LLM_PROVIDER=ollama` for local Llama3 (requires Ollama service)
- `LLM_PROVIDER=openai` with `OPENAI_API_KEY` for OpenAI

Run backend:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs:

```text
http://localhost:8000/docs
```

## 2. Local Setup (Frontend)

```bash
cd synthetiguard-x/frontend
npm install
cp .env.example .env.local
npm run dev
```

Frontend app:

```text
http://localhost:3000
```

## 3. Docker Setup

From `synthetiguard-x`:

```bash
docker compose up --build
```

Services:

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:3000`

## 4. API Testing Steps

1. Upload CSV:

```bash
curl -X POST "http://localhost:8000/api/v1/synthesis/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@../data/raw/example_customer_churn.csv"
```

2. Generate synthetic data:

```bash
curl -X POST "http://localhost:8000/api/v1/synthesis/generate" \
  -H "Content-Type: application/json" \
  -d '{"dataset_id":"<DATASET_ID>","target_rows":500,"quality_threshold":0.8}'
```

3. Fetch report:

```bash
curl "http://localhost:8000/api/v1/synthesis/report/<RUN_ID>"
```

## 5. Example Dataset

Use `../data/raw/example_customer_churn.csv` to validate upload and synthetic generation.

## 6. DRS Formula

The Data Reality Score is calculated as:

- `KS pass-rate` weighted 45%
- `Correlation fidelity` weighted 35%
- `Quality consistency` weighted 20%

Final score:

```text
DRS = (0.45 * ks_pass_rate + 0.35 * corr_score + 0.20 * quality_score) * 100
```

## 7. Deployment Notes

- Backend can be deployed to Render/Railway using the provided Dockerfile.
- Frontend can be deployed to Vercel; set `NEXT_PUBLIC_API_BASE_URL` to your backend URL.
- Ensure persistent storage for `data/` and `artifacts/` if reports/models are needed across restarts.
