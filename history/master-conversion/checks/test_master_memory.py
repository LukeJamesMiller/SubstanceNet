import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from substancenet_master_memory import (
    CONTEXT_PREFIX, OWNER_UPDATE_PREFIX, OMITTED_LOG_PREFIX,
    ARCHIVED_EXCHANGE_PREFIX, ARCHIVED_OUTPUT_MARKER,
    CompactionBudgetError, CompactionHistoryError,
    compact_master_messages, encoded_message_bytes,
)


def exchange(number, output="checked", *, name="run_shell", extra_call=False):
    items = [dict(type="reasoning", id=f"reasoning-{number}", summary=[],
                  encrypted_content=f"opaque-reasoning-{number}"),
             dict(type="function_call", call_id=f"call-{number}", name=name,
                  arguments=json.dumps({"command": f"inspect source {number}"}))]
    if extra_call:
        items.append(dict(type="function_call", call_id=f"extra-{number}", name=name,
                          arguments='{"command":"read receipt"}'))
    items.append(dict(type="function_call_output", call_id=f"call-{number}",
                      output=json.dumps(dict(state="success", exit_code=0, receipt=f"receipts/{number}.json", output=output))))
    if extra_call:
        items.append(dict(type="function_call_output", call_id=f"extra-{number}", output='{"output":"receipt found"}'))
    return items


