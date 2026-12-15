#!/usr/bin/env python3
"""Small source-native Parquet writer and read-only provenance interface.

This module implements CSV/TSV tables and exact adoption of existing Parquet.
Other formats, worksheet sections, semantic interpretation, release packaging,
and network restoration belong to their respective adapters/coordinator.

``build_table(descriptor, output_root)`` is a coordinator operation. Workers may
build into separate roots; only one coordinator should append to a shared root.
Only MANIFEST.json entries are committed tables. Unlisted staging files and
registry rows do not constitute completed output.

CSV fields stay strings: an empty field is "", not null; "NULL" is also text.
Field positions and native record ordinals are one-based. The census uses
zero-based field positions: an adapter must explicitly add one and retain the
original as census_native_position with census_position_convention="zero_based".
CSV ordinals include
the optional header record and count logical records, not physical text lines.
Parquet ordinals count original input rows in the file's declared row order.
Stable record IDs combine a table occurrence/locator namespace and that native
ordinal. Full IDs are generated on reads; compact ordinal storage avoids an
enormous redundant record-mapping table.

See ``example_descriptor()`` or ``--help`` for the explicit input contract.
No scientific meanings are inferred from field names, paths, values or years.

The registry is a WORKSPACE companion, including a private materializations
cache. A release exporter must omit that cache and replace external_path values
with verified portable package/member mappings. It must carry existing access
dispositions and exclude private metadata; this module does not publish files.
release_ready remains false until the release coordinator performs that work.

An optional artifact.verification={sha256, stat_identity} may carry a trusted
local restoration receipt. stat_identity must match _stat_identity(path)
exactly. This reuses an existing digest, not an unverified object_id assertion.
The receipt and input path are omitted from the scientific descriptor/fingerprint.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import gzip
import zipfile
import tarfile
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import tempfile
from typing import Any, Iterator, Mapping, Sequence


CORE_VERSION = "2026-12-14-native-parquet-1"
SCHEMA_VERSION = "substancenet-native-master-v1"
RECORD_ID_COLUMN = "__substancenet_master_record_id"
RECORD_ORDINAL_COLUMN = "__substancenet_native_record_ordinal"
REGISTRY_FILENAME = "provenance.sqlite"
_RESERVED_COLUMNS = {RECORD_ID_COLUMN, RECORD_ORDINAL_COLUMN}
_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class MasterDataError(ValueError):
    """An explicit descriptor, parsing, integrity, or provenance error."""


class MissingPackageError(FileNotFoundError):
    """A declared local component is missing; no live-source fallback occurs."""


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _stat_identity(path: Path) -> dict[str, int]:
    stat = path.stat()
    return {"size": stat.st_size, "mtime_ns": stat.st_mtime_ns,
            "ctime_ns": stat.st_ctime_ns, "device": stat.st_dev, "inode": stat.st_ino}


def _verified_input_digest(descriptor: Mapping[str, Any], input_stat: Mapping[str, int]) -> str | None:
    verification = descriptor["artifact"].get("verification")
    if not isinstance(verification, dict) or verification.get("stat_identity") != input_stat:
        return None
    digest = str(verification.get("sha256", "")).lower()
    if not _SHA256_PATTERN.fullmatch(digest):
        return None
    expected = descriptor["artifact"].get("sha256")
    if expected and expected != digest:
        raise MasterDataError("Restoration receipt and frozen artifact SHA-256 disagree")
    return digest


def _arrow():
    try:
        import pyarrow as arrow
        import pyarrow.compute as compute
        import pyarrow.parquet as parquet
    except ImportError as error:
        raise MasterDataError("PyArrow is required for build/scan. Install the pinned master runtime dependencies.") from error
    return arrow, compute, parquet


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                     prefix=path.name + ".", suffix=".tmp", delete=False) as stream:
        temporary_path = Path(stream.name)
        try:
            json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temporary_path.unlink(missing_ok=True)
            raise
    os.replace(temporary_path, path)


def _require_text(mapping: Mapping[str, Any], key: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value:
        raise MasterDataError(f"{key} must be a nonempty explicit string")
    return value


def _normalize_descriptor(descriptor: Mapping[str, Any]) -> dict[str, Any]:
    normalized = json.loads(_canonical_json(descriptor))
    for key in ("source_occurrence_id", "table_id"):
        _require_text(normalized, key)
    if "source_row" not in normalized:
        raise MasterDataError("source_row is required")
    artifact = normalized.get("artifact")
    if not isinstance(artifact, dict):
        raise MasterDataError("artifact must identify the exact preserved input")
    if "artifact_id" not in artifact and artifact.get("asset_id"):
        artifact["artifact_id"] = artifact["asset_id"]
    _require_text(artifact, "artifact_id")
    artifact["path"] = str(Path(_require_text(artifact, "path")).expanduser().resolve())
    if artifact.get("sha256") is not None:
        artifact["sha256"] = str(artifact["sha256"]).lower()
        if not _SHA256_PATTERN.fullmatch(artifact["sha256"]):
            raise MasterDataError("artifact.sha256 must be an actual 64-character SHA-256; object_id is not a digest")

    reader = normalized.get("reader")
    if not isinstance(reader, dict) or reader.get("format") not in {"csv", "tsv", "fixed_width", "json_object", "json_array", "jsonl", "xlsx", "parquet"}:
        raise MasterDataError("reader.format must be csv, tsv, fixed_width, json_object, json_array, jsonl, xlsx, or parquet; other reader families remain pending")
    reader.setdefault("batch_rows", 32768)
    reader.setdefault("batch_bytes", 8 * 1024 * 1024)
    for key in ("batch_rows", "batch_bytes"):
        if isinstance(reader[key], bool) or not isinstance(reader[key], int) or reader[key] <= 0:
            raise MasterDataError(f"reader.{key} must be a positive integer")
    if reader["format"] in {"csv", "tsv"}:
        _require_text(reader, "encoding")
        for selector in ("zip_member", "tar_member"):
            if selector in reader:
                _require_text(reader, selector)
        if "zip_member" in reader and "tar_member" in reader:
            raise MasterDataError("Select exactly one archive member convention")
        if reader.get("input_compression") not in {None, "gzip"}:
            raise MasterDataError("Unsupported text input compression")
        if reader.get("header_records") not in (0, 1) or isinstance(reader.get("header_records"), bool):
            raise MasterDataError("reader.header_records must explicitly be 0 or 1; sectioned layouts require their own reader")
        if reader["format"] == "tsv":
            reader.setdefault("delimiter", "\t")
        if not isinstance(reader.get("delimiter"), str) or len(reader["delimiter"]) != 1:
            raise MasterDataError("reader.delimiter must be an explicit single character")
        if type(reader.get("preserve_empty_records", False)) is not bool:
            raise MasterDataError("preserve_empty_records must be boolean")
        reader.setdefault("quotechar", '"')
        reader.setdefault("escapechar", None)
        reader.setdefault("doublequote", True)
        reader.setdefault("skipinitialspace", False)
        reader.setdefault("max_field_characters", 16 * 1024 * 1024)
        reader.setdefault("compression", "zstd")
        if reader["skipinitialspace"]:
            raise MasterDataError("skipinitialspace would discard published field whitespace; use a qualified format adapter")
        if reader["max_field_characters"] <= 0:
            raise MasterDataError("reader.max_field_characters must be positive")
    elif reader["format"] in {"json_object", "json_array", "jsonl"}:
        _require_text(reader, "encoding")
        for selector in ("zip_member", "tar_member"):
            if selector in reader:
                _require_text(reader, selector)
        if "zip_member" in reader and "tar_member" in reader:
            raise MasterDataError("Select exactly one archive member convention")
        if reader.get("input_compression") not in {None, "gzip"} or reader.get("header_records", 0) != 0:
            raise MasterDataError("Invalid JSON object input layout")
        path = reader.get("json_path")
        if path is not None and (reader["format"] == "jsonl" or not isinstance(path, list)
                                 or not path or any(not isinstance(key, str) for key in path)):
            raise MasterDataError("json_path requires a nonempty list of object property names")
        reader["header_records"] = 0
        reader.setdefault("compression", "zstd")
        reader.setdefault("max_field_characters", 16 * 1024 * 1024)
        reader.setdefault("max_document_characters", 16 * 1024 * 1024)
        if type(reader["max_document_characters"]) is not int or reader["max_document_characters"] <= 0:
            raise MasterDataError("JSON object requires a positive document size bound")
    elif reader["format"] == "fixed_width":
        _require_text(reader, "encoding")
        for selector in ("zip_member", "tar_member"):
            if selector in reader:
                _require_text(reader, selector)
        if "zip_member" in reader and "tar_member" in reader:
            raise MasterDataError("Select exactly one archive member convention")
        if reader.get("input_compression") not in {None, "gzip"}:
            raise MasterDataError("Unsupported fixed-width input compression")
        widths = reader.get("character_widths")
        if not isinstance(widths, list) or not widths or any(type(w) is not int or w <= 0 for w in widths):
            raise MasterDataError("Fixed-width layouts require positive decoded character widths")
        if reader.get("header_records", 0) != 0:
            raise MasterDataError("Fixed-width header layouts require a separate adapter")
        reader["header_records"] = 0
        reader.setdefault("compression", "zstd")
        reader.setdefault("max_field_characters", 16 * 1024 * 1024)
    elif reader["format"] == "xlsx":
        _require_text(reader, "sheet")
        reader.setdefault("first_row", 1)
        if type(reader["first_row"]) is not int or reader["first_row"] < 1:
            raise MasterDataError("xlsx first_row must be a positive worksheet coordinate")
        reader.setdefault("compression", "zstd")
    else:
        reader.setdefault("adoption_mode", "reference")
        if reader["adoption_mode"] not in {"reference", "hardlink", "copy"}:
            raise MasterDataError("reader.adoption_mode must be reference, hardlink, or copy")

    fields = normalized.get("fields")
    if not isinstance(fields, list) or not fields:
        raise MasterDataError("fields must explicitly map every native field by its one-based position")
    seen_field_ids: set[str] = set()
    for field in fields:
        if not isinstance(field, dict):
            raise MasterDataError("each field must be a mapping")
        field_id = _require_text(field, "field_id")
        if field_id in seen_field_ids:
            raise MasterDataError(f"duplicate field_id: {field_id}")
        seen_field_ids.add(field_id)
        if not isinstance(field.get("native_name"), str):
            raise MasterDataError("each native_name must be explicitly supplied, including empty/duplicate names")
        if isinstance(field.get("native_position"), bool) or not isinstance(field.get("native_position"), int):
            raise MasterDataError("native_position must be a one-based integer")
        if field.get("census_position_convention") == "zero_based":
            census_position = field.get("census_native_position")
            if not isinstance(census_position, int) or field["native_position"] != census_position + 1:
                raise MasterDataError("Explicit census zero-based positions must be retained and mapped to native_position plus one")
    if reader["format"] == "fixed_width" and len(reader["character_widths"]) != len(fields):
        raise MasterDataError("Fixed-width layout must cover every field")
    fields.sort(key=lambda field: field["native_position"])
    if [field["native_position"] for field in fields] != list(range(1, len(fields) + 1)):
        raise MasterDataError("native_position must cover every input field once, from 1 through the field count")
    native_names = [field["native_name"] for field in fields]
    occupied = set(_RESERVED_COLUMNS)
    for field in fields:
        name = field.get("master_column")
        if name is None:
            name = field["native_name"]
            if not name or native_names.count(name) > 1 or name in occupied:
                name = f"source_column_{field['native_position']:06d}"
                while name in occupied or name in native_names:
                    name += "_native"
        if not isinstance(name, str) or not name or name in occupied:
            raise MasterDataError(f"master_column must be unique and not reserved: {name!r}")
        field["master_column"] = name
        occupied.add(name)

    lineage = normalized.get("lineage")
    if not isinstance(lineage, dict) or lineage.get("level") not in {
            "direct_record_field", "input_tables_and_transformation"}:
        raise MasterDataError("lineage.level must explicitly be direct_record_field or input_tables_and_transformation")
    normalized.setdefault("metadata", {})
    normalized.setdefault("native_table", {"kind": "whole_file", "table_id": normalized["table_id"]})
    normalized.setdefault("master_table_id", "master-table-v1-" + _digest({
        "source_occurrence_id": normalized["source_occurrence_id"], "table_id": normalized["table_id"]})[:32])
    _require_text(normalized, "master_table_id")
    return normalized


def _lineage_gaps(descriptor: Mapping[str, Any]) -> list[str]:
    if descriptor["lineage"]["level"] == "direct_record_field":
        return []
    transformation = descriptor["lineage"].get("transformation", {})
    gaps: list[str] = []
    if not isinstance(transformation, dict):
        return ["transformation record is missing"]
    for key in ("transformation_id", "operation", "grouping_keys", "configuration", "code_commit"):
        if key not in transformation or transformation[key] is None or transformation[key] == "":
            gaps.append(f"transformation.{key} is missing")
    inputs = transformation.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        gaps.append("exact transformation inputs are missing")
    else:
        for index, item in enumerate(inputs):
            exact_artifact = isinstance(item, dict) and bool(item.get("artifact_id")) and bool(
                _SHA256_PATTERN.fullmatch(str(item.get("sha256", ""))))
            exact_manifest = isinstance(item, dict) and bool(item.get("manifest_reference")) and bool(
                _SHA256_PATTERN.fullmatch(str(item.get("manifest_sha256", ""))))
            if not (exact_artifact or exact_manifest):
                gaps.append(f"transformation input {index + 1} lacks an exact artifact hash or immutable manifest reference")
    if transformation.get("evidence_status") == "incomplete":
        gaps.append("retained transformation evidence is explicitly incomplete")
    gaps.extend(str(value) for value in transformation.get("known_gaps", []))
    return gaps


def _connect_registry(root: Path, *, read_only: bool = False) -> sqlite3.Connection:
    path = root / REGISTRY_FILENAME
    if read_only:
        connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    else:
        connection = sqlite3.connect(path, timeout=30)
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS table_builds (
                master_table_id TEXT NOT NULL, build_fingerprint TEXT NOT NULL,
                record_namespace TEXT NOT NULL, descriptor_json TEXT NOT NULL,
                table_manifest TEXT NOT NULL, PRIMARY KEY(master_table_id, build_fingerprint));
            CREATE INDEX IF NOT EXISTS record_namespaces ON table_builds(record_namespace);
            CREATE TABLE IF NOT EXISTS fields (
                master_table_id TEXT NOT NULL, build_fingerprint TEXT NOT NULL,
                field_id TEXT NOT NULL, master_column TEXT NOT NULL, native_position INTEGER NOT NULL,
                metadata_json TEXT NOT NULL, PRIMARY KEY(master_table_id, build_fingerprint, field_id));
            CREATE INDEX IF NOT EXISTS field_names ON fields(master_table_id, build_fingerprint, master_column);
            CREATE TABLE IF NOT EXISTS artifacts (
                artifact_id TEXT NOT NULL, sha256 TEXT NOT NULL, metadata_json TEXT NOT NULL,
                PRIMARY KEY(artifact_id, sha256));
            CREATE TABLE IF NOT EXISTS transformations (
                transformation_id TEXT NOT NULL, build_fingerprint TEXT NOT NULL,
                metadata_json TEXT NOT NULL, PRIMARY KEY(transformation_id, build_fingerprint));
            CREATE TABLE IF NOT EXISTS materializations (
                request_fingerprint TEXT PRIMARY KEY, input_path TEXT NOT NULL,
                stat_json TEXT NOT NULL, table_manifest TEXT NOT NULL);
        """)
        connection.commit()
    connection.row_factory = sqlite3.Row
    return connection


