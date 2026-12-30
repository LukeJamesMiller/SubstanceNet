"""Regression checks for useful background conversion and priced model routes."""
from pathlib import Path
import signal
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import substancenet_master as master
import substancenet_master_workflow as workflow


class BackgroundWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "inputs").mkdir()
        (self.root / "inputs/catalog.sqlite3").touch()
        self.runner = master.MasterTaskRunner.__new__(master.MasterTaskRunner)
        self.runner.repository = self.root
        self.runner.runtime_directory = self.root
        self.runner.work_directory = self.root
        self.runner.task_directory = self.root
        self.runner.release_directory = self.root / "release"
        self.runner.engine_progress_path = self.root / "progress.json"
        self.runner.settings = {"action": "run", "requested_workers": 8, "max_workers": 8}
        self.runner.stop_event = threading.Event()
        self.runner.data = {}
        self.runner.current_command = None
        self.runner.runtime = SimpleNamespace(controls=SimpleNamespace(safe_text=str))
        self.runner.parallel_environment = Mock(return_value={})
        self.runner.log = Mock()
        self.runner.save = Mock()
        self.runner._read_engine_progress = Mock(return_value={})
        self.process = Mock(pid=97531)
        self.process.poll.return_value = None
        self.process.returncode = 0

    def launch(self):
        with patch.object(workflow.subprocess, "Popen", return_value=self.process) as launch:
            result = workflow.start_conversion(self.runner, [], [], guard_factory=lambda *args: Mock())
        self.addCleanup(lambda: self.runner._background_conversion and self.runner._background_conversion["stream"].close())
        return result, launch

    def test_launch_returns_while_pool_runs_and_does_not_duplicate_it(self):
        result, launch = self.launch()
        self.assertEqual(result["state"], "running")
        command = launch.call_args.args[0]
        self.assertIn("--workers", command)
        self.assertEqual(command[command.index("--workers") + 1], "8")
        self.assertNotIn("--limit", command)
        self.assertNotIn("--table-id", command)
        self.assertIn("SUBSTANCENET_MASTER_SUPERVISOR_PID", launch.call_args.kwargs["env"])
        with patch.object(workflow.subprocess, "Popen", side_effect=AssertionError("duplicate coordinator")):
            again = workflow.start_conversion(self.runner, [], [], guard_factory=lambda *args: Mock())
        self.assertEqual(again["operation_id"], result["operation_id"])

    def test_metadata_operation_does_not_hide_active_background_workers(self):
        receipt, _ = self.launch()
        self.runner.data.update(current_operation_id="metadata", current_operation_bulk=False)
        progress = {"operation_id": receipt["operation_id"], "resources": {
            "active_workers": 4, "admitted_workers": 8, "worker_rss_bytes": {"worker": 100}}}
        capacity = self.runner._worker_capacity(progress)
        self.assertEqual(capacity["active_workers"], 4)
        self.assertEqual(capacity["admitted_workers"], 8)
        self.assertIsNone(capacity["throttling_reason"])

    def test_completion_receipt_retains_output_without_an_extra_model_call(self):
        receipt, _ = self.launch()
        Path(receipt["log"]).write_text("completed four source families\n")
        self.process.poll.return_value = 0
        result = workflow.poll_conversion(self.runner)
        self.assertEqual(result["state"], "completed")
        self.assertIn("four source families", result["output"])
        self.assertIsNone(self.runner._background_conversion)

    def test_shutdown_settles_owned_coordinator_and_retains_receipt(self):
        self.launch()
        self.process.wait.side_effect = lambda **kwargs: setattr(self.process.poll, "return_value", 0)
        with patch.object(workflow.os, "killpg") as terminate:
            result = workflow.poll_conversion(self.runner, stop=True)
        terminate.assert_called_once_with(self.process.pid, signal.SIGTERM)
        self.assertEqual(result["state"], "stopped")
        self.assertIsNone(self.runner._background_conversion)

    def test_owner_stop_settles_conversion_during_parent_api_wait(self):
        self.launch()
        self.runner.stop_path = self.root / "stop-request"
        self.runner.stop_path.touch()
        self.process.wait.side_effect = lambda **kwargs: setattr(self.process.poll, "return_value", 0)
        with patch.object(workflow.os, "killpg") as terminate:
            result = workflow.poll_conversion(self.runner)
        terminate.assert_called_once_with(self.process.pid, signal.SIGTERM)
        self.assertEqual(result["state"], "stopped")


