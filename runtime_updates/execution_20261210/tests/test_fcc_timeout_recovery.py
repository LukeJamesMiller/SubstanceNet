"""One offline check for the reported stale FCC timeout and its status output."""
from contextlib import redirect_stdout
from copy import deepcopy
from email.message import Message
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "adapters")]
import fcc_paged_download as download
from substancenet_execution_repairs import RepairPolicy
from substancenet_run import print_execution_status


class FCCRecoveryCheck(unittest.TestCase):
    def test_stale_receipt_recovery_and_visible_failure(self):
        address = download.api_address("c67e-jknh") + "?$limit=50000"
        key = "page-000002"
        recorded_time = "2026-12-11T19:11:35.497889+00:00"
        old_history = {"address": address, "attempts": [
            {"started_utc": recorded_time, "ended_utc": recorded_time,
             "status": "failed", "error": "TimeoutError", "http_status": None,
             "bytes": 0} for _ in range(3)] + [
            {"started_utc": recorded_time, "status": "started",
             "http_status": None, "bytes": 0}]}
        with tempfile.TemporaryDirectory() as temporary, \
                patch.object(download.RequestClient, "_wait"), \
                patch.object(download, "build_opener") as opener_factory, \
                patch.object(download.time, "time", return_value=1_800_000_000), \
                redirect_stdout(io.StringIO()):
            directory = Path(temporary)
            receipt = directory / "requests" / (key + ".json")
            saved_page = directory / "pages" / "page-000001.json"
            saved_page.parent.mkdir()
            saved_page.write_bytes(b'[{":id":"already-saved"}]')
            original_page = saved_page.read_bytes()
            cooldown = directory / "shared-cooldown.json"
            download.save_json(cooldown, {"until": 1_800_001_000})
            original_cooldown = cooldown.read_bytes()
            download.save_json(receipt, deepcopy(old_history))

            opener = opener_factory.return_value
            opener.open.side_effect = [TimeoutError(), URLError(TimeoutError()),
                                       TimeoutError(), TimeoutError()]
            client = download.RequestClient(directory, cooldown_path=cooldown)
            with self.assertRaises(download.FCCPageTimeoutError) as raised:
                client.request(address, key)
            self.assertEqual(opener.open.call_count, 4)
            self.assertTrue(all(call.kwargs["timeout"] == 600
                                for call in opener.open.call_args_list))
            history = download.read_json(receipt)
            self.assertEqual(history["attempts"][:3], old_history["attempts"][:3])
            self.assertEqual(history["attempts"][3]["status"], "interrupted")
            self.assertNotIn("ended_utc", history["attempts"][3])
            self.assertEqual(len(history["attempts"]), 8)
            self.assertEqual(len(history["timeout_recovery_windows"]), 1)
            self.assertEqual(saved_page.read_bytes(), original_page)
            self.assertEqual(cooldown.read_bytes(), original_cooldown)
            with self.assertRaises(download.FCCPageTimeoutError):
                download.RequestClient(directory, cooldown_path=cooldown).request(address, key)
            self.assertEqual(opener.open.call_count, 4, "A restart must not grant another window")

            # A second saved request resumes successfully from the same legacy state.
            success_key = "page-000003"
            download.save_json(directory / "requests" / (success_key + ".json"),
                               deepcopy(old_history))
            opener.open.side_effect = None
            response = opener.open.return_value.__enter__.return_value
            response.status = 200
            response.headers = Message()
            response.headers["Content-Type"] = "application/json"
            response.headers["Content-Length"] = "2"
            response.read.side_effect = [b"[]", b""]
            body, received = client.request(address, success_key)
            self.assertEqual((body, received["status"]), (b"[]", "received"))
            success_history = download.read_json(directory / "requests" / (success_key + ".json"))
            self.assertEqual(download.request_attempt_window(success_history), (5, False))
            self.assertEqual(saved_page.read_bytes(), original_page)

            message = "fcc_paged_download.FCCPageTimeoutError: " + str(raised.exception)
            failed = {"id": "fcc-batch-1", "description": "Download FCC batch b0001",
                      "state": "failed", "exit_code": 1,
                      "log_file": str(directory / "batch-1.log"), "message": message}
            sibling = {**failed, "id": "fcc-batch-2",
                       "message": message.replace(key, "page-000007")}
            held = {"id": "fcc-batch-3", "state": "failed",
                    "message": "FCCPageTransportHold: FCC paginated transfer hold: HTTP 429"}
            denied = {"id": "fcc-batch-4", "state": "failed",
                      "message": "FCCPageTransportHold: FCC paginated transfer hold: HTTP 403"}
            plan = {"id": "fcc-recovery-check", "tasks": [
                {"id": failure["id"], "revision": "1", "argv": ["python3",
                 "/runtime/adapters/fcc_paged_pipeline.py", "batch", "--batch", failure["id"]]}
                for failure in [failed, sibling, held, denied]]}
            policy = RepairPolicy(directory / "policy", "recovery-check", lambda *a, **k: None)
            packet = policy.select([failed, sibling, held, denied], plan)
            self.assertIsNotNone(packet)
            self.assertEqual(len(packet["cause_keys"]), 1)
            self.assertEqual(packet["handled_failure_ids"], [failed["id"], sibling["id"]])
            self.assertEqual(policy.held_failures, 2)
            representative = packet["context"]["failed_tasks"][0]
            self.assertEqual(representative["log_file"], failed["log_file"])
            self.assertEqual(representative["recovery_kind"], "fcc_timeout_after_bounded_recovery")

            running = [{"id": "running-" + str(number), "state": "running"}
                       for number in range(6)]
            output = io.StringIO()
            with redirect_stdout(output):
                print_execution_status({"summary": {"tasks": [*running, failed]}})
            text = output.getvalue()
            self.assertLess(text.index("- failed:"), text.index("- running:"))
            self.assertIn("FCCPageTimeoutError", text)
            self.assertIn("exit code: 1", text)
            self.assertIn(failed["log_file"], text)


if __name__ == "__main__":
    unittest.main()
