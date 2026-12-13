"""Census semantics and representative-work regression checks."""
from __future__ import annotations

import json
import importlib.util
import gzip
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_census_analysis as analysis
import substancenet_census_measurements as measurements
from substancenet_census_storage import SQLiteStore


def complete(assets=1, products=1):
    return {"version": "census-metadata-1", "complete": True,
            "assets_required": assets, "assets_complete": assets, "assets_pending": 0,
            "products_required": products, "products_complete": products, "products_pending": 0,
            "pending": [], "metadata_pending": []}


def source(row=1, *, local=None, field_names=("county", "value"), sha=None):
    names = list(field_names)
    fields = [{"field_id": f"f{row}-{i}", "name": name, "position": i, "data_type": "string" if i == 0 else "number", "unit": "count" if i else None}
              for i, name in enumerate(names)]
    asset = {"asset_id": f"a{row}", "path": f"row_{row}/data.csv", "role": "original", "registered": True,
             "acquired": True, "format": "csv", "size_bytes": 100, "size_evidence": "Recorded",
             "product_id": f"p{row}", "locations": [], "evidence": [f"row_{row}/manifest.json"]}
    if sha:
        asset["sha256"] = sha
    if local:
        asset["local_path"] = str(local)
        asset["locations"] = [str(local)]
    schema = {"schema_id": f"s{row}", "fields": fields}
    return {"row": row, "name": f"Source {row}", "collection_state": "Complete", "limitation": "",
        "assets": [asset], "schemas": [schema], "fields": fields,
        "tables": [{"table_id": f"t{row}", "asset_id": f"a{row}", "schema_id": f"s{row}", "row_count": 1000,
                    "row_count_evidence": "Recorded", "grain": "county-year", "keys": [names[0]],
                    "coverage": {"reference_period": "2017–2023", "frequency": "annual", "filename_year_hint": "2024"},
                    "evidence": [f"row_{row}/dictionary.json"]}],
        "products": [{"product_id": f"p{row}", "name": "Annual records"}],
        "issues": [], "evidence_completion": complete(), "profiled_utc": "2026-12-13T00:00:00Z", "evidence": []}


