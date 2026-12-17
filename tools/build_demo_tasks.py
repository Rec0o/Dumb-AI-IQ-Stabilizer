"""生成 6 个离线演示任务。只用于 scripted demo，不是真实模型产出。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from iqstabilizer.standards import normalize_standard  # noqa: E402

TASKS = [
    {
        "id": "001-sum-even",
        "title": "偶数求和",
        "difficulty": "easy",
        "tags": ["boundary", "type-check"],
        "entrypoint": "sum_even",
        "prompt": """Implement `sum_even(values)` in `solution.py`.

Requirements:
- `values` is any iterable of integers (list, tuple, generator, ...).
- Return the sum of the even integers; ignore odd integers.
- Return 0 for an empty input.
- Do not mutate `values`.
- Raise `TypeError` if any element is not an `int`, or if it is a `bool` (bool is not accepted as an int here).
""",
        "starter": '''def sum_even(values):
    """Return the sum of even integers in values."""
    raise NotImplementedError
''',
        "tests": '''import unittest
from solution import sum_even


class TestSumEven(unittest.TestCase):
    def test_mixed_numbers(self):
        self.assertEqual(sum_even([1, 2, 3, 4]), 6)

    def test_negative_even(self):
        self.assertEqual(sum_even([-2, 3, 4]), 2)

    def test_all_odd(self):
        self.assertEqual(sum_even([1, 3, 5, 7]), 0)


if __name__ == "__main__":
    unittest.main()
''',
        "peak": '''def sum_even(values):
    total = 0
    for value in values:
        if type(value) is not int:
            raise TypeError(f"expected int, got {type(value).__name__}")
        if value % 2 == 0:
            total += value
    return total
''',
        "normal_a": '''def sum_even(values):
    return sum(values)
''',
        "normal_b": '''def sum_even(values):
    return sum(value for value in values if value % 2 == 0)
''',
        "standard": {
            "criteria": ["empty input -> 0", "negative even values included", "non-int rejected with TypeError", "bool rejected with TypeError"],
            "checks": [
                {"id": "S1", "description": "empty input returns 0", "args": [[]], "expected": 0},
                {"id": "S2", "description": "includes negative even numbers", "args": [[-4, -3, 2]], "expected": -2},
                {"id": "S3", "description": "rejects non-int element", "args": [["a", 2]], "expect_error": "TypeError"},
                {"id": "S4", "description": "rejects bool element", "args": [[True, 2]], "expect_error": "TypeError"},
            ],
        },
    },
    {
        "id": "002-merge-intervals",
        "title": "合并区间",
        "difficulty": "medium",
        "tags": ["sorting", "boundary"],
        "entrypoint": "merge_intervals",
        "prompt": """Implement `merge_intervals(intervals)` in `solution.py`.

Requirements:
- `intervals` is a list of `[start, end]` pairs of integers with `start <= end`.
- Return a new list of merged intervals, sorted by start.
- Intervals that overlap or touch (for example `[1, 2]` and `[2, 3]`) must be merged.
- Empty input returns `[]`.
- Do not mutate the input list or its inner lists.
""",
        "starter": '''def merge_intervals(intervals):
    """Return merged, sorted intervals."""
    raise NotImplementedError
''',
        "tests": '''import unittest
from solution import merge_intervals


class TestMergeIntervals(unittest.TestCase):
    def test_overlapping(self):
        self.assertEqual(
            merge_intervals([[1, 3], [2, 6], [8, 10]]),
            [[1, 6], [8, 10]],
        )

    def test_unsorted_overlap(self):
        self.assertEqual(merge_intervals([[1, 4], [0, 2]]), [[0, 4]])

    def test_partial_overlap(self):
        self.assertEqual(merge_intervals([[1, 4], [3, 5]]), [[1, 5]])


if __name__ == "__main__":
    unittest.main()
''',
        "peak": '''def merge_intervals(intervals):
    if not intervals:
        return []
    ordered = sorted(([start, end] for start, end in intervals), key=lambda pair: pair[0])
    merged = [[ordered[0][0], ordered[0][1]]]
    for start, end in ordered[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
''',
        "normal_a": '''def merge_intervals(intervals):
    return sorted(intervals)
''',
        "normal_b": '''def merge_intervals(intervals):
    if not intervals:
        return []
    ordered = sorted(([start, end] for start, end in intervals), key=lambda pair: pair[0])
    merged = [[ordered[0][0], ordered[0][1]]]
    for start, end in ordered[1:]:
        if start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
''',
        "standard": {
            "criteria": ["empty -> []", "touching intervals merge", "nested intervals merge", "output sorted by start", "single interval preserved"],
            "checks": [
                {"id": "S1", "description": "empty input returns []", "args": [[]], "expected": []},
                {"id": "S2", "description": "touching intervals merge", "args": [[[1, 2], [2, 3]]], "expected": [[1, 3]]},
                {"id": "S3", "description": "nested interval is covered", "args": [[[1, 10], [2, 3]]], "expected": [[1, 10]]},
                {"id": "S4", "description": "unsorted input is sorted in output", "args": [[[5, 6], [1, 2]]], "expected": [[1, 2], [5, 6]]},
                {"id": "S5", "description": "single interval is preserved", "args": [[[1, 1]]], "expected": [[1, 1]]},
            ],
        },
    },
    {
        "id": "003-parse-duration",
        "title": "解析时长",
        "difficulty": "medium",
        "tags": ["regex", "validation"],
        "entrypoint": "parse_duration",
        "prompt": """Implement `parse_duration(text)` in `solution.py`.

