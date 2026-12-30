"""Read source-native tables from a local or public Google Drive master.

This is the native access layer, not the scientific SubstanceNet builder.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
import csv
import hashlib
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import RLock
from typing import Iterator, Sequence
from weakref import finalize

if __package__:
    from .read_master import (MEMBER_COLUMNS, MasterIntegrityError, MasterLookupError,
                              archive_path, locate, lookup, member_stream, read_manifest)
else:
    from read_master import (MEMBER_COLUMNS, MasterIntegrityError, MasterLookupError,
                             archive_path, locate, lookup, member_stream, read_manifest)


RECORD_ID_COLUMN = "__substancenet_master_record_id"
NATIVE_ORDINAL_COLUMN = "__substancenet_native_record_ordinal"

# Frozen source-row labels, from protocols/dataset_specification.md §3.
# Only rows actually present in the selected master are returned by discovery.
SOURCE_NAMES = {
    1: "Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk",
    2: "Census county population estimates",
    3: "OMB metropolitan and micropolitan delineation files",
    4: "HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files",
    5: "HUD Continuum of Care boundary files",
    6: "Census Gazetteer county file",
    7: "NCHS Urban-Rural Classification Scheme for Counties",
    8: "HIDTA county designations",
    9: "CDC WONDER multiple cause of death",
    10: "CDC provisional county overdose counts",
    11: "NCHS model-based county overdose rates",
    12: "CDC provisional overdose counts by drug class",
    13: "NCHS provisional COVID-19 deaths by county",
    14: "CDC opioid dispensing rates",
    15: "CDC buprenorphine and naloxone dispensing rates",
    16: "CMS Medicare Part D opioid prescribing rates by geography",
    17: "CMS Medicaid opioid prescribing rates by geography",
    18: "CMS Medicare Part D prescribers",
    21: "DEA NFLIS-Drug public data",
    22: "DEA ARCOS retail drug summary reports",
    23: "CBP nationwide drug seizures",
    24: "CDC AtlasPlus",
    26: "CMS NPPES provider registry",
    27: "HRSA shortage area designations",
    28: "HRSA health center sites",
    29: "CMS Provider of Services file",
    32: "CDC PLACES",
    33: "Census Small Area Health Insurance Estimates",
    34: "BLS Local Area Unemployment Statistics",
    35: "BLS Quarterly Census of Employment and Wages",
    36: "BEA county personal income",
    37: "Census Small Area Income and Poverty Estimates",
    38: "Census County Business Patterns",
    39: "Census SNAP recipient estimates",
    40: "HUD Fair Market Rents",
    41: "FHFA House Price Index",
    42: "Census Building Permits Survey",
    43: "HUD Comprehensive Housing Affordability Strategy",
    44: "HUD Point-in-Time counts",
    45: "Eviction Lab",
    46: "FBI Crime Data Explorer",
    47: "ACS 5-year county tables",
    48: "CDC Social Vulnerability Index",
    49: "USDA rural-urban continuum codes",
    50: "FCC broadband data",
    51: "MIT Election Lab county presidential returns",
    52: "Joint Economic Committee social capital index",
    53: "Opportunity Insights Social Capital Atlas",
    54: "Census county adjacency file",
    55: "ACS county-to-county commuting flows",
    56: "LEHD origin-destination files",
    57: "IRS county-to-county migration",
    58: "ACS county-to-county migration flows",
    59: "FHWA National Highway System",
    61: "NOAA county climate series (nClimDiv)",
}


class MissingVolumeError(FileNotFoundError):
    """One or more selected archives are not available in the master directory."""


def _source_number(row):
    value = str(row).removeprefix("row-").removeprefix("row_")
    return int(value) if value.isdecimal() else None


def _source_variants(row):
    number = _source_number(row)
    if number is None:
        return (str(row),)
    value = str(number)
    padded = value.zfill(2)
    return (value, padded, "row-" + value, "row-" + padded,
            "row_" + value, "row_" + padded)


def _signature(path):
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


class _MemberIndex:
    """Lazy, disposable, local metadata index; never written into the master."""

    def __init__(self, source):
        self.source = source
        self._directory = None
        self._cleanup = None
        self._signature = None
        self._lock = RLock()

    def close(self):
        with self._lock:
            if self._directory is not None:
                self._cleanup()
                self._directory = None
                self._cleanup = None
                self._signature = None

    def _build(self, signature):
        self.close()
        temporary = TemporaryDirectory(prefix="substancenet-member-index-")
        path = Path(temporary.name) / "members.sqlite3"
        try:
            with closing(sqlite3.connect(path)) as database, database:
                # The cache contains only a copy of metadata and is disposable.
                database.execute("PRAGMA journal_mode=OFF")
                database.execute("PRAGMA synchronous=OFF")
                database.execute("CREATE TABLE members(namespace TEXT NOT NULL, payload TEXT NOT NULL)")
                with self.source.open(encoding="utf-8-sig", newline="") as stream:
                    reader = csv.DictReader(stream)
                    if (reader.fieldnames is None or len(set(reader.fieldnames)) != len(reader.fieldnames)
                            or not set(MEMBER_COLUMNS).issubset(reader.fieldnames)):
                        raise MasterIntegrityError("Invalid members.csv header")
                    def records():
                        for row in reader:
                            if None in row or any(row.get(column) is None for column in MEMBER_COLUMNS):
                                raise MasterIntegrityError("Malformed members.csv row")
                            yield row["record_namespace"], json.dumps(row, separators=(",", ":"))
                    database.executemany("INSERT INTO members VALUES (?, ?)", records())
                database.execute("CREATE INDEX namespaces ON members(namespace)")
            if _signature(self.source) != signature:
                raise MasterIntegrityError("members.csv changed while its local index was being built")
        except BaseException:
            temporary.cleanup()
            raise
        self._directory, self._signature = temporary, signature
        self._cleanup = finalize(self, temporary.cleanup)

    def __call__(self, namespace):
        with self._lock:
            current = _signature(self.source)
            if current != self._signature:
                self._build(current)
            path = Path(self._directory.name) / "members.sqlite3"
            uri = path.as_uri() + "?mode=ro&immutable=1"
            with closing(sqlite3.connect(uri, uri=True)) as database:
                return [json.loads(payload) for (payload,) in database.execute(
                    "SELECT payload FROM members WHERE namespace=?", (namespace,)
                )]


class SubstanceNetMaster:
    """Read-only entry point to a local or public Drive portable master."""

    def __init__(self, root: str | Path):
        self.root = Path(root).expanduser().resolve()
        for filename in ("source-documents.sqlite3", "members.csv"):
            if not (self.root / filename).is_file():
                raise FileNotFoundError(self.root / filename)
        self._members = _MemberIndex(self.root / "members.csv")
        self._remote_members = None
        self._transport = None
        self._remote_cleanup = None
        self._remote_closed = False

    @classmethod
    def from_public_drive(cls, folder_url=None, *, api_key=None, receipt_id=None,
                          cache_dir=None, timeout=60, attempts=3):
        """Open a shared master directly, without Google sign-in or Drive mounting.

        With no folder_url, use the published SubstanceNet snapshot. The receipt
        and two native metadata indexes are cached locally; archive content is
        read by member-relative byte ranges. The optional cache_dir is a parent
        for snapshot-specific metadata directories; leave None for a temporary
        cache that is removed at close. A Google Drive API key may be supplied
        if the public download service does not honor Range requests.
        """
        from .drive_transport import PUBLIC_MASTER_FOLDER_URL, PublicDriveTransport
        from .remote_members import RemoteMembers

        folder_url = PUBLIC_MASTER_FOLDER_URL if folder_url is None else folder_url
        transport = PublicDriveTransport(folder_url, api_key=api_key,
                                         receipt_id=receipt_id, timeout=timeout,
                                         attempts=attempts)
        temporary = None
        try:
            # Probe one range before fetching the much larger metadata indexes.
            archives = [(name, entry["bytes"]) for name, entry in transport.files.items()
                        if name.endswith(".tar") and entry["bytes"] >= 512]
            if not archives:
                raise MasterIntegrityError("Transfer receipt contains no TAR volumes")
            name, _ = min(archives, key=lambda entry: (entry[1], entry[0]))
            transport.read_range(name, 0, 512)
            if cache_dir is None:
                temporary = TemporaryDirectory(prefix="substancenet-drive-")
                root = Path(temporary.name)
            else:
                # A receipt-specific directory prevents mixing indexes from snapshots.
                signature = hashlib.sha256(json.dumps(
                    transport.receipt, sort_keys=True, separators=(",", ":")
                ).encode("utf-8")).hexdigest()
                root = Path(cache_dir).expanduser().resolve() / signature
                root.mkdir(parents=True, exist_ok=True)
            for filename in ("COMPLETE.json", "members.csv", "source-documents.sqlite3"):
                transport.download_metadata(filename, root / filename)
            master = cls(root)
            master._remote_members = RemoteMembers(master.root, transport)
            master._transport = transport
            if temporary is not None:
                master._remote_cleanup = finalize(master, temporary.cleanup)
            return master
        except BaseException:
            transport.close()
            if temporary is not None:
                temporary.cleanup()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        """Release local indexes and temporary caches. The master is untouched."""
        self._members.close()
        if self._transport is not None and not self._remote_closed:
            self._remote_closed = True
            self._remote_members.close()
            self._transport.close()
            if self._remote_cleanup is not None:
                self._remote_cleanup()
                self._remote_cleanup = None

    def _ensure_open(self):
        if self._remote_closed:
            raise ValueError("Public Drive reader is closed; open a new reader instance")

    def has_archive(self, archive: str) -> bool:
        """Check whether an archive is listed (remote) or present (local)."""
        self._ensure_open()
        path = archive_path(self.root, archive)
        if self._remote_members is not None:
            return self._remote_members.has_archive(archive)
        return path.is_file()

    @contextmanager
    def _member_stream(self, archive, member):
        if not self.has_archive(archive):
            raise MissingVolumeError("Required master volume is missing: " + archive)
        manager = (self._remote_members.member_stream(archive, member)
                   if self._remote_members is not None else
                   member_stream(self.root, archive, member))
        with manager as stream:
            yield stream

    @contextmanager
    def _catalog(self):
        self._ensure_open()
        uri = (self.root / "source-documents.sqlite3").as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(uri, uri=True)) as database:
            yield database

    def list_sources(self) -> list[dict]:
        """List only represented source rows, names, and canonical table counts."""
        with self._catalog() as database:
            rows = database.execute("""
                SELECT json_extract(payload, '$.source_row'), COUNT(*)
                FROM tables GROUP BY 1 ORDER BY 1
            """)
            return [{"source_row": row, "source_name": SOURCE_NAMES.get(_source_number(row)),
                     "table_count": count} for row, count in rows]

    def list_tables(
        self, source_row: int | str | None = None, *, limit: int | None = None,
        offset: int = 0,
    ) -> list[dict]:
        """List canonical native tables, optionally by source row and page."""
        return self._find_tables(source_row, None, limit, offset)

    def search_tables(
        self, query: str, *, source_row: int | str | None = None,
        limit: int = 100, offset: int = 0,
    ) -> list[dict]:
        """Find literal text in source labels, identifiers, native names, or paths."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("A nonempty search query is required")
        return self._find_tables(source_row, query.strip(), limit, offset)

    def _find_tables(self, source_row, query, limit, offset):
        if (limit is not None and (type(limit) is not int or limit <= 0)
                or type(offset) is not int or offset < 0):
            raise ValueError("limit must be positive or None; offset must be nonnegative")
        sql = """
            SELECT t.table_id, t.master_table_id, t.record_namespace,
                   t.source_document_id,
                   json_extract(t.payload, '$.source_row'),
                   json_quote(json_extract(t.payload, '$.native_table')),
                   json_extract(t.payload, '$.row_count'),
                   json_extract(d.payload, '$.artifact.source_path'),
                   json_extract(d.payload, '$.artifact.member_path')
            FROM tables AS t LEFT JOIN documents AS d
              ON d.source_document_id = t.source_document_id
        """
        source_expression = "CAST(json_extract(t.payload, '$.source_row') AS TEXT)"
        clauses, parameters = [], []
        if source_row is not None:
            variants = _source_variants(source_row)
            clauses.append(source_expression + " IN (" + ",".join("?" for _ in variants) + ")")
            parameters.extend(variants)
        if query is not None:
            searchable = ("t.table_id", "t.master_table_id",
                          "json_extract(t.payload, '$.native_table')",
                          "json_extract(d.payload, '$.artifact.source_path')",
                          "json_extract(d.payload, '$.artifact.member_path')")
            conditions = ["instr(lower(COALESCE(" + part + ", '')), lower(?)) > 0"
                          for part in searchable]
            parameters.extend([query] * len(searchable))
            name_matches = tuple(variant for row, name in SOURCE_NAMES.items()
                                 if query.casefold() in name.casefold()
                                 for variant in _source_variants(row))
            if name_matches:
                conditions.append(source_expression + " IN (" + ",".join("?" for _ in name_matches) + ")")
                parameters.extend(name_matches)
            clauses.append("(" + " OR ".join(conditions) + ")")
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY t.table_id LIMIT ? OFFSET ?"
        parameters.extend([-1 if limit is None else limit, offset])
        with self._catalog() as database:
            return [
                {"table_id": table_id, "master_table_id": master_table_id,
                 "record_namespace": namespace, "source_document_id": document_id,
                 "source_row": row, "source_name": SOURCE_NAMES.get(_source_number(row)),
                 "native_table": json.loads(native_table), "row_count": row_count,
                 "source_path": source_path, "member_path": member_path}
                for (table_id, master_table_id, namespace, document_id, row,
                     native_table, row_count, source_path, member_path)
                in database.execute(sql, parameters)
            ]

    @staticmethod
    def _catalog_metadata(database, key):
        if not database.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='metadata'").fetchone():
            return {}
        result = database.execute("SELECT value FROM metadata WHERE key=?", (key,)).fetchone()
        return json.loads(result[0]) if result else {}

    def resolve_table_ids(self, table_id: str) -> list[str]:
        """Resolve exact IDs and registered aliases, without merging FBI archive parts."""
        if not isinstance(table_id, str) or not table_id:
            raise MasterLookupError("A nonempty table ID is required")
        with self._catalog() as database:
            exact = database.execute("SELECT table_id FROM tables WHERE table_id=? OR master_table_id=?",
                                     (table_id, table_id)).fetchall()
            if len(exact) == 1:
                return [exact[0][0]]
            if exact:
                raise MasterLookupError("Ambiguous table identity: " + table_id)
            occurrence = self._catalog_metadata(database, "cms_occurrence_links").get(table_id)
            if occurrence:
                target = database.execute("SELECT payload FROM tables WHERE table_id=? AND record_namespace=?",
                                          (occurrence["table_id"], occurrence["record_namespace"])).fetchone()
                if (not target or occurrence.get("occurrence_table_id") != table_id
                        or json.loads(target[0]).get("cms_occurrence") != occurrence):
                    raise MasterIntegrityError("Incorrect CMS occurrence target")
                return [occurrence["table_id"]]
            parts = self._catalog_metadata(database, "fbi_archive_links").get(table_id)
            if parts is not None:
                if (not isinstance(parts, list) or not parts or
                        any(not isinstance(part, str) for part in parts)
                        or len(set(parts)) != len(parts)
                        or not all(database.execute("SELECT 1 FROM tables WHERE table_id=?", (part,)).fetchone()
                                   for part in parts)):
                    raise MasterIntegrityError("Invalid FBI archive-to-part association")
                return parts
        raise MasterLookupError("Unknown table identity: " + table_id)

    def _lookup(self, table_id):
        self._ensure_open()
        try:
            return lookup(self.root, table_id, None, member_rows=self._members)
        except MasterLookupError as error:
            # Give explicit instructions for an archive grouping rather than silently
            # concatenating independent native tables with possible schema differences.
            try:
                identifiers = self.resolve_table_ids(table_id)
            except MasterLookupError:
                raise error
            if identifiers != [table_id]:
                raise MasterLookupError(
                    "Select one canonical table from resolve_table_ids(): " + ", ".join(identifiers)
                ) from error
            raise

    def describe(self, table_id: str) -> dict:
        """Resolve exactly one native table and its portable member locations."""
        result, _, _ = self._lookup(table_id)
        result["source_name"] = SOURCE_NAMES.get(_source_number(result["source_row"]))
        return result

    def manifest(self, table_id: str) -> dict:
        """Return the original, identity-checked TABLE.json and field metadata."""
        result, locator, _ = self._lookup(table_id)
        manifest, _ = read_manifest(self.root, result, locator, open_member=self._member_stream)
        return manifest

    def required_archives(self, table_id: str, *, include_manifest: bool = False) -> list[str]:
        """List required data TARs; optionally include the original manifest TAR."""
        files = self.describe(table_id)["files"]
        archives = [row["archive"] for row in files]
        if include_manifest:
            archives += [row["manifest_archive"] for row in files]
        for archive in archives:
            archive_path(self.root, archive)
        return list(dict.fromkeys(archives))

    def trace(self, record_id: str) -> dict:
        """Resolve a stable record ID to the actual source and native row position."""
        self._ensure_open()
        result, locator, ordinal = lookup(self.root, None, record_id, member_rows=self._members)
        manifest, _ = read_manifest(self.root, result, locator, open_member=self._member_stream)
        result.update(record_id=record_id, selector=locate(locator, manifest["record_identity"], ordinal))
        return result

    def _selected_files(self, table_id):
        details = self.describe(table_id)
        missing = list(dict.fromkeys(member["archive"] for member in details["files"]
                       if not self.has_archive(member["archive"])))
        if missing:
            raise MissingVolumeError("Required master volumes are missing: " + ", ".join(missing))
        return details

    def verify(self, table_id: str, *, include_manifest: bool = False) -> dict:
        """Explicitly hash only selected Parquet members and optionally check TABLE.json."""
        details = self._selected_files(table_id)
        if include_manifest:
            self.manifest(table_id)
        verified_bytes = 0
        for row in details["files"]:
            expected = row["sha256"]
            if not expected:
                raise MasterIntegrityError("Missing recorded member digest: " + row["member"])
            with self._member_stream(row["archive"], row["member"]) as stream:
                digest, size = hashlib.sha256(), 0
                while block := stream.read(1024 * 1024):
                    digest.update(block)
                    size += len(block)
            if size != int(row["size_bytes"]) or digest.hexdigest() != expected:
                raise MasterIntegrityError("Parquet size or SHA-256 mismatch: " + row["member"])
            verified_bytes += size
        return {"table_id": details["table_id"], "verified_members": len(details["files"]),
                "verified_bytes": verified_bytes, "manifest_checked": include_manifest}

    @staticmethod
    def _selected_columns(parquet_file, columns: Sequence[str] | None) -> list[str] | None:
        if columns is None:
            return None
        if isinstance(columns, str):
            raise TypeError("columns must be a sequence of physical column names")
        names = list(columns)
        if not names or any(not isinstance(name, str) or not name for name in names) or len(set(names)) != len(names):
            raise ValueError("columns must contain unique, nonempty physical names")
        for name in names:
            if parquet_file.schema_arrow.names.count(name) != 1:
                raise ValueError(f"Unknown or ambiguous physical column: {name!r}")
        return names

    @contextmanager
    def _open_parquet(self, member):
        import pyarrow.parquet as pq

        with self._member_stream(member["archive"], member["member"]) as stream:
            if stream.seek(0, 2) != int(member["size_bytes"]):
                raise MasterIntegrityError(f"Unexpected Parquet size: {member['archive']} / {member['member']}")
            stream.seek(0)
            parquet_file = pq.ParquetFile(stream)
            try:
                yield parquet_file
            finally:
                parquet_file.close()

    @staticmethod
    def _read_columns(parquet_file, selection, details, include_record_id):
        available = parquet_file.schema_arrow.names
        if not include_record_id:
            return selection
        if RECORD_ID_COLUMN in available:
            raise MasterIntegrityError("Stored data already contain the reserved record ID column")
        if details.get("reader", {}).get("format") is None:
            raise MasterIntegrityError("Missing native reader format for record ID generation")
        if details["reader"]["format"] != "parquet":
            if available.count(NATIVE_ORDINAL_COLUMN) != 1:
                raise MasterIntegrityError("Converted table lacks its native ordinal column")
            if selection is not None and NATIVE_ORDINAL_COLUMN not in selection:
                return selection + [NATIVE_ORDINAL_COLUMN]
        return selection

    @staticmethod
    def _project(data, selection, details, include_record_id, row_offset):
        if not include_record_id:
            return data if selection is None else data.select(selection)
        import pyarrow as pa
        import pyarrow.compute as pc

        if details["reader"]["format"] == "parquet":
            first = int(details["first_native_ordinal"]) + row_offset
            ordinals = pa.array(range(first, first + data.num_rows), type=pa.int64())
        else:
            ordinals = data.column(NATIVE_ORDINAL_COLUMN)
            if (not pa.types.is_integer(ordinals.type) or ordinals.null_count
                    or (len(ordinals) and pc.min(ordinals).as_py() <= 0)):
                raise MasterIntegrityError("Invalid stored native record ordinals")
        identifiers = pc.binary_join_element_wise(
            pa.scalar("snmr-v1:" + details["record_namespace"] + ":"),
            pc.cast(ordinals, pa.string()), pa.scalar("")
        )
        projected = data if selection is None else data.select(selection)
        return projected.append_column(RECORD_ID_COLUMN, identifiers)

    def schema(self, table_id: str, *, columns: Sequence[str] | None = None,
               include_record_id: bool = False):
        """Inspect the first Parquet footer without reading its records."""
        import pyarrow as pa

        details = self.describe(table_id)
        with self._open_parquet(details["files"][0]) as parquet_file:
            selection = self._selected_columns(parquet_file, columns)
            self._read_columns(parquet_file, selection, details, include_record_id)
            schema = parquet_file.schema_arrow
            if selection is not None:
                schema = pa.schema([schema.field(name) for name in selection], metadata=schema.metadata)
            if include_record_id:
                schema = schema.append(pa.field(RECORD_ID_COLUMN, pa.string()))
            return schema

    def iter_batches(
        self, table_id: str, *, columns: Sequence[str] | None = None,
        batch_size: int = 32768, include_record_id: bool = False,
    ) -> Iterator:
        """Stream Arrow batches in native order. Full exhaustion checks total rows."""
        if type(batch_size) is not int or batch_size <= 0:
            raise ValueError("batch_size must be a positive integer")
        details = self._selected_files(table_id)
        schema, rows = None, 0
        for member in details["files"]:
            with self._open_parquet(member) as parquet_file:
                if schema is None:
                    schema = parquet_file.schema_arrow
                elif not schema.equals(parquet_file.schema_arrow):
                    raise MasterIntegrityError("Table parts have incompatible Arrow schemas")
                selection = self._selected_columns(parquet_file, columns)
                read_columns = self._read_columns(parquet_file, selection, details, include_record_id)
                for batch in parquet_file.iter_batches(batch_size=batch_size, columns=read_columns):
                    projected = self._project(batch, selection, details, include_record_id, rows)
                    rows += batch.num_rows
                    yield projected
        if rows != details["row_count"]:
            raise MasterIntegrityError("Parquet row count differs from the master index")

    def load(self, table_id: str, *, columns: Sequence[str] | None = None,
             include_record_id: bool = False):
        """Return a complete Arrow Table. Use iter_batches for data larger than RAM."""
        import pyarrow as pa

        details = self._selected_files(table_id)
        tables, schema, rows = [], None, 0
        for member in details["files"]:
            with self._open_parquet(member) as parquet_file:
                if schema is None:
                    schema = parquet_file.schema_arrow
                elif not schema.equals(parquet_file.schema_arrow):
                    raise MasterIntegrityError("Table parts have incompatible Arrow schemas")
                selection = self._selected_columns(parquet_file, columns)
                read_columns = self._read_columns(parquet_file, selection, details, include_record_id)
                part = parquet_file.read(columns=read_columns)
                tables.append(self._project(part, selection, details, include_record_id, rows))
                rows += part.num_rows
        if rows != details["row_count"]:
            raise MasterIntegrityError("Parquet row count differs from the master index")
        return pa.concat_tables(tables)


