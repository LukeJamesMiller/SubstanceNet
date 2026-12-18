#!/usr/bin/env python3
"""Small source-native Parquet writer and read-only provenance interface.

This module implements CSV/TSV tables and exact adoption of existing Parquet.
Other formats, worksheet sections, semantic interpretation, release packaging,
and network restoration belong to their respective adapters/coordinator.

Workers call ``build_table(descriptor, output_root, commit=False)`` and write
independent TABLE/data output and durable ready receipts. One
``MasterCommitCoordinator`` accepts those receipts into SQLite and checkpoints
MANIFEST.json after bounded batches/time and on exit. The default commit=True
keeps the original immediately visible single-table API. Read-only queries see
the last complete MANIFEST checkpoint; SQLite preserves accepted work between
checkpoints. Ready receipts and unlisted staging files are not release entries.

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
cache. A release exporter must omit that cache, _ready/, and READY.json sidecars,
and replace external_path values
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
import ast
import contextlib
import csv
import functools
import gzip
import zipfile
import substancenet_master_asr as asr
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
import time
from typing import Any, Iterator, Mapping, Sequence


CORE_VERSION = "2026-12-14-native-parquet-1"
SCHEMA_VERSION = "substancenet-native-master-v1"
RECORD_ID_COLUMN = "__substancenet_master_record_id"
RECORD_ORDINAL_COLUMN = "__substancenet_native_record_ordinal"
REGISTRY_FILENAME = "provenance.sqlite"
_RESERVED_COLUMNS = {RECORD_ID_COLUMN, RECORD_ORDINAL_COLUMN}
_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
READER_FINGERPRINT_SCHEMA = "substancenet-reader-ast-v1"
READY_RECEIPT_SCHEMA = "substancenet-table-ready-v1"

# Exact production file at upstream 5f7991872a5e1a5dcac90d0e7b03f41edc96aadf.
# The reviewed conversion/identity definitions below were not changed by this
# scheduling/finalization patch. Unknown historic module hashes are not aliases.
_KNOWN_LEGACY_MODULE_SHA256 = "acc5daccf14a4f0f9f291c5af65ebf47c314b83d3093e0ecf3be3a939b7dc312"
_KNOWN_LEGACY_READER_SIGNATURES = {
    "csv": "d990309285be0ad11b3058a016e6560af88924ed82a5b95011f5a74141b01205",
    "tsv": "d990309285be0ad11b3058a016e6560af88924ed82a5b95011f5a74141b01205",
    "fixed_width": "122d5cf7f1dcf97984126cdc54083df6be3e772deaa137ba96ca660fca3543b7",
    "json_object": "2d2fd84e24d9c70328adbdf3f6963af9c5cd62143548a53ed7bd7cc1442a4c3f",
    "json_array": "2d2fd84e24d9c70328adbdf3f6963af9c5cd62143548a53ed7bd7cc1442a4c3f",
    "jsonl": "d228e0bfe0b29f32bad5eb4f95a183502c449764ec43c53eb2c6c37d777e48b2",
    "xlsx": "c3f234a4b409091a61324ab1bc0cf74e8ded3a9e2598232533255ee4c0e5943b",
    "parquet": "c779a486b056d8c64677f4f6ebcc86324f5b284fe44e66b7d7acca0e683bd17c",
}
# Exact reviewed pre-/post-fix AST pairs: the string-array branch only
# accepts input that previously failed; it cannot change any accepted rows.
_JSON_STRING_ARRAY_SIGNATURE_PAIRS = {
    "json_array": ("e775ae90f15c45363dcfcef045dfccd30f3759bb53d311b78c98ae039547f81c",
                   "a17755c9d83b85a7979c5ab684d59f8c14fd0b97adc43985aefe3b5ada069627"),
    "json_object": ("e775ae90f15c45363dcfcef045dfccd30f3759bb53d311b78c98ae039547f81c",
                    "a17755c9d83b85a7979c5ab684d59f8c14fd0b97adc43985aefe3b5ada069627"),
    "jsonl": ("bba59d4e718be4d3233669873ff60376a8f74e528285382acd594d75dff2311b",
              "ae74bc9546b8766368894ac62cb344e3702471fb664c1c57caeb1ed479ff2178"),
}
# Exact reviewed pre/post pairs for typed JSON document paths. Common AST
# definitions are fingerprinted for every format, but only previously rejected
# integer paths have new behavior. Keep existing scheduler keys and reuse the
# prior receipts only when the current AST is the reviewed exact counterpart.
_JSON_INDEX_PATH_SIGNATURE_PAIRS = {
    "csv": ("d98a0cf79c7530c238abbcc85e4907f2fcaaa59955bfa12a5cf91517ceba2c0f",
             "a7cbfafe9e81c8e64f864b26486b9a7a0c163875d27582b7280dacb7d0c2fa85"),
    "tsv": ("d98a0cf79c7530c238abbcc85e4907f2fcaaa59955bfa12a5cf91517ceba2c0f",
             "a7cbfafe9e81c8e64f864b26486b9a7a0c163875d27582b7280dacb7d0c2fa85"),
    "fixed_width": ("4f837ce5cdca9aedde150de465dc44cdae02fdc10f2e4b1224f4291288806b35",
                     "02f715abbd75263e3cd5d2d7a586dba57b100fc2a03cb63477cc0ba64fbce1c1"),
    "json_object": ("95a1bf07ec42068c191019647f1a739ae4324765741398a6b5cf9cbe33647ee6",
                     "e775ae90f15c45363dcfcef045dfccd30f3759bb53d311b78c98ae039547f81c"),
    "json_array": ("95a1bf07ec42068c191019647f1a739ae4324765741398a6b5cf9cbe33647ee6",
                    "e775ae90f15c45363dcfcef045dfccd30f3759bb53d311b78c98ae039547f81c"),
    "jsonl": ("dfa0d975fdd1d48ecea41abc1a05069ad8c5cf4102d32d601661d58f3f4426fa",
               "bba59d4e718be4d3233669873ff60376a8f74e528285382acd594d75dff2311b"),
    "xlsx": ("4dc75dae9558e50b81434bfdf0705b2af3aadddaa2e15b5bf6f03fcc1179dee0",
              "7b741f02317b7cbeb6016c517d433f54b9c0811c47adf483e833c7c2f3351c9a"),
    "parquet": ("8c9be9614425334e45e57a007d6a13b3ba2d6cc930ac7291af65ac5ff891a151",
                 "b1eadc3c0c77af6500bc9b417f606e945757e6416a5ce7f18816d343ba8b7f49"),
}
# Exact reviewed pairs: ASR branches in shared definitions do not change
# any previously accepted reader format. Only these exact ASTs can reuse
# the corresponding pre-ASR keys and receipts.
_ASR_ADDITION_SIGNATURE_PAIRS = {
    "csv": ("7a3a01e1fe38d6bc85d455285cc7e853ff479e420d65b9c30d6a56d234ead8ff",
              "d98a0cf79c7530c238abbcc85e4907f2fcaaa59955bfa12a5cf91517ceba2c0f"),
    "tsv": ("7a3a01e1fe38d6bc85d455285cc7e853ff479e420d65b9c30d6a56d234ead8ff",
              "d98a0cf79c7530c238abbcc85e4907f2fcaaa59955bfa12a5cf91517ceba2c0f"),
    "fixed_width": ("e3aaffd9dc81249d47cc83d122554b7971d31f67cf762ae4276cf6f408218835",
              "4f837ce5cdca9aedde150de465dc44cdae02fdc10f2e4b1224f4291288806b35"),
    "json_object": ("7137a3ea1df4e4bee52770f1747903d6f3c234de34095069e28246ece9f6aa1e",
              "95a1bf07ec42068c191019647f1a739ae4324765741398a6b5cf9cbe33647ee6"),
    "json_array": ("7137a3ea1df4e4bee52770f1747903d6f3c234de34095069e28246ece9f6aa1e",
              "95a1bf07ec42068c191019647f1a739ae4324765741398a6b5cf9cbe33647ee6"),
    "jsonl": ("a42852df324390b9450f52caa0599b40c2f93b33de0c72eaa88833ae7b5dcbfd",
              "dfa0d975fdd1d48ecea41abc1a05069ad8c5cf4102d32d601661d58f3f4426fa"),
    "xlsx": ("048bc98dc457a15551e4b8d22d29c5873712d82c299804ade89cb7a7905fcb7e",
              "4dc75dae9558e50b81434bfdf0705b2af3aadddaa2e15b5bf6f03fcc1179dee0"),
    "parquet": ("4e5fe3fa0cf7f308755dcba5231725721d761abe4437fcec93edd8a9b954ab84",
              "8c9be9614425334e45e57a007d6a13b3ba2d6cc930ac7291af65ac5ff891a151"),
}
# Exact AST counterparts against the integrated CMS POS token-byte reader.
# IRS XLS registration does not change existing reader semantics. Do not
# bypass the CMS baseline or widen acceptance to pre-CMS signatures here.
_IRS_XLS_SIGNATURE_PAIRS = {
    'csv': (
        '2ee82b610c9b029304dfb0542ca60f63cad8958e5a8a2341dd5f3b281728ded5',
        '450f220e4913b37a1e17e99d1adb8756564a4f54e6aa004b3260aa7e5a77a6a3'),
    'tsv': (
        '2ee82b610c9b029304dfb0542ca60f63cad8958e5a8a2341dd5f3b281728ded5',
        '450f220e4913b37a1e17e99d1adb8756564a4f54e6aa004b3260aa7e5a77a6a3'),
    'fixed_width': (
        'ac58144f45e7fc0c5c19e574787cf2f427dc9c6f3df92e12eb07bc108c42bb89',
        '058bdc77000796d9ad51fc10f73b75c7263190d393abc5c49ea1a8f4bc46736d'),
    'fbi_asr': (
        '9dfd1e3c1d9589ab4f45ed31476180b5f14172d178e2351c602f1b195f853f7a',
        'cdb4d0676563cd76fcf1da835a2828a5fa035739355719ea4cb51216b787087c'),
    'json_object': (
        'b12474e2a7443994942972e4f0d7399dcd70e2cc19e2d1d427763600258aa729',
        'fc4a13102ad57886e6a0bf1050a8473ce93cc7698bba5823a8403ff05831c548'),
    'json_array': (
        'b12474e2a7443994942972e4f0d7399dcd70e2cc19e2d1d427763600258aa729',
        'fc4a13102ad57886e6a0bf1050a8473ce93cc7698bba5823a8403ff05831c548'),
    'jsonl': (
        '946202382885d3f1d25cc6df9e6023a5be6a4eaf20acc87c31ad754872100df0',
        'f085c01dca49d905b80a6c8a4cc0d62801f2d5fc1f134b28a5c360fdbd7f08e8'),
    'xlsx': (
        'f72027b7a108fde67b859fcdc3fc8674230246ff25e1e867de8148da4db8a82d',
        'e984ca5831c107aafa7285048f2e68f66845fbd2b3cf13d50728dbe26ec8fa86'),
    'parquet': (
        '9a75ffd6115b61891b920ca1503d3df91dc780df2d790a30ccca7c73ff370380',
        '3858bf40d502fd8ebaa83c85448e8b321ce7b34ee1b4e7df3627f694b5beeb57'),
}

_COMMON_READER_DEFINITIONS = (
    "_canonical_json", "_digest", "_file_digest", "_stat_identity", "_verified_input_digest",
    "_arrow", "_write_json", "_require_text", "_normalize_descriptor", "_lineage_gaps",
    "_record_locator_convention", "_record_identity",
)
_FORMAT_READER_DEFINITIONS = {
    "csv": ("_DigestReader", "_open_text_payload", "_convert_text_table"),
    "tsv": ("_DigestReader", "_open_text_payload", "_convert_text_table"),
    "fixed_width": ("_DigestReader", "_open_text_payload", "_convert_text_table", "_fixed_width_records"),
    "fbi_asr": ("_DigestReader", "_open_text_payload", "_convert_asr_table"),
    "acs_sequence": ("_convert_acs_sequence",),
    "json_object": ("_DigestReader", "_open_text_payload", "_convert_text_table", "_json_object_records"),
    "json_array": ("_DigestReader", "_open_text_payload", "_convert_text_table", "_json_object_records"),
    "jsonl": ("_DigestReader", "_open_text_payload", "_convert_text_table", "_json_object_records", "_json_line_records"),
    "xlsx": ("_convert_workbook", "_write_workbook"),
    "xls": ("_convert_irs_xls",),
    "native_extra": ("_convert_native_extra", "_DigestReader", "_open_text_payload",
                     "_convert_text_table", "_json_line_records", "_json_object_records"),
    "parquet": ("_adopt_parquet_table",),
}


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
    if not isinstance(reader, dict) or reader.get("format") not in {"csv", "tsv", "fixed_width", "fbi_asr", "json_object", "json_array", "jsonl", "xlsx", "xls", "parquet", "acs_sequence", "native_extra"}:
        raise MasterDataError("reader.format must be csv, tsv, fixed_width, fbi_asr, json_object, json_array, jsonl, xlsx, xls, native_extra, acs_sequence, or parquet")
    reader.setdefault("batch_rows", 32768)
    reader.setdefault("batch_bytes", 8 * 1024 * 1024)
    for key in ("batch_rows", "batch_bytes"):
        if isinstance(reader[key], bool) or not isinstance(reader[key], int) or reader[key] <= 0:
            raise MasterDataError(f"reader.{key} must be a positive integer")
    if "preserve_csv_token_bytes" in reader and (
            reader["preserve_csv_token_bytes"] is not True or reader["format"] != "csv"
            or reader.get("encoding") not in ("utf-8", "utf-8-sig")):
        raise MasterDataError("preserve_csv_token_bytes requires a UTF-8 CSV reader")
    if "expected_data_rows" in reader and (reader["format"] != "csv"
            or type(reader["expected_data_rows"]) is not int or reader["expected_data_rows"] < 0):
        raise MasterDataError("expected_data_rows requires a nonnegative CSV record count")
    if "header_trailing_empty_field" in reader and (reader["format"] != "csv"
            or reader.get("header_records") != 1 or reader["header_trailing_empty_field"] is not True
            or not artifact.get("sha256")):
        raise MasterDataError("header_trailing_empty_field requires a digest-bound CSV and one header record")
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
        if (reader.get("section_boundary"), reader["format"]) not in {(None, "csv"), (None, "tsv"), ("cdc_wonder_notes", "tsv"), ("ct_crosswalk_glossary", "csv")}:
            raise MasterDataError("Unsupported text section boundary")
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
        if reader.get("input_compression") not in {None, "gzip"} or reader.get("header_records", 0) != int(reader["format"] == "jsonl" and reader.get("positional_string_arrays") is True):
            raise MasterDataError("Invalid JSON object input layout")
        path = reader.get("json_path")
        if path is not None and (reader["format"] == "jsonl" or not isinstance(path, list)
                                 or not path or any(not isinstance(key, str) and
                                     (type(key) is not int or key < 0) for key in path)):
            raise MasterDataError("json_path requires a nonempty list of property names or zero-based array indices")
        reader.setdefault("header_records", 0)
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
    elif reader["format"] == "fbi_asr":
        member = _require_text(reader, "zip_member")
        kind = _require_text(reader, "record_kind")
        product = asr.member_product(member)
        if (not product or normalized["source_row"] != 46
                or kind not in asr.allowed_kinds(*product[1:])
                or artifact.get("source_path") != asr.SOURCE_PREFIX + product[0]
                or normalized.get("native_table") != {"kind": "archive_member", "name": member + "#" + kind}
                or reader.get("tar_member") is not None or reader.get("input_compression") is not None):
            raise MasterDataError("Invalid exact FBI ASR archive member and record-kind selector")
        reader["encoding"] = "latin-1"
        reader.setdefault("compression", "zstd")
    elif reader["format"] == "acs_sequence":
        from substancenet_master_acs_sequence import validate_descriptor

        try:
            validate_descriptor(normalized)
        except ValueError as error:
            raise MasterDataError(str(error)) from error
        reader.setdefault("compression", "zstd")
    elif reader["format"] == "native_extra":
        from substancenet_master_formats import normalize
        try:
            normalize(normalized)
        except (KeyError, TypeError, ValueError) as error:
            raise MasterDataError(f"Invalid native reader binding: {error}") from error
    elif reader["format"] == "xls":
        from substancenet_master_irs_xls import validate_descriptor

        validate_descriptor(normalized)
    elif reader["format"] == "xlsx":
        _require_text(reader, "sheet")
        if "zip_member" in reader:
            _require_text(reader, "zip_member")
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
    if reader["format"] == "fbi_asr":
        try:
            asr.field_widths(fields, asr.payload_width(product[2], kind))
        except ValueError as error:
            raise MasterDataError(str(error)) from error
    if reader["format"] in {"json_object", "json_array", "jsonl"} and any("native_path" in f for f in fields):
        paths = [f.get("native_path") for f in fields]
        if reader["format"] == "jsonl" or any(not isinstance(path, list) or not path
                or any(not isinstance(key, str) for key in path) for path in paths):
            raise MasterDataError("Nested JSON projection requires a property path for every field")
        if len({tuple(path) for path in paths}) != len(paths):
            raise MasterDataError("Nested JSON projection paths must be unique")

    if [field["native_position"] for field in fields] != list(range(1, len(fields) + 1)):
        raise MasterDataError("native_position must cover every input field once, from 1 through the field count")
    if "string_scalar_array" in reader and (
            reader["string_scalar_array"] is not True or reader["format"] != "json_array"
            or [f["native_name"] for f in fields] != ["$value"]
            or "native_path" in fields[0]):
        raise MasterDataError("String scalar arrays require one $value field")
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


def _normalize_ast(node: Any) -> Any:
    if isinstance(node, ast.AST):
        return {"node": type(node).__name__, "fields": {
            key: _normalize_ast(value) for key, value in ast.iter_fields(node)
            if not (key == "type_params" and not value)}}
    if isinstance(node, list):
        return [_normalize_ast(value) for value in node]
    if isinstance(node, bytes):
        return {"literal_bytes_hex": node.hex()}
    if node is Ellipsis:
        return {"literal": "Ellipsis"}
    return node


@functools.lru_cache(maxsize=1)
def _reader_definitions() -> dict[str, Any]:
    parsed = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    return {node.name: _normalize_ast(node) for node in parsed.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


@functools.lru_cache(maxsize=16)
def _reader_ast_signature(reader_format: str) -> str:
    if reader_format not in _FORMAT_READER_DEFINITIONS:
        raise MasterDataError(f"No declared reader fingerprint for {reader_format!r}")
    definitions = _reader_definitions()
    selected = {name: definitions[name]
                for name in _COMMON_READER_DEFINITIONS + _FORMAT_READER_DEFINITIONS[reader_format]}
    return _digest({"schema": READER_FINGERPRINT_SCHEMA, "definitions": selected, "constants": {
        "CORE_VERSION": CORE_VERSION, "SCHEMA_VERSION": SCHEMA_VERSION,
        "RECORD_ID_COLUMN": RECORD_ID_COLUMN, "RECORD_ORDINAL_COLUMN": RECORD_ORDINAL_COLUMN,
        "_SHA256_PATTERN": _SHA256_PATTERN.pattern, "_RESERVED_COLUMNS": sorted(_RESERVED_COLUMNS)}})


@functools.lru_cache(maxsize=16)
def _small_code_digest(path: str, size: int, mtime_ns: int) -> str:
    return _file_digest(Path(path))


def _code_digest(path: Path) -> str:
    stat = path.stat()
    return _small_code_digest(str(path), stat.st_size, stat.st_mtime_ns)


# Only the new FCC routes use the added dependencies. Retain exact pre-FCC
# receipts for the unchanged native readers under this reviewed transition.
_FCC_NATIVE_EXTRA = {
    "formats_sha256": "627e8c3408e3554b8e320af0dc62103da99ac00db2b73a92b481b0e5fd8190fb",
    "fcc_pages_sha256": "aa0b2799a00573246fa4549bf90a157f33f7acfc4dd9ef68c0285fc9ddb00dc5",
    "fcc_bindings_sha256": "1271690ac6b1c6c9fd094a5dc48945988886ea15a99ad4585228b4f5288a5bc0",
    "fcc_decode_sha256": "763c09b867f5a064e66d889c16a11dd767eead5efb9c31fcbed831d82d0c61dc",
}


def _pre_fcc_implementation(current):
    if any(current.get(k) != v for k, v in _FCC_NATIVE_EXTRA.items()):
        return current
    previous = {k: v for k, v in current.items() if k not in _FCC_NATIVE_EXTRA}
    previous["formats_sha256"] = "db021ea942885a89d46493f78ced365577f8ae4b44d629e098922fdf78956ced"
    return previous


def _reader_implementation(reader_format: str) -> dict[str, Any]:
    arrow, _, _ = _arrow()
    implementation = {"core_version": CORE_VERSION, "reader_fingerprint_schema": READER_FINGERPRINT_SCHEMA,
                      "reader_code_sha256": _reader_ast_signature(reader_format),
                      "pyarrow_version": arrow.__version__, "python_version": sys.version.split()[0]}
    if reader_format == "xlsx":
        implementation["xlsx_code_sha256"] = _code_digest(Path(__file__).with_name("substancenet_master_xlsx.py"))
    if reader_format == "fbi_asr":
        implementation["asr_code_sha256"] = _code_digest(Path(asr.__file__))
    if reader_format == "acs_sequence":
        implementation["acs_sequence_code_sha256"] = _code_digest(Path(__file__).with_name("substancenet_master_acs_sequence.py"))
    if reader_format == "native_extra":
        from importlib import metadata
        for module in ("fcc_pages", "fcc_bindings", "fcc_decode"):
            implementation[module + "_sha256"] = _code_digest(Path(__file__).with_name(
                "substancenet_master_" + module + ".py"))
        for name in ("formats", "native_json", "native_text", "native_layers", "irs_xls", "acs_partitions", "partitions"):
            implementation[name + "_sha256"] = _code_digest(Path(__file__).with_name(
                "substancenet_master_" + name + ".py"))
        try:
            implementation["xlrd_version"] = metadata.version("xlrd")
        except metadata.PackageNotFoundError:
            implementation["xlrd_version"] = "absent"
    if reader_format == "xls":
        from substancenet_master_irs_xls import decoder

        implementation["xls_code_sha256"] = _code_digest(Path(__file__).with_name("substancenet_master_irs_xls.py"))
        implementation["xlrd_version"] = decoder().__version__
    return implementation


def _compatible_implementations(reader_format: str) -> list[dict[str, Any]]:
    current = _reader_implementation(reader_format)
    candidates = [current]
    if reader_format == "native_extra":
        previous_fcc = _pre_fcc_implementation(current)
        if previous_fcc != current:
            candidates.append(previous_fcc)
    signature = current["reader_code_sha256"]
    for predecessor in (_pre_formats_signature, _pre_irs_xls_signature, _pre_asr_signature, _pre_index_path_signature):
        prior = predecessor(reader_format, signature)
        if prior != signature:
            candidates.append(dict(current, reader_code_sha256=prior))
        signature = prior
    pair = _JSON_STRING_ARRAY_SIGNATURE_PAIRS.get(reader_format)
    if pair and signature == pair[0]:
        candidates.append(dict(current, reader_code_sha256=pair[1]))
    if signature == _KNOWN_LEGACY_READER_SIGNATURES.get(reader_format):
        # A running pre-patch process hashed __file__ for every table, even after
        # the publisher replaced that file. Accept its old-shaped receipt with
        # our exact current file hash only while the reviewed readers are intact.
        for code_hash in (_KNOWN_LEGACY_MODULE_SHA256, _code_digest(Path(__file__))):
            legacy = {key: value for key, value in current.items() if key != "reader_fingerprint_schema"}
            legacy["reader_code_sha256"] = code_hash
            candidates.append(legacy)
    return candidates


# Only the new reader branch changed. Pin both ends of the reviewed transition.
_FORMAT_SIGNATURE_PAIRS = {'acs_sequence': ('e88c85d2b01d9a3c5760a9b8f41aaf94c687360cb6af8a4754301b36e2795ea8',
                  'd4febb742f3518309d689bf55bded4eb449625e71f722347211e9f052f3d0116'),
 'csv': ('940b264f51a9973890d4a5c57cc9bbee98cd33bbc0c2cc24b60d230cfcf7107f',
         '0221af9477fe6aa7ffcf0d5a86c10c891cc8cbbc715644c4edddec7f9098baba'),
 'fbi_asr': ('9c32fb6a6ae60ee47efbc0cdc90bc11dbd0a11643a265783430333ab7789dd06',
             'a36e9b6f01367751214a9b947e982cf91f1089d1873dab49d5bf4037e3a2a4ae'),
 'fixed_width': ('1046f314f5f9df25a78c9c7d8ef090012762a021321a1c27cdfa7b9678ce533a',
                 'b3b926414de16fd9e855582f5691e75f85de5019624fe7019b389ed8312dcc68'),
 'json_array': ('322408259af1ab8122c9e9d77193527c4f0ea44b912f84bae9f3ae43fc2ff3f5',
                '056d61fa1b73edbb069d93277b1847de4b4f6f32771365b2b35d88a73d621565'),
 'json_object': ('322408259af1ab8122c9e9d77193527c4f0ea44b912f84bae9f3ae43fc2ff3f5',
                 '056d61fa1b73edbb069d93277b1847de4b4f6f32771365b2b35d88a73d621565'),
 'jsonl': ('72530dacf63fd77426db6aa1d08c62b6126afacc51ffcf8ac0a2635ac513b543',
           '178119917286731a77a52d4ed29ca551830a2ada5ca9d3485901f0d4cae9e7d4'),
 'parquet': ('fb5368a9a88ebad8c11dedf17be3ef244748886d821e3ea9cb1ab67b6d638b6e',
             '34613964d9365470342cbd5baf9cae7823937e7bf6b50ce5f41de35c22ab4d26'),
 'tsv': ('940b264f51a9973890d4a5c57cc9bbee98cd33bbc0c2cc24b60d230cfcf7107f',
         '0221af9477fe6aa7ffcf0d5a86c10c891cc8cbbc715644c4edddec7f9098baba'),
 'xls': ('534cd865468c443bb82fab991262ccfe9decc0583016fe7a51e0d2a30a38f0cb',
         'd348d298f0feee3cadade84a6974e45cbd35955e281910db993889d50c1c7f8b'),
 'xlsx': ('2e65b39ae69440459e9287e59f23f65a14b4142d457b7533139d8c187c44934f',
          'd228e457e0382b083d915120cdfe2116b76955ebd2441c7cbe4d87724dca7252')}


def _pre_formats_signature(reader_format, signature):
    pair = _FORMAT_SIGNATURE_PAIRS.get(reader_format)
    return pair[1] if pair and pair[0] == signature else signature


def _pre_irs_xls_signature(reader_format, signature):
    pair = _IRS_XLS_SIGNATURE_PAIRS.get(reader_format)
    return pair[1] if pair and signature == pair[0] else signature


def _pre_asr_signature(reader_format, signature):
    pair = _ASR_ADDITION_SIGNATURE_PAIRS.get(reader_format)
    return pair[1] if pair and signature == pair[0] else signature


def _pre_index_path_signature(reader_format, signature):
    pair = _JSON_INDEX_PATH_SIGNATURE_PAIRS.get(reader_format)
    return pair[1] if pair and signature == pair[0] else signature


def reader_compatibility_key(reader_format: str) -> str:
    """Stable per-format reader/dependency marker for the coordinator job journal."""
    implementation = _reader_implementation(reader_format)
    if reader_format == "native_extra":
        implementation = _pre_fcc_implementation(implementation)
    implementation["reader_code_sha256"] = _pre_index_path_signature(
        reader_format, _pre_asr_signature(reader_format,
            _pre_irs_xls_signature(reader_format,
                _pre_formats_signature(reader_format, implementation["reader_code_sha256"]))))
    return _digest(implementation)


def implementation_compatible(manifest_or_implementation: Mapping[str, Any], *,
                              reader_format: str | None = None) -> bool:
    """Check exact current/explicitly reviewed legacy code and dependency identity.

    This reads small code metadata only. Unknown hashes and changed reader or
    dependency signatures are not treated as compatible. It does not invalidate
    a retained output or initiate a rebuild; the scheduler records that decision.
    """
    implementation = manifest_or_implementation.get("implementation", manifest_or_implementation)
    if reader_format is None:
        reader_format = manifest_or_implementation.get("descriptor", {}).get("reader", {}).get("format")
    if reader_format not in _FORMAT_READER_DEFINITIONS or not isinstance(implementation, Mapping):
        return False
    return any(dict(implementation) == candidate for candidate in _compatible_implementations(reader_format))


def _request_candidates(public_descriptor: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {_digest({"descriptor": public_descriptor, "implementation": implementation}): implementation
            for implementation in _compatible_implementations(public_descriptor["reader"]["format"])}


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
            CREATE TABLE IF NOT EXISTS active_table_builds (
                master_table_id TEXT PRIMARY KEY, build_fingerprint TEXT NOT NULL,
                entry_json TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS coordinator_state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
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


def _within_root(root: Path, value: str | Path) -> Path:
    path = Path(value)
    path = (path if path.is_absolute() else root / path).resolve()
    if not path.is_relative_to(root):
        raise MasterDataError("Master metadata path escapes its output root")
    return path


def _read_json_digest(path: Path) -> tuple[dict[str, Any], str]:
    encoded = path.read_bytes()
    return json.loads(encoded), hashlib.sha256(encoded).hexdigest()


def _validate_manifest_metadata(manifest: Mapping[str, Any]) -> None:
    if manifest.get("schema_version") != SCHEMA_VERSION or manifest.get("state") not in {"complete", "complete_with_limitations"}:
        raise MasterDataError("Table output is not a complete compatible manifest")
    descriptor = manifest["descriptor"]
    if descriptor["master_table_id"] != manifest["master_table_id"]:
        raise MasterDataError("Table and descriptor identities disagree")
    digest = descriptor["artifact"]["sha256"]
    if not _SHA256_PATTERN.fullmatch(digest):
        raise MasterDataError("Table artifact lacks a recorded SHA-256")
    expected = _digest({"request_fingerprint": manifest["request_fingerprint"], "input_sha256": digest})
    if expected != manifest["build_fingerprint"]:
        raise MasterDataError("Table build fingerprint does not match its recorded request/input")
    if _record_identity(descriptor)["namespace"] != manifest["record_identity"]["namespace"]:
        raise MasterDataError("Table record identity does not match its native occurrence/locator")
    if type(manifest.get("row_count")) is not int or manifest["row_count"] < 0:
        raise MasterDataError("Table record count is invalid")
    if manifest["field_count"] != len(descriptor["fields"]):
        raise MasterDataError("Table field count disagrees with its explicit field map")
    files = manifest.get("data_files")
    if not isinstance(files, list) or not files or sum(item["row_count"] for item in files) != manifest["row_count"]:
        raise MasterDataError("Table data-file counts do not reconcile")
    for item in files:
        if type(item.get("size")) is not int or item["size"] < 0 or not _SHA256_PATTERN.fullmatch(str(item.get("sha256", ""))):
            raise MasterDataError("Table data-file size/hash metadata is invalid")


def _matches_request(manifest: Mapping[str, Any], candidates: Mapping[str, Mapping[str, Any]],
                     master_table_id: str, frozen_sha256: str | None) -> bool:
    _validate_manifest_metadata(manifest)
    request = manifest["request_fingerprint"]
    return (manifest["master_table_id"] == master_table_id and request in candidates
            and manifest["implementation"] == candidates[request]
            and (frozen_sha256 is None or manifest["descriptor"]["artifact"]["sha256"] == frozen_sha256))


def _cached_manifest(root: Path, candidates: Mapping[str, Mapping[str, Any]], input_path: Path,
                     input_stat: Mapping[str, int], master_table_id: str,
                     frozen_sha256: str | None) -> dict[str, Any] | None:
    if not (root / REGISTRY_FILENAME).is_file():
        return None
    with contextlib.closing(_connect_registry(root, read_only=True)) as connection:
        placeholders = ",".join("?" for _ in candidates)
        records = connection.execute(f"SELECT * FROM materializations WHERE request_fingerprint IN ({placeholders})",
                                     tuple(candidates)).fetchall()
    for record in records:
        if record["input_path"] != str(input_path) or json.loads(record["stat_json"]) != input_stat:
            continue
        path = _within_root(root, record["table_manifest"])
        if not path.is_file():
            continue
        manifest, _ = _read_json_digest(path)
        if (_matches_request(manifest, candidates, master_table_id, frozen_sha256)
                and manifest["manifest_path"] == str(path.relative_to(root)) and _files_present(root, manifest)):
            return manifest
    return None


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _data_path_at(root: Path, manifest: Mapping[str, Any], data_file: Mapping[str, Any],
                  staging: Path | None = None) -> Path:
    path = _input_path_for_file(root, data_file)
    if staging is not None and data_file.get("relative_path"):
        final_directory = _within_root(root, manifest["manifest_path"]).parent
        if not path.is_relative_to(final_directory):
            raise MasterDataError("A staged table points at another table's data")
        return staging / path.relative_to(final_directory)
    return path


def _ready_payload(root: Path, manifest: Mapping[str, Any], input_path: Path,
                   input_stat: Mapping[str, int], request_fingerprints: Sequence[str], *,
                   staging: Path | None = None) -> dict[str, Any]:
    manifest_file = (staging / "TABLE.json") if staging is not None else _within_root(root, manifest["manifest_path"])
    _, manifest_sha256 = _read_json_digest(manifest_file)
    files = []
    for item in manifest["data_files"]:
        path = _data_path_at(root, manifest, item, staging)
        stat = _stat_identity(path)
        if stat["size"] != item["size"]:
            raise MasterDataError("Ready table size differs from its completed output metadata")
        files.append({"relative_path": item.get("relative_path"), "external_path": item.get("external_path"),
                      "sha256": item["sha256"], "size": item["size"], "stat_identity": stat})
    return {"receipt_schema_version": READY_RECEIPT_SCHEMA, "state": "output_written",
            "master_table_id": manifest["master_table_id"], "table_id": manifest["descriptor"]["table_id"],
            "build_fingerprint": manifest["build_fingerprint"], "manifest_path": manifest["manifest_path"],
            "manifest_sha256": manifest_sha256, "input_path": str(input_path), "input_stat": dict(input_stat),
            "request_fingerprints": list(dict.fromkeys(request_fingerprints)), "data_files": files,
            "reader_compatibility_key": reader_compatibility_key(manifest["descriptor"]["reader"]["format"]),
            "scope": "Private worker completion receipt; exclude from a public release."}


def _write_ready(root: Path, manifest: Mapping[str, Any], input_path: Path, input_stat: Mapping[str, int],
                 request_fingerprints: Sequence[str], *, staging: Path | None = None) -> str:
    final_ready = _within_root(root, manifest["manifest_path"]).with_name("READY.json")
    actual_ready = staging / "READY.json" if staging is not None else final_ready
    payload = _ready_payload(root, manifest, input_path, input_stat, request_fingerprints, staging=staging)
    if staging is not None:
        for item in manifest["data_files"]:
            if item.get("relative_path"):
                descriptor = os.open(_data_path_at(root, manifest, item, staging), os.O_RDONLY)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
    ready_pointer = root / "_ready" / f"{request_fingerprints[0]}.json"
    _write_json(ready_pointer, {"pointer_schema_version": "substancenet-ready-pointer-v1",
                "ready_receipt": str(final_ready.relative_to(root)),
                "staging_receipt": str(actual_ready.relative_to(root)) if staging is not None else None})
    _fsync_directory(ready_pointer.parent)
    _write_json(actual_ready, payload)
    _fsync_directory(actual_ready.parent)
    return str(ready_pointer.relative_to(root))


def _read_ready(root: Path, ready_path: Path, *, staging: Path | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    receipt = json.loads(ready_path.read_text(encoding="utf-8"))
    if receipt.get("receipt_schema_version") != READY_RECEIPT_SCHEMA:
        raise MasterDataError("Unsupported worker-ready receipt")
    manifest_path = staging / "TABLE.json" if staging is not None else _within_root(root, receipt["manifest_path"])
    manifest, manifest_sha256 = _read_json_digest(manifest_path)
    _validate_manifest_metadata(manifest)
    if (receipt["manifest_sha256"] != manifest_sha256 or receipt["master_table_id"] != manifest["master_table_id"]
            or receipt["build_fingerprint"] != manifest["build_fingerprint"]
            or receipt["manifest_path"] != manifest["manifest_path"]):
        raise MasterDataError("Worker-ready receipt does not match its immutable table manifest")
    if not implementation_compatible(manifest):
        raise MasterDataError("Ready output has an unrecognized or changed reader/dependency fingerprint; preserve it for a scoped compatibility decision")
    if len(receipt["data_files"]) != len(manifest["data_files"]):
        raise MasterDataError("Worker-ready file list does not match its table manifest")
    for recorded, item in zip(receipt["data_files"], manifest["data_files"]):
        if any(recorded.get(key) != item.get(key) for key in ("relative_path", "external_path", "sha256", "size")):
            raise MasterDataError("Worker-ready file identity disagrees with its table manifest")
        if _stat_identity(_data_path_at(root, manifest, item, staging)) != recorded["stat_identity"]:
            raise MasterDataError("Ready output file metadata changed; verify this specific output before finalization")
    return receipt, manifest


def _load_ready(root: Path, value: str | Path | Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any], str] | None:
    if isinstance(value, Mapping):
        value = value["ready_receipt"]
    pointer_path = _within_root(root, value)
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    if pointer.get("receipt_schema_version") == READY_RECEIPT_SCHEMA:
        receipt, manifest = _read_ready(root, pointer_path)
        return receipt, manifest, str(pointer_path.relative_to(root))
    if pointer.get("pointer_schema_version") != "substancenet-ready-pointer-v1":
        raise MasterDataError("Expected a worker-ready pointer or receipt")
    ready_path = _within_root(root, pointer["ready_receipt"])
    if not ready_path.exists():
        staged_value = pointer.get("staging_receipt")
        staged_ready = _within_root(root, staged_value) if staged_value else None
        if staged_ready is None or not staged_ready.is_file():
            return None
        staging = staged_ready.parent
        if not staging.is_relative_to(root / "_staging"):
            raise MasterDataError("Ready staging pointer does not refer to worker staging")
        _, staged_manifest = _read_ready(root, staged_ready, staging=staging)
        final_directory = _within_root(root, staged_manifest["manifest_path"]).parent
        if ready_path.parent != final_directory:
            raise MasterDataError("Ready promotion destination does not match the table identity")
        final_directory.parent.mkdir(parents=True, exist_ok=True)
        if not final_directory.exists():
            os.replace(staging, final_directory)
            _fsync_directory(final_directory.parent)
        elif not ready_path.is_file():
            raise MasterDataError("A pre-existing table lacks its ready receipt; resume that table before finalization")
    receipt, manifest = _read_ready(root, ready_path)
    return receipt, manifest, str(pointer_path.relative_to(root))


def _find_reusable_output(root: Path, normalized: Mapping[str, Any], candidates: Mapping[str, Mapping[str, Any]],
                          input_path: Path, input_stat: Mapping[str, int]) -> dict[str, Any] | None:
    frozen_sha256 = normalized["artifact"].get("sha256") or _verified_input_digest(normalized, input_stat)
    master_table_id = normalized["master_table_id"]
    for request in candidates:
        pointer = root / "_ready" / f"{request}.json"
        if pointer.is_file():
            loaded = _load_ready(root, pointer)
            if loaded is not None:
                receipt, manifest, _ = loaded
                unchanged_input = receipt["input_path"] == str(input_path) and receipt["input_stat"] == input_stat
                if ((unchanged_input or frozen_sha256 is not None)
                        and _matches_request(manifest, candidates, master_table_id, frozen_sha256)):
                    return manifest
    cached = _cached_manifest(root, candidates, input_path, input_stat, master_table_id, frozen_sha256)
    if cached is not None:
        return cached
    table_directory = root / "tables" / _digest(master_table_id)[:24]
    if not table_directory.is_dir():
        return None
    if frozen_sha256 is not None:
        # Legacy output may have been promoted just before its registry write.
        # Exact frozen input/config/code identities locate that TABLE directly.
        directories = [table_directory / _digest({"request_fingerprint": request, "input_sha256": frozen_sha256})
                       for request in candidates]
    else:
        # A new ready receipt has the local input stamp even when its original
        # descriptor lacked a digest. Inspect only versions of this one table.
        directories = list(table_directory.iterdir())
    for directory in directories:
        path = directory / "TABLE.json"
        if not path.is_file():
            continue
        if frozen_sha256 is None:
            ready = directory / "READY.json"
            if not ready.is_file():
                continue
            receipt, manifest = _read_ready(root, ready)
            if receipt["input_path"] != str(input_path) or receipt["input_stat"] != input_stat:
                continue
        else:
            manifest, _ = _read_json_digest(path)
        if (_matches_request(manifest, candidates, master_table_id, frozen_sha256)
                and manifest["manifest_path"] == str(path.relative_to(root)) and _files_present(root, manifest)):
            return manifest
    return None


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


def _json_object_records(text, names, limit, *, array=False, path=(), field_paths=None, string_scalar_array=False):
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
        if type(key) is int:
            index = consume(0, "[")
            position, selected = 0, None
            if not document.startswith("]", index):
                while True:
                    _, end = decoder.raw_decode(document, index)
                    if position == key:
                        selected = document[index:end]
                    index = whitespace(end)
                    if document.startswith("]", index):
                        break
                    index = consume(index, ",")
                    position += 1
            if consume(index, "]") != len(document):
                raise MasterDataError("Unexpected material after the JSON path array")
            if selected is None:
                raise MasterDataError(f"JSON path array index out of range: {key}")
            document = selected
        else:
            end, values = properties(0)
            if end != len(document) or key not in values:
                raise MasterDataError(f"Invalid JSON object or missing path property {key!r}")
            document = values[key]
    def parse_nested(lexeme):
        nonlocal document
        parent = document
        try:
            document = lexeme
            return properties(0)[1]
        finally:
            document = parent
    def record(index):
        if string_scalar_array:
            if not document.startswith('"', index):
                raise MasterDataError("Expected a JSON string array element")
            _, end = decoder.raw_decode(document, index)
            return whitespace(end), [document[index:end]]
        end, values = properties(index)
        if field_paths is not None:
            # Missing properties become Arrow null; explicit null retains its lexeme.
            objects = {(): values}
            def lookup(keys):
                prefix = ()
                for key in keys[:-1]:
                    child = prefix + (key,)
                    if child not in objects:
                        lexeme = objects[prefix].get(key)
                        objects[child] = {} if lexeme in (None, "null") else parse_nested(lexeme)
                    prefix = child
                return objects[prefix].get(keys[-1])
            return end, [lookup(keys) for keys in field_paths]
        if len(names) != len(values) or set(names) != values.keys():
            raise MasterDataError("JSON properties do not match the explicit native field mapping")
        return end, [values[name] for name in names]
    if array:
        index = consume(0, "[")
        # The frozen census wraps scalar array elements as a single $value
        # field. A string array keeps one record per element in source order;
        # use the original JSON lexeme rather than decoding and re-encoding it.
        string_values = (names == ["$value"] and field_paths is None
                         and document.startswith('"', index))
        if not document.startswith("]", index):
            while True:
                if string_values:
                    if not document.startswith('"', index):
                        raise MasterDataError("Expected a string in the JSON $value array")
                    _, end = decoder.raw_decode(document, index)
                    values = [document[index:end]]
                    index = whitespace(end)
                else:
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


def _json_line_records(text, names, limit, positional=False):
    """Read one bounded JSON object per physical line; reject blank lines."""
    while line := text.readline(limit + 1):
        if len(line) > limit:
            raise MasterDataError("JSON line exceeds the configured reader bound")
        if positional:
            values = json.loads(line)
            if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
                raise MasterDataError("Expected a JSON array of strings")
            yield values
        else:
            yield from _json_object_records(io.StringIO(line), names, limit)


def _convert_text_table(descriptor: dict[str, Any], staging: Path) -> dict[str, Any]:
    arrow, _, parquet = _arrow()
    reader = descriptor["reader"]
    fields = descriptor["fields"]
    native_names = [field["native_name"] for field in fields]
    header_names = native_names + [""] if reader.get("header_trailing_empty_field") else native_names
    binary_tokens = reader.get("preserve_csv_token_bytes", False)
    token_type = arrow.large_binary() if binary_tokens else arrow.large_string()
    schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] + [
        arrow.field(field["master_column"], token_type, nullable=reader.get("preserve_empty_records", False) or "native_path" in field,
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
            with io.TextIOWrapper(decoded, encoding=reader["encoding"],
                                  errors="surrogateescape" if binary_tokens else "strict", newline="") as text:
                records = (_json_line_records(text, native_names, reader["max_document_characters"], reader.get("positional_string_arrays"))
                           if reader["format"] == "jsonl" else _fixed_width_records(text, reader["character_widths"])
                           if reader["format"] == "fixed_width" else
                           _json_object_records(text, native_names, reader["max_document_characters"],
                                                array=reader["format"] == "json_array", path=reader.get("json_path", ()),
                                                string_scalar_array=reader.get("string_scalar_array", False),
                                                field_paths=[f["native_path"] for f in fields]
                                                if "native_path" in fields[0] else None)
                           if reader["format"] in {"json_object", "json_array", "jsonl"} else csv.reader(text, delimiter=reader["delimiter"], quotechar=reader["quotechar"],
                                     escapechar=reader["escapechar"], doublequote=reader["doublequote"], strict=True))
                with parquet.ParquetWriter(output_path, schema, compression=reader["compression"],
                                           use_dictionary=True, version="2.6") as writer:
                    try:
                        notes_ordinal = None
                        ordinal = 0
                        for ordinal, values in enumerate(records, start=1):
                            if ordinal <= reader["header_records"]:
                                if values != header_names:
                                    raise MasterDataError("Input header does not match the explicit native field names/positions")
                                continue
                            if (reader.get("section_boundary"), tuple(values)) in {
                                ("cdc_wonder_notes", ("---",)), ("ct_crosswalk_glossary", ("GLOSSARY",))
                            }:
                                notes_ordinal = ordinal
                                # Retain notes in the exact original; consume all bytes for its digest.
                                while text.read(65536):
                                    pass
                                break
                            if not values and reader.get("preserve_empty_records"):
                                values = [None] * len(fields)
                            if len(values) != len(fields):
                                raise MasterDataError(f"Native logical record {ordinal} has {len(values)} fields; expected {len(fields)}. No row was dropped.")
                            buffered_columns[0].append(ordinal)
                            for index, value in enumerate(values, start=1):
                                if binary_tokens and value is not None:
                                    value = value.encode("utf-8", errors="surrogateescape")
                                buffered_columns[index].append(value)
                                buffered_bytes += 4 * len(value) if value is not None else 0
                            row_count += 1
                            if len(buffered_columns[0]) >= reader["batch_rows"] or buffered_bytes >= reader["batch_bytes"]:
                                flush(writer)
                        if reader["header_records"] and ordinal == 0:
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
        field["arrow_type"] = str(token_type)
        field["representation"] = ("native_csv_token_bytes" if binary_tokens else
                                   "exact_decoded_json_value_lexeme" if not reader.get("positional_string_arrays") and reader["format"] in {"json_object", "json_array", "jsonl"}
                                   else "decoded_published_lexical_token")
    return {"input_sha256": input_sha256, "row_count": row_count,
            "physical_schema_sha256": hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
            "physical_schema": str(schema), "sha256": _file_digest(output_path),
            "size": output_path.stat().st_size, "filename": output_path.name,
            "disposition": "converted", "portable": True,
            "validation": {"record_count_from_conversion": row_count,
                           "record_count_from_parquet_footer": footer.metadata.num_rows,
                           "field_count": len(fields), "header_matches_descriptor": bool(reader["header_records"]),
                           "notes_start_logical_record": notes_ordinal,
                           "unexpected_record_shapes": 0, "null_policy": "no_null_inference"}}


def _convert_acs_sequence(descriptor, staging):
    from substancenet_master_acs_sequence import records

    arrow, _, parquet = _arrow()
    reader, fields = descriptor["reader"], descriptor["fields"]
    path = Path(descriptor["artifact"]["path"])
    digest = _verified_input_digest(descriptor, _stat_identity(path)) or _file_digest(path)
    if digest != descriptor["artifact"]["sha256"]:
        raise MasterDataError("Exact ACS input SHA-256 differs from its frozen identity")
    schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] + [
        arrow.field(f["master_column"], arrow.large_string(), nullable=False,
                    metadata={b"field_id": f["field_id"].encode("utf-8"),
                              b"native_position": str(f["native_position"]).encode("ascii")})
        for f in fields], metadata={b"substancenet_schema": SCHEMA_VERSION.encode("ascii"),
                                   b"locator_convention": _record_locator_convention(reader).encode("ascii")})
    output = staging / "data.parquet"
    runs, padding_counts, columns = [], {}, [[] for _ in schema]
    count, buffered = 0, 0
    with parquet.ParquetWriter(output, schema, compression=reader["compression"], version="2.6") as writer:
        def flush():
            nonlocal buffered
            if columns[0]:
                writer.write_batch(arrow.RecordBatch.from_arrays(columns, schema=schema))
                for column in columns:
                    column.clear()
                buffered = 0

        for count, values in enumerate(records(path, reader["acs_sequence"], len(fields), runs, padding_counts), 1):
            if len(values) != len(fields):
                raise MasterDataError(f"ACS record {count} has {len(values)} fields; frozen dictionary has {len(fields)}")
            columns[0].append(count)
            for column, value in zip(columns[1:], values):
                column.append(value)
                buffered += 4 * len(value) + 16
            if len(columns[0]) >= reader["batch_rows"] or buffered >= reader["batch_bytes"]:
                flush()
        flush()
    footer_count = parquet.ParquetFile(output).metadata.num_rows
    if footer_count != count or sum(last - first + 1 for first, last, *_ in runs) != count:
        raise MasterDataError("ACS conversion, nested member, and footer counts differ")
    for field in fields:
        field.update(physical_column=field["master_column"], arrow_type="large_string",
                     representation="decoded_published_lexical_token")
    return dict(input_sha256=digest, row_count=count, sha256=_file_digest(output), size=output.stat().st_size,
                filename=output.name, disposition="converted", portable=True, nested_member_runs=runs,
                physical_schema=str(schema), physical_schema_sha256=hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
                validation=dict(record_count_from_conversion=count, record_count_from_parquet_footer=footer_count,
                                field_count=len(fields), null_policy="no_null_inference",
                                unnamed_trailing_empty_tokens={str(k): v for k, v in sorted(padding_counts.items())}))


def _convert_asr_table(descriptor, staging):
    arrow, _, parquet = _arrow()
    reader, fields = (descriptor[key] for key in ("reader", "fields"))
    _, year, monthly = asr.member_product(reader["zip_member"])
    spans = [(field["byte_start"] - 1, field["byte_end"]) for field in fields]
    schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] + [
        arrow.field(field["master_column"], arrow.large_string(), nullable=False,
                    metadata={b"field_id": field["field_id"].encode("utf-8"),
                              b"native_position": str(field["native_position"]).encode("ascii")})
        for field in fields], metadata={b"substancenet_schema": SCHEMA_VERSION.encode("ascii"),
                                       b"locator_convention": _record_locator_convention(reader).encode("ascii")})
    output = staging / "data.parquet"
    batch = [[] for _ in schema]
    digest_state, runs = [], []
    count = ordinal = 0
    # Bound memory by both rows and a conservative decoded-byte estimate.
    payload = spans[-1][1]
    batch_limit = min(reader["batch_rows"], max(1, reader["batch_bytes"] // (4 * payload + 8)))
    with _open_text_payload(descriptor, digest_state) as raw, parquet.ParquetWriter(
            output, schema, compression=reader["compression"], version="2.6") as writer:
        def flush():
            if batch[0]:
                writer.write_batch(arrow.RecordBatch.from_arrays(batch, schema=schema))
                for column in batch:
                    column.clear()

        try:
            for ordinal, kind, line in asr.records(raw, year, monthly):
                if kind != reader["record_kind"]:
                    continue
                if runs and runs[-1][1] + 1 == ordinal:
                    runs[-1][1] = ordinal
                else:
                    runs.append([ordinal, ordinal])
                batch[0].append(ordinal)
                for idx, (start, stop) in enumerate(spans, 1):
                    batch[idx].append(line[start:stop].decode("latin-1"))
                count += 1
                if len(batch[0]) >= batch_limit:
                    flush()
        except ValueError as error:
            raise MasterDataError(str(error)) from error
        flush()
    footer_count = parquet.ParquetFile(output).metadata.num_rows
    if footer_count != count:
        raise MasterDataError("ASR conversion count differs from footer")
    for field in fields:
        field.update(physical_column=field["master_column"], arrow_type="large_string",
                     representation="latin1_reversible_fixed_width_bytes")
    return dict(input_sha256=digest_state[0], row_count=count, sha256=_file_digest(output),
                size=output.stat().st_size, filename=output.name, disposition="converted", portable=True,
                ordinal_runs=runs, physical_schema=str(schema),
                physical_schema_sha256=hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
                validation=dict(record_count_from_conversion=count, record_count_from_parquet_footer=footer_count,
                                member_physical_line_count=ordinal, field_count=len(fields),
                                null_policy="no_null_inference"))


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


def _convert_native_extra(descriptor, staging):
    from substancenet_master_formats import convert
    return convert(descriptor, staging)


def _convert_irs_xls(descriptor, staging):
    from substancenet_master_irs_xls import convert

    return convert(descriptor, staging)


def _convert_workbook(descriptor, staging):
    artifact, reader = (descriptor[key] for key in ("artifact", "reader"))
    path = Path(artifact["path"])
    digest = _verified_input_digest(descriptor, _stat_identity(path)) or _file_digest(path)
    if "zip_member" in reader:
        with zipfile.ZipFile(path) as archive:
            matches = [entry for entry in archive.infolist() if entry.filename == reader["zip_member"]]
            if len(matches) != 1 or matches[0].is_dir():
                raise MasterDataError("Workbook archive member is missing or ambiguous")
            materialized = staging / "archive-workbook.xlsx"
            try:
                with archive.open(matches[0]) as source, materialized.open("xb") as target:
                    shutil.copyfileobj(source, target, length=1024 * 1024)
                return _write_workbook(descriptor, staging, materialized, digest)
            finally:
                materialized.unlink(missing_ok=True)
    return _write_workbook(descriptor, staging, path, digest)


def _write_workbook(descriptor, staging, path, digest):
    from substancenet_master_xlsx import worksheet_rows, worksheet_member

    arrow, _, parquet = _arrow()
    artifact, reader, fields = (descriptor[key] for key in ("artifact", "reader", "fields"))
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
    if reader["format"] == "native_extra":
        from substancenet_master_formats import locator
        return locator(reader)
    if reader["format"] == "acs_sequence":
        return "one_based_logical_record_across_ordered_nested_acs_members"
    if reader["format"] == "json_object" and any(type(key) is int for key in reader.get("json_path") or ()):
        return "one_based_selected_json_object"
    return {"xlsx": "one_based_worksheet_row_coordinate", "xls": "one_based_worksheet_row_coordinate", "fixed_width": "one_based_original_text_line",
            "fbi_asr": "one_based_original_text_line",
            "json_object": "one_based_root_json_object",
            "json_array": "one_based_root_json_array_element",
            "jsonl": "one_based_original_text_line",
            "parquet": "one_based_original_parquet_record_ordinal"}.get(
                reader["format"], "one_based_logical_source_record_including_header")


def _record_identity(descriptor: Mapping[str, Any]) -> dict[str, Any]:
    reader = descriptor["reader"]
    convention = _record_locator_convention(reader)
    if reader["format"] == "native_extra":
        context = {key: reader[key] for key in ("kind", "sheet", "layer", "zip_member", "tar_member",
            "encoding", "layout", "byte_offsets", "delimiter", "header_records") if key in reader}
        first_ordinal = reader.get("header_records", 0) + 1
    elif reader["format"] in {"csv", "tsv"}:
        context = {key: reader[key] for key in ("encoding", "delimiter", "quotechar", "escapechar", "doublequote")}
        for selector in ("zip_member", "tar_member"):
            if selector in reader:
                context[selector] = reader[selector]
        first_ordinal = reader["header_records"] + 1
    elif reader["format"] == "acs_sequence":
        context = {key: reader[key] for key in ("encoding", "delimiter", "acs_sequence")}
        first_ordinal = 1
    elif reader["format"] == "fbi_asr":
        context = {key: reader[key] for key in ("encoding", "zip_member", "record_kind")}
        first_ordinal = 1  # Actual first qualifying line is stored separately.
    elif reader["format"] == "fixed_width":
        context = {key: reader[key] for key in ("encoding", "character_widths", "zip_member", "tar_member") if key in reader}
        first_ordinal = 1
    elif reader["format"] in {"json_object", "json_array", "jsonl"}:
        context = {key: reader[key] for key in ("encoding", "zip_member", "tar_member", "json_path", "positional_string_arrays", "input_compression", "string_scalar_array") if key in reader}
        first_ordinal = reader["header_records"] + 1
    elif reader["format"] in {"xlsx", "xls"}:
        context = {key: reader[key] for key in ("sheet", "zip_member") if key in reader}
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


class MasterCommitCoordinator:
    """Single writer for provenance/active-table SQLite and batched index export.

    Worker processes must pass commit=False to build_table. Each commit here is
    durable in SQLite. MANIFEST.json is a complete read-only checkpoint, emitted
    after checkpoint_tables changes, checkpoint_seconds, or close/context exit.
    Existing MANIFEST membership is imported once without opening payloads or
    re-reading every TABLE. One instance holds the finalization lock until close.
    """

    def __init__(self, output_root: str | Path, *, checkpoint_tables: int = 128,
                 checkpoint_seconds: float = 15.0):
        if type(checkpoint_tables) is not int or checkpoint_tables < 1 or checkpoint_seconds <= 0:
            raise MasterDataError("Checkpoint batch/time limits must be positive")
        try:
            import fcntl
        except ImportError as error:
            raise MasterDataError("Shared-root finalization requires the Linux coordinator locking API") from error
        self.root = Path(output_root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.checkpoint_tables = checkpoint_tables
        self.checkpoint_seconds = float(checkpoint_seconds)
        self._fcntl = fcntl
        self._lock = (self.root / "_coordinator.lock").open("a+b")
        self._connection = None
        self._closed = False
        self.recovery_errors: list[dict[str, str]] = []
        try:
            fcntl.flock(self._lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            self._connection = _connect_registry(self.root)
            state = {row["key"]: row["value"] for row in self._connection.execute("SELECT key,value FROM coordinator_state")}
            if state.get("manifest_bootstrapped") != "1":
                self._bootstrap_legacy_index()
                state = {row["key"]: row["value"] for row in self._connection.execute("SELECT key,value FROM coordinator_state")}
            self._index_metadata = json.loads(state["index_metadata"])
            self._entries = {row["master_table_id"]: json.loads(row["entry_json"])
                             for row in self._connection.execute("SELECT master_table_id,entry_json FROM active_table_builds")}
            self._generation = int(state.get("registry_generation", "0"))
            self._checkpoint_generation = int(state.get("checkpoint_generation", "0"))
            self._last_checkpoint = time.monotonic()
            self._index_missing = not (self.root / "MANIFEST.json").is_file()
        except BaseException:
            if self._connection is not None:
                self._connection.close()
            self._lock.close()
            self._closed = True
            raise

    def _bootstrap_legacy_index(self) -> None:
        path = self.root / "MANIFEST.json"
        index = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {
            "schema_version": SCHEMA_VERSION, "registry": REGISTRY_FILENAME, "tables": []}
        if index.get("schema_version") != SCHEMA_VERSION:
            raise MasterDataError("Existing master manifest uses an incompatible schema")
        entries = index.pop("tables")
        with self._connection:
            for entry in entries:
                self._connection.execute("INSERT OR IGNORE INTO active_table_builds VALUES(?,?,?)", (
                    entry["master_table_id"], entry["build_fingerprint"], _canonical_json(entry)))
            for key, value in {"manifest_bootstrapped": "1", "registry_generation": "0", "checkpoint_generation": "0",
                               "index_metadata": _canonical_json(index)}.items():
                self._connection.execute("INSERT OR REPLACE INTO coordinator_state VALUES(?,?)", (key, value))

    def commit(self, ready_receipt: str | Path | Mapping[str, Any]) -> dict[str, Any]:
        """Accept one ready output; never hash or parse its data payload again."""
        if self._closed:
            raise MasterDataError("Master coordinator is already closed")
        loaded = _load_ready(self.root, ready_receipt)
        if loaded is None:
            raise MissingPackageError("Ready pointer has no complete promoted/staged output; retry that conversion task")
        return self._commit_loaded(loaded)

    def _commit_loaded(self, loaded: tuple[dict[str, Any], dict[str, Any], str]) -> dict[str, Any]:
        receipt, manifest, ready_path = loaded
        descriptor = manifest["descriptor"]
        fingerprint = manifest["build_fingerprint"]
        table_id = manifest["master_table_id"]
        aliases = receipt["request_fingerprints"]
        if (not isinstance(aliases, list) or not aliases
                or any(not _SHA256_PATTERN.fullmatch(str(value)) for value in aliases)
                or manifest["request_fingerprint"] not in aliases):
            raise MasterDataError("Ready receipt lacks valid exact request identities")
        entry = {"master_table_id": table_id, "table_id": descriptor["table_id"],
                 "artifact_id": descriptor["artifact"]["artifact_id"], "source_row": descriptor["source_row"],
                 "build_fingerprint": fingerprint, "record_namespace": manifest["record_identity"]["namespace"],
                 "row_count": manifest["row_count"], "state": manifest["state"],
                 "disposition": manifest["disposition"], "manifest": manifest["manifest_path"],
                 "manifest_sha256": receipt["manifest_sha256"]}
        newly_committed = self._entries.get(table_id) != entry
        next_generation = self._generation + int(newly_committed)
        with self._connection:
            existing = self._connection.execute(
                "SELECT 1 FROM table_builds WHERE master_table_id=? AND build_fingerprint=?", (table_id, fingerprint)).fetchone()
            if existing is None:
                self._connection.execute("INSERT INTO table_builds VALUES(?,?,?,?,?)", (
                    table_id, fingerprint, manifest["record_identity"]["namespace"],
                    _canonical_json(descriptor), manifest["manifest_path"]))
                for field in descriptor["fields"]:
                    self._connection.execute("INSERT INTO fields VALUES(?,?,?,?,?,?)", (
                        table_id, fingerprint, field["field_id"], field["master_column"],
                        field["native_position"], _canonical_json(field)))
                artifact = descriptor["artifact"]
                self._connection.execute("INSERT OR IGNORE INTO artifacts VALUES(?,?,?)", (
                    artifact["artifact_id"], artifact["sha256"], _canonical_json(artifact)))
                transformation = descriptor["lineage"].get("transformation")
                if isinstance(transformation, dict) and transformation.get("transformation_id"):
                    self._connection.execute("INSERT OR IGNORE INTO transformations VALUES(?,?,?)", (
                        transformation["transformation_id"], fingerprint, _canonical_json(transformation)))
            for request in aliases:
                current_materialization = self._connection.execute(
                    "SELECT input_path,stat_json,table_manifest FROM materializations WHERE request_fingerprint=?", (request,)).fetchone()
                desired_materialization = (receipt["input_path"], _canonical_json(receipt["input_stat"]), manifest["manifest_path"])
                if current_materialization is not None and tuple(current_materialization) == desired_materialization:
                    continue
                self._connection.execute("INSERT OR REPLACE INTO materializations VALUES(?,?,?,?)", (
                    request, *desired_materialization))
            if newly_committed:
                self._connection.execute("INSERT OR REPLACE INTO active_table_builds VALUES(?,?,?)", (
                    table_id, fingerprint, _canonical_json(entry)))
                self._connection.execute("INSERT OR REPLACE INTO coordinator_state VALUES('registry_generation',?)",
                                         (str(next_generation),))
        self._entries[table_id] = entry
        self._generation = next_generation
        checkpointed = self.checkpoint()
        return {"master_table_id": table_id, "table_id": descriptor["table_id"], "source_row": descriptor["source_row"],
                "build_fingerprint": fingerprint, "manifest_path": manifest["manifest_path"],
                "ready_receipt": ready_path, "row_count": manifest["row_count"], "disposition": manifest["disposition"],
                "state": manifest["state"], "newly_committed": newly_committed, "manifest_checkpointed": checkpointed,
                "bytes_written": sum(item["size"] for item in manifest["data_files"] if item.get("relative_path")),
                "request_fingerprint": aliases[0], "source_request_fingerprint": manifest["request_fingerprint"],
                "reader_compatibility_key": receipt["reader_compatibility_key"]}

    def checkpoint(self, *, force: bool = False) -> bool:
        """Atomically export the full active index only at a bounded checkpoint."""
        if self._closed:
            return False
        pending = self._generation - self._checkpoint_generation
        if pending == 0 and not self._index_missing:
            return False
        elapsed = time.monotonic() - self._last_checkpoint
        if not force and pending < self.checkpoint_tables and elapsed < self.checkpoint_seconds:
            return False
        index = dict(self._index_metadata)
        index.update(schema_version=SCHEMA_VERSION, registry=REGISTRY_FILENAME,
                     tables=[self._entries[key] for key in sorted(self._entries)],
                     committed_table_count=len(self._entries),
                     committed_record_count=sum(entry["row_count"] for entry in self._entries.values()),
                     registry_generation=self._generation,
                     scope="Only listed table builds are published in this checkpoint. SQLite retains newer accepted receipts until the next checkpoint. This is not full collection coverage or a public release.",
                     registry_scope="Workspace companion includes private materializations and ready receipts. Remove them and remap external paths/access dispositions before release.")
        _write_json(self.root / "MANIFEST.json", index)
        _fsync_directory(self.root)
        with self._connection:
            self._connection.execute("INSERT OR REPLACE INTO coordinator_state VALUES('checkpoint_generation',?)",
                                     (str(self._generation),))
        self._checkpoint_generation = self._generation
        self._last_checkpoint = time.monotonic()
        self._index_missing = False
        return True

    def recover_ready(self, progress: Any = None, *, validated_manifests: set[str] | None = None) -> list[dict[str, Any]]:
        """One restart pass of private receipts; preserve and report any bad item.

        Returns small accepted records for reconciling the job journal. Incomplete
        staging pointers are left pending. recovery_errors contains scoped errors
        without preventing other valid receipts from being accepted. A caller
        holding the workspace coordinator lock may supply immutable manifests
        already validated in its journal for this exact output root. Skip their
        READY pointers only when this registry also records their acceptance.
        """
        recovered = []
        self.recovery_errors = []
        accepted_requests = ({row['request_fingerprint'] for row in self._connection.execute(
            'SELECT request_fingerprint,table_manifest FROM materializations')
            if row['table_manifest'] in validated_manifests} if validated_manifests else set())
        self.recovery_skipped = 0
        last_progress = time.monotonic()
        for path in sorted((self.root / "_ready").glob("*.json")):
            if path.stem in accepted_requests:
                self.recovery_skipped += 1
                if progress is not None and time.monotonic() - last_progress >= 1:
                    progress({'state': 'already_validated', 'skipped_receipts': self.recovery_skipped})
                    last_progress = time.monotonic()
                continue
            event = {"ready_receipt": str(path.relative_to(self.root)), "state": "pending_promotion"}
            try:
                loaded = _load_ready(self.root, path)
                if loaded is not None:
                    event = self._commit_loaded(loaded)
                    recovered.append(event)
            except (MasterDataError, OSError, KeyError, TypeError, json.JSONDecodeError) as error:
                event = {"ready_receipt": str(path.relative_to(self.root)), "state": "recovery_error", "error": str(error)}
                self.recovery_errors.append(event)
            if progress is not None:
                progress(event)
        return recovered

    def close(self) -> None:
        if self._closed:
            return
        try:
            self.checkpoint(force=True)
        finally:
            self._connection.close()
            self._fcntl.flock(self._lock.fileno(), self._fcntl.LOCK_UN)
            self._lock.close()
            self._closed = True

    def __enter__(self) -> "MasterCommitCoordinator":
        return self

    def __exit__(self, exception_type: Any, exception: Any, traceback: Any) -> bool:
        self.close()
        return False


def _commit_manifest(root: Path, manifest: dict[str, Any], input_path: Path,
                     input_stat: Mapping[str, int], *, ready_receipt: str | None = None) -> None:
    # Backward-compatible single-table finalization. Parallel callers retain one
    # coordinator and pass commit=False to build_table instead of using this path.
    if ready_receipt is None:
        ready_receipt = _write_ready(root, manifest, input_path, input_stat, [manifest["request_fingerprint"]])
    with MasterCommitCoordinator(root) as coordinator:
        coordinator.commit(ready_receipt)


def build_table(descriptor: Mapping[str, Any], output_root: str | Path, *, resume: bool = True,
                commit: bool = True) -> dict[str, Any]:
    """Convert/adopt one table, or recover its exact completed output.

    Supplied artifact hashes are checked against the conversion/adoption read.
    Completed input/reader/configuration matches are reused using recorded local
    stat identity, without repeating the source hash. The first necessary read
    supplies a digest when no trustworthy one was retained. commit=False writes
    only independent output/ready files; it never writes SQLite or MANIFEST.json.
    A coordinator accepts ready_receipt and checkpoints the shared index.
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
    implementation = _reader_implementation(normalized["reader"]["format"])
    candidates = _request_candidates(public_descriptor)
    request_fingerprint = _digest({"descriptor": public_descriptor, "implementation": implementation})
    if resume:
        cached = _find_reusable_output(root, normalized, candidates, input_path, input_stat)
        if cached is not None:
            ready_receipt = _write_ready(root, cached, input_path, input_stat,
                                         [request_fingerprint, cached["request_fingerprint"]])
            if commit:
                _commit_manifest(root, cached, input_path, input_stat, ready_receipt=ready_receipt)
            return dict(cached, resumed=True, ready_receipt=ready_receipt, commit_deferred=not commit,
                        reader_compatibility_key=reader_compatibility_key(normalized["reader"]["format"]))

    staging_parent = root / "_staging"
    staging_parent.mkdir(exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="table-", dir=staging_parent))
    try:
        converted = (_adopt_parquet_table(normalized, staging) if normalized["reader"]["format"] == "parquet"
                     else _convert_native_extra(normalized, staging) if normalized["reader"]["format"] == "native_extra"
                     else _convert_irs_xls(normalized, staging) if normalized["reader"]["format"] == "xls"
                     else _convert_workbook(normalized, staging) if normalized["reader"]["format"] == "xlsx"
                     else _convert_asr_table(normalized, staging) if normalized["reader"]["format"] == "fbi_asr"
                     else _convert_acs_sequence(normalized, staging) if normalized["reader"]["format"] == "acs_sequence"
                     else _convert_text_table(normalized, staging))
        expected_rows = normalized["reader"].get("expected_data_rows")
        if expected_rows is not None and converted["row_count"] != expected_rows:
            raise MasterDataError(f"Converted {converted['row_count']} CSV records; frozen profile has {expected_rows}")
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
        if "nested_member_runs" in converted:
            record_identity["nested_member_runs"] = converted["nested_member_runs"]
        if "ordinal_runs" in converted:
            record_identity["ordinal_runs"] = converted["ordinal_runs"]
            if "worksheet_member" in converted:
                record_identity["worksheet_member"] = converted["worksheet_member"]
            elif converted["ordinal_runs"]:
                record_identity["first_native_ordinal"] = converted["ordinal_runs"][0][0]
        gaps = _lineage_gaps(normalized)
        # Direct row/field traceability reaches the exact retained artifact.
        # Its publisher/derivation status is separate and remains unresolved
        # when the frozen census did not establish the upstream relationship.
        gaps.extend(str(gap) for gap in normalized.get('metadata', {}).get('upstream_lineage_gaps', []))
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
            ready_receipt = _write_ready(root, manifest, input_path, input_stat,
                                         [request_fingerprint, manifest["request_fingerprint"]])
        else:
            ready_receipt = _write_ready(root, manifest, input_path, input_stat,
                                         [request_fingerprint], staging=staging)
            try:
                os.replace(staging, final_directory)
                _fsync_directory(final_directory.parent)
            except OSError:
                # Duplicate scheduling of one exact request may finish first.
                # Preserve that immutable result; never replace a populated build.
                existing_path = final_directory / "TABLE.json"
                if not existing_path.is_file():
                    raise
                existing, _ = _read_json_digest(existing_path)
                if (not _matches_request(existing, candidates, normalized["master_table_id"], converted["input_sha256"])
                        or not _files_present(root, existing)):
                    raise MasterDataError("Concurrent output does not match this exact table request")
                shutil.rmtree(staging)
                if converted.get("source_stat_before_link") is not None:
                    input_stat = _stat_identity(input_path)
                manifest = existing
                ready_receipt = _write_ready(root, manifest, input_path, input_stat,
                                             [request_fingerprint, manifest["request_fingerprint"]])
        if commit:
            _commit_manifest(root, manifest, input_path, input_stat, ready_receipt=ready_receipt)
        return dict(manifest, resumed=False, ready_receipt=ready_receipt, commit_deferred=not commit,
                    reader_compatibility_key=reader_compatibility_key(normalized["reader"]["format"]))
    except BaseException:
        # Complete worker receipts survive interruption before coordinator commit.
        # Incomplete conversion scratch remains safely discardable.
        if staging.exists() and not (staging / "READY.json").is_file():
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
        if "nested_member_runs" in table["record_identity"]:
            for start, end, outer, member in table["record_identity"]["nested_member_runs"]:
                if start <= ordinal <= end:
                    selector.update(outer_archive_member=outer, inner_archive_member=member,
                                    one_based_member_record_ordinal=ordinal - start + 1)
                    break
            else:
                raise MasterDataError("ACS record ordinal has no exact nested member locator")
        if "worksheet_member" in table["record_identity"]:
            selector["worksheet_member"] = table["record_identity"]["worksheet_member"]
        if descriptor["reader"]["format"] == "fbi_asr":
            selector["native_field_byte_span"] = {"one_based_inclusive_start": field_metadata["byte_start"],
                                                  "one_based_inclusive_end": field_metadata["byte_end"]}
        if field_metadata.get("native_path") is not None:
            selector["native_field_path"] = field_metadata["native_path"]
        result = {"master_record_id": record_id, "master_table_id": table["master_table_id"],
                  "field": field_metadata, "source_row": descriptor["source_row"],
                  "source_occurrence_id": descriptor["source_occurrence_id"],
                  "lineage_level": table["lineage_level"], "lineage_gaps": table["lineage_gaps"],
                  "artifact": descriptor["artifact"], "native_selector": selector,
                  "package_mapping_gaps": table["package_mapping_gaps"]}
        if descriptor.get("metadata", {}).get("source_provenance"):
            result["source_provenance"] = descriptor["metadata"]["source_provenance"]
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

