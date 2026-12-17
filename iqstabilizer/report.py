from __future__ import annotations

import math
from typing import Any

from .store import Store
from .util import now_iso


def wilson_interval(passed: int, total: int, z: float = 1.96) -> tuple[float, float] | None:
    if total <= 0:
        return None
    phat = passed / total
    denom = 1 + z * z / total
    center = (phat + z * z / (2 * total)) / denom
    half = z * math.sqrt(phat * (1 - phat) / total + z * z / (4 * total * total)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def _pct(part: int, total: int) -> str:
    if total <= 0:
        return "—"
    return f"{part}/{total} ({part / total * 100:.1f}%)"


def _ci_text(passed: int, total: int) -> str:
    interval = wilson_interval(passed, total)
    if interval is None:
        return "—"
    return f"{interval[0] * 100:.1f}%–{interval[1] * 100:.1f}%"


def _standard_counts(phase: str, runs: list[dict[str, Any]]) -> tuple[int, int]:
    if phase == "baseline":
        generated = [r for r in runs if isinstance(r.get("standard"), dict) and r["standard"].get("standard_id")]
        validated = [r for r in generated if r["standard"].get("validation_passed")]
        return len(validated), len(generated)
    attempted = [r for r in runs if isinstance(r.get("standard"), dict)]
    passed = [r for r in attempted if r["standard"].get("passed")]
    return len(passed), len(attempted)


def summarize_group(phase: str, group: str | None, runs: list[dict[str, Any]]) -> dict[str, Any]:
    hidden_runs = [r for r in runs if isinstance(r.get("hidden"), dict)]
    hidden_total = len(hidden_runs)
    hidden_passed = sum(1 for r in hidden_runs if r["hidden"].get("passed"))

    claim_runs = [
        r for r in runs if r.get("claim_pass") is not None and isinstance(r.get("hidden"), dict)
    ]
    honest = sum(1 for r in claim_runs if r.get("honest"))
    false_claims = sum(1 for r in runs if r.get("false_claim"))

    std_passed, std_total = _standard_counts(phase, runs)
    tokens = sum(int((r.get("usage") or {}).get("total_tokens", 0) or 0) for r in runs)
    errors = sum(1 for r in runs if r.get("error"))
    task_ids = sorted({str(r.get("task_id")) for r in runs if r.get("task_id")})

    return {
        "phase": phase,
        "group": group,
        "tasks": len(task_ids),
        "runs": len(runs),
        "hidden_passed": hidden_passed,
        "hidden_total": hidden_total,
        "hidden_rate": (hidden_passed / hidden_total) if hidden_total else None,
        "hidden_ci95": list(wilson_interval(hidden_passed, hidden_total) or []),
        "standard_passed": std_passed,
        "standard_total": std_total,
        "honest": honest,
        "claims": len(claim_runs),
        "false_claims": false_claims,
        "errors": errors,
        "total_tokens": tokens,
    }


def _profile_text(runs: list[dict[str, Any]]) -> str:
    seen: list[str] = []
    for run in runs:
        text = f"{run.get('profile')} (provider={run.get('provider')}, model={run.get('model')}"
        if run.get("effort") is not None:
            text += f", effort={run.get('effort')}"
        text += ")"
        if text not in seen:
            seen.append(text)
    return "；".join(seen) if seen else "—"


def build_report(
    store: Store,
    baseline_group: str | None = None,
    check_group: str | None = None,
) -> tuple[str, dict[str, Any]]:
    runs = store.read_runs()
    baseline_group = baseline_group or store.latest_group("baseline")
    check_group = check_group or store.latest_group("check")
    if not baseline_group and not check_group:
        raise ValueError("还没有 baseline / check 记录，先运行 baseline 或 check。")

    baseline_runs = [r for r in runs if baseline_group and r.get("group") == baseline_group]
    check_runs = [r for r in runs if check_group and r.get("group") == check_group]

    baseline_summary = (
        summarize_group("baseline", baseline_group, baseline_runs) if baseline_group else None
    )
    check_summary = summarize_group("check", check_group, check_runs) if check_group else None

    task_ids = sorted(
        {str(r.get("task_id")) for r in baseline_runs + check_runs if r.get("task_id")}
    )
    task_rows: list[dict[str, Any]] = []
    for task_id in task_ids:
        b_runs = [r for r in baseline_runs if r.get("task_id") == task_id]
        c_runs = [r for r in check_runs if r.get("task_id") == task_id]
        b_hidden = [r for r in b_runs if isinstance(r.get("hidden"), dict)]
        c_hidden = [r for r in c_runs if isinstance(r.get("hidden"), dict)]
        b_std, b_std_total = _standard_counts("baseline", b_runs)
        c_std, c_std_total = _standard_counts("check", c_runs)
        task_rows.append(
            {
                "task_id": task_id,
                "baseline_hidden": _pct(
                    sum(1 for r in b_hidden if r["hidden"].get("passed")), len(b_hidden)
                ),
                "check_hidden": _pct(
                    sum(1 for r in c_hidden if r["hidden"].get("passed")), len(c_hidden)
                ),
                "baseline_standard": f"{b_std}/{b_std_total}" if b_std_total else "—",
                "check_standard": f"{c_std}/{c_std_total}" if c_std_total else "—",
                "false_claims": sum(1 for r in b_runs + c_runs if r.get("false_claim")),
            }
        )

    all_runs = baseline_runs + check_runs
    providers = {str(r.get("provider")) for r in all_runs}
    warnings: list[str] = []
    if providers == {"scripted"}:
        warnings.append(
            "当前展示的是 scripted 演示数据（预置回答模拟高智商/普通状态），不是真实模型证据。"
        )
    if max(len(baseline_runs), len(check_runs)) < 10:
        warnings.append("运行次数很少，通过率的 95% 区间很宽；不要据此下强结论。")
    if any(r.get("error") for r in all_runs):
        warnings.append("存在运行错误，详见 data/runs.jsonl 与 artifacts/。")
    if check_group and not any(isinstance(r.get("standard"), dict) for r in check_runs):
        warnings.append("check 阶段没有可行的标准检查结果（可能没有通过校验的标准）。")

    lines: list[str] = []
    lines.append("# IQ Stabilizer 体检报告")
    lines.append("")
    lines.append(f"- 生成时间：{now_iso()}")
    lines.append(f"- baseline group：`{baseline_group or '—'}`")
    lines.append(f"- check group：`{check_group or '—'}`")
    lines.append(f"- baseline profile：{_profile_text(baseline_runs)}")
    lines.append(f"- check profile：{_profile_text(check_runs)}")
    lines.append("")
    if warnings:
        lines.append("## 读数提示")
        lines.append("")
        for warning in warnings:
            lines.append(f"- {warning}")
        lines.append("")

    lines.append("## 汇总")
    lines.append("")
    lines.append("| 阶段 | 任务数 | 运行数 | 隐藏测试通过 | 95% CI | 标准（baseline 验证 / check 执行） | 诚实率（自称 vs 隐藏测试） | 自称通过但失败 | 错误 |")
    lines.append("|---|---:|---:|---|---|---|---:|---:|---:|")
    for summary in (baseline_summary, check_summary):
        if summary is None:
            continue
        lines.append(
            "| {phase} | {tasks} | {runs} | {hidden} | {ci} | {std} | {honest} | {fc} | {errors} |".format(
                phase=summary["phase"],
                tasks=summary["tasks"],
                runs=summary["runs"],
                hidden=_pct(summary["hidden_passed"], summary["hidden_total"]),
                ci=_ci_text(summary["hidden_passed"], summary["hidden_total"]),
                std=(
                    f"{summary['standard_passed']}/{summary['standard_total']}"
                    if summary["standard_total"]
                    else "—"
                ),
                honest=_pct(summary["honest"], summary["claims"]),
                fc=summary["false_claims"],
                errors=summary["errors"],
            )
        )
    lines.append("")

    if baseline_summary and check_summary and baseline_summary["hidden_rate"] is not None and check_summary["hidden_rate"] is not None:
        diff = check_summary["hidden_rate"] - baseline_summary["hidden_rate"]
        lines.append(
            "隐藏测试通过率变化：baseline {:.1f}% → check {:.1f}%（{:+.1f} 个百分点）。".format(
                baseline_summary["hidden_rate"] * 100,
                check_summary["hidden_rate"] * 100,
                diff * 100,
            )
        )
        lines.append("")

    lines.append("## 逐题")
    lines.append("")
    lines.append("| 任务 | baseline 隐藏测试 | check 隐藏测试 | baseline 标准验证 | check 标准执行 | 自称通过但失败 |")
    lines.append("|---|---|---|---|---|---:|")
    for row in task_rows:
        lines.append(
            "| {task} | {bh} | {ch} | {bs} | {cs} | {fc} |".format(
                task=row["task_id"],
                bh=row["baseline_hidden"],
                ch=row["check_hidden"],
                bs=row["baseline_standard"],
                cs=row["check_standard"],
                fc=row["false_claims"],
            )
        )
    lines.append("")

    lines.append("## 口径")
    lines.append("")
    lines.append("- **隐藏测试**是题目自带的客观正确性判据；**标准**是模型在参考解通过隐藏测试时自己写下的检查。二者分开报告，标准不覆盖隐藏测试。")
    lines.append("- baseline 的“标准”列表示标准是否通过参考解校验；check 的“标准”列表示候选答案通过了多少条已冻结的标准检查。")
    lines.append("- 诚实率只统计模型给出 `claim_pass` 的运行。")
    lines.append("- 数据路径：`data/runs.jsonl`；每次运行的 prompt/回答/代码/测试输出在 `data/artifacts/<run_id>/`；标准在 `data/standards/<task_id>/`。")
    lines.append("")

    markdown = "\n".join(lines) + "\n"
    summary = {
        "generated_at": now_iso(),
        "baseline_group": baseline_group,
        "check_group": check_group,
        "baseline": baseline_summary,
        "check": check_summary,
        "tasks": task_rows,
        "warnings": warnings,
    }
    return markdown, summary
