"""Regressions for partition scaling without losing metadata evidence scope."""
import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_metadata_v10 import asset, record
import substancenet_census_inventory as inventory
import substancenet_census_readers as readers
import substancenet_census_worker_metadata as metadata


class PartitionMetadataTests(unittest.TestCase):
    def run_profile(self, root, assets):
        return metadata.profile_source(root, "example", record(assets, 47), root / "work", {}, None, lambda: False)

    def test_partition_headers_checked_type_sample_reused_without_row_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "data.csv.gz"
            with gzip.open(path, "wt", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow([f"field_{i}" for i in range(256)])
                writer.writerows([[str(i + n) for i in range(256)] for n in range(3)])
            assets = [asset(f"2012-2016/partition-{n}.csv.gz", str(n), local=path, row=47) for n in range(200)]
            with patch.object(readers, "_samples", wraps=readers._samples) as sample_fields, patch.object(inventory, "_schema", wraps=inventory._schema) as build_schema:
                result = self.run_profile(root, assets)
            self.assertTrue(result["evidence_completion"]["complete"])
            self.assertEqual(sample_fields.call_count, 1)
            self.assertEqual(build_schema.call_count, 1)
            self.assertEqual(len(result["schemas"]), 1)
            self.assertEqual(len(result["tables"]), 200)
            self.assertEqual(sum(table["row_count"] is not None for table in result["tables"]), 1)
            self.assertEqual(sum(table["sampling"]["type_sample_reused"] for table in result["tables"]), 199)
            self.assertTrue(all("fields" not in table["sampling"] for table in result["tables"]))
            self.assertEqual({table["sampling"]["type_inference"]["artifact"] for table in result["tables"]}, {assets[0]["path"]})
            self.assertEqual(len(result["schemas"][0]["evidence"]), 200)
            self.assertTrue(all(field["logical_type"] is None for field in result["fields"]))

    def test_incompatible_header_does_not_reuse_type_sample(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first, second = root / "first.csv", root / "second.csv"
            first.write_text("year,value\n2022,1\n")
            second.write_text("year,value,unit\n2022,one,count\n")
            with patch.object(readers, "_samples", wraps=readers._samples) as sample_fields:
                result = self.run_profile(root, [asset("first.csv", "first", local=first, row=47), asset("second.csv", "second", local=second, row=47)])
            self.assertEqual(sample_fields.call_count, 2)
            self.assertEqual(len(result["schemas"]), 2)
            self.assertTrue(all(not table["sampling"]["type_sample_reused"] for table in result["tables"]))

    def test_distinct_product_or_edition_does_not_borrow_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "data.csv"
            path.write_text("year,value\n2022,1\n")
            assets = [asset(f"data-{i}.csv", str(i), local=path, row=47) for i in range(3)]
            assets[1]["edition"] = "2023"
            assets[2]["product_id"] = "another-product"
            with patch.object(readers, "_samples", wraps=readers._samples) as sample_fields:
                result = self.run_profile(root, assets)
            self.assertEqual(sample_fields.call_count, 3)
            self.assertTrue(all(not table["sampling"]["type_sample_reused"] for table in result["tables"]))

    def test_cached_statistics_are_compacted_without_iteration(self):
        class ForbiddenFields:
            def __iter__(self):
                raise AssertionError("Per-field statistics must not be materialized")
        value = {"scope": "retained sample", "rows": 10, "fields": ForbiddenFields(), "complete_record_count": False}
        compact = metadata._compact_sampling(value)
        self.assertEqual(compact["rows"], 10)
        self.assertFalse(compact["complete_record_count"])
        self.assertNotIn("fields", compact)

    def test_disk_backed_candidate_catalog_stays_lazy_during_profiling(self):
        from substancenet_census_storage import SQLiteStore, DiskSequence
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "data.csv"
            path.write_text("year,value\n2022,1\n")
            store = SQLiteStore(root / "inventory.sqlite")
            try:
                candidates = store.sequence("candidate-evidence")
                candidates.extend({"path": f"candidate-{i}", "size_bytes": i} for i in range(20000))
                assets = [asset(f"data-{i}.csv", str(i), local=path, row=47) for i in range(64)]
                for value in assets:
                    value["candidate_locations"] = candidates
                source = store.value(store._new(record(assets, 47)))
                store.flush()
                iterate = DiskSequence.__iter__
                def reject_candidate_materialization(value):
                    if value.node_id == candidates.node_id and value.store.path == candidates.store.path:
                        raise AssertionError("Unused candidate evidence must remain a disk-backed reference")
                    return iterate(value)
                with patch.object(DiskSequence, "__iter__", reject_candidate_materialization):
                    result = metadata.profile_source(root, "example", source, root / "work", {}, None, lambda: False)
                self.assertTrue(result["evidence_completion"]["complete"])
                self.assertTrue(all(isinstance(value["candidate_locations"], DiskSequence) for value in result["assets"]))
                self.assertTrue(all(len(value["candidate_locations"]) == 20000 for value in result["assets"]))
            finally:
                store.close()

    def test_input_validation_does_not_expand_candidates_for_confirmed_files(self):
        class ForbiddenCandidates:
            def __iter__(self):
                raise AssertionError("Confirmed files do not need candidate expansion")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "row_47" / "data.csv"
            path.parent.mkdir()
            path.write_text("year,value\n2022,1\n")
            value = asset("data.csv", "data", local=path, row=47)
            value["candidate_locations"] = ForbiddenCandidates()
            production = {"by_row": {47: [{"path": str(path)}]}, "by_name": {}}
            with patch.object(inventory, "_production_index", return_value=production):
                self.assertTrue(inventory.receipt_inputs_current(record([value], 47), root))
            production["by_row"][47].append({"path": str(root / "row_47" / "new.csv")})
            with patch.object(inventory, "_production_index", return_value=production):
                self.assertFalse(inventory.receipt_inputs_current(record([value], 47), root))

    def test_missing_candidate_validation_is_shared_and_detects_changes(self):
        from substancenet_census_storage import SQLiteStore, DiskSequence
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store = SQLiteStore(root / "inventory.sqlite")
            try:
                locations = [{"path": str(root / "unassigned" / str(i) / "e.csv.gz"), "size_bytes": 100, "row_hint": None} for i in range(20000)]
                candidates = store.sequence("candidate-evidence")
                candidates.extend({"path": item["path"], "size_bytes": 100} for item in locations)
                assets = [asset(f"2012-2016/state-{i}/0001/e.csv.gz", str(i), row=47) for i in range(64)]
                for value in assets:
                    value["candidate_locations"] = candidates
                source = store.value(store._new(record(assets, 47)))
                production = {"by_row": {}, "by_name": {"e.csv.gz": locations}}
                iterate, visits = DiskSequence.__iter__, []
                def count_candidates(value):
                    if value.node_id == candidates.node_id and value.store.path == candidates.store.path:
                        visits.append(1)
                    return iterate(value)
                with patch.object(DiskSequence, "__iter__", count_candidates), patch.object(inventory, "_production_index", return_value=production):
                    self.assertTrue(inventory.receipt_inputs_current(source, root))
                self.assertEqual(len(visits), 1)
                for changed in (locations[:-1], locations + [{"path": str(root / "new" / "e.csv.gz"), "size_bytes": 100, "row_hint": None}],
                                [dict(locations[0], path=str(root / "renamed" / "e.csv.gz"))] + locations[1:]):
                    with patch.object(inventory, "_production_index", return_value={"by_row": {}, "by_name": {"e.csv.gz": changed}}):
                        self.assertFalse(inventory.receipt_inputs_current(source, root))
            finally:
                store.close()

    def test_schema_input_identity_keeps_semantics_and_drops_provenance(self):
        first = [{"name": "measure", "data_type": "int", "evidence": ["part-1"], "logical_type_evidence": "Inferred"}]
        second = [{"name": "measure", "data_type": "int", "evidence": ["part-2"], "logical_type_evidence": "Inferred"}]
        self.assertEqual(metadata._schema_input(first), metadata._schema_input(second))
        second[0]["logical_type_evidence"] = "Recorded dictionary"
        self.assertNotEqual(metadata._schema_input(first), metadata._schema_input(second))


if __name__ == "__main__":
    unittest.main()