class MasterMemoryChecks(unittest.TestCase):
    def setUp(self):
        self.base = [dict(role="system", content="Preserve exact source identities and owner limits."),
                     dict(role="user", content="Build the master; $30 per run and $200 project.")]
        self.context = {"work_memory": {"plan": ["Finish ACS lineage", "Integrate validated receipts"],
                        "completed": ["ACS digest and selector already checked"],
                        "decisions": ["Reuse frozen receipts; do not inspect ACS again"],
                        "next_action": "Write the ACS integration receipt", "evidence": ["acs-bindings.jsonl"]}}
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.archives = []

    def persist(self, block):
        raw = json.dumps(block, ensure_ascii=False).encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        path = self.directory / ("context-exchange-" + digest + ".json")
        path.write_bytes(raw)
        self.archives.append(path)
        return {"reference": str(path), "sha256": digest, "size_bytes": len(raw)}

    def test_retains_many_recent_complete_reasoning_and_multitool_exchanges(self):
        history = self.base + sum((exchange(i, "x" * 9000, extra_call=True) for i in range(12)), [])
        result = compact_master_messages(self.base, history, self.context, 18000)
        self.assertLessEqual(encoded_message_bytes(result), 18000)
        calls = [x["call_id"] for x in result if x.get("type") == "function_call"]
        outputs = [x["call_id"] for x in result if x.get("type") == "function_call_output"]
        self.assertEqual(calls, outputs)
        for i in range(4, 12):
            self.assertIn(f"call-{i}", calls)
            self.assertIn(f"extra-{i}", calls)
            self.assertIn(f"reasoning-{i}", [x.get("id") for x in result])

    def test_huge_single_log_retains_tail_and_success_metadata(self):
        history = self.base + exchange(1, "old line\n" * 60000 + "FINAL: ACS binding succeeded")
        result = compact_master_messages(self.base, history, self.context, 7000)
        output = json.loads(next(x["output"] for x in result if x.get("type") == "function_call_output"))
        self.assertEqual(output["exit_code"], 0)
        self.assertEqual(output["receipt"], "receipts/1.json")
        self.assertIn(OMITTED_LOG_PREFIX, output["output"])
        self.assertTrue(output["output"].endswith("FINAL: ACS binding succeeded"))
        self.assertLessEqual(encoded_message_bytes(result), 7000)

    def test_context_replaced_without_base_growth_and_inputs_unchanged(self):
        history = self.base + exchange(1)
        original = copy.deepcopy(history)
        result = compact_master_messages(self.base, history, self.context, 12000)
        for _ in range(4):
            result = compact_master_messages(self.base, result, self.context, 12000)
        self.assertEqual(history, original)
        self.assertEqual(result[:len(self.base)], self.base)
        contexts = [x["content"] for x in result if isinstance(x.get("content"), str) and x["content"].startswith(CONTEXT_PREFIX)]
        self.assertEqual(len(contexts), 1)
        self.assertEqual(json.loads(contexts[0][len(CONTEXT_PREFIX):]), self.context)

    def test_older_history_cannot_squeeze_out_full_recent_evidence(self):
        recent = sum((exchange(i, "recent result " * 45) for i in range(1, 9)), [])
        baseline = compact_master_messages(self.base, self.base + recent, self.context, 100000)
        older = exchange(0, "historical output " * 100)
        older[0]["encrypted_content"] = "old reasoning " * 200
        result = compact_master_messages(self.base, self.base + older + recent,
                                         self.context, encoded_message_bytes(baseline) + 100)
        self.assertEqual(result[-len(recent):], recent)
        self.assertNotIn("call-0", [x.get("call_id") for x in result])

    def test_keeps_newest_complete_owner_snapshot(self):
        old = dict(role="user", content=OWNER_UPDATE_PREFIX + "workers=2; budget=30")
        new = dict(role="user", content=OWNER_UPDATE_PREFIX + "workers=8; budget=30")
        result = compact_master_messages(self.base, self.base + [old] + exchange(1) + [new] + exchange(2), self.context, 12000)
        self.assertNotIn(old, result)
        self.assertIn(new, result)

    def test_does_not_clip_reasoning_arguments_or_multimodal_results(self):
        block = exchange(1)
        block[-1]["output"] = [{"type": "input_image", "image_url": "data:image/png;base64,opaque"}]
        result = compact_master_messages(self.base, self.base + block, self.context, 12000)
        self.assertEqual(result[-len(block):], block)
        block[0]["encrypted_content"] = "opaque" * 10000
        with self.assertRaises(CompactionBudgetError):
            compact_master_messages(self.base, self.base + block, self.context, 4000)

    def test_binding_context_too_large_is_actionable_and_never_discarded(self):
        with self.assertRaisesRegex(CompactionBudgetError, "instructions were not dropped"):
            compact_master_messages(self.base, self.base + exchange(1), {"binding": "x" * 10000}, 1000)

    def test_orphan_and_incomplete_exchanges_fail_before_api(self):
        with self.assertRaises(CompactionHistoryError):
            compact_master_messages(self.base, self.base + [exchange(1)[-1]], self.context, 12000)
        with self.assertRaises(CompactionHistoryError):
            compact_master_messages(self.base, self.base + exchange(1)[:-1], self.context, 12000)

    def test_legacy_summary_removed_and_unicode_budget_observed(self):
        old = dict(role="user", content="Earlier tool history remains in /private/events. Durable current task progress:\n{}")
        history = self.base + [old] + exchange(1, "数据🧪" * 10000 + "SUCCESS")
        result = compact_master_messages(self.base, history, self.context, 9000)
        self.assertNotIn(old, result)
        self.assertLessEqual(encoded_message_bytes(result), 9000)
        self.assertIn("SUCCESS", result[-1]["output"])

    def test_unknown_structured_output_uses_exact_archive_and_preserves_calls_and_failure(self):
        block = exchange(21, name="repair_results", extra_call=True)
        block[-2]["output"] = json.dumps({"state": "error", "exit_code": 7,
            "tables": [{"native_value": "数据🧪" * 50}] * 700}, ensure_ascii=False)
        history = self.base + block
        original = copy.deepcopy(history)
        result = compact_master_messages(self.base, history, self.context, 5000, persist_exchange=self.persist)
        self.assertLessEqual(encoded_message_bytes(result), 5000)
        self.assertEqual(history, original)
        self.assertEqual(len(self.archives), 1)
        self.assertEqual(json.loads(self.archives[0].read_text()), block)
        calls = [item for item in result if item.get("type") == "function_call"]
        self.assertEqual(calls, [item for item in block if item.get("type") == "function_call"])
        self.assertIn(block[0], result)
        outputs = [item for item in result if item.get("type") == "function_call_output"]
        self.assertEqual([item["call_id"] for item in calls], [item["call_id"] for item in outputs])
        reduced = json.loads(outputs[0]["output"])
        self.assertEqual(reduced["context_compaction"], ARCHIVED_OUTPUT_MARKER)
        self.assertEqual(reduced["result_metadata"], {"state": "error", "exit_code": 7})
        self.assertEqual(reduced["saved_exchange"]["reference"], str(self.archives[0]))
        self.assertEqual(outputs[-1], block[-1])
        self.assertIn("incomplete_excerpt", reduced)

    def test_oversized_encrypted_reasoning_moves_whole_exchange_and_survives_restart(self):
        block = exchange(22)
        block[0]["encrypted_content"] = "opaque-reasoning" * 20000
        block[-1]["output"] = '{"state":"interrupted","exit_code":13}'
        binding = {"role": "developer", "content": "Preserve the original task and its ledger."}
        result = compact_master_messages(self.base, self.base + [binding] + block,
                                         self.context, 5000, persist_exchange=self.persist)
        self.assertIn(binding, result)
        self.assertEqual(result[:len(self.base)], self.base)
        self.assertFalse(any(item.get("type") in {"function_call", "function_call_output", "reasoning"} for item in result))
        self.assertEqual(json.loads(self.archives[0].read_text()), block)
        notice = json.loads(result[-1]["content"][len(ARCHIVED_EXCHANGE_PREFIX):])
        self.assertEqual(notice["calls"][0]["call_id"], "call-22")
        self.assertEqual(notice["calls"][0]["result_metadata"], {"state": "interrupted", "exit_code": 13})
        self.assertIn("do not rerun", notice["note"])
        restart = json.loads(json.dumps(result))
        unexpected_persistence = Mock(side_effect=AssertionError("Do not rearchive an already bounded exchange"))
        repeated = compact_master_messages(self.base, restart, self.context, 5000,
                                           persist_exchange=unexpected_persistence)
        unexpected_persistence.assert_not_called()
        self.assertEqual(repeated, result)

    def test_huge_function_arguments_are_preserved_exactly_without_synthetic_calls(self):
        block = exchange(23, name="write_file")
        block[1]["arguments"] = json.dumps({"path": "existing_reader.py", "content": "source code β\n" * 20000})
        result = compact_master_messages(self.base, self.base + block, self.context, 4000,
                                         persist_exchange=self.persist)
        self.assertLessEqual(encoded_message_bytes(result), 4000)
        self.assertFalse(any(item.get("type") in {"function_call", "function_call_output"} for item in result))
        self.assertEqual(json.loads(self.archives[0].read_text())[1]["arguments"], block[1]["arguments"])
        notice = json.loads(result[-1]["content"][len(ARCHIVED_EXCHANGE_PREFIX):])
        self.assertEqual(notice["calls"][0]["tool_name"], "write_file")

    def test_multimodal_output_is_archived_whole_with_its_original_type(self):
        block = exchange(24, name="inspect_image")
        block[-1]["output"] = [{"type": "input_image", "image_url": "data:image/png;base64," + "a" * 100000}]
        result = compact_master_messages(self.base, self.base + block, self.context, 3500,
                                         persist_exchange=self.persist)
        self.assertLessEqual(encoded_message_bytes(result), 3500)
        self.assertIn(block[0], result)
        self.assertIn(block[1], result)
        self.assertEqual(json.loads(self.archives[0].read_text())[-1]["output"], block[-1]["output"])
        reduced = json.loads(result[-1]["output"])
        self.assertEqual(reduced["context_compaction"], ARCHIVED_OUTPUT_MARKER)
        self.assertNotIn("incomplete_excerpt", reduced)

    def test_insufficient_reference_space_preserves_bindings_and_exact_original(self):
        protected = compact_master_messages(self.base, self.base, self.context, 100000)
        block = exchange(25)
        block[0]["encrypted_content"] = "opaque" * 10000
        history = self.base + block
        original = copy.deepcopy(history)
        with self.assertRaisesRegex(CompactionBudgetError, "durable reference cannot fit"):
            compact_master_messages(self.base, history, self.context,
                                    encoded_message_bytes(protected) + 10, persist_exchange=self.persist)
        self.assertEqual(history, original)
        self.assertEqual(json.loads(self.archives[0].read_text()), block)

    def test_persistence_failure_never_replaces_history(self):
        block = exchange(26)
        block[0]["encrypted_content"] = "opaque" * 10000
        history = self.base + block
        original = copy.deepcopy(history)
        callback = Mock(side_effect=OSError("fixture disk write failure"))
        with self.assertRaisesRegex(CompactionBudgetError, "Could not persist"):
            compact_master_messages(self.base, history, self.context, 4000, persist_exchange=callback)
        self.assertEqual(history, original)
        callback.assert_called_once()
        self.assertEqual(callback.call_args.args[0], block)

    def test_malformed_persistence_receipt_and_incomplete_history_do_not_hide_loss(self):
        block = exchange(27)
        block[0]["encrypted_content"] = "opaque" * 10000
        with self.assertRaisesRegex(CompactionBudgetError, "did not return a durable reference"):
            compact_master_messages(self.base, self.base + block, self.context, 4000,
                                    persist_exchange=lambda value: {"reference": "", "sha256": "f" * 64, "size_bytes": 42})
        callback = Mock()
        with self.assertRaises(CompactionHistoryError):
            compact_master_messages(self.base, self.base + block[:-1], self.context, 4000,
                                    persist_exchange=callback)
        callback.assert_not_called()


if __name__ == "__main__":
    unittest.main()
