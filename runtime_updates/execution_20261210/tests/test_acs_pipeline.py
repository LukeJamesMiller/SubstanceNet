"""Offline ACS source planning and native county-reader checks."""
from pathlib import Path
from types import SimpleNamespace
import csv
import hashlib
import io
import json
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "adapters"))
import acs_pipeline as adapter


class ACSChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()

    def tearDown(self):
        self.temporary.cleanup()

    def listing(self, relative, names):
        path = self.repo / "collection_records/acs-summary-file/listings" / relative / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f'<a href="{name}">{name}</a>' for name in names))

    def make_zip(self, name, members):
        path = self.root / name
        with ZipFile(path, "w") as archive:
            for member, data in members.items():
                archive.writestr(member, data)
        return path

    def sequence_fixture(self, year=2018):
        prefix = ["FILEID", "FILETYPE", "STUSAB", "CHARITER", "SEQUENCE", "LOGRECNO"]
        geo = ["STUSAB", "SUMLEVEL", "COMPONENT", "LOGRECNO", "STATE", "COUNTY", "GEOID"]
        fields = prefix + ["B01001_001", "B01001_002"]
        dictionary = {"geography": {"fields": geo}, "sequences": {"0001": {kind: {"fields": fields} for kind in ("e", "m")}}}
        rows = [["AL", "040", "00", "0000001", "01", "", "04000US01"],
                ["AL", "050", "00", "0000002", "01", "001", "05000US01001"],
                ["AL", "050", "00", "0000003", "01", "003", "05000US01003"]]
        out = io.StringIO()
        csv.writer(out).writerows(rows)
        geography = self.make_zip("geo.zip", {f"geo/g{year}5al.csv": out.getvalue()})
        members = {}
        for kind in ("e", "m"):
            out = io.StringIO()
            csv.writer(out).writerows([["ACSSF", f"{year}{kind}5", "al", "000", "0001", "0000001", "99", "99"],
                                      ["ACSSF", f"{year}{kind}5", "al", "000", "0001", "0000002", "123", "."],
                                      ["ACSSF", f"{year}{kind}5", "al", "000", "0001", "0000003", "-666666666", ""]])
            members[f"all/{kind}{year}5al0001000.txt"] = out.getvalue()
        data = self.make_zip("data.zip", members)
        return data, geography, dictionary

    def test_sequence_inventory_uses_exact_listed_extension_and_companions(self):
        self.listing("2017/data/5_year_entire_sf", ["All_Geographies_Not_Tracts_Block_Groups.tar", "Tracts_Block_Groups_Only.tar", "2017_ACS_Geography_Files.zip"])
        self.listing("2017/data", ["2017_5yr_Summary_FileTemplates.zip"])
        items = adapter.edition_items(self.repo, 2017)
        self.assertEqual([item["role"] for item in items], ["data", "geography", "templates"])
        self.assertTrue(items[0]["source_address"].endswith(".tar"))
        self.assertFalse(any(item["file_name"].startswith("Tracts_") for item in items))

    def test_table_inventory_never_substitutes_one_year_companions(self):
        self.listing("2021/table-based-SF/data/5YRData", ["5YRData.zip"])
        self.listing("2021/table-based-SF/documentation", ["Geos20215YR.txt", "ACS20215YR_Table_Shells.txt", "Geos20211YR.txt", "ACS20211YR_Table_Shells.txt"])
        items = adapter.edition_items(self.repo, 2021)
        self.assertEqual([item["file_name"] for item in items], ["5YRData.zip", "Geos20215YR.txt", "ACS20215YR_Table_Shells.txt"])

    def test_native_sequence_reader_preserves_margin_estimate_markers_and_fips(self):
        data, geography, dictionary = self.sequence_fixture()
        rows = list(adapter.iter_sequence_counties(data, geography, 2018, dictionary))
        self.assertEqual(len(rows), 4)
        self.assertEqual({row["geo_code"] for row in rows}, {"01001", "01003"})
        self.assertEqual({row["measure_kind"] for row in rows}, {"estimate", "margin_of_error"})
        self.assertEqual(rows[0]["coverage_start"], "2014-01-01")
        self.assertEqual(rows[0]["values"]["B01001_002"], ".")
        self.assertEqual(rows[1]["values"]["B01001_001"], "-666666666")
        self.assertEqual(rows[1]["values"]["B01001_002"], "")

    def test_native_table_reader_keeps_pooled_dates_and_E_M_columns(self):
        path = self.make_zip("table.zip", {"ACS2021/acsdt5y2021-b01001.dat":
            "GEO_ID|B01001_E001|B01001_M001\n0400000US01|1234|5\n0500000US01001|100|20\n0500000US01003|-666666666|\n"})
        rows = list(adapter.iter_table_counties(path, 2021))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["geo_code"], "01001")
        self.assertEqual(rows[0]["values"], {"B01001_E001": "100", "B01001_M001": "20"})
        self.assertEqual(rows[0]["coverage_start"], "2017-01-01")
        self.assertEqual(rows[0]["coverage_end"], "2021-12-31")
        self.assertEqual(rows[1]["values"]["B01001_M001"], "")

    def test_archive_profile_does_not_run_full_crc_audit(self):
        data, _, _ = self.sequence_fixture()
        with patch.object(ZipFile, "testzip", side_effect=AssertionError("No exhaustive re-read")):
            profile = adapter.archive_profile(data, 2018, "data")
        self.assertEqual(profile["sequence_pairs"], 1)
        self.assertEqual(profile["jurisdictions"], ["al"])

    def nested_sequence_fixture(self, year, extra_members=None):
        data, geography, dictionary = self.sequence_fixture(year)
        with ZipFile(data) as archive:
            members = {Path(name).name: archive.read(name) for name in archive.namelist()}
        state_zip = self.root / "state.zip"
        with ZipFile(state_zip, "w") as archive:
            for member, payload in members.items():
                archive.writestr(member, payload, compress_type=ZIP_DEFLATED)
            for member, payload in (extra_members or {}).items():
                archive.writestr(member, payload)
        container = "Alabama_All_Geographies_Not_Tracts_Block_Groups.zip"
        # Confirmed publisher headers: 2017 TAR wraps state ZIPs; 2018–2020
        # outer ZIPs store the same state ZIP names, containing eYYYY5al0001000.txt.
        # https://www2.census.gov/programs-surveys/acs/summary_file/{year}/data/5_year_entire_sf/
        if year == 2017:
            data = self.root / "All_Geographies_Not_Tracts_Block_Groups.tar"
            with tarfile.open(data, "w") as archive:
                archive.add(state_zip, arcname=container)
        else:
            data = self.make_zip("All_Geographies_Not_Tracts_Block_Groups.zip", {container: state_zip.read_bytes()})
        return data, geography, dictionary, container

    def test_publisher_nested_layouts_profile_and_read_both_native_kinds(self):
        for year in range(2017, 2021):
            with self.subTest(year=year):
                data, geography, dictionary, container = self.nested_sequence_fixture(year)
                original = hashlib.sha256(data.read_bytes()).hexdigest()
                profile = adapter.archive_profile(data, year, "data")
                self.assertEqual(profile["sequence_pairs"], 1)
                self.assertEqual(profile["sequence_containers"], [container])
                self.assertEqual(profile["jurisdictions"], ["al"])
                rows = list(adapter.iter_sequence_counties(data, geography, year, dictionary, sequences=[1]))
                self.assertEqual(len(rows), 4)
                self.assertEqual({row["measure_kind"] for row in rows}, {"estimate", "margin_of_error"})
                self.assertEqual({row["geo_code"] for row in rows}, {"01001", "01003"})
                self.assertEqual({row["coverage_start"] for row in rows}, {f"{year-4}-01-01"})
                self.assertEqual(rows[0]["values"]["B01001_002"], ".")
                self.assertEqual(rows[1]["values"]["B01001_001"], "-666666666")
                self.assertEqual(rows[1]["values"]["B01001_002"], "")
                self.assertTrue(all(row["source_member"].startswith(container + "!") for row in rows))
                self.assertEqual(hashlib.sha256(data.read_bytes()).hexdigest(), original)

    def test_nested_profile_reads_directories_without_scanning_state_payloads(self):
        data, _, _, _ = self.nested_sequence_fixture(2018, {"unselected-padding.bin": b"x" * 2_000_000})
        read = adapter.ArchiveMemberSlice.read
        consumed = []

        def measured_read(stream, size=-1):
            payload = read(stream, size)
            consumed.append(len(payload))
            return payload

        with patch.object(adapter.ArchiveMemberSlice, "read", measured_read), patch.object(ZipFile, "testzip", side_effect=AssertionError("No exhaustive re-read")):
            profile = adapter.archive_profile(data, 2018, "data")
        self.assertEqual(profile["sequence_pairs"], 1)
        self.assertLess(sum(consumed), 100_000)

    def test_nested_missing_margin_and_cross_container_pairing_remain_failures(self):
        inner = self.make_zip("estimate.zip", {"e20185al0001000.txt": "unused"})
        members = {"Alabama_All_Geographies_Not_Tracts_Block_Groups.zip": inner.read_bytes()}
        data = self.make_zip("unpaired.zip", members)
        with self.assertRaisesRegex(ValueError, "al/0001: missing m"):
            adapter.archive_profile(data, 2018, "data")
        margin = self.make_zip("margin.zip", {"m20185al0001000.txt": "unused"})
        members["Alaska_All_Geographies_Not_Tracts_Block_Groups.zip"] = margin.read_bytes()
        data = self.make_zip("cross-container.zip", members)
        with self.assertRaisesRegex(ValueError, "different nested archives"):
            adapter.archive_profile(data, 2018, "data")

    def test_duplicate_native_kind_and_unrecognized_archive_are_diagnostic_failures(self):
        data, _, _ = self.sequence_fixture()
        with ZipFile(data, "a") as archive:
            archive.writestr("other/e20185al0001000.txt", "unused")
        with self.assertRaisesRegex(ValueError, "repeats a native e member"):
            adapter.archive_profile(data, 2018, "data")
        unexpected = self.make_zip("unexpected.zip", {"unexpected-layout.zip": "unused"})
        with self.assertRaisesRegex(ValueError, "sample members.*unexpected-layout.zip"):
            adapter.archive_profile(unexpected, 2018, "data")

    def test_invalid_county_width_and_missing_pair_are_material_failures(self):
        _, geo, dictionary = self.sequence_fixture()
        data = self.make_zip("bad.zip", {"e20185al0001000.txt": "ACSSF,2018e5,al,000,0001,0000002\n"})
        with self.assertRaisesRegex(ValueError, "paired"):
            adapter.archive_profile(data, 2018, "data")
        with self.assertRaisesRegex(ValueError, "paired"):
            list(adapter.iter_sequence_counties(data, geo, 2018, dictionary))
        with ZipFile(data, "a") as archive:
            archive.writestr("m20185al0001000.txt", "ACSSF,2018m5,al,000,0001,0000002\n")
        with self.assertRaisesRegex(ValueError, "schema"):
            list(adapter.iter_sequence_counties(data, geo, 2018, dictionary))

    def test_completed_transfer_is_not_downloaded_or_rehashed(self):
        workspace = self.root / "workspace"
        original = workspace / "originals/5YRData.zip"
        original.parent.mkdir(parents=True)
        original.write_bytes(b"existing")
        record = {"status": "complete", "file_bytes": 8, "sha256": "recorded-on-acquisition"}
        original.with_name(original.name + ".receipt.json").write_text(json.dumps(record))
        args = SimpleNamespace(workspace=workspace)
        with patch.object(adapter, "build_opener", side_effect=AssertionError("must not download")):
            actual, receipt = adapter.acquire(args, {"file_name": "5YRData.zip"})
        self.assertEqual(actual, original)
        self.assertEqual(receipt, record)

    def test_complete_native_preparation_publishes_metadata_without_reconstruction(self):
        self.listing("2021/table-based-SF/data/5YRData", ["5YRData.zip"])
        self.listing("2021/table-based-SF/documentation", ["Geos20215YR.txt", "ACS20215YR_Table_Shells.txt"])
        workspace = self.root / "work"
        workspace.mkdir()
        data = self.make_zip("5YRData.zip", {"acsdt5y2021-b01001.dat":
            "GEO_ID|B01001_E001|B01001_M001\n0500000US01001|100|20\n"})
        geo = self.root / "Geos20215YR.txt"
        geo.write_text("GEO_ID|SUMLEVEL|COMPONENT\n0500000US01001|050|00\n")
        shells = self.root / "ACS20215YR_Table_Shells.txt"
        shells.write_text("Table ID|UniqueID|Label\nB01001|B01001_001|Total\n")
        paths = {"data": data, "geography": geo, "shells": shells}
        args = SimpleNamespace(repo=self.repo, workspace=workspace, snapshot="first-2025-12", year=2021)

        def acquire(args, item):
            path = paths[item["role"]]
            return path, dict(item, status="complete", file_bytes=path.stat().st_size,
                              sha256=hashlib.sha256(path.read_bytes()).hexdigest(), retrieved_utc="2026-12-10T00:00:00+00:00")

        def publish(args, records, files, tag, description):
            return {"assets": {name: dict(name=name, id=index+1, size=record["file_bytes"], digest="sha256:"+record["sha256"],
                                          state="uploaded", browser_download_url="https://github.com/LukeJamesMiller/SubstanceNet/releases/download/"+tag+"/"+name)
                               for index, (name, record) in enumerate(records.items())}}

        with patch.object(adapter, "acquire", side_effect=acquire), patch.object(adapter.common, "publish_originals", side_effect=publish):
            adapter.prepare(args)
        package = json.loads((workspace / "package/package.json").read_text())
        self.assertEqual(len(package["external_originals"]), 3)
        self.assertTrue(all(name.startswith("native-2021/") for name in package["external_originals"]))
        self.assertTrue(all(name.startswith(("native-originals/2021/", "native-readers/")) for name in package["files"]))
        self.assertTrue(all(not name.endswith(".parquet") for name in package["files"]))
        self.assertTrue(package["reclaim_candidates"])
        metadata = json.loads((workspace / "reading.json").read_text())
        self.assertEqual(metadata["reader_provenance"]["runtime_adapter"]["version"], adapter.VERSION)
        self.assertEqual(len(metadata["reader_provenance"]["registered_reader"]["sha256"]), 64)

    def partial_fixture(self):
        workspace = self.root / "resume-work"
        original = workspace / "originals/5YRData.zip"
        original.parent.mkdir(parents=True)
        partial = original.with_name(original.name + ".partial")
        partial.write_bytes(b"abc")
        address = adapter.BASE + "2021/table-based-SF/data/5YRData/5YRData.zip"
        record = dict(status="started", source_address=address, response_headers={"ETag": '"fixture-v1"'})
        original.with_name(original.name + ".receipt.json").write_text(json.dumps(record))
        args = SimpleNamespace(workspace=workspace, snapshot="first-2025-12", year=2021)
        item = dict(file_name=original.name, source_address=address)
        return args, item, original

    @staticmethod
    def response(body, status, headers):
        response = io.BytesIO(body)
        response.status = status
        response.headers = headers
        return response

    def test_validated_206_resumes_existing_bytes(self):
        args, item, original = self.partial_fixture()
        requests = []
        response = self.response(b"def", 206, {"Content-Length": "3", "Content-Range": "bytes 3-5/6", "ETag": '"fixture-v1"'})

        def open(request, **kwargs):
            requests.append(request)
            return response

        with patch.object(adapter, "build_opener", return_value=SimpleNamespace(open=open)), patch.object(adapter.shutil, "disk_usage", return_value=SimpleNamespace(free=100_000_000_000)):
            result, receipt = adapter.acquire(args, item)
        self.assertEqual(result, original)
        self.assertEqual(result.read_bytes(), b"abcdef")
        self.assertEqual(receipt["sha256"], hashlib.sha256(b"abcdef").hexdigest())
        self.assertEqual(requests[0].get_header("Range"), "bytes=3-")
        self.assertEqual(requests[0].get_header("If-range"), '"fixture-v1"')
        self.assertEqual(receipt["transfer_mode"], "resumed")

    def test_ignored_range_200_restarts_without_appending(self):
        args, item, original = self.partial_fixture()
        response = self.response(b"UVWXYZ", 200, {"Content-Length": "6", "ETag": '"fixture-v2"'})
        with patch.object(adapter, "build_opener", return_value=SimpleNamespace(open=lambda *a, **k: response)), patch.object(adapter.shutil, "disk_usage", return_value=SimpleNamespace(free=100_000_000_000)):
            result, receipt = adapter.acquire(args, item)
        self.assertEqual(result.read_bytes(), b"UVWXYZ")
        self.assertEqual(receipt["sha256"], hashlib.sha256(b"UVWXYZ").hexdigest())
        self.assertEqual(receipt["transfer_mode"], "restart_after_ignored_range")

    def test_transient_attempts_are_bounded_and_leave_partial(self):
        args, item, original = self.partial_fixture()
        from unittest.mock import Mock
        opener = Mock()
        opener.open.side_effect = TimeoutError("fixture timeout")
        with patch.object(adapter, "build_opener", return_value=opener), patch.object(adapter.time, "sleep"):
            with self.assertRaises(TimeoutError):
                adapter.acquire(args, item)
        self.assertEqual(opener.open.call_count, 3)
        self.assertEqual(original.with_name(original.name + ".partial").read_bytes(), b"abc")

    def test_summary_closes_from_registered_metadata_without_data_reads(self):
        manifest_path = self.repo / "snapshots/first-2025-12/row_47/manifest.json"
        manifest_path.parent.mkdir(parents=True)
        files = {}
        for state in range(52):
            abbreviation = chr(97 + state // 26) + chr(97 + state % 26)
            for sequence in range(1, 123):
                for kind in ("e", "m"):
                    files[f"2012-2016/{abbreviation}/{sequence:04d}/{kind}.csv.gz"] = "recorded"
        files.update({f"2020-2024/B{table:05d}/county.parquet": "recorded" for table in range(1199)})
        files.update({f"native-originals/{year}/reading.json": "recorded" for year in range(2017, 2024)})
        entries = {f"{year}-{role}": {"source_address": f"https://example.invalid/{year}-{role}"}
                   for year in range(2017, 2024) for role in range(3)}
        manifest_path.write_text(json.dumps(dict(files=files, external_originals=entries)))
        def items(repository, year):
            return [dict(source_address=f"https://example.invalid/{year}-{role}") for role in range(3)]
        with patch.object(adapter, "edition_items", side_effect=items), patch.object(adapter.common, "digest", side_effect=AssertionError("No hashing in summaries")), patch.object(adapter, "archive_members", side_effect=AssertionError("No data reads in summaries")):
            summary = adapter.summarize_acs(self.repo, "first-2025-12")
            self.assertEqual((summary["registered"], summary["expected"], summary["remaining"]), (21, 21, 0))
            self.assertEqual(summary["state"], "Complete with limitations")
            entries.pop("2021-0")
            manifest_path.write_text(json.dumps(dict(files=files, external_originals=entries)))
            incomplete = adapter.summarize_acs(self.repo, "first-2025-12")
        self.assertEqual(incomplete["remaining"], 1)
        self.assertEqual(incomplete["state"], "In progress")

    def test_registered_reader_source_is_standalone_and_usable(self):
        namespace = {"__name__": "fixture_native_readers"}
        exec(adapter.reader_source_code(), namespace)
        data, geography, dictionary = self.sequence_fixture()
        rows = list(namespace["iter_sequence_counties"](data, geography, 2018, dictionary))
        self.assertEqual(len(rows), 4)
        for year in (2017, 2018):
            data, geography, dictionary, _ = self.nested_sequence_fixture(year)
            self.assertEqual(len(list(namespace["iter_sequence_counties"](data, geography, year, dictionary))), 4)
        self.assertNotIn("common", namespace)

    def test_plan_skips_registered_source_and_does_not_touch_2016_2024(self):
        self.listing("2021/table-based-SF/data/5YRData", ["5YRData.zip"])
        self.listing("2021/table-based-SF/documentation", ["Geos20215YR.txt", "ACS20215YR_Table_Shells.txt"])
        plan = adapter.build_tasks(self.repo, "first-2025-12", self.root / "volume", self.root / "runtime")
        self.assertEqual([task["id"] for task in plan["tasks"]], ["acs-2021-prepare", "acs-2021-import"])
        manifest = self.repo / "snapshots/first-2025-12/row_47/manifest.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(json.dumps({"external_originals": {str(index): {"source_address": item["source_address"]}
                                                               for index, item in enumerate(adapter.edition_items(self.repo, 2021))}}))
        after = adapter.build_tasks(self.repo, "first-2025-12", self.root / "volume", self.root / "runtime")
        self.assertEqual(after["tasks"], [])


if __name__ == "__main__":
    unittest.main()