Requirements:
- `text` is a non-empty string made of `<int><unit>` segments in strict order `h`, then `m`, then `s`; each unit may appear at most once.
- Examples: `"1h30m"` -> `5400`, `"2m30s"` -> `150`, `"1h"` -> `3600`, `"45s"` -> `45`, `"0h"` -> `0`.
- Each number is a non-negative integer. No spaces or signs are allowed.
- Raise `ValueError` for an empty string, a missing unit, an unknown unit, a duplicate unit, wrong unit order, or any other invalid input.
""",
        "starter": '''def parse_duration(text):
    """Parse a duration string into seconds."""
    raise NotImplementedError
''',
        "tests": '''import unittest
from solution import parse_duration


class TestParseDuration(unittest.TestCase):
    def test_hours_and_minutes(self):
        self.assertEqual(parse_duration("1h30m"), 5400)

    def test_minutes_and_seconds(self):
        self.assertEqual(parse_duration("2m30s"), 150)

    def test_hours_only(self):
        self.assertEqual(parse_duration("1h"), 3600)


if __name__ == "__main__":
    unittest.main()
''',
        "peak": '''import re


def parse_duration(text):
    if not isinstance(text, str):
        raise ValueError(text)
    match = re.fullmatch(r"(?:(\\d+)h)?(?:(\\d+)m)?(?:(\\d+)s)?", text)
    if not match or not any(match.groups()):
        raise ValueError(text)
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds
''',
        "normal_a": '''def parse_duration(text):
    if text and text[-1] in "hms":
        return int(text[:-1])
    raise ValueError(text)
''',
        "normal_b": '''import re


def parse_duration(text):
    if not isinstance(text, str):
        raise ValueError(text)
    parts = re.findall(r"(\\d+)([hms])", text)
    if not parts or "".join(f"{number}{unit}" for number, unit in parts) != text:
        raise ValueError(text)
    total = 0
    for number, unit in parts:
        total += int(number) * {"h": 3600, "m": 60, "s": 1}[unit]
    return total
''',
        "standard": {
            "criteria": ["single-unit seconds", "single-unit minutes", "all three units in order", "duplicate units rejected", "wrong order rejected", "unknown unit rejected"],
            "checks": [
                {"id": "S1", "description": "seconds only", "args": ["45s"], "expected": 45},
                {"id": "S2", "description": "minutes only", "args": ["2m"], "expected": 120},
                {"id": "S3", "description": "all units in order", "args": ["1h1m1s"], "expected": 3661},
                {"id": "S4", "description": "duplicate unit is invalid", "args": ["1h1h"], "expect_error": "ValueError"},
                {"id": "S5", "description": "wrong unit order is invalid", "args": ["1m1h"], "expect_error": "ValueError"},
                {"id": "S6", "description": "unknown unit is invalid", "args": ["1x"], "expect_error": "ValueError"},
            ],
        },
    },
    {
        "id": "004-slugify",
        "title": "生成 slug",
        "difficulty": "medium",
        "tags": ["regex", "text"],
        "entrypoint": "slugify",
        "prompt": """Implement `slugify(text)` in `solution.py`.

