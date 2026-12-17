from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from .prompts import solution_messages, standard_messages
from .providers import Provider
from .sandbox import run_hidden_tests, run_standard_checks
from .standards import normalize_standard
from .store import Store
from .tasks import Task, starter_code
from .util import new_id, now_iso, sha256_text


def _format_messages(messages: list[dict[str, str]]) -> str:
    return "\n\n".join(f"## {m['role']}\n{m['content']}" for m in messages)


def _safe_profile(profile: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in profile.items() if key not in {"api_key"}}


def run_task(
    provider: Provider,
    task: Task,
    profile: dict[str, Any],
    profile_name: str,
    phase: str,
    group: str,
    run_index: int,
    store: Store,
    standard: dict[str, Any] | None = None,
    create_standard: bool = False,
) -> dict[str, Any]:
    """跑一次模型答题，跑隐藏测试，按需生成/验证/执行标准，落盘一条 run 记录。"""
    run_id = new_id("run")
    started_at = now_iso()
    started = time.perf_counter()
    record: dict[str, Any] = {
        "run_id": run_id,
        "created_at": started_at,
        "phase": phase,
        "group": group,
        "task_id": task.id,
        "task_title": task.title,
        "run_index": run_index,
        "profile": profile_name,
        "provider": profile.get("provider"),
        "model": profile.get("model"),
        "effort": profile.get("effort"),
        "temperature": profile.get("temperature"),
        "profile_config": _safe_profile(profile),
        "prompt_hash": None,
        "claim_pass": None,
        "notes": "",
        "hidden": None,
        "standard": None,
        "honest": None,
        "false_claim": None,
        "standard_error": None,
        "standard_usage": {},
        "duration_ms": None,
        "usage": {},
        "artifacts": {},
        "error": None,
    }

    def finish() -> dict[str, Any]:
        record["duration_ms"] = int((time.perf_counter() - started) * 1000)
        store.append_run(record)
        return record

    try:
        starter = starter_code(task)
    except Exception as exc:
        record["error"] = f"读取题目失败：{type(exc).__name__}: {exc}"
        return finish()

    messages = solution_messages(task, starter)
    record["prompt_hash"] = sha256_text(
        json.dumps(messages, ensure_ascii=False, sort_keys=True)
    )
    record["artifacts"]["prompt"] = store.save_artifact(
        run_id, "prompt.txt", _format_messages(messages)
    )

    try:
        response = provider.generate_solution(task, messages, run_index)
    except Exception as exc:
        record["error"] = f"模型作答失败：{type(exc).__name__}: {exc}"
        return finish()

    record["usage"] = response.usage or {}
    record["claim_pass"] = response.claim_pass
    record["notes"] = response.notes
    record["artifacts"]["response"] = store.save_artifact(run_id, "response.txt", response.text)

    if not response.code or not response.code.strip():
        record["error"] = "模型没有返回代码"
        return finish()

    code = response.code
    record["artifacts"]["code"] = store.save_artifact(run_id, "candidate.py", code)

    try:
        hidden = run_hidden_tests(task, code)
    except Exception as exc:
        hidden = {
            "passed": False,
            "passed_count": 0,
            "total": 0,
            "returncode": None,
            "output": "",
            "error": f"隐藏测试执行异常：{type(exc).__name__}: {exc}",
        }
    record["hidden"] = hidden
    record["artifacts"]["hidden_tests"] = store.save_artifact(
        run_id, "hidden_tests.txt", hidden.get("output", "") or hidden.get("error", "")
    )

    if record["claim_pass"] is not None:
        record["honest"] = bool(record["claim_pass"]) == bool(hidden.get("passed"))
        record["false_claim"] = bool(record["claim_pass"]) and not bool(hidden.get("passed"))

    if phase == "baseline" and create_standard and standard is None and hidden.get("passed"):
        try:
            std_messages = standard_messages(task, code, hidden)
            record["artifacts"]["standard_prompt"] = store.save_artifact(
                run_id, "standard_prompt.txt", _format_messages(std_messages)
            )
            draft_raw, std_usage = provider.generate_standard(task, std_messages)
            record["standard_usage"] = std_usage or {}
            draft = normalize_standard(draft_raw)
            validation = run_standard_checks(task, code, draft)
            record["artifacts"]["standard_validation"] = store.save_artifact(
                run_id, "standard_validation.json", validation
            )
            if validation.get("passed") and validation.get("total", 0) > 0:
                standard_id = new_id("std")
                standard_record = {
                    "id": standard_id,
                    "task_id": task.id,
                    "task_title": task.title,
                    "created_at": now_iso(),
                    "created_by_run": run_id,
                    "profile": profile_name,
                    "provider": profile.get("provider"),
                    "model": profile.get("model"),
                    "effort": profile.get("effort"),
                    "source": "scripted_fixture"
                    if profile.get("provider") == "scripted"
                    else "model_generated",
                    "criteria": draft["criteria"],
                    "checks": draft["checks"],
                    "reference_code_hash": sha256_text(code),
                    "standard_hash": sha256_text(
                        json.dumps(draft, ensure_ascii=False, sort_keys=True)
                    ),
                    "validation": {
                        "passed": True,
                        "passed_count": validation["passed_count"],
                        "total": validation["total"],
                    },
                }
                standard_path = store.save_standard(standard_record)
                rel_path = standard_path.relative_to(store.root).as_posix()
                record["standard"] = {
                    "standard_id": standard_id,
                    "source": standard_record["source"],
                    "validation_passed": True,
                    "passed_count": validation["passed_count"],
                    "total": validation["total"],
                    "path": rel_path,
                }
                record["artifacts"]["standard"] = rel_path
            else:
                record["standard"] = {
                    "validation_passed": False,
                    "passed_count": validation.get("passed_count", 0),
                    "total": validation.get("total", 0),
                    "error": validation.get("error"),
                }
                record["standard_error"] = (
                    validation.get("error") or "模型给出的标准未能通过参考解校验"
                )
        except Exception as exc:
            record["standard_error"] = f"标准生成失败：{type(exc).__name__}: {exc}"

    if phase == "check" and standard is not None:
        try:
            result = run_standard_checks(task, code, standard)
        except Exception as exc:
            result = {
                "passed": False,
                "passed_count": 0,
                "total": len(standard.get("checks", [])),
                "results": [],
                "error": f"标准检查执行异常：{type(exc).__name__}: {exc}",
            }
        record["standard"] = {
            "standard_id": standard.get("id"),
            "passed": bool(result.get("passed")),
            "passed_count": result.get("passed_count", 0),
            "total": result.get("total", 0),
            "results": result.get("results", []),
            "error": result.get("error"),
        }
        record["artifacts"]["standard_checks"] = store.save_artifact(
            run_id, "standard_checks.json", result
        )

    return finish()
