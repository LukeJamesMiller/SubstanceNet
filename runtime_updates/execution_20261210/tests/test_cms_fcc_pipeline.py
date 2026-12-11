"""Offline native CMS/FCC recipe and artifact checks; no network operations."""
from pathlib import Path
from types import SimpleNamespace
import csv
from datetime import datetime, timezone
from email.message import Message
import gzip
import hashlib
from http.client import IncompleteRead
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "adapters"))
import cms_fcc_pipeline as adapter


class NativeOriginalChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.snapshot = "first-2025-12"

    def tearDown(self):
        self.temporary.cleanup()

    def save(self, relative, value):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))
        return path

    def cms_rows(self, entries):
        path = self.repo / "access_test/row_29/saved/storage-inventory.csv"
        path.parent.mkdir(parents=True)
        fields = ["family", "quarter_start", "observation_interval", "scope", "csv_url", "advertised_bytes"]
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for family, quarter, name in entries:
                writer.writerow(dict(family=family, quarter_start=quarter, observation_interval=quarter+"/"+quarter,
                                     scope="in-period observation", csv_url="https://data.cms.gov/"+name, advertised_bytes="123"))

    def fcc_release(self, identifier, date, version):
        return dict(id=identifier, title=f"Fixed Broadband Deployment Data V{version}", observation_date=date,
                    bulk_csv=f"https://opendata.fcc.gov/api/v3/views/{identifier}/export.csv?accessType=DOWNLOAD",
                    eligible_for_pass=False)

    def test_cms_inventory_skips_registered_and_retains_actual_label_holds(self):
        self.cms_rows([("qies", "2022-07-01", "old.csv"), ("clia", "2020-01-01", "new.csv"),
                       ("qies", "2025-01-01", "conflict.csv")])
        self.save(f"snapshots/{self.snapshot}/row_29/manifest.json", {"external_originals": {"old.csv": {"source_address": "https://data.cms.gov/old.csv"}}})
        rows, gaps, _ = adapter.cms_inventory(self.repo, self.snapshot)
        self.assertEqual([row["file_name"] for row in rows], ["new.csv"])
        self.assertEqual(len(gaps), 1)
        self.assertIn("conflict", gaps[0])

    def test_fcc_uses_one_edition_per_date_without_pilot_scope_limit(self):
        releases = [self.fcc_release("aaaa-1111", "2020-06-30", 1),
                    self.fcc_release("bbbb-2222", "2020-06-30", 2),
                    self.fcc_release("cccc-3333", "2016-12-31", 1)]
        self.save("collection_records/fcc-form477/2017-06/inventory.json", {"releases": releases})
        rows, gaps, _ = adapter.fcc_inventory(self.repo, self.snapshot)
        self.assertEqual([row["id"] for row in rows], ["bbbb-2222"])
        self.assertIn("no Broadband Data Collection", gaps[0])

    def test_profile_preserves_native_identifiers_and_detects_width_errors(self):
        path = self.root / "native.csv"
        path.write_text("PRVDR_NUM,STATE_CD,ZIP_CD,FIPS_CNTY_CD\n00012,AL,00123,007\n,CA,,\n")
        profile = adapter.cms_profile(path)
        self.assertEqual(profile["records"], 2)
        self.assertEqual(profile["blank_provider_identifiers"], 1)
        self.assertEqual(profile["records_by_state_label"], {"AL": 1, "CA": 1})
        self.assertIn("00012", path.read_text())
        path.write_text("PRVDR_NUM,STATE_CD,ZIP_CD\n12,AL\n")
        with self.assertRaisesRegex(ValueError, "width"):
            adapter.cms_profile(path)

    def test_lossless_splitting_has_order_and_reuses_parts(self):
        original = self.root / "native.csv.gz"
        payload = b"abcdefghijklmnop"
        original.write_bytes(payload)
        receipt = dict(file_bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
        with patch.object(adapter.shutil, "disk_usage", return_value=SimpleNamespace(free=20_000_000_000)):
            records, paths = adapter.split_original(original, receipt, self.root / "parts", limit=5)
            self.assertEqual(b"".join(paths[name].read_bytes() for name in records), payload)
            self.assertEqual([item["file_bytes"] for item in records.values()], [5, 5, 5, 1])
            mtimes = [path.stat().st_mtime_ns for path in paths.values()]
            _, again = adapter.split_original(original, receipt, self.root / "parts", limit=5)
            self.assertEqual(mtimes, [path.stat().st_mtime_ns for path in again.values()])

    def test_native_package_records_name_mapping_without_modifying_original(self):
        workspace = self.root / "work"
        workspace.mkdir()
        original = workspace / "CMS data.csv"
        original.write_bytes(b"PRVDR_NUM,STATE_CD,ZIP_CD\n00012,AL,00123\n")
        record = dict(file_bytes=original.stat().st_size, sha256=hashlib.sha256(original.read_bytes()).hexdigest(),
                      source_address="https://data.cms.gov/CMS%20data.csv", retrieved_utc="2026-12-10T00:00:00+00:00")
        args = SimpleNamespace(repo=self.repo, workspace=workspace, snapshot=self.snapshot)

        def publish(args, records, files, tag, description):
            return {"assets": {name: dict(name=name, id=index+1, browser_download_url="https://github.com/LukeJamesMiller/SubstanceNet/releases/download/"+tag+"/"+name,
                                          size=item["file_bytes"], digest="sha256:"+item["sha256"], state="uploaded")
                               for index, (name, item) in enumerate(records.items())}}

        with patch.object(adapter.common, "publish_originals", side_effect=publish):
            adapter.package_original(args, "row_29", original, record, adapter.cms_profile(original), "fixture",
                                     ["2020-01-01", "2020-03-31"], "CMS", [], "native")
        package = json.loads((workspace / "package/package.json").read_text())
        entry = package["external_originals"]["CMS data.csv"]
        self.assertEqual(entry["release_asset_name"], "CMS.data.csv")
        self.assertEqual(entry["sha256"], record["sha256"])
        self.assertTrue((workspace / "complete.json").exists())
        self.assertTrue(any(name.endswith("sidecar.json") for name in package["files"]))

    def test_completed_transfer_is_reused_without_network(self):
        directory = self.root / "original"
        directory.mkdir()
        path = directory / "one.csv"
        path.write_bytes(b"data")
        record = dict(status="complete", file_bytes=4, sha256=hashlib.sha256(b"data").hexdigest())
        (directory / "transfer.json").write_text(json.dumps(record))
        args = SimpleNamespace(workspace=self.root, work_root=self.root, snapshot=self.snapshot)
        with patch.object(adapter, "build_opener", side_effect=AssertionError("must not contact publisher")):
            actual, receipt = adapter.download_cms(args, dict(file_name="one.csv"), directory)
        self.assertEqual(actual, path)
        self.assertEqual(receipt, record)

    def test_old_completed_cms_transfer_is_found_beside_execution_root(self):
        volume = self.root / "volume"
        old = volume / "production-jobs/repository/run/job/cms-qies/2022-07-01"
        old.mkdir(parents=True)
        original = old / "saved.csv"
        original.write_bytes(b"data")
        record = dict(source_address="https://data.cms.gov/saved.csv", file_bytes=4,
                      sha256=hashlib.sha256(b"data").hexdigest(), retrieved_utc="2026-12-10T00:00:00+00:00")
        original.with_name(original.name + ".sidecar.json").write_text(json.dumps(record))
        args = SimpleNamespace(work_root=volume / "execution/repository", snapshot=self.snapshot)
        result = adapter.find_prior_cms_original(args, dict(file_name="saved.csv", family="qies", quarter_start="2022-07-01", csv_url=record["source_address"]))
        self.assertEqual(result, (original, record))

    def test_expired_throttling_is_not_a_permanent_inventory_hold(self):
        self.cms_rows([("qies", "2025-07-01", "later.csv")])
        rows, gaps, _ = adapter.cms_inventory(self.repo, self.snapshot)
        self.assertEqual([row["quarter_start"] for row in rows], ["2025-07-01"])
        self.assertEqual(gaps, [])

    def test_builder_creates_prepare_then_serialized_registration(self):
        self.cms_rows([("clia", "2020-01-01", "new.csv")])
        self.save("collection_records/fcc-form477/2017-06/inventory.json", {"releases": [self.fcc_release("aaaa-1111", "2020-06-30", 1)]})
        plan = adapter.build_tasks(self.repo, self.snapshot, self.root / "work", self.root / "runtime")
        self.assertEqual(len(plan["tasks"]), 5)
        by_id = {task["id"]: task for task in plan["tasks"]}
        for key in ("cms-clia-2020-01-01", "fcc-aaaa-1111"):
            prepare, integrate = by_id[key + "-prepare"], by_id[key + "-import"]
            self.assertEqual(integrate["dependencies"], [prepare["id"]])
            self.assertTrue(integrate["writes_checkout"])
            is_fcc = prepare["id"].startswith("fcc-")
            self.assertEqual(prepare["timeout_seconds"], 86400 if is_fcc else 14400)
            self.assertEqual(len(plan["publication_paths"][integrate["id"]]), 2)
            self.assertEqual(prepare["revision"], adapter.FCC_PARTITION_REVISION if is_fcc else adapter.VERSION)
            self.assertEqual(integrate["revision"], adapter.VERSION)
        self.assertEqual(by_id["fcc-aaaa-1111-prepare"]["dependencies"], ["fcc-aaaa-1111-seed"])
        self.assertEqual(by_id["fcc-aaaa-1111-seed"]["argv"][2], "seed")

    def test_independent_fcc_editions_have_distinct_resources_and_retain_disk_reserves(self):
        releases = [self.fcc_release("aaaa-1111", "2018-12-31", 1),
                    self.fcc_release("bbbb-2222", "2019-06-30", 2)]
        self.save("collection_records/fcc-form477/2017-06/inventory.json", {"releases": releases})
        plan = adapter.build_tasks(self.repo, self.snapshot, self.root / "work", self.root / "runtime")
        by_id = {task["id"]: task for task in plan["tasks"]}
        first, first_registration = by_id["fcc-aaaa-1111-prepare"], by_id["fcc-aaaa-1111-import"]
        second, second_registration = by_id["fcc-bbbb-2222-prepare"], by_id["fcc-bbbb-2222-import"]
        self.assertFalse(set(first["resources"]) & set(second["resources"]))
        for prepare, registration in ((first, first_registration), (second, second_registration)):
            self.assertEqual(prepare["dependencies"], [prepare["id"].removesuffix("-prepare") + "-seed"])
            self.assertEqual(prepare["reserve_bytes"], 12_000_000_000)
            self.assertEqual(registration["dependencies"], [prepare["id"]])
            self.assertTrue(registration["writes_checkout"])
            self.assertNotIn("host:fcc", prepare["resources"])

    def test_partition_jobs_share_workers_without_an_edition_exclusive_resource(self):
        self.save("collection_records/fcc-form477/2017-06/inventory.json", {
            "releases": [self.fcc_release("aaaa-1111", "2020-06-30", 1)]})
        work = self.root / "work"
        directory = work / "source-workflows" / self.snapshot / "fcc-aaaa-1111/api-pages-v1"
        directory.mkdir(parents=True)
        (directory / "partition-plan.json").write_text(json.dumps({
            "dataset_id": "aaaa-1111", "partitions": [
                {"id": "p0001", "predicate": "logrecno >= 0 AND logrecno < 200000"},
                {"id": "p0002", "predicate": "logrecno >= 200000 AND logrecno < 400000"}]}))
        plan = adapter.build_tasks(self.repo, self.snapshot, work, self.root / "runtime")
        by_id = {task["id"]: task for task in plan["tasks"]}
        jobs = [task for task in plan["tasks"] if "-partition-" in task["id"]]
        self.assertEqual(len(jobs), 2)
        self.assertFalse(set(jobs[0]["resources"]) & set(jobs[1]["resources"]))
        for task in jobs:
            self.assertEqual(task["reserve_bytes"], 512_000_000)
            self.assertEqual(task["yield_exit_code"], 75)
            self.assertEqual(task["dependencies"], ["fcc-aaaa-1111-seed"])
            self.assertIn("partition", task["argv"])
        finalizer = by_id["fcc-aaaa-1111-prepare"]
        self.assertEqual(set(finalizer["dependencies"]), {"fcc-aaaa-1111-seed", *[task["id"] for task in jobs]})
        self.assertEqual(finalizer["argv"][2], "finalize")
        self.assertGreater(finalizer["dispatch_priority"], jobs[0].get("dispatch_priority", 0))
        self.assertGreater(by_id["fcc-aaaa-1111-import"]["dispatch_priority"], finalizer["dispatch_priority"])

    def test_complete_legacy_acquisition_retains_its_original_task_definition(self):
        self.save("collection_records/fcc-form477/2017-06/inventory.json", {
            "releases": [self.fcc_release("aaaa-1111", "2020-06-30", 1)]})
        work = self.root / "work"
        directory = work / "source-workflows" / self.snapshot / "fcc-aaaa-1111/api-pages-v1"
        directory.mkdir(parents=True)
        (directory / "state.json").write_text(json.dumps({"status": "complete"}))
        plan = adapter.build_tasks(self.repo, self.snapshot, work, self.root / "runtime")
        prepare, registration = plan["tasks"]
        self.assertEqual(prepare["argv"][2], "run")
        self.assertEqual(prepare["revision"], adapter.FCC_PREPARATION_REVISION)
        self.assertNotIn("dispatch_priority", prepare)
        self.assertNotIn("dependencies", prepare)
        self.assertNotIn("dispatch_priority", registration)


def fcc_reference_collector():
    root = Path(__file__).resolve().parents[1]
    candidates = [Path(os.environ.get("SUBSTANCENET_REPO", "/not-configured")), root, root.parent,
                  root.parent / "current_reference", root.parent / "repo_reference", root / "tests/fixtures/fcc_reference"]
    return next((path / "collectors/fcc_form477.py" for path in candidates
                 if (path / "collectors/fcc_form477.py").is_file()), None)


class FccResponse:
    status = 200

    def __init__(self, payload, interrupted=False):
        self.payload = io.BytesIO(payload)
        self.interrupted = interrupted
        self.reads = 0
        self.headers = Message()
        self.headers["Content-Type"] = "text/csv"
        self.headers["Content-Encoding"] = "gzip"
        self.headers["Content-Length"] = str(len(payload))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size):
        if self.interrupted and self.reads:
            raise IncompleteRead(b"", len(self.payload.getvalue()) - self.payload.tell())
        self.reads += 1
        return self.payload.read(size)


