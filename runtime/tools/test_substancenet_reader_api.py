"""Regression tests for the native master discovery, provenance and cache APIs."""
from __future__ import annotations

import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

import pyarrow as pa

if __package__:
    from .substancenet_dataset import (
        SubstanceNetMaster, RECORD_ID_COLUMN, NATIVE_ORDINAL_COLUMN,
        MasterIntegrityError, MasterLookupError,
    )
    from .test_substancenet_dataset_production import (
        PortableFixture, TABLE_ID, NAMESPACE, MANIFEST_ARCHIVE, write_tar,
    )
else:
    from substancenet_dataset import (
        SubstanceNetMaster, RECORD_ID_COLUMN, NATIVE_ORDINAL_COLUMN,
        MasterIntegrityError, MasterLookupError,
    )
    from test_substancenet_dataset_production import (
        PortableFixture, TABLE_ID, NAMESPACE, MANIFEST_ARCHIVE, write_tar,
    )


def add_catalog_table(root, table_id, source_row, native_name, namespace):
    """Catalog-only entry for discovery; no data-member access is implied."""
    document_id = "document-" + table_id
    locator = {
        "source_row": source_row, "table_id": table_id,
        "master_table_id": "master-" + table_id,
        "record_namespace": namespace, "source_document_id": document_id,
        "row_count": 1, "native_table": {"name": native_name},
    }
    document = {"source_document_id": document_id,
                "artifact": {"source_path": native_name, "member_path": native_name}}
    with sqlite3.connect(root / "source-documents.sqlite3") as database:
        database.execute("INSERT INTO tables VALUES (?, ?, ?, ?, ?)", (
            namespace, table_id, locator["master_table_id"], document_id, json.dumps(locator),
        ))
        database.execute("INSERT INTO documents VALUES (?, ?)", (
            document_id, json.dumps(document),
        ))


def ids(*ordinals):
    return [f"snmr-v1:{NAMESPACE}:{ordinal}" for ordinal in ordinals]


class MasterReaderApiTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "master"

    def fixture(self, *parts, reader_format="parquet", **options):
        if not parts:
            parts = (pa.table({"x": [1, 2]}),)
        fixture = PortableFixture(self.root, list(parts), **options)
        fixture.locator["reader"]["format"] = reader_format
        fixture.write_locator()
        return fixture

    def test_source_discovery_and_literal_search_pagination(self):
        self.fixture()
        first = "row-02-table-literal-percent"
        second = "row-02-table-literal-underscore"
        climate = "row-61-table-climate"
        add_catalog_table(self.root, first, 2, "literal%token.tsv", "a" * 64)
        add_catalog_table(self.root, second, 2, "literal_token.tsv", "b" * 64)
        add_catalog_table(self.root, climate, 61, "climate.tsv", "c" * 64)
        with SubstanceNetMaster(self.root) as master:
            self.assertEqual(master.list_sources(), [
                {"source_row": 2, "source_name": "Census county population estimates", "table_count": 3},
                {"source_row": 61, "source_name": "NOAA county climate series (nClimDiv)", "table_count": 1},
            ])
            self.assertEqual(
                [row["table_id"] for row in master.search_tables("literal%token")], [first])
            self.assertEqual(
                [row["table_id"] for row in master.search_tables("literal_token")], [second])
            all_literals = [row["table_id"] for row in master.search_tables("LITERAL")]
            self.assertEqual(all_literals, [first, second])
            self.assertEqual(
                [row["table_id"] for row in master.search_tables("literal", limit=1, offset=1)], [second])
            self.assertEqual(len(master.search_tables("county population")), 3)
            self.assertEqual(
                [row["table_id"] for row in master.search_tables("climate", source_row="row-61")],
                [climate])
            self.assertEqual(master.search_tables("literal", source_row=61), [])
            self.assertEqual(master.search_tables("'; DROP TABLE tables;--"), [])
            self.assertEqual(len(master.list_tables()), 4)
            actual_page = master.list_tables("row-02", limit=1, offset=1)
            expected_page = master.list_tables(2)[1:2]
            self.assertEqual(actual_page, expected_page)
            for invalid in ({"limit": 0}, {"limit": True}, {"offset": -1}, {"offset": True}):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    master.list_tables(**invalid)

    def test_manifest_and_schema_access(self):
        part = pa.table({"x": [1, 2], "y": ["a", "b"]})
        fixture = self.fixture(part, part)
        fixture.manifest["descriptor"]["fields"] = [{"name": "x", "source_type": "integer"}]
        fixture.write_manifest()
        with SubstanceNetMaster(self.root) as master:
            self.assertEqual(master.manifest(TABLE_ID), fixture.manifest)
            self.assertEqual(master.schema(TABLE_ID), part.schema)
            expected = pa.schema([part.schema.field("y"), pa.field(RECORD_ID_COLUMN, pa.string())])
            self.assertEqual(master.schema(TABLE_ID, columns=["y"], include_record_id=True), expected)
            (self.root / fixture.rows[1]["archive"]).unlink()
            # Schema checks only the first footer; full reading still requires both parts.
            self.assertEqual(master.schema(TABLE_ID), part.schema)
            (self.root / fixture.rows[0]["archive"]).unlink()
            self.assertEqual(master.manifest(TABLE_ID), fixture.manifest)

    def test_converted_native_ordinals_record_ids_and_projection(self):
        parts = (
            pa.table({"x": [10, 20], NATIVE_ORDINAL_COLUMN: [5, 7]}),
            pa.table({"x": [30, 40], NATIVE_ORDINAL_COLUMN: [8, 12]}),
        )
        self.fixture(*parts, reader_format="csv", native_ordinals=[[5, 5], [7, 8], [12, 12]])
        with SubstanceNetMaster(self.root) as master:
            full = master.load(TABLE_ID, include_record_id=True)
            self.assertEqual(full.column_names, ["x", NATIVE_ORDINAL_COLUMN, RECORD_ID_COLUMN])
            self.assertEqual(full.column(RECORD_ID_COLUMN).to_pylist(), ids(5, 7, 8, 12))
            projected = master.load(TABLE_ID, columns=["x"], include_record_id=True)
            self.assertEqual(projected.column_names, ["x", RECORD_ID_COLUMN])
            self.assertEqual(projected.column(RECORD_ID_COLUMN).to_pylist(), ids(5, 7, 8, 12))
            batches = list(master.iter_batches(TABLE_ID, columns=["x"], batch_size=1,
                                               include_record_id=True))
            self.assertEqual(pa.Table.from_batches(batches), projected)
            self.assertEqual(master.schema(TABLE_ID, columns=["x"], include_record_id=True),
                             projected.schema)
            for record_id, ordinal in zip(ids(5, 7, 8, 12), (5, 7, 8, 12)):
                trace = master.trace(record_id)
                self.assertEqual(trace["canonical_namespace"], NAMESPACE)
                self.assertEqual(trace["record_id"], record_id)
                self.assertEqual(trace["selector"]["native_record_ordinal"], ordinal)
            self.assertEqual(master.load(TABLE_ID, columns=["x"]).column_names, ["x"])

    def test_adopted_parquet_global_ordinals_across_files_and_batches(self):
        self.fixture(pa.table({"x": [10, 20, 30]}), pa.table({"x": [40, 50]}),
                     native_ordinals=[[8, 12]])
        with SubstanceNetMaster(self.root) as master:
            full = master.load(TABLE_ID, columns=["x"], include_record_id=True)
            self.assertEqual(full.column(RECORD_ID_COLUMN).to_pylist(), ids(8, 9, 10, 11, 12))
            batches = list(master.iter_batches(TABLE_ID, columns=["x"], batch_size=2,
                                               include_record_id=True))
            self.assertEqual([batch.num_rows for batch in batches], [2, 1, 2])
            self.assertEqual(pa.Table.from_batches(batches), full)
            self.assertEqual(master.trace(ids(12)[0])["selector"]["native_record_ordinal"], 12)

    def test_converted_invalid_native_ordinal_rejected(self):
        self.fixture(pa.table({"x": [10, 20], NATIVE_ORDINAL_COLUMN: [1, 0]}),
                     reader_format="csv")
        with SubstanceNetMaster(self.root) as master:
            with self.assertRaises(MasterIntegrityError):
                master.load(TABLE_ID, columns=["x"], include_record_id=True)
            with self.assertRaises(MasterIntegrityError):
                list(master.iter_batches(TABLE_ID, columns=["x"], include_record_id=True))

    def test_fbi_archive_group_resolves_but_does_not_merge(self):
        self.fixture()
        second = "row-46-table-part-02"
        add_catalog_table(self.root, second, 46, "part02.parquet", "e" * 64)
        group = "row-46-table-archive"
        with sqlite3.connect(self.root / "source-documents.sqlite3") as database:
            database.execute("INSERT INTO metadata VALUES (?, ?)", (
                "fbi_archive_links", json.dumps({group: [TABLE_ID, second]}),
            ))
        with SubstanceNetMaster(self.root) as master:
            self.assertEqual(master.resolve_table_ids(group), [TABLE_ID, second])
            self.assertEqual(master.resolve_table_ids("master-" + TABLE_ID), [TABLE_ID])
            for operation in (master.describe, master.load, master.schema, master.required_archives):
                with self.subTest(operation=operation.__name__):
                    with self.assertRaisesRegex(MasterLookupError, "Select one canonical table"):
                        operation(group)
            with self.assertRaisesRegex(MasterLookupError, "Select one canonical table"):
                list(master.iter_batches(group))

    def test_explicit_checksum_verification_and_same_size_corruption(self):
        fixture = self.fixture(pa.table({"x": [1]}), pa.table({"x": [2]}))
        with SubstanceNetMaster(self.root) as master:
            expected = {"table_id": TABLE_ID, "verified_members": 2,
                        "verified_bytes": sum(map(len, fixture.payloads)), "manifest_checked": False}
            self.assertEqual(master.verify(TABLE_ID), expected)
            self.assertEqual(master.verify(TABLE_ID, include_manifest=True),
                             {**expected, "manifest_checked": True})
            (self.root / MANIFEST_ARCHIVE).unlink()
            self.assertEqual(master.verify(TABLE_ID), expected)
            with self.assertRaises(FileNotFoundError):
                master.verify(TABLE_ID, include_manifest=True)
            payload = bytearray(fixture.payloads[1])
            payload[len(payload) // 2] ^= 1
            row = fixture.rows[1]
            write_tar(self.root / row["archive"], {row["member"]: bytes(payload)})
            with self.assertRaisesRegex(MasterIntegrityError, "SHA-256 mismatch"):
                master.verify(TABLE_ID)

    def test_lazy_cache_reuse_rebuild_and_close(self):
        fixture = self.fixture()
        master = SubstanceNetMaster(self.root)
        self.addCleanup(master.close)
        self.assertIsNone(master._members._directory)
        master.list_tables()
        self.assertIsNone(master._members._directory)
        master.describe(TABLE_ID)
        original = Path(master._members._directory.name)
        self.assertTrue(original.is_dir())
        self.assertFalse(original.is_relative_to(self.root))
        master.describe(TABLE_ID)
        self.assertEqual(Path(master._members._directory.name), original)
        fixture.rows.append(dict(fixture.rows[0]))
        fixture.write_csv()
        with self.assertRaises(MasterIntegrityError):
            master.describe(TABLE_ID)
        rebuilt = Path(master._members._directory.name)
        self.assertNotEqual(rebuilt, original)
        self.assertFalse(original.exists())
        fixture.rows.pop()
        fixture.write_csv()
        self.assertEqual(master.describe(TABLE_ID)["table_id"], TABLE_ID)
        final_cache = Path(master._members._directory.name)
        self.assertFalse(rebuilt.exists())
        self.assertTrue(final_cache.exists())
        master.close()
        self.assertIsNone(master._members._directory)
        self.assertFalse(final_cache.exists())
        # close() releases a disposable cache, not access to the master itself.
        with master:
            self.assertEqual(master.describe(TABLE_ID)["table_id"], TABLE_ID)
            reopened = Path(master._members._directory.name)
            self.assertTrue(reopened.exists())
        self.assertFalse(reopened.exists())
        self.assertTrue((self.root / "members.csv").exists())
        self.assertTrue((self.root / "source-documents.sqlite3").exists())


if __name__ == "__main__":
    unittest.main()
