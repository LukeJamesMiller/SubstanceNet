"""Focused regressions for the autonomous master and its owner interfaces."""
from contextlib import redirect_stdout
from io import StringIO
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import substancenet_master as master
from checks.test_master_supervision import RepairPoolStandIn


class MasterAutonomyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        runner = self.runner = master.MasterTaskRunner.__new__(master.MasterTaskRunner)
        runner.repository = runner.work_directory = runner.task_directory = self.root
        runner.args = SimpleNamespace(snapshot="fixture", minutes=0, check=False)
        runner.stop_event = threading.Event()
        runner.stop_path = self.root / "stop"
        runner.settings = {"action": "run", "requested_workers": 8, "max_workers": 8,
                           "shell_seconds": 30, "github_seconds": 300}
        runner.current_command = None
        runner.completed = runner.exit_requested = runner._servicing_repairs = False
        runner._last_repair_discovery = 0
        runner.repair_pool = RepairPoolStandIn()
        runner.data = {"run_id": "existing-run", "state": "running"}
        runner.runtime = SimpleNamespace(controls=SimpleNamespace(safe_text=str))
        runner.save = Mock()
        runner.log = Mock()

    def database(self):
        connection = sqlite3.connect(self.root / "parallel_batches.sqlite3")
        connection.execute("CREATE TABLE jobs(family TEXT, state TEXT, task_id TEXT, payload TEXT)")
        return connection

    def test_different_failures_in_one_family_are_not_collapsed(self):
        with self.database() as connection:
            connection.executemany("INSERT INTO jobs VALUES (?,?,?,?)", [
                ("cms", "failed", "one", json.dumps({"message": "UnicodeDecodeError: bad byte at position 2"})),
                ("cms", "failed", "two", json.dumps({"message": "UnicodeDecodeError: bad byte at position 8"})),
                ("cms", "failed", "three", json.dumps({"message": "SourceReferenceError: missing sidecar"}))])
        candidates = self.runner._repair_candidates()
        self.assertEqual([item["tables"] for item in candidates], [2, 1])
        self.assertNotEqual(candidates[0]["failure_signature"], candidates[1]["failure_signature"])

    def test_twelve_attempted_large_groups_do_not_hide_a_smaller_failure(self):
        pool = self.runner.repair_pool
        with self.database() as connection:
            for index in range(13):
                family, message = f"family-{index:02d}", f"concrete error {index}"
                for offset in range(2 if index < 12 else 1):
                    connection.execute("INSERT INTO jobs VALUES (?,?,?,?)",
                                       (family, "failed", f"table-{index}-{offset}", json.dumps({"message": message})))
                if index < 12:
                    identifier = "auto-" + hashlib.sha256(json.dumps([family, "failed", message]).encode()).hexdigest()[:20]
                    pool.tasks[identifier] = {"task_id": identifier, "state": "blocked", "capabilities_version": 4,
                                              "result": {"summary": "Retained findings"}}
        with patch("substancenet_master.time.monotonic", return_value=100):
            self.runner._service_repair_agents()
        self.assertEqual(len(pool.started), 1)
        self.assertEqual(pool.started[0]["evidence"]["family"], "family-12")

    def test_budget_stopped_checkpoint_cannot_admit_repair_requests(self):
        self.runner.data["state"] = "blocked_budget"
        self.runner._repair_candidates = Mock(side_effect=AssertionError("Budget stop must not dispatch"))
        self.runner._service_repair_agents()
        self.assertEqual(self.runner.repair_pool.admissions, [False])
        self.assertFalse(self.runner.repair_pool.started)

    def test_idle_process_still_publishes_a_due_status_checkpoint(self):
        runner = self.runner
        runner.last_heartbeat = runner.last_publication = 0
        runner._publishing = False
        runner.publisher = object()
        runner.expected_counts = {}
        runner._service_repair_agents = Mock()
        runner._read_engine_progress = Mock(return_value={})
        runner._sample_resources = Mock(return_value={})
        runner.publish_progress = Mock()
        with patch("substancenet_master.time.monotonic", return_value=400), redirect_stdout(StringIO()):
            runner.heartbeat()
        runner.publish_progress.assert_called_once_with(required=False)
        self.assertEqual(runner.data["resources"]["active_workers"], 0)

    def test_advancement_counts_original_identities_once_and_excludes_pilots(self):
        with self.database() as connection:
            connection.executemany("INSERT INTO jobs VALUES (?,?,?,?)", [
                ("family", "held", "original", "{}"),
                ("family-private-pilot", "validated", "original", "{}")])
        self.runner._capture_original_advancement()
        self.assertEqual(self.runner.data["advancement"]["original_tasks_resolved"], 0)
        with sqlite3.connect(self.root / "parallel_batches.sqlite3") as connection:
            connection.execute("UPDATE jobs SET state='validated',payload=? WHERE family='family'",
                               (json.dumps({"association_receipt": "retained-association.json"}),))
        self.runner._capture_original_advancement()
        self.assertEqual(self.runner.data["advancement"]["original_tasks_resolved"], 1)
        self.assertEqual(self.runner.data["advancement"]["outputs_adopted"], 1)
        self.assertEqual(self.runner.data["original_task_counts"]["known_original_tables"], 1)
        observed = self.runner.data["last_advancement_utc"]
        self.runner._capture_original_advancement()
        self.assertEqual(self.runner.data["last_advancement_utc"], observed)
        self.runner._checkpoint_original_advancement()
        self.runner._capture_original_advancement()
        self.assertEqual(self.runner.data["advancement"]["original_tasks_resolved"], 0)
        self.assertEqual(self.runner.data["advancement"]["outputs_adopted"], 0)

    def test_numeric_delivery_estimate_requires_retained_evidence(self):
        milestones = [{"id": identifier, "state": "pending", "detail": "Still requires work", "evidence_paths": []}
                      for identifier in ("native_outputs", "coverage_provenance", "access_interface", "linked_package")]
        with self.assertRaisesRegex(ValueError, "whole-product"):
            self.runner.record_delivery_assessment(milestones, 80, 90, "Unsupported estimate", [], [], "Reconcile outputs")
        result = self.runner.record_delivery_assessment(milestones, None, None,
            "Original output associations are not reconciled", [], [], "Reconcile retained output associations")
        self.assertIsNone(result["progress_estimate"]["lower_percent"])
        self.assertIn("not reconciled", result["progress_estimate"]["unavailable_reason"])

    def test_instruction_receipt_distinguishes_review_from_application(self):
        self.runner.controls = SimpleNamespace(planning_revision="current", acknowledge_instruction_review=Mock())
        with self.assertRaisesRegex(ValueError, "Application needs"):
            self.runner.acknowledge_owner_instructions("current", ["owner-interface"], "applied", "Read directions", [])
        receipt = self.runner.acknowledge_owner_instructions("current", ["owner-interface"], "reviewed", "Read directions", [])
        self.assertEqual(receipt["instructions_state"], "reviewed")
        with self.assertRaisesRegex(ValueError, "changed"):
            self.runner.acknowledge_owner_instructions("old", ["owner-interface"], "reviewed", "Old directions", [])


if __name__ == "__main__":
    unittest.main()
