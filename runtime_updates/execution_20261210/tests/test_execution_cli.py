"""Offline CLI integration checks with local Git and deterministic fixture work."""
from contextlib import redirect_stdout
import fcntl
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import substancenet_run as cli


class FakePublication:
    instances = []

    def __init__(self, repository, state_directory, logger, deadline, stop_event, enabled=True, publish_every=10):
        self.enabled = enabled
        self.operations = []
        self.stop_event = stop_event
        self.__class__.instances.append(self)

    def synchronize(self):
        self.operations.append("synchronize")

    def checkpoint(self, paths, description, force=False):
        self.operations.append(("checkpoint", paths))
        return {"state": "published" if self.enabled else "local_only"}

    def push(self):
        self.operations.append("push")
        return {"state": "published" if self.enabled else "local_only"}


class ExecutionCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo, self.storage, self.state = self.root / "repo", self.root / "volume", self.root / "state"
        self.repo.mkdir()
        self.storage.mkdir()
        subprocess.run(["git", "init", "--quiet", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "remote", "add", "origin", "https://github.com/example/substancenet.git"], check=True)
        self.plan = {"version": 1, "id": "fixture", "tasks": [{
            "id": "write-output", "description": "Write a small fixture result", "cwd": "workspace",
            "argv": ["{python}", "-c", "from pathlib import Path; p=Path('result.txt'); p.write_text(p.read_text()+'again' if p.exists() else 'once')"],
            "outputs": ["result.txt"], "resumable": True,
        }], "gaps": []}
        self.recipe_module = types.SimpleNamespace(build_plan=lambda *args, **kwargs: self.plan)
        self.patches = [
            mock.patch.object(cli, "state_path", return_value=self.state),
            mock.patch.object(cli.os.path, "ismount", return_value=True),
            mock.patch.object(cli, "GitPublication", FakePublication),
            mock.patch.dict(sys.modules, {"substancenet_recipes": self.recipe_module}),
            mock.patch.dict(os.environ, {}, clear=True),
        ]
        for patch in self.patches:
            patch.start()
            self.addCleanup(patch.stop)
        FakePublication.instances.clear()

    def run_cli(self, *extra):
        with redirect_stdout(io.StringIO()) as output:
            code = cli.main(["--repo", str(self.repo), "--production-root", str(self.storage),
                             "--reserve-gb", "0.000001", *extra])
        return code, output.getvalue()

    def test_plan_only_calls_no_models_or_publication(self):
        with mock.patch("substancenet_execution_agent.DevelopmentWorker", side_effect=AssertionError("development was instantiated")):
            code, output = self.run_cli("--plan-only")
        self.assertEqual(code, 0)
        self.assertIn('"model_calls": 0', output)
        self.assertFalse((self.repo / "STATUS.md").exists())
        self.assertFalse((self.state / "spending.sqlite3").exists())
        self.assertEqual(FakePublication.instances[0].operations, [])

    def test_status_is_read_only_without_existing_runtime_state(self):
        code, output = self.run_cli("--status")
        self.assertEqual(code, 0)
        self.assertIn("No execution run has been recorded", output)
        self.assertFalse(self.state.exists())
        self.assertEqual(FakePublication.instances, [])

    def test_worker_arguments_support_automatic_default_and_manual_ceiling(self):
        automatic = cli.parser().parse_args(["--repo", str(self.repo)])
        self.assertEqual((automatic.workers, automatic.max_workers), ("auto", 8))
        manual = cli.parser().parse_args(["--repo", str(self.repo), "--workers", "6"])
        self.assertEqual(manual.workers, 6)
        for invalid in ("0", "17", "unlimited"):
            with self.subTest(value=invalid), self.assertRaises(cli.argparse.ArgumentTypeError):
                cli.worker_argument(invalid)

    def test_full_root_is_reported_before_git_synchronization(self):
        snapshot = {"filesystems": [
            {"roles": ["production"], "free_bytes": 100_000_000_000},
            {"roles": ["repository", "state"], "free_bytes": 2_000_000}],
            "memory_total_bytes": 16 * 1024**3, "memory_available_bytes": 12 * 1024**3,
            "effective_cpu_count": 4, "warnings": []}
        with mock.patch("substancenet_worker_capacity.probe_capacity", return_value=snapshot):
            code, output = self.run_cli("--no-development")
        self.assertEqual(code, 1)
        self.assertIn("repository/state disk", output)
        self.assertIn("1.00 GB required", output)
        self.assertEqual(FakePublication.instances[0].operations, [])
        self.assertEqual(list(self.storage.rglob("result.txt")), [])

    def test_worker_coordination_status_separates_known_and_unresolved_cost(self):
        message = cli.coordination_message({"state": "applied", "reviews": 2, "max_reviews": 12,
            "model_calls": 2, "cost_usd": .12, "unresolved_requests": 1,
            "message": "Three editions fit available capacity."})
        self.assertIn("reviews 2/12; calls 2; known cost $0.1200", message)
        self.assertIn("unresolved charges 1", message)
        self.assertIn("Three editions fit", message)

    def test_human_status_explains_idle_worker_slots_and_disk_requirement(self):
        value = {"state": "running", "summary": {
            "counts": {"running": 2, "pending": 4}, "tasks": [],
            "scheduler": {"running": 2, "workers": 4, "waiting_dependencies": 2,
                          "waiting_disk": 2, "disk_free_bytes": 30_000_000_000,
                          "disk_required_bytes": 41_000_000_000,
                          "reserved_bytes": 24_000_000_000, "safety_reserve_bytes": 5_000_000_000}}}
        with redirect_stdout(io.StringIO()) as output:
            cli.print_execution_status(value)
        text = output.getvalue()
        self.assertIn("Workers: 2/4 running", text)
        self.assertIn("2 waiting dependencies", text)
        self.assertIn("2 ready waiting disk", text)
        self.assertIn("41.00 GB required, 30.00 GB free", text)

    def test_legacy_lock_blocks_launch(self):
        self.state.mkdir()
        with (self.state / "supervisor.lock").open("a+b") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(SystemExit, "already running"):
                self.run_cli("--no-development")

    def test_deterministic_execution_and_resume_need_no_api_key(self):
        first, _ = self.run_cli("--no-development")
        second, _ = self.run_cli("--no-development")
        self.assertEqual((first, second), (0, 0))
        outputs = list(self.storage.rglob("result.txt"))
        self.assertEqual(len(outputs), 1)
        self.assertEqual(outputs[0].read_text(), "once")
        latest = json.loads((self.state / "execution/latest.json").read_text())
        self.assertEqual(latest["routine_model_calls"], 0)
        self.assertEqual(latest["summary"]["counts"]["succeeded"], 1)
        self.assertFalse((self.state / "spending.sqlite3").exists())

    def test_missing_model_key_does_not_stop_executable_work(self):
        self.plan["gaps"] = [{"kind": "implementation", "description": "Fixture missing adapter"}]
        code, _ = self.run_cli()
        self.assertEqual(code, 0)
        latest = json.loads((self.state / "execution/latest.json").read_text())
        self.assertEqual(latest["summary"]["counts"]["succeeded"], 1)
        self.assertTrue(all(result["state"] == "blocked" for result in latest["development"]))
        self.assertTrue(all(result["model_calls"] == 0 for result in latest["development"]))
        self.assertFalse((self.state / "spending.sqlite3").exists())

    def test_zero_model_budget_runs_existing_tasks(self):
        code, _ = self.run_cli("--budget-usd", "0")
        self.assertEqual(code, 0)
        self.assertEqual(len(list(self.storage.rglob("result.txt"))), 1)
        self.assertFalse((self.state / "spending.sqlite3").exists())

    def test_status_reports_observed_successful_publication(self):
        code, _ = self.run_cli("--no-development")
        self.assertEqual(code, 0)
        self.assertIn("Git publication: **published**", (self.repo / "STATUS.md").read_text())
        latest = json.loads((self.state / "execution/latest.json").read_text())
        self.assertEqual(latest["publication"]["state"], "published")

    def test_empty_queue_reports_no_executable_work(self):
        self.plan = {"version": 1, "id": "empty", "tasks": [], "gaps": [{"kind": "implementation", "description": "A missing adapter"}]}
        code, output = self.run_cli("--no-development")
        self.assertEqual(code, 1)
        self.assertIn("no_executable_work", output)
        self.assertIn("A missing adapter", (self.repo / "STATUS.md").read_text())

    def test_signal_handlers_and_lock_restore_after_stop(self):
        old = signal.getsignal(signal.SIGINT)

        class StopExecutor:
            def __init__(self, repository, state_directory, work_root, logger, deadline, stop_event, **kwargs):
                self.stop_event = stop_event

            def run(self, plan):
                signal.getsignal(signal.SIGINT)(signal.SIGINT, None)
                return {"state": "stopped", "counts": {"interrupted": 1}, "tasks": []}

        with mock.patch.object(cli, "WorkflowExecutor", StopExecutor):
            code, _ = self.run_cli("--no-development")
        self.assertEqual(code, 130)
        self.assertEqual(signal.getsignal(signal.SIGINT), old)
        with (self.state / "supervisor.lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_handoff_note_does_not_replace_class_implementation(self):
        path = self.repo / "execution/construction-handoff.json"
        path.parent.mkdir()
        path.write_text(json.dumps({"summary": "Construction will be implemented later"}))
        self.assertFalse(cli.construction_handoff_valid(self.repo))
        (self.repo / "dataset.py").write_text("class SubstanceNet:\n    def table(self):\n        return []\n")
        path.write_text(json.dumps({"implementation_paths": ["dataset.py"], "tests": ["test fixture passed"], "remaining_work": []}))
        self.assertTrue(cli.construction_handoff_valid(self.repo))

    def test_long_valid_plan_and_task_names_have_stable_namespaces(self):
        first = {"id": "a" * 100, "version": 1, "tasks": [{"id": "b" * 100, "argv": ["true"]},
                  {"id": "c" * 100, "argv": ["true"], "dependencies": ["b" * 100]}]}
        combined = cli.combine_plans([first], "fixture")
        self.assertTrue(all(len(task["id"]) <= 120 for task in combined["tasks"]))
        self.assertEqual(combined["tasks"][1]["dependencies"], [combined["tasks"][0]["id"]])
        self.assertEqual(combined, cli.combine_plans([first], "fixture"))

    def test_live_status_uses_current_receipts_and_has_short_human_output(self):
        control = self.state / "execution"
        control.mkdir(parents=True)
        started = time.time()-2
        (control / "active.json").write_text(json.dumps({"run_id": "live-run", "started_epoch": started,
            "started_utc": "2026-12-10T12:00:00+00:00", "plan_id": "fixture-plan", "phase": "execution", "log_path": "live.log"}))
        (control / "latest.json").write_text(json.dumps({"run_id": "old-run", "summary": {"state": "stopped"}}))
        workflow = self.state / "workflows/fixture-plan/status.json"
        workflow.parent.mkdir(parents=True)
        workflow.write_text(json.dumps({"state": "running", "counts": {"running": 3, "succeeded": 400},
            "tasks": [{"id": f"job-{i}", "state": "running", "description": f"Download batch {i}", "message": "working"} for i in range(100)]}))
        (control / "activity.json").write_text(json.dumps({"event": "workflow_started", "description": "Downloading LEHD files"}))
        with (self.state / "supervisor.lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            code, output = self.run_cli("--status")
        self.assertEqual(code, 0)
        self.assertIn("live-run", output)
        self.assertIn("running (execution)", output)
        self.assertIn("Downloading LEHD files", output)
        self.assertIn("succeeded: 400", output)
        self.assertNotIn("old-run", output)
        self.assertLessEqual(len(output.splitlines()), 15)

    def test_failed_status_retains_terminal_diagnostic_exit_code_and_task_log(self):
        control = self.state / "execution"
        control.mkdir(parents=True)
        secret = "fixture-release-secret-0123456789"
        terminal_error = "Source task failed: RuntimeError: nonzero starter asset upload failed; token=" + secret
        message = ("Release upload progress: existing asset checked\n" * 60 + terminal_error + "\n\n")[-2000:]
        latest = {"run_id": "failed-run", "summary": {"state": "partial", "counts": {"failed": 1, "interrupted": 1},
            "tasks": [
                {"id": "release", "description": "Prepare Release assets " * 30, "state": "failed",
                 "message": message, "exit_code": 7, "log_file": "/runtime/logs/release-attempt-1.log"},
                {"id": "stopped", "state": "interrupted", "message": "Earlier output\nRun stopped; partial output preserved.\n \n",
                 "exit_code": -15, "log_file": "/runtime/logs/stopped-attempt-1.log"},
            ]}}
        (control / "latest.json").write_text(json.dumps(latest))
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": secret}):
            code, output = self.run_cli("--status")
        self.assertEqual(code, 0)
        self.assertIn(terminal_error.replace(secret, "[REDACTED]"), output)
        self.assertIn("exit code: 7; log: /runtime/logs/release-attempt-1.log", output)
        self.assertIn("Run stopped; partial output preserved.; exit code: -15; log: /runtime/logs/stopped-attempt-1.log", output)
        self.assertNotIn("Release upload progress", output)
        self.assertNotIn(secret, output)
        self.assertLessEqual(len(output.splitlines()), 10)
        self.assertEqual(json.loads((control / "latest.json").read_text()), latest)

    def test_json_status_keeps_full_receipts_and_existing_redaction(self):
        secret = "fixture-release-secret-0123456789"
        value = {"summary": {"tasks": [{"id": "release", "state": "failed", "exit_code": 7,
            "message": "Release upload progress\n" * 80 + "RuntimeError: " + secret,
            "log_file": "/runtime/logs/release-attempt-1.log"}]}, "other_field": {"retained": True}}
        before = json.dumps(value)
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": secret}), redirect_stdout(io.StringIO()) as output:
            cli.print_execution_status(value, json_console=True)
            expected = cli.redact(json.dumps(value, indent=2)) + "\n"
        self.assertEqual(output.getvalue(), expected)
        self.assertEqual(json.dumps(value), before)
        self.assertEqual(json.loads(output.getvalue())["summary"]["tasks"][0]["message"].count("Release upload progress"), 80)
        self.assertNotIn(secret, output.getvalue())

    def test_failure_details_handle_plain_blank_and_long_diagnostics(self):
        for state in ("failed", "interrupted"):
            with self.subTest(state=state):
                self.assertEqual(cli.task_status_detail({"state": state, "message": "Expected output is missing: result.json"}),
                                 "Expected output is missing: result.json")
                for message in ("", " \n\t", None):
                    with self.subTest(message=message):
                        detail = cli.task_status_detail({"state": state, "message": message, "exit_code": 0})
                        self.assertEqual(detail, "No diagnostic recorded.; exit code: 0")
                detail = cli.task_status_detail({"state": state,
                    "message": "RuntimeError: " + "large response body " * 100 + "; missing Release starter asset"})
                self.assertTrue(detail.startswith("RuntimeError: "))
                self.assertTrue(detail.endswith("; missing Release starter asset"))
                self.assertLessEqual(len(detail), 400)
        self.assertEqual(cli.task_status_detail({"state": "blocked", "message": "A prerequisite\ndid not succeed."}),
                         "A prerequisite did not succeed.")

    def test_public_status_uses_terminal_diagnostic_without_changing_receipts(self):
        secret = "fixture-release-secret-0123456789"
        terminal_error = "Source task failed: RuntimeError: starter asset upload failed; token=" + secret
        summary = {"state": "partial", "counts": {"failed": 1}, "tasks": [{"id": "release", "state": "failed",
            "message": ("Release upload progress\n" * 100 + terminal_error)[-2000:],
            "exit_code": 7, "log_file": "/runtime/logs/release-attempt-1.log"}]}
        before = json.dumps(summary)
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": secret}):
            cli.write_public_status(self.repo, summary, {}, [], [], "local_only")
        output = (self.repo / "STATUS.md").read_text()
        self.assertIn(terminal_error.replace(secret, "[REDACTED]"), output)
        self.assertIn("exit code: 7; log: /runtime/logs/release-attempt-1.log", output)
        self.assertNotIn("Release upload progress", output)
        self.assertNotIn(secret, output)
        self.assertEqual(json.dumps(summary), before)

    def test_workflow_markdown_keeps_terminal_diagnostic_and_full_json_tail(self):
        terminal_error = "Source task failed: RuntimeError: nonzero starter asset upload failed"
        code = "print('Release upload progress\\n' * 100); print(" + repr(terminal_error) + "); raise SystemExit(7)"
        plan = {"version": 1, "id": "failure-status", "tasks": [{"id": "release", "argv": [sys.executable, "-c", code]}]}
        executor = cli.WorkflowExecutor(self.repo, self.state, self.storage, reserve_bytes=0)
        with mock.patch.dict(sys.modules, {"openai": None}):
            summary = executor.run(plan)
        output = Path(summary["status_markdown"]).read_text()
        self.assertIn(terminal_error, output)
        self.assertIn("exit code: 7; log: " + summary["tasks"][0]["log_file"], output)
        self.assertNotIn("Release upload progress", output)
        receipt = json.loads(Path(summary["status_json"]).read_text())["tasks"][0]
        self.assertEqual(len(receipt["message"]), 2000)
        self.assertIn("Release upload progress", receipt["message"])
        self.assertTrue(receipt["message"].endswith(terminal_error))
        self.assertEqual(summary["model_calls"], 0)

    def test_markdown_status_prioritizes_failures_before_large_pending_queue(self):
        terminal_error = "Source task failed: RuntimeError: LEHD starter asset upload failed"
        records = [{"id": f"pending-{number:02d}", "description": "Pending fixture", "state": "pending", "message": "Waiting."}
                   for number in range(45)]
        for state, suffix in (("interrupted", "first"), ("blocked", "first"), ("failed", "first"), ("running", "first"),
                              ("failed", "second"), ("blocked", "second"), ("interrupted", "second"), ("running", "second")):
            records.append({"id": state + "-" + suffix, "description": "Fixture task", "state": state,
                            "message": "Release upload progress\n" + terminal_error if state == "failed" else "Fixture status."})
        executor = cli.WorkflowExecutor(self.repo, self.state, self.storage, reserve_bytes=0)
        executor.plan_id = "failure-priority"
        executor.control = self.state / "workflows" / executor.plan_id
        executor.records = {record["id"]: record for record in records}
        summary = executor._report()
        cli.write_public_status(self.repo, summary, {}, [], [], "local_only")
        expected_order = [state + "-" + suffix for state in ("failed", "blocked", "interrupted", "running")
                          for suffix in ("first", "second")] + ["pending-00", "pending-01"]
        for path in (self.repo / "STATUS.md", Path(summary["status_markdown"])):
            with self.subTest(path=path.name):
                output = path.read_text()
                self.assertIn(terminal_error, output)
                positions = [output.index(identifier) for identifier in expected_order]
                self.assertEqual(positions, sorted(positions))
                self.assertIn("additional tasks", output)
        receipt_records = json.loads(Path(summary["status_json"]).read_text())["tasks"]
        self.assertEqual([record["id"] for record in receipt_records], [record["id"] for record in records])

    def commit_fixture(self, *names):
        for key, value in (("user.name", "Offline Test"), ("user.email", "offline@example.invalid")):
            subprocess.run(["git", "-C", str(self.repo), "config", key, value], check=True)
        subprocess.run(["git", "-C", str(self.repo), "add", "--", *names], check=True)
        subprocess.run(["git", "-C", str(self.repo), "commit", "--quiet", "-m", "fixture"], check=True)

    def test_uncommitted_automatic_plan_is_held_but_explicit_plan_is_allowed(self):
        path = self.repo / "execution/plans/new.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"version": 1, "id": "new", "tasks": [{"id": "work", "argv": ["true"]}]}))
        arguments = types.SimpleNamespace(snapshot="fixture", plan=[])
        plan = cli.load_plans(arguments, self.repo, self.storage)
        self.assertEqual(len(plan["tasks"]), 1)
        self.assertTrue(any(gap.get("id") == "unready-plan-new" for gap in plan["gaps"]))
        arguments.plan = [path]
        self.assertEqual(len(cli.load_plans(arguments, self.repo, self.storage)["tasks"]), 2)
        arguments.plan = []
        self.commit_fixture("execution/plans/new.json")
        self.assertEqual(len(cli.load_plans(arguments, self.repo, self.storage)["tasks"]), 2)
        path.write_text(path.read_text().replace('"true"', '"false"'))
        self.assertEqual(len(cli.load_plans(arguments, self.repo, self.storage)["tasks"]), 1)

    def test_committed_command_override_preserves_task_identity_and_outputs(self):
        path = self.repo / "execution/task_overrides.json"
        path.parent.mkdir(parents=True)
        document = {"version": 1, "tasks": {"fixture--write-output": {"argv": ["true"], "revision": "repair-1"}}}
        path.write_text(json.dumps(document))
        arguments = types.SimpleNamespace(snapshot="fixture", plan=[])
        before = cli.load_plans(arguments, self.repo, self.storage)
        self.assertNotEqual(before["tasks"][0]["argv"], ["true"])
        self.commit_fixture("execution/task_overrides.json")
        after = cli.load_plans(arguments, self.repo, self.storage)
        self.assertEqual(after["tasks"][0]["argv"], ["true"])
        self.assertEqual(after["tasks"][0]["id"], before["tasks"][0]["id"])
        self.assertEqual(after["tasks"][0]["outputs"], before["tasks"][0]["outputs"])
        invalid = {"version": 1, "tasks": {"fixture--write-output": {"revision": "bad", "writes_checkout": True}}}
        with self.assertRaisesRegex(ValueError, "only argv"):
            cli.apply_task_overrides(before, invalid)

    def test_reclamation_requires_committed_integration_and_confirmed_push(self):
        candidate = self.storage / "candidate"
        self.plan = {"version": 1, "id": "fixture", "tasks": [{"id": "integrate", "description": "Register fixture",
            "argv": ["true", "--candidate", str(candidate)], "writes_checkout": True, "cwd": "repo"}],
            "gaps": [], "publication_paths": {"integrate": ["snapshots/fixture/row_46"]}}

        class CallbackExecutor:
            def __init__(self, *args, on_success=None, **kwargs):
                self.callback = on_success

            def run(self, plan):
                task = plan["tasks"][0]
                self.callback(task, {"state": "succeeded"})
                return {"state": "complete", "counts": {"succeeded": 1},
                        "tasks": [{"id": task["id"], "state": "succeeded"}]}

        for checkpoint_state, final_state, commit, expected in (
            ("queued", "published", "fixture-commit", 1),
            ("published", "published", "fixture-commit", 1),
            ("queued", "pending", "fixture-commit", 0),
            ("pending", "pending", "fixture-commit", 0),
            ("local_only", "local_only", "fixture-commit", 0),
            ("private", "published", None, 0),
            ("published", "published", None, 0),
        ):
            with self.subTest(checkpoint=checkpoint_state, final=final_state, commit=commit):
                class ScenarioPublisher(FakePublication):
                    def checkpoint(self, paths, description, force=False):
                        return {"state": checkpoint_state, "commit": commit}

                    def push(self):
                        return {"state": final_state, "commit": commit}

                reclaim = mock.Mock()
                with mock.patch.object(cli, "WorkflowExecutor", CallbackExecutor), mock.patch.object(cli, "GitPublication", ScenarioPublisher), mock.patch.dict(sys.modules, {"adapters.source_pipeline": types.SimpleNamespace(reclaim_package=reclaim)}):
                    code, _ = self.run_cli("--no-development")
                self.assertEqual(code, 0)
                self.assertEqual(reclaim.call_count, expected)


if __name__ == "__main__":
    unittest.main()
