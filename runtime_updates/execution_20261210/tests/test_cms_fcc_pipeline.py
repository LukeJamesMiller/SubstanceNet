"""Offline native CMS/FCC recipe and artifact checks; no network operations."""
from pathlib import Path
from types import SimpleNamespace
import csv
import hashlib
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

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
        self.assertEqual(len(plan["tasks"]), 4)
        for prepare, integrate in zip(plan["tasks"][::2], plan["tasks"][1::2]):
            self.assertEqual(integrate["dependencies"], [prepare["id"]])
            self.assertTrue(integrate["writes_checkout"])
            self.assertEqual(prepare["timeout_seconds"], 14400)
            self.assertEqual(len(plan["publication_paths"][integrate["id"]]), 2)


if __name__ == "__main__":
    unittest.main()
