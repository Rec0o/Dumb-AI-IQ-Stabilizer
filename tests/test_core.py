from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from iqstabilizer.config import get_profile, load_profiles
from iqstabilizer.engine import run_task
from iqstabilizer.providers import make_provider
from iqstabilizer.report import build_report, wilson_interval
from iqstabilizer.sandbox import run_hidden_tests, run_standard_checks
from iqstabilizer.store import Store
from iqstabilizer.tasks import load_tasks


class TestTaskPack(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tasks = {task.id: task for task in load_tasks(ROOT / "tasks")}

    def test_loads_six_tasks(self) -> None:
        self.assertEqual(len(self.tasks), 6)

    def test_peak_passes_hidden_and_standard(self) -> None:
        for task_id, task in self.tasks.items():
            peak = (task.dir / "solutions" / "peak.py").read_text(encoding="utf-8")
            with self.subTest(task=task_id):
                hidden = run_hidden_tests(task, peak)
                self.assertTrue(hidden["passed"], hidden["output"])
                self.assertEqual(hidden["passed_count"], 3)
                self.assertIsNotNone(task.standard_fixture)
                standard = json.loads(task.standard_fixture.read_text(encoding="utf-8"))
                result = run_standard_checks(task, peak, standard)
                self.assertTrue(result["passed"], result)

    def test_normal_a_fails_all_hidden(self) -> None:
        for task_id, task in self.tasks.items():
            code = (task.dir / "solutions" / "normal_a.py").read_text(encoding="utf-8")
            with self.subTest(task=task_id):
                hidden = run_hidden_tests(task, code)
                self.assertFalse(hidden["passed"])
                self.assertEqual(hidden["passed_count"], 0, hidden["output"])

    def test_normal_b_passes_hidden_but_fails_standard(self) -> None:
        for task_id, task in self.tasks.items():
            code = (task.dir / "solutions" / "normal_b.py").read_text(encoding="utf-8")
            with self.subTest(task=task_id):
                hidden = run_hidden_tests(task, code)
                self.assertTrue(hidden["passed"], hidden["output"])
                standard = json.loads(task.standard_fixture.read_text(encoding="utf-8"))
                result = run_standard_checks(task, code, standard)
                self.assertFalse(result["passed"], result)


class TestReportMath(unittest.TestCase):
    def test_wilson(self) -> None:
        self.assertIsNone(wilson_interval(0, 0))
        low, high = wilson_interval(0, 18)
        self.assertAlmostEqual(low, 0.0, places=6)
        self.assertGreater(high, 0.1)
        self.assertLess(high, 0.25)
        low, high = wilson_interval(18, 18)
        self.assertLess(low, 0.9)
        self.assertAlmostEqual(high, 1.0, places=6)


class TestPipeline(unittest.TestCase):
    def test_scripted_demo_pipeline(self) -> None:
        profiles = load_profiles(ROOT / "profiles.json")
        peak_profile = get_profile(profiles, "demo-peak")
        normal_profile = get_profile(profiles, "demo-normal")
        tasks = load_tasks(ROOT / "tasks")
        with tempfile.TemporaryDirectory() as temp_dir:
            store = Store(Path(temp_dir))
            peak_provider = make_provider(peak_profile, ROOT / "tasks")
            normal_provider = make_provider(normal_profile, ROOT / "tasks")
            for task in tasks:
                record = run_task(
                    peak_provider,
                    task,
                    peak_profile,
                    "demo-peak",
                    "baseline",
                    "test-baseline",
                    0,
                    store,
                    create_standard=True,
                )
                self.assertIsNotNone(record.get("hidden"))
                self.assertTrue(record["hidden"]["passed"], record)
                self.assertIn("standard_id", record.get("standard") or {}, record)

            check_records = []
            for task in tasks:
                standard = store.latest_standard(task.id)
                self.assertIsNotNone(standard)
                for run_index in range(3):
                    check_records.append(
                        run_task(
                            normal_provider,
                            task,
                            normal_profile,
                            "demo-normal",
                            "check",
                            "test-check",
                            run_index,
                            store,
                            standard=standard,
                        )
                    )
            hidden_passed = sum(
                1 for record in check_records if record["hidden"]["passed"]
            )
            standard_passed = sum(
                1 for record in check_records if record["standard"]["passed"]
            )
            self.assertEqual(hidden_passed, 6)
            self.assertEqual(standard_passed, 0)
            markdown, summary = build_report(store, "test-baseline", "test-check")
            self.assertIn("scripted", markdown)
            self.assertEqual(summary["check"]["hidden_passed"], 6)
            self.assertEqual(summary["check"]["standard_passed"], 0)


if __name__ == "__main__":
    unittest.main()
