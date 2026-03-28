from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.models.schemas import GenerateRequest, JobResponse, RowExplainResponse, SynthesisResponse, UploadResponse
from app.services.dataset_service import DatasetService
from app.services.report_service import ReportService
from app.workflows.pipeline import SynthesisPipeline

router = APIRouter()
_pipeline = SynthesisPipeline()
_dataset_service = DatasetService()
_report_service = ReportService()
_jobs: dict[str, dict[str, Any]] = {}
logger = logging.getLogger(__name__)


@router.post("/upload", response_model=UploadResponse)
async def upload_dataset(file: UploadFile = File(...)) -> UploadResponse:
    try:
        uploaded = await _dataset_service.save_upload(file)
        return UploadResponse(**uploaded)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/generate", response_model=JobResponse)
async def run_synthesis(payload: GenerateRequest) -> JobResponse:
    from uuid import uuid4

    job_id = str(uuid4())
    _jobs[job_id] = {"status": "queued"}
    _start_background_job(job_id, payload)
    return JobResponse(job_id=job_id, status="queued")


@router.post("/generate/sync", response_model=SynthesisResponse)
async def run_synthesis_sync(payload: GenerateRequest) -> SynthesisResponse:
    try:
        return _pipeline.run(payload)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Synthesis pipeline failed")
        raise HTTPException(status_code=500, detail="Pipeline execution failed") from exc


def _run_background_job(job_id: str, payload: GenerateRequest) -> None:
    _jobs[job_id] = {"status": "running"}
    try:
        response = _pipeline.run(payload)
        _jobs[job_id] = {"status": "completed", "run_id": response.run_id, "result": response.model_dump()}
    except Exception as exc:  # pragma: no cover
        _jobs[job_id] = {"status": "failed", "error": str(exc)}


def _start_background_job(job_id: str, payload: GenerateRequest) -> None:
    worker = threading.Thread(target=_run_background_job, args=(job_id, payload), daemon=True)
    worker.start()


@router.post("/generate/background")
async def run_synthesis_background(payload: GenerateRequest) -> dict[str, str]:
    from uuid import uuid4

    job_id = str(uuid4())
    _jobs[job_id] = {"status": "queued"}
    _start_background_job(job_id, payload)
    return {"job_id": job_id, "status": "queued"}


@router.get("/jobs/{job_id}")
async def get_job_status(job_id: str) -> dict[str, Any]:
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return _jobs[job_id]


@router.get("/report/{run_id}")
async def get_report(run_id: str) -> dict[str, Any]:
    try:
        return _report_service.get_report(run_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/download/{run_id}")
async def download_synthetic_csv(run_id: str) -> FileResponse:
    try:
        report = _report_service.get_report(run_id)
        synthetic_path = report.get("synthetic_path")
        if not synthetic_path:
            raise HTTPException(status_code=404, detail="Synthetic dataset path not found in report.")

        file_path = Path(synthetic_path)
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Synthetic dataset file not found.")

        return FileResponse(
            path=str(file_path),
            media_type="text/csv",
            filename=file_path.name,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/explain/{run_id}/{row_id}", response_model=RowExplainResponse)
async def explain_row(run_id: str, row_id: int) -> RowExplainResponse:
    try:
        return _pipeline.explain_row(run_id=run_id, row_id=row_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/agents/logs/{run_id}")
async def get_agent_logs(run_id: str) -> dict[str, Any]:
    try:
        return {"run_id": run_id, "logs": _pipeline.get_agent_logs(run_id=run_id)}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
