"""Offline checks for bounded commands sharing one fair workflow worker pool."""
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_workflows as workflows


class WorkflowSliceChecks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.repository = self.root / "repository"
        self.repository.mkdir()
        self.events = []

    def executor(self, **options):
        arguments = dict(repository=self.repository, state_directory=self.root / "state",
                         work_root=self.root / "work", workers=1, reserve_bytes=0,
                         logger=lambda event, **details: self.events.append((event, details)))
        arguments.update(options)
        return workflows.WorkflowExecutor(**arguments)

    @staticmethod
    def task(identifier, **details):
        return dict(id=identifier, argv=[sys.executable, "-c", "pass"], **details)

    @classmethod
    def sliced_task(cls, identifier, **details):
        return cls.task(identifier, yield_exit_code=75, resumable=True, **details)

    @staticmethod
    def plan(*tasks):
        return dict(version=1, id="slice-fixture", tasks=list(tasks))

    @staticmethod
    def result(code=0, message=""):
        return dict(exit_code=code, seconds=0, interrupted=False, message=message)

    def test_optional_fields_do_not_change_legacy_normalization_or_fingerprint(self):
        raw = self.task("legacy")
        expected = dict(raw, description="legacy", cwd="workspace", dependencies=[],
                        resources=[], outputs=[], writes_checkout=False, resumable=False,
                        timeout_seconds=7200, retry_limit=0, retryable_exit_codes=[],
                        reserve_bytes=0, revision="1")
        normalized = workflows.validate_plan(self.plan(raw))[0]
        self.assertEqual(normalized, expected)
        self.assertNotIn("yield_exit_code", normalized)
        self.assertNotIn("dispatch_priority", normalized)
        encoded = json.dumps(dict(task=expected, dependencies={}), sort_keys=True,
                             separators=(",", ":")).encode()
        executor = self.executor()
        with patch.object(executor, "_command", return_value=self.result()):
            summary = executor.run(self.plan(raw))
        self.assertEqual(summary["tasks"][0]["fingerprint"], hashlib.sha256(encoded).hexdigest())
        resumed = self.executor()
        with patch.object(resumed, "_command", side_effect=AssertionError("Legacy work repeated.")):
            self.assertEqual(resumed.run(self.plan(raw))["state"], "complete")

    def test_yield_is_checkpoint_without_failure_repair_publication_or_final_output(self):
        published, repaired, checkpoint_states = [], [], []
        executor = self.executor(on_success=lambda task, record: published.append(task["id"]),
                                 on_failure=lambda *args: repaired.append(args))
        original_logger = executor.logger

        def logger(event, **details):
            original_logger(event, **details)
            if event == "workflow_yielded":
                checkpoint_states.append(copy.deepcopy(executor.records[details["task_id"]]))
                self.assertEqual(published, [])
                self.assertEqual(repaired, [])

        executor.logger = logger
        task = self.sliced_task("part", outputs=["complete.json"])

        def command(task, attempt):
            if attempt == 1:
                self.assertFalse(executor._outputs(task)[0].exists())
                return self.result(75, "Saved 5 pages; remaining rows queued.")
            output = executor._outputs(task)[0]
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text("{}")
            return self.result()

        with patch.object(executor, "_command", side_effect=command):
            summary = executor.run(self.plan(task))
        self.assertEqual(summary["state"], "complete")
        self.assertEqual(summary["counts"]["failed"], 0)
        self.assertEqual(summary["tasks"][0]["slices_completed"], 1)
        self.assertEqual(summary["tasks"][0]["attempts"], 2)
        self.assertEqual(checkpoint_states[0]["state"], "pending")
        self.assertIn("remaining work queued", checkpoint_states[0]["message"])
        self.assertEqual(published, ["part"])
        self.assertEqual(repaired, [])

    def test_slices_rotate_and_ready_finalize_then_import_take_priority(self):
        executor = self.executor()
        tasks = [self.sliced_task("large"), self.sliced_task("small"), self.task("independent"),
                 self.task("finalize-small", dependencies=["small"], dispatch_priority=20),
                 self.task("import-small", dependencies=["finalize-small"], writes_checkout=True,
                           dispatch_priority=30)]
        calls = []

        def command(task, attempt):
            calls.append((task["id"], attempt))
            if task["id"] == "large" and attempt < 3 or task["id"] == "small" and attempt < 2:
                return self.result(75)
            return self.result()

        with patch.object(executor, "_command", side_effect=command):
            summary = executor.run(self.plan(*tasks))
        self.assertEqual(summary["state"], "complete")
        self.assertEqual(calls, [("large", 1), ("small", 1), ("independent", 1),
                                 ("large", 2), ("small", 2), ("finalize-small", 1),
                                 ("import-small", 1), ("large", 3)])

    def test_partitions_from_multiple_editions_share_one_worker_ceiling(self):
        executor = self.executor(workers=2)
        tasks = [self.sliced_task(f"{edition}-{part}") for edition in ("edition-a", "edition-b")
                 for part in range(3)]
        lock = threading.Lock()
        active = Counter()
        peaks = dict(total=0, same_partition=0)

        def command(task, attempt):
            with lock:
                active[task["id"]] += 1
                peaks["total"] = max(peaks["total"], sum(active.values()))
                peaks["same_partition"] = max(peaks["same_partition"], active[task["id"]])
            try:
                time.sleep(.02)
                return self.result(75 if attempt == 1 else 0)
            finally:
                with lock:
                    active[task["id"]] -= 1

        with patch.object(executor, "_command", side_effect=command):
            summary = executor.run(self.plan(*tasks))
        self.assertEqual(summary["state"], "complete")
        self.assertEqual(peaks, dict(total=2, same_partition=1))
        self.assertEqual([record["attempts"] for record in summary["tasks"]], [2] * 6)

    def test_pending_checkpoint_cannot_relaunch_while_its_future_is_active(self):
        executor = self.executor(workers=2)
        checkpoint_saved = threading.Event()
        release_future = threading.Event()
        inspected_active_checkpoint = threading.Event()
        calls, results, errors = [], [], []
        original_execute = executor._execute
        original_allocate = executor._allocate_workers
        original_wait = workflows.wait

        def command(task, attempt):
            calls.append(attempt)
            return self.result(75 if attempt == 1 else 0)

        def execute(task):
            result = original_execute(task)
            if result["state"] == "pending":
                checkpoint_saved.set()
                self.assertTrue(release_future.wait(3))
            return result

        def allocate(tasks, active_ids):
            if checkpoint_saved.is_set() and "part" in active_ids:
                inspected_active_checkpoint.set()
            return original_allocate(tasks, active_ids)

        def run():
            try:
                results.append(executor.run(self.plan(self.sliced_task("part"))))
            except Exception as error:
                errors.append(error)

        with patch.object(executor, "_command", side_effect=command), \
             patch.object(executor, "_execute", side_effect=execute), \
             patch.object(executor, "_allocate_workers", side_effect=allocate), \
             patch.object(workflows, "wait", side_effect=lambda futures, timeout, return_when:
                          original_wait(futures, timeout=.01, return_when=return_when)):
            thread = threading.Thread(target=run)
            thread.start()
            try:
                self.assertTrue(inspected_active_checkpoint.wait(3))
                # Give this admission scan time to reach the duplicate-start check.
                time.sleep(.03)
                self.assertEqual(calls, [1])
            finally:
                release_future.set()
                thread.join(3)
        self.assertFalse(thread.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(results[0]["state"], "complete")
        self.assertEqual(calls, [1, 2])

    def test_stop_after_checkpoint_resumes_only_the_next_slice(self):
        stop = threading.Event()
        executor = self.executor(stop_event=stop)
        original_logger = executor.logger

        def logger(event, **details):
            original_logger(event, **details)
            if event == "workflow_yielded":
                stop.set()

        executor.logger = logger
        task = self.sliced_task("part", outputs=["complete.json"])
        checkpoint = self.root / "checkpoint.json"

        def first_command(task, attempt):
            checkpoint.write_text(json.dumps(dict(cursor="saved-opaque-cursor", pages=5)))
            return self.result(75)

        with patch.object(executor, "_command", side_effect=first_command):
            stopped = executor.run(self.plan(task))
        self.assertEqual(stopped["state"], "stopped")
        self.assertEqual(stopped["tasks"][0]["state"], "interrupted")
        self.assertEqual(stopped["tasks"][0]["attempts"], 1)
        self.assertEqual(stopped["counts"]["failed"], 0)
        resumed = self.executor()

        def resumed_command(task, attempt):
            self.assertEqual(attempt, 2)
            self.assertEqual(json.loads(checkpoint.read_text()), dict(cursor="saved-opaque-cursor", pages=5))
            output = resumed._outputs(task)[0]
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text("{}")
            return self.result()

        with patch.object(resumed, "_command", side_effect=resumed_command):
            completed = resumed.run(self.plan(task))
        self.assertEqual(completed["state"], "complete")
        self.assertEqual(completed["tasks"][0]["attempts"], 2)

    def test_seed_only_phase_retains_unlisted_completed_task_receipts(self):
        executor = self.executor()
        plan = self.plan(self.task("already-complete"), self.task("partition-seed"))
        with patch.object(executor, "_command", return_value=self.result()):
            executor.run(plan)
        saved = (executor.control / "tasks/already-complete.json").read_bytes()
        with patch.object(executor, "_command", side_effect=AssertionError("Completed work repeated.")):
            executor.run(self.plan(plan["tasks"][1]))
            complete = executor.run(plan)
        self.assertEqual(complete["state"], "complete")
        self.assertEqual(saved, (executor.control / "tasks/already-complete.json").read_bytes())

    def test_failed_seed_exclusion_preserves_explicit_retries_for_other_tasks(self):
        plan = self.plan(self.task("seed"), self.task("other"))
        initial = self.executor()
        with patch.object(initial, "_command", return_value=self.result(1)):
            self.assertEqual(initial.run(plan)["state"], "partial")
        retried = self.executor(retry_failed=True, retry_failed_exclude=["seed"])
        commands = []

        def command(task, attempt):
            commands.append((task["id"], attempt))
            return self.result()

        with patch.object(retried, "_command", side_effect=command):
            summary = retried.run(plan)
        self.assertEqual(commands, [("other", 2)])
        self.assertEqual([(record["id"], record["state"]) for record in summary["tasks"]],
                         [("seed", "failed"), ("other", "succeeded")])

    def test_planning_holds_preserve_failed_and_interrupted_diagnostics(self):
        plan = self.plan(self.task("failed"), self.sliced_task("interrupted"))
        initial = self.executor()

        def command(task, attempt):
            if task["id"] == "failed":
                return self.result(1, "Original seed failure.")
            return dict(exit_code=130, seconds=0, interrupted=True,
                        message="Original interrupted seed diagnostic.")

        with patch.object(initial, "_command", side_effect=command):
            prior = initial.run(plan)
        held = self.executor(retry_failed=True, held_task_ids=["failed", "interrupted"])
        with patch.object(held, "_command", side_effect=AssertionError("A held planning task ran.")):
            summary = held.run(plan)
        self.assertEqual([(record["state"], record["message"], record["attempts"]) for record in summary["tasks"]],
                         [(record["state"], record["message"], record["attempts"]) for record in prior["tasks"]])

    def test_yield_code_is_opt_in_and_invalid_declarations_are_rejected(self):
        executor = self.executor()
        with patch.object(executor, "_command", return_value=self.result(75)):
            failed = executor.run(self.plan(self.task("ordinary")))
        self.assertEqual(failed["tasks"][0]["state"], "failed")
        invalid = [dict(yield_exit_code=0, resumable=True),
                   dict(yield_exit_code=124, resumable=True),
                   dict(yield_exit_code=True, resumable=True),
                   dict(yield_exit_code=75),
                   dict(yield_exit_code=75, resumable=True, retryable_exit_codes=[75]),
                   dict(dispatch_priority=-1), dict(dispatch_priority=True)]
        for declaration in invalid:
            with self.subTest(declaration=declaration), self.assertRaises(ValueError):
                workflows.validate_plan(self.plan(self.task("invalid", **declaration)))


if __name__ == "__main__":
    unittest.main()