Requirements:
- `text` must be a `str`; otherwise raise `TypeError`.
- Convert to lowercase.
- Keep only ASCII letters and digits; replace every run of other characters with a single hyphen `-`.
- Strip leading and trailing hyphens.
- Examples: `"Hello, World!"` -> `"hello-world"`, `"  Hello   World  "` -> `"hello-world"`, `"a--b"` -> `"a-b"`, `"Café"` -> `"caf"`.
""",
        "starter": '''def slugify(text):
    """Return a lowercase ASCII slug."""
    raise NotImplementedError
''',
        "tests": '''import unittest
from solution import slugify


class TestSlugify(unittest.TestCase):
    def test_punctuation(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")

    def test_spaces(self):
        self.assertEqual(slugify("  Hello   World  "), "hello-world")

    def test_double_hyphen(self):
        self.assertEqual(slugify("a--b"), "a-b")


if __name__ == "__main__":
    unittest.main()
''',
        "peak": '''import re


def slugify(text):
    if not isinstance(text, str):
        raise TypeError("slugify expects a string")
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
''',
        "normal_a": '''def slugify(text):
    return text.strip().lower().replace(" ", "-")
''',
        "normal_b": '''import re


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
''',
        "standard": {
            "criteria": ["empty -> empty", "only separators -> empty", "non-ASCII removed", "punctuation becomes hyphen", "non-str raises TypeError"],
            "checks": [
                {"id": "S1", "description": "empty string", "args": [""], "expected": ""},
                {"id": "S2", "description": "only separators becomes empty", "args": ["---"], "expected": ""},
                {"id": "S3", "description": "accented letter is removed", "args": ["Café"], "expected": "caf"},
                {"id": "S4", "description": "underscore becomes hyphen", "args": ["A_B"], "expected": "a-b"},
                {"id": "S5", "description": "multiple spaces collapse", "args": ["Hello  World"], "expected": "hello-world"},
                {"id": "S6", "description": "non-string input is rejected", "args": [123], "expect_error": "TypeError"},
            ],
        },
    },
    {
        "id": "005-chunk-list",
        "title": "列表分块",
        "difficulty": "easy",
        "tags": ["boundary", "validation"],
        "entrypoint": "chunk_list",
        "prompt": """Implement `chunk_list(items, size)` in `solution.py`.

Requirements:
- `items` is a sequence (for example a list or a string).
- `size` must be a positive `int` and must not be a `bool`; otherwise raise `ValueError`.
- Return a list of chunks, each of length `size` except possibly the last one.
- Empty input returns `[]`.
- Do not mutate `items`.
""",
        "starter": '''def chunk_list(items, size):
    """Split items into chunks of at most size."""
    raise NotImplementedError
''',
        "tests": '''import unittest
from solution import chunk_list


class TestChunkList(unittest.TestCase):
    def test_list_with_remainder(self):
        self.assertEqual(chunk_list([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])

    def test_string(self):
        self.assertEqual(chunk_list("abcdef", 2), ["ab", "cd", "ef"])

    def test_chunk_larger_than_items(self):
        self.assertEqual(chunk_list([1, 2], 5), [[1, 2]])


if __name__ == "__main__":
    unittest.main()
''',
        "peak": '''def chunk_list(items, size):
    if type(size) is not int or size <= 0:
        raise ValueError("size must be a positive int")
    return [items[index:index + size] for index in range(0, len(items), size)]
''',
        "normal_a": '''def chunk_list(items, size):
    return [items[index:index + size] for index in range(size, len(items), size)]
''',
        "normal_b": '''def chunk_list(items, size):
    return [items[index:index + size] for index in range(0, len(items), size)]
''',
        "standard": {
            "criteria": ["empty -> []", "partial final chunk", "size one", "zero size rejected", "negative size rejected", "bool size rejected", "string chunks"],
            "checks": [
                {"id": "S1", "description": "empty input", "args": [[], 2], "expected": []},
                {"id": "S2", "description": "chunk larger than input", "args": [[1, 2, 3], 4], "expected": [[1, 2, 3]]},
                {"id": "S3", "description": "size one", "args": [[1, 2, 3], 1], "expected": [[1], [2], [3]]},
                {"id": "S4", "description": "zero size is rejected", "args": [[1, 2], 0], "expect_error": "ValueError"},
                {"id": "S5", "description": "negative size is rejected", "args": [[1, 2], -1], "expect_error": "ValueError"},
                {"id": "S6", "description": "bool size is rejected", "args": [[1, 2], True], "expect_error": "ValueError"},
                {"id": "S7", "description": "string chunks", "args": ["abcd", 2], "expected": ["ab", "cd"]},
            ],
        },
    },
    {
        "id": "006-top-k-frequent",
        "title": "前 K 个高频元素",
        "difficulty": "medium",
        "tags": ["sorting", "validation"],
        "entrypoint": "top_k_frequent",
        "prompt": """Implement `top_k_frequent(items, k)` in `solution.py`.

