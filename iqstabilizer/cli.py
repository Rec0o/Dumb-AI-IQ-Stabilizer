from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from .config import get_profile, load_profiles
from .engine import run_task
from .providers import Provider, ProviderError, make_provider
from .report import build_report
from .store import Store
from .tasks import Task, load_tasks
from .util import new_id, write_json

DEFAULT_ROOT = Path(__file__).resolve().parent.parent


def _add_paths(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--tasks", default=str(DEFAULT_ROOT / "tasks"), help="题目目录")
    parser.add_argument(
        "--profiles", default=str(DEFAULT_ROOT / "profiles.json"), help="模型 profiles 文件"
    )
    parser.add_argument("--data", default=str(DEFAULT_ROOT / "data"), help="数据目录")


def _run_text(phase: str, task_id: str, run_index: int, runs: int, record: dict[str, Any]) -> str:
    prefix = f"[{phase}] {task_id} run {run_index + 1}/{runs}:"
    error = record.get("error")
    if error:
        return f"{prefix} ERROR {error}"
    hidden = record.get("hidden") or {}
    hidden_text = (
        f"hidden {hidden.get('passed_count', 0)}/{hidden.get('total', 0)} "
        f"{'PASS' if hidden.get('passed') else 'FAIL'}"
    )
    if phase == "baseline":
        standard = record.get("standard") or {}
        if standard.get("standard_id"):
            standard_text = f"标准已生成 {standard['standard_id']}"
        elif standard or record.get("standard_error"):
            standard_text = f"标准失败 {record.get('standard_error') or standard.get('error') or ''}"
        else:
            standard_text = "标准未生成"
    else:
        standard = record.get("standard")
        if standard:
            standard_text = f"标准 {standard.get('passed_count', 0)}/{standard.get('total', 0)}"
        else:
            standard_text = "无标准"
    claim = record.get("claim_pass")
    claim_text = "—" if claim is None else ("通过" if claim else "不通过")
    return f"{prefix} {hidden_text}; {standard_text}; 自称={claim_text}"


def _run_phase(
    phase: str,
    provider: Provider,
    profile: dict[str, Any],
    profile_name: str,
    tasks: list[Task],
    store: Store,
    group: str,
    runs: int,
) -> tuple[list[dict[str, Any]], int]:
    records: list[dict[str, Any]] = []
    standard_by_task: dict[str, str] = {}
    for task in tasks:
        for run_index in range(max(1, runs)):
            if phase == "baseline":
                record = run_task(
                    provider,
                    task,
                    profile,
                    profile_name,
                    "baseline",
                    group,
                    run_index,
                    store,
                    standard=None,
                    create_standard=task.id not in standard_by_task,
                )
                standard = record.get("standard") or {}
                if standard.get("standard_id"):
                    standard_by_task[task.id] = str(standard["standard_id"])
            else:
                record = run_task(
                    provider,
                    task,
                    profile,
                    profile_name,
                    "check",
                    group,
                    run_index,
                    store,
                    standard=store.latest_standard(task.id),
                    create_standard=False,
                )
            records.append(record)
            print(_run_text(phase, task.id, run_index, max(1, runs), record))
    return records, len(standard_by_task)


def cmd_baseline(args: argparse.Namespace) -> int:
    tasks = load_tasks(Path(args.tasks))
    profiles = load_profiles(Path(args.profiles))
    profile = get_profile(profiles, args.profile)
    provider = make_provider(profile, Path(args.tasks))
    store = Store(Path(args.data))
    group = args.label or new_id("baseline")
    print(f"baseline group: {group}; profile: {args.profile}; runs per task: {args.runs}")
    records, standards_created = _run_phase(
        "baseline", provider, profile, args.profile, tasks, store, group, args.runs
    )
    passed = sum(
        1 for r in records if isinstance(r.get("hidden"), dict) and r["hidden"].get("passed")
    )
    print(
        f"完成：{len(records)} 次运行，hidden 通过 {passed}；新建标准 {standards_created}；"
        f"数据：{store.root}"
    )
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    tasks = load_tasks(Path(args.tasks))
    profiles = load_profiles(Path(args.profiles))
    profile = get_profile(profiles, args.profile)
    provider = make_provider(profile, Path(args.tasks))
    store = Store(Path(args.data))
    group = args.label or new_id("check")
    print(f"check group: {group}; profile: {args.profile}; runs per task: {args.runs}")
    missing = [task.id for task in tasks if store.latest_standard(task.id) is None]
    if missing:
        print(f"警告：这些题目还没有标准（仍会跑隐藏测试）：{', '.join(missing)}")
    records, _ = _run_phase(
        "check", provider, profile, args.profile, tasks, store, group, args.runs
    )
    hidden_passed = sum(
        1 for r in records if isinstance(r.get("hidden"), dict) and r["hidden"].get("passed")
    )
    standard_passed = sum(
        1
        for r in records
        if isinstance(r.get("standard"), dict) and r["standard"].get("passed")
    )
    print(
        f"完成：{len(records)} 次运行，hidden 通过 {hidden_passed}，标准通过 {standard_passed}；"
        f"数据：{store.root}"
    )
    return 0


def _write_report(store: Store, out: Path, baseline_group: str | None, check_group: str | None) -> tuple[Path, dict[str, Any]]:
    markdown, summary = build_report(store, baseline_group, check_group)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(markdown, encoding="utf-8")
    json_path = out.with_suffix(".json")
    write_json(json_path, summary)
    return out, summary


def cmd_report(args: argparse.Namespace) -> int:
    store = Store(Path(args.data))
    out = Path(args.out)
    out, summary = _write_report(store, out, args.baseline_group, args.check_group)
    print(f"报告：{out}")
    print(f"摘要：{out.with_suffix('.json')}")
    for key in ("baseline", "check"):
        item = summary.get(key)
        if item:
            print(
                f"{key}: hidden {item['hidden_passed']}/{item['hidden_total']} "
                f"(95% CI {item['hidden_ci95']})"
            )
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    tasks = load_tasks(Path(args.tasks))
    profiles = load_profiles(Path(args.profiles))
    store = Store(Path(args.data))
    baseline_profile = get_profile(profiles, args.baseline_profile)
    check_profile = get_profile(profiles, args.check_profile)
    baseline_provider = make_provider(baseline_profile, Path(args.tasks))
    check_provider = make_provider(check_profile, Path(args.tasks))

    baseline_group = new_id("demo-baseline")
    check_group = new_id("demo-check")
    print(f"demo baseline group: {baseline_group}; profile: {args.baseline_profile}")
    _run_phase(
        "baseline",
        baseline_provider,
        baseline_profile,
        args.baseline_profile,
        tasks,
        store,
        baseline_group,
        args.baseline_runs,
    )
    print(f"demo check group: {check_group}; profile: {args.check_profile}")
    _run_phase(
        "check",
        check_provider,
        check_profile,
        args.check_profile,
        tasks,
        store,
        check_group,
        args.check_runs,
    )
    out, summary = _write_report(store, Path(args.out), baseline_group, check_group)
    print("")
    print(f"报告：{out}")
    print(f"摘要：{out.with_suffix('.json')}")
    for key in ("baseline", "check"):
        item = summary.get(key)
        if item:
            print(
                f"{key}: hidden {item['hidden_passed']}/{item['hidden_total']} "
                f"(95% CI {item['hidden_ci95']})"
            )
    for warning in summary.get("warnings", []):
        print(f"提示：{warning}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    tasks = load_tasks(Path(args.tasks))
    store = Store(Path(args.data))
    for task in tasks:
        standard = store.latest_standard(task.id)
        print(
            f"{task.id} [{task.difficulty}] {task.title} | "
            f"standard: {standard['id'] if standard else '—'}"
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m iqstabilizer",
        description="IQ Stabilizer 最小试验版：高智商时定标准，平时按标准比对。",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("baseline", help="用高智商 profile 跑题，建立并冻结标准")
    p.add_argument("--profile", default="demo-peak")
    p.add_argument("--runs", type=int, default=1)
    p.add_argument("--label", default=None, help="自定义 group 名称")
    _add_paths(p)
    p.set_defaults(func=cmd_baseline)

    p = sub.add_parser("check", help="用普通/波动 profile 跑题，按已有标准 + 隐藏测试比对")
    p.add_argument("--profile", default="demo-normal")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--label", default=None, help="自定义 group 名称")
    _add_paths(p)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("report", help="汇总最近（或指定）的 baseline/check 并写报告")
    p.add_argument("--baseline-group", default=None)
    p.add_argument("--check-group", default=None)
    p.add_argument("--out", default=str(DEFAULT_ROOT / "reports" / "latest.md"))
    _add_paths(p)
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("demo", help="离线脚本演示：高智商建标准 → 普通状态比对 → 写报告")
    p.add_argument("--baseline-profile", default="demo-peak")
    p.add_argument("--check-profile", default="demo-normal")
    p.add_argument("--baseline-runs", type=int, default=1)
    p.add_argument("--check-runs", type=int, default=3)
    p.add_argument("--out", default=str(DEFAULT_ROOT / "reports" / "latest.md"))
    _add_paths(p)
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("list", help="列出题目和已有标准")
    p.add_argument("--tasks", default=str(DEFAULT_ROOT / "tasks"))
    p.add_argument("--data", default=str(DEFAULT_ROOT / "data"))
    p.set_defaults(func=cmd_list)

    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            if stream.encoding and stream.encoding.lower().replace("-", "") != "utf8":
                stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ProviderError, FileNotFoundError, KeyError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
