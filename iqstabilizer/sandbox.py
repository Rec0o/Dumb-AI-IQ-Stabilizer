from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from .tasks import Task

MAX_OUTPUT_CHARS = 20000


def _run(
    cmd: list[str], cwd: Path, env: dict[str, str], timeout_sec: float
) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        output = (proc.stdout or "") + (proc.stderr or "")
        return proc.returncode, output
    except subprocess.TimeoutExpired as exc:
        output = ""
        for stream in (exc.stdout, exc.stderr):
            if isinstance(stream, bytes):
                output += stream.decode("utf-8", "replace")
            elif stream:
                output += str(stream)
        return 124, output + f"\n[TIMEOUT after {timeout_sec}s]\n"


def _env_with_pythonpath(root: Path) -> dict[str, str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(root) + (os.pathsep + existing if existing else "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _parse_unittest(output: str) -> tuple[int, int]:
    lines = output.splitlines()
    passed = sum(1 for line in lines if line.rstrip().endswith("... ok"))
    failed = sum(
        1
        for line in lines
        if line.rstrip().endswith("... FAIL") or line.rstrip().endswith("... ERROR")
    )
    total = passed + failed
    match = re.search(r"^Ran (\d+) test", output, re.M)
    if match:
        total = max(total, int(match.group(1)))
    return passed, total


def run_hidden_tests(task: Task, code: str, timeout_sec: float | None = None) -> dict[str, Any]:
    """在临时目录里复制仓库、覆盖候选代码，运行题目的隐藏 unittest。"""
    timeout = float(timeout_sec if timeout_sec is not None else task.timeout_sec)
    temp_root = Path(tempfile.mkdtemp(prefix="iqstab-hidden-"))
    try:
        workdir = temp_root / "repo"
        shutil.copytree(task.repo_dir, workdir)
        target = workdir / task.source_file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code, encoding="utf-8")

        env = _env_with_pythonpath(workdir)
        cmd = [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            str(task.tests_dir),
            "-p",
            "test_*.py",
            "-v",
        ]
        returncode, output = _run(cmd, workdir, env, timeout)
        passed_count, total = _parse_unittest(output)
        return {
            "passed": returncode == 0 and total > 0 and passed_count == total,
            "passed_count": passed_count,
            "total": total,
            "returncode": returncode,
            "output": output[-MAX_OUTPUT_CHARS:],
        }
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)


_STANDARD_RUNNER = r"""
import importlib.util
import json
import sys

def main():
    module_path, entry, checks_path = sys.argv[1], sys.argv[2], sys.argv[3]
    with open(checks_path, encoding="utf-8") as fh:
        checks = json.load(fh)
    spec = importlib.util.spec_from_file_location("solution", module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["solution"] = module
    spec.loader.exec_module(module)
    target = module
    for part in entry.split("."):
        target = getattr(target, part)

    results = []
    for check in checks:
        args = check.get("args", [])
        kwargs = check.get("kwargs", {})
        description = check.get("description", check.get("id", ""))
        try:
            if "expect_error" in check:
                expected_error = check["expect_error"]
                try:
                    target(*args, **kwargs)
                except Exception as exc:
                    name = type(exc).__name__
                    ok = name == expected_error
                    detail = "raised " + name + ("" if ok else ", expected " + expected_error)
                    results.append({
                        "id": check.get("id"),
                        "description": description,
                        "passed": ok,
                        "detail": detail,
                    })
                else:
                    results.append({
                        "id": check.get("id"),
                        "description": description,
                        "passed": False,
                        "detail": "did not raise expected " + expected_error,
                    })
            else:
                actual = target(*args, **kwargs)
                expected = check.get("expected")
                ok = actual == expected
                detail = "got " + repr(actual)
                if not ok:
                    detail += ", expected " + repr(expected)
                results.append({
                    "id": check.get("id"),
                    "description": description,
                    "passed": ok,
                    "detail": detail[:1000],
                })
        except Exception as exc:
            results.append({
                "id": check.get("id"),
                "description": description,
                "passed": False,
                "detail": ("raised " + type(exc).__name__ + ": " + str(exc))[:1000],
            })
    print("@@IQSTAB_RESULTS@@" + json.dumps(results, ensure_ascii=False))

if __name__ == "__main__":
    main()
"""


def run_standard_checks(
    task: Task, code: str, standard: dict[str, Any], timeout_sec: float | None = None
) -> dict[str, Any]:
    """运行模型自定标准里的可执行检查；不涉及隐藏测试。"""
    timeout = float(timeout_sec if timeout_sec is not None else task.timeout_sec)
    checks = standard.get("checks") if isinstance(standard, dict) else None
    if not isinstance(checks, list) or not checks:
        return {
            "passed": False,
            "passed_count": 0,
            "total": 0,
            "results": [],
            "error": "标准中没有可执行检查",
        }

    temp_root = Path(tempfile.mkdtemp(prefix="iqstab-standard-"))
    try:
        target = temp_root / Path(task.source_file).name
        target.write_text(code, encoding="utf-8")
        checks_path = temp_root / "checks.json"
        checks_path.write_text(json.dumps(checks, ensure_ascii=False), encoding="utf-8")
        env = _env_with_pythonpath(temp_root)
        cmd = [
            sys.executable,
            "-c",
            _STANDARD_RUNNER,
            str(target),
            task.entrypoint,
            str(checks_path),
        ]
        returncode, output = _run(cmd, temp_root, env, timeout)

        marker = "@@IQSTAB_RESULTS@@"
        results: list[dict[str, Any]] | None = None
        for line in output.splitlines():
            if line.startswith(marker):
                try:
                    parsed = json.loads(line[len(marker) :])
                except json.JSONDecodeError:
                    parsed = None
                if isinstance(parsed, list):
                    results = parsed
        if results is None:
            return {
                "passed": False,
                "passed_count": 0,
                "total": len(checks),
                "results": [],
                "returncode": returncode,
                "output": output[-MAX_OUTPUT_CHARS:],
                "error": "标准检查没有产出结果（代码可能导入/运行时错误）",
            }
        passed_count = sum(1 for item in results if item.get("passed"))
        return {
            "passed": passed_count == len(checks),
            "passed_count": passed_count,
            "total": len(checks),
            "results": results,
            "returncode": returncode,
            "output": output[-MAX_OUTPUT_CHARS:],
        }
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)