def _input_path_for_file(root: Path, descriptor: Mapping[str, Any]) -> Path:
    if descriptor.get("relative_path"):
        resolved = (root / descriptor["relative_path"]).resolve()
        if not resolved.is_relative_to(root.resolve()):
            raise MasterDataError("committed data path escapes its master root")
        return resolved
    return Path(descriptor["external_path"])


def _files_present(root: Path, manifest: Mapping[str, Any]) -> bool:
    return all((path := _input_path_for_file(root, file)).is_file() and path.stat().st_size == file["size"]
               for file in manifest["data_files"])


def _cached_manifest(root: Path, request_fingerprint: str, input_path: Path,
                     input_stat: Mapping[str, int]) -> dict[str, Any] | None:
    if not (root / REGISTRY_FILENAME).is_file():
        return None
    with contextlib.closing(_connect_registry(root, read_only=True)) as connection:
        record = connection.execute("SELECT * FROM materializations WHERE request_fingerprint=?",
                                    (request_fingerprint,)).fetchone()
    if record is None or record["input_path"] != str(input_path) or json.loads(record["stat_json"]) != input_stat:
        return None
    path = root / record["table_manifest"]
    if not path.is_file():
        return None
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("request_fingerprint") != request_fingerprint or not _files_present(root, manifest):
        return None
    manifest["manifest_path"] = record["table_manifest"]
    return manifest