def main(argv=None):
    """Command-line metadata discovery, selected-table smoke read and verification."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    location = parser.add_mutually_exclusive_group(required=True)
    location.add_argument("--root", type=Path, help="Portable local master directory")
    location.add_argument("--public-drive", action="store_true",
                          help="Published public Google Drive master")
    parser.add_argument("--folder-url", help="Alternative public master folder URL or ID")
    parser.add_argument("--cache-dir", type=Path,
                        help="Parent for snapshot-specific public Drive metadata cache")
    parser.add_argument("--receipt-id", help="Public COMPLETE.json file ID for a different master")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("sources")
    tables = sub.add_parser("tables")
    tables.add_argument("--source-row", type=int)
    tables.add_argument("--limit", type=int, default=100)
    tables.add_argument("--offset", type=int, default=0)
    search = sub.add_parser("search")
    search.add_argument("query")
    search.add_argument("--source-row", type=int)
    search.add_argument("--limit", type=int, default=100)
    for command in ("describe", "manifest", "resolve", "smoke", "verify"):
        child = sub.add_parser(command)
        child.add_argument("table_id")
        if command == "verify":
            child.add_argument("--manifest", action="store_true")
    trace = sub.add_parser("trace")
    trace.add_argument("record_id")
    args = parser.parse_args(argv)
    try:
        import os
        if args.root is not None and any(value is not None for value in
                (args.cache_dir, args.receipt_id, args.folder_url)):
            parser.error("--cache-dir, --receipt-id and --folder-url require --public-drive")
        opened = (SubstanceNetMaster(args.root) if args.root is not None else
                  SubstanceNetMaster.from_public_drive(args.folder_url,
                    api_key=os.environ.get("GOOGLE_DRIVE_API_KEY"),
                    receipt_id=args.receipt_id, cache_dir=args.cache_dir))
        with opened as master:
            if args.command == "sources":
                result = master.list_sources()
            elif args.command == "tables":
                result = master.list_tables(args.source_row, limit=args.limit, offset=args.offset)
            elif args.command == "search":
                result = master.search_tables(args.query, source_row=args.source_row, limit=args.limit)
            elif args.command == "describe":
                result = master.describe(args.table_id)
            elif args.command == "manifest":
                result = master.manifest(args.table_id)
            elif args.command == "resolve":
                result = master.resolve_table_ids(args.table_id)
            elif args.command == "verify":
                result = master.verify(args.table_id, include_manifest=args.manifest)
            elif args.command == "trace":
                result = master.trace(args.record_id)
            else:
                details = master.describe(args.table_id)
                schema = master.schema(args.table_id)
                with closing(master.iter_batches(args.table_id, batch_size=1)) as batches:
                    batch = next(batches, None)
                result = {"table_id": details["table_id"], "indexed_rows": details["row_count"],
                          "sample_rows_read": 0 if batch is None else batch.num_rows,
                          "schema": str(schema), "status": "selected_table_readable"}
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, sqlite3.Error) as error:
        parser.exit(1, f"SubstanceNet reader: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
