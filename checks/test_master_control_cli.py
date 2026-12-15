"""Exercise owner commands without the installed runtime or model/network calls."""
from contextlib import redirect_stderr, redirect_stdout
import fcntl
from io import StringIO
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import substancenet_master_control as control
from substancenet_master_controls import read_local_controls


class MasterControlCommandTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repository = self.root / "repository"
        self.repository.mkdir()
        self.state = self.root / "private-state"
        self.runtime = self.root / "runtime"
        self.runtime.mkdir()
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("config", "user.name", "Owner interface check")
        self.git("config", "user.email", "check@example.invalid")
        self.defaults = {"version": 1, "budget_epoch": "parquet-master-v1", "action": "run",
                         "budget_usd": 30, "project_budget_usd": 200, "max_workers": 8}
        (self.repository / "master_controls.json").write_text(json.dumps(self.defaults))
        (self.repository / "OVERRIDES.md").write_text(
            "# User Overrides\n\n## Supervisor Settings\n\n| Setting | Value |\n|---|---|\n"
            "| Action | run |\n| Run budget USD | 30 |\n| Project budget USD | 200 |\n"
            "| Max workers | 8 |\n\n## Instructions\n\nPreserve existing spending.\n")
        self.git("add", "--", "master_controls.json", "OVERRIDES.md")
        self.git("commit", "--quiet", "-m", "Owner fixture")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.resolve_state = patch.object(control, "repository_state_directory", return_value=self.state)
        self.resolve_state.start()
        self.addCleanup(self.resolve_state.stop)
        self.executed = patch.object(control.os, "execv")
        self.execute = self.executed.start()
        self.addCleanup(self.executed.stop)

    def git(self, *arguments):
        return subprocess.run(["git", "-C", str(self.repository), *arguments], capture_output=True,
                              text=True, check=True).stdout.strip()

    def invoke(self, *arguments):
        output, error = StringIO(), StringIO()
        with redirect_stdout(output), redirect_stderr(error):
            result = control.main(["--repo", str(self.repository), "--runtime", str(self.runtime), *arguments])
        return result, output.getvalue(), error.getvalue()

    def receipt(self, **changes):
        document = {"task_mode": "parquet-master", "budget_epoch": "parquet-master-v1",
                    "run_id": "20261214T230036Z-parquet-master-125380b1", "state": "blocked_budget",
                    "version": "2026-12-15-parquet-master-6", "owner_control_interface_version": 1,
                    "snapshot": "exact-snapshot", "input_revision": "6" * 40,
                    "task_key": "exact-task", "work_directory": str(self.root / "bulk" / "parquet-master" / "exact-task"),
                    "updated_utc": "2026-12-15T15:36:18+00:00", "settings": dict(self.defaults),
                    "spending": {"run_usd": 29.3381814, "project_usd": 29.3381814}}
        document.update(changes)
        directory = self.state / "parquet-master"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "latest.json").write_text(json.dumps(document))
        return document

    def held_master(self, *, phase="parquet_master"):
        self.state.mkdir(parents=True, exist_ok=True)
        handle = (self.state / "supervisor.lock").open("a+b")
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.addCleanup(handle.close)
        execution = self.state / "execution"
        execution.mkdir(exist_ok=True)
        (execution / "active.json").write_text(json.dumps({"phase": phase, "pid": 12345,
                                                           "run_id": "saved-run"}))
        return handle

    def test_status_before_first_run_creates_no_state_and_never_launches(self):
        result, output, error = self.invoke("status", "--json")
        self.assertEqual(result, 0, error)
        record = json.loads(output)
        self.assertEqual(record["state"], "not_started")
        self.assertFalse(record["process"]["lock_held"])
        self.assertFalse(self.state.exists())
        self.execute.assert_not_called()

    def test_status_reads_actual_ledger_without_changing_it_or_checkpoint(self):
        self.receipt()
        directory = self.state / "parquet-master" / "accounting" / "parquet-master-v1"
        directory.mkdir(parents=True)
        database_path = directory / "spending.sqlite3"
        with sqlite3.connect(database_path) as database:
            database.execute("CREATE TABLE requests(run_id TEXT, charge_usd REAL, state TEXT, reservation_usd REAL)")
            database.executemany("INSERT INTO requests VALUES(?,?,?,?)", [
                ("20261214T230036Z-parquet-master-125380b1", 12, "settled", 0),
                ("20261214T230036Z-parquet-master-125380b1", 0, "pending", 1),
                ("other-run", 4, "settled", 0)])
        before = {path.relative_to(self.state): path.read_bytes() for path in self.state.rglob("*") if path.is_file()}
        result, output, error = self.invoke("status", "--json")
        self.assertEqual(result, 0, error)
        record = json.loads(output)
        self.assertEqual(record["spending"]["run_usd"], 12)
        self.assertEqual(record["spending"]["project_usd"], 16)
        self.assertEqual(record["spending"]["remaining_usd"], 17)
        self.assertEqual(record["updated_utc"], "2026-12-15T15:36:18+00:00")
        self.assertEqual(before, {path.relative_to(self.state): path.read_bytes()
                                 for path in self.state.rglob("*") if path.is_file()})
        self.execute.assert_not_called()

    def test_budget_update_changes_only_private_master_controls(self):
        original = self.receipt()
        old_controls = self.state / "census"
        old_controls.mkdir()
        (old_controls / "owner-controls.json").write_text(json.dumps({"settings": {"budget_usd": 900}}))
        ledger = self.state / "retained-ledger"
        ledger.write_bytes(b"charged requests and unsettled reservations\n")
        head = self.git("rev-parse", "HEAD")
        result, output, error = self.invoke("budget", "--run", "60", "--project", "250")
        self.assertEqual(result, 0, error)
        self.assertIn("total caps", output)
        self.assertIn("No process was started", output)
        self.assertEqual(read_local_controls(self.state)["settings"], {"budget_usd": 60, "project_budget_usd": 250})
        self.assertEqual(json.loads((self.state / "parquet-master" / "latest.json").read_text()), original)
        self.assertEqual(ledger.read_bytes(), b"charged requests and unsettled reservations\n")
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.execute.assert_not_called()

    def test_requested_and_applied_controls_are_distinct(self):
        self.receipt()
        self.invoke("budget", "--run", "60")
        result, output, error = self.invoke("status", "--json")
        self.assertEqual(result, 0, error)
        pending = json.loads(output)
        self.assertEqual(pending["owner_control_application"], "pending")
        resolved = pending["requested_owner_controls"]
        self.receipt(master_owner_controls={**resolved, "applied_utc": "2026-12-15T17:00:00+00:00"},
                     settings=resolved["controls"])
        self.assertEqual(json.loads(self.invoke("status", "--json")[1])["owner_control_application"], "applied")

    def test_loaded_owner_request_still_shows_a_lower_effective_launch_cap(self):
        self.invoke("budget", "--run", "30")
        requested = control.requested_controls(self.repository, self.state)
        effective = {**requested["controls"], "budget_usd": 20, "requested_workers": 6}
        self.receipt(master_owner_controls={**requested, "effective_settings": effective}, settings=effective)
        result, output, error = self.invoke("controls")
        self.assertEqual(result, 0, error)
        self.assertIn("Owner controls: applied", output)
        self.assertIn("Run budget USD: 30 (local command; effective this run 20)", output)
        self.assertIn("Requested workers: automatic (repository default; effective this run 6)", output)

    def test_pause_is_a_request_and_reports_old_runtime_requirement(self):
        self.receipt(version="2026-12-15-parquet-master-5", owner_control_interface_version=0)
        self.held_master()
        result, output, error = self.invoke("pause")
        self.assertEqual(result, 0, error)
        self.assertIn("Pause requested", output)
        self.assertIn("not loaded the command interface", output)
        self.assertIn("pending", output)
        self.assertEqual(read_local_controls(self.state)["settings"]["action"], "pause")
        self.assertFalse((self.state / "parquet-master" / "stop.json").exists())
        self.execute.assert_not_called()

    def test_stop_works_without_usable_remote_controls_and_retains_receipts(self):
        receipt = self.receipt()
        with patch.object(control, "configuration_sources", side_effect=AssertionError("Stop must not need GitHub controls")):
            result, output, error = self.invoke("stop")
        self.assertEqual(result, 0, error)
        self.assertIn("Stop requested", output)
        self.assertTrue((self.state / "parquet-master" / "stop.json").is_file())
        self.assertEqual(read_local_controls(self.state)["settings"]["action"], "stop")
        self.assertEqual(json.loads((self.state / "parquet-master" / "latest.json").read_text()), receipt)
        self.execute.assert_not_called()

    def test_resume_during_orderly_shutdown_preserves_stop_and_does_not_launch(self):
        self.receipt()
        self.held_master()
        self.invoke("stop")
        previous = read_local_controls(self.state)
        result, output, error = self.invoke("resume")
        self.assertEqual(result, 2)
        self.assertIn("still stopping", error)
        self.assertEqual(read_local_controls(self.state), previous)
        self.assertTrue((self.state / "parquet-master" / "stop.json").is_file())
        self.execute.assert_not_called()

    def test_resume_active_paused_master_changes_action_without_starting_duplicate(self):
        self.receipt(state="paused_by_owner")
        self.held_master()
        self.invoke("pause")
        result, output, error = self.invoke("resume")
        self.assertEqual(result, 0, error)
        self.assertIn("Resume requested", output)
        self.assertEqual(read_local_controls(self.state)["settings"]["action"], "run")
        self.execute.assert_not_called()

    def test_stopped_resume_carries_exact_task_without_allocating_another_run(self):
        receipt = self.receipt()
        self.invoke("budget", "--run", "60")
        result, output, error = self.invoke("resume", "--minutes", "90")
        self.assertEqual(result, 0, error)
        command = self.execute.call_args.args[1]
        self.assertEqual(command[1], str(self.repository / "substancenet_master.py"))
        self.assertEqual(command[command.index("--snapshot") + 1], receipt["snapshot"])
        self.assertEqual(command[command.index("--input-revision") + 1], receipt["input_revision"])
        self.assertEqual(command[command.index("--production-root") + 1], str(self.root / "bulk"))
        self.assertEqual(command[command.index("--minutes") + 1], "90.0")
        self.assertNotIn("--new-run", command)
        self.assertNotIn("--budget-usd", command)
        self.assertEqual(json.loads((self.state / "parquet-master" / "latest.json").read_text())["run_id"], receipt["run_id"])

    def test_only_explicit_new_run_is_forwarded(self):
        self.receipt()
        result, output, error = self.invoke("start", "--new-run")
        self.assertEqual(result, 0, error)
        self.assertIn("--new-run", self.execute.call_args.args[1])
        self.assertIn("cumulative master spending is retained", output)

    def test_resume_without_saved_run_does_not_create_one(self):
        result, output, error = self.invoke("resume")
        self.assertEqual(result, 2)
        self.assertIn("No saved master run", error)
        self.assertFalse(self.state.exists())
        self.execute.assert_not_called()

    def test_other_workflow_lock_prevents_launch_and_control_mutation(self):
        self.held_master(phase="census")
        result, output, error = self.invoke("start", "--new-run")
        self.assertEqual(result, 2)
        self.assertIn("shared lock", error)
        self.assertEqual(read_local_controls(self.state)["settings"], {})
        self.execute.assert_not_called()

    def test_workers_cannot_exceed_ceiling_without_explicit_ceiling_update(self):
        result, output, error = self.invoke("workers", "12")
        self.assertEqual(result, 2)
        self.assertIn("exceeds max_workers", error)
        self.assertEqual(read_local_controls(self.state)["settings"], {})
        result, output, error = self.invoke("workers", "12", "--max", "12")
        self.assertEqual(result, 0, error)
        self.assertEqual(read_local_controls(self.state)["settings"], {"requested_workers": 12, "max_workers": 12})

    def test_use_github_clears_only_local_master_fields(self):
        self.invoke("budget", "--run", "60")
        legacy = self.state / "census"
        legacy.mkdir()
        evidence = legacy / "questions.json"
        evidence.write_text('{"questions":{"Q-054":"Retained answer"}}')
        result, output, error = self.invoke("controls", "--use-github")
        self.assertEqual(result, 0, error)
        self.assertEqual(read_local_controls(self.state)["settings"], {})
        self.assertIn("Current GitHub controls", output)
        self.assertEqual(evidence.read_text(), '{"questions":{"Q-054":"Retained answer"}}')
        self.execute.assert_not_called()

    def test_reporting_changes_are_plain_commands_and_do_not_start_work(self):
        result, output, error = self.invoke("reporting", "--shell-seconds", "10", "--github-seconds", "120")
        self.assertEqual(result, 0, error)
        self.assertEqual(read_local_controls(self.state)["settings"], {"shell_seconds": 10, "github_seconds": 120})
        self.execute.assert_not_called()

    def test_update_defaults_to_install_only(self):
        result, output, error = self.invoke("update")
        self.assertEqual(result, 0, error)
        command = self.execute.call_args.args[1]
        self.assertEqual(command[1], str(self.repository / "substancenet_master_resume_parallel.py"))
        self.assertIn("--update-only", command)
        self.assertNotIn("--new-run", command)
        self.assertFalse(self.state.exists())

    def test_update_and_resume_loads_new_cli_only_after_successful_install(self):
        with patch.object(control.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
            result, output, error = self.invoke("update", "--resume")
        self.assertEqual(result, 0, error)
        installed = run.call_args.args[0]
        self.assertIn("--update-only", installed)
        command = self.execute.call_args.args[1]
        self.assertEqual(command[1], str(self.repository / "substancenet_master_control.py"))
        self.assertEqual(command[-1], "resume")
        self.assertNotIn("--new-run", command)
        self.execute.reset_mock()
        with patch.object(control.subprocess, "run", return_value=SimpleNamespace(returncode=2)):
            result, output, error = self.invoke("update", "--resume")
        self.assertEqual(result, 2)
        self.execute.assert_not_called()

    def test_instructions_and_answers_reuse_existing_owner_storage(self):
        legacy = SimpleNamespace(update_local_controls=Mock())
        with patch.object(control.importlib, "import_module", return_value=legacy):
            result, output, error = self.invoke("instruct", "Prioritize the retained repair results.")
        self.assertEqual(result, 0, error)
        legacy.update_local_controls.assert_called_once_with(self.state, instructions="Prioritize the retained repair results.")
        legacy.update_local_controls.reset_mock()
        with patch.object(control.importlib, "import_module", return_value=legacy):
            result, output, error = self.invoke("answer", "Q-054", "Use the recorded source values.")
        self.assertEqual(result, 0, error)
        legacy.update_local_controls.assert_called_once_with(self.state, answer=("Q-054", "Use the recorded source values."))
        self.execute.assert_not_called()

    def test_watch_repeats_read_only_status_until_interrupted(self):
        with patch.object(control.time, "sleep", side_effect=[None, KeyboardInterrupt]) as sleep:
            result, output, error = self.invoke("status", "--watch", "5")
        self.assertEqual(result, 130)
        self.assertEqual(output.count("MASTER not started"), 2)
        self.assertEqual(sleep.call_count, 2)
        self.assertFalse(self.state.exists())


if __name__ == "__main__":
    unittest.main()
