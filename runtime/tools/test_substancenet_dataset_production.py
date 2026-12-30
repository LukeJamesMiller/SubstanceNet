"""Adversarial offline tests for the portable SubstanceNet reader."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import tarfile
from tempfile import TemporaryDirectory
import unittest

import pyarrow as pa
import pyarrow.parquet as pq

if __package__:
    from .substancenet_dataset import SubstanceNetMaster
    from .read_master import read
else:
    from substancenet_dataset import SubstanceNetMaster
    from read_master import read


MEMBER_COLUMNS = (
    "source_row", "table_id", "record_namespace", "source_document_id",
    "alternate", "table_rows", "manifest_archive", "manifest_member",
    "file_number", "archive", "member", "size_bytes", "sha256",
)
TABLE_ID = "row-02-table-production-fixture"
NAMESPACE = "d" * 64
DOCUMENT_ID = "fixture-document"
MANIFEST_ARCHIVE = "manifests-0001.tar"
MANIFEST_MEMBER = "manifests/fixture.json"
READ_ERRORS = (ValueError, OSError, KeyError, sqlite3.DatabaseError, tarfile.TarError)


def parquet_bytes(table: pa.Table) -> bytes:
    output = io.BytesIO()
    pq.write_table(table, output)
    return output.getvalue()


def write_tar(path: Path, members: dict[str, bytes]) -> None:
    with tarfile.open(path, "w:") as volume:
        for name, payload in members.items():
            member = tarfile.TarInfo(name)
            member.size = len(payload)
            volume.addfile(member, io.BytesIO(payload))


class PortableFixture:
    """A small portable master conforming to the index and volume contracts."""

    def __init__(self, root: Path, parts: list[pa.Table], *, row_count=None,
                 native_ordinals=None, source_row=2):
        self.root = root
        root.mkdir()
        row_count = (sum(part.num_rows for part in parts)
                     if row_count is None else row_count)
        self.payloads = [parquet_bytes(table) for table in parts]
        self.locator = {
            "source_row": source_row,
            "table_id": TABLE_ID,
            "master_table_id": "master-" + TABLE_ID,
            "record_namespace": NAMESPACE,
            "source_document_id": DOCUMENT_ID,
            "row_count": row_count,
            "first_native_ordinal": native_ordinals[0][0] if native_ordinals else 1,
            "native_table": {"name": "fixture.parquet"},
            "locator_convention": "test",
            "reader": {"format": "parquet"},
            "build_fingerprint": "fixture-build",
            "data_files": [
                {"size_bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
                for payload in self.payloads
            ],
        }
        self.document = {
            "source_document_id": DOCUMENT_ID,
            "artifact_id": "fixture-artifact",
            "artifact": {"source_path": "path/file.parquet", "member_path": "fixture.parquet"},
        }
        self.manifest = {
            "descriptor": {"table_id": TABLE_ID},
            "row_count": row_count,
            "build_fingerprint": self.locator["build_fingerprint"],
            "record_identity": {"namespace": NAMESPACE,
                                "first_native_ordinal": self.locator["first_native_ordinal"]},
            "data_files": [
                {"size": item["size_bytes"], "sha256": item["sha256"]}
                for item in self.locator["data_files"]
            ],
        }
        if native_ordinals:
            self.manifest["record_identity"]["ordinal_runs"] = native_ordinals
        self.rows = [
            {
                "source_row": source_row, "table_id": TABLE_ID, "record_namespace": NAMESPACE,
                "source_document_id": DOCUMENT_ID, "alternate": 0, "table_rows": row_count,
                "manifest_archive": MANIFEST_ARCHIVE, "manifest_member": MANIFEST_MEMBER,
                "file_number": number, "archive": f"row-02-part-{number:04d}.tar",
                "member": f"data/test-{number:04d}.parquet", **item,
            }
            for number, item in enumerate(self.locator["data_files"], 1)
        ]
        with sqlite3.connect(root / "source-documents.sqlite3") as database:
            database.executescript("""
                CREATE TABLE tables(
                    record_namespace TEXT PRIMARY KEY, table_id TEXT UNIQUE NOT NULL,
                    master_table_id TEXT NOT NULL, source_document_id TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE INDEX master_table_ids ON tables(master_table_id);
                CREATE TABLE alternate_namespaces(
                    record_namespace TEXT PRIMARY KEY, table_id TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE documents(source_document_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            """)
            database.execute("INSERT INTO tables VALUES (?, ?, ?, ?, ?)", (
                NAMESPACE, TABLE_ID, self.locator["master_table_id"], DOCUMENT_ID,
                json.dumps(self.locator),
            ))
            database.execute("INSERT INTO documents VALUES (?, ?)", (
                DOCUMENT_ID, json.dumps(self.document),
            ))
        self.write_csv()
        self.write_manifest()
        for row, payload in zip(self.rows, self.payloads):
            write_tar(root / row["archive"], {row["member"]: payload})

    def write_csv(self) -> None:
        with (self.root / "members.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=MEMBER_COLUMNS)
            writer.writeheader()
            writer.writerows(self.rows)

    def write_manifest(self) -> None:
        write_tar(self.root / MANIFEST_ARCHIVE, {
            MANIFEST_MEMBER: json.dumps(self.manifest).encode("utf-8"),
        })

    def write_locator(self) -> None:
        with sqlite3.connect(self.root / "source-documents.sqlite3") as database:
            database.execute("UPDATE tables SET payload=? WHERE table_id=?", (
                json.dumps(self.locator), TABLE_ID,
            ))


class MasterProductionTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        # Delimiters and non-ASCII characters exercise SQLite URI escaping.
        name = "master #1 café" + (" ?" if os.name != "nt" else "")
        self.root = Path(temporary.name) / name

    def fixture(self, *parts: pa.Table, **kwargs) -> PortableFixture:
        if not parts:
            parts = (pa.table({"key": ["01", "02"], "value": [10, 20]}),)
        return PortableFixture(self.root, list(parts), **kwargs)

    def test_mount_path_and_source_path_metadata(self) -> None:
        self.fixture()
        master = SubstanceNetMaster(self.root)
        sources = master.list_tables(source_row="row-02")
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0]["source_path"], "path/file.parquet")
        self.assertEqual(sources[0]["member_path"], "fixture.parquet")
        self.assertEqual(master.load(TABLE_ID).column("key").to_pylist(), ["01", "02"])

    def test_literal_dotted_column_and_nested_struct_projection(self) -> None:
        nested = pa.array([{"leaf": 7, "other": "x"}], type=pa.struct([
            ("leaf", pa.int64()), ("other", pa.string()),
        ]))
        part = pa.table({"group": nested, "group.leaf": ["literal"], "n": [1]})
        self.fixture(part)
        master = SubstanceNetMaster(self.root)
        for columns in (["group.leaf"], ["n", "group.leaf"], ["group.leaf", "group"]):
            with self.subTest(columns=columns):
                expected = part.select(columns)
                loaded = master.load(TABLE_ID, columns=columns)
                batches = list(master.iter_batches(TABLE_ID, columns=columns, batch_size=1))
                self.assertEqual(loaded.column_names, columns)
                self.assertEqual(loaded, expected)
                self.assertEqual(pa.Table.from_batches(batches), expected)

    def test_incompatible_part_schema_rejected(self) -> None:
        self.fixture(pa.table({"x": [1]}), pa.table({"x": ["2"]}))
        master = SubstanceNetMaster(self.root)
        with self.assertRaises(READ_ERRORS):
            master.load(TABLE_ID)
        with self.assertRaises(READ_ERRORS):
            list(master.iter_batches(TABLE_ID))

    def test_index_row_count_mismatch_rejected(self) -> None:
        self.fixture(row_count=3)
        master = SubstanceNetMaster(self.root)
        with self.assertRaises(READ_ERRORS):
            master.load(TABLE_ID)
        with self.assertRaises(READ_ERRORS):
            list(master.iter_batches(TABLE_ID))

    def test_archive_member_size_mismatch_rejected(self) -> None:
        fixture = self.fixture()
        row = fixture.rows[0]
        write_tar(self.root / row["archive"], {row["member"]: fixture.payloads[0] + b"x"})
        master = SubstanceNetMaster(self.root)
        with self.assertRaises(READ_ERRORS):
            master.load(TABLE_ID)
        with self.assertRaises(READ_ERRORS):
            list(master.iter_batches(TABLE_ID))

    def test_archive_member_name_missing_rejected(self) -> None:
        fixture = self.fixture()
        write_tar(self.root / fixture.rows[0]["archive"], {"other.parquet": fixture.payloads[0]})
        master = SubstanceNetMaster(self.root)
        with self.assertRaises(READ_ERRORS):
            master.load(TABLE_ID)

    def test_duplicate_csv_member_entries_rejected(self) -> None:
        fixture = self.fixture()
        fixture.rows.append(dict(fixture.rows[0]))
        fixture.write_csv()
        with self.assertRaises(READ_ERRORS):
            SubstanceNetMaster(self.root).describe(TABLE_ID)

    def test_csv_locator_record_namespace_mismatch_rejected(self) -> None:
        fixture = self.fixture()
        fixture.rows[0]["record_namespace"] = "f" * 64
        fixture.write_csv()
        with self.assertRaises(READ_ERRORS):
            SubstanceNetMaster(self.root).describe(TABLE_ID)

    def test_csv_locator_hash_mismatch_rejected(self) -> None:
        fixture = self.fixture()
        fixture.rows[0]["sha256"] = "f" * 64
        fixture.write_csv()
        with self.assertRaises(READ_ERRORS):
            SubstanceNetMaster(self.root).describe(TABLE_ID)

    def test_missing_source_document_rejected(self) -> None:
        self.fixture()
        with sqlite3.connect(self.root / "source-documents.sqlite3") as database:
            database.execute("DELETE FROM documents")
        with self.assertRaises(READ_ERRORS):
            SubstanceNetMaster(self.root).describe(TABLE_ID)

    def test_corrupt_sqlite_index_rejected(self) -> None:
        self.fixture()
        (self.root / "source-documents.sqlite3").write_bytes(b"not a SQLite database")
        with self.assertRaises(READ_ERRORS):
            SubstanceNetMaster(self.root).list_tables()

    def test_missing_index_file_rejected(self) -> None:
        self.fixture()
        (self.root / "members.csv").unlink()
        with self.assertRaises(FileNotFoundError):
            SubstanceNetMaster(self.root)

    def test_volume_path_traversal_rejected(self) -> None:
        fixture = self.fixture()
        row = fixture.rows[0]
        archive = self.root / row["archive"]
        archive.replace(self.root.parent / "outside.tar")
        row["archive"] = "../outside.tar"
        fixture.write_csv()
        with self.assertRaises(READ_ERRORS):
            SubstanceNetMaster(self.root).load(TABLE_ID)

    def test_volume_symlink_escape_rejected(self) -> None:
        fixture = self.fixture()
        archive = self.root / fixture.rows[0]["archive"]
        outside = self.root.parent / "outside.tar"
        archive.replace(outside)
        try:
            archive.symlink_to(outside)
        except (NotImplementedError, OSError) as error:
            self.skipTest(f"Symlink creation unavailable: {error}")
        with self.assertRaises(READ_ERRORS):
            SubstanceNetMaster(self.root).load(TABLE_ID)

    def test_trace_rejects_ordinal_gap(self) -> None:
        ordinal_column = "__substancenet_native_record_ordinal"
        self.fixture(pa.table({ordinal_column: [1, 3]}), native_ordinals=[[1, 1], [3, 3]])
        master = SubstanceNetMaster(self.root)
        self.assertEqual(master.trace(f"snmr-v1:{NAMESPACE}:3")
                         ["selector"]["native_record_ordinal"], 3)
        with self.assertRaises(READ_ERRORS):
            master.trace(f"snmr-v1:{NAMESPACE}:2")

    def test_trace_rejects_wrong_manifest_fingerprint(self) -> None:
        fixture = self.fixture()
        fixture.manifest["build_fingerprint"] = "other-build"
        fixture.write_manifest()
        with self.assertRaises(READ_ERRORS):
            SubstanceNetMaster(self.root).trace(f"snmr-v1:{NAMESPACE}:1")

    def test_returned_description_cannot_mutate_future_reads(self) -> None:
        self.fixture()
        master = SubstanceNetMaster(self.root)
        description = master.describe(TABLE_ID)
        description["files"][0]["archive"] = "bad.tar"
        description["source_document"]["artifact_id"] = "wrong-artifact"
        self.assertEqual(master.describe(TABLE_ID)["source_document"]["artifact_id"],
                         "fixture-artifact")
        self.assertEqual(master.load(TABLE_ID).num_rows, 2)

    def test_failed_extraction_preserves_working_directory_files(self) -> None:
        fixture = self.fixture()
        row = fixture.rows[0]
        # Corrupt the requested member after establishing its index size and
        # digest. Failure must remove newly created output only.
        write_tar(self.root / row["archive"], {row["member"]: fixture.payloads[0] + b"x"})
        working_directory = self.root.parent / "existing"
        working_directory.mkdir()
        sentinels = ("TABLE.json", "part-00001.parquet")
        for name in sentinels:
            (working_directory / name).write_bytes(b"existing file")
        destination = self.root.parent / "failed-extract"
        old_directory = Path.cwd()
        try:
            os.chdir(working_directory)
            with self.assertRaises(READ_ERRORS):
                read(self.root, table=TABLE_ID, destination=destination)
        finally:
            os.chdir(old_directory)
        for name in sentinels:
            self.assertEqual((working_directory / name).read_bytes(), b"existing file")
        self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