class FccTransferClassificationChecks(unittest.TestCase):
    def test_curl_connection_reset_and_documented_transient_exits_are_retryable(self):
        receipt = dict(status="failed", http_status=200,
                       error="FCC curl exit 56, HTTP 200: curl: (56) Recv failure: Connection reset by peer")
        self.assertTrue(adapter.retryable_fcc_transfer(receipt))
        for exit_code in (5, 6, 7, 18, 28, 52, 55, 56, 92):
            for error in (f"FCC curl exit {exit_code}, HTTP 000: interrupted transfer",
                          f"curl: ({exit_code}) interrupted transfer"):
                with self.subTest(exit_code=exit_code, error=error):
                    self.assertTrue(adapter.retryable_fcc_transfer(dict(status="failed", http_status=0, error=error)))

    def test_nontransport_curl_exits_and_access_denials_are_not_retried(self):
        errors = [f"FCC curl exit {code}, HTTP 200: curl: ({code}) local failure"
                  for code in (23, 27, 63, 156)]
        errors.extend(("FCC curl exit 22, HTTP 401: authentication required",
                       "curl: (22) The requested URL returned error: 403",
                       "FCC curl exit 56, HTTP 403: connection reset after denial",
                       "ValueError: invalid source cell 'curl: (56) reset'",
                       "Source task failed: ParserError: unexpected curl: (56) value"))
        for error in errors:
            with self.subTest(error=error):
                self.assertFalse(adapter.retryable_fcc_transfer(dict(status="failed", http_status=200, error=error)))
        for status in (401, 403):
            self.assertFalse(adapter.retryable_fcc_transfer(dict(status="failed", http_status=status,
                                                                 error="curl: (56) Recv failure")))

    def test_curl_http_failures_preserve_existing_transient_status_rules(self):
        for status in (408, 429, 500, 502, 503, 504):
            with self.subTest(status=status):
                self.assertTrue(adapter.retryable_fcc_transfer(dict(status="failed", http_status=status,
                    error=f"FCC curl exit 22, HTTP {status}: curl: (22) The requested URL returned error: {status}")))
        self.assertFalse(adapter.retryable_fcc_transfer(dict(status="failed", http_status=503,
            error="FCC curl exit 23, HTTP 503: curl: (23) Failed writing received data")))