class ModelRoutingTests(unittest.TestCase):
    def runner(self, estimator):
        runner = master.MasterTaskRunner.__new__(master.MasterTaskRunner)
        runner.data = {"spending": {"run_usd": 42}, "budget_epoch": "parquet-master-v1"}
        runner.runtime = SimpleNamespace(controls=SimpleNamespace(safe_text=str),
                                         budget=SimpleNamespace(estimate_usage_cost=estimator))
        runner.save = Mock()
        return runner

    def test_astra_supervisor_and_sol_repairs_have_distinct_routes(self):
        runner = self.runner(Mock(return_value=.01))
        runner._initialize_model_routing()
        self.assertEqual(runner.model, "gpt-6.2-astra")
        self.assertEqual(runner.model_reasoning_effort, "medium")
        self.assertEqual(runner.data["model_policy"]["repair_model"], "gpt-6.2-sol")
        self.assertEqual(runner.data["spending"]["run_usd"], 42)

    def test_unknown_price_uses_explicit_existing_route_without_fabricated_rate(self):
        def estimate(model, usage):
            if model != "gpt-6.2-sol":
                raise ValueError("Unknown model pricing")
            return .01
        runner = self.runner(estimate)
        runner._initialize_model_routing()
        self.assertEqual(runner.model, "gpt-6.2-sol")
        self.assertIn("cannot price", runner.data["model_policy"]["accounting_note"])
        with self.assertRaisesRegex(ValueError, "Unknown model"):
            runner.set_supervisor_model("unpriced-model", "high", "A concrete repair needs escalation")
        self.assertEqual(runner.model, "gpt-6.2-sol")


class LaunchGuardTests(unittest.TestCase):
    def test_source_inspection_is_not_a_supervisor_launch(self):
        for command in ("sed -n '1,50p' substancenet_master.py", "rg -n def substancenet_master.py",
                        "git show HEAD:substancenet_master.py", "python3 -c 'print(\"substancenet_master.py\")'"):
            self.assertFalse(master.launches_supervisor(command, {"substancenet_master.py"}), command)

    def test_actual_python_and_direct_launches_are_recognized(self):
        for command in ("python3 ~/SubstanceNet/substancenet_master.py", "./substancenet_master.py",
                        "exec /venv/bin/python -u /repo/substancenet_master.py", "python3 -m substancenet_master"):
            self.assertTrue(master.launches_supervisor(command, {"substancenet_master.py"}), command)


class MasterProductCompletionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "master/first-2025-12").mkdir(parents=True)
        runner = self.runner = master.MasterTaskRunner.__new__(master.MasterTaskRunner)
        runner.work_directory = self.root
        runner.repository = self.root
        runner.current_command = None
        runner.data = {"spending": {"run_usd": 42}, "budget_epoch": "parquet-master-v1"}
        runner.args = SimpleNamespace(snapshot="first-2025-12", input_revision=master.INPUT_REVISION)
        runner.run_id = "existing-run"
        runner.tick = Mock()
        runner.save = Mock()
        runner.heartbeat = Mock()
        runner._write_progress = Mock(return_value=[])
        runner.publish_files = Mock(return_value={"state": "published"})
        runner.ledger = SimpleNamespace(totals=lambda: {"run_usd": 42})
        runner.controls = SimpleNamespace(planning_revision="owner-revision", acknowledge_instruction_review=Mock())

    def test_partial_source_map_cannot_finish(self):
        with patch("substancenet_master_sources.verify_master_product", return_value={"state": "incomplete", "issues": ["one input lacks a reader"]}), \
                self.assertRaisesRegex(ValueError, "one input lacks a reader"):
            self.runner.finish_master_product("Not ready")
        self.runner.publish_files.assert_not_called()

    def test_master_completion_does_not_claim_originals_upload_is_ready(self):
        evidence = {"state": "master_ready", "scope": "private_master_parquet_and_source_documents",
                    "input_revision": master.INPUT_REVISION, "manifest": "master-entrypoint.json",
                    "counts": {"tables": 2, "documents": 2}, "file_coverage": {"total": 2, "completed": 2},
                    "private_diagnostic": "do not publish this private source document"}
        with patch("substancenet_master_sources.verify_master_product", return_value=evidence), \
                patch("substancenet_master.verify_release", side_effect=AssertionError("upload packaging is separate")):
            result = self.runner.finish_master_product("Two source-native tables and their source map are ready")
        self.assertEqual(result["state"], "complete")
        self.assertFalse(result["public_release_ready"])
        self.assertTrue(self.runner.completed)
        self.assertEqual(self.runner.data["spending"]["run_usd"], 42)
        saved = (self.root / "master/first-2025-12/MASTER_COMPLETION.json").read_text()
        self.assertNotIn("private_diagnostic", saved)
        self.assertNotIn("do not publish", saved)

    def test_public_progress_excludes_private_repair_escalation_evidence(self):
        self.runner.settings = {"requested_workers": 8, "max_workers": 8}
        self.runner.expected_counts = {}
        self.runner.runtime = SimpleNamespace(controls=SimpleNamespace(safe_text=str))
        self.runner._read_engine_progress = Mock(return_value={})
        self.runner._capture_original_advancement = Mock()
        self.runner._capture_file_coverage = Mock()
        self.runner.data["repair_agents"] = {"active": 0, "ready": 1, "requested": 3, "ceiling": 3,
            "reason": "private source excerpt", "tasks": [{"task_id": "repair", "state": "ready", "activity": "Reader correction",
                "reason": "private source excerpt", "escalation": {"reason_code": "read_bytes_limit", "evidence": ["private source excerpt"]},
                "configuration": {"model": "gpt-6.2-sol", "limits": {"read_bytes": 48000}}}]}
        master.MasterTaskRunner._write_progress(self.runner)
        for path in (self.root / "master/first-2025-12/progress.json", self.root / "STATUS.md", self.root / "MASTER_PROGRESS.md"):
            self.assertNotIn("private source excerpt", path.read_text())


if __name__ == "__main__":
    unittest.main()
