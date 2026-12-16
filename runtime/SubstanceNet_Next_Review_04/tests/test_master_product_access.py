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

    def test_completion_does_not_read_parquet_or_trace_sources(self):
        self.add("A", sparse=True)
        self.add("B", sparse=True)
        with patch.object(sources.MasterSourceInterface, "trace", side_effect=AssertionError("Unexpected source trace")), \
             patch.object(sources.MasterSourceInterface, "scan", side_effect=AssertionError("Unexpected payload read")):
            result = self.check("master_ready")
        self.assertEqual(result["native_parquet_samples_read"], 0)
        self.assertEqual(result["native_trace_roots_demonstrated"], 0)
        self.assertEqual(self.reads, [])

    def test_actual_missing_or_truncated_output_is_incomplete(self):
        member = self.add("A")
        self.add("B")
        member.write_bytes(b"")
        result = self.check("incomplete")
        self.assertEqual(result["unavailable_members"], 1)
        self.assertEqual(self.reads, [])
        self.assertEqual(self.fixture.journal.execute("SELECT COUNT(*) FROM jobs WHERE state='validated'").fetchone()[0], 2)

    def test_missing_upstream_transformation_details_do_not_block_source_map(self):
        self.add("A")
        self.add("B", {})
        self.add("C", {"operation": "sum", "inputs": [{"artifact_id": "a", "sha256": "invalid"}]})
        outcome = self.check("master_ready")
        self.assertEqual(outcome["counts"]["tables"], 3)
        self.assertEqual(self.reads, [])

    def test_census_schema_change_does_not_require_source_link_repair(self):
        self.add("A")
        with sources._readonly(self.work / "inputs/catalog.sqlite3") as catalog:
            before = catalog.execute("SELECT schema_id FROM records WHERE catalog='tables' AND identity='A'").fetchone()[0]
        import sqlite3
        with sqlite3.connect(self.work / "inputs/catalog.sqlite3") as catalog:
            catalog.execute("UPDATE records SET schema_id=? WHERE catalog='tables' AND identity='A'", (before + "-later",))
        outcome = self.check("master_ready")
        self.assertEqual(outcome["counts"]["tables"], 1)
        self.assertEqual(self.reads, [])

    @unittest.skipUnless(importlib.util.find_spec("pyarrow"), "Run under the installed Parquet interpreter")
    def test_real_parquet_completion_uses_receipts_without_reopening_payload(self):
        self.add(real=True)
        with patch.object(sources.MasterSourceInterface, "trace", side_effect=AssertionError("Unexpected trace")), \
             patch.object(data, "_arrow", side_effect=AssertionError("Unexpected data read")):
            self.assertEqual(sources.verify_master_product(self.work)["state"], "master_ready")


if __name__ == "__main__":
    unittest.main()
