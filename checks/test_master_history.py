import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from substancenet_master_history import ActionHistory, ActionHistoryError, MAX_READ_BYTES


class MasterActionHistoryChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.history = ActionHistory(self.directory)

    def tearDown(self):
        self.history.close()
        self.temp.cleanup()

    def receipt(self, number, output="ACS dependency binding already verified", state="completed", exit_code=0):
        call_id = f"call-{number}"
        path = self.directory / ("tool-" + hashlib.sha256(call_id.encode()).hexdigest()[:24] + ".json")
        value = dict(state=state, time=f"2026-12-15T13:{number:02d}:00+00:00",
                     call=dict(call_id=call_id, name="run_shell", arguments=json.dumps(
                         dict(command=f"inspect source {number}", description=f"Inspect ACS binding {number}"))),
                     result=dict(exit_code=exit_code, output=output))
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        return path

    def test_recovers_successful_evidence_after_transcript_is_gone(self):
        path = self.receipt(1, "ACS input hashes match frozen publication receipt; next action is integrate.")
        self.history.import_recent_receipts(self.directory)
        self.history.close()
        self.history = ActionHistory(self.directory)
        results = self.history.search("ACS frozen")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["command_exit_code"], 0)
        self.assertEqual(results[0]["evidence_kind"], "tool_execution_receipt")
        self.assertNotIn("scientific_complete", results[0])
        self.assertEqual(self.history.read("call-1")["content"], path.read_text())

    def test_one_time_import_and_direct_record_are_idempotent(self):
        path = self.receipt(1)
        first = self.history.import_recent_receipts(self.directory)
        self.assertEqual(first["indexed"], 1)
        with patch.object(Path, "glob", side_effect=AssertionError("Old receipt directory was rescanned")):
            self.assertEqual(self.history.import_recent_receipts(self.directory)["state"], "already_imported")
        self.assertEqual(self.history.record(path)["state"], "unchanged")
        self.history.record(self.receipt(2))
        self.assertEqual(len(self.history.recent_summary()), 2)

    def test_results_and_import_are_bounded_and_deterministic(self):
        for i in range(10):
            path = self.receipt(i)
            os.utime(path, ns=(1_000_000_000 + i, 1_000_000_000 + i))
        result = self.history.import_recent_receipts(self.directory, limit=4)
        self.assertEqual(result["considered"], 4)
        self.assertEqual([x["call_id"] for x in self.history.search("ACS")], ["call-9", "call-8", "call-7", "call-6"])
        with self.assertRaises(ValueError):
            self.history.search("ACS", limit=7)

    def test_large_result_index_is_bounded_but_full_receipt_can_be_paged(self):
        path = self.receipt(1, "large log " * 40000 + "FINAL EVIDENCE: ACS receipt exists")
        self.history.record(path)
        row = self.history.connection.execute("SELECT search_text,summary_json FROM actions").fetchone()
        self.assertLessEqual(len(row[0].encode()), 65536)
        self.assertLess(len(row[1].encode()), 5000)
        result = self.history.search("FINAL EVIDENCE")[0]
        self.assertTrue(result["indexed_text_shortened"])
        size = path.stat().st_size
        chunk = self.history.read(result["receipt_reference"], start_byte=size-2000, max_bytes=MAX_READ_BYTES)
        self.assertIn("FINAL EVIDENCE", chunk["content"])
        self.assertFalse(chunk["has_more"])
        self.assertEqual(chunk["content"].encode(), path.read_bytes()[chunk["start_byte"]:chunk["next_byte"]])

    def test_utf8_paging_is_exact_and_never_exceeds_requested_bytes(self):
        path = self.receipt(1, "数据🧪" * 100)
        self.history.record(path)
        next_byte, chunks = 0, []
        while True:
            chunk = self.history.read("call-1", next_byte, max_bytes=61)
            self.assertLessEqual(len(chunk["content"].encode()), 61)
            self.assertGreater(chunk["next_byte"], next_byte)
            chunks.append(chunk["content"])
            next_byte = chunk["next_byte"]
            if not chunk["has_more"]:
                break
        self.assertEqual("".join(chunks), path.read_text())

    def test_shortened_argument_index_is_disclosed_even_for_small_receipts(self):
        path = self.receipt(1)
        receipt = json.loads(path.read_text())
        receipt["call"]["arguments"] = json.dumps({"description": "Inspect ACS binding", "command": "x" * 20000})
        path.write_text(json.dumps(receipt))
        self.assertLess(path.stat().st_size, 65536)
        self.history.record(path)
        self.assertTrue(self.history.search("ACS")[0]["indexed_text_shortened"])

    def test_old_unindexed_receipt_remains_readable_by_call_identity(self):
        old = self.receipt(1)
        new = self.receipt(2)
        os.utime(old, ns=(1, 1))
        os.utime(new, ns=(2, 2))
        self.history.import_recent_receipts(self.directory, limit=1)
        self.assertEqual(len(self.history.recent_summary()), 1)
        self.assertEqual(self.history.read("call-1")["content"], old.read_text())

    def test_incomplete_receipts_and_arbitrary_file_reads_are_not_accepted(self):
        self.assertEqual(self.history.record(self.receipt(1, state="started"))["state"], "not_indexed")
        self.assertEqual(self.history.recent_summary(), [])
        with self.assertRaises(ActionHistoryError):
            self.history.read("../private-configuration.json")
        with self.assertRaises(ValueError):
            self.history.read("call-1", max_bytes=MAX_READ_BYTES + 1)


if __name__ == "__main__":
    unittest.main()
