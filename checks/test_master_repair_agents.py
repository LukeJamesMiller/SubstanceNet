"""Focused repair-pool concurrency, accounting and scoped-evidence checks."""
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from substancenet_master_repairs import RepairAgentPool


class Ledger:
    def __init__(self, limit=10):
        self.thread = threading.get_ident()
        self.limit = limit
        self.reserved = {}
        self.finished = []
        self.uncertain = []
        self.rejected = []
        self.calls = []

    def _check_thread(self):
        assert threading.get_ident() == self.thread, "Accounting escaped the supervisor thread"

    def check_available(self):
        self._check_thread()
        if sum(self.reserved.values()) >= self.limit:
            raise RuntimeError("BudgetExceeded")

    def start_request(self, model, role, reservation_usd):
        self._check_thread()
        if sum(self.reserved.values()) + reservation_usd > self.limit:
            raise RuntimeError("BudgetExceeded")
        identifier = "r" + str(len(self.calls) + 1)
        self.calls.append((model, role, identifier))
        self.reserved[identifier] = reservation_usd
        return identifier

    def finish_request(self, identifier, usage, response_id):
        self._check_thread()
        self.reserved.pop(identifier)
        self.finished.append((identifier, response_id))
        return .1

    def reject_request(self, identifier):
        self._check_thread()
        self.reserved.pop(identifier)
        self.rejected.append(identifier)

    def mark_request_uncertain(self, identifier):
        self._check_thread()
        self.uncertain.append(identifier)


def report_response(task_id):
    arguments = {"outcome": "patch_ready", "summary": "Repair " + task_id,
                 "diagnosis": "Observed a source path mismatch", "patch": "--- a/parser.py\n+++ b/parser.py\n@@ -1 +1 @@\n-old\n+new\n",
                 "next_action": "Apply the patch and retry the representative failed table", "evidence": ["work:batch/failure.json"]}
    return SimpleNamespace(id="api-" + task_id, usage={"input_tokens": 100, "output_tokens": 50},
        output=[{"type": "function_call", "name": "report_result", "call_id": "call-" + task_id,
                 "arguments": json.dumps(arguments)}])


class Client:
    def __init__(self, handler):
        self.handler = handler
        self.responses = self
        self.requests = []
        self.arguments = []
        self.lock = threading.Lock()

    def with_options(self, timeout):
        assert timeout == 120
        return self

    def create(self, **kwargs):
        assignment = json.loads(kwargs["input"][1]["content"])
        with self.lock:
            self.requests.append(assignment["task_id"])
            self.arguments.append(kwargs)
        return self.handler(assignment["task_id"])


class RepairAgentTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        root = Path(self.temporary.name)
        self.runner = SimpleNamespace(
            repository=root / "repo", work_directory=root / "work", task_directory=root / "state",
            run_id="existing-master-run", args=SimpleNamespace(input_revision="frozen"),
            settings={"action": "run", "max_workers": 8, "repair_request_seconds": 120,
                      "repair_max_output_tokens": 5000, "repair_max_input_bytes": 120000},
            data={"model_calls": 5, "resources": {"available_bytes": 1024**3}},
            ledger=Ledger(), stop_event=threading.Event(), save=lambda: None,
            runtime=SimpleNamespace(controls=SimpleNamespace(safe_text=lambda value: str(value)),
                budget=SimpleNamespace(estimate_usage_cost=lambda model, usage: 1.0), response_item=lambda item: item))
        for name in ("repository", "work_directory", "task_directory"):
            getattr(self.runner, name).mkdir()
        self.pools = []
        self.gates = []

    def tearDown(self):
        for gate in self.gates:
            gate.set()
        for pool in self.pools:
            pool.close()
        self.temporary.cleanup()

    def pool(self, handler=report_response):
        self.runner.client = Client(handler)
        pool = RepairAgentPool(self.runner, model="installed-model")
        self.pools.append(pool)
        return pool

    def wait_until(self, predicate, pump=None):
        deadline = time.monotonic() + 3
        while not predicate() and time.monotonic() < deadline:
            if pump:
                pump()
            time.sleep(.005)
        self.assertTrue(predicate())

    def test_parallel_requests_share_budget_and_main_thread_settlement(self):
        gate = threading.Event()
        self.gates.append(gate)
        def handler(task_id):
            gate.wait(3)
            return report_response(task_id)
        pool = self.pool(handler)
        for number in range(4):
            pool.start_task("repair-" + str(number), "Fix held source", "Inspect the observed defect")
        pool.tick()
        self.wait_until(lambda: len(self.runner.client.requests) == 3)
        self.assertEqual(pool.snapshot()["active"], 3)
        self.assertEqual(pool.snapshot()["queued"], 1)
        self.assertEqual(len(self.runner.ledger.reserved), 3)
        self.assertEqual(self.runner.data["model_calls"], 8)
        self.assertTrue(all(call[:2] == ("installed-model", "parquet_master_repair") for call in self.runner.ledger.calls))
        gate.set()
        self.wait_until(lambda: pool.snapshot()["ready"] == 3, lambda: pool.tick(admit=False))
        self.assertFalse(self.runner.ledger.reserved)
        self.assertEqual(len(self.runner.ledger.finished), 3)
        self.assertEqual(len(pool.results()), 3)
        self.assertTrue(Path(pool.results()[0]["patch_path"]).is_file())
        self.assertFalse((self.runner.repository / "parser.py").exists())

    def test_global_model_call_limit_is_rechecked_for_each_child(self):
        pool = self.pool()
        self.runner.settings["max_model_calls"] = 6
        for number in range(3):
            pool.start_task("cap-" + str(number), "Fix a reader", "Inspect the concrete failure")
        pool.tick()
        self.assertEqual(len(self.runner.ledger.calls), 1)
        self.assertEqual(self.runner.data["model_calls"], 6)
        self.assertEqual(pool.snapshot()["queued"], 2)

    def test_shared_reservations_prevent_parallel_overspend(self):
        self.runner.ledger.limit = 1.5
        gate = threading.Event()
        self.gates.append(gate)
        def handler(task_id):
            gate.wait(3)
            return report_response(task_id)
        pool = self.pool(handler)
        for number in range(3):
            pool.start_task("budget-" + str(number), "Fix a reader", "Inspect a concrete failure")
        pool.tick()
        self.assertEqual(len(self.runner.ledger.calls), 1)
        self.assertEqual(pool.snapshot()["queued"], 2)
        self.assertIn("Shared budget admission", pool.tasks["budget-1"]["reason"])

    def test_stop_settles_uncertain_request_without_releasing_or_replaying(self):
        gate = threading.Event()
        self.gates.append(gate)
        def handler(task_id):
            gate.wait(3)
            raise TimeoutError("API transport timed out")
        pool = self.pool(handler)
        pool.start_task("uncertain", "Fix a reader", "Inspect a concrete failure")
        pool.tick()
        self.wait_until(lambda: len(self.runner.client.requests) == 1)
        self.runner.stop_event.set()
        gate.set()
        pool.close()
        self.assertEqual(self.runner.ledger.uncertain, ["r1"])
        self.assertEqual(self.runner.ledger.reserved, {"r1": 1.0})
        self.assertEqual(pool.snapshot()["blocked"], 1)
        restarted = RepairAgentPool(self.runner, model="installed-model")
        self.pools.append(restarted)
        restarted.tick()
        self.assertEqual(len(self.runner.ledger.calls), 1)
        self.assertEqual(restarted.snapshot()["blocked"], 1)

    def test_result_restart_redelivers_without_new_model_request(self):
        pool = self.pool()
        pool.start_task("ready", "Fix source selectors", "Inspect a path mismatch")
        pool.tick()
        self.wait_until(lambda: pool.snapshot()["ready"] == 1, lambda: pool.tick(admit=False))
        self.assertEqual(len(pool.results(consume=True)), 1)
        self.assertEqual(pool.results(consume=True), [])
        self.assertEqual(len(pool.results(consume=False)), 1)
        pool.close()
        restarted = RepairAgentPool(self.runner, model="installed-model")
        self.pools.append(restarted)
        self.assertEqual(len(restarted.results()), 1)
        with self.assertRaisesRegex(ValueError, "original-job outcomes"):
            restarted.acknowledge("ready", "resolved", "Applied and checked the affected reader")
        restarted.acknowledge("ready", "accepted", "Accepted the checked code; original retry remains pending")
        restarted.tick()
        self.assertEqual(len(self.runner.ledger.calls), 1)
        self.assertEqual(restarted.snapshot()["ready"], 0)

    def test_read_tools_progress_and_attempt_limit_returns_findings(self):
        self.runner.ledger.limit = 100
        (self.runner.repository / "reader.py").write_text("source selector code")
        calls = []
        def handler(task_id):
            calls.append(task_id)
            if len(calls) == 12:
                return report_response(task_id)
            return SimpleNamespace(id="read-" + str(len(calls)), usage={"input_tokens": 10, "output_tokens": 10},
                output=[{"type": "function_call", "name": "read_text", "call_id": "read-" + str(len(calls)),
                         "arguments": json.dumps({"root": "repository", "path": "reader.py", "start_byte": 0, "max_bytes": 100})}])
        pool = self.pool(handler)
        pool.start_task("bounded", "Fix a reader", "Use the observed source selector", max_calls=12)
        self.wait_until(lambda: pool.snapshot()["ready"] == 1, pool.tick)
        self.assertEqual(len(self.runner.client.requests), 12)
        final = self.runner.client.arguments[-1]
        self.assertEqual(final["tool_choice"], {"type": "function", "name": "report_result"})
        self.assertEqual([tool["name"] for tool in final["tools"]], ["report_result"])
        self.assertFalse(any("completed eight model calls" in str(item) for item in self.runner.client.arguments[8]["input"]))
        self.assertTrue(any("source selector code" in str(item) for item in self.runner.client.arguments[1]["input"]))
        pool.tick()
        self.assertEqual(len(self.runner.client.requests), 12)

    def test_engineering_tasks_have_no_automatic_attempt_cap(self):
        pool = self.pool()
        pool.start_task("engineering", "Implement a reader", "Edit and execute the needed check")
        task = pool.tasks["engineering"]
        self.assertIsNone(task['max_calls'])
        task['model_calls'] = 12
        pool.tick()
        self.wait_until(lambda: pool.snapshot()['ready'] == 1, lambda: pool.tick(admit=False))
        self.assertEqual(len(self.runner.ledger.calls), 1)
        self.assertNotIn('tool_choice', self.runner.client.arguments[-1])

    def test_workspace_edit_execute_export_preserves_production_and_hides_credentials(self):
        pool = self.pool()
        source = self.runner.repository / 'reader.py'
        source.write_text('VALUE = "old"\n')
        pool.start_task('workspace', 'Repair a parser', 'Produce a checked patch')
        task = pool.tasks['workspace']
        pool._prepare_workspace(task, ['reader.py'])
        pool._write_workspace_file(task, 'reader.py', 'VALUE = "new"\n')
        pool._write_workspace_file(task, 'check_reader.py',
            'import os\nfrom reader import VALUE\nassert VALUE == "new"\n'
            'assert "OPENAI_API_KEY" not in os.environ\nprint("fixture passed")\n')
        call = {'name': 'run_workspace_command', 'call_id': 'workspace-check',
                'arguments': json.dumps({'command': 'python check_reader.py',
                    'description': 'Check the corrected reader', 'timeout_seconds': 10})}
        task['pending_tools'] = [call]
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'synthetic-test-secret'}):
            pool._tools(task)
        self.assertEqual(task['state'], 'executing')
        self.assertEqual(pool.snapshot()['executing_checks'], 1)
        self.wait_until(lambda: task['state'] == 'queued', lambda: pool.tick(admit=False))
        self.assertEqual(task['executed_checks'][-1]['exit_code'], 0)
        self.assertEqual(len(self.runner.ledger.calls), 0)
        pool._result(task, {'outcome': 'patch_ready', 'summary': 'Reader fix with actual check',
                            'diagnosis': 'Fixture reproduces the defect', 'patch': '',
                            'next_action': 'Supervisor applies and retries the original', 'evidence': []})
        result = pool.results()[0]
        self.assertTrue(result['verified_by_child'])
        self.assertIn('-VALUE = "old"', result['patch'])
        self.assertIn('+VALUE = "new"', result['patch'])
        self.assertEqual(source.read_text(), 'VALUE = "old"\n')
        self.assertFalse((self.runner.repository / 'check_reader.py').exists())
        checked = subprocess.run(['git', 'apply', '--check', result['patch_path']], cwd=self.runner.repository,
                                  capture_output=True, text=True)
        self.assertEqual(checked.returncode, 0, checked.stderr)

    def test_workspace_paths_cannot_replace_shared_controls_or_escape(self):
        pool = self.pool()
        pool.start_task('paths', 'Edit a reader', 'Use private files')
        task = pool.tasks['paths']
        for relative in ('../reader.py', 'master_controls.json', 'snapshots/data.csv', '.env', '/tmp/reader.py'):
            with self.assertRaises(ValueError):
                pool._write_workspace_file(task, relative, 'fixture')
        (pool._workspace(task) / 'escape').symlink_to(self.runner.repository, target_is_directory=True)
        with self.assertRaises(ValueError):
            pool._write_workspace_file(task, 'escape/reader.py', 'fixture')

    def test_reviewed_findings_remain_retrievable_and_followup_keeps_charges(self):
        pool = self.pool()
        pool.start_task('blocked-source', 'Repair source', 'Inspect exact preserved evidence',
                        evidence={'family': 'row-29-csv', 'sample_task_id': 'original'})
        task = pool.tasks['blocked-source']
        pool._result(task, {'outcome': 'blocked', 'summary': 'Missing scoped input', 'diagnosis': 'Path is known',
                            'patch': '', 'next_action': 'Use newly supplied receipt', 'evidence': ['work:receipt.json']})
        pool.acknowledge('blocked-source', 'blocked', 'Receipt not yet established')
        self.assertEqual(pool.results(), [])
        self.assertEqual(pool.results(include_reviewed=True)[0]['summary'], 'Missing scoped input')
        before = self.runner.data['model_calls']
        followup = pool.followup('blocked-source', 'Apply the exact recovered receipt', 'New preservation receipt supplied')
        self.assertEqual(pool.tasks[followup['task_id']]['follows_task_id'], 'blocked-source')
        self.assertEqual(self.runner.data['model_calls'], before)
        self.assertEqual(pool.tasks['blocked-source']['result']['summary'], 'Missing scoped input')
        self.assertEqual(pool.tasks[followup['task_id']]['assignment']['evidence']['original_evidence']['sample_task_id'], 'original')

    def test_resolved_repairs_cannot_claim_unrelated_or_partial_original_scope(self):
        pool = self.pool()
        jobs = [{'family': 'row-29-csv', 'task_id': 'original-a'},
                {'family': 'row-29-csv', 'task_id': 'original-b'}]
        pool.start_task('scoped', 'Repair two original tasks', 'Use their exact receipts', original_jobs=jobs)
        task = pool.tasks['scoped']
        with patch('substancenet_master_reconcile.verify_original_outcomes', return_value=jobs) as verifier:
            with self.assertRaisesRegex(ValueError, 'exactly the original jobs'):
                pool.acknowledge('scoped', 'resolved', 'An unrelated job works',
                    original_outcomes=[{'family': 'row-46-zip-csv', 'task_id': 'prior-success'}])
            with self.assertRaisesRegex(ValueError, 'exactly the original jobs'):
                pool.acknowledge('scoped', 'resolved', 'Only one original finished', original_outcomes=jobs[:1])
            self.assertEqual(verifier.call_count, 0)
            pool.acknowledge('scoped', 'resolved', 'Both named original jobs finished', original_outcomes=jobs)
            verifier.assert_called_once_with(self.runner.work_directory, jobs)
        self.assertEqual(task['state'], 'resolved')
        pool.start_task('engineering-only', 'Fix a helper', 'Implement and check the code')
        with self.assertRaisesRegex(ValueError, 'no declared original-job scope'):
            pool.acknowledge('engineering-only', 'resolved', 'Unrelated conversion already succeeded', original_outcomes=jobs)
        next_task = pool.followup('scoped', 'Use the new receipt', 'Concrete input receipt is now available', original_jobs=jobs[:1])
        self.assertEqual(pool.tasks[next_task['task_id']]['original_jobs'], jobs[:1])

    def test_child_compaction_keeps_multiple_complete_recent_exchanges(self):
        pool = self.pool()
        pool.start_task("memory", "Fix a reader", "Retain the inspected evidence")
        task = pool.tasks["memory"]
        self.runner.settings["repair_max_input_bytes"] = 50000
        for number in range(8):
            task["messages"].extend([
                {"type": "function_call", "name": "read_text", "call_id": "read-" + str(number), "arguments": "{}"},
                {"type": "function_call_output", "call_id": "read-" + str(number), "output": "evidence " + str(number) + "x" * 12000}])
        pool._compact(task)
        calls = {item["call_id"] for item in task["messages"] if item.get("type") == "function_call"}
        outputs = {item["call_id"] for item in task["messages"] if item.get("type") == "function_call_output"}
        self.assertEqual(calls, outputs)
        self.assertGreaterEqual(len(calls), 2)
        self.assertIn("read-7", calls)
        self.assertLessEqual(len(json.dumps(task["messages"]).encode()), 50000)

    def test_evidence_tools_are_bounded_read_only_and_scoped(self):
        pool = self.pool()
        pool.start_task("scope", "Inspect catalog", "Use only the needed rows")
        task = pool.tasks["scope"]
        (self.runner.repository / "reader.py").write_text("x" * 30000)
        evidence = pool._read_text(task, "repository", "reader.py", 0, 24000)
        self.assertEqual(len(evidence["text"]), 24000)
        self.assertTrue(evidence["more"])
        for relative in ("../outside", ".env", ".git/config"):
            with self.assertRaises(ValueError):
                pool._path("repository", relative)
        (self.runner.repository / "escape").symlink_to(self.runner.task_directory, target_is_directory=True)
        with self.assertRaises(ValueError):
            pool._path("repository", "escape/tasks.json")
        database_path = self.runner.work_directory / "catalog.sqlite3"
        with sqlite3.connect(database_path) as database:
            database.execute("CREATE TABLE rows (identity TEXT, source_row INTEGER)")
            database.executemany("INSERT INTO rows VALUES (?, ?)", [("a", 29), ("b", 29), ("c", 5)])
        result = pool._query_sqlite("work", "catalog.sqlite3", "SELECT identity FROM rows WHERE source_row=?", [29], 1)
        self.assertEqual(result["rows"], [["a"]])
        self.assertTrue(result["truncated"])
        with self.assertRaises(sqlite3.DatabaseError):
            pool._query_sqlite("work", "catalog.sqlite3", "DELETE FROM rows", [], 1)
        with self.assertRaises(sqlite3.DatabaseError):
            pool._query_sqlite("work", "catalog.sqlite3", "ATTACH DATABASE ':memory:' AS extra", [], 1)
        with sqlite3.connect(database_path) as database:
            self.assertEqual(database.execute("SELECT COUNT(*) FROM rows").fetchone()[0], 3)

    def test_large_catalog_cells_allow_small_selectors_and_bounded_replies(self):
        pool = self.pool()
        database_path = self.runner.work_directory / "large-catalog.sqlite3"
        payload = json.dumps({"selector": "snapshots/cms/manifest.json", "members": "x" * 250000})
        with sqlite3.connect(database_path) as database:
            database.execute("CREATE TABLE records (identity TEXT, payload TEXT)")
            database.execute("INSERT INTO records VALUES (?, ?)", ("table-29", payload))
        result = pool._query_sqlite("work", "large-catalog.sqlite3",
            "SELECT json_extract(payload,'$.selector'), substr(payload,1,80) FROM records WHERE identity=?", ["table-29"], 1)
        self.assertEqual(result["rows"], [["snapshots/cms/manifest.json", payload[:80]]])
        self.assertFalse(result["truncated"])
        full = pool._query_sqlite("work", "large-catalog.sqlite3",
            "SELECT payload FROM records WHERE identity=?", ["table-29"], 1)
        self.assertEqual(len(full["rows"]), 1)
        self.assertTrue(full["truncated"])
        self.assertEqual(full["clipped_fields"][0]["original_bytes"], len(payload.encode()))
        self.assertTrue(payload.startswith(full["rows"][0][0]))
        self.assertLessEqual(len(json.dumps(full, ensure_ascii=False).encode()), 24000)

    def test_frozen_metadata_reads_local_pinned_object_after_worktree_removal(self):
        pool = self.pool()
        pool.start_task("frozen-manifest", "Inspect the preserved manifest", "Use frozen evidence")
        task = pool.tasks["frozen-manifest"]
        manifest = self.runner.repository / "snapshots/cms/manifest.json"
        manifest.parent.mkdir(parents=True)
        content = json.dumps({"original_artifact": "a.csv", "selector": "source/path"})
        manifest.write_text(content)
        command = ["git", "-C", str(self.runner.repository)]
        subprocess.run(command + ["init", "-q"], check=True, capture_output=True)
        subprocess.run(command + ["add", "snapshots/cms/manifest.json"], check=True, capture_output=True)
        subprocess.run(command + ["-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                  "commit", "-qm", "Frozen fixture"], check=True, capture_output=True)
        revision = subprocess.run(command + ["rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        self.runner.args.input_revision = revision
        manifest.unlink()
        with self.assertRaises(FileNotFoundError):
            pool._read_text(task, "repository", "snapshots/cms/manifest.json", 0, 16)
        result = pool._read_frozen_text(task, "snapshots/cms/manifest.json", 5, 16)
        self.assertEqual(result["text"], content[5:21])
        self.assertEqual(result["input_revision"], revision)
        self.assertEqual(task["observed_files"]["frozen:snapshots/cms/manifest.json"]["input_revision"], revision)
        self.assertTrue(result["more"])
        self.assertFalse(manifest.exists())
        for name in ("../manifest.json", "credentials.json", ".env", "snapshots/token.txt"):
            with self.assertRaises(ValueError):
                pool._read_frozen_text(task, name, 0, 16)
        self.runner.args.input_revision = "main"
        with self.assertRaises(ValueError):
            pool._read_frozen_text(task, "snapshots/cms/manifest.json", 0, 16)

    def test_oversized_frozen_metadata_is_reported_before_payload_read(self):
        pool = self.pool()
        pool.start_task("large-manifest", "Inspect a manifest", "Use indexed metadata when large")
        self.runner.args.input_revision = "1" * 40
        with patch("substancenet_master_repairs.subprocess.run", return_value=SimpleNamespace(
                returncode=0, stdout=str(8 * 2**20 + 1).encode())) as git_read:
            with self.assertRaisesRegex(ValueError, "8 MiB"):
                pool._read_frozen_text(pool.tasks["large-manifest"], "snapshots/cms/manifest.json", 0, 100)
        self.assertEqual(git_read.call_count, 1)
        self.assertIn("protocol.allow=never", git_read.call_args.args[0])
        self.assertEqual(git_read.call_args.kwargs["env"]["GIT_NO_LAZY_FETCH"], "1")


if __name__ == "__main__":
    unittest.main()