class _DigestReader(io.RawIOBase):
    def __init__(self, stream: Any):
        super().__init__()
        self.stream = stream
        self.digest = hashlib.sha256()

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Any) -> int:
        count = self.stream.readinto(buffer)
        if count:
            self.digest.update(memoryview(buffer)[:count])
        return count


@contextlib.contextmanager
def _open_text_payload(descriptor, digest_state):
    """Open a whole artifact or an exact archive member without extracting paths."""
    path = Path(descriptor["artifact"]["path"])
    member = descriptor["reader"].get("zip_member")
    tar_member = descriptor["reader"].get("tar_member")
    with path.open("rb") as source:
        if member is None and tar_member is None:
            digest_reader = _DigestReader(source)
            with io.BufferedReader(digest_reader) as raw:
                yield raw
            digest_state.append(digest_reader.digest.hexdigest())
        else:
            digest = _verified_input_digest(descriptor, _stat_identity(path))
            if digest is None:
                hasher = hashlib.sha256()
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    hasher.update(block)
                digest = hasher.hexdigest()
            if tar_member is not None:
                source.seek(0)
                # The index is needed to reject ambiguous duplicate member names.
                with tarfile.open(fileobj=source, mode="r:*") as archive:
                    matches = [item for item in archive if item.name == tar_member]
                    if len(matches) != 1 or not matches[0].isfile():
                        raise MasterDataError(f"TAR member must identify exactly one regular file: {tar_member!r}")
                    with archive.extractfile(matches[0]) as raw:
                        yield raw
            else:
                with zipfile.ZipFile(source) as archive:
                    matches = [item for item in archive.infolist() if item.filename == member]
                    if len(matches) != 1 or matches[0].is_dir():
                        raise MasterDataError(f"ZIP member must identify exactly one file: {member!r}")
                    with archive.open(matches[0]) as raw:
                        yield raw
            digest_state.append(digest)


def _fixed_width_records(text, widths):
    end = sum(widths)
    ordinal = 0
    while line := text.readline(end + 3):
        ordinal += 1
        line = line.removesuffix("\n").removesuffix("\r")
        if len(line) != end:
            raise MasterDataError(f"Fixed-width record {ordinal} has {len(line)} decoded characters; expected {end}")
        start = 0
        values = []
        for width in widths:
            values.append(line[start:start + width])
            start += width
        yield values


def _json_object_records(text, names, limit, *, array=False, path=()):
    """Project exact value lexemes from a bounded root object or array of objects."""
    document = text.read(limit + 1)
    if len(document) > limit:
        raise MasterDataError("JSON document exceeds the configured reader bound")
    def reject_constant(value):
        raise MasterDataError(f"Non-JSON constant: {value}")
    decoder = json.JSONDecoder(parse_int=str, parse_float=str, parse_constant=reject_constant)
    def whitespace(index):
        while index < len(document) and document[index] in " \t\r\n":
            index += 1
        return index
    def consume(index, token):
        index = whitespace(index)
        if not document.startswith(token, index):
            raise MasterDataError(f"Expected JSON token {token!r} at character {index}")
        return whitespace(index + len(token))
    def properties(index):
        index = consume(index, "{")
        values = {}
        if not document.startswith("}", index):
            while True:
                if not document.startswith('"', index):
                    raise MasterDataError("Expected a JSON object property name")
                name, end = decoder.raw_decode(document, index)
                if name in values:
                    raise MasterDataError("Duplicate JSON property requires an occurrence-aware layout")
                start = consume(end, ":")
                _, end = decoder.raw_decode(document, start)
                values[name] = document[start:end]
                index = whitespace(end)
                if document.startswith("}", index):
                    break
                index = consume(index, ",")
        return consume(index, "}"), values
    for key in path:
        end, values = properties(0)
        if end != len(document) or key not in values:
            raise MasterDataError(f"Invalid JSON object or missing path property {key!r}")
        document = values[key]
    def record(index):
        end, values = properties(index)
        if len(names) != len(values) or set(names) != values.keys():
            raise MasterDataError("JSON properties do not match the explicit native field mapping")
        return end, [values[name] for name in names]
    if array:
        index = consume(0, "[")
        if not document.startswith("]", index):
            while True:
                index, values = record(index)
                yield values
                if document.startswith("]", index):
                    break
                index = consume(index, ",")
        index = consume(index, "]")
    else:
        index, values = record(0)
        yield values
    if index != len(document):
        raise MasterDataError("Unexpected material after the JSON root")


