"""Focused synthetic checks for the native Parquet/data provenance contract."""

import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import pyarrow as arrow
import pyarrow.parquet as parquet

import substancenet_master_data as master


class NativeMasterDataTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="synthetic-master-check-")
        self.directory = Path(self.temporary.name)
        self.root = self.directory / "master"

    def tearDown(self):
        self.temporary.cleanup()

    def descriptor(self, path, names, *, table_id="synthetic-direct", format="csv"):
        value = master.example_descriptor()
        value["artifact"]["path"] = str(path)
        value["artifact"]["artifact_id"] = f"artifact-{table_id}"
        value["artifact"]["member_path"] = f"originals/{path.name}"
        value["table_id"] = table_id
        value["source_occurrence_id"] = f"occurrence-{table_id}"
        value["reader"] = ({"format": format, "encoding": "utf-8", "delimiter": ",", "header_records": 1,
                            "batch_rows": 1} if format != "parquet" else
                           {"format": "parquet", "adoption_mode": "reference"})
        value["fields"] = [{"field_id": f"field-{index}", "native_name": name, "native_position": index}
                           for index, name in enumerate(names, start=1)]
        return value

    def test_nested_json_string_roster_preserves_lexemes_and_locator(self):
        source = self.directory / "roster.json"
        source.write_text(r'{"2022":{"2022-01-01":["other"],"2023-01-01":[" A ","\u0041"," A "]}}',
                          encoding="utf-8-sig")
        descriptor = self.descriptor(source, ["$value"])
        path = ["2022", "2023-01-01"]
        descriptor["reader"] = dict(format="json_array", encoding="utf-8-sig", json_path=path,
                                    string_scalar_array=True)
        normalized = master._normalize_descriptor(descriptor)
        normalized["artifact"]["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
        context = master._record_identity(normalized)["namespace_definition"]["reader_locator_context"]
        self.assertEqual(context["json_path"], path)
        self.assertIs(context["string_scalar_array"], True)
        master._convert_text_table(normalized, self.directory)
        result = parquet.read_table(self.directory / "data.parquet")
        self.assertEqual(result["$value"].to_pylist(), ['" A "', r'"\u0041"', '" A "'])
        self.assertEqual(result[master.RECORD_ORDINAL_COLUMN].to_pylist(), [1, 2, 3])
        for payload in ('{"2022":{"2023-01-01":[null]}}', '{"2022":{"2022-01-01":[]}}'):
            source.write_text(payload, encoding="utf-8-sig")
            with self.assertRaises(master.MasterDataError):
                master._convert_text_table(normalized, self.directory)

    def test_direct_lexical_duplicate_fields_multiline_and_filtered_trace(self):
        source = self.directory / "native.csv"
        source.write_bytes(b'code,value,value,note\r\n001,"",NULL,"two\nlines"\r\n002,0,*,plain\r\n')
        descriptor = self.descriptor(source, ["code", "value", "value", "note"])
        result = master.build_table(descriptor, self.root)
        self.assertEqual(result["row_count"], 2)
        self.assertEqual(result["descriptor"]["artifact"]["sha256"], hashlib.sha256(source.read_bytes()).hexdigest())
        interface = master.MasterInterface(self.root)
        batches = list(interface.scan("synthetic-direct", batch_size=1))
        records = [item for batch in batches for item in batch.to_pylist()]
        fields = interface.list_fields("synthetic-direct")
        self.assertEqual(records[0]["code"], "001")
        self.assertEqual(records[0][fields[1]["master_column"]], "")
        self.assertEqual(records[0][fields[2]["master_column"]], "NULL")
        self.assertEqual(records[0]["note"], "two\nlines")
        self.assertEqual(records[1][master.RECORD_ORDINAL_COLUMN], 3)
        trace = interface.trace(records[0][master.RECORD_ID_COLUMN], "field-3")
        self.assertEqual(trace["native_selector"]["native_record_ordinal"], 2)
        self.assertEqual(trace["native_selector"]["native_field_position"], 3)
        self.assertEqual(trace["artifact"]["member_path"], "originals/native.csv")
        filtered = list(interface.scan("synthetic-direct", columns=["field-4"], filters={"code": "002"}))[0].to_pylist()
        self.assertEqual(filtered[0][master.RECORD_ID_COLUMN], records[1][master.RECORD_ID_COLUMN])
        self.assertEqual(filtered[0]["note"], "plain")
        with self.assertRaises(master.MasterDataError):
            list(interface.scan("synthetic-direct", columns=["value"]))

    def test_hash_failure_and_malformed_records_leave_manifest_uncommitted(self):
        source = self.directory / "bad.csv"
        source.write_text("code,value\n001,2,extra\n", encoding="utf-8")
        descriptor = self.descriptor(source, ["code", "value"])
        with self.assertRaisesRegex(master.MasterDataError, "logical record 2"):
            master.build_table(descriptor, self.root)
        self.assertFalse((self.root / "MANIFEST.json").exists())
        source.write_text("code,value\n001,2\n", encoding="utf-8")
        descriptor["artifact"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(master.MasterDataError, "SHA-256"):
            master.build_table(descriptor, self.root)
        self.assertFalse((self.root / "MANIFEST.json").exists())

    def test_digest_bound_csv_header_delimiter_does_not_change_data_width(self):
        source = self.directory / "extra-delimiter.csv"
        descriptor = self.descriptor(source, ["code", "note"])
        descriptor["reader"]["header_trailing_empty_field"] = True

        def input_bytes(data):
            source.write_bytes(data)
            descriptor["artifact"]["sha256"] = hashlib.sha256(data).hexdigest()

        input_bytes(b'code,note,\r\n001,"two\nlines"\r\n002,\r\n')
        result = master.build_table(descriptor, self.root)
        self.assertEqual(result["row_count"], 2)
        interface = master.MasterInterface(self.root)
        self.assertEqual(len(interface.list_fields(descriptor["table_id"])), 2)
        rows = [row for batch in interface.scan(descriptor["table_id"]) for row in batch.to_pylist()]
        self.assertEqual([(r[master.RECORD_ORDINAL_COLUMN], r["code"], r["note"]) for r in rows],
                         [(2, "001", "two\nlines"), (3, "002", "")])
        for data, error in [
            (b"code,note\n001,n\n", "Input header"),
            (b"code,note,\n001\n", "record 2 has 1 fields; expected 2"),
            (b"code,note,\n001,n,\n", "record 2 has 3 fields; expected 2"),
        ]:
            with self.subTest(data=data):
                input_bytes(data)
                root = self.directory / "rejected"
                with self.assertRaisesRegex(master.MasterDataError, error):
                    master.build_table(descriptor, root)
                self.assertFalse((root / "MANIFEST.json").exists())

    def test_reuse_configuration_invalidation_and_interrupted_independent_table(self):
        source = self.directory / "first.csv"
        source.write_text("code,value\n001,2\n", encoding="utf-8")
        descriptor = self.descriptor(source, ["code", "value"])
        first = master.build_table(descriptor, self.root)
        original_record = next(master.MasterInterface(self.root).scan("synthetic-direct")).to_pylist()[0][master.RECORD_ID_COLUMN]
        with mock.patch.object(master, "_convert_text_table", side_effect=AssertionError("Completed input was reparsed")):
            self.assertTrue(master.build_table(descriptor, self.root)["resumed"])

        failing_source = self.directory / "second.csv"
        failing_source.write_text("code,value\n003,4\n", encoding="utf-8")
        second_descriptor = self.descriptor(failing_source, ["code", "value"], table_id="synthetic-second")
        with mock.patch.object(master, "_convert_text_table", side_effect=KeyboardInterrupt("synthetic interruption")):
            with self.assertRaises(KeyboardInterrupt):
                master.build_table(second_descriptor, self.root)
        self.assertEqual(len(master.MasterInterface(self.root).list_tables()), 1)
        self.assertTrue(master.build_table(descriptor, self.root)["resumed"])
        second = master.build_table(second_descriptor, self.root)
        self.assertEqual(second["row_count"], 1)
        self.assertEqual(len(master.MasterInterface(self.root).list_tables()), 2)

        changed = copy.deepcopy(descriptor)
        changed["reader"]["batch_rows"] = 10
        rebuilt = master.build_table(changed, self.root)
        self.assertFalse(rebuilt["resumed"])
        self.assertNotEqual(rebuilt["build_fingerprint"], first["build_fingerprint"])
        new_record = next(master.MasterInterface(self.root).scan("synthetic-direct")).to_pylist()[0][master.RECORD_ID_COLUMN]
        self.assertEqual(original_record, new_record)

    def test_parquet_adoption_preserves_null_types_and_declared_aggregate_lineage(self):
        source = self.directory / "aggregate.parquet"
        native = arrow.table({"origin": arrow.array(["001", "002"]),
                              "total": arrow.array([7, None], type=arrow.int64())})
        parquet.write_table(native, source, row_group_size=1)
        original_bytes = source.read_bytes()
        descriptor = self.descriptor(source, native.schema.names, table_id="synthetic-aggregate", format="parquet")
        descriptor["lineage"] = {"level": "input_tables_and_transformation", "transformation": {
            "transformation_id": "synthetic-sum-1", "inputs": [{"artifact_id": "synthetic-flow-input",
                "sha256": "a" * 64, "table_id": "synthetic-native-flow-table"}],
            "operation": {"group_by": ["origin"], "sum": {"total": "workers"}},
            "grouping_keys": ["origin"], "configuration": {"job_type": "synthetic-JT00"},
            "code_commit": "synthetic-test-code-identity", "evidence_status": "synthetic_complete"}}
        result = master.build_table(descriptor, self.root)
        self.assertEqual(result["disposition"], "reused_parquet")
        self.assertEqual(source.read_bytes(), original_bytes)
        self.assertFalse(list(self.root.rglob("data.parquet")))
        interface = master.MasterInterface(self.root)
        records = [row for batch in interface.scan("synthetic-aggregate", batch_size=1) for row in batch.to_pylist()]
        self.assertEqual(records[0]["total"], 7)
        self.assertIsNone(records[1]["total"])
        self.assertEqual(records[1][master.RECORD_ORDINAL_COLUMN], 2)
        trace = interface.trace(records[0][master.RECORD_ID_COLUMN], "total")
        self.assertEqual(trace["lineage_level"], "input_tables_and_transformation")
        self.assertFalse(trace["contributing_raw_rows_materialized"])
        self.assertEqual(trace["transformation"]["inputs"][0]["sha256"], "a" * 64)
        self.assertEqual(trace["lineage_gaps"], [])
        self.assertEqual(interface.resolve_artifact(descriptor["artifact"]["artifact_id"])[0]["artifact"]["sha256"],
                         hashlib.sha256(original_bytes).hexdigest())

    def test_verified_restoration_hash_is_reused_and_hardlink_adoption_stays_valid(self):
        source = self.directory / "verified.parquet"
        parquet.write_table(arrow.table({"code": ["001"]}), source)
        descriptor = self.descriptor(source, ["code"], table_id="synthetic-verified", format="parquet")
        descriptor["reader"]["adoption_mode"] = "hardlink"
        descriptor["artifact"]["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
        descriptor["artifact"]["verification"] = {"sha256": descriptor["artifact"]["sha256"],
                                                   "stat_identity": master._stat_identity(source)}
        original_hash = master._file_digest

        def hash_except_original(path):
            if Path(path) == source:
                self.fail("The original was hashed again despite a matching trusted restoration receipt")
            return original_hash(path)

        with mock.patch.object(master, "_file_digest", side_effect=hash_except_original):
            result = master.build_table(descriptor, self.root)
        self.assertEqual(result["validation"]["input_digest_basis"], "matching_local_restoration_receipt")
        self.assertNotIn("verification", result["descriptor"]["artifact"])
        data_path = self.root / result["data_files"][0]["relative_path"]
        self.assertEqual(data_path.stat().st_ino, source.stat().st_ino)
        self.assertEqual(next(master.MasterInterface(self.root).scan("synthetic-verified")).to_pylist()[0]["code"], "001")
        self.assertTrue(master.build_table(descriptor, self.root)["resumed"])

    def test_incomplete_aggregate_is_explicit_and_missing_local_package_is_not_absent_coverage(self):
        source = self.directory / "unknown-recipe.parquet"
        parquet.write_table(arrow.table({"total": [3]}), source)
        descriptor = self.descriptor(source, ["total"], table_id="synthetic-incomplete", format="parquet")
        descriptor["lineage"] = {"level": "input_tables_and_transformation", "transformation": {
            "transformation_id": "synthetic-incomplete-operation", "evidence_status": "incomplete"}}
        result = master.build_table(descriptor, self.root)
        self.assertEqual(result["state"], "complete_with_limitations")
        self.assertTrue(result["lineage_gaps"])
        source.unlink()
        interface = master.MasterInterface(self.root)
        coverage = interface.explain_coverage("synthetic-incomplete")[0]
        self.assertFalse(coverage["local_data_available"])
        self.assertEqual(coverage["records"], 1)
        with self.assertRaisesRegex(master.MissingPackageError, "package synthetic-package-1"):
            list(interface.scan("synthetic-incomplete"))


if __name__ == "__main__":
    unittest.main()
