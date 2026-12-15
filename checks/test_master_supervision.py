"""Focused idle-repair dispatch and checkpoint integration regressions.

The real supervisor methods run on __new__ objects. No installed runtime,
credentials, API clients, paid calls, or helper initialization are needed.
"""
from contextlib import redirect_stdout
from io import StringIO
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_master import MasterTaskRunner
from substancenet_master_history import ActionHistory
from substancenet_master_memory import CONTEXT_PREFIX, encoded_message_bytes
from substancenet_master_reporting import render_terminal


class RepairPoolStandIn:
    """Exercise supervisor admission decisions without model requests."""

    def __init__(self):
        self.tasks = {}
        self.started = []
        self.admissions = []

    def snapshot(self):
        counts = {state: sum(task["state"] == state for task in self.tasks.values())
                  for state in ("running", "queued", "ready", "blocked")}
        return {"active": counts["running"], "requested": 3, "ceiling": 3,
                "queued": counts["queued"], "ready": counts["ready"], "blocked": counts["blocked"],
                "tasks": list(self.tasks.values()), "reason": "Scoped repair assignments"}

    def tick(self, admit=True):
        self.admissions.append(admit)
        for task in self.tasks.values():
            if admit and task["state"] == "queued" and self.snapshot()["active"] < 3:
                task["state"] = "running"

    def start_task(self, task_id, activity, instructions, evidence=None):
        self.started.append({"task_id": task_id, "evidence": evidence})
        self.tasks[task_id] = {"task_id": task_id, "activity": activity, "state": "queued"}
        return self.tasks[task_id]


class MasterSupervisionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.runner = MasterTaskRunner.__new__(MasterTaskRunner)
        self.runner.work_directory = self.root
        self.runner.stop_path = self.root / "stop-request"
        self.runner.stop_event = threading.Event()
        self.runner.settings = {"action": "run", "shell_seconds": 30,
                                "requested_workers": 8, "max_workers": 8}
        self.runner.completed = False
        self.runner.exit_requested = False
        self.runner.current_command = None
        self.runner._servicing_repairs = False
        self.runner._last_repair_discovery = 0
        self.runner.repair_pool = RepairPoolStandIn()
        self.runner.runtime = SimpleNamespace(controls=SimpleNamespace(safe_text=lambda value: value))
        self.runner.data = {"run_id": "existing-master-run", "state": "running",
                            "step": 4, "activity": "Building FBI provenance indexes"}

    def seed_journal(self):
        with sqlite3.connect(self.root / "parallel_batches.sqlite3") as database:
            database.execute("CREATE TABLE jobs (family TEXT, state TEXT, task_id TEXT, payload TEXT)")
            for family, state, count, message in (
                    ("cms", "failed", 4, "Source selector mismatch"),
                    ("cms", "held", 3, "Derivation binding missing"),
                    ("arcgis", "failed", 2, "Feature reader error"),
                    ("population", "held", 1, "Missing lineage"),
                    ("finished", "validated", 1, "")):
                database.executemany("INSERT INTO jobs VALUES (?,?,?,?)", [
                    (family, state, f"{family}-{state}-{index}", json.dumps({"message": message}))
                    for index in range(count)])

    def test_idle_dispatch_groups_failures_and_starts_at_most_three_independent_repairs(self):
        self.seed_journal()
        with patch("substancenet_master.time.monotonic", return_value=100):
            self.runner._service_repair_agents()
        assignments = self.runner.repair_pool.started
        self.assertEqual(len(assignments), 3)
        self.assertEqual([(task["evidence"]["family"], task["evidence"]["state"],
                           task["evidence"]["tables"]) for task in assignments],
                         [("cms", "failed", 4), ("cms", "held", 3), ("arcgis", "failed", 2)])
        self.assertEqual(len({task["task_id"] for task in assignments}), 3)
        self.assertEqual(self.runner.data["repair_agents"]["active"], 3)
        with patch("substancenet_master.time.monotonic", return_value=140):
            self.runner._service_repair_agents()
        self.assertEqual(len(self.runner.repair_pool.started), 3)

    def test_returned_reports_leave_execution_slots_available(self):
        pool = self.runner.repair_pool
        pool.tasks = {str(index): {"task_id": str(index), "state": "ready", "activity": "Patch ready"}
                      for index in range(3)}
        self.seed_journal()
        with patch("substancenet_master.time.monotonic", return_value=100):
            self.runner._service_repair_agents()
        self.assertEqual(len(pool.started), 3)
        self.assertEqual(self.runner.data["repair_agents"]["active"], 3)
        self.assertEqual(self.runner.data["repair_agents"]["ready"], 3)
        text = render_terminal(self.runner.data)
        self.assertIn("Repair agents: 3 active / 3 requested", text)
        self.assertIn("3 returned for coordinator", text)

    def test_new_repairs_are_discovered_during_bulk_conversion(self):
        self.seed_journal()
        self.runner.current_command = object()
        self.runner.data["current_operation_bulk"] = True
        with patch("substancenet_master.time.monotonic", return_value=100):
            self.runner._service_repair_agents()
        self.assertEqual(self.runner.data["repair_agents"]["active"], 3)

    def test_preserved_update_repairs_enter_the_pool_before_new_reader_investigations(self):
        self.seed_journal()
        candidate = {"family": "runtime-update-saved-repair", "state": "held", "tables": 0,
                     "priority": 0, "message": "Integrate preserved local runtime repairs",
                     "failure_signature": "Integrate preserved local runtime repairs", "original_jobs": [],
                     "repair_receipt": "work/retained-code-repairs/saved-repair/receipt.json"}
        self.runner._retained_update_repairs = Mock(return_value=[candidate])
        with patch("substancenet_master.time.monotonic", return_value=100):
            self.runner._service_repair_agents()
        first = self.runner.repair_pool.started[0]
        self.assertEqual(first["evidence"]["repair_receipt"], candidate["repair_receipt"])
        self.assertEqual(self.runner.repair_pool.tasks[first["task_id"]]["activity"],
                         "Integrate preserved local code repairs")

    def test_census_only_gaps_are_delegated_and_unscheduled_work_waits_for_broad_dispatch(self):
        candidate = {"family": "census-row-34-reader", "state": "held", "tables": 12,
                     "message": "Retained census table needs a reader", "sample_task_id": "census-table",
                     "failure_signature": "Retained census table needs a reader", "original_jobs": []}
        self.runner.data["file_coverage"] = {"state": "measured"}
        self.runner._capture_file_coverage = Mock()
        with patch("substancenet_master_coverage.census_repair_candidates", return_value=[candidate]) as discover:
            with patch("substancenet_master.time.monotonic", return_value=100):
                self.runner._service_repair_agents()
            discover.assert_called_with(self.root, include_unadmitted=False)
            self.assertEqual(self.runner.repair_pool.started[0]["evidence"]["sample_task_id"], "census-table")
            self.runner.data["last_census_dispatch"] = {"state": "completed", "source_rows": [], "table_ids": []}
            self.runner.data["conversion_job"] = {"state": "running", "source_rows": [34], "table_ids": []}
            process = SimpleNamespace(poll=Mock(return_value=None))
            self.runner._background_conversion = {"process": process}
            self.runner._repair_candidates()
            discover.assert_called_with(self.root, include_unadmitted=False)
            process.poll.return_value = 0
            self.runner._repair_candidates()
            discover.assert_called_with(self.root, include_unadmitted=True)
            self.runner._capture_file_coverage.assert_called_with(force=True)
            self.runner.current_command = object()
            self.runner.data["current_operation_bulk"] = True
            self.runner._repair_candidates()
            discover.assert_called_with(self.root, include_unadmitted=False)

    def test_heartbeat_services_repairs_before_thirty_second_display_throttle(self):
        self.runner.last_heartbeat = 90
        self.runner._service_repair_agents = Mock()
        self.runner._read_engine_progress = Mock()
        self.runner.save = Mock()
        with patch("substancenet_master.time.monotonic", return_value=100):
            self.runner.heartbeat()
        self.runner._service_repair_agents.assert_called_once_with()
        self.runner._read_engine_progress.assert_not_called()
        self.runner.save.assert_not_called()
        self.assertEqual(self.runner.last_heartbeat, 90)

    def test_idle_metadata_work_retains_parent_activity_and_stage_over_stale_batch(self):
        progress = {"stage": 3, "operation_id": "old-batch", "activity": "Old batch drained",
                    "resources": {"active_workers": 3, "admitted_workers": 3,
                                  "worker_rss_bytes": {"old-pid": 100}, "process_pool_workers": 3},
                    "counts": {"converted_tables": 100, "reused_parquet_tables": 0,
                               "known_batch_tables": 110, "failed_tables": 4, "held_tables": 6}}
        self.runner.data.update(engine=progress, current_operation_id="metadata", current_operation_bulk=False)
        self.runner.last_heartbeat = 0
        self.runner.expected_counts = {"tables": 120794}
        self.runner.publisher = None
        self.runner._service_repair_agents = Mock()
        self.runner._read_engine_progress = Mock(return_value=progress)
        self.runner._sample_resources = Mock(return_value={})
        self.runner.save = Mock()
        output = StringIO()
        with patch("substancenet_master.time.monotonic", return_value=100), redirect_stdout(output):
            self.runner.heartbeat(force=True)
        self.assertEqual(self.runner.data["step"], 4)
        self.assertEqual(self.runner.data["resources"]["active_workers"], 0)
        self.assertEqual(self.runner.data["resources"]["worker_rss_bytes"], {})
        self.assertIn("Account for tables and provenance", output.getvalue())
        self.assertIn("Current: Building FBI provenance indexes", output.getvalue())
        self.assertNotIn("Old batch drained", output.getvalue())

    def test_tool_receipt_is_indexed_even_when_pending_execution_is_interrupted(self):
        self.runner.task_directory = self.root
        history = ActionHistory(self.root)
        self.addCleanup(history.close)
        self.runner.action_history = history
        identifier = "completed-before-stop"
        self.runner.pending_tools = [{"call_id": identifier}]
        receipt = self.root / ("tool-" + hashlib.sha256(identifier.encode()).hexdigest()[:24] + ".json")
        document = {"state": "completed", "time": "2026-12-15T15:00:00Z",
                    "call": {"call_id": identifier, "name": "run_shell",
                             "arguments": json.dumps({"description": "Inspect saved LEHD receipt"})},
                    "result": {"exit_code": 0, "output": "LEHD parts verified: 5199"}}

        def persist_then_interrupt(runner):
            receipt.write_text(json.dumps(document))
            raise InterruptedError("Stop after saved action")

        with patch("substancenet_master.existing_runner.TaskRunner.execute_pending", autospec=True,
                   side_effect=persist_then_interrupt), self.assertRaisesRegex(InterruptedError, "Stop after saved action"):
            self.runner.execute_pending()
        results = history.search("LEHD", limit=2)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["command_exit_code"], 0)
        self.assertEqual(json.loads(receipt.read_text()), document)

    def test_compaction_retains_recent_action_evidence_in_protected_working_context(self):
        self.runner.task_directory = self.root
        self.runner.event_path = self.root / "events.jsonl"
        self.runner.base_messages = [{"role": "developer", "content": "Preserve the existing spending ledger"},
                                     {"role": "user", "content": "Complete the master"}]
        self.runner.messages = self.runner.base_messages + [
            {"type": "function_call", "call_id": "inspection", "name": "run_shell", "arguments": "{}"},
            {"type": "function_call_output", "call_id": "inspection",
             "output": json.dumps({"exit_code": 0, "output": "Repeated diagnostic text\n" * 1000})}]
        evidence = [{"evidence_kind": "tool_execution_receipt", "call_id": "completed-action",
                     "result_excerpt": "5199 existing parts verified", "receipt_reference": "tool-saved.json"}]
        self.runner.action_history = SimpleNamespace(recent_summary=Mock(return_value=evidence))
        self.runner.data["work_memory"] = {"objective": "Integrate saved results", "next_actions": ["Read the saved receipt"]}
        self.runner.settings["repair_max_input_bytes"] = 3000
        self.runner.log = Mock()
        self.runner.compact_messages()
        self.assertEqual(self.runner.messages[:2], self.runner.base_messages)
        snapshot = next(item["content"] for item in self.runner.messages
                        if isinstance(item.get("content"), str) and item["content"].startswith(CONTEXT_PREFIX))
        context = json.loads(snapshot[len(CONTEXT_PREFIX):])
        self.assertEqual(context["recent_execution_evidence"], evidence)
        self.assertEqual(context["work_memory"], self.runner.data["work_memory"])
        self.assertIn("read_work_result", context["recall"])
        self.assertLessEqual(encoded_message_bytes(self.runner.messages), 3000)


if __name__ == "__main__":
    unittest.main()
