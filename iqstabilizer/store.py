from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .util import write_json


class Store:
    """本地数据目录：runs.jsonl + artifacts/ + standards/。"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.artifacts_dir = self.root / "artifacts"
        self.standards_dir = self.root / "standards"
        self.root.mkdir(parents=True, exist_ok=True)
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        self.standards_dir.mkdir(parents=True, exist_ok=True)
        self.runs_path = self.root / "runs.jsonl"

    def append_run(self, record: dict[str, Any]) -> None:
        with self.runs_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def read_runs(self) -> list[dict[str, Any]]:
        if not self.runs_path.exists():
            return []
        records: list[dict[str, Any]] = []
        for line in self.runs_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return records

    def save_artifact(self, run_id: str, name: str, content: Any) -> str:
        if Path(name).name != name:
            raise ValueError(f"artifact 名称不能带路径：{name!r}")
        path = self.artifacts_dir / run_id / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, (dict, list)):
            text = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
            path.write_text(text, encoding="utf-8")
        elif isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(str(content), encoding="utf-8")
        return path.relative_to(self.root).as_posix()

    def save_standard(self, standard: dict[str, Any]) -> Path:
        path = self.standards_dir / str(standard["task_id"]) / f"{standard['id']}.json"
        write_json(path, standard)
        return path

    def latest_standard(self, task_id: str) -> dict[str, Any] | None:
        folder = self.standards_dir / task_id
        if not folder.is_dir():
            return None
        candidates: list[dict[str, Any]] = []
        for path in folder.glob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(data, dict):
                candidates.append(data)
        if not candidates:
            return None
        candidates.sort(key=lambda item: (str(item.get("created_at", "")), str(item.get("id", ""))))
        return candidates[-1]

    def latest_group(self, phase: str) -> str | None:
        for record in reversed(self.read_runs()):
            if record.get("phase") == phase and record.get("group"):
                return str(record["group"])
        return None