def _json_line_records(text, names, limit):
    """Read one bounded JSON object per physical line; reject blank lines."""
    while line := text.readline(limit + 1):
        if len(line) > limit:
            raise MasterDataError("JSON line exceeds the configured reader bound")
        yield from _json_object_records(io.StringIO(line), names, limit)


def _convert_text_table(descriptor: dict[str, Any], staging: Path) -> dict[str, Any]:
    arrow, _, parquet = _arrow()
    reader = descriptor["reader"]
    fields = descriptor["fields"]
    native_names = [field["native_name"] for field in fields]
    schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] + [
        arrow.field(field["master_column"], arrow.large_string(), nullable=reader.get("preserve_empty_records", False),
                    metadata={b"field_id": field["field_id"].encode("utf-8"),
                              b"native_position": str(field["native_position"]).encode("ascii")})
        for field in fields], metadata={b"substancenet_schema": SCHEMA_VERSION.encode("ascii"),
                                       b"locator_convention": _record_locator_convention(reader).encode("ascii")})
    output_path = staging / "data.parquet"
    row_count = 0
    buffered_bytes = 0
    buffered_columns: list[list[Any]] = [[] for _ in range(len(fields) + 1)]

    def flush(writer: Any) -> None:
        nonlocal buffered_bytes
        if not buffered_columns[0]:
            return
        arrays = [arrow.array(values, type=schema.field(index).type)
                  for index, values in enumerate(buffered_columns)]
        writer.write_batch(arrow.RecordBatch.from_arrays(arrays, schema=schema),
                           row_group_size=reader["batch_rows"])
        for values in buffered_columns:
            values.clear()
        buffered_bytes = 0

    previous_field_limit = csv.field_size_limit()
    csv.field_size_limit(reader["max_field_characters"])
    try:
        digest_state = []
        with _open_text_payload(descriptor, digest_state) as raw:
            decoded = gzip.GzipFile(fileobj=raw) if reader.get("input_compression") == "gzip" else raw
            with io.TextIOWrapper(decoded, encoding=reader["encoding"], newline="") as text:
                records = (_json_line_records(text, native_names, reader["max_document_characters"])
                           if reader["format"] == "jsonl" else _fixed_width_records(text, reader["character_widths"])
                           if reader["format"] == "fixed_width" else
                           _json_object_records(text, native_names, reader["max_document_characters"],
                                                array=reader["format"] == "json_array", path=reader.get("json_path", ()))
                           if reader["format"] in {"json_object", "json_array", "jsonl"} else csv.reader(text, delimiter=reader["delimiter"], quotechar=reader["quotechar"],
                                     escapechar=reader["escapechar"], doublequote=reader["doublequote"], strict=True))
                with parquet.ParquetWriter(output_path, schema, compression=reader["compression"],
                                           use_dictionary=True, version="2.6") as writer:
                    try:
                        for ordinal, values in enumerate(records, start=1):
                            if ordinal <= reader["header_records"]:
                                if values != native_names:
                                    raise MasterDataError("CSV header does not match the explicit native field names/positions")
                                continue
                            if not values and reader.get("preserve_empty_records"):
                                values = [None] * len(fields)
                            if len(values) != len(fields):
                                raise MasterDataError(f"Native logical record {ordinal} has {len(values)} fields; expected {len(fields)}. No row was dropped.")
                            buffered_columns[0].append(ordinal)
                            for index, value in enumerate(values, start=1):
                                buffered_columns[index].append(value)
                                buffered_bytes += 4 * len(value) if value is not None else 0
                            row_count += 1
                            if len(buffered_columns[0]) >= reader["batch_rows"] or buffered_bytes >= reader["batch_bytes"]:
                                flush(writer)
                        if reader["header_records"] and records.line_num == 0:
                            raise MasterDataError("Input is empty but the descriptor declares a header record")
                        flush(writer)
                    except csv.Error as error:
                        raise MasterDataError(f"CSV parsing failed near physical line {records.line_num}: {error}. No partial table was committed.") from error
        input_sha256 = digest_state[0]
    finally:
        csv.field_size_limit(previous_field_limit)
    footer = parquet.ParquetFile(output_path)
    if footer.metadata.num_rows != row_count:
        raise MasterDataError("Written Parquet row count differs from the conversion count")
    for field in fields:
        field["physical_column"] = field["master_column"]
        field["arrow_type"] = "large_string"
        field["representation"] = ("exact_decoded_json_value_lexeme" if reader["format"] in {"json_object", "json_array", "jsonl"}
                                   else "decoded_published_lexical_token")
    return {"input_sha256": input_sha256, "row_count": row_count,
            "physical_schema_sha256": hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
            "physical_schema": str(schema), "sha256": _file_digest(output_path),
            "size": output_path.stat().st_size, "filename": output_path.name,
            "disposition": "converted", "portable": True,
            "validation": {"record_count_from_conversion": row_count,
                           "record_count_from_parquet_footer": footer.metadata.num_rows,
                           "field_count": len(fields), "header_matches_descriptor": bool(reader["header_records"]),
                           "unexpected_record_shapes": 0, "null_policy": "no_null_inference"}}


def _adopt_parquet_table(descriptor: dict[str, Any], staging: Path) -> dict[str, Any]:
    _, _, parquet = _arrow()
    source_path = Path(descriptor["artifact"]["path"])
    source = parquet.ParquetFile(source_path)
    schema = source.schema_arrow
    fields = descriptor["fields"]
    if schema.names != [field["native_name"] for field in fields]:
        raise MasterDataError("Existing Parquet columns do not match the explicit native field names/positions")
    first_batch = next(source.iter_batches(batch_size=min(32, descriptor["reader"]["batch_rows"]),
                                          use_threads=False), None)
    source_stat = _stat_identity(source_path)
    input_sha256 = _verified_input_digest(descriptor, source_stat)
    digest_basis = "matching_local_restoration_receipt" if input_sha256 else "computed_during_adoption_read"
    adoption_mode = descriptor["reader"]["adoption_mode"]
    filename = None
    link_identity = {}
    if adoption_mode != "reference":
        destination = staging / "data.parquet"
        if adoption_mode == "hardlink":
            if input_sha256 is None:
                input_sha256 = _file_digest(source_path)
            source_stat_before_link = _stat_identity(source_path)
            try:
                os.link(source_path, destination)
            except OSError as error:
                raise MasterDataError("Hardlink adoption failed. Use explicit reference/copy adoption or a same-volume staging root.") from error
            link_identity = {"source_stat_before_link": source_stat_before_link,
                             "source_stat_after_link": _stat_identity(source_path)}
        else:
            if input_sha256 is not None:
                shutil.copyfile(source_path, destination)
            else:
                digest = hashlib.sha256()
                with source_path.open("rb") as incoming, destination.open("wb") as outgoing:
                    for block in iter(lambda: incoming.read(4 * 1024 * 1024), b""):
                        digest.update(block)
                        outgoing.write(block)
                input_sha256 = digest.hexdigest()
                digest_basis = "computed_during_copy"
        filename = destination.name
    elif input_sha256 is None:
        input_sha256 = _file_digest(source_path)
    for position, field in enumerate(fields):
        field["physical_column"] = field["native_name"]
        field["physical_position"] = position + 1
        field["arrow_type"] = str(schema.field(position).type)
        field["representation"] = "unchanged_native_parquet_value"
    return {"input_sha256": input_sha256, "row_count": source.metadata.num_rows, **link_identity,
            "physical_schema_sha256": hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
            "physical_schema": str(schema), "sha256": input_sha256,
            "size": source_path.stat().st_size, "filename": filename,
            "external_path": str(source_path) if filename is None else None,
            "disposition": "reused_parquet", "portable": filename is not None,
            "validation": {"record_count_from_parquet_footer": source.metadata.num_rows,
                           "field_count": len(fields), "first_bounded_batch_rows": 0 if first_batch is None else first_batch.num_rows,
                           "validation_scope": "exact_bytes_hash_footer_schema_and_one_bounded_batch",
                           "input_digest_basis": digest_basis,
                           "pages_reencoded": False}}


