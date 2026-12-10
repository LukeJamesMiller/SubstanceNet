"""Offline functional checks for deterministic execution and recovery."""
from pathlib import Path
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_workflows import WorkflowExecutor, validate_plan


class WorkflowChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.events = []

    def tearDown(self):
        self.temporary.cleanup()

    def executor(self, **kwargs):
        options = dict(repository=self.repo, state_directory=self.root / "state", work_root=self.root / "work",
                       logger=lambda event, **data: self.events.append((event, data)), workers=3, reserve_bytes=0)
        options.update(kwargs)
        return WorkflowExecutor(**options)

    @staticmethod
    def task(identifier, code, **extra):
        return {"id": identifier, "description": identifier, "argv": [sys.executable, "-c", code], **extra}

    @staticmethod
    def plan(*tasks):
        return {"version": 1, "id": "fixture", "tasks": list(tasks)}

    def test_parallel_execution_and_no_model(self):
        code = "from pathlib import Path; import json,time; start=time.monotonic(); time.sleep(.35); Path('times.json').write_text(json.dumps([start,time.monotonic()]))"
        plan = self.plan(self.task("one", code, outputs=["times.json"]), self.task("two", code, outputs=["times.json"]))
        with patch.dict(sys.modules, {"openai": None}):
            result = self.executor().run(plan)
        self.assertEqual(result["state"], "complete")
        self.assertEqual(result["model_calls"], 0)
        a, b = [json.loads((self.root / "work/workflows/fixture" / name / "times.json").read_text()) for name in ("one", "two")]
        self.assertLess(max(a[0], b[0]), min(a[1], b[1]))

    def test_successful_resume_and_dependency_invalidation(self):
        code = "from pathlib import Path; p=Path('count'); p.write_text(str(int(p.read_text())+1 if p.exists() else 1))"
        plan = self.plan(self.task("one", code, outputs=["count"]), self.task("two", code, dependencies=["one"], outputs=["count"]))
        first = self.executor().run(plan)
        second = self.executor().run(plan)
        self.assertEqual([task["attempts"] for task in second["tasks"]], [1, 1])
        plan["tasks"][0]["revision"] = "2"
        third = self.executor().run(plan)
        self.assertEqual(third["state"], "complete")
        for name in ("one", "two"):
            self.assertEqual((self.root / "work/workflows/fixture" / name / "count").read_text(), "2")
        self.assertNotEqual(first["tasks"][1]["fingerprint"], third["tasks"][1]["fingerprint"])

    def test_failed_task_does_not_stop_independent_task(self):
        plan = self.plan(self.task("bad", "raise SystemExit(8)"), self.task("dependent", "raise AssertionError('must not execute')", dependencies=["bad"]),
                         self.task("good", "from pathlib import Path; Path('done').write_text('yes')", outputs=["done"]))
        result = self.executor().run(plan)
        self.assertEqual(result["state"], "partial")
        self.assertEqual({task["id"]: task["state"] for task in result["tasks"]}, {"bad": "failed", "dependent": "blocked", "good": "succeeded"})
        again = self.executor().run(plan)
        self.assertEqual(again["tasks"][0]["attempts"], 1)
        explicit = self.executor(retry_failed=True).run(plan)
        self.assertEqual(explicit["tasks"][0]["attempts"], 2)

    def test_interrupted_nonresumable_is_not_replayed(self):
        plan = self.plan(self.task("one", "from pathlib import Path; Path('count').write_text('created')"))
        self.executor().run(plan)
        receipt = self.root / "state/workflows/fixture/tasks/one.json"
        record = json.loads(receipt.read_text())
        record["state"] = "running"
        receipt.write_text(json.dumps(record))
        result = self.executor().run(plan)
        self.assertEqual(result["tasks"][0]["state"], "interrupted")
        self.assertEqual(result["tasks"][0]["attempts"], 1)
        plan["tasks"][0]["resumable"] = True
        result = self.executor().run(plan)
        self.assertEqual(result["state"], "complete")

    def test_checkout_writers_are_serialized(self):
        code = "from pathlib import Path; import json,time; start=time.monotonic(); time.sleep(.2); Path('times.json').write_text(json.dumps([start,time.monotonic()]))"
        plan = self.plan(self.task("one", code, writes_checkout=True, outputs=["times.json"]), self.task("two", code, writes_checkout=True, outputs=["times.json"]))
        self.executor().run(plan)
        a, b = [json.loads((self.root / "work/workflows/fixture" / name / "times.json").read_text()) for name in ("one", "two")]
        self.assertLessEqual(min(a[1], b[1]), max(a[0], b[0]))

    def test_cancellation_stops_process_and_keeps_receipt(self):
        stop = threading.Event()
        plan = self.plan(self.task("slow", "from pathlib import Path; import time; Path('started').write_text('yes'); time.sleep(30); Path('unexpected').write_text('no')", resumable=True))
        executor = self.executor(stop_event=stop)
        thread = threading.Thread(target=lambda: (time.sleep(.3), stop.set()))
        started = time.monotonic()
        thread.start()
        result = executor.run(plan)
        thread.join()
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(result["state"], "stopped")
        self.assertTrue((self.root / "work/workflows/fixture/slow/started").exists())
        self.assertFalse((self.root / "work/workflows/fixture/slow/unexpected").exists())
        self.assertEqual(json.loads((self.root / "state/workflows/fixture/tasks/slow.json").read_text())["state"], "interrupted")

    def test_missing_output_is_failure(self):
        result = self.executor().run(self.plan(self.task("one", "pass", outputs=["missing"])))
        self.assertEqual(result["tasks"][0]["state"], "failed")
        self.assertIn("Expected output", result["tasks"][0]["message"])

    def test_publication_failure_does_not_repeat_data_work(self):
        calls = []

        def publish(task, receipt):
            calls.append(task["id"])
            raise RuntimeError("temporary push failure")

        plan = self.plan(self.task("one", "from pathlib import Path; Path('done').write_text('yes')", outputs=["done"], writes_checkout=True))
        executor = self.executor(on_success=publish)
        result = executor.run(plan)
        self.assertEqual(result["state"], "complete")
        self.assertEqual(result["tasks"][0]["state"], "succeeded")
        self.assertTrue(result["tasks"][0]["publication_pending"])
        self.assertIn("temporary push failure", result["tasks"][0]["publication_error"])
        self.assertEqual(result["publication_pending"], 1)
        record = executor.record_publication("one", {"state": "pending", "reason": "still offline"})
        self.assertTrue(record["publication_pending"])
        record = executor.record_publication("one", {"state": "published"})
        self.assertFalse(record["publication_pending"])
        self.assertNotIn("publication_error", record)
        result = self.executor(on_success=publish).run(plan)
        self.assertEqual(result["tasks"][0]["attempts"], 1)
        self.assertEqual(calls, ["one"])

    def test_logs_redact_secrets_and_command_does_not_inherit_model_key(self):
        secret = "fixture-sensitive-api-key-012345"
        with patch.dict(os.environ, {"OPENAI_API_KEY": secret, "GITHUB_TOKEN": "fixture-github-secret-012345"}):
            task = self.task("one", "import os; assert 'OPENAI_API_KEY' not in os.environ; assert os.environ['SUBSTANCENET_RELEASE_TOKEN']==os.environ['GITHUB_TOKEN']; print(os.environ['GITHUB_TOKEN'])")
            result = self.executor().run(self.plan(task))
        self.assertEqual(result["state"], "complete")
        log = Path(result["tasks"][0]["log_file"]).read_text()
        self.assertIn("[REDACTED]", log)
        self.assertNotIn("fixture-github-secret", log)
        self.assertNotIn(secret, json.dumps(result))

    def test_plan_validation_rejects_cycles_unknown_fields_and_escaped_paths(self):
        with self.assertRaises(ValueError):
            validate_plan(self.plan(self.task("one", "pass", dependencies=["two"]), self.task("two", "pass", dependencies=["one"])))
        with self.assertRaises(ValueError):
            validate_plan(self.plan(self.task("one", "pass", retrys=1)))
        with self.assertRaises(ValueError):
            self.executor().run(self.plan(self.task("one", "pass", cwd="/")))

    def test_timeout_is_failed_and_bounded(self):
        started = time.monotonic()
        result = self.executor().run(self.plan(self.task("one", "import time; time.sleep(10)", timeout_seconds=.2)))
        self.assertLess(time.monotonic() - started, 3)
        self.assertEqual(result["tasks"][0]["exit_code"], 124)
        self.assertEqual(result["tasks"][0]["state"], "failed")


if __name__ == "__main__":
    unittest.main()
