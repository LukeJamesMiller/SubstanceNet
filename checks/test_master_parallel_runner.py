"""Focused runner/coordinator contract checks; no model or network calls."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import shlex
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import substancenet_master as master


class ParallelRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.owner = {"version": 1, "budget_epoch": master.BUDGET_EPOCH,
                      "budget_usd": 30, "project_budget_usd": 200,
                      "action": "run", "max_workers": 8}
        self.polls = []
        self.runner = master.MasterTaskRunner.__new__(master.MasterTaskRunner)
        runner = self.runner
        runner.controls = SimpleNamespace(poll=self.poll_controls)
        runner._git_json = lambda revision, path: dict(self.owner)
        runner._git_text = lambda revision, path: ""
        runner.state_directory = self.root / "state"
        runner.stage_budget_controls = {}
        runner.cli_settings = {}
        runner.previous_control_settings = {}
        runner.worker_preference = None
        runner._worker_cli_pending = False
        runner.args = SimpleNamespace(check=False, workers=None, minutes=0)
        runner.ledger = SimpleNamespace(run_budget_usd=30, project_budget_usd=200)
        runner.data = {"run_id": "20261214T220000Z-parquet-master-00000001",
                       "budget_epoch": master.BUDGET_EPOCH, "model_calls": 7,
                       "spending": {"run_usd": 2.75, "project_usd": 11.25,
                                    "project_reserved_usd": .50}}
        runner.repository = runner.work_directory = runner.task_directory = self.root
        runner.runtime_directory = self.root / "runtime"
        runner.release_directory = self.root / "release"
        runner.parallel_controls_path = self.root / "parallel_controls.json"
        runner.engine_progress_path = self.root / "progress.json"
        runner.stop_path = self.root / "stop.json"
        runner.stop_event = threading.Event()
        runner.runtime = SimpleNamespace(controls=SimpleNamespace(safe_text=lambda value: value))
        runner.current_command = None
        runner.started = runner.last_controls = runner.last_remote_control_fetch = 0
        runner.heartbeat = lambda force=False: None
        runner.save = lambda: None
        runner.log = lambda *args, **kwargs: None

    def tearDown(self):
        self.temporary.cleanup()

    def poll_controls(self, fetch=False):
        self.polls.append(fetch)
        return {"settings": {"max_workers": 8, "controls_seconds": 15,
                             "budget_usd": 900, "project_budget_usd": 900, "action": "stop"},
                "revision": "owner-control-fixture", "changed": False, "errors": []}

    def test_actual_shell_receives_ceiling_target_and_operation_without_cpu_clamp(self):
        runner = self.runner
        runner.args.workers = 6
        runner._worker_cli_pending = True
        with patch("os.cpu_count", return_value=4):
            runner.refresh_controls()
            runner.tick = lambda: None
            names = ["SUBSTANCENET_MASTER_PARALLEL_CONTROLS", "SUBSTANCENET_MASTER_MAX_WORKERS",
                     "SUBSTANCENET_MASTER_REQUESTED_WORKERS", "SUBSTANCENET_MASTER_OPERATION_ID"]
            code = "import os,json; print(json.dumps({k:os.environ[k] for k in " + repr(names) + "}))"
            result = runner.run_shell(shlex.quote(sys.executable) + " -c " + shlex.quote(code),
                                      "Inspect inherited parallel controls", bulk_conversion=False)
        observed = json.loads(result["output"])
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(observed[names[0]], str(runner.parallel_controls_path))
        self.assertEqual(observed[names[1]], "8")
        self.assertEqual(observed[names[2]], "6")
        self.assertEqual(observed[names[3]], result["operation_id"])
        self.assertEqual(runner.data["resources"]["active_workers"], 0)

    def test_live_owner_target_reaches_control_file_without_resetting_spending(self):
        runner = self.runner
        retained = copy.deepcopy(runner.data)
        ledger = self.root / "spending.sqlite3"
        ledger.write_bytes(b"existing ledger and reservation\n")
        runner.refresh_controls()
        self.assertEqual(runner.settings["requested_workers"], 8)
        runner.set_workers(6, "Six independent conversions fit current memory headroom")
        control = master.read_json(runner.parallel_controls_path)
        control["memory_reserve_bytes"] = 987654321
        master.atomic_json(runner.parallel_controls_path, control)
        self.owner["requested_workers"] = 3
        self.owner["action"] = "pause"
        runner.last_controls = runner.last_remote_control_fetch = 0
        with patch.object(master.time, "monotonic", return_value=100):
            runner.tick()
        control = master.read_json(runner.parallel_controls_path)
        self.assertTrue(self.polls[-1])
        self.assertEqual(control["requested_workers"], 3)
        self.assertEqual(control["max_workers"], 8)
        self.assertEqual(control["action"], "pause")
        self.assertEqual(control["memory_reserve_bytes"], 987654321)
        for name in ("run_id", "budget_epoch", "model_calls", "spending"):
            self.assertEqual(runner.data[name], retained[name])
        self.assertEqual((runner.ledger.run_budget_usd, runner.ledger.project_budget_usd), (30, 200))
        self.assertEqual(ledger.read_bytes(), b"existing ledger and reservation\n")

    def test_agent_target_persists_and_owner_ceiling_is_enforced(self):
        runner = self.runner
        runner.refresh_controls()
        runner.set_workers(6, "Measured headroom supports six workers")
        runner.refresh_controls()
        self.assertEqual(runner.settings["requested_workers"], 6)
        self.owner["max_workers"] = 4
        runner.refresh_controls()
        self.assertEqual(runner.settings["requested_workers"], 4)
        self.assertEqual(runner.worker_preference["workers"], 6)
        with self.assertRaisesRegex(ValueError, "owner ceiling"):
            runner.set_workers(5, "Must not raise owner ceiling")
        self.owner["max_workers"] = 8
        runner.refresh_controls()
        self.assertEqual(runner.settings["requested_workers"], 6)
        runner.args.workers = 9
        runner._worker_cli_pending = True
        with self.assertRaisesRegex(ValueError, "owner ceiling"):
            runner.refresh_controls()

    def test_old_unclassified_shell_request_is_not_replayed(self):
        self.runner.refresh_controls()
        with patch.object(master.subprocess, "Popen") as process:
            with self.assertRaisesRegex(ValueError, "pre-parallel shell request was not executed"):
                self.runner.run_shell("python old_serial_loop.py", "Saved pre-upgrade job")
            process.assert_not_called()

    def test_finished_or_previous_operation_cannot_report_active_workers(self):
        runner = self.runner
        runner.refresh_controls()
        runner.data.update(current_operation_id="new", current_operation_bulk=True)
        progress = {"operation_id": "old", "resources": {"active_workers": 7, "admitted_workers": 8}}
        runner.current_command = object()
        self.assertEqual(runner._worker_capacity(progress)["active_workers"], 0)
        runner.data["current_operation_bulk"] = False
        progress["operation_id"] = "new"
        self.assertEqual(runner._worker_capacity(progress)["active_workers"], 0)
        runner.data["current_operation_bulk"] = True
        self.assertEqual(runner._worker_capacity(progress)["active_workers"], 7)
        runner.current_command = None
        self.assertEqual(runner._worker_capacity(progress)["active_workers"], 0)


class ParallelGuardTests(unittest.TestCase):
    def progress(self, **overrides):
        return {"operation_id": "current", "resources": {
            "parallel_capable": True, "requested_workers": 8, "configured_workers": 8,
            "admitted_workers": 8, "active_workers": 1, "runnable_tasks": 100,
            "idle_eligible_workers": 7, "throttling_reason": None, **overrides}}

    def test_missing_or_serial_protocol_is_rejected(self):
        for progress in ({}, {"operation_id": "old"}, {"operation_id": "current", "resources": {}}):
            with self.subTest(progress=progress):
                guard = master.ParallelBatchGuard("current", 0)
                guard.observe(progress, 119)
                with self.assertRaises(master.ParallelBatchError):
                    guard.observe(progress, 120)

    def test_serial_dispatch_with_spare_capacity_requires_repair(self):
        guard = master.ParallelBatchGuard("current", 0)
        guard.observe(self.progress(), 1, report_identity=1)
        guard.observe(self.progress(), 15, report_identity=2)
        with self.assertRaisesRegex(master.ParallelBatchError, "Repair dispatch"):
            guard.observe(self.progress(), 31, report_identity=3)

    def test_real_throttles_small_tail_and_agent_target_one_are_allowed(self):
        cases = ({"admitted_workers": 1, "idle_eligible_workers": 0, "throttling_reason": "memory reserve"},
                 {"runnable_tasks": 1}, {"requested_workers": 1}, {"active_workers": 4})
        for changes in cases:
            with self.subTest(changes=changes):
                guard = master.ParallelBatchGuard("current", 0)
                for stamp in (1, 20, 45, 90):
                    guard.observe(self.progress(**changes), stamp, report_identity=stamp)

    def test_a_stale_coordinator_heartbeat_is_not_accepted_forever(self):
        guard = master.ParallelBatchGuard("current", 0)
        guard.observe(self.progress(active_workers=4), 1, report_identity=1)
        with self.assertRaisesRegex(master.ParallelBatchError, "stopped updating"):
            guard.observe(self.progress(active_workers=4), 121, report_identity=1)


if __name__ == "__main__":
    unittest.main()