class FccTransferRecoveryChecks(unittest.TestCase):
    """Exercise the real collector with offline interrupted HTTP streams."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.workspace = self.root / "fcc-aaaa-1111"
        self.directory = self.workspace / "original"
        self.directory.mkdir(parents=True)
        self.args = SimpleNamespace(workspace=self.workspace)
        self.release = dict(id="aaaa-1111", bulk_csv="https://opendata.fcc.gov/api/v3/views/aaaa-1111/export.csv?accessType=DOWNLOAD")
        collector_path = fcc_reference_collector()
        self.assertIsNotNone(collector_path, "FCC reference collector must be installed or bundled with the tests")
        spec = importlib.util.spec_from_file_location("fcc_transfer_test_collector", collector_path)
        self.collector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.collector)
        self.collector.BUFFER_BYTES = 8
        self.payload = gzip.compress(b"blockcode,stateabbr,frn\n010010000001001,AL,0000000001\n")
        self.responses, self.requests, self.sleeps, self.timeouts = [], [], [], []
        self.clock = 1_800_000_000.0
        for mocked in (
            patch.object(self.collector.urllib.request, "build_opener", return_value=SimpleNamespace(open=self.open_response)),
            patch.object(adapter.shutil, "disk_usage", return_value=SimpleNamespace(free=20_000_000_000)),
            patch.object(adapter.time, "time", side_effect=lambda: self.clock),
            patch.object(adapter.time, "sleep", side_effect=self.sleep),
            patch.object(self.collector, "utc_now", side_effect=lambda: datetime.fromtimestamp(self.clock, timezone.utc).isoformat()),
        ):
            mocked.start()
            self.addCleanup(mocked.stop)

    def open_response(self, request, timeout):
        self.requests.append(request)
        self.timeouts.append(timeout)
        if not self.responses:
            raise AssertionError("Unexpected publisher request")
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.clock += seconds

    def transfer(self):
        return adapter.download_fcc(self.args, self.collector, self.release, self.directory)

    def interrupted_original(self):
        self.responses.append(FccResponse(self.payload, interrupted=True))
        with self.assertRaisesRegex(RuntimeError, "IncompleteRead"):
            self.collector.transfer(self.release, self.directory, self.collector.CAP_BYTES)

    def test_interrupted_gzip_is_archived_once_then_recovered_with_a_full_get(self):
        self.responses.extend([FccResponse(self.payload, interrupted=True), FccResponse(self.payload)])
        profile = self.workspace / "native-profile.json"
        profile.write_text('{"source_sha256": "stale"}')
        original, receipt = self.transfer()
        archived = self.workspace / "fcc-failed-attempts/attempt-01"
        failed = json.loads((archived / "transfer.json").read_text())
        partial = archived / "aaaa-1111.part"
        self.assertEqual(partial.read_bytes(), self.payload[:8])
        self.assertEqual(failed["error"], "IncompleteRead")
        self.assertEqual(failed["sha256_of_saved_payload_bytes"], hashlib.sha256(partial.read_bytes()).hexdigest())
        self.assertEqual(original.read_bytes(), self.payload)
        self.assertEqual(gzip.decompress(original.read_bytes()), gzip.decompress(self.payload))
        self.assertEqual(receipt["status"], "downloaded_unverified")
        self.assertFalse(profile.exists())
        self.assertTrue((archived / profile.name).exists())
        self.assertEqual(len(self.requests), 2)
        self.assertEqual(self.timeouts, [adapter.FCC_SOCKET_IDLE_SECONDS] * 2)
        self.assertEqual(receipt["socket_idle_seconds"], adapter.FCC_SOCKET_IDLE_SECONDS)
        self.assertLessEqual(max(self.sleeps), 30)
        for request in self.requests:
            self.assertEqual(request.get_method(), "GET")
            self.assertEqual(request.get_header("Accept-encoding"), "gzip")
            self.assertNotIn("range", {name.lower() for name, _ in request.header_items()})
        archived_mtime = partial.stat().st_mtime_ns
        self.assertEqual(self.transfer(), (original, receipt))
        self.assertEqual(len(self.requests), 2)
        self.assertEqual(partial.stat().st_mtime_ns, archived_mtime)
        self.assertGreaterEqual(self.sleeps[1], adapter.FCC_REQUEST_INTERVAL_SECONDS)

    def test_existing_failure_counts_toward_five_attempt_limit_across_restarts(self):
        self.interrupted_original()
        self.responses.extend(FccResponse(self.payload, interrupted=True) for _ in range(4))
        with self.assertRaisesRegex(RuntimeError, r"attempt limit \(5 total\).*IncompleteRead.*8 bytes saved"):
            self.transfer()
        self.assertEqual(len(self.requests), 5)
        archived = sorted((self.workspace / "fcc-failed-attempts").glob("attempt-*"))
        self.assertEqual(len(archived), 4)
        self.assertTrue(all((path / "transfer.json").is_file() and (path / "aaaa-1111.part").is_file() for path in archived))
        final_receipt = (self.directory / "transfer.json").read_bytes()
        with self.assertRaisesRegex(RuntimeError, "attempt limit"):
            self.transfer()
        self.assertEqual(len(self.requests), 5)
        self.assertEqual((self.directory / "transfer.json").read_bytes(), final_receipt)

    def test_restart_after_archiving_does_not_reset_attempt_count(self):
        self.interrupted_original()
        profile_path = self.workspace / "native-profile.json"
        profile_path.write_text('{"source_sha256": "stale"}')
        archive_root = self.workspace / "fcc-failed-attempts"
        archive_root.mkdir()
        self.directory.rename(archive_root / "attempt-01")
        self.directory.mkdir()
        self.responses.extend(FccResponse(self.payload, interrupted=True) for _ in range(4))
        with self.assertRaisesRegex(RuntimeError, "attempt limit"):
            self.transfer()
        self.assertEqual(len(self.requests), 5)
        self.assertEqual(len(list(archive_root.iterdir())), 4)
        self.assertFalse(profile_path.exists())
        self.assertTrue((archive_root / "attempt-01/native-profile.json").exists())

    def test_access_denial_is_preserved_without_an_automatic_retry(self):
        headers = Message()
        self.responses.append(HTTPError(self.release["bulk_csv"], 403, "Forbidden", headers, io.BytesIO(b"denied")))
        with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
            self.transfer()
        with self.assertRaisesRegex(RuntimeError, "not a transient"):
            self.transfer()
        self.assertEqual(len(self.requests), 1)
        self.assertEqual((self.directory / "http-error.body.private").read_bytes(), b"denied")
        self.assertFalse((self.workspace / "fcc-failed-attempts").exists())

    def test_completed_response_is_reused_without_new_network_or_disk_reservation(self):
        self.responses.append(FccResponse(self.payload))
        receipt = self.collector.transfer(self.release, self.directory, self.collector.CAP_BYTES)
        original = self.directory / receipt["file_name"]
        original_mtime = original.stat().st_mtime_ns
        with patch.object(adapter.shutil, "disk_usage", side_effect=AssertionError("completed transfer needs no fresh reservation")):
            self.assertEqual(self.transfer(), (original, receipt))
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(original.stat().st_mtime_ns, original_mtime)

    def test_retry_after_is_persisted_once_and_allows_recovery_after_expiry(self):
        headers = Message()
        headers["Retry-After"] = "600"
        self.responses.append(HTTPError(self.release["bulk_csv"], 429, "Too Many Requests", headers, io.BytesIO(b"wait")))
        def pause_cooldown(seconds):
            if seconds:
                raise InterruptedError("stop during cooldown")
            self.sleep(seconds)

        with patch.object(adapter.time, "sleep", side_effect=pause_cooldown):
            with self.assertRaisesRegex(InterruptedError, "stop during cooldown"):
                self.transfer()
        cooldown_path = self.root / "fcc-cooldown.json"
        until = json.loads(cooldown_path.read_text())["until"]
        self.assertEqual(until, self.clock + 600)
        self.clock += 120
        with patch.object(adapter.time, "sleep", side_effect=pause_cooldown):
            with self.assertRaisesRegex(InterruptedError, "stop during cooldown"):
                self.transfer()
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(json.loads(cooldown_path.read_text())["until"], until)
        self.clock = until + 1
        self.responses.append(FccResponse(self.payload))
        self.transfer()
        self.assertEqual(len(self.requests), 2)

    def test_publisher_cooldown_expires_in_the_running_task_without_manual_restart(self):
        headers = Message()
        headers["Retry-After"] = "600"
        self.responses.extend([
            HTTPError(self.release["bulk_csv"], 429, "Too Many Requests", headers, io.BytesIO(b"wait")),
            FccResponse(self.payload)])
        started = self.clock
        original, receipt = self.transfer()
        self.assertEqual(original.read_bytes(), self.payload)
        self.assertEqual(receipt["status"], "downloaded_unverified")
        self.assertEqual(self.clock - started, 600)
        self.assertLessEqual(max(self.sleeps), 30)
        self.assertEqual(len(self.requests), 2)

    def test_upgrade_recovers_after_three_saved_transport_failures_with_remaining_cooldown(self):
        archive_root = self.workspace / "fcc-failed-attempts"
        archive_root.mkdir()
        for number in (1, 2):
            self.interrupted_original()
            self.directory.rename(archive_root / f"attempt-{number:02}")
            self.directory.mkdir()
        self.responses.append(URLError("connection timed out"))
        with self.assertRaisesRegex(RuntimeError, "URLError"):
            self.collector.transfer(self.release, self.directory, self.collector.CAP_BYTES)
        failed_receipt = (self.directory / "transfer.json").read_bytes()
        self.clock += 600
        started = self.clock
        self.responses.append(FccResponse(self.payload))
        original, receipt = self.transfer()
        self.assertEqual(self.clock - started, 600)
        self.assertEqual(len(self.requests), 4)
        self.assertEqual(self.timeouts[-1], 180)
        self.assertEqual(receipt["socket_idle_seconds"], 180)
        self.assertEqual(original.read_bytes(), self.payload)
        self.assertEqual((archive_root / "attempt-03/transfer.json").read_bytes(), failed_receipt)
        self.assertEqual(len(list(archive_root.glob("attempt-*"))), 3)

    def test_interrupted_wait_does_not_move_the_transport_cooldown_forward(self):
        self.interrupted_original()
        def pause_cooldown(seconds):
            raise InterruptedError("stop during transport cooldown")
        with patch.object(adapter.time, "sleep", side_effect=pause_cooldown):
            with self.assertRaises(InterruptedError):
                self.transfer()
        cooldown_path = self.root / "fcc-cooldown.json"
        until = json.loads(cooldown_path.read_text())["until"]
        self.assertEqual(until, self.clock + 300)
        self.clock += 90
        with patch.object(adapter.time, "sleep", side_effect=pause_cooldown):
            with self.assertRaises(InterruptedError):
                self.transfer()
        self.assertEqual(json.loads(cooldown_path.read_text())["until"], until)
        self.assertEqual(len(self.requests), 1)
        self.responses.append(FccResponse(self.payload))
        self.transfer()
        self.assertEqual(self.clock, until)
        self.assertEqual(len(self.requests), 2)

    def test_low_disk_preserves_existing_failure_without_consuming_another_attempt(self):
        self.interrupted_original()
        failed = (self.directory / "transfer.json").read_bytes()
        with patch.object(adapter.shutil, "disk_usage", return_value=SimpleNamespace(free=adapter.MIN_FREE)):
            with self.assertRaisesRegex(RuntimeError, "Insufficient processing space"):
                self.transfer()
        self.assertEqual(len(self.requests), 1)
        self.assertEqual((self.directory / "transfer.json").read_bytes(), failed)
        self.assertFalse((self.workspace / "fcc-failed-attempts").exists())
        self.responses.append(FccResponse(self.payload))
        self.transfer()
        self.assertEqual(len(self.requests), 2)


if __name__ == "__main__":
    unittest.main()
