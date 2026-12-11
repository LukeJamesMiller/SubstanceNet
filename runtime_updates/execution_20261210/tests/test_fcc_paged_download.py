import gzip
import hashlib
from concurrent.futures import ThreadPoolExecutor
from http.client import IncompleteRead
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from email.message import Message
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "adapters"))
import fcc_paged_download as download

FIXTURES = Path(__file__).parent / "fixtures/fcc_api_reference"
RELEASE = {"id": "9r8r-g7ut", "observation_date": "2017-06-01",
           "title": "Fixed Broadband Deployment Data: June, 2017 Status V1",
           "bulk_csv": "https://opendata.fcc.gov/api/v3/views/9r8r-g7ut/export.csv?accessType=DOWNLOAD"}


class FakeClient:
    calls = []
    fail_page = None
    changed_revision = False
    changed_final_count = False
    def __init__(self, directory):
        self.directory = directory
    def request(self, address, key, **kwargs):
        self.calls.append((key, address))
        if key.startswith("metadata"):
            body = json.loads((FIXTURES / "metadata.json").read_text())
            if self.changed_revision:
                body["rowsUpdatedAt"] += 1
            body = json.dumps(body).encode()
        elif key.startswith("record-count"):
            body = b'[{"rows":"5"}]' if key.endswith("finish") and self.changed_final_count else b'[{"rows":"4"}]'
        else:
            if key == self.fail_page:
                raise download.FCCPageTransportHold("FCC paginated transfer hold: fixture reset")
            number = int(key.rsplit("-", 1)[1])
            body = (FIXTURES / ("first_page.json" if number == 1 else "second_page.json")).read_bytes()
        if "response_validator" in kwargs:
            kwargs["response_validator"](body)
        return body, {"http_status": 200, "content_encoding": "identity", "bytes": len(body),
                      "started_utc": "2026-12-10T22:00:00+00:00", "ended_utc": "2026-12-10T22:00:01+00:00"}


class PageDownloadTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.args = SimpleNamespace(workspace=self.root / "fcc-9r8r-g7ut")
        self.args.workspace.mkdir()
        FakeClient.calls = []
        FakeClient.fail_page = None
        FakeClient.changed_revision = False
        FakeClient.changed_final_count = False
        self.patches = [patch.object(download, "RequestClient", FakeClient),
                        patch.object(download, "PAGE_SIZE", 2),
                        patch.object(download.shutil, "disk_usage", return_value=SimpleNamespace(free=100_000_000_000))]
        for item in self.patches:
            item.start()
        self.addCleanup(self.temporary.cleanup)
        for item in reversed(self.patches):
            self.addCleanup(item.stop)

    def test_real_publisher_pages_preserve_values_and_opaque_order(self):
        directory, manifest = download.download_pages(self.args, RELEASE)
        self.assertEqual((manifest["rows"], manifest["expected_rows"], manifest["status"]), (4, 4, "complete"))
        self.assertEqual(len(manifest["fields"]), 17)
        ids = []
        for page, fixture in zip(manifest["pages"], ("first_page.json", "second_page.json")):
            saved = gzip.decompress((directory / page["file"]).read_bytes())
            self.assertEqual(saved, (FIXTURES / fixture).read_bytes())
            self.assertEqual(hashlib.sha256(saved).hexdigest(), page["decoded_sha256"])
            records = json.loads(saved)
            ids.extend(row[":id"] for row in records)
            self.assertTrue(all(isinstance(row["blockcode"], str) for row in records))
        self.assertNotEqual(ids, sorted(ids))
        second_address = next(address for key, address in FakeClient.calls if key == "page-000002")
        self.assertIn("%24where=%3Aid+%3E+%27row-kbca_hrp4_8in6%27", second_address)
        self.assertNotIn("%2A", FakeClient.calls[2][1])

    def test_interrupted_download_resumes_only_missing_page(self):
        FakeClient.fail_page = "page-000002"
        with self.assertRaises(download.FCCPageTransportHold):
            download.download_pages(self.args, RELEASE)
        state = download.read_json(self.args.workspace / "api-pages-v1/state.json")
        self.assertEqual(state["rows"], 2)
        FakeClient.calls = []
        FakeClient.fail_page = None
        _, state = download.download_pages(self.args, RELEASE)
        self.assertEqual(state["rows"], 4)
        self.assertEqual([key for key, _ in FakeClient.calls],
                         ["metadata-start", "page-000002", "metadata-finish", "record-count-finish"])

    def test_completed_acquisition_needs_no_network(self):
        download.download_pages(self.args, RELEASE)
        FakeClient.calls = []
        _, state = download.download_pages(self.args, RELEASE)
        self.assertEqual(state["status"], "complete")
        self.assertEqual(FakeClient.calls, [])

    def test_page_receipt_survives_interruption_before_state_checkpoint(self):
        original = download.save_json
        interrupted = False
        def save(path, document):
            nonlocal interrupted
            if Path(path).name == "state.json" and document.get("rows") == 2 and not interrupted:
                interrupted = True
                raise InterruptedError("fixture checkpoint interruption")
            return original(path, document)
        with patch.object(download, "save_json", side_effect=save):
            with self.assertRaises(InterruptedError):
                download.download_pages(self.args, RELEASE)
        FakeClient.calls = []
        _, state = download.download_pages(self.args, RELEASE)
        self.assertEqual(state["rows"], 4)
        self.assertNotIn("page-000001", [key for key, _ in FakeClient.calls])

    def test_source_change_stops_before_new_pages(self):
        FakeClient.fail_page = "page-000002"
        with self.assertRaises(download.FCCPageTransportHold):
            download.download_pages(self.args, RELEASE)
        FakeClient.calls = []
        FakeClient.changed_revision = True
        with self.assertRaisesRegex(ValueError, "changed during acquisition"):
            download.download_pages(self.args, RELEASE)
        self.assertEqual([key for key, _ in FakeClient.calls], ["metadata-start"])

    def test_complete_flag_requires_exact_count(self):
        directory, state = download.download_pages(self.args, RELEASE)
        state["expected_rows"] = 5
        download.save_json(directory / "state.json", state)
        with self.assertRaisesRegex(ValueError, "incomplete row count"):
            download.download_pages(self.args, RELEASE)

    def test_missing_saved_page_is_not_silently_refetched(self):
        directory, state = download.download_pages(self.args, RELEASE)
        (directory / state["pages"][0]["file"]).unlink()
        FakeClient.calls = []
        with self.assertRaisesRegex(ValueError, "missing or changed"):
            download.download_pages(self.args, RELEASE)
        self.assertEqual(FakeClient.calls, [])

    def test_partial_page_sequence_cannot_overstate_rows(self):
        directory, state = download.download_pages(self.args, RELEASE)
        state["pages"][1]["start_cursor"] = "wrong"
        download.save_json(directory / "state.json", state)
        with self.assertRaisesRegex(ValueError, "sequence conflicts"):
            download.download_pages(self.args, RELEASE)

    def test_same_provider_block_rows_with_distinct_native_ids_are_retained(self):
        profile = json.loads((FIXTURES / "metadata.json").read_text())
        fields, _, _ = download.source_metadata(profile, RELEASE["id"])
        row = {":id": "row-z", "blockcode": "010010201001001", "stateabbr": "AL", "frn": "000001",
               "provider_id": "same", "dbaname": "", "maxadup": None}
        second = dict(row, **{":id": "row-a"})
        body = json.dumps([row, second]).encode()
        self.assertEqual(download.validate_page(body, fields, None, 2), (2, "row-z", "row-a"))
        self.assertIsNone(json.loads(body)[0]["maxadup"])

    def test_duplicate_native_identifier_and_repeated_boundary_rejected(self):
        row = {":id": "row-x", "blockcode": "010010201001001", "stateabbr": "AL"}
        for rows, cursor in (([row, row], None), ([row], "row-x")):
            with self.assertRaisesRegex(ValueError, "duplicate, or repeated"):
                download.validate_page(json.dumps(rows).encode(), ["blockcode", "stateabbr"], cursor, 2)

    def test_disk_hold_keeps_saved_state_and_does_not_fetch_page(self):
        with patch.object(download.shutil, "disk_usage", return_value=SimpleNamespace(free=0)):
            with self.assertRaisesRegex(download.FCCPageTransportHold, "free-space reserve"):
                download.download_pages(self.args, RELEASE)
        self.assertTrue((self.args.workspace / "api-pages-v1/state.json").exists())
        self.assertNotIn("page-000001", [key for key, _ in FakeClient.calls])

    def test_final_record_count_change_cannot_mark_dataset_complete(self):
        FakeClient.changed_final_count = True
        with self.assertRaisesRegex(ValueError, "final source count differs"):
            download.download_pages(self.args, RELEASE)
        state = download.read_json(self.args.workspace / "api-pages-v1/state.json")
        self.assertEqual(state["rows"], 4)
        self.assertEqual(state["status"], "collecting")