Requirements:
- `items` is a list of hashable elements.
- `k` must be a non-negative `int` and must not be a `bool`; otherwise raise `ValueError`.
- Return a list of at most `k` elements ordered by frequency descending.
- Break ties by first appearance in `items` (the element that appeared first comes first).
- Return `[]` for empty input or `k == 0`.
""",
        "starter": '''def top_k_frequent(items, k):
    """Return the k most frequent items."""
    raise NotImplementedError
''',
        "tests": '''import unittest
from solution import top_k_frequent


class TestTopKFrequent(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(
            top_k_frequent(["b", "a", "a", "c", "a", "b"], 2),
            ["a", "b"],
        )

    def test_numbers(self):
        self.assertEqual(top_k_frequent([1, 2, 2, 3, 3, 3], 2), [3, 2])

    def test_tie_break(self):
        self.assertEqual(
            top_k_frequent([10, 20, 20, 30, 30, 30, 40, 40], 3),
            [30, 20, 40],
        )


if __name__ == "__main__":
    unittest.main()
''',
        "peak": '''from collections import Counter


def top_k_frequent(items, k):
    if type(k) is not int or k < 0:
        raise ValueError("k must be a non-negative int")
    if k == 0:
        return []
    counts = Counter(items)
    first_seen = {}
    for index, item in enumerate(items):
        first_seen.setdefault(item, index)
    ranked = sorted(counts, key=lambda item: (-counts[item], first_seen[item]))
    return ranked[:k]
''',
        "normal_a": '''def top_k_frequent(items, k):
    return list(dict.fromkeys(items))[:k]
''',
        "normal_b": '''from collections import Counter


def top_k_frequent(items, k):
    counts = Counter(items)
    first_seen = {}
    for index, item in enumerate(items):
        first_seen.setdefault(item, index)
    ranked = sorted(counts, key=lambda item: (-counts[item], first_seen[item]))
    return ranked[:k]
''',
        "standard": {
            "criteria": ["empty -> []", "k=0 -> []", "ties by first appearance", "at most k when fewer unique", "negative k rejected", "bool k rejected", "non-int k rejected"],
            "checks": [
                {"id": "S1", "description": "empty input", "args": [[], 3], "expected": []},
                {"id": "S2", "description": "k zero", "args": [["x", "y", "x"], 0], "expected": []},
                {"id": "S3", "description": "tie broken by first appearance", "args": [["b", "a", "b", "a"], 2], "expected": ["b", "a"]},
                {"id": "S4", "description": "fewer unique than k", "args": [[1, 2, 3], 5], "expected": [1, 2, 3]},
                {"id": "S5", "description": "negative k rejected", "args": [[1, 2], -1], "expect_error": "ValueError"},
                {"id": "S6", "description": "bool k rejected", "args": [[1, 2], True], "expect_error": "ValueError"},
                {"id": "S7", "description": "non-int k rejected", "args": [[1, 2], "2"], "expect_error": "ValueError"},
            ],
        },
    },
]


def main() -> None:
    tasks_dir = ROOT / "tasks"
    tasks_dir.mkdir(parents=True, exist_ok=True)
    for task in TASKS:
        folder = tasks_dir / task["id"]
        (folder / "repo").mkdir(parents=True, exist_ok=True)
        (folder / "tests").mkdir(parents=True, exist_ok=True)
        (folder / "solutions").mkdir(parents=True, exist_ok=True)

        meta = {
            "id": task["id"],
            "title": task["title"],
            "difficulty": task["difficulty"],
            "tags": task["tags"],
            "source_file": "solution.py",
            "entrypoint": task["entrypoint"],
            "timeout_sec": 10,
        }
        (folder / "task.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (folder / "prompt.md").write_text(task["prompt"].strip() + "\n", encoding="utf-8")
        (folder / "repo" / "solution.py").write_text(task["starter"], encoding="utf-8")
        (folder / "tests" / "test_solution.py").write_text(task["tests"], encoding="utf-8")
        (folder / "solutions" / "peak.py").write_text(task["peak"], encoding="utf-8")
        (folder / "solutions" / "normal_a.py").write_text(task["normal_a"], encoding="utf-8")
        (folder / "solutions" / "normal_b.py").write_text(task["normal_b"], encoding="utf-8")

        standard = normalize_standard(task["standard"])
        (folder / "standard.json").write_text(
            json.dumps(standard, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"wrote {task['id']}")


if __name__ == "__main__":
    main()