def _convert_workbook(descriptor, staging):
    from substancenet_master_xlsx import worksheet_rows, worksheet_member

    arrow, _, parquet = _arrow()
    artifact, reader, fields = (descriptor[key] for key in ("artifact", "reader", "fields"))
    path = Path(artifact["path"])
    digest = _verified_input_digest(descriptor, _stat_identity(path)) or _file_digest(path)
    member = worksheet_member(path, reader["sheet"])
    cell_type = arrow.struct([arrow.field(key, arrow.large_string()) for key in
                              ("kind", "style", "value", "text", "formula", "formula_attributes")])
    schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] +
                          [arrow.field(field["master_column"], cell_type) for field in fields])
    output = staging / "data.parquet"
    columns = [[] for _ in schema]
    runs = []
    count = size = 0
    with parquet.ParquetWriter(output, schema, compression=reader["compression"]) as writer:
        def flush():
            if columns[0]:
                writer.write_batch(arrow.RecordBatch.from_arrays(columns, schema=schema))
                for column in columns:
                    column.clear()

        for _, ordinal, cells in worksheet_rows(path, reader["sheet"], len(fields), staging,
                                                 first_row=reader["first_row"]):
            if runs and runs[-1][1] + 1 == ordinal:
                runs[-1][1] = ordinal
            else:
                runs.append([ordinal, ordinal])
            columns[0].append(ordinal)
            for column, cell in zip(columns[1:], cells):
                if cell is not None:
                    if cell["formula_attributes"] is not None:
                        cell["formula_attributes"] = _canonical_json(cell["formula_attributes"])
                    size += sum(4 * len(v) for v in cell.values() if v is not None)
                column.append(cell)
            count += 1
            if len(columns[0]) >= reader["batch_rows"] or size >= reader["batch_bytes"]:
                flush()
                size = 0
        flush()
    footer_count = parquet.ParquetFile(output).metadata.num_rows
    if footer_count != count:
        raise MasterDataError("Workbook conversion count differs from footer")
    for field in fields:
        field.update(physical_column=field["master_column"], arrow_type=str(cell_type),
                     representation="ooxml_cell_with_lexical_value_and_formula")
    return dict(input_sha256=digest, row_count=count, sha256=_file_digest(output), size=output.stat().st_size,
                filename=output.name, disposition="converted", portable=True, worksheet_member=member,
                ordinal_runs=runs, physical_schema=str(schema),
                physical_schema_sha256=hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
                validation=dict(record_count_from_conversion=count, record_count_from_parquet_footer=footer_count,
                                field_count=len(fields), null_policy="unrepresented_cell_is_null"))


def _record_locator_convention(reader):
    return {"xlsx": "one_based_worksheet_row_coordinate", "fixed_width": "one_based_original_text_line",
            "json_object": "one_based_root_json_object",
            "json_array": "one_based_root_json_array_element",
            "jsonl": "one_based_original_text_line",
            "parquet": "one_based_original_parquet_record_ordinal"}.get(
                reader["format"], "one_based_logical_source_record_including_header")


def _record_identity(descriptor: Mapping[str, Any]) -> dict[str, Any]:
    reader = descriptor["reader"]
    convention = _record_locator_convention(reader)
    if reader["format"] in {"csv", "tsv"}:
        context = {key: reader[key] for key in ("encoding", "delimiter", "quotechar", "escapechar", "doublequote")}
        for selector in ("zip_member", "tar_member"):
            if selector in reader:
                context[selector] = reader[selector]
        first_ordinal = reader["header_records"] + 1
    elif reader["format"] == "fixed_width":
        context = {key: reader[key] for key in ("encoding", "character_widths", "zip_member", "tar_member") if key in reader}
        first_ordinal = 1
    elif reader["format"] in {"json_object", "json_array", "jsonl"}:
        context = {key: reader[key] for key in ("encoding", "zip_member", "tar_member", "json_path") if key in reader}
        first_ordinal = 1
    elif reader["format"] == "xlsx":
        context = {"sheet": reader["sheet"]}
        first_ordinal = reader["first_row"]
    else:
        context = {}
        first_ordinal = 1
    namespace_definition = {"encoding_version": "snmr-v1", "source_occurrence_id": descriptor["source_occurrence_id"],
                            "artifact_id": descriptor["artifact"]["artifact_id"], "artifact_sha256": descriptor["artifact"]["sha256"],
                            "table_id": descriptor["table_id"], "native_table": descriptor["native_table"],
                            "locator_convention": convention, "reader_locator_context": context}
    if descriptor["lineage"]["level"] == "input_tables_and_transformation":
        namespace_definition["transformation"] = descriptor["lineage"].get("transformation", {})
    return {"encoding": "snmr-v1:<namespace_sha256>:<one_based_native_record_ordinal>",
            "namespace": _digest(namespace_definition), "namespace_definition": namespace_definition,
            "first_native_ordinal": first_ordinal, "locator_convention": convention,
            "stored_ordinal_column": None if reader["format"] == "parquet" else RECORD_ORDINAL_COLUMN}


