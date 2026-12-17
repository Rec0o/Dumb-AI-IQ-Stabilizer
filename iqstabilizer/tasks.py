from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    difficulty: str
    tags: tuple[str, ...]
    source_file: str
    entrypoint: str
    repo_dir: Path
    tests_dir: Path
    prompt_text: str
    timeout_sec: int
    standard_fixture: Path | None
    dir: Path


def load_tasks(tasks_dir: Path) -> list[Task]:
    tasks_dir = Path(tasks_dir)
    if not tasks_dir.is_dir():
        raise FileNotFoundError(f"找不到题目目录：{tasks_dir}")
    tasks: list[Task] = []
    for task_dir in sorted(p for p in tasks_dir.iterdir() if p.is_dir()):
        meta_path = task_dir / "task.json"
        if not meta_path.exists():
            continue
        meta: dict[str, Any] = json.loads(meta_path.read_text(encoding="utf-8"))
        prompt_path = task_dir / "prompt.md"
        if not prompt_path.exists():
            raise FileNotFoundError(f"{task_dir} 缺少 prompt.md")
        repo_dir = task_dir / "repo"
        tests_dir = task_dir / "tests"
        if not repo_dir.is_dir() or not tests_dir.is_dir():
            raise FileNotFoundError(f"{task_dir} 缺少 repo/ 或 tests/")
        source_file = str(meta["source_file"])
        if Path(source_file).is_absolute() or ".." in Path(source_file).parts:
            raise ValueError(f"{task_dir}: source_file 必须是 repo 内的相对路径")
        standard_fixture = task_dir / "standard.json"
        tasks.append(
            Task(
                id=str(meta["id"]),
                title=str(meta.get("title", meta["id"])),
                difficulty=str(meta.get("difficulty", "unknown")),
                tags=tuple(meta.get("tags", [])),
                source_file=source_file,
                entrypoint=str(meta["entrypoint"]),
                repo_dir=repo_dir,
                tests_dir=tests_dir,
                prompt_text=prompt_path.read_text(encoding="utf-8").strip(),
                timeout_sec=int(meta.get("timeout_sec", 15)),
                standard_fixture=standard_fixture if standard_fixture.exists() else None,
                dir=task_dir,
            )
        )
    if not tasks:
        raise ValueError(f"{tasks_dir} 里没有可用题目")
    return tasks


def starter_code(task: Task) -> str:
    return (task.repo_dir / task.source_file).read_text(encoding="utf-8")