class ReportTests(unittest.TestCase):
    def test_disk_metadata_summaries_render_contents_like_ordinary_containers(self):
        with tempfile.TemporaryDirectory() as directory:
            record = source(18)
            record["tables"][0]["grain"] = ["county", "year"]
            record["schemas"][0]["fields"][0]["observed_json_types"] = ["string", "null"]
            record["schemas"][0]["fields"][1]["unit"] = {"measure": "count"}
            record["census_summary"] = {"grains": ["county-year", ["county", "year"]],
                "data_types": ["number", "string"], "physical_types": ["number"], "logical_types": {"count": 1}}
            store = SQLiteStore(Path(directory) / "source.sqlite3")
            try:
                disk_record = store.clone(record)
                ordinary = analysis._source_overview(record)
                disk = analysis._source_overview(disk_record)
                for key in ("native_grains", "field_types", "physical_types", "logical_types", "units"):
                    self.assertEqual(disk[key], ordinary[key], key)
                self.assertEqual(disk["native_grains"], ['["county","year"]', "county-year"])
                self.assertEqual(disk["physical_types"], ["null", "number", "string"])
                self.assertNotIn("DiskSequence(", analysis._encoded(disk))
                self.assertNotIn("DiskMapping(", analysis._encoded(disk))
            finally:
                store.close()

    def test_identical_disk_grains_form_one_contribution_group(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SQLiteStore(Path(directory) / "source.sqlite3")
            try:
                record = source(59)
                tables = store.sequence("separate-table-nodes")
                for index in range(2):
                    tables.append({**record["tables"][0], "table_id": f"t59-{index}", "grain": ["county", "year"]})
                record["tables"] = tables
                contributions = analysis._contributions([record], [], [], {"source_rows": []})
                grains = contributions[0]["native_records_by_grain"]
                self.assertEqual(len(grains), 1)
                self.assertEqual(grains[0]["grain"], '["county","year"]')
                self.assertEqual(grains[0]["tables"], 2)
                self.assertEqual(grains[0]["partition_record_count_subtotal"], 2000)
            finally:
                store.close()

    def test_legacy_declared_types_are_not_reported_as_lost(self):
        record = source()
        legacy = analysis._source_overview(record)
        self.assertEqual(legacy["fields_without_declared_type"], 0)
        self.assertEqual(legacy["fields_with_declared_type_without_logical_annotation"], 2)
        self.assertEqual(legacy["fields_without_logical_type"], 2)
        self.assertEqual(legacy["logical_types"], [])
        rendered = "\n".join(analysis._overview_table([legacy]))
        self.assertIn("recorded types: number, string", rendered)
        self.assertIn("logical annotations not separately recorded", rendered)
        self.assertNotIn("logical types unresolved", rendered)
        # An explicitly unresolved CMS logical type remains unresolved; a
        # transport string is never promoted to a scientific variable type.
        record["schemas"][0]["fields"][0].update(storage_type="string", logical_type=None)
        record["schemas"][0]["fields"][1]["data_type"] = None
        current = analysis._source_overview(record)
        self.assertEqual(current["fields_without_declared_type"], 1)
        self.assertEqual(current["fields_with_declared_type_without_logical_annotation"], 0)
        self.assertEqual(current["fields_without_logical_type"], 2)
        self.assertIn("2 logical types unresolved", "\n".join(analysis._overview_table([current])))

    def test_overview_cache_version_ignores_prior_proxy_labels(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            record = source()
            stale = {"row": 1, "native_grains": ["DiskSequence(path='old.sqlite3', node=1, count=2)"]}
            with patch.object(analysis, "VERSION", "2026-12-census-analysis-3"), patch.object(analysis, "_source_overview", return_value=stale):
                analysis._cached_source_overview(record, output, {})
            current = analysis._cached_source_overview(record, output, {})
            self.assertEqual(current["native_grains"], ["county-year"])
            self.assertEqual(len(list((output / ".source-overview-cache").glob("*.json"))), 2)

    def test_incremental_report_never_opens_payload_and_distinguishes_temporal_hints(self):
        with tempfile.TemporaryDirectory() as directory:
            repository = Path(directory)
            record = source(local=repository / "does-not-exist.csv")
            for field in record["schemas"][0]["fields"]:
                field["storage_type"] = "string"
            record["schemas"][0]["fields"][1]["logical_type"] = "count"
            record["schemas"][0]["fields"][1]["logical_type_evidence"] = "Inferred from targeted sample"
            output = repository / "census" / "snapshot"
            old = output / "REPORT.md"
            old.parent.mkdir(parents=True)
            old.write_text("Census complete from old run")
            with patch.object(analysis, "_representation_probes", side_effect=AssertionError("Must not probe")):
                result = analysis.write_incremental_overview(repository, "snapshot", [record], output,
                    {"run_id": "current-run", "selected_sources_total": 2})
            document = json.loads((output / "OVERVIEW.json").read_text())
            self.assertEqual(result["state"], "partial")
            self.assertEqual(document["selected_sources_total"], 2)
            item = document["source_summaries"][0]
            self.assertIn("reference_period", item["recorded_temporality"])
            self.assertNotIn("filename_year_hint", item["recorded_temporality"])
            self.assertIn("filename_year_hint", item["inferred_temporality"])
            self.assertEqual(item["native_grains"], ["county-year"])
            self.assertIn("number", item["field_types"])
            self.assertEqual(item["physical_types"], ["string"])
            self.assertEqual(item["logical_types"], ["count"])
            self.assertEqual(item["recorded_logical_types"], [])
            self.assertEqual(item["inferred_logical_types"], ["count"])
            self.assertEqual(item["fields_with_inferred_logical_type"], 1)
            self.assertEqual(item["fields_without_logical_type"], 1)
            self.assertIn("partial; census in progress", old.read_text())
            self.assertNotIn("complete from old run", old.read_text())
            # A later overview reuses unchanged source metadata across workers.
            with patch.object(analysis, "_source_overview", side_effect=AssertionError("Should reuse summary cache")):
                analysis.write_incremental_overview(repository, "snapshot", [record], output,
                    {"run_id": "current-run", "selected_sources_total": 2})

    def test_completion_cannot_hide_pending_or_count_mismatch(self):
        record = source()
        record["evidence_completion"]["assets_complete"] = 0
        coverage, _ = analysis._evidence_coverage([record])
        self.assertFalse(coverage["complete"])
        record["evidence_completion"] = complete()
        record["evidence_completion"]["version"] = "native-evidence-2"
        self.assertTrue(analysis._evidence_coverage([record])[0]["complete"])

    def test_storage_deduplicates_only_supported_identity(self):
        first, second, third = source(1, sha="a"*64), source(2, sha="a"*64), source(3)
        assets, objects, issues = analysis._storage_objects([first, second, third])
        self.assertEqual(len(assets), 3)
        self.assertEqual(len(objects), 2)
        self.assertEqual(sum(item["size_bytes"] for item in objects), 200)
        self.assertEqual(len(issues), 0)
        self.assertEqual(next(item for item in objects if item["sha256"])["source_rows"], [1, 2])

    def test_existing_owner_baseline_answer_requires_no_new_file(self):
        with tempfile.TemporaryDirectory() as directory:
            records = [source(row) for row in range(1, 5)]
            baseline, issues = analysis._baseline(Path(directory), records,
                {"owner_answered_questions": [{"key": "census-decision-original_baseline_identity", "title": "Original baseline", "answer": "1, 2, 3, 4"}]})
            self.assertEqual(baseline["source_rows"], [1, 2, 3, 4])
            self.assertEqual(issues, [])
            baseline, issues = analysis._baseline(Path(directory), records,
                {"owner_instructions": "Original four-source baseline: row 4, row 2, row 1, row 3"})
            self.assertEqual(baseline["source_rows"], [1, 2, 3, 4])
            # Four incidental numbers are not an implicit choice.
            baseline, issues = analysis._baseline(Path(directory), records,
                {"owner_instructions": "Compare editions 2017, 2018, 2019 and 2020"})
            self.assertEqual(baseline["state"], "unresolved")
            self.assertTrue(issues[0]["owner_input_required"])

    def test_full_synthesis_publishes_temporal_summary_without_payload_access(self):
        with tempfile.TemporaryDirectory() as directory:
            repository = Path(directory)
            records = [source(i) for i in range(1, 5)]
            result = analysis.synthesize(repository, "snapshot", records, repository / "census",
                {"run_id": "test", "selected_sources_total": 4, "selected_source_rows": [1,2,3,4],
                 "baseline_rows": [1,2,3,4], "probe_configuration": {"temporary_directory": str(repository / "private" / "probes"), "reserve_bytes": 0}},
                None, lambda: False)
            self.assertEqual(result["state"], "complete")
            text = (repository / "census" / "REPORT.md").read_text()
            self.assertIn("Native types and temporal coverage", text)
            self.assertIn("county-year", text)
            self.assertIn("2017–2023", text)
            overview = json.loads((repository / "census" / "OVERVIEW.json").read_text())
            self.assertFalse(overview["provisional"])
            self.assertEqual(result["measurement_allowance"]["samples_attempted"], 0)


class MeasurementTests(unittest.TestCase):
    def make_plan(self, root):
        paths = [root / name for name in ("a.csv", "b.csv")]
        paths[0].write_text("county,value\na,1\nb,2\n")
        paths[1].write_text("region,amount\nc,3\nd,4\n")
        first, second = source(1, local=paths[0]), source(2, local=paths[1], field_names=("region", "amount"))
        # Different schemas/field names from the same source share physical layout.
        record = source(1)
        record["assets"] = first["assets"] + second["assets"]
        record["tables"] = first["tables"] + second["tables"]
        record["schemas"] = first["schemas"] + second["schemas"]
        record["evidence_completion"] = complete(2, 2)
        return measurements.build_plan([record], {"temporary_directory": str(root / "probes"), "reserve_bytes": 0})

    @staticmethod
    def fake_probe(command, cancelled, deadline):
        request = json.loads(Path(command[-1]).read_text())
        return {"sample_rows": 2, "sample_input_bytes": 20, "sample_encoded_bytes": 100,
                "empty_schema_bytes": 50, "column_count": 2, "source_field_names": request["field_names"],
                "payload_bytes_per_record": 25, "chunk_statistics": [{"payload_bytes_per_record":25}, {"payload_bytes_per_record":25}],
                "complete_input": False, "codec": "zstd"}

    def test_compressed_tar_members_do_not_trigger_unbounded_prereads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "retained.tar.gz"
            archive.write_bytes(b"The plan must not decompress or open this content")
            record = source(local=archive)
            record["assets"][0].update(path=archive.name, format="tar.gz", size_bytes=2**40)
            record["tables"][0].update(archive_member="deep/part.csv")
            plan = measurements.build_plan([record], {"temporary_directory": str(root / "probes"), "reserve_bytes": 0})
            self.assertEqual(plan["group_count"], 0)
            self.assertEqual(plan["native_retained_table_count"], 1)
            self.assertIn("seek index", plan["native_retained"][0]["reason"])
            with patch.object(measurements.subprocess, "run", side_effect=AssertionError("No probe should launch")):
                _, allowance, issues = measurements.execute_plan(plan,
                    lambda *args: (_ for _ in ()).throw(AssertionError("Compressed TAR must not be scanned")),
                    analysis._atomic_json, analysis._issue, analysis._now)
            self.assertEqual(allowance["samples_attempted"], 0)
            self.assertEqual(len(issues), 0)

    def test_compatible_schemas_share_one_probe_and_no_partition_only_refinement(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan = self.make_plan(root)
            self.assertEqual(plan["group_count"], 1)
            self.assertEqual(plan["table_count"], 2)
            self.assertEqual(plan["groups"][0]["schema_variants"], 2)
            self.assertEqual(plan["configuration"]["per_file_bytes"], 2*1024**2)
            with patch.object(measurements.subprocess, "run", return_value=types.SimpleNamespace(returncode=0,stderr="")), \
                 patch.object(measurements, "_memory_failure_text", return_value=False):
                samples, allowance, issues = measurements.execute_plan(plan, self.fake_probe, analysis._atomic_json,
                    analysis._issue, analysis._now)
            self.assertEqual(allowance["samples_attempted"], 1)
            self.assertEqual(allowance["refinement_passes"], 0)
            self.assertEqual(allowance["groups_completed"], 1)
            self.assertEqual(len(allowance["predictions"]), 2)
            self.assertEqual(len(issues), 0)

    @unittest.skipUnless(importlib.util.find_spec("pyarrow"), "PyArrow is required for the actual encoding integration check")
    def test_actual_parquet_sample_uses_current_table_header(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = [root / "a.csv", root / "b.csv"]
            paths[0].write_text("county,value\n" + "01001,1\n" * 2000)
            paths[1].write_text("region,amount\n" + "01003,2\n" * 2000)
            first, second = source(1, local=paths[0]), source(2, local=paths[1], field_names=("region", "amount"))
            record = source(1)
            record["assets"] = first["assets"] + second["assets"]
            record["tables"] = first["tables"] + second["tables"]
            record["schemas"] = first["schemas"] + second["schemas"]
            for asset, table, path in zip(record["assets"], record["tables"], paths):
                asset["size_bytes"] = path.stat().st_size
                table["row_count"] = 2000
            plan = measurements.build_plan([record], {"temporary_directory": str(root / "probes"), "reserve_bytes": 0})
            samples, allowance, issues = measurements.execute_plan(plan, analysis._run_probe, analysis._atomic_json,
                analysis._issue, analysis._now)
            self.assertEqual(len(issues), 0)

            self.assertEqual(allowance["groups_completed"], 1)
            self.assertGreaterEqual(allowance["samples_measured"], 1)
            self.assertLessEqual(allowance["samples_measured"], 2)
            self.assertTrue(all(sample["sample_encoded_bytes"] > 0 for sample in samples))
            self.assertEqual(len(allowance["predictions"]), 2)
            self.assertTrue(all(item["evidence_label"] == "Estimated" for item in allowance["predictions"]))
            # Reuse the successful source measurement after a grouping revision.
            store = SQLiteStore(root / "probes" / "representation-groups.sqlite3")
            receipts = store.mapping(measurements.VERSION)
            group = plan["groups"][0]
            old = receipts[group["group_id"]]
            receipts["earlier-schema-specific-group"] = dict(old)
            del receipts[group["group_id"]]
            store.close()
            with patch.object(measurements.subprocess, "run", side_effect=AssertionError("Cached samples need no interpreter")):
                samples, allowance, issues = measurements.execute_plan(plan,
                    lambda *args: (_ for _ in ()).throw(AssertionError("Cached sample must not be reread")),
                    analysis._atomic_json, analysis._issue, analysis._now)
            self.assertEqual(allowance["samples_attempted"], 0)
            self.assertEqual(allowance["groups_completed"], 1)
            self.assertEqual(len(issues), 0)


    @unittest.skipUnless(importlib.util.find_spec("pyarrow"), "PyArrow is required for the actual JSONL integration check")
    def test_cms_ordered_string_arrays_use_verified_header_without_losing_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for with_header in (True, False):
                path = root / ("header.jsonl.gz" if with_header else "headerless.jsonl.gz")
                rows = [["00123", "19"], ["00456", ""]]
                with gzip.open(path, "wt", encoding="utf-8") as stream:
                    if with_header:
                        stream.write(json.dumps(["provider", "count"]) + "\n")
                    for row in rows:
                        stream.write(json.dumps(row) + "\n")
                record = source(local=path, field_names=("provider", "count"))
                record["assets"][0].update(path=path.name, format="jsonl.gz", size_bytes=path.stat().st_size)
                record["tables"][0]["row_count"] = 2
                plan = measurements.build_plan([record], {"temporary_directory": str(root / ("probe-header" if with_header else "probe-headerless")), "reserve_bytes": 0})
                samples, allowance, issues = measurements.execute_plan(plan, analysis._run_probe, analysis._atomic_json,
                    analysis._issue, analysis._now)
                self.assertEqual(len(issues), 0)
                self.assertEqual(allowance["samples_measured"], 1)
                self.assertEqual(samples[0]["sample_rows"], 2)
                self.assertEqual(samples[0]["verified_header_array"], with_header)
                self.assertEqual(list(samples[0]["native_json_record_kinds"]), ["ordered array"])
                self.assertEqual(allowance["predictions"][0]["evidence_label"], "Measured")


if __name__ == "__main__":
    unittest.main()
