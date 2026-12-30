"""Read source-native tables from the portable private SubstanceNet master.

Place this module beside read_master.py or import both from runtime.tools.
The root is a local or mounted directory containing the portable index.
Only requested data TAR volumes need to be present; nothing is extracted,
downloaded, modified, or harmonized. Data access requires PyArrow.

This class selects one canonical table at a time. Source-family or FBI
archive-level groupings are not concatenated automatically. Physical Parquet
columns are preserved, including stored native ordinals. Selected member size,
schemas, and total row count are checked on a complete read; digest verification
of an entire member remains the existing read_master.py extraction operation.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
from typing import Iterator, Sequence

if __package__:
    from .read_master import member_stream, read
else:
    from read_master import member_stream, read


class SubstanceNetMaster:
    """Read-only entry point to one portable SubstanceNet master."""

    def __init__(self, root: str | Path):
        self.root = Path(root).expanduser().resolve()
        for filename in ("source-documents.sqlite3", "members.csv"):
            if not (self.root / filename).is_file():
                raise FileNotFoundError(self.root / filename)

    def list_tables(self, source_row: int | str | None = None) -> list[dict]:
        """List canonical native tables, optionally restricted to one source row."""
        query = """
            SELECT t.table_id, t.master_table_id, t.record_namespace,
                   t.source_document_id,
                   json_extract(t.payload, '$.source_row'),
                   json_quote(json_extract(t.payload, '$.native_table')),
                   json_extract(t.payload, '$.row_count'),
                   json_extract(d.payload, '$.artifact.source_path'),
                   json_extract(d.payload, '$.artifact.member_path')
            FROM tables AS t
            LEFT JOIN documents AS d
              ON d.source_document_id = t.source_document_id
        """
        parameters = ()
        if source_row is not None:
            value = str(source_row)
            number = value.removeprefix("row-").removeprefix("row_")
            if number.isdecimal():
                number = str(int(number))
                variants = (number, number.zfill(2), "row-" + number,
                            "row-" + number.zfill(2), "row_" + number,
                            "row_" + number.zfill(2))
            else:
                variants = (value,)
            query += " WHERE CAST(json_extract(t.payload, '$.source_row') AS TEXT) IN (" + ",".join("?" for _ in variants) + ")"
            parameters = variants
        query += " ORDER BY t.table_id"
        uri = (self.root / "source-documents.sqlite3").as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(uri, uri=True)) as index:
            return [
                {
                    "table_id": table_id,
                    "master_table_id": master_table_id,
                    "record_namespace": namespace,
                    "source_document_id": document_id,
                    "source_row": row,
                    "native_table": json.loads(native_table),
                    "row_count": row_count,
                    "source_path": source_path,
                    "member_path": member_path,
                }
                for (table_id, master_table_id, namespace, document_id, row,
                     native_table, row_count, source_path, member_path)
                in index.execute(query, parameters)
            ]

    def describe(self, table_id: str) -> dict:
        """Resolve an exact table ID, master table ID, or registered occurrence alias."""
        if not isinstance(table_id, str) or not table_id:
            raise ValueError("A nonempty table ID is required")
        return read(self.root, table=table_id)

    def required_archives(self, table_id: str, *, include_manifest: bool = False) -> list[str]:
        """List TAR volumes needed for this table without opening any."""
        files = self.describe(table_id)["files"]
        archives = [row["archive"] for row in files]
        if include_manifest:
            archives += [row["manifest_archive"] for row in files]
        return list(dict.fromkeys(archives))

    def trace(self, record_id: str) -> dict:
        """Resolve a record ID through the companion source-document index."""
        return read(self.root, record=record_id)

    @staticmethod
    def _selected_columns(parquet_file, columns: Sequence[str] | None) -> list[str] | None:
        if columns is None:
            return None
        if isinstance(columns, str):
            raise TypeError("columns must be a sequence of physical column names")
        names = list(columns)
        if not names or len(set(names)) != len(names):
            raise ValueError("columns must contain unique, nonempty selections")
        available = parquet_file.schema_arrow.names
        for name in names:
            if not isinstance(name, str) or available.count(name) != 1:
                raise ValueError(f"Unknown or ambiguous physical column: {name!r}")
        return names

    @contextmanager
    def _open_parquet(self, member: dict):
        import pyarrow.parquet as pq

        with member_stream(self.root, member["archive"], member["member"]) as stream:
            if stream.seek(0, 2) != int(member["size_bytes"]):
                raise ValueError(f"Unexpected Parquet size: {member['archive']} / {member['member']}")
            stream.seek(0)
            parquet_file = pq.ParquetFile(stream)
            try:
                yield parquet_file
            finally:
                parquet_file.close()

    def _files(self, table_id: str) -> list[dict]:
        files = self.describe(table_id)["files"]
        missing = list(dict.fromkeys(
            member["archive"] for member in files
            if not (self.root / member["archive"]).is_file()
        ))
        if missing:
            raise FileNotFoundError(
                "Required master volumes are missing: " + ", ".join(missing)
            )
        return files

    def iter_batches(
        self, table_id: str, *, columns: Sequence[str] | None = None,
        batch_size: int = 32768,
    ) -> Iterator:
        """Stream Arrow RecordBatch objects in native file and row order."""
        if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size <= 0:
            raise ValueError("batch_size must be a positive integer")
        schema = None
        files = self._files(table_id)
        rows = 0
        for member in files:
            with self._open_parquet(member) as parquet_file:
                rows += parquet_file.metadata.num_rows
                if schema is None:
                    schema = parquet_file.schema_arrow
                elif not schema.equals(parquet_file.schema_arrow):
                    raise ValueError("Table parts have incompatible Arrow schemas")
                selection = self._selected_columns(parquet_file, columns)
                for batch in parquet_file.iter_batches(
                    batch_size=batch_size, columns=selection
                ):
                    yield batch if selection is None else batch.select(selection)
        if rows != int(files[0]["table_rows"]):
            raise ValueError("Parquet row count differs from the master index")

    def load(self, table_id: str, *, columns: Sequence[str] | None = None):
        """Load one native table as an Arrow Table; use iter_batches if it exceeds RAM."""
        import pyarrow as pa

        tables = []
        schema = None
        files = self._files(table_id)
        rows = 0
        for member in files:
            with self._open_parquet(member) as parquet_file:
                rows += parquet_file.metadata.num_rows
                if schema is None:
                    schema = parquet_file.schema_arrow
                elif not schema.equals(parquet_file.schema_arrow):
                    raise ValueError("Table parts have incompatible Arrow schemas")
                selection = self._selected_columns(parquet_file, columns)
                part = parquet_file.read(columns=selection)
                tables.append(part if selection is None else part.select(selection))
        if rows != int(files[0]["table_rows"]):
            raise ValueError("Parquet row count differs from the master index")
        return pa.concat_tables(tables)
