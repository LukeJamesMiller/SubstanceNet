import copy
from decimal import Decimal
import gzip
import json
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "adapters"))
import fcc_paged_download as legacy
import fcc_partition_download as download


FIELDS = ["logrecno", "blockcode", "stateabbr", "provider_id", "maxaddown"]
RELEASE = dict(id="aaaa-1111", observation_date="2020-12-01", title="FCC historical fixture",
    bulk_csv="https://opendata.fcc.gov/api/v3/views/aaaa-1111/export.csv?accessType=DOWNLOAD", column_ids=FIELDS)


def record(identifier, number, state="AL"):
    result = {":id": identifier, "blockcode": "010010201001001", "stateabbr": state,
              "provider_id": "00000001", "maxaddown": None}
    if number is not None:
        result["logrecno"] = str(number)
    return result


class FakeClient:
    rows = []
    calls = []
    fail_page = None
    final_revision_changed = False
    final_count_changed = False
    numeric = True
    ignore_partition = False

    def __init__(self, directory, **kwargs):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.kwargs = kwargs

    def request(self, address, key, **kwargs):
        self.calls.append((key, address, self.directory, self.kwargs))
        query = parse_qs(urlsplit(address).query)
        if key.startswith("metadata"):
            profile = dict(id=RELEASE["id"], rowsUpdatedAt=123,
                columns=[dict(id=index, position=index, fieldName=field, name=field,
                    dataTypeName="number" if field == "logrecno" and self.numeric else "text")
                    for index, field in enumerate(FIELDS, 1)])
            if "finish" in key and self.final_revision_changed:
                profile["rowsUpdatedAt"] += 1
            result = profile
        else:
            selected = list(self.rows)
            where = query.get("$where", [""])[0]
            positions = {row[":id"]: index for index, row in enumerate(self.rows)}
            for cursor in re.findall(r":id > '([^']+)'", where):
                selected = [row for row in selected if positions[row[":id"]] > positions[cursor]]
            if not self.ignore_partition:
                for boundary in re.findall(r"logrecno >= (-?[0-9.]+)", where):
                    selected = [row for row in selected if row.get("logrecno") is not None and Decimal(row["logrecno"]) >= Decimal(boundary)]
                for boundary in re.findall(r"logrecno < (-?[0-9.]+)", where):
                    selected = [row for row in selected if row.get("logrecno") is not None and Decimal(row["logrecno"]) < Decimal(boundary)]
                if "logrecno IS NULL" in where:
                    selected = [row for row in selected if row.get("logrecno") is None]
                if "stateabbr IS NULL" in where:
                    selected = [row for row in selected if row.get("stateabbr") is None]
                for value in re.findall(r"stateabbr = '([^']*)'", where):
                    selected = [row for row in selected if row.get("stateabbr") == value]
            select = query.get("$select", [""])[0]
            if "count(logrecno)" in select:
                values = [Decimal(row["logrecno"]) for row in selected if row.get("logrecno") is not None]
                result = [dict(rows=str(len(selected)), nonnull=str(len(values)),
                               minimum=str(min(values)) if values else None,
                               maximum=str(max(values)) if values else None)]
            elif "$group" in query:
                groups = {}
                for row in selected:
                    value = row.get("stateabbr")
                    groups[value] = groups.get(value, 0) + 1
                result = [dict(partition_value=value, row_count=str(count)) for value, count in groups.items()]
            elif select == "count(*) as rows":
                count = len(selected) + (1 if "finish" in key and self.final_count_changed else 0)
                result = [dict(rows=str(count))]
            else:
                if key == self.fail_page:
                    raise legacy.FCCPageTransportHold("fixture transfer interruption")
                result = selected[:int(query["$limit"][0])]
        body = (json.dumps(result, separators=(",", ":")) + "\n").encode()
        if "response_validator" in kwargs:
            kwargs["response_validator"](body)
        return body, dict(http_status=200, content_encoding="identity", bytes=len(body),
                          started_utc="2026-12-11T00:00:00+00:00", ended_utc="2026-12-11T00:00:01+00:00")


class PartitionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.args = SimpleNamespace(workspace=Path(self.temporary.name) / "snapshot/fcc-aaaa-1111")
        self.args.workspace.mkdir(parents=True)
        self.root = self.args.workspace / "api-pages-v1"
        FakeClient.rows = [record("row-z", 0), record("row-c", 1), record("row-r", 500000),
            record("row-a", 500001), record("row-n", 1000000), record("row-b", 1000001), record("row-y", None)]
        FakeClient.calls = []
        FakeClient.fail_page = None
        FakeClient.final_revision_changed = False
        FakeClient.final_count_changed = False
        FakeClient.numeric = True
        FakeClient.ignore_partition = False
        for item in (patch.object(legacy, "RequestClient", FakeClient), patch.object(legacy, "PAGE_SIZE", 2),
                     patch.object(download.shutil, "disk_usage", return_value=SimpleNamespace(free=100_000_000_000))):
            item.start()
            self.addCleanup(item.stop)

    def finish_partitions(self, plan):
        for partition in plan["partitions"]:
            while not download.download_partition(self.args, RELEASE, partition["id"]):
                pass

    def test_adopts_completed_prefix_and_orphan_without_reading_payloads(self):
        original = legacy.save_json
        interrupted = False
        def checkpoint(path, document):
            nonlocal interrupted
            if Path(path).name == "state.json" and document.get("rows") == 2 and not interrupted:
                interrupted = True
                raise InterruptedError("saved page before checkpoint")
            return original(path, document)
        with patch.object(legacy, "save_json", side_effect=checkpoint):
            with self.assertRaises(InterruptedError):
                legacy.download_pages(self.args, RELEASE)
        payload_path = self.root / "pages/page-000001.json.gz"
        before = payload_path.read_bytes()
        FakeClient.calls = []
        with patch.object(Path, "read_bytes", side_effect=AssertionError("prefix payload reread")):
            plan = download.seed_partition_plan(self.args, RELEASE)
        self.assertEqual(plan["prefix_rows"], 2)
        self.assertEqual(plan["prefix_cursor"], "row-c")
        self.assertEqual(payload_path.read_bytes(), before)
        self.assertEqual([call[0] for call in FakeClient.calls], ["metadata-partition-start", "partition-discovery"])
        self.assertIn(":id > 'row-c'", parse_qs(urlsplit(FakeClient.calls[-1][1]).query)["$where"][0])
        self.finish_partitions(plan)
        directory, manifest = download.finalize_partition_manifest(self.args, RELEASE)
        ids = []
        for page in manifest["pages"]:
            ids.extend(row[":id"] for row in json.loads(gzip.decompress((directory / page["file"]).read_bytes())))
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), {row[":id"] for row in FakeClient.rows})
        self.assertEqual(manifest["pages"][0]["file"], "pages/page-000001.json.gz")
        self.assertEqual(manifest["rows"], len(FakeClient.rows))
        from fcc_paged_pipeline import validate_completed_pages
        validate_completed_pages(RELEASE, manifest)

    def test_five_page_slice_yields_and_resumes_cursor_without_repeating_pages(self):
        FakeClient.rows = [record(f"row-{index:02d}", index) for index in range(12)]
        plan = download.seed_partition_plan(self.args, RELEASE)
        identifier = plan["partitions"][0]["id"]
        self.assertFalse(download.download_partition(self.args, RELEASE, identifier, page_budget=5))
        state = legacy.read_json(self.root / f"partitions/{identifier}/state.json")
        self.assertEqual((state["rows"], len(state["pages"])), (10, 5))
        FakeClient.calls = []
        self.assertTrue(download.download_partition(self.args, RELEASE, identifier, page_budget=5))
        self.assertEqual([call[0] for call in FakeClient.calls], ["page-000006", "page-000007"])
        self.assertTrue((self.root / f"partitions/{identifier}/complete.json").is_file())
        state = legacy.read_json(self.root / f"partitions/{identifier}/state.json")
        self.assertEqual((state["rows"], len(state["pages"]), state["terminal"]["rows"]), (12, 6, 0))
        FakeClient.calls = []
        self.assertTrue(download.download_partition(self.args, RELEASE, identifier))
        self.assertEqual(FakeClient.calls, [])

    def test_partition_orphan_receipt_reused_after_checkpoint_interruption(self):
        plan = download.seed_partition_plan(self.args, RELEASE)
        identifier = plan["partitions"][0]["id"]
        original = legacy.save_json
        interrupted = False
        def checkpoint(path, document):
            nonlocal interrupted
            if "partitions" in Path(path).parts and Path(path).name == "state.json" and not interrupted:
                interrupted = True
                raise InterruptedError("partition checkpoint interruption")
            return original(path, document)
        with patch.object(legacy, "save_json", side_effect=checkpoint):
            with self.assertRaises(InterruptedError):
                download.download_partition(self.args, RELEASE, identifier)
        FakeClient.calls = []
        with patch.object(Path, "read_bytes", side_effect=AssertionError("saved page reread")):
            self.assertTrue(download.download_partition(self.args, RELEASE, identifier))
        self.assertEqual([call[0] for call in FakeClient.calls], ["page-000002"])

    def test_plan_reused_without_discovery_and_rejects_mutation(self):
        plan = download.seed_partition_plan(self.args, RELEASE)
        FakeClient.calls = []
        self.assertEqual(download.seed_partition_plan(self.args, RELEASE), plan)
        self.assertEqual(FakeClient.calls, [])
        plan["partitions"][0]["predicate"] = "logrecno >= 123"
        legacy.save_json(self.root / "partition-plan.json", plan)
        with self.assertRaisesRegex(ValueError, "immutable partition plan"):
            download.seed_partition_plan(self.args, RELEASE)

    def test_completed_sequential_acquisition_reused_without_network(self):
        directory, state = legacy.download_pages(self.args, RELEASE)
        FakeClient.calls = []
        plan = download.seed_partition_plan(self.args, RELEASE)
        self.assertTrue(plan["legacy_complete"])
        self.assertEqual(plan["partitions"], [])
        self.assertEqual(download.finalize_partition_manifest(self.args, RELEASE), (directory, state))
        self.assertEqual(FakeClient.calls, [])

    def test_missing_prefix_payload_is_not_silently_downloaded_again(self):
        FakeClient.fail_page = "page-000002"
        with self.assertRaises(legacy.FCCPageTransportHold):
            legacy.download_pages(self.args, RELEASE)
        (self.root / "pages/page-000001.json.gz").unlink()
        FakeClient.calls = []
        with self.assertRaisesRegex(ValueError, "missing or changed"):
            download.seed_partition_plan(self.args, RELEASE)
        self.assertEqual(FakeClient.calls, [])

    def test_final_manifest_requires_all_partitions_and_unchanged_source(self):
        plan = download.seed_partition_plan(self.args, RELEASE)
        with self.assertRaises(ValueError):
            download.finalize_partition_manifest(self.args, RELEASE)
        self.finish_partitions(plan)
        FakeClient.final_revision_changed = True
        with self.assertRaisesRegex(ValueError, "changed before partition"):
            download.finalize_partition_manifest(self.args, RELEASE)
        self.assertFalse((self.root / "partition-complete.json").exists())
        FakeClient.final_revision_changed = False
        FakeClient.final_count_changed = True
        with self.assertRaisesRegex(ValueError, "final source count"):
            download.finalize_partition_manifest(self.args, RELEASE)
        FakeClient.final_count_changed = False
        directory, manifest = download.finalize_partition_manifest(self.args, RELEASE)
        self.assertEqual(manifest["rows"], len(FakeClient.rows))
        FakeClient.calls = []
        self.assertEqual(download.finalize_partition_manifest(self.args, RELEASE), (directory, manifest))
        self.assertEqual(FakeClient.calls, [])

    def test_null_logrecno_partition_retains_missing_numeric_identifier(self):
        plan = download.seed_partition_plan(self.args, RELEASE)
        null = [partition for partition in plan["partitions"] if partition["kind"] == "null"]
        self.assertEqual(len(null), 1)
        self.assertEqual(null[0]["expected_rows"], 1)
        self.assertTrue(download.download_partition(self.args, RELEASE, null[0]["id"]))
        state = legacy.read_json(self.root / f"partitions/{null[0]['id']}/state.json")
        payload = self.root / f"partitions/{null[0]['id']}" / state["pages"][0]["file"]
        self.assertNotIn("logrecno", json.loads(gzip.decompress(payload.read_bytes()))[0])

    def test_state_fallback_counts_every_publisher_group_including_null(self):
        FakeClient.numeric = False
        FakeClient.rows = [record("row-z", 1, "AK"), record("row-a", 2, "AL"), record("row-r", 3, None)]
        FakeClient.rows[-1]["blockcode"] = None
        plan = download.seed_partition_plan(self.args, RELEASE)
        self.assertEqual(plan["strategy"], "exact publisher state groups")
        self.assertEqual(sum(partition["expected_rows"] for partition in plan["partitions"]), 3)
        self.assertTrue(any(partition["predicate"] == "stateabbr IS NULL" for partition in plan["partitions"]))
        self.finish_partitions(plan)
        directory, manifest = download.finalize_partition_manifest(self.args, RELEASE)
        null_page = next(page for page in manifest["pages"] if page["geography_quality"]["nonstandard_state_rows"])
        self.assertEqual(null_page["geography_quality"], {"nonstandard_block_rows": 1, "nonstandard_state_rows": 1})
        self.assertEqual(json.loads(gzip.decompress((directory / null_page["file"]).read_bytes())), [FakeClient.rows[-1]])

    def test_completed_partition_repairs_its_storage_ledger_without_requests(self):
        plan = download.seed_partition_plan(self.args, RELEASE)
        identifier = plan["partitions"][0]["id"]
        download.download_partition(self.args, RELEASE, identifier)
        state = legacy.read_json(self.root / f"partitions/{identifier}/state.json")
        ledger = legacy.read_json(self.root / "partition-storage.json")
        ledger["partitions"][identifier] = 0
        legacy.save_json(self.root / "partition-storage.json", ledger)
        FakeClient.calls = []
        self.assertTrue(download.download_partition(self.args, RELEASE, identifier))
        self.assertEqual(FakeClient.calls, [])
        ledger = legacy.read_json(self.root / "partition-storage.json")
        self.assertEqual(ledger["partitions"][identifier], sum(page["bytes"] for page in state["pages"]))

    def test_numeric_ranges_cover_negative_fractional_bounds_and_limit_job_count(self):
        partitions = download._numeric_partitions(dict(rows="20", nonnull="19", minimum="-0.5", maximum="999999999"))
        self.assertLessEqual(len(partitions), download.MAX_PARTITIONS)
        numeric = [part for part in partitions if part["kind"] == "numeric"]
        self.assertLessEqual(Decimal(numeric[0]["lower"]), Decimal("-0.5"))
        self.assertGreater(Decimal(numeric[-1]["upper"]), Decimal("999999999"))
        self.assertTrue(all(left["upper"] == right["lower"] for left, right in zip(numeric, numeric[1:])))
        for invalid in ("NaN", "Infinity", "-Infinity"):
            with self.assertRaisesRegex(ValueError, "not finite"):
                download._numeric_partitions(dict(rows="1", nonnull="1", minimum=invalid, maximum="5"))

    def test_wrong_partition_rows_and_insufficient_space_stop_without_checkpoint(self):
        plan = download.seed_partition_plan(self.args, RELEASE)
        identifier = plan["partitions"][1]["id"]
        FakeClient.ignore_partition = True
        with self.assertRaisesRegex(ValueError, "outside its numeric partition"):
            download.download_partition(self.args, RELEASE, identifier)
        self.assertFalse((self.root / f"partitions/{identifier}/state.json").exists())
        FakeClient.ignore_partition = False
        FakeClient.calls = []
        with patch.object(download.shutil, "disk_usage", return_value=SimpleNamespace(free=1)):
            with self.assertRaisesRegex(legacy.FCCPageTransportHold, "free-space reserve"):
                download.download_partition(self.args, RELEASE, identifier)
        self.assertEqual(FakeClient.calls, [])

    def test_partitions_share_original_cooldown_and_edition_pacing(self):
        plan = download.seed_partition_plan(self.args, RELEASE)
        download.download_partition(self.args, RELEASE, plan["partitions"][0]["id"])
        page = next(call for call in FakeClient.calls if call[0].startswith("page-"))
        self.assertEqual(page[3]["cooldown_path"], self.root.parent.parent / "fcc-api-cooldown.json")
        self.assertEqual(page[3]["pacing_path"], self.root / "request-pacing.json")

    def test_old_sequential_entrypoint_cannot_extend_frozen_prefix(self):
        download.seed_partition_plan(self.args, RELEASE)
        FakeClient.calls = []
        with self.assertRaisesRegex(ValueError, "partition plan"):
            legacy.download_pages(self.args, RELEASE)
        self.assertEqual(FakeClient.calls, [])


if __name__ == "__main__":
    unittest.main()
