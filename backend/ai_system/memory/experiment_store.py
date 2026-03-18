"""Persistent store for experiment memory and deduplication."""

from __future__ import annotations

import hashlib
import json
from difflib import SequenceMatcher
from pathlib import Path

from ai_system.models import ExperimentRecord


class ExperimentStore:
    """JSONL-backed experiment memory with similarity lookup."""

    def __init__(self, file_path: Path) -> None:
        self.file_path = file_path
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            self.file_path.write_text("", encoding="utf-8")

    def append(self, record: ExperimentRecord) -> None:
        payload = {
            "experiment_id": record.experiment_id,
            "task_id": record.task_id,
            "node_id": record.node_id,
            "agent_type": record.agent_type,
            "code_patch": record.code_patch,
            "patch_hash": self._patch_hash(record.code_patch),
            "metrics": record.metrics,
            "score": record.score,
            "status": record.status,
            "timestamp": record.timestamp,
        }
        with self.file_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=True) + "\n")

    def find_similar(self, task_id: str, patch: str, threshold: float = 0.9) -> bool:
        patch_hash = self._patch_hash(patch)
        for row in self._read_all():
            if row.get("task_id") != task_id:
                continue
            existing = str(row.get("code_patch", ""))
            if row.get("patch_hash") == patch_hash:
                return True
            if SequenceMatcher(a=existing, b=patch).ratio() >= threshold:
                return True
        return False

    def count(self) -> int:
        return len(self._read_all())

    def get_task_records(self, task_id: str) -> list[dict[str, object]]:
        return [row for row in self._read_all() if row.get("task_id") == task_id]

    def get_best_record(self, task_id: str) -> dict[str, object] | None:
        task_rows = self.get_task_records(task_id)
        if not task_rows:
            return None
        ordered = sorted(task_rows, key=lambda row: float(row.get("score", 0.0)), reverse=True)
        return ordered[0]

    def _read_all(self) -> list[dict[str, object]]:
        rows: list[dict[str, object]] = []
        content = self.file_path.read_text(encoding="utf-8").strip()
        if not content:
            return rows
        for line in content.splitlines():
            rows.append(json.loads(line))
        return rows

    @staticmethod
    def _patch_hash(patch: str) -> str:
        return hashlib.sha1(patch.encode()).hexdigest()
