"""Bounded access tests against temporary native tables and real control metadata."""
import hashlib
import importlib.util
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import substancenet_master_data as data
import substancenet_master_sources as sources
import test_master_coverage as coverage_fixtures


class Vector(list):
    def to_pylist(self):
        return [value.as_py() for value in self]


def vector(values, **kwargs):
    return Vector(SimpleNamespace(as_py=lambda v=v: v) for v in values)


class Batch:
    def __init__(self, arrays, names):
        self.num_rows = len(arrays[0])
        self.num_columns = len(arrays)
        self.schema = SimpleNamespace(names=names, get_field_index=names.index)
        self.column = arrays.__getitem__


class MasterReadChecks(unittest.TestCase):
    def setUp(self):
        self.fixture = coverage_fixtures.FileCoverageTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)
        self.work = self.fixture.work
        (self.work / "inputs/input_inventory.json").write_text(
            json.dumps({"evidence_revision": sources.EVIDENCE_REVISION}))
        self.input = self.work / "inputs/source.csv"
        self.input.write_text("code\n001\n002\n")
        self.fixture.asset("A")
        self.root = self.work / "row-03-batch"
        self.root.mkdir()
        self.reads = []
        self.ordinal = 2

    def add(self, name="T", transformation=None, *, real=False, sparse=False):
        self.fixture.table(name, "A")
        self.fixture.finish_catalog()
        lineage = {"level": "direct_record_field"} if transformation is None else {
            "level": "input_tables_and_transformation", "transformation": transformation}
        descriptor = data._normalize_descriptor(dict(
            source_row=3, source_occurrence_id="A", table_id=name, schema_id="schema-" + name,
            artifact=dict(asset_id="A", path=str(self.input), sha256=data._file_digest(self.input)),
            reader=dict(format="csv", encoding="utf-8", delimiter=",", header_records=1),
            fields=[dict(field_id="F", native_name="code", native_position=1)], lineage=lineage))
        request = data._digest(descriptor)
        fingerprint = data._digest(dict(request_fingerprint=request, input_sha256=descriptor["artifact"]["sha256"]))
        identity = data._record_identity(descriptor)
        if sparse:
            identity["ordinal_runs"] = [[7, 8]]
        member = self.root / (name + ".parquet")
        if real:
            import pyarrow as arrow
            import pyarrow.parquet as parquet
            parquet.write_table(arrow.table({data.RECORD_ORDINAL_COLUMN: [2, 3], "code": ["001", "002"]}), member)
        else:
            member.write_bytes(b"fixture")
        manifest = dict(schema_version=data.SCHEMA_VERSION, state="complete_with_limitations", descriptor=descriptor,
            master_table_id=descriptor["master_table_id"], request_fingerprint=request, build_fingerprint=fingerprint,
            row_count=2, field_count=1, record_identity=identity, lineage_level=lineage["level"],
            lineage_gaps=data._lineage_gaps(descriptor) + ["Unrelated inherited qualification"],
            package_mapping_gaps=[], disposition="converted", data_files=[dict(
                size=member.stat().st_size, sha256=hashlib.sha256(member.read_bytes()).hexdigest(),
                relative_path=member.name, row_count=2)])
        path = self.root / (name + ".json")
        path.write_text(json.dumps(manifest))
        self.fixture.job(name, "validated", output_root=self.root.name, manifest=path.name, build_fingerprint=fingerprint)
        return member

    def fake_arrow(self):
        # Exercise the installed scan and trace code. Only the physical Arrow decoder is replaced.
        def batches(*, batch_size, columns, use_threads):
            self.reads.append((batch_size, columns))
            if isinstance(self.ordinal, Exception):
                raise self.ordinal
            if self.ordinal is not None:
                yield Batch([vector([self.ordinal]), vector([None])], [data.RECORD_ORDINAL_COLUMN, "code"])
                raise AssertionError("Read continued after first record")
        arrow = SimpleNamespace(array=vector, RecordBatch=SimpleNamespace(from_arrays=Batch))
        parquet = SimpleNamespace(ParquetFile=lambda path: SimpleNamespace(iter_batches=batches))
        return arrow, None, parquet

    def check(self, expected):
        with patch.object(data, "_arrow", self.fake_arrow):
            result = sources.verify_master_product(self.work)
        self.assertEqual(result["state"], expected, result)
        self.assertFalse(result["public_release_ready"])
        return result

    def test_one_projected_row_per_root_with_sparse_native_ordinals_and_nulls(self):
        self.add("A", sparse=True)
        self.add("B", sparse=True)
        self.ordinal = 7
        result = self.check("master_ready")
        self.assertEqual(result["native_parquet_samples_read"], 1)
        self.assertEqual(self.reads, [(1, [data.RECORD_ORDINAL_COLUMN, "code"])])
        self.assertNotIn("001", json.dumps(result["issues"]))

    def test_unreadable_same_size_empty_and_wrong_native_row_are_incomplete(self):
        member = self.add("A")
        self.add("B")
        member.write_bytes(b"broken!")
        for value in (OSError("sensitive payload"), None, 3):
            with self.subTest(value=value):
                self.reads.clear()
                self.ordinal = value
                result = self.check("incomplete")
                self.assertEqual(result["unavailable_members"], 0)
                self.assertEqual(result["native_trace_roots_demonstrated"], 0)
                self.assertEqual(len(self.reads), 1)
                self.assertNotIn("sensitive payload", json.dumps(result))
        self.assertEqual(self.fixture.journal.execute("SELECT COUNT(*) FROM jobs WHERE state='validated'").fetchone()[0], 2)

    def test_alternate_uses_namespace_and_traces_actual_read(self):
        self.add()
        result = sources.build_source_document_map(self.work)
        interface = sources.MasterSourceInterface(self.work / result["manifest"])
        _, locator, _ = interface._select("T")
        with patch.object(interface, "scan", side_effect=AssertionError("Would read the primary namespace")), \
             patch.object(interface, "trace", wraps=interface.trace) as trace, \
             patch.object(data, "_arrow", self.fake_arrow):
            sources._verify_native_sample(interface, locator, alternate=True)
            trace.assert_called_once_with("snmr-v1:" + locator["record_namespace"] + ":2", "F")

    def test_changed_trace_field_rejected(self):
        self.add()
        original = sources.MasterSourceInterface.trace
        def changed(interface, record, field):
            traced = original(interface, record, field)
            traced["field"]["field_id"] = "different"
            return traced
        with patch.object(sources.MasterSourceInterface, "trace", changed):
            self.check("incomplete")

    def test_missing_aggregate_details_reported_even_for_unsampled_tables(self):
        self.add("A")
        self.add("B", {})
        self.add("C", {"operation": "sum", "inputs": [{"artifact_id": "a", "sha256": "invalid"}]})
        outcome = self.check("incomplete")
        self.assertEqual(outcome["incomplete_transformation_links"], 2)
        self.assertIn("Transformation B: missing operation, exact inputs", outcome["issues"])
        self.assertIn("Transformation C: missing exact artifact or manifest reference for input 1", outcome["issues"])
        self.assertEqual(len(self.reads), 1)

    def test_known_historical_limitations_do_not_veto_precise_inputs_and_operation(self):
        self.add("A", {"operation": {"sum": "count"}, "inputs": [
            {"artifact_id": "input", "sha256": "a" * 64},
            {"manifest_reference": "receipt.json", "manifest_sha256": "b" * 64}],
            "known_gaps": ["Historical executable unavailable"]})
        self.assertEqual(self.check("master_ready")["incomplete_transformation_links"], 0)

    @unittest.skipUnless(importlib.util.find_spec("pyarrow"), "Run under the installed Parquet interpreter")
    def test_real_parquet_then_same_size_invalid_bytes(self):
        member = self.add(real=True)
        self.assertEqual(sources.verify_master_product(self.work)["state"], "master_ready")
        member.write_bytes(b"X" * member.stat().st_size)
        report = sources.verify_master_product(self.work)
        self.assertEqual(report["state"], "incomplete")
        self.assertEqual(report["unavailable_members"], 0)
        self.assertEqual(report["native_parquet_samples_read"], 0)


if __name__ == "__main__":
    unittest.main()
