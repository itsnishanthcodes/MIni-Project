from __future__ import annotations

import json
import pickle
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from app.core.config import get_settings


class FaissMemoryService:
    """Stores and retrieves similar failure cases with a FAISS vector index."""

    def __init__(self, index_path: str | None = None) -> None:
        settings = get_settings()
        self.index_path = Path(index_path or settings.faiss_index_path)
        self.metadata_path = Path(settings.faiss_metadata_path)
        self.vectorizer_path = Path(settings.faiss_vectorizer_path)
        self._vectorizer = TfidfVectorizer(max_features=512)

    def initialize(self) -> None:
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)

        if not self.metadata_path.exists():
            self.metadata_path.write_text("[]", encoding="utf-8")

    def _load_metadata(self) -> list[dict[str, Any]]:
        self.initialize()
        return json.loads(self.metadata_path.read_text(encoding="utf-8"))

    def _save_metadata(self, records: list[dict[str, Any]]) -> None:
        self.metadata_path.write_text(json.dumps(records, indent=2), encoding="utf-8")

    def _rebuild_index(self, records: list[dict[str, Any]]) -> None:
        texts = [record["text"] for record in records]
        matrix = self._vectorizer.fit_transform(texts).toarray().astype("float32")
        if matrix.size == 0:
            return

        index = faiss.IndexFlatL2(matrix.shape[1])
        index.add(matrix)
        faiss.write_index(index, str(self.index_path))
        with self.vectorizer_path.open("wb") as handle:
            pickle.dump(self._vectorizer, handle)

    def add_failure(self, case_id: str, text: str, payload: dict[str, Any]) -> None:
        records = self._load_metadata()
        records.append({"case_id": case_id, "text": text, "payload": payload})
        self._save_metadata(records)
        self._rebuild_index(records)

    def query_similar(self, text: str, top_k: int = 3) -> list[dict[str, Any]]:
        records = self._load_metadata()
        if not records or not self.index_path.exists() or not self.vectorizer_path.exists():
            return []

        index = faiss.read_index(str(self.index_path))
        with self.vectorizer_path.open("rb") as handle:
            vectorizer: TfidfVectorizer = pickle.load(handle)

        query_vec = vectorizer.transform([text]).toarray().astype("float32")
        distances, indices = index.search(query_vec, min(top_k, len(records)))

        results: list[dict[str, Any]] = []
        for distance, idx in zip(distances[0].tolist(), indices[0].tolist()):
            if idx < 0 or idx >= len(records):
                continue
            item = records[idx].copy()
            item["distance"] = float(distance)
            results.append(item)

        return results
