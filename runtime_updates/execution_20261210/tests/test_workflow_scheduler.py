"""Offline worker admission, disk holds, and aggregate status checks."""
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_workflows as workflows


class WorkflowSchedulerChecks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.repository = self.root / "repository"
        self.repository.mkdir()
        self.events = []

    def executor(self, **options):
        arguments = dict(repository=self.repository, state_directory=self.root / "state",
                         work_root=self.root / "work", workers=4, reserve_bytes=0,
                         logger=lambda event, **details: self.events.append((event, details)))
        arguments.update(options)
        return workflows.WorkflowExecutor(**arguments)

    @staticmethod
    def task(identifier, **details):
        return dict(id=identifier, argv=[sys.executable, "-c", "pass"], **details)

    @staticmethod
    def plan(*tasks):
        return dict(version=1, id="scheduler-fixture", tasks=list(tasks))

    @staticmethod
    def success():
        return dict(exit_code=0, seconds=0, interrupted=False, message="")

    def test_four_independent_fcc_preparations_fill_workers_and_imports_serialize(self):
        preparation_barrier = threading.Barrier(4)
        counters_lock = threading.Lock()
        active = dict(preparations=0, imports=0)
        peak = dict(preparations=0, imports=0)
        tasks = []
        for release in ("abcd-0001", "abcd-0002", "abcd-0003", "abcd-0004"):
            prepare = f"fcc-{release}-prepare"
            tasks.append(self.task(prepare, resources=["fcc-release:" + release]))
            tasks.append(self.task(f"fcc-{release}-import", dependencies=[prepare],
                                   writes_checkout=True))
        executor = self.executor()

        def command(task, attempt):
            preparation = task["id"].endswith("-prepare")
            kind = "preparations" if preparation else "imports"
            with counters_lock:
                active[kind] += 1
                peak[kind] = max(peak[kind], active[kind])
            try:
                if preparation:
                    preparation_barrier.wait(timeout=3)
                else:
                    parent = task["dependencies"][0]
                    self.assertEqual(executor.records[parent]["state"], "succeeded")
                    time.sleep(.025)
            finally:
                with counters_lock:
                    active[kind] -= 1
            return self.success()

        with patch.object(executor, "_command", side_effect=command):
            result = executor.run(self.plan(*tasks))
        self.assertEqual(result["state"], "complete")
        self.assertEqual(peak, dict(preparations=4, imports=1))
        self.assertEqual([record["attempts"] for record in result["tasks"]], [1] * 8)
        self.assertTrue(any(event == "workflow_heartbeat" and details["scheduler"]["running"] == 4
                            for event, details in self.events))

    def test_idle_slots_report_dependencies_resources_and_disk_without_stopping_small_work(self):
        release_commands = threading.Event()
        first_finished = threading.Event()
        executor = self.executor(reserve_bytes=1_000_000_000)
        tasks = [self.task("first", resources=["shared-target"], reserve_bytes=2_000_000_000),
                 self.task("conflict", resources=["shared-target"]),
                 self.task("large", reserve_bytes=5_000_000_000),
                 self.task("dependent", dependencies=["first"]),
                 self.task("small", reserve_bytes=1_000_000_000)]

        def log(event, **details):
            self.events.append((event, details))
            if event == "workflow_heartbeat" and details["scheduler"]["running"] == 2:
                release_commands.set()

        def command(task, attempt):
            if task["id"] in {"first", "small"}:
                self.assertTrue(release_commands.wait(3), "Independent small task did not start.")
            if task["id"] == "first":
                first_finished.set()
            elif task["id"] in {"conflict", "dependent", "large"}:
                self.assertTrue(first_finished.is_set())
            return self.success()

        executor.logger = log
        with patch.object(executor, "_command", side_effect=command), \
             patch.object(workflows.shutil, "disk_usage", return_value=types.SimpleNamespace(free=6_000_000_000)):
            result = executor.run(self.plan(*tasks))
        self.assertEqual(result["state"], "complete")
        held = next(details for event, details in self.events
                    if event == "workflow_heartbeat" and details["scheduler"]["running"] == 2)
        self.assertEqual(held["scheduler"]["waiting_dependencies"], 1)
        self.assertEqual(held["scheduler"]["waiting_resources"], 1)
        self.assertEqual(held["scheduler"]["waiting_disk"], 1)
        self.assertEqual(held["scheduler"]["disk_required_bytes"], 9_000_000_000)
        self.assertEqual(held["scheduler"]["disk_free_bytes"], 6_000_000_000)
        self.assertIn("2/4 running", held["message"])
        self.assertIn("1 ready waiting disk", held["message"])
        self.assertIn("9.00 GB required, 6.00 GB free", held["message"])
        self.assertIn("shared-target", held["message"])

    def test_disk_hold_is_reconsidered_after_later_small_task_frees_space(self):
        available = [4_000_000_000]
        executed = []
        executor = self.executor(reserve_bytes=1_000_000_000)
        plan = self.plan(self.task("large", reserve_bytes=5_000_000_000),
                         self.task("small-cleanup", reserve_bytes=1_000_000_000),
                         self.task("register", dependencies=["large"], writes_checkout=True))

        def command(task, attempt):
            executed.append(task["id"])
            if task["id"] == "small-cleanup":
                self.assertEqual(executor.records["large"]["state"], "pending")
                self.assertEqual(executor.records["large"]["attempts"], 0)
                available[0] = 8_000_000_000
            return self.success()

        with patch.object(executor, "_command", side_effect=command), \
             patch.object(workflows.shutil, "disk_usage", side_effect=lambda path: types.SimpleNamespace(free=available[0])):
            result = executor.run(plan)
        self.assertEqual(result["state"], "complete")
        self.assertEqual(executed, ["small-cleanup", "large", "register"])
        self.assertEqual([record["attempts"] for record in result["tasks"]], [1, 1, 1])

    def test_terminal_disk_hold_keeps_unstarted_receipts_and_blocks_descendants(self):
        executor = self.executor(reserve_bytes=1_000_000_000)
        plan = self.plan(self.task("large", reserve_bytes=2_000_000_000),
                         self.task("register", dependencies=["large"], writes_checkout=True),
                         self.task("dependent", dependencies=["register"]))
        with patch.object(executor, "_command", side_effect=AssertionError("Disk reserve was bypassed.")), \
             patch.object(workflows.shutil, "disk_usage", return_value=types.SimpleNamespace(free=2_000_000_000)):
            result = executor.run(plan)
        self.assertEqual(result["state"], "partial")
        self.assertEqual(result["counts"]["failed"], 0)
        self.assertEqual([record["state"] for record in result["tasks"]], ["blocked"] * 3)
        self.assertEqual(result["scheduler"]["blocked_disk"], 1)
        self.assertEqual(result["scheduler"]["waiting_dependencies"], 0)
        self.assertIn("3.00 GB required", result["tasks"][0]["message"])
        self.assertIn("2.00 GB free", result["tasks"][0]["message"])
        for record in result["tasks"]:
            saved = json.loads((executor.control / "tasks" / (record["id"] + ".json")).read_text())
            self.assertEqual(saved["state"], "blocked")
            self.assertEqual(saved["attempts"], 0)
            self.assertNotIn("exit_code", saved)
        with patch.object(executor, "_command", return_value=self.success()), \
             patch.object(workflows.shutil, "disk_usage", return_value=types.SimpleNamespace(free=5_000_000_000)):
            resumed = executor.run(plan)
        self.assertEqual(resumed["state"], "complete")
        self.assertEqual([record["attempts"] for record in resumed["tasks"]], [1] * 3)

    def test_changed_volume_does_not_start_commands_or_look_like_disk_exhaustion(self):
        executor = self.executor()
        executor.device = -1
        with patch.object(executor, "_command", side_effect=AssertionError("Changed volume was used.")):
            result = executor.run(self.plan(self.task("held"), self.task("dependent", dependencies=["held"])))
        self.assertEqual(result["state"], "partial")
        self.assertEqual([record["state"] for record in result["tasks"]], ["blocked", "blocked"])
        self.assertEqual(result["scheduler"]["blocked_volume"], 1)
        self.assertEqual(result["scheduler"]["blocked_disk"], 0)
        self.assertIn("Production volume changed", result["tasks"][0]["message"])

    def test_unchanged_wait_reasons_emit_once_per_thirty_seconds_despite_free_byte_changes(self):
        clock = [100.0]
        available = [5_000_000_000]
        release_command = threading.Event()
        heartbeat_times = []
        original_wait = workflows.wait

        def log(event, **details):
            self.events.append((event, details))
            if event == "workflow_heartbeat" and details["scheduler"]["running"] == 1:
                heartbeat_times.append(clock[0])
                if len(heartbeat_times) == 2:
                    release_command.set()

        def command(task, attempt):
            self.assertTrue(release_command.wait(3), "Aggregate heartbeat did not arrive.")
            return self.success()

        def advance_wait(futures, timeout, return_when):
            clock[0] += 10
            available[0] -= 100_000
            return original_wait(futures, timeout=2 if release_command.is_set() else .01,
                                 return_when=return_when)

        executor = self.executor(workers=2, reserve_bytes=1_000_000_000, logger=log)
        plan = self.plan(self.task("running", reserve_bytes=3_000_000_000),
                         self.task("held", reserve_bytes=5_000_000_000))
        with patch.object(executor, "_command", side_effect=command), \
             patch.object(executor, "_report", wraps=executor._report) as report, \
             patch.object(workflows.time, "monotonic", side_effect=lambda: clock[0]), \
             patch.object(workflows, "wait", side_effect=advance_wait), \
             patch.object(workflows.shutil, "disk_usage", side_effect=lambda path: types.SimpleNamespace(free=available[0])):
            result = executor.run(plan)
        self.assertEqual(heartbeat_times, [100.0, 130.0])
        self.assertLessEqual(report.call_count, 4)
        self.assertEqual([record["state"] for record in result["tasks"]], ["succeeded", "blocked"])


if __name__ == "__main__":
    unittest.main()
