"""Orderly runtime activation preserves the existing run and accounting."""
from pathlib import Path
import signal
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_master as master


class RuntimeRestartTests(unittest.TestCase):
    def runner(self):
        runner = master.MasterTaskRunner.__new__(master.MasterTaskRunner)
        runner.run_id = "existing-master-run"
        runner.data = {"run_id": runner.run_id, "publication": {"state": "local_only"},
                       "spending": {"run_usd": 14, "project_usd": 14}, "budget_epoch": "parquet-master-v1"}
        runner.runtime = SimpleNamespace(controls=SimpleNamespace(safe_text=lambda value: value))
        runner.current_command = None
        runner.runtime_restart_requested = False
        runner.runtime_correction_publication = None
        runner.exit_requested = False
        runner.save = Mock()
        return runner

    def test_restart_requires_published_work_and_no_active_deterministic_command(self):
        runner = self.runner()
        with self.assertRaisesRegex(ValueError, "Publish"):
            runner.restart_runtime("Activate the published tool repair")
        self.assertFalse(runner.runtime_restart_requested)
        runner.data["publication"] = {"state": "published", "commit": "a" * 40}
        runner.data["runtime_correction_publication"] = {
            "state": "published", "commit": "c" * 40, "paths": ["substancenet_master.py"]}
        with self.assertRaises(ValueError):
            runner.restart_runtime("A progress report was published, but no runtime correction")
        self.assertFalse(runner.runtime_restart_requested)
        runner.runtime_correction_publication = {
            "state": "published", "commit": "b" * 40, "paths": ["substancenet_master.py"]}
        runner.current_command = object()
        with self.assertRaisesRegex(ValueError, "current deterministic command"):
            runner.restart_runtime("Activate the published tool repair")
        self.assertFalse(runner.runtime_restart_requested)
        self.assertFalse(runner.exit_requested)
        runner.save.assert_not_called()

    def test_restart_request_keeps_run_spending_and_journal_state(self):
        runner = self.runner()
        runner.data["publication"] = {"state": "published", "commit": "a" * 40}
        runner.runtime_correction_publication = {
            "state": "published", "commit": "b" * 40, "paths": ["substancenet_master_repairs.py"]}
        spending = dict(runner.data["spending"])
        result = runner.restart_runtime("Published reader-inspection tool support")
        self.assertTrue(runner.runtime_restart_requested)
        self.assertTrue(runner.exit_requested)
        self.assertEqual(result["run_id"], "existing-master-run")
        self.assertEqual(runner.data["spending"], spending)
        self.assertEqual(runner.data["budget_epoch"], "parquet-master-v1")
        runner.save.assert_called_once_with()

    def test_only_successfully_published_runtime_paths_authorize_this_process_to_restart(self):
        runner = self.runner()
        runner.repository = Path(__file__).resolve().parents[1]
        with patch.object(master.existing_runner.TaskRunner, "publish_files", autospec=True) as publish:
            publish.return_value = {"state": "published", "commit": "a" * 40}
            runner.publish_files(["MASTER_PROGRESS.md", "STATUS.md"], "Report progress")
            self.assertIsNone(runner.runtime_correction_publication)
            publish.return_value = {"state": "local_only", "commit": "b" * 40}
            runner.publish_files(["substancenet_master_repairs.py"], "Repair runtime")
            self.assertIsNone(runner.runtime_correction_publication)
            publish.return_value = {"state": "published", "commit": "b" * 40}
            runner.publish_files(["substancenet_master_repairs.py", "MASTER_PROGRESS.md"], "Publish runtime correction")
            correction = runner.runtime_correction_publication
            self.assertEqual(correction["state"], "published")
            self.assertEqual(correction["commit"], "b" * 40)
            self.assertEqual(correction["paths"], ["substancenet_master_repairs.py"])
            self.assertEqual(runner.data["runtime_correction_publication"], correction)
            publish.return_value = {"state": "published", "commit": "d" * 40}
            runner.publish_files(["MASTER_PROGRESS.md"], "Report after correction")
            self.assertEqual(runner.runtime_correction_publication, correction)

    def test_main_closes_runner_and_restores_signals_before_exec_without_new_budget_flags(self):
        events = []
        repository = Path("/tmp/substancenet-restart-fixture")
        runtime_directory = Path("/tmp/substancenet-runtime-fixture")
        prior = {signal.SIGINT: "original-SIGINT", signal.SIGTERM: "original-SIGTERM"}

        def change_signal(signum, handler):
            events.append(("signal", signum, handler))
            return prior[signum]

        runner = SimpleNamespace(
            repository=repository, runtime_directory=runtime_directory,
            runtime_restart_requested=True, stop_event=threading.Event(),
            run=Mock(side_effect=lambda: events.append(("run",)) or 3),
            close=Mock(side_effect=lambda: events.append(("close",))))
        runtime = SimpleNamespace(controls=SimpleNamespace(safe_text=str),
                                  budget=SimpleNamespace(BudgetExceeded=type("BudgetExceeded", (Exception,), {})))
        with patch.object(master.existing_runner, "load_runtime", return_value=runtime), \
                patch.object(master, "MasterTaskRunner", return_value=runner), \
                patch.object(master.signal, "signal", side_effect=change_signal), \
                patch.object(master.os, "execv", side_effect=lambda *args: events.append(("exec", *args))) as execute:
            result = master.main(["--repo", str(repository), "--runtime", str(runtime_directory),
                                  "--new-run", "--budget-usd", "10", "--project-budget-usd", "150", "--workers", "3"])
        self.assertEqual(result, 3)
        runner.close.assert_called_once_with()
        command = execute.call_args.args[1]
        self.assertEqual(command, [sys.executable, str(repository / "substancenet_master_resume_parallel.py"),
                                   "--repo", str(repository), "--runtime", str(runtime_directory)])
        self.assertNotIn("--new-run", command)
        self.assertFalse(any("budget" in argument for argument in command))
        close_index = next(index for index, event in enumerate(events) if event[0] == "close")
        exec_index = next(index for index, event in enumerate(events) if event[0] == "exec")
        self.assertLess(close_index, exec_index)
        restored = events[close_index + 1:exec_index]
        self.assertEqual(restored, [("signal", signal.SIGINT, prior[signal.SIGINT]),
                                    ("signal", signal.SIGTERM, prior[signal.SIGTERM])])


if __name__ == "__main__":
    unittest.main()
