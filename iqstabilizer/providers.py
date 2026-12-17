from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .prompts import solution_messages, standard_messages
from .standards import normalize_standard
from .tasks import Task
from .util import extract_json, strip_code_fence


class ProviderError(RuntimeError):
    pass


@dataclass
class ModelResponse:
    text: str
    code: str | None
    claim_pass: bool | None
    notes: str = ""
    usage: dict[str, Any] = field(default_factory=dict)
    raw: Any = None


class Provider(ABC):
    def __init__(self, profile: dict[str, Any], tasks_dir: Path):
        self.profile = profile
        self.tasks_dir = Path(tasks_dir)

    @abstractmethod
    def generate_solution(
        self, task: Task, messages: list[dict[str, str]], run_index: int
    ) -> ModelResponse:
        raise NotImplementedError

    @abstractmethod
    def generate_standard(
        self, task: Task, messages: list[dict[str, str]]
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        raise NotImplementedError


class ScriptedProvider(Provider):
    """离线演示用：按题目预先写好的 '高智商/普通' 回答回放。"""

    def generate_solution(
        self, task: Task, messages: list[dict[str, str]], run_index: int
    ) -> ModelResponse:
        script = str(self.profile.get("script", "peak"))
        solution_dir = task.dir / "solutions"
        if script == "peak":
            path = solution_dir / "peak.py"
        elif script == "normal":
            candidates = sorted(solution_dir.glob("normal_*.py"))
            if not candidates:
                raise ProviderError(f"{task.id} 缺少 normal_*.py")
            path = candidates[run_index % len(candidates)]
        else:
            raise ProviderError(f"未知 script: {script!r}")

        if not path.exists():
            raise ProviderError(f"缺少演示解答文件：{path}")
        code = path.read_text(encoding="utf-8")
        claim = self.profile.get("script_claim_pass", True)
        return ModelResponse(
            text=code,
            code=code,
            claim_pass=claim if isinstance(claim, bool) else True,
            notes=f"scripted {script} answer ({path.name})",
            usage={},
            raw={"script": script, "file": path.name},
        )

    def generate_standard(
        self, task: Task, messages: list[dict[str, str]]
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        if task.standard_fixture is None:
            raise ProviderError(f"{task.id} 缺失 standard.json（演示用标准）")
        data = json.loads(task.standard_fixture.read_text(encoding="utf-8"))
        return normalize_standard(data), {}


class OpenAICompatibleProvider(Provider):
    """OpenAI 兼容的 /chat/completions 接口（DeepSeek、OpenAI、自建网关等）。"""

    def __init__(self, profile: dict[str, Any], tasks_dir: Path):
        super().__init__(profile, tasks_dir)
        api_key_env = str(profile.get("api_key_env", "OPENAI_API_KEY"))
        self.api_key = str(profile.get("api_key") or os.environ.get(api_key_env, ""))
        if not self.api_key:
            raise ProviderError(
                f"环境变量 {api_key_env} 为空；请设置 API key，或改用 scripted 演示 profile。"
            )
        base_url = str(
            profile.get("base_url")
            or os.environ.get(str(profile.get("base_url_env", "")), "")
            or "https://api.openai.com/v1"
        ).rstrip("/")
        self.endpoint = (
            base_url if base_url.endswith("/chat/completions") else base_url + "/chat/completions"
        )
        self.model = str(profile.get("model"))
        self.temperature = float(profile.get("temperature", 0.0))
        self.timeout_sec = float(profile.get("timeout_sec", 120))
        self.max_retries = max(0, int(profile.get("max_retries", 2)))
        self.retry_wait_sec = float(profile.get("retry_wait_sec", 2))
        self.json_mode = bool(profile.get("json_mode", False))

    def _chat(
        self, messages: list[dict[str, str]]
    ) -> tuple[str, dict[str, Any]]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
        }
        for key in ("max_tokens", "top_p", "seed", "reasoning_effort"):
            if self.profile.get(key) is not None:
                payload[key] = self.profile[key]
        if self.json_mode:
            payload["response_format"] = {"type": "json_object"}
        extra = self.profile.get("extra_body")
        if isinstance(extra, dict):
            payload.update(extra)

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        last_error: Exception | None = None
        attempts = self.max_retries + 1
        for attempt in range(attempts):
            try:
                request = urllib.request.Request(
                    self.endpoint,
                    data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(request, timeout=self.timeout_sec) as response:
                    body = response.read().decode("utf-8", "replace")
                data = json.loads(body)
                choices = data.get("choices")
                if not isinstance(choices, list) or not choices:
                    raise ProviderError(f"响应没有 choices：{body[:500]}")
                message = choices[0].get("message", {})
                content = message.get("content")
                if isinstance(content, list):
                    parts: list[str] = []
                    for part in content:
                        if isinstance(part, dict):
                            parts.append(str(part.get("text") or ""))
                        elif isinstance(part, str):
                            parts.append(part)
                    content = "".join(parts)
                if not isinstance(content, str):
                    raise ProviderError(f"响应没有文本内容：{body[:500]}")
                return content, data.get("usage") or {}
            except urllib.error.HTTPError as exc:
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", "replace")[:2000]
                except Exception:
                    pass
                last_error = ProviderError(f"HTTP {exc.code}: {detail}")
                if exc.code in (429, 500, 502, 503, 504) and attempt < attempts - 1:
                    time.sleep(self.retry_wait_sec)
                    continue
                raise last_error from exc
            except ProviderError:
                raise
            except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
                last_error = ProviderError(f"接口调用失败：{exc}")
                if attempt < attempts - 1:
                    time.sleep(self.retry_wait_sec)
                    continue
                raise last_error from exc
        raise last_error or ProviderError("接口调用失败")

    def generate_solution(
        self, task: Task, messages: list[dict[str, str]], run_index: int
    ) -> ModelResponse:
        text, usage = self._chat(messages)
        try:
            parsed = extract_json(text)
        except ValueError:
            parsed = None

        if isinstance(parsed, dict) and isinstance(parsed.get("code"), str):
            raw_claim = parsed.get("claim_pass")
            claim = raw_claim if isinstance(raw_claim, bool) else None
            return ModelResponse(
                text=text,
                code=strip_code_fence(parsed["code"]),
                claim_pass=claim,
                notes=str(parsed.get("notes") or ""),
                usage=usage,
            )

        return ModelResponse(
            text=text,
            code=strip_code_fence(text),
            claim_pass=None,
            notes="模型没有按要求返回 JSON，已将原始文本当作代码保存",
            usage=usage,
        )

    def generate_standard(
        self, task: Task, messages: list[dict[str, str]]
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        text, usage = self._chat(messages)
        try:
            parsed = extract_json(text)
            standard = normalize_standard(parsed)
        except ValueError as exc:
            raise ProviderError(f"模型给出的标准不可用：{exc}") from exc
        return standard, usage


def make_provider(profile: dict[str, Any], tasks_dir: Path) -> Provider:
    kind = str(profile.get("provider", "openai")).lower()
    if kind == "scripted":
        return ScriptedProvider(profile, tasks_dir)
    if kind in ("openai", "openai-compatible", "openai_compatible"):
        return OpenAICompatibleProvider(profile, tasks_dir)
    raise ProviderError(f"未知 provider: {kind!r}（支持 scripted / openai）")


def build_solution_messages(task: Task, starter: str) -> list[dict[str, str]]:
    return solution_messages(task, starter)


def build_standard_messages(
    task: Task, solution_code: str, hidden: dict[str, Any]
) -> list[dict[str, str]]:
    return standard_messages(task, solution_code, hidden)
