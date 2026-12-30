import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_census_inventory as inventory
import substancenet_census_worker_metadata as metadata


def asset(path, identifier, *, local=None, role="derived", row=18, metadata_value=None):
    value = {"asset_id": identifier, "path": path, "format": inventory._format(path), "role": role,
             "product_id": f"product-{row}", "product_label": "test", "metadata": metadata_value or {},
             "size_bytes": 100, "size_evidence": "Recorded", "registered": True, "acquired": True,
             "locations": [], "evidence": [path], "local_mtime_ns": None, "sha256": None}
    if local:
        local = Path(local)
        value.update(local_path=str(local), size_bytes=local.stat().st_size, local_mtime_ns=local.stat().st_mtime_ns)
    return value


def record(assets, row=18):
    return {"row": row, "name": "Example source", "collection_state": "Complete", "assets": assets,
            "products": [{"product_id": f"product-{row}"}], "issues": [], "evidence": []}


class MetadataCensusTests(unittest.TestCase):
    def run_profile(self, root, source, options=None):
        return metadata.profile_source(root, "example", source, root / "workspace", options or {}, None, lambda: False)

    def test_declared_jsonl_partitions_do_not_open_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document = {"fields": ["provider", "claims"],
                        "format": "ordered string header array, then ordered string record arrays",
                        "records": 3000000,
                        "source": {"original_at_collection": {"file_name": "original.csv", "coverage_start": "2022-01-01", "coverage_end": "2022-12-31", "native_time_step": "annual"}},
                        "parts": [{"path": f"part-{n}.jsonl.gz", "records": 1000000} for n in range(3)]}
            path = root / "manifest.json"
            path.write_text(json.dumps(document))
            assets = [asset("address-2022/manifest.json", "descriptor", local=path, role="metadata"), asset("original.csv", "original", role="original")]
            assets += [asset(f"address-2022/part-{n}.jsonl.gz", f"part-{n}") for n in range(3)]
            with patch.object(metadata, "_probe", side_effect=AssertionError("Payload should not be opened")):
                result = self.run_profile(root, record(assets))
            self.assertTrue(result["evidence_completion"]["complete"])
            self.assertEqual(len(result["schemas"]), 1)
            self.assertEqual(result["metrics"]["targeted_payload_inspections"], 0)
            self.assertEqual(len(result["tables"]), 4)
            self.assertEqual({table["row_count"] for table in result["tables"]}, {1000000, 3000000})
            self.assertTrue(all(field["data_type"] == "string" for field in result["fields"]))
            self.assertTrue(all(table["coverage"]["coverage_start"] == "2022-01-01" for table in result["tables"]))

    def test_physical_string_transport_does_not_establish_logical_type(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "manifest.json"
            path.write_text(json.dumps({"fields": ["provider_id", "claims"], "format": "ordered string record arrays",
                                        "parts": [{"path": "data.jsonl.gz", "records": 10}]}))
            result = self.run_profile(root, record([asset("manifest.json", "descriptor", local=path, role="metadata"), asset("data.jsonl.gz", "data")]))
            self.assertTrue(all(field["storage_type"] == "string" for field in result["fields"]))
            self.assertTrue(all(field["logical_type"] is None for field in result["fields"]))
            self.assertEqual(result["census_summary"]["unresolved_logical_types"], 2)
            self.assertEqual(result["census_summary"]["physical_types"], {"string": 2})
            self.assertEqual(result["census_summary"]["logical_types"], {})

    def test_normalization_preserves_inferred_and_physical_type_evidence(self):
        fields = inventory._normalise_fields([{"name": "value", "data_type": "string", "storage_type": "text",
                    "logical_type": "integer", "logical_type_evidence": "Inferred from sample", "type_evidence": "Targeted read",
                    "observed_text_pattern": "integer-like"}], ["fixture"])
        self.assertEqual(fields[0]["logical_type"], "integer")
        self.assertEqual(fields[0]["storage_type"], "text")
        self.assertEqual(fields[0]["logical_type_evidence"], "Inferred from sample")
        self.assertEqual(fields[0]["observed_text_pattern"], "integer-like")

    def test_fhwa_dictionary_and_count_cover_archive_without_payload_scan(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dictionary = root / "dictionary.json"
            dictionary.write_text(json.dumps({"OBJECTID": {"source_field": {"type": "esriFieldTypeOID"}, "definition": "Feature identifier"}}))
            sidecar = root / "sidecar.json"
            sidecar.write_text(json.dumps({"file_name": "2024.05.01-0000000.zip", "release": "2024.05.01", "feature_count": 500, "original_response": {"member": "features.json"},
                "coverage_start": "2024-05-01", "coverage_end": "2024-05-01", "native_time_step": "dated network edition",
                "terms_file": [{"path": "fhwa-item.response", "accepted": False}]}))
            assets = [asset("2024.05.01-variable-dictionary.json", "dictionary", local=dictionary, role="metadata", row=59),
                      asset("2024.05.01-0000000.zip.sidecar.json", "sidecar", local=sidecar, role="metadata", row=59),
                      asset("2024.05.01-0000000.zip", "payload", role="original", row=59)]
            with patch.object(metadata, "_probe", side_effect=AssertionError("Archive payload should not be opened")):
                result = self.run_profile(root, record(assets, 59))
            self.assertTrue(result["evidence_completion"]["complete"])
            self.assertEqual(result["tables"][0]["row_count"], 500)
            self.assertEqual(result["fields"][0]["data_type"], "esriFieldTypeOID")
            self.assertFalse(any(issue["kind"] == "execution" for issue in result["issues"]))

    def test_sampled_json_does_not_claim_exhaustive_schema_or_count(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "data.jsonl"
            path.write_text('\n'.join(json.dumps({"a": i, **({"late_field": "x"} if i > 20 else {})}) for i in range(10000)))
            result = self.run_profile(root, record([asset("data.jsonl", "payload", local=path)]), {"sample_rows": 10, "sample_bytes": 8192})
            table = result["tables"][0]
            self.assertFalse(table["schema_complete"])
            self.assertIsNone(table["row_count"])
            self.assertEqual(table["schema_evidence"], "Inferred")
            self.assertGreater(table["sampling"]["rows"], 0)
            self.assertLessEqual(table["sampling"]["rows"], 10)
            self.assertTrue(any(issue["kind"] == "metadata_uncertainty" for issue in result["issues"]))
            self.assertLess(result["metrics"]["profile_payload_decoded_or_metadata_bytes_read"], path.stat().st_size)

    def test_bad_required_metadata_remains_pending(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "schema.json"
            path.write_text('{"fields": [')
            result = self.run_profile(root, record([asset("schema.json", "schema", local=path, role="metadata")]))
            self.assertFalse(result["evidence_completion"]["complete"])
            self.assertEqual(result["evidence_completion"]["assets_pending"], 1)
            self.assertTrue(any(issue["kind"] == "execution" for issue in result["issues"]))

    def test_missing_remote_schema_is_not_declared_complete(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = self.run_profile(root, record([asset("unknown.csv", "payload", role="original")]))
            self.assertFalse(result["evidence_completion"]["complete"])
            self.assertEqual(result["evidence_completion"]["assets_pending"], 1)

    def test_sqlite_reads_schema_without_counting_or_reading_table_rows(self):
        import sqlite3
        import substancenet_census_readers as readers
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "large.sqlite"
            connection = sqlite3.connect(path)
            connection.execute("CREATE TABLE observations(year INTEGER, value REAL)")
            connection.executemany("INSERT INTO observations VALUES (?,?)", ((2022, index) for index in range(100000)))
            connection.commit()
            connection.close()
            queries = []
            connect = sqlite3.connect
            def traced_connect(*args, **kwargs):
                value = connect(*args, **kwargs)
                value.set_trace_callback(queries.append)
                return value
            with patch.object(readers.sqlite3, "connect", side_effect=traced_connect):
                result = self.run_profile(root, record([asset("large.sqlite", "payload", local=path)]))
            self.assertTrue(result["evidence_completion"]["complete"])
            self.assertIsNone(result["tables"][0]["row_count"])
            self.assertFalse(any("COUNT(" in query.upper() or "FROM OBSERVATIONS" in query.upper() for query in queries))
            self.assertEqual([field["name"] for field in result["fields"]], ["year", "value"])

    def test_sql_dump_in_archive_is_not_silently_documentary(self):
        import zipfile
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "dump.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("database_dump.sql", "CREATE TABLE observations(value INTEGER); INSERT INTO observations VALUES(1);")
            result = self.run_profile(root, record([asset("dump.zip", "payload", local=path)]))
            self.assertFalse(result["evidence_completion"]["complete"])
            self.assertTrue(any("database_dump.sql" in issue["message"] for issue in result["issues"]))

    def test_inventory_metadata_does_not_create_per_field_database_nodes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "schema.json"
            path.write_text(json.dumps({"fields": [{"name": f"value_{i}", "type": "string"} for i in range(5000)]}))
            checkpoints = inventory._Checkpoint(root / "work")
            try:
                with patch.object(checkpoints.store, "_new", side_effect=AssertionError("Metadata fields should stay outside disk-tree nodes")):
                    value, size = inventory._cached_document(path, checkpoints)
                self.assertEqual(len(value["fields"]), 5000)
                self.assertGreater(size, 0)
            finally:
                checkpoints.close()

    def test_complete_v9_evidence_migrates_without_changes_to_catalog(self):
        source = {"tables": [{"row_count": 123}], "issues": [], "evidence_completion": {"version": "native-evidence-2", "complete": True,
             "assets_required": 2, "assets_complete": 2, "assets_pending": 0,
             "products_required": 1, "products_complete": 1, "products_pending": 0, "metadata_pending": 0, "pending": []}}
        migrated = metadata.migrate_profile_evidence(source)
        self.assertIs(migrated["tables"], source["tables"])
        self.assertEqual(migrated["evidence_completion"]["version"], "census-metadata-1")
        source["evidence_completion"]["assets_pending"] = 1
        with self.assertRaises(ValueError):
            metadata.migrate_profile_evidence(source)

    def test_identical_partition_schemas_are_registered_once(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "manifest.json"
            document = {"fields": [{"name": f"field_{i}", "type": "string"} for i in range(84)],
                        "parts": [{"path": f"part-{i}.jsonl.gz", "records": 100} for i in range(1000)]}
            path.write_text(json.dumps(document))
            assets = [asset("manifest.json", "descriptor", local=path, role="metadata")]
            assets += [asset(f"part-{i}.jsonl.gz", f"payload-{i}") for i in range(1000)]
            with patch.object(inventory, "_schema", wraps=inventory._schema) as normalize:
                result = self.run_profile(root, record(assets))
            self.assertTrue(result["evidence_completion"]["complete"])
            self.assertEqual(normalize.call_count, 1)
            self.assertEqual(len(result["fields"]), 84)
            self.assertEqual(len(result["tables"]), 1000)


if __name__ == "__main__":
    unittest.main()
