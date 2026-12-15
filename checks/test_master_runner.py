"""Focused master-runner checks; temporary ledgers never call the model API.

Run with the installed runtime on PYTHONPATH, for example:
  PYTHONPATH="$HOME/substancenet-runtime" python3 -m unittest discover -s checks -p test_master_runner.py
"""
from __future__ import annotations

import fcntl
import hashlib
import importlib
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import substancenet_master as master


try:
    budget = importlib.import_module("substancenet_budget")
except ImportError:
    budget = None


class MasterLockAndBudgetTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.historical = self.root / "spending.sqlite3"
        self.historical.write_bytes(b"historical spending must remain unchanged\n")
        self.lock = (self.root / "supervisor.lock").open("a")
        fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.ledger = None

    def tearDown(self):
        if self.ledger is not None:
            self.ledger.close()
        self.lock.close()
        self.temporary.cleanup()

    def activate(self, number, phase="parquet_master"):
        run_id = "20261214T220000Z-parquet-master-" + f"{number:08x}"
        master.atomic_json(self.root / "execution" / "active.json", {
            "run_id": run_id, "pid": os.getpid(), "phase": phase, "started_utc": master.now()})
        return run_id

    def open(self, run_id):
        self.ledger = master.open_master_ledger(budget, self.root, "github.com/luke/substancenet",
            run_id, 30, 200, supervisor_lock=self.lock)
        return self.ledger

    def close_ledger(self):
        self.ledger.close()
        self.ledger = None

    def test_rejects_other_phase_under_the_same_lock(self):
        run_id = self.activate(1, phase="storage_cleanup")
        with self.assertRaisesRegex(ValueError, "active master identity"):
            master.verify_master_lock(self.root, run_id, self.lock)
        self.assertEqual(self.historical.read_bytes(), b"historical spending must remain unchanged\n")

    @unittest.skipIf(budget is None, "Installed substancenet_budget is required")
    def test_resume_and_new_runs_preserve_cumulative_epoch_caps(self):
        for number in range(1, 7):
            run_id = self.activate(number)
            ledger = self.open(run_id)
            self.assertEqual(ledger.totals()["run_usd"], 0)
            request = ledger.start_request("gpt-6.2-sol", "parquet_master", reservation_usd=29)
            charge = ledger.finish_request(request, {"input_tokens": 0, "output_tokens": 2_900_000}, "fixture-response")
            self.assertEqual(charge, 29)
            self.close_ledger()
            # Relaunching the same run does not grant another $30.
            self.activate(number)
            ledger = self.open(run_id)
            self.assertEqual(ledger.totals()["run_usd"], 29)
            with self.assertRaises(budget.BudgetExceeded):
                ledger.start_request("gpt-6.2-sol", "parquet_master", reservation_usd=2)
            self.close_ledger()
        run_id = self.activate(7)
        ledger = self.open(run_id)
        self.assertEqual(ledger.totals()["project_usd"], 174)
        with self.assertRaises(budget.BudgetExceeded):
            ledger.start_request("gpt-6.2-sol", "parquet_master", reservation_usd=29)
        live = master.read_epoch_totals(ledger.path, run_id, 30, 200)
        self.assertEqual(live["remaining_usd"], 26)
        self.assertEqual(self.historical.read_bytes(), b"historical spending must remain unchanged\n")

    @unittest.skipIf(budget is None, "Installed substancenet_budget is required")
    def test_pending_reservation_is_not_erased_by_a_new_run(self):
        ledger = self.open(self.activate(1))
        ledger.start_request("gpt-6.2-sol", "parquet_master", reservation_usd=.25)
        self.close_ledger()
        ledger = self.open(self.activate(2))
        self.assertEqual(ledger.totals()["project_reserved_usd"], .25)
        with self.assertRaises(budget.BudgetExceeded):
            ledger.start_request("gpt-6.2-sol", "parquet_master", reservation_usd=.25)


class MasterControlAndCompletionTests(unittest.TestCase):
    def runner_for_controls(self, requested=None):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        runner = master.MasterTaskRunner.__new__(master.MasterTaskRunner)
        runner.state_directory = Path(temporary.name)
        runner.controls = SimpleNamespace(poll=lambda fetch=False: {
            "settings": {"budget_usd": 900, "project_budget_usd": 900, "reasoning_effort": "low", "action": "stop"},
            "revision": "owner-controls", "changed": False, "errors": []})
        runner._git_json = lambda revision, path: {"version": 1, "budget_epoch": master.BUDGET_EPOCH,
                                                   "budget_usd": 30, "project_budget_usd": 200, "action": "run"}
        runner._git_text = lambda revision, path: ""
        runner.stage_budget_controls = {}
        runner.cli_settings = requested or {}
        runner.previous_control_settings = {}
        runner.ledger = None
        runner.data = {}
        return runner

    def test_master_limits_supersede_historical_settings(self):
        runner = self.runner_for_controls()
        runner.refresh_controls()
        self.assertEqual(runner.settings["budget_usd"], 30)
        self.assertEqual(runner.settings["project_budget_usd"], 200)
        self.assertEqual(runner.settings["reasoning_effort"], "low")
        self.assertEqual(runner.settings["action"], "run")

    def test_local_flags_cannot_raise_fetched_owner_caps(self):
        runner = self.runner_for_controls({"budget_usd": 31})
        with self.assertRaisesRegex(ValueError, "exceeds the current owner"):
            runner.refresh_controls()

    def test_model_publication_cannot_promote_budget_or_binding_edits(self):
        with tempfile.TemporaryDirectory() as temporary:
            runner = master.MasterTaskRunner.__new__(master.MasterTaskRunner)
            runner.repository = Path(temporary).resolve()
            for name in ("master_controls.json", "MASTER.md", "protocols/parquet_master_handoff.md"):
                with self.subTest(path=name), self.assertRaisesRegex(ValueError, "not model-generated"):
                    runner.publish_files([name], "Unauthorized control edit")

    def test_scaffold_cannot_claim_master_completion(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            payload = root / "placeholder.txt"
            payload.write_text("A design document is not a Parquet master.\n")
            file_entry = {"path": payload.name, "size_bytes": payload.stat().st_size,
                          "sha256": hashlib.sha256(payload.read_bytes()).hexdigest()}
            parent = {"state": "complete", "release_collection_id": "fixture-release", "snapshot_id": "fixture",
                "master_build_id": "fixture-build", "provenance_schema_version": "1", "input_revision": master.INPUT_REVISION,
                "components": {}}
            for name in ("snapshot", "master", "provenance", "code"):
                path = root / (name + ".json")
                path.write_text(json.dumps({"snapshot_id": "fixture", "master_build_id": "fixture-build",
                    "provenance_schema_version": "1", "files": [file_entry]}))
                parent["components"][name] = {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            (root / "release_manifest.json").write_text(json.dumps(parent))
            with self.assertRaisesRegex(ValueError, "no committed Parquet"):
                master.verify_release(root, snapshot="fixture", input_revision=master.INPUT_REVISION, census_counts={})

    def test_recorded_parquet_placeholder_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "data.parquet"
            path.write_text("not actually parquet data")
            with self.assertRaisesRegex(ValueError, "valid file envelope"):
                master._parquet_envelope(path)

    def test_release_reference_cannot_escape_package(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ValueError):
                master.release_file(temporary, "../outside")


if __name__ == "__main__":
    unittest.main()
