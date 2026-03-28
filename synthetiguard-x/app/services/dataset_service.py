from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd
from fastapi import UploadFile

from app.core.config import get_settings


class DatasetService:
    """Handles dataset ingestion and persistence."""

    def __init__(self) -> None:
        settings = get_settings()
        self.upload_dir = settings.uploads_dir_obj
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.registry_path = self.upload_dir / "dataset_registry.json"
        if not self.registry_path.exists():
            self.registry_path.write_text("{}", encoding="utf-8")

    def _load_registry(self) -> dict[str, Any]:
        return json.loads(self.registry_path.read_text(encoding="utf-8"))

    def _save_registry(self, registry: dict[str, Any]) -> None:
        self.registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")

    async def save_upload(self, file: UploadFile) -> dict[str, Any]:
        if not file.filename or not file.filename.lower().endswith(".csv"):
            raise ValueError("Only CSV files are supported.")

        dataset_id = str(uuid4())
        safe_name = file.filename.replace(" ", "_")
        output_path = self.upload_dir / f"{dataset_id}_{safe_name}"

        content = await file.read()
        output_path.write_bytes(content)

        df = pd.read_csv(output_path)
        registry = self._load_registry()
        registry[dataset_id] = {
            "dataset_id": dataset_id,
            "file_name": file.filename,
            "path": str(output_path),
            "rows": int(len(df)),
            "columns": list(df.columns),
        }
        self._save_registry(registry)

        return {
            "dataset_id": dataset_id,
            "file_name": file.filename,
            "rows": int(len(df)),
            "columns": list(df.columns),
            "preview": df.head(5).to_dict(orient="records"),
        }

    def get_dataset(self, dataset_id: str) -> tuple[dict[str, Any], pd.DataFrame]:
        registry = self._load_registry()
        if dataset_id not in registry:
            raise FileNotFoundError(f"Dataset '{dataset_id}' not found.")

        metadata = registry[dataset_id]
        df = pd.read_csv(metadata["path"])
        return metadata, df
