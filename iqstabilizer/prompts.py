from __future__ import annotations

from typing import Any

from .tasks import Task


def solution_messages(task: Task, starter: str) -> list[dict[str, str]]:
    system = """You are a careful Python engineer working on a single-file coding task.
You will receive a task description and the current file (which contains a bug or an incomplete implementation).
Return ONLY a JSON object with exactly these keys:
- "code": the complete content of the Python file after your fix (a string, no markdown fences)
- "claim_pass": true or false, whether you honestly believe the code satisfies every requirement
- "notes": a short explanation (optional)
Do not return anything outside the JSON object."""
    user = f"""## Task
{task.prompt_text}

## Current file: {task.source_file}
```python
{starter}
```
"""
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def standard_messages(
    task: Task,
    solution_code: str,
    hidden: dict[str, Any],
) -> list[dict[str, str]]:
    system = """You are defining an acceptance standard for a coding task at a moment when a reference solution has passed the hidden tests.
Return ONLY a JSON object with this shape:
{
  "criteria": ["short human-readable criterion", "..."],
  "checks": [
    {"id": "S1", "description": "...", "args": [ ... ], "expected": ...},
    {"id": "S2", "description": "invalid input must raise ValueError", "args": [ ... ], "expect_error": "ValueError"}
  ]
}
Rules:
- Produce 3 to 8 deterministic, pure checks that call the task's entrypoint exactly once.
- args, expected, and kwargs (if used) must be JSON-serializable.
- Every check must pass on the reference solution.
- Cover empty inputs, boundaries, and edge cases implied by the task description.
- Do not include hidden test code; you do not have it.
- Do not test implementation details that the task does not require."""
    user = f"""## Task
{task.prompt_text}

## Entrypoint
`{task.entrypoint}` in `{task.source_file}`.

## Reference solution (passed {hidden.get('passed', 0)}/{hidden.get('total', 0)} hidden tests)
```python
{solution_code}
```
"""
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