def _commit_manifest_unlocked(root: Path, manifest: dict[str, Any], input_path: Path,
                              input_stat: Mapping[str, int]) -> None:
    descriptor = manifest["descriptor"]
    fingerprint = manifest["build_fingerprint"]
    master_table_id = manifest["master_table_id"]
    with contextlib.closing(_connect_registry(root)) as connection:
        with connection:
            connection.execute("INSERT OR IGNORE INTO table_builds VALUES(?,?,?,?,?)", (
                master_table_id, fingerprint, manifest["record_identity"]["namespace"],
                _canonical_json(descriptor), manifest["manifest_path"]))
            for field in descriptor["fields"]:
                connection.execute("INSERT OR IGNORE INTO fields VALUES(?,?,?,?,?,?)", (
                    master_table_id, fingerprint, field["field_id"], field["master_column"],
                    field["native_position"], _canonical_json(field)))
            artifact = descriptor["artifact"]
            connection.execute("INSERT OR IGNORE INTO artifacts VALUES(?,?,?)", (
                artifact["artifact_id"], artifact["sha256"], _canonical_json(artifact)))
            transformation = descriptor["lineage"].get("transformation")
            if isinstance(transformation, dict) and transformation.get("transformation_id"):
                connection.execute("INSERT OR IGNORE INTO transformations VALUES(?,?,?)", (
                    transformation["transformation_id"], fingerprint, _canonical_json(transformation)))
            connection.execute("INSERT OR REPLACE INTO materializations VALUES(?,?,?,?)", (
                manifest["request_fingerprint"], str(input_path), _canonical_json(input_stat), manifest["manifest_path"]))

    index_path = root / "MANIFEST.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {
        "schema_version": SCHEMA_VERSION, "registry": REGISTRY_FILENAME, "tables": []}
    if index.get("schema_version") != SCHEMA_VERSION:
        raise MasterDataError("Existing master manifest uses an incompatible schema")
    entries = {entry["master_table_id"]: entry for entry in index["tables"]}
    entries[master_table_id] = {"master_table_id": master_table_id, "table_id": descriptor["table_id"],
                               "artifact_id": descriptor["artifact"]["artifact_id"],
                               "source_row": descriptor["source_row"], "build_fingerprint": fingerprint,
                               "record_namespace": manifest["record_identity"]["namespace"],
                               "row_count": manifest["row_count"], "state": manifest["state"],
                               "disposition": manifest["disposition"], "manifest": manifest["manifest_path"],
                               "manifest_sha256": _file_digest(root / manifest["manifest_path"])}
    index["tables"] = [entries[key] for key in sorted(entries)]
    index["committed_table_count"] = len(entries)
    index["committed_record_count"] = sum(entry["row_count"] for entry in entries.values())
    index["scope"] = "Only listed table builds are committed. This reader core is not full collection coverage or a public release."
    index["registry_scope"] = "Workspace companion includes a private materializations cache. Export only after removing that cache and remapping external paths/access dispositions."
    _write_json(index_path, index)


def _commit_manifest(root: Path, manifest: dict[str, Any], input_path: Path,
                     input_stat: Mapping[str, int]) -> None:
    # The production runtime is Linux. A final-write lock prevents a mistaken
    # concurrent caller from losing another committed table's manifest entry.
    try:
        import fcntl
    except ImportError as error:
        raise MasterDataError("Shared-root commits require the Linux coordinator locking API") from error
    with (root / "_coordinator.lock").open("a+b") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            _commit_manifest_unlocked(root, manifest, input_path, input_stat)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def build_table(descriptor: Mapping[str, Any], output_root: str | Path, *, resume: bool = True) -> dict[str, Any]:
    """Convert/adopt one explicitly described table and append its committed manifest.

    Supplied artifact hashes are checked against the conversion/adoption read.
    Completed input/reader/configuration matches are reused using recorded local
    stat identity, without repeating the source hash. The first necessary read
    supplies a digest when no trustworthy one was retained.
    """
    arrow, _, _ = _arrow()
    normalized = _normalize_descriptor(descriptor)
    input_path = Path(normalized["artifact"]["path"])
    if not input_path.is_file():
        raise MissingPackageError(f"Exact artifact {normalized['artifact']['artifact_id']} is not materialized: {input_path}. Restore its declared package; no live-source fallback is available.")
    root = Path(output_root).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    input_stat = _stat_identity(input_path)
    public_descriptor = json.loads(_canonical_json(normalized))
    public_descriptor["artifact"].pop("path")
    public_descriptor["artifact"].pop("verification", None)
    implementation = {"core_version": CORE_VERSION, "reader_code_sha256": _file_digest(Path(__file__)),
                      "pyarrow_version": arrow.__version__, "python_version": sys.version.split()[0]}
    if normalized["reader"]["format"] == "xlsx":
        implementation["xlsx_code_sha256"] = _file_digest(Path(__file__).with_name("substancenet_master_xlsx.py"))
    request_fingerprint = _digest({"descriptor": public_descriptor, "implementation": implementation})
    if resume:
        cached = _cached_manifest(root, request_fingerprint, input_path, input_stat)
        if cached is not None:
            _commit_manifest(root, cached, input_path, input_stat)
            return dict(cached, resumed=True)

    staging_parent = root / "_staging"
    staging_parent.mkdir(exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="table-", dir=staging_parent))
    try:
        converted = (_adopt_parquet_table(normalized, staging) if normalized["reader"]["format"] == "parquet"
                     else _convert_workbook(normalized, staging) if normalized["reader"]["format"] == "xlsx"
                     else _convert_text_table(normalized, staging))
        current_stat = _stat_identity(input_path)
        if converted.get("source_stat_before_link") is not None:
            if converted["source_stat_before_link"] != input_stat or current_stat != converted["source_stat_after_link"]:
                raise MasterDataError("Input changed during hardlink adoption; no table was committed")
            input_stat = current_stat
        elif current_stat != input_stat:
            raise MasterDataError("Input changed during conversion/adoption; no table was committed")
        expected_sha256 = normalized["artifact"].get("sha256")
        if expected_sha256 and expected_sha256 != converted["input_sha256"]:
            raise MasterDataError("Input SHA-256 does not match the frozen artifact identity; no table was committed")
        normalized["artifact"]["sha256"] = converted["input_sha256"]
        normalized["artifact"]["size"] = input_stat["size"]
        normalized["artifact"].pop("path")
        normalized["artifact"].pop("verification", None)
        normalized["artifact"].setdefault("identity_basis", "sha256_computed_during_master_read")
        fingerprint = _digest({"request_fingerprint": request_fingerprint, "input_sha256": converted["input_sha256"]})
        table_directory = Path("tables") / _digest(normalized["master_table_id"])[:24] / fingerprint
        final_directory = root / table_directory
        manifest_path = str(table_directory / "TABLE.json")
        record_identity = _record_identity(normalized)
        if "ordinal_runs" in converted:
            record_identity.update(ordinal_runs=converted["ordinal_runs"], worksheet_member=converted["worksheet_member"])
        gaps = _lineage_gaps(normalized)
        package_gaps = [key for key in ("package_id", "member_path") if not normalized["artifact"].get(key)]
        data_file = {"sha256": converted["sha256"], "size": converted["size"],
                     "row_count": converted["row_count"], "artifact_id": normalized["artifact"]["artifact_id"]}
        if converted["filename"]:
            data_file["relative_path"] = str(table_directory / converted["filename"])
        else:
            data_file["external_path"] = converted["external_path"]
            data_file["materialization_stat"] = input_stat
        manifest = {"schema_version": SCHEMA_VERSION, "master_table_id": normalized["master_table_id"],
                    "master_build_id": normalized.get("master_build_id", "master-build-v1-" + fingerprint),
                    "request_fingerprint": request_fingerprint, "build_fingerprint": fingerprint,
                    "manifest_path": manifest_path, "descriptor": normalized, "implementation": implementation,
                    "state": "complete_with_limitations" if gaps or package_gaps else "complete",
                    "disposition": converted["disposition"], "row_count": converted["row_count"],
                    "field_count": len(normalized["fields"]), "record_identity": record_identity,
                    "lineage_level": normalized["lineage"]["level"], "lineage_gaps": gaps,
                    "package_mapping_gaps": package_gaps, "portable_data": converted["portable"],
                    "data_files": [data_file], "physical_schema_sha256": converted["physical_schema_sha256"],
                    "physical_schema": converted["physical_schema"], "validation": converted["validation"],
                    "registry": {"file": REGISTRY_FILENAME, "master_table_id": normalized["master_table_id"],
                                 "build_fingerprint": fingerprint},
                    "release_ready": False}
        _write_json(staging / "TABLE.json", manifest)
        final_directory.parent.mkdir(parents=True, exist_ok=True)
        if final_directory.exists():
            existing = json.loads((final_directory / "TABLE.json").read_text(encoding="utf-8"))
            if existing.get("build_fingerprint") != fingerprint or not _files_present(root, existing):
                raise MasterDataError("An incomplete output occupies the immutable build path; repair that specific build before retrying")
            shutil.rmtree(staging)
            if converted.get("source_stat_before_link") is not None:
                # Removing our redundant staging hardlink updates ctime again.
                input_stat = _stat_identity(input_path)
            manifest = existing
        else:
            os.replace(staging, final_directory)
        _commit_manifest(root, manifest, input_path, input_stat)
        return dict(manifest, resumed=False)
    except BaseException:
        if staging.exists():
            shutil.rmtree(staging)
        raise


