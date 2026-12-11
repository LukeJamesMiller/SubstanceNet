"""Real scheduler concurrency and admission with offline resource fixtures."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_worker_capacity as capacity_policy
import substancenet_workflows as workflows
from substancenet_worker_coordination import WorkerCoordinator


def ample_capacity():
    return {
        "version": 1, "effective_cpu_count": 8,
        "memory_total_bytes": 16 * 1024 ** 3,
        "memory_available_bytes": 16 * 1024 ** 3,
        "filesystems": [
            {"device": 2, "roles": ["production"], "path": "/fixture/volume",
             "free_bytes": 150_000_000_000, "total_bytes": 200_000_000_000},
            {"device": 1, "roles": ["repository", "state"], "path": "/fixture/root",
             "free_bytes": 60_000_000_000, "total_bytes": 150_000_000_000},
        ],
        "warnings": [],
    }


class CoordinatorStub:
    def __init__(self, decide):
        self.decide = decide
        self.reports = []

    def recommend(self, report):
        self.reports.append(copy.deepcopy(report))
        return self.decide(report, len(self.reports))

    def summary(self):
        return {"state": "fixture", "reviews": len(self.reports)}


class ModelWorkerStub:
    """Only the advisor's API boundary is mocked; its policy remains real."""
    def __init__(self):
        self.received = []
        self.stop_event = threading.Event()
        self.deadline = time.monotonic() + 30
        self.budget_usd = 10
        self.max_calls = 40
        self._client = object()

    def totals(self):
        return {"model_calls": len(self.received), "run_usd": .001 * len(self.received),
                "remaining_usd": 10, "api_blocked": None}

    def recommend_workers(self, context):
        self.received.append(copy.deepcopy(context))
        return {"workers": context["safe_worker_limit"], "reason": "Independent ready work fits."}

    @staticmethod
    def redact(value):
        return str(value)


class AutomaticWorkerSchedulerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.repository = self.root / "repository"
        self.repository.mkdir()
        self.events = []

    def executor(self, **options):
        arguments = {
            "repository": self.repository, "state_directory": self.root / "state",
            "work_root": self.root / "work", "workers": 3,
            "reserve_bytes": 5_000_000_000, "capacity_checks": True,
            "automatic_workers": True,
            "logger": lambda event, **details: self.events.append((event, details)),
        }
        arguments.update(options)
        return workflows.WorkflowExecutor(**arguments)

    @staticmethod
    def task(identifier, **details):
        return {"id": identifier, "argv": [sys.executable, "-c", "pass"], **details}

    @staticmethod
    def plan(*tasks):
        return {"version": 1, "id": "auto-workers-fixture", "tasks": list(tasks)}

    @staticmethod
    def success():
        return {"exit_code": 0, "seconds": 0, "interrupted": False, "message": ""}

    def probe(self, snapshot=None):
        return patch.object(capacity_policy, "probe_capacity",
                            side_effect=lambda *args: copy.deepcopy(snapshot or ample_capacity()))

    def test_target_increase_fills_existing_pool_without_restarting_work(self):
        coordinator = CoordinatorStub(lambda report, number: 1 if number == 1 else 3)
        executor = self.executor(worker_coordinator=coordinator)
        overlap = threading.Barrier(3)
        lock = threading.Lock()
        active = peak = 0
        starts = []

        def command(task, attempt):
            nonlocal active, peak
            with lock:
                active += 1
                peak = max(peak, active)
                starts.append(task["id"])
            try:
                overlap.wait(timeout=3)
            finally:
                with lock:
                    active -= 1
            return self.success()

        with self.probe(), patch.object(executor, "_command", side_effect=command):
            result = executor.run(self.plan(*(self.task(str(index)) for index in range(3))))
        self.assertEqual(result["state"], "complete")
        self.assertEqual(peak, 3)
        self.assertEqual(sorted(starts), ["0", "1", "2"])
        targets = [details["workers"] for event, details in self.events if event == "worker_allocation"]
        self.assertIn(1, targets)
        self.assertIn(3, targets)
        self.assertTrue(any(report["running_count"] == 1 for report in coordinator.reports[1:]))

    def test_lower_target_drains_running_commands_before_another_launch(self):
        lowered = threading.Event()
        release_second = threading.Event()
        release_third = threading.Event()
        active = set()
        completed = set()
        peak = 0
        lock = threading.Lock()

        def choose(report, number):
            if number > 1:
                lowered.set()
            return 3 if number == 1 else 1

        def log(event, **details):
            self.events.append((event, details))
            scheduler = details.get("scheduler", {})
            if event == "workflow_heartbeat" and scheduler.get("worker_target") == 1:
                if scheduler["running"] == 2:
                    release_second.set()
                if scheduler["running"] == 1:
                    release_third.set()

        executor = self.executor(worker_coordinator=CoordinatorStub(choose), logger=log)

        def command(task, attempt):
            nonlocal peak
            identifier = task["id"]
            with lock:
                if identifier == "fourth":
                    self.assertEqual(completed, {"first", "second", "third"})
                    self.assertFalse(active)
                active.add(identifier)
                peak = max(peak, len(active))
            try:
                if identifier != "fourth":
                    self.assertTrue(lowered.wait(3), "Target did not decrease while tasks were running.")
                if identifier == "second":
                    self.assertTrue(release_second.wait(3), "The first running task did not finish.")
                if identifier == "third":
                    self.assertTrue(release_third.wait(3), "The target did not wait for the other tasks.")
            finally:
                with lock:
                    active.remove(identifier)
                    completed.add(identifier)
            return self.success()

        with self.probe(), patch.object(executor, "_command", side_effect=command):
            result = executor.run(self.plan(*(self.task(name) for name in ("first", "second", "third", "fourth"))))
        self.assertEqual(result["state"], "complete")
        self.assertEqual(peak, 3)
        self.assertEqual(result["counts"]["interrupted"], 0)
        self.assertEqual([record["attempts"] for record in result["tasks"]], [1] * 4)
        self.assertFalse(executor.stop_event.is_set())

    def test_existing_success_receipts_survive_auto_and_manual_ceiling_changes(self):
        plan = self.plan(self.task("prepare", outputs=["{work}/complete.txt"]),
                         self.task("register", dependencies=["prepare"], outputs=["{work}/complete.txt"]))
        legacy = self.executor(workers=1, capacity_checks=False, automatic_workers=False)

        def command(task, attempt):
            for output in legacy._outputs(task):
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text("completed once")
            return self.success()

        with patch.object(legacy, "_command", side_effect=command):
            first = legacy.run(plan)
        fingerprints = {record["id"]: record["fingerprint"] for record in first["tasks"]}
        for options in ({"workers": 3, "automatic_workers": True},
                        {"workers": 2, "automatic_workers": False}):
            executor = self.executor(**options)
            with self.probe(), patch.object(executor, "_command") as mocked:
                result = executor.run(plan)
            mocked.assert_not_called()
            self.assertEqual(result["state"], "complete")
            self.assertEqual([record["attempts"] for record in result["tasks"]], [1, 1])
            self.assertEqual({record["id"]: record["fingerprint"] for record in result["tasks"]}, fingerprints)
            for record in result["tasks"]:
                saved = json.loads((executor.control / "tasks" / (record["id"] + ".json")).read_text())
                self.assertEqual(saved["fingerprint"], fingerprints[record["id"]])

    def test_capacity_is_remeasured_after_model_before_launching_any_command(self):
        snapshot = ample_capacity()

        def choose(report, number):
            snapshot["filesystems"][1]["free_bytes"] = 100_000_000
            return 3

        executor = self.executor(worker_coordinator=CoordinatorStub(choose))
        plan = self.plan(self.task("collect"), self.task("register", dependencies=["collect"]))
        with self.probe(snapshot) as probe, patch.object(executor, "_command") as command:
            result = executor.run(plan)
        command.assert_not_called()
        self.assertGreaterEqual(probe.call_count, 2)
        self.assertEqual([record["state"] for record in result["tasks"]], ["blocked", "blocked"])
        self.assertIn("repository/state disk", result["tasks"][0]["message"])
        self.assertEqual(result["scheduler"]["worker_target"], 0)

    def test_real_capacity_holds_finish_with_blocked_descendants_without_spinning(self):
        for cause in ("memory", "root_disk"):
            with self.subTest(cause=cause):
                snapshot = ample_capacity()
                if cause == "memory":
                    snapshot["memory_available_bytes"] = 0
                else:
                    snapshot["filesystems"][1]["free_bytes"] = 0
                executor = self.executor()
                plan = self.plan(self.task("collect"),
                                 self.task("register", dependencies=["collect"]),
                                 self.task("downstream", dependencies=["register"]))
                with self.probe(snapshot) as probe, patch.object(executor, "_command") as command:
                    result = executor.run(plan)
                command.assert_not_called()
                self.assertLessEqual(probe.call_count, 2, "A terminal capacity hold kept polling.")
                self.assertEqual(result["state"], "partial")
                self.assertEqual([record["state"] for record in result["tasks"]], ["blocked"] * 3)
                self.assertEqual([record["attempts"] for record in result["tasks"]], [0] * 3)
                self.assertEqual(result["counts"]["pending"], 0)

    def test_real_coordinator_receives_ready_task_family_counts(self):
        worker = ModelWorkerStub()
        coordinator = WorkerCoordinator(worker, maximum_workers=3)
        executor = self.executor(worker_coordinator=coordinator)
        overlap = threading.Barrier(3)

        def command(task, attempt):
            overlap.wait(timeout=3)
            return self.success()

        plan = self.plan(
            self.task("fcc-first", argv=[sys.executable, "/fixture/fcc_paged_pipeline.py", "run"]),
            self.task("fcc-second", argv=[sys.executable, "/fixture/fcc_paged_pipeline.py", "run"]),
            self.task("lehd-first", argv=[sys.executable, "/fixture/lehd_pipeline.py", "run"]))
        with self.probe(), patch.object(executor, "_command", side_effect=command):
            result = executor.run(plan)
        self.assertEqual(result["state"], "complete")
        self.assertEqual(len(worker.received), 1)
        self.assertEqual(worker.received[0]["task_families"],
                         {"fcc_paged_pipeline.py": 2, "lehd_pipeline.py": 1})
        self.assertEqual(worker.received[0]["ready_count"], 3)
        self.assertNotIn("/fixture", json.dumps(worker.received[0]))
        self.assertEqual(coordinator.summary()["model_calls"], 1)


if __name__ == "__main__":
    unittest.main()
