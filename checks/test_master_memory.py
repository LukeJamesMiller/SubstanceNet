import copy
import json
import unittest

from substancenet_master_memory import (
    CONTEXT_PREFIX, OWNER_UPDATE_PREFIX, OMITTED_LOG_PREFIX,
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


if __name__ == "__main__":
    unittest.main()