class MasterInterface:
    """Bounded, read-only local table access; never downloads or chooses policies."""

    def __init__(self, output_root: str | Path):
        self.root = Path(output_root).expanduser().resolve()
        manifest_path = self.root / "MANIFEST.json"
        if not manifest_path.is_file():
            raise MissingPackageError(f"Committed master manifest is missing: {manifest_path}")
        self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if self.manifest.get("schema_version") != SCHEMA_VERSION:
            raise MasterDataError("Unsupported master schema version")
        self._entries = {entry["master_table_id"]: entry for entry in self.manifest["tables"]}
        self._namespace_tables = {entry["record_namespace"]: entry["master_table_id"]
                                  for entry in self.manifest["tables"]}
        self._artifact_tables: dict[str, list[str]] = {}
        for entry in self.manifest["tables"]:
            self._artifact_tables.setdefault(entry["artifact_id"], []).append(entry["master_table_id"])
        self._table_cache: dict[str, dict[str, Any]] = {}

    def list_tables(self) -> list[dict[str, Any]]:
        return [dict(entry) for entry in self._entries.values()]

    def _table(self, table_id: str) -> dict[str, Any]:
        if table_id not in self._entries:
            matches = [key for key, value in self._entries.items() if value["table_id"] == table_id]
            if len(matches) != 1:
                raise MasterDataError(f"Table {table_id!r} is absent or ambiguous; use a source-qualified master_table_id")
            table_id = matches[0]
        if table_id not in self._table_cache:
            entry = self._entries[table_id]
            path = (self.root / entry["manifest"]).resolve()
            if not path.is_relative_to(self.root):
                raise MasterDataError("Table manifest path escapes its master root")
            if not path.is_file():
                raise MissingPackageError(f"Table manifest component is missing: {entry['manifest']}")
            if _file_digest(path) != entry["manifest_sha256"]:
                raise MasterDataError("Table manifest does not match the committed manifest hash")
            table = json.loads(path.read_text(encoding="utf-8"))
            if table["build_fingerprint"] != entry["build_fingerprint"]:
                raise MasterDataError("Committed table/build references disagree")
            self._table_cache[table_id] = table
        return self._table_cache[table_id]

    def describe_table(self, table_id: str) -> dict[str, Any]:
        return json.loads(_canonical_json(self._table(table_id)))

    def list_fields(self, table_id: str) -> list[dict[str, Any]]:
        return self.describe_table(table_id)["descriptor"]["fields"]

    def _field(self, table: Mapping[str, Any], field: str) -> dict[str, Any]:
        fields = table["descriptor"]["fields"]
        matches = [item for item in fields if item["field_id"] == field]
        if not matches:
            matches = [item for item in fields if item["master_column"] == field]
        if not matches:
            matches = [item for item in fields if item["native_name"] == field]
        if len(matches) != 1:
            raise MasterDataError(f"Field {field!r} is absent or ambiguous; select its field_id or master_column")
        return matches[0]

    def describe_measure(self, table_id: str, field: str) -> dict[str, Any]:
        table = self._table(table_id)
        return {"field": dict(self._field(table, field)), "table_metadata": table["descriptor"].get("metadata", {}),
                "interpretation": "Only declared retained evidence is supplied; absent semantics remain unknown."}

    def scan(self, table_id: str, *, columns: Sequence[str] | None = None,
             filters: Mapping[str, Any] | None = None, batch_size: int = 32768,
             include_record_id: bool = True) -> Iterator[Any]:
        """Yield Arrow batches, with optional explicit equality/null filters.

        Filtering happens after native ordinal creation, so projected or filtered
        scans retain exact source identity. Filters do not impute, aggregate or
        infer types. Native Parquet duplicate names are selected by position.
        """
        if batch_size <= 0:
            raise MasterDataError("batch_size must be positive")
        arrow, compute, parquet = _arrow()
        table = self._table(table_id)
        descriptor = table["descriptor"]
        all_fields = descriptor["fields"]
        selected_fields = all_fields if columns is None else [self._field(table, value) for value in columns]
        if len({field["master_column"] for field in selected_fields}) != len(selected_fields):
            raise MasterDataError("Projected columns must be unique")
        resolved_filters = [(self._field(table, name), value) for name, value in (filters or {}).items()]
        adopted = descriptor["reader"]["format"] == "parquet"
        namespace = table["record_identity"]["namespace"]
        next_ordinal = table["record_identity"]["first_native_ordinal"]
        for data_file in table["data_files"]:
            path = _input_path_for_file(self.root, data_file)
            if not path.is_file():
                artifact = descriptor["artifact"]
                raise MissingPackageError(f"Missing artifact {artifact['artifact_id']}; package {artifact.get('package_id', 'unresolved')}, member {artifact.get('member_path', 'unresolved')}. No network fallback is performed.")
            if path.stat().st_size != data_file["size"]:
                raise MasterDataError("Materialized Parquet size changed from its committed identity")
            if data_file.get("materialization_stat") and _stat_identity(path) != data_file["materialization_stat"]:
                raise MasterDataError("Referenced Parquet materialization changed; restore/verify the exact artifact before reading")
            source = parquet.ParquetFile(path)
            needed_names = {field["master_column"] for field in selected_fields}
            needed_names.update(field["master_column"] for field, _ in resolved_filters)
            physical_columns = None if adopted else [RECORD_ORDINAL_COLUMN] + [
                field["master_column"] for field in all_fields if field["master_column"] in needed_names]
            for batch in source.iter_batches(batch_size=batch_size, columns=physical_columns, use_threads=False):
                if adopted:
                    ordinal_values = list(range(next_ordinal, next_ordinal + batch.num_rows))
                    ordinals = arrow.array(ordinal_values, type=arrow.int64())
                else:
                    ordinals = batch.column(batch.schema.get_field_index(RECORD_ORDINAL_COLUMN))
                    ordinal_values = ordinals.to_pylist()
                next_ordinal += batch.num_rows

                def values_for(field: Mapping[str, Any]):
                    return batch.column(field["native_position"] - 1) if adopted else batch.column(
                        batch.schema.get_field_index(field["master_column"]))

                arrays = [values_for(field) for field in selected_fields]
                names = [field["master_column"] for field in selected_fields]
                if include_record_id:
                    arrays = [arrow.array([f"snmr-v1:{namespace}:{ordinal}" for ordinal in ordinal_values]), ordinals] + arrays
                    names = [RECORD_ID_COLUMN, RECORD_ORDINAL_COLUMN] + names
                if not arrays:
                    raise MasterDataError("A scan must select at least one column or include record identity")
                output = arrow.RecordBatch.from_arrays(arrays, names=names)
                mask = None
                for field, value in resolved_filters:
                    values = values_for(field)
                    comparison = compute.is_null(values) if value is None else compute.fill_null(compute.equal(values, value), False)
                    mask = comparison if mask is None else compute.and_(mask, comparison)
                if mask is not None:
                    output = output.filter(mask)
                if output.num_rows:
                    yield output

    def trace(self, record_id: str, field: str) -> dict[str, Any]:
        try:
            prefix, namespace, ordinal_text = record_id.split(":")
            ordinal = int(ordinal_text)
        except (ValueError, AttributeError) as error:
            raise MasterDataError("Invalid master record ID") from error
        if prefix != "snmr-v1" or not _SHA256_PATTERN.fullmatch(namespace) or ordinal <= 0:
            raise MasterDataError("Invalid master record ID")
        master_table_id = self._namespace_tables.get(namespace)
        if master_table_id is None:
            raise MasterDataError("Record namespace is absent from this committed master")
        table = self._table(master_table_id)
        first = table["record_identity"]["first_native_ordinal"]
        runs = table["record_identity"].get("ordinal_runs")
        if runs is None:
            present = first <= ordinal < first + table["row_count"]
        else:
            from bisect import bisect_right
            index = bisect_right(runs, [ordinal, float("inf")]) - 1
            present = index >= 0 and ordinal <= runs[index][1]
        if not present:
            raise MasterDataError("Record ordinal is outside the committed native table")
        descriptor = table["descriptor"]
        field_metadata = dict(self._field(table, field))
        selector = {"convention": table["record_identity"]["locator_convention"],
                    "native_record_ordinal": ordinal, "native_field_position": field_metadata["native_position"],
                    "native_field_name": field_metadata["native_name"], "native_table": descriptor["native_table"],
                    "reader": descriptor["reader"]}
        if runs is not None:
            selector["worksheet_member"] = table["record_identity"]["worksheet_member"]
        if field_metadata.get("native_path") is not None:
            selector["native_field_path"] = field_metadata["native_path"]
        result = {"master_record_id": record_id, "master_table_id": table["master_table_id"],
                  "field": field_metadata, "source_row": descriptor["source_row"],
                  "source_occurrence_id": descriptor["source_occurrence_id"],
                  "lineage_level": table["lineage_level"], "lineage_gaps": table["lineage_gaps"],
                  "artifact": descriptor["artifact"], "native_selector": selector,
                  "package_mapping_gaps": table["package_mapping_gaps"]}
        if table["lineage_level"] == "input_tables_and_transformation":
            result["transformation"] = descriptor["lineage"].get("transformation")
            result["contributing_raw_rows_materialized"] = False
        return result

    def explain_coverage(self, table_id: str | None = None) -> list[dict[str, Any]]:
        tables = [self._table(table_id)] if table_id is not None else [self._table(key) for key in self._entries]
        return [{"master_table_id": table["master_table_id"], "source_row": table["descriptor"]["source_row"],
                 "disposition": table["disposition"], "state": table["state"], "records": table["row_count"],
                 "fields": table["field_count"], "lineage_level": table["lineage_level"],
                 "lineage_gaps": table["lineage_gaps"], "package_mapping_gaps": table["package_mapping_gaps"],
                 "local_data_available": _files_present(self.root, table),
                 "declared_coverage": table["descriptor"].get("metadata", {}).get("coverage", "unknown"),
                 "scope": "This table only; absent collection sources/periods cannot be inferred from this core index."}
                for table in tables]

    def resolve_artifact(self, artifact_id: str) -> list[dict[str, Any]]:
        matches = []
        for table_id in self._artifact_tables.get(artifact_id, []):
            table = self._table(table_id)
            artifact = table["descriptor"]["artifact"]
            if artifact["artifact_id"] == artifact_id:
                matches.append({"artifact": dict(artifact), "master_table_id": table_id,
                                "data_files": table["data_files"], "package_mapping_gaps": table["package_mapping_gaps"],
                                "local_data_available": _files_present(self.root, table)})
        if not matches:
            raise MasterDataError(f"Artifact {artifact_id!r} is absent from the committed tables")
        return matches


