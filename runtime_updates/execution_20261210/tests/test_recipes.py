import csv
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

UPDATE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(UPDATE))
sys.path.insert(0, str(UPDATE / "adapters"))
from substancenet_recipes import build_plan, apply_collection_revisions
import source_pipeline as pipeline

try:
    import pyarrow as arrow
    import pyarrow.compute as compute
    import pyarrow.parquet as parquet
except ImportError:
    arrow = compute = parquet = None


WONDER_MONTHLY_RATE_AND_POPULATION_FIELDS = [
    "Population", "Crude Rate", "Crude Rate Lower 95% Confidence Interval",
    "Crude Rate Upper 95% Confidence Interval"]


def wonder_export(deaths=("0", "Suppressed"), *, monthly_values=None, year=2018, first_month=1,
                  county_name="Autauga County, AL", county_code="01001"):
    fields = ["Notes", "Residence County (without Puerto Rico)",
              "Residence County (without Puerto Rico) Code", "Month", "Month Code",
              "Deaths"] + WONDER_MONTHLY_RATE_AND_POPULATION_FIELDS
    text = io.StringIO()
    writer = csv.writer(text, delimiter="\t", lineterminator="\n")
    writer.writerow(fields)
    for month, death in enumerate(deaths, first_month):
        values = monthly_values[month - first_month] if monthly_values is not None else ["Not Applicable"] * 4
        writer.writerow(["", county_name, county_code, f"{year}/{month:02}", f"{year}/{month:02}",
                         death, *values])
    text.write('"---"\nSuggested Citation:\nCaveats:\nQuery Parameters:\n')
    return text.getvalue().encode()


class RecipeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.repo = self.base / "repo"
        self.snapshot = "first-2025-12"
        self.snap = self.repo / "snapshots" / self.snapshot
        self.snap.mkdir(parents=True)
        pipeline.save(self.snap / "manifest.json", dict(snapshot=self.snapshot, end_month="2025-12",
                      snapshot_date="2026-12-10", files={"row_01/unchanged.csv": "old-recorded-hash"}))

    def tearDown(self):
        self.temp.cleanup()

    def test_collection_revisions_reopen_corrected_preparations_without_global_revision_change(self):
        tasks = [dict(id="fbi", argv=["python", "/runtime/adapters/source_pipeline.py", "fbi"], revision="old"),
                 dict(id="acs2018", argv=["python", "/runtime/adapters/acs_pipeline.py", "prepare", "--year", "2018"], revision="old"),
                 dict(id="acs2023", argv=["python", "/runtime/adapters/acs_pipeline.py", "prepare", "--year", "2023"], revision="old"),
                 dict(id="cms", argv=["python", "/runtime/adapters/cms_fcc_pipeline.py", "cms"], revision="old"),
                 dict(id="wonder", argv=["python", "/runtime/adapters/source_pipeline.py", "wonder"], revision="old"),
                 dict(id="register", argv=["python", "/runtime/adapters/source_pipeline.py", "integrate"], revision="old")]
        apply_collection_revisions(tasks)
        revised = {task["id"]: task["revision"] for task in tasks}
        self.assertEqual(revised["fbi"], "old+release-api-2+fbi-context-2")
        self.assertEqual(revised["acs2018"], "old+release-api-2+acs-nested-2")
        self.assertEqual(revised["acs2023"], "old+release-api-2")
        self.assertEqual(revised["cms"], "old+release-api-2")
        self.assertEqual(revised["wonder"], "old")
        self.assertEqual(revised["register"], "old")
        apply_collection_revisions(tasks)
        self.assertEqual({task["id"]: task["revision"] for task in tasks}, revised)

    def test_wonder_zero_and_suppression_are_distinct(self):
        metadata = dict(coverage_start="2018-01", coverage_end="2018-02", native_time_step="monthly", status_in_source="final")
        rows, counts = pipeline.parse_wonder_records(wonder_export(), metadata, "D176-2018-heroin-monthly-01.tsv")
        self.assertEqual([r["Deaths"] for r in rows], ["0", "Suppressed"])
        self.assertEqual([r["Deaths flag"] for r in rows], ["observed", "suppressed_by_source"])
        self.assertEqual(counts["zero_deaths"], 1)
        with self.assertRaises(ValueError):
            pipeline.parse_wonder_records(wonder_export(("3",)), metadata, "D176-2018-heroin-monthly-01.tsv")

    def test_wonder_monthly_markers_preserve_source_values_and_death_flags(self):
        monthly_values = [
            ["Not Available"] * 4,
            ["Not Applicable"] * 4,
            ["Not Available", "Not Applicable", "Not Available", "Not Applicable"]]
        content = wonder_export(("0", "Suppressed", "Not Available"), monthly_values=monthly_values,
                                year=2022, first_month=8, county_name="Middlesex County, CT", county_code="09007")
        for status in ("final", "provisional"):
            with self.subTest(status=status):
                metadata = dict(coverage_start="2022-08", coverage_end="2022-10",
                                native_time_step="monthly", status_in_source=status)
                rows, counts = pipeline.parse_wonder_records(content, metadata, "D176-2022-any-opioid-monthly-07.tsv")
                self.assertEqual([r["Deaths"] for r in rows], ["0", "Suppressed", "Not Available"])
                observed_flag = "observed" if status == "final" else "provisional"
                self.assertEqual([r["Deaths flag"] for r in rows],
                                 [observed_flag, "suppressed_by_source", "unavailable_in_source"])
                self.assertEqual(counts, {observed_flag: 1, "suppressed_by_source": 1,
                                         "unavailable_in_source": 1, "zero_deaths": 1})
                self.assertEqual([[r[field] for field in WONDER_MONTHLY_RATE_AND_POPULATION_FIELDS]
                                  for r in rows], monthly_values)

    def test_wonder_unexpected_monthly_values_identify_the_source_cell(self):
        metadata = dict(coverage_start="2022-08", coverage_end="2022-08",
                        native_time_step="monthly", status_in_source="final")
        filename = "D176-2022-any-opioid-monthly-07.tsv"
        for index, field in enumerate(WONDER_MONTHLY_RATE_AND_POPULATION_FIELDS):
            for unexpected in ("0", "12.5", "Suppressed", "Unavailable", "not available", "Not Available ",
                               "", "https://user:secret@example.invalid"):
                with self.subTest(field=field, value=unexpected):
                    monthly_values = ["Not Applicable"] * 4
                    monthly_values[index] = unexpected
                    content = wonder_export(("0",), monthly_values=[monthly_values], year=2022, first_month=8,
                                            county_name="Middlesex County, CT", county_code="09007")
                    with self.assertRaises(ValueError) as raised:
                        pipeline.parse_wonder_records(content, metadata, filename)
                    self.assertEqual(str(raised.exception),
                                     f"Unexpected monthly rate or denominator in {filename}: "
                                     f"field={field}, county=09007, month=2022-08")

    def test_incremental_registration_does_not_audit_other_sources(self):
        work = self.base / "work"
        work.mkdir()
        original = work / "value.csv"
        original.write_text("county,value\n01001,2\n")
        package = pipeline.new_package(self.snapshot, "row_50")
        pipeline.add_file(package, original, "value.csv")
        pipeline.finish(work, package)
        args = SimpleNamespace(candidate=work / "package", snapshot=self.snapshot, repo=self.repo,
                               workspace=self.base / "import")
        args.workspace.mkdir()
        pipeline.integrate(args)
        overall = pipeline.read(self.snap / "manifest.json")
        self.assertEqual(overall["files"]["row_01/unchanged.csv"], "old-recorded-hash")
        self.assertEqual((self.snap / "row_50/value.csv").read_bytes(), original.read_bytes())
        with patch.object(pipeline, "digest", wraps=pipeline.digest) as hash_file:
            pipeline.integrate(args)
        hashed = [str(call.args[0]) for call in hash_file.call_args_list]
        self.assertFalse(any(value.endswith("value.csv") for value in hashed))

    def test_registration_detects_changed_candidate(self):
        work = self.base / "changed"
        work.mkdir()
        source = work / "a.csv"
        source.write_text("a\n1\n")
        package = pipeline.new_package(self.snapshot, "row_50")
        pipeline.add_file(package, source, source.name)
        pipeline.finish(work, package)
        source.write_text("a\n2\n")
        with self.assertRaises(ValueError):
            pipeline.integrate(SimpleNamespace(candidate=work / "package", snapshot=self.snapshot,
                               repo=self.repo, workspace=work))

    def test_cleanup_requires_registered_copy_and_preserves_receipts(self):
        processing_root = self.base / "processing"
        work = processing_root / "job"
        work.mkdir(parents=True)
        artifact = work / "derived.parquet"
        artifact.write_bytes(b"fixture-table")
        receipt = work / "checks.json"
        pipeline.save(receipt, {"rows": 2})
        package = pipeline.new_package(self.snapshot, "row_56")
        pipeline.add_file(package, artifact, "county-flows/2021-JT00.parquet")
        pipeline.add_file(package, receipt, "county-flows/2021-JT00.json")
        pipeline.finish(work, package)
        import_dir = processing_root / "register"
        import_dir.mkdir()
        args = SimpleNamespace(candidate=work / "package", snapshot=self.snapshot, repo=self.repo, workspace=import_dir)
        pipeline.integrate(args)
        result = pipeline.reclaim_package(self.repo, work / "package", processing_root)
        self.assertEqual(result["removed"], 1)
        self.assertFalse(artifact.exists())
        self.assertTrue(receipt.exists())
        self.assertTrue((self.snap / "row_56/county-flows/2021-JT00.parquet").exists())

    def test_cleanup_does_not_remove_changed_or_unregistered_original(self):
        work = self.base / "processing/job"
        work.mkdir(parents=True)
        path = work / "raw.gz"
        path.write_bytes(b"raw-original")
        package = pipeline.new_package(self.snapshot, "row_56")
        pipeline.track_external_reclaim(package, path.name, path,
                                       {"file_bytes": path.stat().st_size, "sha256": pipeline.digest(path)})
        pipeline.finish(work, package)
        row = self.snap / "row_56"
        row.mkdir()
        pipeline.save(row / "manifest.json", {"files": {}, "external_originals": {}})
        result = pipeline.reclaim_package(self.repo, work / "package", work.parent)
        self.assertEqual(result["removed"], 0)
        self.assertTrue(path.exists())

    def test_cleanup_reclaims_both_owned_hardlinks(self):
        work = self.base / "processing/job"
        work.mkdir(parents=True)
        original = work / "original file.csv"
        original.write_text("county,value\n01001,5\n")
        asset = work / "original.file.csv"
        os.link(original, asset)
        entry = dict(file_bytes=original.stat().st_size, sha256=pipeline.digest(original),
                     release_asset_id=123, asset_url="https://example.invalid/fixture", source_address="https://example.invalid/source")
        package = pipeline.new_package(self.snapshot, "row_29")
        package["external_originals"][original.name] = entry
        pipeline.track_external_reclaim(package, original.name, asset, entry)
        pipeline.track_external_reclaim(package, original.name, original, entry)
        pipeline.finish(work, package)
        pipeline.integrate(SimpleNamespace(repo=self.repo, snapshot=self.snapshot, candidate=work / "package", workspace=work / "import"))
        result = pipeline.reclaim_package(self.repo, work / "package", work.parent)
        self.assertEqual(result["removed"], 2)
        self.assertFalse(original.exists())
        self.assertFalse(asset.exists())

    def test_plan_excludes_already_registered_wonder_derivatives(self):
        row = self.snap / "row_09"
        row.mkdir()
        first = "D176-2018-heroin-monthly-01.tsv"
        second = "D176-2019-heroin-monthly-01.tsv"
        pipeline.save(row / "manifest.json", {"files": {
            first: "input1", second: "input2", f"monthly-tables/{Path(first).stem}.parquet": "table1"}})
        # Isolate the recipe currently under test; CMS/FCC has its own fixtures.
        with patch.dict(sys.modules, {"adapters.cms_fcc_pipeline": SimpleNamespace(build_tasks=lambda *a: {"tasks": []})}):
            plan = build_plan(self.repo, self.base / "jobs", UPDATE, python_executable=sys.executable)
        identifiers = {task["id"] for task in plan["tasks"]}
        self.assertIn("wonder-monthly-2019", identifiers)
        self.assertNotIn("wonder-monthly-2018", identifiers)
        prepare = next(task for task in plan["tasks"] if task["id"] == "wonder-monthly-2019")
        register = next(task for task in plan["tasks"] if task["id"] == "wonder-monthly-2019-register")
        self.assertFalse(prepare["writes_checkout"])
        self.assertTrue(register["writes_checkout"])
        self.assertEqual(register["dependencies"], [prepare["id"]])

    def test_plan_preserves_all_lehd_job_types(self):
        row = self.snap / "row_56"
        row.mkdir()
        pipeline.save(row / "manifest.json", {"files": {}, "external_originals": {}})
        evidence = self.repo / "access_test/row_56/research_fixture"
        evidence.mkdir(parents=True)
        with (evidence / "lodes8-od-inventory.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["filename", "workplace", "part", "job_type", "year", "bytes"])
            writer.writeheader()
            for job in pipeline.JOB_TYPES:
                for kind in ("main", "aux"):
                    writer.writerow(dict(filename=f"al_od_{kind}_{job}_2021.csv.gz", workplace="al", part=kind,
                                         job_type=job, year="2021", bytes=100))
        with patch.dict(sys.modules, {"adapters.cms_fcc_pipeline": SimpleNamespace(build_tasks=lambda *a: {"tasks": []})}):
            plan = build_plan(self.repo, self.base / "jobs", UPDATE, python_executable=sys.executable)
        task = next(task for task in plan["tasks"] if task["id"] == "lehd-2021")
        self.assertEqual(task["reserve_bytes"], 2_000_001_200)
        self.assertNotIn("JT00", task["argv"])

    def test_relevant_fbi_context_does_not_store_unrelated_incidents(self):
        tables = {
            "drug": [{"property_id": "p1"}],
            "NIBRS_PROPERTY.csv": [{"property_id": "p1", "incident_id": "i1"},
                                    {"property_id": "unrelated", "incident_id": "i2"}],
            "NIBRS_incident.csv": [{"incident_id": "i1", "agency_id": "a1"},
                                    {"incident_id": "i2", "agency_id": "a2"}],
            "agencies.csv": [{"agency_id": "a1"}, {"agency_id": "a2"}],
        }
        parser = SimpleNamespace(MEMBER="drug", NATIVE=("property_id",),
            REQUIRED_CONTEXT={name: () for name in (*tables, "NIBRS_SUSPECTED_DRUG_TYPE.csv", "NIBRS_DRUG_MEASURE_TYPE.csv")},
            read_table=lambda archive, member, *args, **kwargs: iter(tables[member]),
            unique_index=lambda *args, **kwargs: {"lookup": "preserved"})
        members = {name: name for name in parser.REQUIRED_CONTEXT}
        properties, incidents, agencies, types, units = pipeline.relevant_fbi_context(parser, None, members, {}, legacy=False)
        self.assertEqual(set(properties), {"p1"})
        self.assertEqual(set(incidents), {"i1"})
        self.assertEqual(set(agencies), {"a1"})
        self.assertEqual(types, units)

    def test_fbi_403_holds_other_tasks_without_repeating_requests(self):
        workspace = self.base / "fbi"
        acquisition = workspace / "acquisition"
        acquisition.mkdir(parents=True)
        pipeline.save(acquisition / "batch.json", {"staged_not_published": [], "failures": [{"error": "broker_non_200"}]})
        pipeline.save(acquisition / "receipts/broker.json", {"http_status": 403})
        args = SimpleNamespace(workspace=workspace, repo=self.repo)
        with patch.object(pipeline.subprocess, "run", side_effect=AssertionError("must not retry")):
            with self.assertRaises(RuntimeError):
                pipeline.collect_fbi_original(args, "nibrs/incident/2024/RI-2024.zip", acquisition)
            with self.assertRaises(RuntimeError):
                pipeline.collect_fbi_original(args, "nibrs/incident/2024/VT-2024.zip", acquisition)
        self.assertEqual(pipeline.read(workspace.parent / "fbi-access-hold.json")["status"], 403)

    def test_fbi_transient_retry_is_bounded_and_preserves_failed_receipts(self):
        workspace = self.base / "fbi-transient"
        acquisition = workspace / "acquisition"
        acquisition.mkdir(parents=True)
        clock = [1000.0]
        calls = []
        def failure(argv, cwd):
            calls.append(argv)
            pipeline.save(cwd / "batch.json", {"staged_not_published": [], "failures": [{"error": "broker_non_200"}]})
            pipeline.save(cwd / "receipts/broker.json", {"http_status": 503})
        args = SimpleNamespace(workspace=workspace, repo=self.repo)
        with patch.object(pipeline.subprocess, "run", side_effect=failure), \
             patch.object(pipeline.time, "time", side_effect=lambda: clock[0]), \
             patch.object(pipeline.time, "sleep", side_effect=lambda seconds: clock.__setitem__(0, clock[0] + seconds)):
            with self.assertRaises(RuntimeError):
                pipeline.collect_fbi_original(args, "nibrs/incident/2024/RI-2024.zip", acquisition)
        self.assertEqual(len(calls), 3)
        self.assertEqual(pipeline.read(workspace / "fbi-retry.json")["retries"], 2)
        self.assertTrue((workspace / "acquisition-failed-1/receipts/broker.json").exists())
        self.assertTrue((workspace / "acquisition-failed-2/receipts/broker.json").exists())

    def test_published_release_lookup_never_lists_all_releases(self):
        release = dict(id=7, tag_name="known", draft=False, target_commitish="commit")
        service = SimpleNamespace(request=Mock(return_value=release), pages=Mock(side_effect=AssertionError("no inventory scan")))
        result = pipeline.find_release_for_upload(service, "/repos/owner/project", self.base / "job", "known")
        self.assertEqual(result, release)
        service.request.assert_called_once_with("GET", "/repos/owner/project/releases/tags/known", {200, 404})
        service.pages.assert_not_called()

    def test_draft_catalog_is_cached_across_independent_jobs(self):
        release = dict(id=8, tag_name="draft", draft=True, target_commitish="commit")
        service = SimpleNamespace(request=Mock(return_value={"status": 404}), pages=Mock(return_value=iter([release])))
        result = pipeline.find_release_for_upload(service, "/repos/owner/project", self.base / "job-a", "draft")
        self.assertEqual(result["id"], 8)
        self.assertIsNone(pipeline.find_release_for_upload(service, "/repos/owner/project", self.base / "job-b", "new-tag"))
        service.pages.assert_called_once()

    def test_uncertain_upload_uses_saved_release_id(self):
        release = dict(id=9, tag_name="draft", draft=True, target_commitish="commit")
        service = SimpleNamespace(request=Mock(return_value=release), pages=Mock())
        self.assertEqual(pipeline.find_release_for_upload(service, "/repos/owner/project", self.base / "job", "draft", {"release_id": 9}), release)
        service.request.assert_called_once_with("GET", "/repos/owner/project/releases/9", {200, 404})
        service.pages.assert_not_called()

    @unittest.skipIf(arrow is None, "PyArrow is needed for source numeric fixtures")
    def test_county_aggregation_preserves_counts_and_main_aux(self):
        def record(workplace, home, count):
            return dict(w_geocode=workplace, h_geocode=home, createdate="20250101",
                        **{field: str(count) for field in pipeline.COUNT_FIELDS})
        rows = [record("010010001001001", "010030001001001", 2),
                record("010010001001002", "010030001001002", 3)]
        schema = arrow.schema([(field, arrow.string()) for field in pipeline.LEHD_FIELDS])
        batch = arrow.Table.from_pylist(rows, schema=schema).to_batches()[0]
        totals, records = pipeline.aggregate_lehd_batches([batch], "main", arrow, compute)
        self.assertEqual(records, 2)
        self.assertEqual(totals, {("01001", "01003"): [5] * 10})
        with self.assertRaises(ValueError):
            pipeline.aggregate_lehd_batches([batch], "aux", arrow, compute)
        output = self.base / "counts.parquet"
        metadata = pipeline.write_county_table(totals, output, "2021", "JT05", arrow, parquet)
        table = parquet.read_table(output)
        self.assertEqual(table["job_type"].to_pylist(), ["JT05"])
        self.assertEqual(table["S000"].to_pylist(), [5])
        self.assertEqual(metadata["records"], 1)

    @unittest.skipIf(arrow is None, "PyArrow is needed for source numeric fixtures")
    def test_wonder_parquet_completion_reuses_receipt(self):
        row = self.snap / "row_09"
        row.mkdir()
        name = "D176-2022-any-opioid-monthly-07.tsv"
        source = row / name
        monthly_values = [["Not Applicable"] * 4, ["Not Available"] * 4]
        source.write_bytes(wonder_export(("Suppressed", "0"), monthly_values=monthly_values,
                                        year=2022, first_month=7, county_name="Middlesex County, CT", county_code="09007"))
        sidecar = dict(sha256=pipeline.digest(source), file_bytes=source.stat().st_size,
                       coverage_start="2022-07", coverage_end="2022-08", native_time_step="monthly",
                       status_in_source="final", release="D176 final")
        pipeline.save(source.with_suffix(".tsv.sidecar.json"), sidecar)
        pipeline.save(row / "manifest.json", {"files": {name: sidecar["sha256"]}})
        work = self.base / "wonder"
        work.mkdir()
        args = SimpleNamespace(repo=self.repo, snapshot=self.snapshot, workspace=work, year="2022")
        pipeline.wonder(args)
        target = work / "tables" / (source.stem + ".parquet")
        receipt_path = target.with_suffix(".json")
        original_table = parquet.read_table(target)
        original_receipt = receipt_path.read_bytes()
        original_table_identity = pipeline.stat_identity(target)
        self.assertEqual(original_table["Deaths"].to_pylist(), ["Suppressed", "0"])
        self.assertEqual(original_table["Deaths flag"].to_pylist(), ["suppressed_by_source", "observed"])
        self.assertEqual(original_table["Residence County (without Puerto Rico) Code"].to_pylist(), ["09007"] * 2)
        self.assertEqual(original_table["Month Code"].to_pylist(), ["2022/07", "2022/08"])
        for field in WONDER_MONTHLY_RATE_AND_POPULATION_FIELDS:
            self.assertEqual(original_table[field].type, arrow.string())
            self.assertEqual(original_table[field].to_pylist(), ["Not Applicable", "Not Available"])
        self.assertEqual(pipeline.read(receipt_path)["death_flags"],
                         {"observed": 1, "suppressed_by_source": 1, "zero_deaths": 1})
        with patch.object(pipeline, "parse_wonder_records", side_effect=AssertionError("should reuse")), \
             patch.object(parquet, "write_table", side_effect=AssertionError("should reuse")):
            pipeline.wonder(args)
        self.assertTrue(parquet.read_table(target).equals(original_table, check_metadata=True))
        self.assertEqual(pipeline.stat_identity(target), original_table_identity)
        self.assertEqual(receipt_path.read_bytes(), original_receipt)


if __name__ == "__main__":
    unittest.main()
