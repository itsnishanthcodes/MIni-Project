from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.config import get_settings


class ReportService:
    def __init__(self) -> None:
        self.report_dir: Path = get_settings().reports_dir_obj
        self.report_dir.mkdir(parents=True, exist_ok=True)

    def save_report(self, run_id: str, report: dict[str, Any]) -> Path:
        path = self.report_dir / f"{run_id}.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return path

    def get_report(self, run_id: str) -> dict[str, Any]:
        path = self.report_dir / f"{run_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"Report '{run_id}' not found.")
        return json.loads(path.read_text(encoding="utf-8"))
