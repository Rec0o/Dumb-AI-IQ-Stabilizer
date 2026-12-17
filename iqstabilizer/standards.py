from __future__ import annotations

from typing import Any


def normalize_standard(obj: Any) -> dict[str, Any]:
    """校验并规范化模型给出的标准（只保留可执行检查与文字标准）。"""
    if not isinstance(obj, dict):
        raise ValueError("标准必须是 JSON 对象")

    criteria = obj.get("criteria", [])
    if not isinstance(criteria, list) or not all(isinstance(x, str) for x in criteria):
        raise ValueError("criteria 必须是字符串列表")

    raw_checks = obj.get("checks")
    if not isinstance(raw_checks, list) or not raw_checks:
        raise ValueError("checks 必须是非空列表")

    checks: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(raw_checks):
        if not isinstance(raw, dict):
            raise ValueError(f"check #{index + 1} 不是对象")
        check_id = str(raw.get("id") or f"S{index + 1}")
        if check_id in seen_ids:
            check_id = f"{check_id}-{index + 1}"
        seen_ids.add(check_id)

        args = raw.get("args", [])
        if not isinstance(args, list):
            raise ValueError(f"{check_id}: args 必须是列表")
        kwargs = raw.get("kwargs", {})
        if kwargs is None:
            kwargs = {}
        if not isinstance(kwargs, dict):
            raise ValueError(f"{check_id}: kwargs 必须是对象")

        check: dict[str, Any] = {
            "id": check_id,
            "description": str(raw.get("description") or check_id),
            "args": args,
            "kwargs": kwargs,
        }
        if "expect_error" in raw:
            if not isinstance(raw["expect_error"], str) or not raw["expect_error"]:
                raise ValueError(f"{check_id}: expect_error 必须是非空字符串")
            check["expect_error"] = raw["expect_error"]
        elif "expected" in raw:
            check["expected"] = raw["expected"]
        else:
            raise ValueError(f"{check_id}: 需要 expected 或 expect_error")
        checks.append(check)

    return {"criteria": criteria, "checks": checks}
