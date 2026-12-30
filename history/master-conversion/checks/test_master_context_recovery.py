"""Exercise real private archive/read/restart behavior without API requests."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from substancenet_master import MasterTaskRunner
from substancenet_master_history import ActionHistory
from substancenet_master_memory import CompactionBudgetError, CompactionHistoryError, encoded_message_bytes


class MasterContextRecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        runner = self.runner = MasterTaskRunner.__new__(MasterTaskRunner)
        runner.task_directory = self.root
        runner.journal_path = self.root / "conversation.json"
        runner.event_path = self.root / "events.jsonl"
        runner.settings = {"repair_max_input_bytes": 5000}
        runner.base_messages = [{"role": "developer", "content": "Preserve the run, charges and original records."},
                                {"role": "user", "content": "Finish the source-native Parquet master."}]
        runner.data = {"run_id": "retained-run", "work_memory": {"next_action": "Integrate the retained repair"},
                       "spending": {"run_usd": 33.68, "project_usd": 33.68, "run_reserved_usd": .81}}
        runner.pending_tools = []
        runner.action_history = ActionHistory(self.root)
        self.addCleanup(runner.action_history.close)
        runner.log = Mock()
        runner.save = Mock()
        self.exchange = [
            {"type": "reasoning", "id": "retained-reasoning", "summary": [], "encrypted_content": "opaque" * 20000},
            {"type": "function_call", "call_id": "retained-call", "name": "repair_results", "arguments": '{"task_id":"bea"}'},
            {"type": "function_call_output", "call_id": "retained-call", "output": json.dumps({"state": "ready", "patch": "source code" * 2000})},
        ]
        runner.messages = deepcopy(runner.base_messages + self.exchange)

    def test_exact_exchange_is_private_readable_and_compacted_journal_survives_restart(self):
        runner = self.runner
        spending = deepcopy(runner.data["spending"])
        runner.compact_messages()
        self.assertLessEqual(encoded_message_bytes(runner.messages), 5000)
        self.assertEqual(runner.messages[:2], runner.base_messages)
        self.assertEqual(runner.data["spending"], spending)
        archive = runner.data["context_archive"]
        path = Path(archive["reference"])
        raw = path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), archive["sha256"])
        self.assertEqual(len(raw), archive["size_bytes"])
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(raw)["messages"], self.exchange)
        result = runner.read_work_result(path.name, 0, 1000)
        self.assertEqual(result["evidence_kind"], "completed_context_exchange")
        self.assertTrue(result["has_more"])
        self.assertLessEqual(len(result["content"].encode()), 1000)
        saved = json.loads(runner.journal_path.read_text())
        self.assertEqual(saved["messages"], runner.messages)
        self.assertEqual(saved["pending_tools"], [])
        runner.messages = saved["messages"]
        runner.compact_messages()
        self.assertEqual(len(list(self.root.glob("context-exchange-*.json"))), 1)
        self.assertEqual(runner.pending_tools, [])
        self.assertEqual(runner.data["spending"], spending)

    def test_failed_archive_write_keeps_original_conversation(self):
        original = deepcopy(self.runner.messages)
        with patch("substancenet_master.atomic_json", side_effect=OSError("fixture disk full")):
            with self.assertRaises(CompactionBudgetError):
                self.runner.compact_messages()
        self.assertEqual(self.runner.messages, original)
        self.assertFalse(self.runner.journal_path.exists())
        self.runner.save.assert_not_called()

    def test_incomplete_exchange_cannot_be_archived_as_completed(self):
        self.runner.messages.pop()
        original = deepcopy(self.runner.messages)
        with self.assertRaises(CompactionHistoryError):
            self.runner.compact_messages()
        self.assertEqual(self.runner.messages, original)
        self.assertFalse(list(self.root.glob("context-exchange-*.json")))

    def test_existing_content_archive_is_reused_without_rewriting_it(self):
        first = self.runner._persist_context_exchange(self.exchange)
        path = Path(first["reference"])
        before = path.stat().st_mtime_ns
        second = self.runner._persist_context_exchange(deepcopy(self.exchange))
        self.assertEqual(first, second)
        self.assertEqual(path.stat().st_mtime_ns, before)


if __name__ == "__main__":
    unittest.main()
