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

    @staticmethod
    def command_result(exit_code=0):
        return {"exit_code": exit_code, "seconds": 0, "interrupted": False,
                "message": "fixture failure" if exit_code else ""}

    def test_repair_runs_with_private_work_active_and_pending_siblings(self):
        private_started = threading.Event()
        release_private = threading.Event()
        private_finished = threading.Event()
        calls = []
        revised = []
        plan = self.plan(self.task("bad", "broken"), self.task("long", "long"),
                         self.task("queued", "broken"), self.task("dependent", "pass", dependencies=["bad"]))
        executor = self.executor(workers=2)

        def command(task, attempt):
            if task["id"] == "long":
                private_started.set()
                if not release_private.wait(3):
                    raise RuntimeError("Repair waited for the independent task.")
                private_finished.set()
            elif task["id"] == "bad" and attempt == 1:
                if not private_started.wait(3):
                    raise RuntimeError("Independent task did not start.")
                return self.command_result(8)
            elif task["id"] in {"bad", "queued"}:
                self.assertEqual(task["argv"][-1], "fixed")
            return self.command_result()

        def repair(failures, current_plan):
            calls.append([record["id"] for record in failures])
            self.assertTrue(private_started.is_set())
            self.assertFalse(private_finished.is_set())
            self.assertEqual(current_plan["execution_states"]["long"], "running")
            self.assertEqual(current_plan["execution_states"]["queued"], "pending")
            status = json.loads((executor.control / "status.json").read_text())
            self.assertEqual(status["counts"]["failed"], 1)
            for task in current_plan["tasks"]:
                if task["id"] in {"bad", "queued"}:
                    task["argv"][-1] = "fixed"
                    task["revision"] = "2"
            revised.append(current_plan)
            release_private.set()
            return current_plan

        executor.on_failure = repair
        with patch.object(executor, "_command", side_effect=command):
            result = executor.run(plan)
        self.assertEqual(result["state"], "complete")
        self.assertEqual(calls, [["bad"]])
        self.assertEqual({task["id"]: task["attempts"] for task in result["tasks"]},
                         {"bad": 2, "long": 1, "queued": 1, "dependent": 1})
        self.assertEqual(plan["tasks"][0]["argv"][-1], "broken")
        resumed_executor = self.executor()
        with patch.object(resumed_executor, "_command", side_effect=AssertionError("Completed work repeated.")):
            resumed = resumed_executor.run(revised[0])
        self.assertEqual(resumed["state"], "complete")
        self.assertEqual([task["attempts"] for task in resumed["tasks"]], [2, 1, 1, 1])

    def test_repair_excludes_checkout_jobs_and_worker_publication(self):
        writer_started = threading.Event()
        release_writer = threading.Event()
        writer_finished = threading.Event()
        failure_finished = threading.Event()
        repair_started = threading.Event()
        repair_active = threading.Event()
        private_ready_for_publication = threading.Event()
        private_published = threading.Event()
        deferred = []

        def logger(event, **details):
            self.events.append((event, details))
            if event == "workflow_finished" and details["task_id"] == "bad":
                failure_finished.set()

        def command(task, attempt):
            if task["id"] == "writer":
                writer_started.set()
                if not release_writer.wait(3):
                    raise RuntimeError("Writer was not released.")
                writer_finished.set()
            elif task["id"] == "bad" and attempt == 1:
                if not writer_started.wait(3):
                    raise RuntimeError("Writer did not start.")
                return self.command_result(8)
            elif task["id"] == "private":
                if not repair_started.wait(3):
                    raise RuntimeError("Repair did not start.")
            elif task["id"] == "next-writer":
                self.assertFalse(repair_active.is_set())
            return self.command_result()

        def publish(task, receipt):
            self.assertFalse(repair_active.is_set())
            if task["id"] == "private":
                private_published.set()

        def repair(failures, current_plan):
            self.assertTrue(writer_finished.is_set())
            repair_active.set()
            repair_started.set()
            self.assertTrue(private_ready_for_publication.wait(3))
            self.assertFalse(private_published.is_set())
            for task in current_plan["tasks"]:
                if task["id"] == "bad":
                    task["revision"] = "2"
            repair_active.clear()
            return current_plan

        def release_after_failure():
            observed_failure = failure_finished.wait(3)
            deferred.append(observed_failure and not repair_started.wait(.05))
            release_writer.set()

        executor = self.executor(logger=logger, on_success=publish, on_failure=repair)
        original_save = executor._save

        def save(identifier):
            original_save(identifier)
            if identifier == "private" and executor.records[identifier].get("publication_pending"):
                private_ready_for_publication.set()

        plan = self.plan(self.task("writer", "pass", writes_checkout=True), self.task("bad", "broken"),
                         self.task("private", "pass"), self.task("next-writer", "pass", writes_checkout=True, dependencies=["bad"]))
        controller = threading.Thread(target=release_after_failure)
        controller.start()
        try:
            with patch.object(executor, "_command", side_effect=command), patch.object(executor, "_save", side_effect=save):
                result = executor.run(plan)
        finally:
            release_writer.set()
            repair_active.clear()
            controller.join(timeout=4)
        self.assertEqual(result["state"], "complete")
        self.assertEqual(deferred, [True])
        self.assertTrue(private_published.is_set())
        self.assertFalse(any(task.get("publication_error") for task in result["tasks"]))

    def test_declined_invalid_and_exceptional_repairs_do_not_repeat(self):
        for outcome in ("none", "unchanged", "invalid", "exception"):
            with self.subTest(outcome=outcome):
                repair_seen = threading.Event()
                calls = []

                def command(task, attempt):
                    if task["id"] == "bad":
                        return self.command_result(8)
                    if task["id"] == "long" and not repair_seen.wait(3):
                        raise RuntimeError("Repair notification did not arrive.")
                    return self.command_result()

                def repair(failures, current_plan):
                    calls.append(failures)
                    repair_seen.set()
                    if outcome == "exception":
                        raise RuntimeError("repair unavailable")
                    if outcome == "invalid":
                        current_plan["tasks"][0]["writes_checkout"] = True
                    return None if outcome == "none" else current_plan

                plan = self.plan(self.task("bad", "broken"), self.task("long", "pass"), self.task("queued", "pass"))
                plan["id"] += "-" + outcome
                executor = self.executor(workers=2, on_failure=repair)
                with patch.object(executor, "_command", side_effect=command):
                    result = executor.run(plan)
                self.assertEqual(result["state"], "partial")
                self.assertEqual(len(calls), 1)
                self.assertEqual([task["state"] for task in result["tasks"]], ["failed", "succeeded", "succeeded"])
                self.assertEqual(result["tasks"][0]["attempts"], 1)
                self.assertEqual("repair_error" in result["tasks"][0], outcome in {"invalid", "exception"})

    def test_active_failure_receipt_is_frozen_until_completion_event(self):
        active_failure_visible = threading.Event()
        release_active_failure = threading.Event()
        calls = []
        executor = self.executor(workers=2)
        original_save = executor._save

        def save(identifier):
            original_save(identifier)
            if identifier == "still-active" and executor.records[identifier]["state"] == "failed":
                active_failure_visible.set()
                if not release_active_failure.wait(3):
                    raise RuntimeError("Active failure was not released.")

        def command(task, attempt):
            if task["id"] == "bad" and not active_failure_visible.wait(3):
                raise RuntimeError("Concurrent failure receipt did not appear.")
            return self.command_result(8)

        def repair(failures, current_plan):
            calls.append([task["id"] for task in failures])
            if len(calls) == 1:
                self.assertEqual(calls[0], ["bad"])
                self.assertEqual(current_plan["execution_states"]["still-active"], "running")
                for task in current_plan["tasks"]:
                    task["revision"] = "2"
                release_active_failure.set()
                return current_plan
            return None

        executor.on_failure = repair
        plan = self.plan(self.task("bad", "broken"), self.task("still-active", "broken"))
        try:
            with patch.object(executor, "_save", side_effect=save), patch.object(executor, "_command", side_effect=command):
                result = executor.run(plan)
        finally:
            release_active_failure.set()
        self.assertEqual(result["state"], "partial")
        self.assertEqual([task["attempts"] for task in result["tasks"]], [1, 1])
        self.assertIn("repair may change only", result["tasks"][0]["repair_error"])
        self.assertEqual(calls, [["bad"], ["bad", "still-active"]])

    def test_acknowledged_unsuccessful_repair_leaves_other_failure_eligible(self):
        plan = self.plan(self.task("a", "broken"), self.task("b", "broken"))
        first_executor = self.executor()
        with patch.object(first_executor, "_command", return_value=self.command_result(8)):
            first_executor.run(plan)
        calls = []

        def repair(failures, current_plan):
            self.assertNotIn("repair_handled_task_ids", current_plan)
            calls.append([record["id"] for record in failures])
            if len(calls) == 1:
                current_plan["repair_handled_task_ids"] = ["a"]
                return current_plan
            for task in current_plan["tasks"]:
                if task["id"] == "b":
                    task["revision"] = "2"
            current_plan["repair_handled_task_ids"] = ["b"]
            return current_plan

        executor = self.executor(on_failure=repair)
        with patch.object(executor, "_command", return_value=self.command_result()) as command:
            result = executor.run(plan)
        self.assertEqual(calls, [["a", "b"], ["a", "b"]])
        self.assertEqual([task["state"] for task in result["tasks"]], ["failed", "succeeded"])
        self.assertEqual([task["attempts"] for task in result["tasks"]], [1, 2])
        self.assertEqual([call.args[0]["id"] for call in command.call_args_list], ["b"])

    def test_acknowledged_existing_correction_leaves_other_failure_eligible(self):
        plan = self.plan(self.task("a", "broken"), self.task("b", "broken"))
        first_executor = self.executor()
        with patch.object(first_executor, "_command", return_value=self.command_result(8)):
            first_executor.run(plan)
        handled = []

        def repair(failures, current_plan):
            identifier = "a" if not handled else "b"
            handled.append(identifier)
            for task in current_plan["tasks"]:
                if task["id"] == identifier:
                    task["revision"] = "2"
            current_plan["repair_handled_task_ids"] = [identifier]
            return current_plan

        executor = self.executor(on_failure=repair)
        with patch.object(executor, "_command", return_value=self.command_result()):
            result = executor.run(plan)
        self.assertEqual(handled, ["a", "b"])
        self.assertEqual(result["state"], "complete")
        self.assertEqual([task["attempts"] for task in result["tasks"]], [2, 2])

    def test_invalid_failure_acknowledgements_are_consumed_without_retry(self):
        for index, acknowledgement in enumerate(([], ["unknown"], "bad")):
            with self.subTest(acknowledgement=acknowledgement):
                plan = self.plan(self.task("bad", "broken"))
                plan["id"] += "-ack-" + str(index)
                calls = []

                def repair(failures, current_plan):
                    calls.append(failures)
                    current_plan["repair_handled_task_ids"] = acknowledgement
                    return current_plan

                executor = self.executor(on_failure=repair)
                with patch.object(executor, "_command", return_value=self.command_result(8)):
                    result = executor.run(plan)
                self.assertEqual(len(calls), 1)
                self.assertEqual(result["tasks"][0]["state"], "failed")
                self.assertEqual(result["tasks"][0]["attempts"], 1)
                self.assertIn("repair_error", result["tasks"][0])

    def test_empty_acknowledgement_requires_and_accepts_queued_task_change(self):
        plan = self.plan(self.task("bad", "broken"))
        first_executor = self.executor()
        with patch.object(first_executor, "_command", return_value=self.command_result(8)):
            first_executor.run(plan)
        plan["tasks"].append(self.task("queued", "pass"))
        calls = []

        def repair(failures, current_plan):
            calls.append(failures)
            if len(calls) == 1:
                current_plan["tasks"][1]["revision"] = "2"
                current_plan["repair_handled_task_ids"] = []
            else:
                current_plan["repair_handled_task_ids"] = ["bad"]
            return current_plan

        executor = self.executor(on_failure=repair)
        with patch.object(executor, "_command", return_value=self.command_result()) as command:
            result = executor.run(plan)
        self.assertEqual(len(calls), 2)
        self.assertEqual([task["state"] for task in result["tasks"]], ["failed", "succeeded"])
        self.assertEqual([call.args[0]["id"] for call in command.call_args_list], ["queued"])

    def test_existing_failure_repairs_before_launch_and_preserves_successes(self):
        plan = self.plan(*(self.task(f"done-{index}", "pass") for index in range(98)), self.task("bad", "broken"))
        first_executor = self.executor()
        with patch.object(first_executor, "_command", side_effect=lambda task, attempt: self.command_result(8 if task["id"] == "bad" else 0)):
            first = first_executor.run(plan)
        self.assertEqual(first["counts"]["succeeded"], 98)
        plan["tasks"].append(self.task("new", "pass"))
        self.events.clear()
        calls = []

        def repair(failures, current_plan):
            calls.append([task["id"] for task in failures])
            self.assertFalse(any(event == "workflow_started" for event, details in self.events))
            self.assertEqual(current_plan["execution_states"]["new"], "pending")
            for task in current_plan["tasks"]:
                if task["id"] == "bad":
                    task["revision"] = "2"
            return current_plan

        executor = self.executor(on_failure=repair)
        executed = []

        def command(task, attempt):
            executed.append(task["id"])
            return self.command_result()

        with patch.object(executor, "_command", side_effect=command):
            result = executor.run(plan)
        self.assertEqual(result["state"], "complete")
        self.assertEqual(calls, [["bad"]])
        self.assertCountEqual(executed, ["bad", "new"])
        self.assertEqual([task["attempts"] for task in result["tasks"][:98]], [1] * 98)
        self.assertEqual([task["fingerprint"] for task in result["tasks"][:98]],
                         [task["fingerprint"] for task in first["tasks"][:98]])

    def test_repair_reopens_corrected_dependencies_and_preserves_interruption_hold(self):
        plan = self.plan(self.task("bad", "broken"), self.task("other-bad", "broken"),
                         self.task("dependent", "pass", dependencies=["bad"]),
                         self.task("still-blocked", "pass", dependencies=["bad", "other-bad"]), self.task("held", "pass"))
        first_executor = self.executor()
        with patch.object(first_executor, "_command", side_effect=lambda task, attempt: self.command_result(8 if "bad" in task["id"] else 0)):
            first = first_executor.run(plan)
        receipt = self.root / "state/workflows/fixture/tasks/held.json"
        held = json.loads(receipt.read_text())
        held["state"] = "running"
        receipt.write_text(json.dumps(held))
        calls = []

        def repair(failures, current_plan):
            calls.append([task["id"] for task in failures])
            self.assertEqual(current_plan["execution_states"]["held"], "interrupted")
            for task in current_plan["tasks"]:
                if task["id"] == "bad":
                    task["revision"] = "2"
            return current_plan

        executor = self.executor(on_failure=repair)
        executed = []

        def command(task, attempt):
            executed.append(task["id"])
            return self.command_result()

        with patch.object(executor, "_command", side_effect=command):
            result = executor.run(plan)
        self.assertEqual(calls, [["bad", "other-bad"]])
        self.assertEqual(executed, ["bad", "dependent"])
        records = {task["id"]: task for task in result["tasks"]}
        self.assertEqual(records["held"]["state"], "interrupted")
        self.assertEqual(records["held"]["attempts"], 1)
        self.assertEqual(records["other-bad"]["state"], "failed")
        self.assertEqual(records["other-bad"]["attempts"], 1)
        self.assertEqual(records["still-blocked"]["state"], "blocked")
        previous = {task["id"]: task for task in first["tasks"]}
        self.assertNotEqual(records["dependent"]["fingerprint"], previous["dependent"]["fingerprint"])
        self.assertNotEqual(records["still-blocked"]["fingerprint"], previous["still-blocked"]["fingerprint"])


if __name__ == "__main__":
    unittest.main()