class HTTPResponse(io.BytesIO):
    status = 200
    def __init__(self, body=b'[{"rows":"4"}]', headers=None):
        super().__init__(body)
        self.headers = Message()
        self.headers["Content-Type"] = "application/json"
        self.headers["Content-Length"] = str(len(body))
        for key, value in (headers or {}).items():
            self.headers.replace_header(key, value) if key in self.headers else self.headers.__setitem__(key, value)


class RequestClientTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.client = download.RequestClient(self.root / "fcc/api-pages-v1")
        self.addCleanup(self.temporary.cleanup)
        waiter = patch.object(self.client, "_wait")
        waiter.start()
        self.addCleanup(waiter.stop)

    def test_connection_reset_retries_only_request_and_success_is_saved(self):
        with patch.object(self.client.opener, "open", side_effect=[ConnectionResetError(), HTTPResponse()]) as opened:
            body, receipt = self.client.request(download.api_address("9r8r-g7ut"), "page-000001")
        self.assertEqual(opened.call_count, 2)
        self.assertEqual(receipt["http_status"], 200)
        history = download.read_json(self.client.requests_directory / "page-000001.json")
        self.assertEqual([attempt["status"] for attempt in history["attempts"]], ["failed", "received"])

    def test_exhaustion_is_durable_and_does_not_trigger_fifth_request(self):
        with patch.object(self.client.opener, "open", side_effect=ConnectionResetError()) as opened:
            for _ in range(2):
                with self.assertRaisesRegex(download.FCCPageTransportHold, "exhausted 4 attempts"):
                    self.client.request(download.api_address("9r8r-g7ut"), "page-000001")
        self.assertEqual(opened.call_count, 4)

    def test_successful_metadata_refresh_does_not_consume_lifetime_retry_cap(self):
        with patch.object(self.client.opener, "open", side_effect=lambda *args, **kwargs: HTTPResponse()):
            for _ in range(6):
                self.client.request(download.api_address("9r8r-g7ut"), "metadata-start")

    def test_403_is_not_retried_and_token_is_not_saved(self):
        headers = Message()
        error = HTTPError(download.api_address("9r8r-g7ut"), 403, "denied", headers, io.BytesIO())
        with patch.dict(os.environ, {"SOCRATA_APP_TOKEN": "fixture-private-token"}), \
             patch.object(self.client.opener, "open", side_effect=error) as opened:
            with self.assertRaisesRegex(download.FCCPageTransportHold, "HTTP 403"):
                self.client.request(download.api_address("9r8r-g7ut"), "page-000001")
        self.assertEqual(opened.call_count, 1)
        self.assertNotIn("fixture-private-token", (self.client.requests_directory / "page-000001.json").read_text())

    def test_retry_after_remains_shared_after_a_successful_retry(self):
        headers = Message()
        headers["Retry-After"] = "60"
        error = HTTPError(download.api_address("9r8r-g7ut"), 429, "slow down", headers, io.BytesIO())
        with patch.object(download.time, "time", return_value=100), \
             patch.object(self.client.opener, "open", side_effect=[error, HTTPResponse()]):
            self.client.request(download.api_address("9r8r-g7ut"), "page-000001")
        self.assertEqual(download.read_json(self.client.cooldown_path)["until"], 160)

    def test_small_request_body_bound_is_enforced(self):
        with patch.object(self.client.opener, "open", return_value=HTTPResponse(b"x" * 20)):
            with self.assertRaisesRegex(ValueError, "bounded response size"):
                self.client.request(download.api_address("9r8r-g7ut"), "page-000001", max_bytes=10)

    def test_truncated_gzip_is_a_bounded_transport_retry(self):
        body = gzip.compress(b'[{"rows":"4"}]')[:-5]
        with patch.object(self.client.opener, "open", side_effect=lambda *args, **kwargs:
                          HTTPResponse(body, {"Content-Encoding": "gzip"})) as opened:
            for _ in range(2):
                with self.assertRaisesRegex(download.FCCPageTransportHold, "exhausted 4 attempts"):
                    self.client.request(download.api_address("9r8r-g7ut"), "page-000001")
        self.assertEqual(opened.call_count, 4)
        history = download.read_json(self.client.requests_directory / "page-000001.json")
        self.assertTrue(all(attempt["status"] == "failed" for attempt in history["attempts"]))

    def test_truncated_json_retries_but_invalid_source_identifiers_do_not(self):
        with patch.object(self.client.opener, "open", side_effect=[HTTPResponse(b'[{"rows":'), HTTPResponse()]) as opened:
            self.client.request(download.api_address("9r8r-g7ut"), "metadata-start")
        self.assertEqual(opened.call_count, 2)
        with patch.object(self.client.opener, "open", return_value=HTTPResponse(b'[{":id":"row-a","blockcode":"bad","stateabbr":"AL"}]')) as opened:
            with self.assertRaisesRegex(ValueError, "invalid native block"):
                self.client.request(download.api_address("9r8r-g7ut"), "page-000001",
                                    response_validator=lambda body: download.validate_page(body, ["blockcode", "stateabbr"], None, 2))
        self.assertEqual(opened.call_count, 1)


class ParallelRequestClientTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.clients = [download.RequestClient(self.root / name / "api-pages-v1")
                        for name in ("fcc-aaaa-1111", "fcc-bbbb-2222", "fcc-cccc-3333")]

    def test_distinct_releases_overlap_http_requests(self):
        overlap = threading.Barrier(2)
        def response(*args, **kwargs):
            overlap.wait(timeout=5)
            return HTTPResponse()
        with patch.object(self.clients[0].opener, "open", side_effect=response), \
             patch.object(self.clients[1].opener, "open", side_effect=response), \
             ThreadPoolExecutor(max_workers=2) as executor:
            workers = [executor.submit(client.request, download.api_address(identifier), "metadata-start")
                       for client, identifier in zip(self.clients, ("aaaa-1111", "bbbb-2222"))]
            self.assertEqual([worker.result(timeout=10)[1]["http_status"] for worker in workers], [200, 200])

    def test_concurrent_shared_deferrals_keep_the_longest_deadline(self):
        start = threading.Barrier(3)
        def defer(client, delay):
            start.wait(timeout=5)
            client._defer(delay, shared=True)
        with patch.object(download.time, "time", return_value=100), ThreadPoolExecutor(max_workers=3) as executor:
            workers = [executor.submit(defer, client, delay)
                       for client, delay in zip(self.clients, (60, 30, 120))]
            for worker in workers:
                worker.result(timeout=10)
        self.assertEqual(download.read_json(self.clients[0].cooldown_path)["until"], 220)
        self.assertFalse(self.clients[0].cooldown_path.with_suffix(".json.tmp").exists())

    def test_wait_rereads_a_cooldown_extended_by_another_release(self):
        clock = [100.0]
        waits = []
        def sleep(seconds):
            waits.append(seconds)
            clock[0] += seconds
            if len(waits) == 1:
                self.clients[1]._defer(60, shared=True)
        with patch.object(download.time, "time", side_effect=lambda: clock[0]), \
             patch.object(download.time, "sleep", side_effect=sleep):
            self.clients[0]._defer(30, shared=True)
            self.clients[0]._wait()
        self.assertEqual(clock[0], 190)
        self.assertEqual(download.read_json(self.clients[0].pacing_path)["last_request"], 190)
        self.assertEqual(download.read_json(self.clients[0].cooldown_path)["until"], 190)

    def test_local_connection_backoff_does_not_delay_another_release(self):
        with patch.object(download.time, "time", return_value=100), \
             patch.object(download.time, "sleep", side_effect=AssertionError("unrelated release was delayed")):
            self.clients[0]._defer(60)
            self.clients[1]._wait()
        self.assertEqual(download.read_json(self.clients[0].pacing_path)["until"], 160)
        self.assertEqual(download.read_json(self.clients[1].pacing_path)["last_request"], 100)


if __name__ == "__main__":
    unittest.main()
