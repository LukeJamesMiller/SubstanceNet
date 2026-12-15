"""Verify scoped tool-error recovery using the real inherited dispatch loop."""
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import substancenet_census_closeout as closeout


class ToolIssueTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        runner = self.runner = closeout.TaskRunner.__new__(closeout.TaskRunner)
        runner.task_directory = self.root
        runner.pending_tools, runner.messages = [], []
        runner.completed = runner.exit_requested = False
        runner.data = {"issue": ""}
        runner.runtime = SimpleNamespace(controls=SimpleNamespace(safe_text=str))
        runner.tools = [{"name": name} for name in ("resolve_repair", "run_shell", "read_work_result")]
        runner.tick, runner.save_journal, runner.save, runner.log = Mock(), Mock(), Mock(), Mock()
        runner.operation_evidence = Mock(return_value="code-and-controls-v1")
        runner.resolve_repair, runner.run_shell, runner.read_work_result = Mock(), Mock(), Mock()

    def call(self, identifier, name, arguments):
        return {"call_id": identifier, "name": name, "arguments": json.dumps(arguments)}

    def receipt_path(self, identifier):
        digest = hashlib.sha256(identifier.encode()).hexdigest()[:24]
        return self.root / ("tool-" + digest + ".json")

    def execute(self, identifier, name, arguments):
        call = self.call(identifier, name, arguments)
        self.runner.pending_tools.append(call)
        self.runner.execute_pending()
        return call, self.receipt_path(identifier)

    def failed_review(self, identifier="bad-review", task_id="repair-a"):
        self.runner.resolve_repair.side_effect = ValueError(
            "Supply original outcomes with resolved; accepted/blocked/dismissed do not claim task completion.")
        return self.execute(identifier, "resolve_repair", {
            "task_id": task_id, "disposition": "accepted", "note": "Accept the engineering proposal",
            "original_outcomes": [{"family": "source", "task_id": "native-table"}],
        })

    def corrected_review(self, identifier="correct-review", task_id="repair-a", disposition="accepted"):
        self.runner.resolve_repair.side_effect = None
        self.runner.resolve_repair.return_value = {
            "task_id": task_id, "state": disposition, "reason": "Review persisted", "original_outcomes": []}
        return self.execute(identifier, "resolve_repair", {
            "task_id": task_id, "disposition": disposition, "note": "Record the proposal review",
            "original_outcomes": None,
        })

    def test_exception_records_call_scope_and_corrected_review_clears_only_display(self):
        failed_call, failed_path = self.failed_review()
        original_receipt = failed_path.read_bytes()
        error = self.runner.data["active_tool_error"]
        self.assertEqual(error["call_id"], failed_call["call_id"])
        self.assertEqual(error["name"], "resolve_repair")
        self.assertEqual(error["scope"], {"kind": "repair_task", "task_id": "repair-a"})
        self.assertNotIn("arguments", error)
        self.assertEqual(json.loads(failed_path.read_text())["call"]["arguments"], failed_call["arguments"])
        self.assertEqual(error["message"], self.runner.data["issue"])
        self.assertTrue(error["time"])
        self.assertEqual(error["receipt"], failed_path.name)
        self.runner.data["issue_since_utc"] = error["time"]

        corrected_call, corrected_path = self.corrected_review()

        self.assertEqual(self.runner.data["issue"], "")
        self.assertNotIn("active_tool_error", self.runner.data)
        self.assertNotIn("issue_since_utc", self.runner.data)
        self.assertEqual(failed_path.read_bytes(), original_receipt)
        self.assertEqual(json.loads(corrected_path.read_text())["result"]["state"], "accepted")
        self.assertIn(error["operation_key"], self.runner.data["failed_operations"])
        resolutions = [call for call in self.runner.log.call_args_list if call.args[0] == "tool_issue_resolved"]
        self.assertEqual(len(resolutions), 1)
        self.assertEqual(resolutions[0].kwargs["error_call_id"], failed_call["call_id"])
        self.assertEqual(resolutions[0].kwargs["recovery_call_id"], corrected_call["call_id"])
        self.assertEqual(resolutions[0].kwargs["error_receipt"], failed_path.name)

    def test_valid_blocked_review_resolves_argument_error_and_retains_blocked_result(self):
        self.failed_review()
        _, receipt_path = self.corrected_review(disposition="blocked")
        self.assertEqual(self.runner.data["issue"], "")
        receipt = json.loads(receipt_path.read_text())
        self.assertEqual(receipt["result"]["state"], "blocked")
        self.assertEqual(receipt["call"]["name"], "resolve_repair")
        self.assertEqual(json.loads(self.runner.messages[-1]["output"])["state"], "blocked")

    def test_success_for_a_different_repair_or_tool_preserves_the_issue(self):
        self.failed_review()
        error = dict(self.runner.data["active_tool_error"])
        self.corrected_review(task_id="repair-b")
        self.assertEqual(self.runner.data["active_tool_error"], error)
        self.assertEqual(self.runner.data["issue"], error["message"])
        self.runner.read_work_result.return_value = {"state": "completed", "task_id": "repair-a"}
        self.execute("unrelated-tool", "read_work_result", {"reference": "repair-a"})
        self.assertEqual(self.runner.data["active_tool_error"], error)
        self.assertEqual(self.runner.data["issue"], error["message"])

    def test_newer_independent_issue_is_not_cleared_by_successful_review(self):
        self.failed_review()
        error = dict(self.runner.data["active_tool_error"])
        self.runner.data.update(issue="Public report publication is still pending", issue_since_utc="new-issue-time")
        self.corrected_review()
        self.assertEqual(self.runner.data["issue"], "Public report publication is still pending")
        self.assertEqual(self.runner.data["issue_since_utc"], "new-issue-time")
        self.assertEqual(self.runner.data["active_tool_error"], error)

    def test_general_tools_require_the_same_exact_operation_and_success(self):
        arguments = {"command": "inspect exact retained output", "description": "Inspect output"}
        self.runner.run_shell.side_effect = RuntimeError("Reader helper is unavailable")
        self.execute("reader-error", "run_shell", arguments)
        active = dict(self.runner.data["active_tool_error"])
        self.runner.run_shell.side_effect = None
        self.runner.run_shell.return_value = {"exit_code": 0, "output": "Unrelated check passed"}
        self.execute("different-operation", "run_shell", {**arguments, "command": "inspect another output"})
        self.assertEqual(self.runner.data["active_tool_error"], active)
        self.runner.operation_evidence.return_value = "corrected-reader-code"
        self.execute("recovered-operation", "run_shell", arguments)
        self.assertEqual(self.runner.data["issue"], "")
        self.assertNotIn("active_tool_error", self.runner.data)

    def test_waiting_failed_and_nonzero_results_do_not_recover_a_general_tool(self):
        arguments = {"command": "read the retained table", "description": "Read table"}
        self.runner.run_shell.side_effect = ValueError("Reader binding is missing")
        self.execute("reader-error", "run_shell", arguments)
        active = dict(self.runner.data["active_tool_error"])
        self.runner.run_shell.side_effect = None
        for index, result in enumerate((
                {"state": "waiting"}, {"state": "waiting_for_owner"}, {"state": "pending"},
                {"state": "blocked"}, {"state": "error", "error": "Still invalid"},
                {"state": "interrupted"}, {"state": "unknown"}, {"exit_code": 2},
                {"state": "completed", "exit_code": 1}, {"state": "completed", "success": False})):
            with self.subTest(result=result):
                self.runner.operation_evidence.return_value = "attempt-" + str(index)
                self.runner.run_shell.return_value = result
                self.execute("not-recovered-" + str(index), "run_shell", arguments)
                self.assertEqual(self.runner.data["active_tool_error"], active)
                self.assertEqual(self.runner.data["issue"], active["message"])

    def test_replayed_success_receipt_corrects_status_without_reexecution_or_receipt_changes(self):
        _, failed_path = self.failed_review()
        failed_bytes = failed_path.read_bytes()
        call = self.call("completed-before-crash", "resolve_repair", {
            "task_id": "repair-a", "disposition": "accepted", "note": "Reviewed", "original_outcomes": None})
        receipt = {"state": "completed", "call": call, "time": closeout.now(),
                   "result": {"state": "accepted", "task_id": "repair-a", "original_outcomes": []}}
        completed_path = self.receipt_path(call["call_id"])
        closeout.atomic_json(completed_path, receipt)
        completed_bytes = completed_path.read_bytes()
        self.runner.resolve_repair.reset_mock()
        self.runner.resolve_repair.side_effect = AssertionError("Completed call must never be replayed")
        self.runner.pending_tools = [call]
        self.runner.execute_pending()
        self.runner.resolve_repair.assert_not_called()
        self.assertEqual(self.runner.data["issue"], "")
        self.assertEqual(failed_path.read_bytes(), failed_bytes)
        self.assertEqual(completed_path.read_bytes(), completed_bytes)
        self.assertEqual(self.runner.messages[-1]["call_id"], call["call_id"])

    def test_replayed_older_success_does_not_clear_a_later_scoped_error(self):
        self.failed_review()
        self.runner.data["active_tool_error"]["time"] = "2026-12-15T18:00:00+00:00"
        old_error = dict(self.runner.data["active_tool_error"])
        call = self.call("earlier-success", "resolve_repair", {
            "task_id": "repair-a", "disposition": "accepted", "note": "Earlier review", "original_outcomes": None})
        closeout.atomic_json(self.receipt_path(call["call_id"]), {
            "state": "completed", "call": call, "time": "2026-12-15T17:00:00+00:00",
            "result": {"task_id": "repair-a", "state": "accepted"}})
        self.runner.pending_tools = [call]
        self.runner.resolve_repair.reset_mock()
        self.runner.execute_pending()
        self.assertEqual(self.runner.data["active_tool_error"], old_error)
        self.assertEqual(self.runner.data["issue"], old_error["message"])
        self.runner.resolve_repair.assert_not_called()

    def test_completed_error_receipt_restores_tracking_after_a_crash_but_not_over_a_new_issue(self):
        call = self.call("error-before-save", "resolve_repair", {
            "task_id": "repair-a", "disposition": "resolved", "note": "Review", "original_outcomes": None})
        path = self.receipt_path(call["call_id"])
        closeout.atomic_json(path, {"state": "completed", "caught_exception": True, "call": call,
                                    "time": closeout.now(), "result": {"state": "error", "error": "ValueError: Missing outcomes"}})
        original = path.read_bytes()
        self.runner.pending_tools = [call]
        self.runner.execute_pending()
        self.assertEqual(self.runner.data["issue"], "ValueError: Missing outcomes")
        self.assertEqual(self.runner.data["active_tool_error"]["call_id"], call["call_id"])
        self.runner.resolve_repair.assert_not_called()
        self.runner.data["issue"] = "A newer independent budget stop"
        self.runner.pending_tools = [call]
        self.runner.execute_pending()
        self.assertEqual(self.runner.data["issue"], "A newer independent budget stop")
        self.assertEqual(path.read_bytes(), original)

    def test_interruptions_preserve_started_receipt_and_never_clear_or_replay(self):
        arguments = {"command": "inspect retained data", "description": "Inspect"}
        self.runner.run_shell.side_effect = RuntimeError("Reader failed")
        self.execute("first-failure", "run_shell", arguments)
        active = dict(self.runner.data["active_tool_error"])
        self.runner.operation_evidence.return_value = "new-reader-code"
        self.runner.run_shell.side_effect = InterruptedError("Owner stop")
        call = self.call("interrupted-attempt", "run_shell", arguments)
        self.runner.pending_tools = [call]
        with self.assertRaisesRegex(InterruptedError, "Owner stop"):
            self.runner.execute_pending()
        path = self.receipt_path(call["call_id"])
        self.assertEqual(json.loads(path.read_text())["state"], "started")
        self.assertEqual(self.runner.data["active_tool_error"], active)
        self.runner.run_shell.reset_mock()
        self.runner.execute_pending()
        self.runner.run_shell.assert_not_called()
        self.assertEqual(json.loads(path.read_text())["state"], "started")
        self.assertEqual(self.runner.data["active_tool_error"], active)
        self.assertEqual(json.loads(self.runner.messages[-1]["output"])["state"], "interrupted")

    def test_unchanged_failure_loop_guard_still_prevents_execution(self):
        call, path = self.failed_review()
        self.runner.pending_tools = [{**call, "call_id": "same-unchanged-failure"}]
        self.runner.resolve_repair.reset_mock()
        with self.assertRaises(closeout.RepeatedUnchangedFailure):
            self.runner.execute_pending()
        self.runner.resolve_repair.assert_not_called()
        self.assertFalse(self.receipt_path("same-unchanged-failure").exists())


if __name__ == "__main__":
    unittest.main()
