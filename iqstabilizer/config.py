from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_profiles(path: Path) -> dict[str, dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    profiles = data.get("profiles", data)
    if not isinstance(profiles, dict):
        raise ValueError(f"{path} 里没有 profiles 对象")
    result: dict[str, dict[str, Any]] = {}
    for name, profile in profiles.items():
        if not isinstance(profile, dict):
            raise ValueError(f"profile {name!r} 不是对象")
        result[name] = profile
    return result


def get_profile(profiles: dict[str, dict[str, Any]], name: str) -> dict[str, Any]:
    if name not in profiles:
        available = ", ".join(sorted(profiles))
        raise KeyError(f"找不到 profile {name!r}；可用：{available}")
    profile = dict(profiles[name])
    profile.setdefault("provider", "openai")
    profile.setdefault("model", name)
    return profile
