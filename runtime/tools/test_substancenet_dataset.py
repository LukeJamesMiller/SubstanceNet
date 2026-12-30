"""Offline tests for the SubstanceNet master dataset reader."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import tarfile
from tempfile import TemporaryDirectory
import unittest

import pyarrow as pa
import pyarrow.parquet as pq

if __package__:
    from .substancenet_dataset import SubstanceNetMaster
else:
    from substancenet_dataset import SubstanceNetMaster


MEMBER_COLUMNS = (
    "source_row", "table_id", "record_namespace", "source_document_id",
    "alternate", "table_rows", "manifest_archive", "manifest_member",
    "file_number", "archive", "member", "size_bytes", "sha256",
)
TABLE_ID = "row-47-table-reference"
EMPTY_ID = "row-01-table-empty"
SCHEMA = pa.schema([
    pa.field("county_fips", pa.string()),
    pa.field("value", pa.int64()),
    pa.field("__substancenet_native_record_ordinal", pa.int64()),
])


def parquet_bytes(counties, values, ordinals):
    output = io.BytesIO()
    table = pa.Table.from_arrays(
        [pa.array(counties, type=pa.string()),
         pa.array(values, type=pa.int64()),
         pa.array(ordinals, type=pa.int64())],
        schema=SCHEMA,
    )
    pq.write_table(table, output)
    return output.getvalue()


def write_volume(path, members):
    with tarfile.open(path, "w:") as volume:
        for name, payload in members:
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            volume.addfile(info, io.BytesIO(payload))


class MasterReaderTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.members = []
        self.manifests = []
        self.archives = {}
        index = self.root / "source-documents.sqlite3"
        with sqlite3.connect(index) as database:
            database.executescript("""
                CREATE TABLE tables(
                    record_namespace, table_id, master_table_id,
                    source_document_id, payload
                );
                CREATE TABLE alternate_namespaces(
                    record_namespace, table_id, payload
                );
                CREATE TABLE documents(source_document_id, payload);
            """)
            self._add_table(
                database,
                source_row=47,
                table_id=TABLE_ID,
                namespace="a"*64,
                parts=[
                    parquet_bytes(["01001", "01003"], [1, None], [1, 2]),
                    parquet_bytes(["01005", "01007"], [3, 4], [3, 4]),
                ],
                row_count=4,
                alternate_namespace="b"*64,
            )
            self._add_table(
                database,
                source_row=1,
                table_id=EMPTY_ID,
                namespace="c"*64,
                parts=[parquet_bytes([], [], [])],
                row_count=0,
            )
        with (self.root / "members.csv").open("w", newline="",
                                               encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(MEMBER_COLUMNS)
            # File number, not CSV order, establishes native row order.
            writer.writerows(reversed(self.members))
        write_volume(self.root / "manifests-0001.tar", self.manifests)
        for name, members in self.archives.items():
            write_volume(self.root / name, members)
        self.master = SubstanceNetMaster(self.root)

    def _add_table(self, database, *, source_row, table_id, namespace,
                   parts, row_count, alternate_namespace=None):
        document_id = "document-" + table_id
        database.execute(
            "INSERT INTO documents VALUES (?, ?)",
            (document_id, json.dumps({
                "source_document_id": document_id,
                "artifact_id": "artifact-" + table_id,
            })),
        )
        identities = (namespace,) if alternate_namespace is None else (
            namespace, alternate_namespace
        )
        for alternate, current_namespace in enumerate(identities):
            locator = {
                "source_row": source_row,
                "table_id": table_id,
                "master_table_id": "master-" + table_id,
                "record_namespace": current_namespace,
                "source_document_id": document_id,
                "row_count": row_count,
                "first_native_ordinal": 1,
                "native_table": {"name": "native.csv"},
                "locator_convention": "test",
                "reader": {"format": "csv"},
                "build_fingerprint": current_namespace,
                "data_files": [
                    {
                        "size_bytes": len(payload),
                        "sha256": hashlib.sha256(payload).hexdigest(),
                    }
                    for payload in parts
                ],
            }
            if alternate:
                database.execute(
                    "INSERT INTO alternate_namespaces VALUES (?, ?, ?)",
                    (current_namespace, table_id, json.dumps(locator)),
                )
            else:
                database.execute(
                    "INSERT INTO tables VALUES (?, ?, ?, ?, ?)",
                    (current_namespace, table_id, locator["master_table_id"],
                     document_id, json.dumps(locator)),
                )
            manifest_name = "manifests/" + current_namespace + ".json"
            manifest = {
                "record_identity": {"namespace": current_namespace,
                                    "first_native_ordinal": 1},
                "build_fingerprint": current_namespace,
                "descriptor": {"table_id": table_id},
                "row_count": row_count,
                "data_files": [
                    {"size": len(payload),
                     "sha256": hashlib.sha256(payload).hexdigest()}
                    for payload in parts
                ],
            }
            self.manifests.append(
                (manifest_name, json.dumps(manifest).encode("utf-8"))
            )
            for file_number, payload in enumerate(parts, 1):
                archive = f"row-{source_row:02d}-part-{file_number:04d}.tar"
                member = f"data/{namespace}-{file_number:05d}.parquet"
                if not alternate:
                    self.archives.setdefault(archive, []).append(
                        (member, payload)
                    )
                self.members.append((
                    source_row, table_id, current_namespace, document_id,
                    alternate, row_count, "manifests-0001.tar", manifest_name,
                    file_number, archive, member, len(payload),
                    hashlib.sha256(payload).hexdigest(),
                ))

    def test_discovery_only_canonical_tables(self):
        all_tables = self.master.list_tables()
        self.assertEqual(
            {(item["table_id"], int(item["source_row"]))
             for item in all_tables},
            {(TABLE_ID, 47), (EMPTY_ID, 1)},
        )
        self.assertEqual(len(all_tables), 2)
        self.assertEqual(
            [item["table_id"] for item in
             self.master.list_tables(source_row=47)],
            [TABLE_ID],
        )
        self.assertEqual(self.master.list_tables(source_row=999), [])

    def test_describe_and_master_table_id(self):
        details = self.master.describe(TABLE_ID)
        self.assertEqual(details["table_id"], TABLE_ID)
        self.assertEqual(details["record_namespace"], "a"*64)
        self.assertEqual(details["row_count"], 4)
        self.assertEqual(
            details["source_document"]["artifact_id"],
            "artifact-" + TABLE_ID,
        )
        self.assertEqual(
            [int(item["file_number"]) for item in details["files"]], [1, 2]
        )
        self.assertEqual(
            self.master.describe("master-" + TABLE_ID)["table_id"], TABLE_ID
        )

    def test_required_archives_metadata_only(self):
        self.assertEqual(
            self.master.required_archives(TABLE_ID),
            ["row-47-part-0001.tar", "row-47-part-0002.tar"],
        )
        self.assertEqual(
            self.master.required_archives(TABLE_ID, include_manifest=True),
            ["row-47-part-0001.tar", "row-47-part-0002.tar",
             "manifests-0001.tar"],
        )
        (self.root / "row-47-part-0001.tar").unlink()
        self.assertEqual(len(self.master.required_archives(TABLE_ID)), 2)

    def test_trace_current_and_alternate_record_identity(self):
        (self.root / "row-47-part-0001.tar").unlink()
        for namespace, alternate in [("a"*64, False), ("b"*64, True)]:
            trace = self.master.trace(f"snmr-v1:{namespace}:3")
            self.assertEqual(trace["selector"]["native_record_ordinal"], 3)
            self.assertEqual(trace["canonical_namespace"], "a"*64)
            self.assertEqual(trace["alternate"], alternate)
        with self.assertRaises(ValueError):
            self.master.trace("snmr-v1:" + "a"*64 + ":5")

    def test_occurrence_alias_resolves_canonical_table(self):
        alias = "synthetic-occurrence"
        association = {
            "occurrence_table_id": alias,
            "table_id": TABLE_ID,
            "record_namespace": "a"*64,
        }
        with sqlite3.connect(self.root / "source-documents.sqlite3") as database:
            database.execute("CREATE TABLE metadata(key, value)")
            database.execute(
                "INSERT INTO metadata VALUES (?, ?)",
                ("cms_occurrence_links", json.dumps({alias: association})),
            )
            payload = json.loads(database.execute(
                "SELECT payload FROM tables WHERE table_id=?", (TABLE_ID,)
            ).fetchone()[0])
            payload["cms_occurrence"] = association
            database.execute(
                "UPDATE tables SET payload=? WHERE table_id=?",
                (json.dumps(payload), TABLE_ID),
            )
        metadata = self.master.describe(alias)
        self.assertEqual(metadata["requested_table_id"], alias)
        self.assertEqual(metadata["table_id"], TABLE_ID)
        self.assertEqual(self.master.load(alias).num_rows, 4)
        self.assertEqual(len(self.master.list_tables()), 2)

    def test_load_multiple_parts_with_native_types_and_order(self):
        table = self.master.load(TABLE_ID)
        self.assertIsInstance(table, pa.Table)
        self.assertEqual(table.schema, SCHEMA)
        self.assertEqual(table.to_pydict(), {
            "county_fips": ["01001", "01003", "01005", "01007"],
            "value": [1, None, 3, 4],
            "__substancenet_native_record_ordinal": [1, 2, 3, 4],
        })

    def test_project_columns_and_stream_batches(self):
        selected = self.master.load(TABLE_ID, columns=["county_fips"])
        self.assertEqual(selected.column_names, ["county_fips"])
        batches = list(self.master.iter_batches(
            TABLE_ID, columns=["county_fips"], batch_size=1
        ))
        self.assertEqual([batch.num_rows for batch in batches], [1]*4)
        self.assertEqual(
            [value for batch in batches
             for value in batch.column(0).to_pylist()],
            ["01001", "01003", "01005", "01007"],
        )

    def test_invalid_column_selections(self):
        for names in (["unknown"], ["value", "value"], []):
            with self.subTest(columns=names):
                with self.assertRaises(ValueError):
                    self.master.load(TABLE_ID, columns=names)
                with self.assertRaises(ValueError):
                    list(self.master.iter_batches(TABLE_ID, columns=names))
        with self.assertRaises(TypeError):
            self.master.load(TABLE_ID, columns="value")

    def test_invalid_batch_sizes(self):
        for size in (0, -1, 1.5, True):
            with self.subTest(batch_size=size):
                with self.assertRaises(ValueError):
                    list(self.master.iter_batches(TABLE_ID, batch_size=size))

    def test_empty_table_preserves_schema(self):
        empty = self.master.load(EMPTY_ID)
        self.assertIsInstance(empty, pa.Table)
        self.assertEqual(empty.num_rows, 0)
        self.assertEqual(empty.schema, SCHEMA)
        projected = self.master.load(EMPTY_ID, columns=["county_fips"])
        self.assertEqual(projected.schema, pa.schema([
            pa.field("county_fips", pa.string())
        ]))

    def test_unknown_identifier(self):
        with self.assertRaises((KeyError, ValueError)):
            self.master.describe("no-such-table")
        with self.assertRaises((KeyError, ValueError)):
            self.master.load("no-such-table")

    def test_missing_archive(self):
        (self.root / "row-47-part-0002.tar").unlink()
        # Describe/list are independent of local downloads.
        self.assertEqual(self.master.describe(TABLE_ID)["row_count"], 4)
        self.assertEqual(len(self.master.list_tables()), 2)
        with self.assertRaises(FileNotFoundError):
            self.master.load(TABLE_ID)


if __name__ == "__main__":
    unittest.main()