def example_descriptor() -> dict[str, Any]:
    """An explicitly synthetic descriptor; replace IDs/fields using retained evidence."""
    return {"source_row": "synthetic-test-only", "source_occurrence_id": "synthetic-occurrence-1",
            "table_id": "synthetic-table-1", "artifact": {"artifact_id": "synthetic-artifact-1",
                "path": "/absolute/path/to/exact-input.csv", "package_id": "synthetic-package-1",
                "member_path": "originals/example.csv", "identity_basis": "source_occurrence_pending_digest"},
            "reader": {"format": "csv", "encoding": "utf-8", "delimiter": ",", "header_records": 1},
            "fields": [{"field_id": "synthetic-field-1", "native_name": "code", "native_position": 1,
                        "census_native_position": 0, "census_position_convention": "zero_based"},
                       {"field_id": "synthetic-field-2", "native_name": "value", "native_position": 2,
                        "census_native_position": 1, "census_position_convention": "zero_based"}],
            "native_table": {"kind": "whole_file"}, "lineage": {"level": "direct_record_field"},
            "metadata": {"evidence_status": "synthetic_example_only", "geographic_vintage": None,
                         "time_semantics": None, "missing_value_definitions": "unknown"}}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build-table", help="Build one evidence-described CSV/TSV table or adopt exact Parquet")
    build.add_argument("--descriptor", required=True, type=Path)
    build.add_argument("--output", required=True, type=Path)
    build.add_argument("--no-resume", action="store_true")
    inspect = commands.add_parser("inspect", help="Describe committed local tables, fields, and coverage")
    inspect.add_argument("--output", required=True, type=Path)
    inspect.add_argument("--table")
    trace = commands.add_parser("trace", help="Resolve a stable record/field to its original or transformation")
    trace.add_argument("--output", required=True, type=Path)
    trace.add_argument("--record", required=True)
    trace.add_argument("--field", required=True)
    commands.add_parser("example-descriptor", help="Print a labeled synthetic descriptor; does not select real data")
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "build-table":
            result = build_table(json.loads(arguments.descriptor.read_text(encoding="utf-8")), arguments.output,
                                 resume=not arguments.no_resume)
        elif arguments.command == "inspect":
            interface = MasterInterface(arguments.output)
            result = interface.describe_table(arguments.table) if arguments.table else interface.explain_coverage()
        elif arguments.command == "trace":
            result = MasterInterface(arguments.output).trace(arguments.record, arguments.field)
        else:
            result = example_descriptor()
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
        return 0
    except (MasterDataError, OSError, json.JSONDecodeError) as error:
        print(f"master-data: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
