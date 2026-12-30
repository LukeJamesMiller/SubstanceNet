"""Read-only inventory and complete native evidence for the SubstanceNet census.

No publisher request, source rewrite, content rehash, or scientific conversion is
performed here.  Existing receipts supply recorded facts; bounded local reads
supply measured facts.  Every table and field keeps its evidence and scope.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from contextlib import contextmanager
from datetime import datetime, timezone
import bz2
import csv
import fcntl
import gzip
import hashlib
import io
import json
import lzma
import os
from pathlib import Path, PurePosixPath
import re
import sqlite3
import struct
import subprocess
import sys
import tarfile
import threading
import time
import traceback
import uuid
import tempfile
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
import zipfile


VERSION = "2026-12-census-inventory-1"
# Preserve inventory/document cache identity. Artifact evidence has a separate revision.
EVIDENCE_VERSION = "native-evidence-2"
from substancenet_census_readers import ReadAllowanceExhausted, ReaderUnavailable
import substancenet_census_readers as native_readers
from substancenet_census_storage import (SQLiteStore, DiskMapping, DiskSequence, CombinedSequence,
                                        json_digest, stream_json, load_json_stream, materialize, is_sequence,
                                        raise_memory_error)
_PRODUCTION_CACHE = {}
_PRODUCTION_LOCK = threading.Lock()
PRODUCTION_INDEX_VERSION = 2
ARTIFACT_DISPOSITION_VERSION = 2
_CSV_FIELD_LIMIT_LOCK = threading.Lock()
_SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
_YEAR = re.compile(r"(?<![0-9])((?:19|20)[0-9]{2})(?:(?:thru|[-_])((?:19|20)[0-9]{2}))?(?![0-9])")
_ROW = re.compile(r"(?:^|[/_-])row[-_]?0*([1-9][0-9]?)(?:[/_.-]|$)", re.I)
_PART = re.compile(r"(?:\.part[-_]?\d+|[._-]part[._-]?\d+)(?:\.[a-z0-9]+)?$", re.I)
_METADATA_NAMES = re.compile(r"(?:sidecar|receipt|manifest|inventory|profile|schema|variables|dictionary|native.reader|descriptor|coverage|validation|verification|issues|failures|access.errors|disposition|reassembly|provenance|layout|metadata|checks|diagnostics|checkpoint|api-pages[/\\][^/\\]+\.json$)", re.I)
_DOC_EXTENSIONS = {".pdf", ".md", ".html", ".htm", ".doc", ".docx", ".rtf", ".png", ".jpg", ".jpeg", ".svg"}
_FORMAT_SUFFIXES = (".csv.gz", ".tsv.gz", ".jsonl.gz", ".ndjson.gz", ".geojson.gz", ".json.gz", ".txt.gz", ".dbf.gz", ".tar.gz", ".tar.bz2", ".tar.xz", ".csv.bz2", ".tsv.bz2", ".csv.xz")
_METADATA_KEYS = ("source_row", "source_name", "source_address", "source_file", "original_file_name", "file_name", "filename", "path", "staging_path", "source_path", "table_path", "source_sha256", "input_sha256", "table_sha256", "file_bytes", "size_bytes", "bytes", "records", "row_count", "num_rows", "record_count", "table_records", "input_records", "native_records", "block_pair_records", "table_bytes", "coverage_start", "coverage_end", "period_start", "period_end", "observation_date", "observation_period", "extraction_date", "release_date", "release", "edition", "year", "geography", "geography_vintage", "geographic_unit", "grain", "observation_unit", "unit_of_observation", "population", "universe", "units", "denominator", "retrieved_utc", "acquired_utc", "representation", "native_format", "format", "encoding", "reader", "validation", "source_order_preserved", "limitations", "table_note", "notes")
_COVERAGE_KEYS = ("coverage_start", "coverage_end", "period_start", "period_end", "observation_date", "observation_period", "extraction_date", "release_date", "geography", "geography_vintage", "geographic_unit", "population", "universe", "denominator", "units", "year", "source_markers", "nonnumeric_markers", "flag_to_dependent_fields")
_FIELD_KEYS = ("fields", "columns", "field_names", "headers", "header", "fieldnames", "column_names", "variables", "schema", "layout", "variable_dictionary", "data_dictionary")
_COUNT_KEYS = ("row_count", "num_rows", "records", "rows", "record_count", "native_records", "table_records", "following_records", "block_pair_records")
_METADATA_KEYS = (*_METADATA_KEYS, "rows", "source_observation_date", "native_geography", "native_time_step", "county_vintage", "key_summaries", "key_values", "coverage_summary", "uniqueness", "missingness", "suppression", "primary_key", "key_fields", "keys", "schema_complete", "complete_schema")


def _now():
    return datetime.now(timezone.utc).isoformat()


def _identity(*values):
    return json_digest(values)[:24]


def _check(cancelled):
    if cancelled and cancelled():
        raise InterruptedError("Census interrupted; completed artifact profiles are retained")


def _emit(emit, message, **progress):
    if emit:
        emit(message, **progress)


def _issue(row, kind, message, evidence=None, next_action=None, severity="limitation"):
    return {"issue_id": f"row-{row:02d}-issue-{_identity(kind, message, evidence)}", "kind": kind,
            "message": str(message), "next_action": next_action or "Retain the explicit limitation in the census.",
            "evidence": list(evidence or []), "severity": severity}


def _error_issue(row, error, evidence):
    frames = traceback.extract_tb(error.__traceback__)
    location = f" at {Path(frames[-1].filename).name}:{frames[-1].lineno} ({frames[-1].name})" if frames else ""
    return _issue(row, "execution", f"{type(error).__name__}: {error}{location}", evidence,
                  "Repair this specific local read/profile failure and resume its artifact checkpoint.", "error")


def _read_json(path, maximum=0):
    path = Path(path)
    opener = gzip.open if path.name.lower().endswith(".gz") else open
    with opener(path, "rb") as stream:
        body = stream.read(int(maximum) + 1) if maximum and maximum > 0 else stream.read()
    if maximum and maximum > 0 and len(body) > maximum:
        raise MetadataLimit(f"Required metadata exceeds the explicit {maximum:,}-byte ceiling: {path}")
    return json.loads(body.decode("utf-8-sig")), len(body)


class MetadataLimit(Exception):
    """A documented finite read limit, distinct from malformed input."""


def _reference(repository, path):
    try:
        return str(Path(path).relative_to(repository))
    except ValueError:
        return str(path)


def _nonnegative_int(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value >= 0:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
        return int(value)
    return None


def _format(name):
    lower = str(name).lower().split("?", 1)[0]
    for suffix in _FORMAT_SUFFIXES:
        if lower.endswith(suffix):
            return suffix[1:]
    return PurePosixPath(lower).suffix.lstrip(".") or "unknown"


def _role(name, collection=None, metadata=None):
    lower = str(name).lower()
    if native_readers.documentary_name(name):
        return "documentation"
    if collection in {"split_release_originals", "split_originals"}:
        return "original"
    if _PART.search(lower):
        return "transport_part"
    if collection == "external_derived":
        return "derived"
    if collection == "external_originals":
        return "documentation" if PurePosixPath(lower).suffix in _DOC_EXTENSIONS or re.search(r"dictionary|layout|readme", lower) else "original"
    if PurePosixPath(lower).suffix in _DOC_EXTENSIONS:
        return "documentation"
    if _METADATA_NAMES.search(lower) and lower.endswith((".json", ".json.gz", ".csv", ".txt", ".xml")):
        return "metadata"
    if lower.endswith((".py", ".sh", ".sql", ".r", ".yaml", ".yml")):
        return "metadata"
    if re.search(r"dictionary|codebook|layout|readme", lower) and lower.endswith((".xlsx", ".xls", ".xlsm")):
        return "documentation"
    if lower.endswith((".parquet", ".arrow", ".feather")) or re.search(r"(?:^|/)(?:derived|normalized|reconstructed|address-\d+|tables|native-tables)(?:/|$)|(?:-context|-values|observations)\.(?:csv|tsv|jsonl)(?:\.gz)?$", lower):
        return "derived"
    if metadata and (metadata.get("source_sha256") or metadata.get("input_sha256")) and (metadata.get("table_sha256") or not metadata.get("source_address")):
        return "derived"
    if metadata and metadata.get("source_address") and not any(metadata.get(key) for key in ("derived_from", "transformation", "source_sha256", "input_sha256")):
        return "original"
    return "unclassified"


def _working_artifact_reason(asset):
    """Identify explicit private execution material without hiding real inputs."""
    if asset.get("registered", True) or not str(asset.get("path", "")).startswith("private-production/"):
        return None
    parts = PurePosixPath(str(asset["path"])).parts[1:]
    directories = parts[:-1]
    # This retained QCEW worktree backup contains only access-test material
    # (TAR member headers verified) and Git recovery controls, not native data.
    if (directories == ('recovery', 'old-research-worktrees-20261204T135333Z-0ab42e79',
                        'row_35_c3589372b803') and
            parts[-1] in {'backup-ready.json', 'complete.json', 'files.tar', 'index',
                          'metadata.json', 'staged.patch', 'working.patch'}):
        return "Verified private QCEW access-test worktree backup and Git recovery controls"
    named = {"integration-fixture", "integration_fixture", "integration-fixtures", "integration_fixtures",
             "test-fixture", "test_fixture", "test-fixtures", "test_fixtures", "fixtures", "fixture",
             "access_test", "access-test", "private_quarantine", "quarantine", "backups", "backup",
             "repair-workspaces", "repair_workspaces"}
    for part in directories:
        normalized = part.lower()
        if normalized in named or re.fullmatch(r"(?:integration|test)[-_]fixture[-_].+", normalized):
            return "Unregistered private execution/recovery directory: " + part
        if re.fullmatch(r"assembly-attempt-[0-9]+-(?:snapshots|repo|checkout)", normalized):
            return "Unregistered assembly checkout retained for recovery: " + part
    return None


def _refine_asset_disposition(asset):
    reason = _working_artifact_reason(asset)
    if reason:
        asset.setdefault("previous_inventory_role", asset.get("role", "unclassified"))
        asset.update(role="working_artifact", acquired=False, logical_original=False,
                     storage_role="private_operational_artifact", classification_evidence=reason,
                     scientific_scope="Retained working/recovery evidence; not a registered collected payload")
    elif native_readers.documentary_name(asset.get("path", "")):
        asset.update(role="documentation", logical_original=False,
                     classification_evidence="Conventional standalone publisher notice/license filename")
    return asset


def requires_disposition_refresh(record):
    """Selectively migrate affected completed v8 receipts using cached evidence."""
    if record.get("artifact_disposition_version") == ARTIFACT_DISPOSITION_VERSION:
        return False
    return any((_working_artifact_reason(asset) and asset.get("acquired", True)) or
               (native_readers.documentary_name(asset.get("path", "")) and asset.get("role") != "documentation")
               for asset in record.get("assets", []))


def receipt_inputs_current(record, production_root, source=None, emit=None, cancelled=None):
    """Validate retained input observations with stat calls, never payload hashes.

    The launch-scoped filesystem index detects new/deleted row-owned files and
    newly available candidates for missing registered objects. It does not
    promote a filename/size match into confirmed object identity.
    """
    if not record or record.get("collection_state") == "Excluded from first version":
        return bool(record)
    root = Path(production_root).resolve()
    row = int((source or record)["row"])
    recorded_row_paths = set()
    missing = []
    for index, asset in enumerate(record.get("assets", [])):
        if index % 250 == 0:
            _check(cancelled)
        path = asset.get("local_path")
        if path and asset.get("storage_role") != "archive_member":
            try:
                current = Path(path).stat()
                if not Path(path).is_file() or (asset.get("size_bytes") is not None and current.st_size != asset["size_bytes"]):
                    return False
                if asset.get("local_mtime_ns") is not None and current.st_mtime_ns != asset["local_mtime_ns"]:
                    return False
            except OSError:
                return False
        elif asset.get("registered", True) and asset.get("acquired", True):
            missing.append(asset)
        for address in [*asset.get("locations", []),
                        *(item.get("path") for item in asset.get("candidate_locations", []))]:
            if not isinstance(address, str) or not Path(address).is_absolute():
                continue
            candidate = Path(address)
            try:
                relative = candidate.relative_to(root).as_posix()
            except ValueError:
                continue
            match = _ROW.search(relative)
            if match and int(match[1]) == row:
                recorded_row_paths.add(str(candidate))
    production = _production_index(root, emit, cancelled)
    current_row_paths = {item["path"] for item in production["by_row"].get(row, [])}
    if current_row_paths != recorded_row_paths:
        return False
    for asset in missing:
        current_candidates = {item["path"] for item in production["by_name"].get(PurePosixPath(asset["path"]).name, [])
                              if item["row_hint"] in (None, row)
                              and (asset.get("size_bytes") is None or item["size_bytes"] == asset["size_bytes"])
                              and item["path"] not in asset.get("locations", [])}
        if current_candidates != {item["path"] for item in asset.get("candidate_locations", [])}:
            return False
    if row == 1 and record.get("production_inventory_summary"):
        summary = record["production_inventory_summary"]
        if any(summary.get(key) != production[key] for key in ("files", "logical_file_bytes")):
            return False
        known_unassigned = {item["path"] for item in record.get("unassigned_production_assets", [])}
        known_locations = {location for asset in record.get("assets", []) for location in asset.get("locations", [])}
        if known_unassigned != {item["path"] for item in production["unassigned"] if item["path"] not in known_locations}:
            return False
    return True


def _edition(name, metadata=None):
    metadata = metadata or {}
    for key in ("edition", "release", "year", "observation_date", "observation_period"):
        value = metadata.get(key)
        if isinstance(value, (str, int)) and str(value):
            return str(value)
    match = _YEAR.search(str(name))
    return match.group(0) if match else None


def _product(row, name, metadata=None):
    metadata = metadata or {}
    explicit = next((metadata.get(key) for key in ("product", "product_name", "dataset_id", "family") if isinstance(metadata.get(key), (str, int))), None)
    normalized = str(explicit or name).replace("\\", "/")
    normalized = _YEAR.sub("{edition}", normalized)
    normalized = re.sub(r"part[-_.]?\d+", "part", normalized, flags=re.I)
    normalized = re.sub(r"(?:\.sidecar|\.receipt)\.json$", "", normalized, flags=re.I)
    return f"row-{row:02d}-product-{_identity(normalized)}", normalized


def _safe_local(root, name):
    if not isinstance(name, str) or "://" in name or Path(name).is_absolute():
        return None
    if ".." in PurePosixPath(name.replace("\\", "/")).parts:
        return None
    candidate = root / name
    # Do not follow arbitrary source-controlled symlinks outside the snapshot.
    try:
        if candidate.is_symlink() and not candidate.resolve().is_relative_to(root.resolve()):
            return None
    except OSError:
        return None
    return candidate


def _compact_metadata(document):
    if not isinstance(document, Mapping):
        return {}
    result = {}
    for key in _METADATA_KEYS:
        value = document.get(key)
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            result[key] = value
        elif isinstance(value, (list, Mapping)):
            result[key] = value
    return result


def discover_sources(repository: Path, snapshot: str) -> list[dict]:
    repository = Path(repository)
    sources = {}
    progress_path = repository / "collection_records/PROGRESS.md"
    if progress_path.is_file():
        for line in progress_path.read_text(encoding="utf-8").splitlines():
            cells = [part.strip() for part in line.strip().strip("|").split("|")]
            if len(cells) >= 5 and cells[0].isdigit():
                row = int(cells[0])
                if cells[2].lower() in {"out", "not selected", "deferred"}:
                    continue
                sources[row] = {"row": row, "name": re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", cells[1]),
                                "collection_state": cells[2], "limitation": cells[4],
                                "evidence": [str(progress_path.relative_to(repository))]}
    closeout_path = repository / "collection_records/execution/collection-closeout.json"
    if closeout_path.is_file():
        closeout, _ = _read_json(closeout_path)
        if closeout.get("snapshot") != snapshot:
            raise ValueError("Collection closeout identifies a different snapshot")
        for number, record in closeout.get("sources", {}).items():
            if str(number).isdigit() and int(number) in sources and isinstance(record, Mapping):
                source = sources[int(number)]
                if record.get("state"):
                    source["collection_state"] = record["state"]
                source["limitation"] = record.get("reason") or record.get("detail") or source["limitation"]
                source["evidence"].append(str(closeout_path.relative_to(repository)))
    if not sources:
        for path in sorted((repository / "snapshots" / snapshot).glob("row_*/manifest.json")):
            found = re.fullmatch(r"row_(\d+)", path.parent.name)
            if found:
                row = int(found[1])
                sources[row] = {"row": row, "name": f"Source row {row}", "collection_state": "Unknown",
                                "limitation": "Source progress table was unavailable; resolve the selected-source baseline.",
                                "evidence": [str(path.relative_to(repository))]}
    if not sources:
        raise ValueError("No selected sources were found in collection progress or snapshot manifests")
    return [sources[row] for row in sorted(sources)]


def _manifest_entries(value, prefix=""):
    """Yield entries from mapping/list variants without walking payload contents."""
    if isinstance(value, str):
        if prefix:
            yield prefix, {"sha256": value} if _SHA256.fullmatch(value) else {"registered_value": value}
        return
    if isinstance(value, (list, tuple, DiskSequence, CombinedSequence)):
        for index, item in enumerate(value):
            if isinstance(item, str):
                if not _SHA256.fullmatch(item):
                    yield item, {}
            elif isinstance(item, Mapping):
                name = next((item.get(key) for key in ("path", "file_name", "filename", "name", "original_file_name", "key") if isinstance(item.get(key), str)), None)
                if name:
                    yield name, item
                else:
                    yield from _manifest_entries(item, prefix)
        return
    if not isinstance(value, Mapping):
        return
    marker = {"sha256", "asset_url", "file_bytes", "size_bytes", "drive_file_id", "release_asset_id", "ordered_assets", "reassembly_record", "parts", "filename", "file_name"}
    if prefix and marker.intersection(value):
        yield prefix, value
        return
    for name, child in value.items():
        if isinstance(name, str):
            joined = f"{prefix}/{name}" if prefix else name
            yield from _manifest_entries(child, joined)


def _production_index(production_root, emit, cancelled):
    root_name = str(Path(production_root).resolve())
    configured_cache = os.environ.get("SUBSTANCENET_CENSUS_PRODUCTION_INDEX")
    cache_path = Path(configured_cache) if configured_cache else None
    key = (root_name, str(cache_path) if cache_path else "")
    if key in _PRODUCTION_CACHE:
        return _PRODUCTION_CACHE[key]
    waiting = time.monotonic()
    while not _PRODUCTION_LOCK.acquire(timeout=1):
        _check(cancelled)
        if time.monotonic() - waiting > 10:
            _emit(emit, "Waiting for the shared production-file inventory", operation="inventory", waiting_reason="shared metadata scan")
            waiting = time.monotonic()
    cache_lock = None
    try:
        if key in _PRODUCTION_CACHE:
            return _PRODUCTION_CACHE[key]
        if cache_path is not None:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_lock = cache_path.with_suffix(cache_path.suffix + ".lock").open("a+b")
            waiting = time.monotonic()
            while True:
                try:
                    fcntl.flock(cache_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    _check(cancelled)
                    if time.monotonic() - waiting >= 5:
                        _emit(emit, "Waiting for this launch's shared production inventory", operation="inventory", waiting_reason="shared metadata scan")
                        waiting = time.monotonic()
                    time.sleep(.1)
            if cache_path.is_file():
                try:
                    with cache_path.open(encoding="utf-8") as stream:
                        cached = json.load(stream)
                    if cached.get("index_version") == PRODUCTION_INDEX_VERSION and cached.get("root") == root_name:
                        cached["by_row"] = {int(row): items for row, items in cached["by_row"].items()}
                        _PRODUCTION_CACHE[key] = cached
                        _emit(emit, "Reusing this launch's production-file inventory", operation="inventory", done=cached["files"], total=cached["files"], unit="files")
                        return cached
                except (OSError, ValueError, KeyError, TypeError):
                    _emit(emit, "Rebuilding an incomplete shared production inventory", operation="inventory")
        by_name, by_row, unassigned, errors = defaultdict(list), defaultdict(list), [], []
        excluded_directories = []
        count, physical_bytes = 0, 0
        root = Path(root_name)
        if root.exists():
            root_is_mount = os.path.ismount(root)
            def scan_error(error):
                errors.append({"path": getattr(error, "filename", root_name), "error": str(error)})
            last_emit = time.monotonic()
            for directory, subdirectories, filenames in os.walk(root, followlinks=False, onerror=scan_error):
                _check(cancelled)
                if root_is_mount and Path(directory) == root and "lost+found" in subdirectories:
                    # The filesystem recovery directory belongs to the mounted
                    # filesystem, not the acquired dataset. Do not descend or
                    # change its permissions. A same-named nested data directory
                    # and every other permission failure remain in scope.
                    subdirectories.remove("lost+found")
                    exclusion = {"path": str(root / "lost+found"), "kind": "filesystem_service_directory",
                                 "reason": "Filesystem recovery directory directly under the production mount root; outside the SubstanceNet file inventory",
                                 "recorded_utc": _now()}
                    excluded_directories.append(exclusion)
                    _emit(emit, "Excluded production mount filesystem service directory: " + exclusion["path"],
                          operation="inventory", excluded_directory=exclusion["path"], exclusion_reason=exclusion["reason"])
                subdirectories[:] = [name for name in subdirectories if name not in {".git", ".venv", "venv", "node_modules", "__pycache__", ".cache", "census"} and not name.startswith("census-")]
                for name in filenames:
                    path = Path(directory) / name
                    try:
                        stat = path.stat(follow_symlinks=False)
                        if path.is_symlink() or not path.is_file():
                            continue
                        match = _ROW.search(str(path.relative_to(root)))
                        item = {"path": str(path), "size_bytes": stat.st_size, "mtime_ns": stat.st_mtime_ns,
                                "device": stat.st_dev, "inode": stat.st_ino, "row_hint": int(match[1]) if match else None}
                        by_name[name].append(item)
                        if item["row_hint"] is not None:
                            by_row[item["row_hint"]].append(item)
                        else:
                            unassigned.append(item)
                        count += 1
                        physical_bytes += stat.st_size
                    except OSError as error:
                        scan_error(error)
                    if time.monotonic() - last_emit >= 5:
                        _emit(emit, f"Inventoried {count:,} production filesystem entries", operation="inventory", done=count,
                              total=None, unit="files", bytes=physical_bytes)
                        last_emit = time.monotonic()
        result = {"by_name": dict(by_name), "by_row": dict(by_row), "unassigned": unassigned, "errors": errors,
                  "excluded_directories": excluded_directories,
                  "files": count, "logical_file_bytes": physical_bytes, "root": root_name, "measured_utc": _now(),
                  "index_version": PRODUCTION_INDEX_VERSION}
        if cache_path is not None:
            # The cache path is unique to this launch. It is a filesystem
            # observation, never authority to claim object identity or scope.
            stream_json(cache_path, result)
        _PRODUCTION_CACHE[key] = result
        return result
    finally:
        if cache_lock is not None:
            cache_lock.close()
        _PRODUCTION_LOCK.release()


class _Checkpoint:
    def __init__(self, workspace, store=None):
        Path(workspace).mkdir(parents=True, exist_ok=True)
        self.workspace = Path(workspace)
        self.store = store or SQLiteStore(self.workspace / ("decoded-cache-" + uuid.uuid4().hex + ".sqlite"))
        self.loaded = self.store.mapping("decoded-cache-values")
        self.database = sqlite3.connect(str(Path(workspace) / "artifact-checkpoints.sqlite"), timeout=60)
        self.database.execute("PRAGMA journal_mode=WAL")
        self.database.execute("CREATE TABLE IF NOT EXISTS profiles (asset_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, result TEXT NOT NULL)")
        self.database.execute("CREATE TABLE IF NOT EXISTS documents (path TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, result TEXT NOT NULL)")
        self.pending = 0

    def get(self, table, key, fingerprint):
        column = "path" if table == "documents" else "asset_id"
        cache_key = (table, key, fingerprint)
        if cache_key in self.loaded:
            return self.loaded[cache_key]
        row = self.database.execute(f"SELECT rowid,length(CAST(result AS BLOB)) FROM {table} WHERE {column}=? AND fingerprint=?", (key, fingerprint)).fetchone()
        if row is None:
            return None
        if row[1] <= 65536:
            body = self.database.execute(f"SELECT result FROM {table} WHERE rowid=?", (row[0],)).fetchone()[0]
            value = json.loads(body)
            if table == "documents":
                # Small receipts are read once per metadata pass. Keep their
                # bounded decoded form while walking it, rather than repeatedly
                # decoding packed catalog ancestors for every nested lookup.
                return value
        else:
            with self.database.blobopen(table, "result", row[0], readonly=True) as blob:
                class BlobReader(io.RawIOBase):
                    def readable(self):
                        return True
                    def readinto(self, buffer):
                        body = blob.read(len(buffer))
                        buffer[:len(body)] = body
                        return len(body)
                value = load_json_stream(io.TextIOWrapper(io.BufferedReader(BlobReader()), encoding="utf-8"), self.store)
        self.loaded[cache_key] = value
        return self.loaded[cache_key]

    def put(self, table, key, fingerprint, result):
        column = "path" if table == "documents" else "asset_id"
        with tempfile.TemporaryFile(mode="w+", encoding="utf-8", dir=self.workspace) as temporary:
            stream_json(temporary, result)
            temporary.flush()
            size = os.fstat(temporary.fileno()).st_size
            self.database.execute(f"INSERT OR REPLACE INTO {table} ({column}, fingerprint, result) VALUES (?, ?, zeroblob(?))", (key, fingerprint, size))
            rowid = self.database.execute(f"SELECT rowid FROM {table} WHERE {column}=?", (key,)).fetchone()[0]
            temporary.seek(0)
            with self.database.blobopen(table, "result", rowid) as blob:
                while True:
                    chunk = temporary.read(16384)
                    if not chunk:
                        break
                    blob.write(chunk.encode("utf-8"))
        self.loaded[(table, key, fingerprint)] = result
        self.pending += 1
        if self.pending >= 32:
            self.database.commit()
            self.pending = 0

    def close(self):
        self.database.commit()
        self.database.close()
        self.store.commit()
        self.store.close()


def _cached_document(path, checkpoints, maximum=0, budget=None):
    stat = path.stat()
    fingerprint = _identity(VERSION, stat.st_size, stat.st_mtime_ns, maximum)
    saved = checkpoints.get("documents", str(path), fingerprint)
    if saved is None and not maximum:
        # Old successful metadata documents were complete parses; their former
        # ceiling did not change the content and need not trigger another read.
        saved = checkpoints.get("documents", str(path), _identity(VERSION, stat.st_size, stat.st_mtime_ns, 16 * 1024 ** 2))
    if saved is not None:
        return saved["document"], 0
    with native_readers.open_binary(path) as stream:
        counter = native_readers.CountingReader(stream, budget)
        buffered = io.BufferedReader(counter)
        if maximum and maximum > 0:
            underlying_buffered = buffered
            class LimitedMetadata(io.RawIOBase):
                def __init__(self):
                    self.read_bytes = 0
                def readable(self):
                    return True
                def readinto(self, target):
                    body = underlying_buffered.read(min(len(target), maximum - self.read_bytes + 1))
                    self.read_bytes += len(body)
                    if self.read_bytes > maximum:
                        raise MetadataLimit(f"Required metadata exceeds the explicit {maximum:,}-byte ceiling: {path}")
                    target[:len(body)] = body
                    return len(body)
            buffered = io.BufferedReader(LimitedMetadata())
        document = load_json_stream(io.TextIOWrapper(buffered, encoding="utf-8-sig"), checkpoints.store)
        size = counter.bytes_read
    checkpoints.put("documents", str(path), fingerprint, {"document": document})
    return document, size


def inventory_source(repository, snapshot, source, production_root, workspace, emit, cancelled):
    repository, workspace = Path(repository), Path(workspace)
    row = int(source["row"])
    row_root = repository / "snapshots" / snapshot / f"row_{row:02d}"
    manifest_path = row_root / "manifest.json"
    result = {**source, "snapshot": snapshot, "inventory_version": VERSION, "assets": [], "tables": [], "schemas": [], "fields": [],
              "issues": [], "metrics": {}, "evidence": list(source.get("evidence", [])), "inventoried_utc": _now()}
    _check(cancelled)
    if not manifest_path.is_file():
        if source.get("collection_state") == "Excluded from first version":
            result["issues"].append(_issue(row, "source_limitation", "Excluded source has no snapshot manifest; preserve its collection disposition.", result["evidence"]))
            result["metrics"] = {"assets_total": 0, "assets_profiled": 0, "tables_described": 0, "schemas_described": 0, "fields_described": 0}
            return result
        raise FileNotFoundError(f"Selected source manifest is missing: {manifest_path}")
    with manifest_path.open(encoding="utf-8") as stream:
        manifest = json.load(stream)
    if not isinstance(manifest, Mapping):
        raise ValueError(f"Source manifest is not a JSON object: {manifest_path}")
    manifest_reference = str(manifest_path.relative_to(repository))
    result["evidence"].append(manifest_reference)
    assets, by_name, raw_entries = {}, defaultdict(list), {}
    metadata_bytes = 0

    def add(name, metadata, collection, registered=True):
        if not isinstance(name, str) or not name:
            raise ValueError(f"Manifest contains an unnamed {collection} item")
        normalized = name.replace("\\", "/")
        identifier = f"row-{row:02d}-asset-{_identity(normalized)}"
        metadata = metadata if isinstance(metadata, Mapping) else {}
        existing = assets.get(normalized)
        size = next((_nonnegative_int(metadata[key]) for key in ("file_bytes", "size_bytes", "bytes", "size") if _nonnegative_int(metadata.get(key)) is not None), None)
        digest = metadata.get("sha256") if _SHA256.fullmatch(str(metadata.get("sha256", ""))) else None
        role = _role(normalized, collection, metadata)
        product_id, product_label = _product(row, normalized, metadata)
        if existing is None:
            existing = {"asset_id": identifier, "path": normalized, "role": role, "format": _format(normalized),
                        "size_bytes": size, "size_evidence": "Recorded" if size is not None else "Unknown", "sha256": digest,
                        "locations": [], "location_details": [], "product_id": product_id, "product_label": product_label,
                        "edition": _edition(normalized, metadata), "edition_evidence": "Recorded metadata" if any(metadata.get(key) is not None for key in ("edition", "release", "year", "observation_date", "observation_period")) else "Filename hint; not observation period",
                        "product_grouping_evidence": "Recorded product/family" if any(metadata.get(key) is not None for key in ("product", "product_name", "dataset_id", "family")) else "Heuristic physical-object grouping; not an asserted scientific product",
                        "role_evidence": "Manifest collection" if collection in {"external_originals", "external_derived", "split_originals", "split_release_originals"} else "Filename/format classification pending receipt enrichment",
                        "registered": registered, "acquired": registered,
                        "logical_original": role == "original", "evidence": [manifest_reference] if registered else [],
                        "metadata": _compact_metadata(metadata), "metadata_documents": [], "manifest_collections": [collection]}
            existing["evidence_reference"] = str(PurePosixPath("snapshots") / snapshot / f"row_{row:02d}" / normalized) if registered else normalized
            assets[normalized] = existing
            by_name[PurePosixPath(normalized).name].append(existing)
        else:
            if collection not in existing["manifest_collections"]:
                existing["manifest_collections"].append(collection)
            if digest and existing.get("sha256") and digest != existing["sha256"]:
                result["issues"].append(_issue(row, "execution", f"Conflicting registered digests for {normalized}", [manifest_reference], "Resolve the manifest identity conflict.", "error"))
            if digest:
                existing["sha256"] = digest
            if size is not None and existing["size_bytes"] is None:
                existing.update(size_bytes=size, size_evidence="Recorded")
            existing["metadata"].update(_compact_metadata(metadata))
            if collection in {"external_originals", "external_derived", "split_originals", "split_release_originals"}:
                existing["role"] = role
                existing["logical_original"] = role == "original"
        local = _safe_local(row_root, normalized)
        if local is not None and local.is_file():
            stat = local.stat()
            location = str(local)
            if location not in existing["locations"]:
                existing["locations"].append(location)
                existing["location_details"].append({"path": location, "kind": "repository", "size_bytes": stat.st_size,
                                                       "device": stat.st_dev, "inode": stat.st_ino})
            if size is not None and size != stat.st_size:
                result["issues"].append(_issue(row, "execution", f"Local size differs from the receipt for {normalized}: {stat.st_size:,} versus {size:,} bytes", [manifest_reference, location], "Resolve the specific file/receipt mismatch; retain both observations.", "error"))
                existing["recorded_size_bytes"] = size
            existing.update(size_bytes=stat.st_size, size_evidence="Measured", local_path=location, local_mtime_ns=stat.st_mtime_ns, acquired=True)
        for key in ("asset_url", "download_url", "browser_download_url", "drive_url", "url"):
            address = metadata.get(key)
            if isinstance(address, str) and address.startswith(("https://", "http://")) and address not in existing["locations"]:
                existing["locations"].append(address)
                existing["location_details"].append({"path": address, "kind": "registered_remote", "size_bytes": size})
        if metadata.get("drive_file_id"):
            address = f"https://drive.google.com/file/d/{metadata['drive_file_id']}/view"
            if address not in existing["locations"]:
                existing["locations"].append(address)
                existing["location_details"].append({"path": address, "kind": "registered_drive", "size_bytes": size})
        if metadata.get("source_address"):
            existing["source_address"] = metadata["source_address"]
        if collection in {"split_originals", "split_release_originals"}:
            existing["logical_original"] = True
            existing["storage_role"] = "split_logical_original"
        raw_entries[normalized] = {**raw_entries.get(normalized, {}), **metadata}
        return existing

    for collection in ("files", "external_originals", "external_derived", "split_originals", "split_release_originals"):
        for index, (name, metadata) in enumerate(_manifest_entries(manifest.get(collection, {}))):
            _check(cancelled)
            add(name, metadata, collection)
            if index % 250 == 0:
                _emit(emit, f"Row {row}: inventory {len(assets):,} registered objects", artifact=name, operation="inventory", done=len(assets), total=None, unit="assets")

    checkpoints = _Checkpoint(workspace)
    try:
        # Parse only compact metadata here; comprehensive schema extraction is the
        # next stage and reuses this persistent document cache.
        for index, asset in enumerate(list(assets.values())):
            _check(cancelled)
            if asset["role"] != "metadata" or asset["format"] not in {"json", "json.gz"} or not asset.get("local_path"):
                continue
            if not re.search(r"sidecar|reassembly|manifest|receipt|descriptor|native.reader", asset["path"], re.I):
                continue
            path = Path(asset["local_path"])
            try:
                document, read_bytes = _cached_document(path, checkpoints)
                metadata_bytes += read_bytes
            except MetadataLimit as error:
                result["issues"].append(_issue(row, "representation", str(error), [asset["path"]], "Read the relevant metadata section with a bounded format-specific reader."))
                continue
            except (OSError, UnicodeError, json.JSONDecodeError) as error:
                result["issues"].append(_error_issue(row, error, [str(path)]))
                continue
            if not isinstance(document, Mapping):
                continue
            inferred_name = re.sub(r"\.(?:sidecar|receipt)\.json(?:\.gz)?$", "", asset["path"])
            target = assets.get(inferred_name) if inferred_name != asset["path"] else None
            if target is None and inferred_name != asset["path"]:
                matching = by_name.get(PurePosixPath(inferred_name).name, [])
                if len(matching) == 1:
                    target = matching[0]
            raw_name = next((document.get(key) for key in ("source_file", "original_file_name", "file_name", "filename") if isinstance(document.get(key), str)), None)
            if target is None and raw_name:
                target = assets.get(raw_name) or assets.get(str(PurePosixPath(asset["path"]).parent / raw_name))
                matches = by_name.get(PurePosixPath(raw_name).name, [])
                if target is None and len(matches) == 1:
                    target = matches[0]
            if target is None and inferred_name != asset["path"]:
                # A sidecar can be the sole retained registration of a split
                # original. Its existence is evidence of that logical object.
                target = add(inferred_name, document, "sidecar_logical_original", registered=asset["registered"])
                target["evidence"].append(asset["path"])
                target["storage_role"] = "sidecar_registered_original"
            if target:
                target["metadata"].update(_compact_metadata(document))
                target["metadata_documents"].append(asset["local_path"])
                target["evidence"].append(asset["path"])
                raw_entries[target["path"]].update(document)
                for key in ("file_bytes", "size_bytes", "bytes"):
                    size = _nonnegative_int(document.get(key))
                    if size is not None and target["size_bytes"] is None:
                        target.update(size_bytes=size, size_evidence="Recorded")
                        break
                if not target.get("sha256") and _SHA256.fullmatch(str(document.get("sha256", ""))):
                    target["sha256"] = document["sha256"]
                target["edition"] = _edition(target["path"], document)
                if any(document.get(key) is not None for key in ("edition", "release", "year", "observation_date", "observation_period")):
                    target["edition_evidence"] = "Recorded metadata; see separate observation/release coverage fields"
                if target["role"] == "unclassified":
                    inferred_role = _role(target["path"], metadata=document)
                    if inferred_role != "unclassified":
                        target.update(role=inferred_role, logical_original=inferred_role == "original", role_evidence="Retained provenance sidecar: " + asset["path"])
                for key in ("asset_url", "download_url", "browser_download_url"):
                    address = document.get(key)
                    if isinstance(address, str) and address.startswith(("http://", "https://")) and address not in target["locations"]:
                        target["locations"].append(address)
                        target["location_details"].append({"path": address, "kind": "registered_remote", "size_bytes": target["size_bytes"]})
            if index % 100 == 0:
                _emit(emit, f"Row {row}: reusing provenance and native metadata", artifact=asset["path"], operation="metadata inventory", done=index, total=len(assets), unit="assets")
    finally:
        checkpoints.close()

    # Link split logical originals and transport objects without adding their
    # bytes twice. Lists and dictionaries are both used by existing collectors.
    for name, metadata in list(raw_entries.items()):
        ordered = metadata.get("ordered_assets") or metadata.get("parts")
        if not ordered:
            continue
        parent = assets[name]
        if isinstance(ordered, Mapping):
            parts = list(ordered.items())
        elif isinstance(ordered, (list, tuple, DiskSequence, CombinedSequence)):
            parts = [(item if isinstance(item, str) else next((item.get(key) for key in ("file_name", "filename", "name", "path", "key") if item.get(key)), ""), item if isinstance(item, Mapping) else {}) for item in ordered]
        else:
            continue
        original_parts = parent.get("storage_role") == "split_logical_original" or bool(metadata.get("reassembly") or metadata.get("reassembly_record") or metadata.get("original_file_name"))
        ordered_ids = []
        for part_name, part_metadata in parts:
            if not part_name:
                continue
            part = assets.get(part_name) or assets.get(str(PurePosixPath(name).parent / part_name))
            if part is None:
                candidates = by_name.get(PurePosixPath(part_name).name, [])
                part = candidates[0] if len(candidates) == 1 else add(str(PurePosixPath(name).parent / part_name), part_metadata, "nested_parts")
            if part is parent:
                continue
            is_transport = original_parts or bool(_PART.search(part_name))
            if is_transport:
                part.update(role="transport_part", logical_original=False, parent_asset_id=parent["asset_id"], logical_original_id=parent["asset_id"])
                parent["logical_original"] = True
                parent["role"] = "original"
                parent["storage_role"] = "split_logical_original"
            else:
                part["logical_table_metadata_id"] = parent["asset_id"]
            ordered_ids.append(part["asset_id"])
        if ordered_ids:
            parent["ordered_assets"] = ordered_ids

    production = _production_index(production_root, emit, cancelled)
    matched_production = set()
    for index, asset in enumerate(list(assets.values())):
        _check(cancelled)
        details = raw_entries.get(asset["path"], {})
        explicit_paths = [details.get(key) for key in ("staging_path", "source_path", "local_path") if isinstance(details.get(key), str)]
        for explicit in explicit_paths:
            candidate = Path(explicit)
            if not candidate.is_absolute():
                candidate = Path(production_root) / candidate
            try:
                candidate = candidate.resolve()
                if not candidate.is_relative_to(Path(production_root).resolve()) or not candidate.is_file():
                    continue
                stat = candidate.stat()
                if asset["size_bytes"] is not None and asset["size_bytes"] != stat.st_size:
                    result["issues"].append(_issue(row, "execution", f"Staging path size disagrees with registered object {asset['path']}", [str(candidate), *asset["evidence"]], "Resolve this staging/receipt mismatch before using it.", "error"))
                    continue
                if str(candidate) not in asset["locations"]:
                    asset["locations"].append(str(candidate))
                    asset["location_details"].append({"path": str(candidate), "kind": "recorded_staging", "size_bytes": stat.st_size, "device": stat.st_dev, "inode": stat.st_ino})
                asset.setdefault("local_path", str(candidate))
                asset.setdefault("local_mtime_ns", stat.st_mtime_ns)
                if asset["size_bytes"] is None:
                    asset.update(size_bytes=stat.st_size, size_evidence="Measured")
                matched_production.add(str(candidate))
            except OSError as error:
                result["issues"].append(_error_issue(row, error, [str(candidate)]))
        candidates = production["by_name"].get(PurePosixPath(asset["path"]).name, [])
        possible = [item for item in candidates if item["row_hint"] in (None, row) and (asset["size_bytes"] is None or item["size_bytes"] == asset["size_bytes"])]
        possible = [item for item in possible if item["path"] not in asset["locations"]]
        if possible:
            asset["candidate_locations"] = [{"path": item["path"], "size_bytes": item["size_bytes"], "identity": "unconfirmed name/size match"} for item in possible]
        if index % 500 == 0:
            _emit(emit, f"Row {row}: reconciling registered and private locations", artifact=asset["path"], operation="location reconciliation", done=index, total=len(assets), unit="assets")
    # Private files are inventory objects in their own right until receipt or
    # inode evidence establishes a copy. Name/size similarity never deduplicates.
    for item in production["by_row"].get(row, []):
        if item["path"] in matched_production:
            continue
        path = Path(item["path"])
        relative = str(path.relative_to(Path(production_root).resolve()))
        asset = add("private-production/" + relative, {}, "private_production", registered=False)
        asset.update(size_bytes=item["size_bytes"], size_evidence="Measured", local_path=item["path"], local_mtime_ns=item["mtime_ns"],
                     locations=[item["path"]], location_details=[{**item, "kind": "private_production"}], acquired=True,
                     registration_state="unregistered private output", evidence=[item["path"]])
        # A private copy is counted in physical footprint, not silently as an
        # additional approved original or study-period product.
        asset["logical_original"] = False
        asset["storage_role"] = "unregistered_private_output"
        if re.search(r"(?:failed|failure|\.part$|\.partial$|\.lock$|\.log$|traceback|/logs/|/state/|/control/)", relative, re.I) or asset["role"] == "metadata":
            asset["acquired"] = False
            asset["storage_role"] = "private_control_or_unfinished_output"
        _refine_asset_disposition(asset)
    if row == 1:
        result["unassigned_production_assets"] = [{"path": item["path"], "size_bytes": item["size_bytes"], "size_evidence": "Measured",
                                                    "device": item["device"], "inode": item["inode"], "source_row": None,
                                                    "reason": "Source ownership not established by path or registered staging provenance"} for item in production["unassigned"] if item["path"] not in matched_production]
        result["production_inventory_summary"] = {key: production[key] for key in ("root", "files", "logical_file_bytes", "measured_utc", "errors", "excluded_directories")}
        for error in production["errors"]:
            result["issues"].append(_issue(row, "execution", f"Production inventory: {error['error']}", [error["path"]], "Restore access and resume the filesystem inventory.", "error"))
    result["assets"] = sorted(assets.values(), key=lambda value: value["path"])
    if source.get("collection_state") == "Excluded from first version":
        for asset in result["assets"]:
            asset.update(acquired=False, logical_original=False, scientific_scope="exclusion/access evidence only")
            if asset["role"] == "unclassified":
                asset["role"] = "metadata"
    products = {}
    for asset in result["assets"]:
        if asset["role"] in {"metadata", "documentation", "transport_part"} or not asset["registered"]:
            continue
        product = products.setdefault(asset["product_id"], {"product_id": asset["product_id"], "label": asset["product_label"], "grouping_evidence": asset["product_grouping_evidence"], "editions": set(), "asset_count": 0})
        product["asset_count"] += 1
        if asset["edition"]:
            product["editions"].add(asset["edition"])
    result["products"] = [{**value, "editions": sorted(value["editions"])} for value in products.values()]
    result["product_inventory_scope"] = "Registered payload-object groups; filename-derived groups remain provisional, not asserted scientific products"
    result["metrics"] = {"assets_total": len(assets), "assets_profiled": 0, "tables_described": 0, "schemas_described": 0, "fields_described": 0,
                         "products_total": len(products), "registered_assets": sum(item["registered"] for item in assets.values()),
                         "local_assets": sum(bool(item.get("local_path")) for item in assets.values()), "inventory_metadata_bytes_read": metadata_bytes,
                         "assets_with_recorded_or_measured_size": sum(item["size_bytes"] is not None for item in assets.values())}
    return result


def _normalise_fields(value, evidence):
    storage = getattr(value, "store", None)
    if isinstance(value, Mapping):
        if isinstance(value.get("properties"), Mapping):
            return _normalise_fields(value["properties"], evidence)
        for container in ("fields", "columns", "field_names", "headers", "header", "fieldnames", "column_names"):
            if container in value and isinstance(value[container], (Mapping, list, tuple, DiskSequence, CombinedSequence)):
                return _normalise_fields(value[container], evidence)
        entries = storage.sequence("normalised-input-" + uuid.uuid4().hex) if storage else []
        for key, item in value.items():
            detail = item if isinstance(item, Mapping) else {"data_type": item} if isinstance(item, str) and re.fullmatch(r"(?i)(?:string|text|str|bool|boolean|int\d*|integer|float\d*|double|decimal|date|datetime|timestamp|binary|object)", item) else {"description": item}
            entries.append({"name": key, **detail})
    elif isinstance(value, (list, tuple, DiskSequence, CombinedSequence)):
        entries = value
    else:
        return []
    fields = storage.sequence("normalised-fields-" + uuid.uuid4().hex) if storage else []
    for index, item in enumerate(entries):
        if isinstance(item, str):
            item = {"name": item}
        elif isinstance(item, (list, tuple, DiskSequence, CombinedSequence)) and item and isinstance(item[0], str):
            item = {"name": item[0], "start": item[1], "end": item[2]} if len(item) > 2 and isinstance(item[1], int) and isinstance(item[2], int) else {"name": item[0], "data_type": item[1] if len(item) > 1 else None}
        if not isinstance(item, Mapping):
            continue
        name = next((item.get(key) for key in ("fieldName", "field_name", "variable", "name", "field", "column", "column_name", "varname", "id", "label") if isinstance(item.get(key), str)), None)
        if name is None:
            continue
        field = {"name": name, "data_type": item.get("data_type") or item.get("dataTypeName") or item.get("type") or item.get("dtype"),
                 "description": item.get("description") or item.get("field_description") or item.get("definition") or item.get("label"),
                 "unit": item.get("unit") or item.get("units"), "role": item.get("role") or "unspecified",
                 "special_values": item.get("special_values") or item.get("missing_values") or item.get("codes") or {},
                 "evidence": list(evidence), "position": index}
        for key in ("concept", "universe", "categories", "max_length", "start", "end", "width", "offset", "source_markers", "denominator", "flag_for", "uncertainty_for", "nullable", "precision", "scale", "notes", "note"):
            if item.get(key) is not None:
                field[key] = item[key]
        fields.append(field)
    occurrences = storage.mapping("normalised-name-counts-" + uuid.uuid4().hex) if storage else Counter()
    for field in fields:
        occurrences[field["name"]] = occurrences.get(field["name"], 0) + 1
    for field in fields:
        if occurrences[field["name"]] > 1:
            field["duplicate_name"] = True
    return fields


def _cms_qies_members(document, evidence, cancelled):
    """Decode the complete, collector-validated API page catalog, not a sample."""
    collector = document.get("collector")
    if not isinstance(collector, Mapping) or collector.get("version") != "2026-12-cms-qies-api-1" or collector.get("path") != "adapters/cms_qies_collection_finish.py":
        return
    bundle, pages = document.get("bundle"), document.get("pages")
    if (document.get("source_row") != 29 or document.get("status") != "complete"
            or not isinstance(bundle, Mapping) or not isinstance(bundle.get("file_name"), str)
            or not _SHA256.fullmatch(str(bundle.get("sha256", "")))
            or not bundle.get("dataset_uuid") or bundle.get("dataset_uuid") != document.get("dataset_uuid")
            or not isinstance(pages, (list, tuple, DiskSequence, CombinedSequence)) or not pages):
        return
    fields = _normalise_fields(document.get("fields"), evidence)
    if not fields or not _recorded_schema_complete({"format": "zip"}, document, document):
        return
    total = 0
    for index, page in enumerate(pages, 1):
        _check(cancelled)
        if not isinstance(page, Mapping) or page.get("file") != f"pages/page-{index:05d}.json.gz" or page.get("offset") != total:
            return
        count = _nonnegative_int(page.get("records"))
        if not count or not _SHA256.fullmatch(str(page.get("sha256", ""))):
            return
        total += count
    if total != _nonnegative_int(document.get("records")) or total != _nonnegative_int(document.get("expected_records")):
        return
    for page in pages:
        _check(cancelled)
        yield page["file"], {**_coverage(document), "records": page["records"],
                             "file_name": bundle["file_name"], "sha256": bundle["sha256"],
                             "cms_qies_bundle": True,
                             "validation": document.get("validation"),
                             "coverage": {"bundle_records_by_state": document.get("records_by_state"),
                                          "time_interpretation": document.get("time_interpretation")}}, fields


def _document_nodes(document, evidence, limit=0):
    """Yield schema-bearing metadata nodes, never scalar data-record arrays."""
    visited = 0
    def walk(node, label):
        nonlocal visited
        visited += 1
        if limit and visited > limit:
            raise MetadataLimit("Metadata structural-node allowance exceeded")
        if isinstance(node, (list, tuple, DiskSequence, CombinedSequence)):
            for index, child in enumerate(node):
                if isinstance(child, (Mapping, list, tuple, DiskSequence, CombinedSequence)):
                    yield from walk(child, str(index))
            return
        if not isinstance(node, Mapping):
            return
        fields = []
        for key in _FIELD_KEYS:
            fields = _normalise_fields(node.get(key), evidence)
            if fields:
                break
        if fields:
            labels = node.get("labels")
            if isinstance(labels, (list, tuple, DiskSequence, CombinedSequence)) and len(labels) == len(fields):
                for field, description in zip(fields, labels):
                    if description is not None and not field["description"]:
                        field["description"] = str(description)
            yield label, node, fields
        # Native fixed-width records can expose [name,start,end] tuples under a
        # layout. Field definitions remain documented even without data bytes.
        for key, value in node.items():
            if key in _FIELD_KEYS or key in {"files", "external_originals", "external_derived", "evidence", "attempts", "records", "data", "rows", "features"}:
                continue
            if isinstance(value, Mapping):
                if key in {"tables", "profiles", "partitions", "sequences", "products", "members"}:
                    for name, child in value.items():
                        if isinstance(child, Mapping):
                            yield from walk(child, str(name))
                else:
                    yield from walk(value, f"{label}/{key}" if label else key)
            elif isinstance(value, (list, tuple, DiskSequence, CombinedSequence)) and key in {"tables", "profiles", "partitions", "products"}:
                for index, child in enumerate(value):
                    if isinstance(child, Mapping):
                        yield from walk(child, str(child.get("path") or child.get("name") or index))
    yield from walk(document, "")


def _count(document):
    for key in _COUNT_KEYS:
        count = _nonnegative_int(document.get(key))
        if count is not None:
            return count
    pages = document.get("pages")
    if isinstance(pages, (list, tuple, DiskSequence, CombinedSequence)) and pages and all(isinstance(page, Mapping) and _nonnegative_int(page.get("rows")) is not None and (page.get("file") is not None or page.get("offset") is not None) for page in pages):
        identities = [str(page.get("file") if page.get("file") is not None else page["offset"]) for page in pages]
        if len(identities) == len(set(identities)):
            return sum(_nonnegative_int(page["rows"]) for page in pages)
    return None


def _recorded_schema_complete(target, node, document):
    """Recorded positional layouts differ from field names observed in samples."""
    documents = [value for value in (document, node) if isinstance(value, Mapping)]
    for value in documents:
        if any(value.get(key) is False for key in ("schema_complete", "complete_schema", "fields_complete")):
            return False
        if value.get("fields_from_sample") or value.get("schema_from_sample"):
            return False
        schema_scope = str(value.get("schema_scope", "")).lower()
        if "sample" in schema_scope or "prefix" in schema_scope:
            return False
    if target["format"] in {"json", "json.gz", "geojson", "geojson.gz", "jsonl", "jsonl.gz", "ndjson", "ndjson.gz"}:
        return any(value.get("schema_complete") is True or value.get("complete_schema") is True or value.get("fields_complete") is True for value in documents)
    return True


def _coverage(document):
    keys = (*_COVERAGE_KEYS, "source_observation_date", "native_geography", "native_time_step", "county_vintage")
    return {key: document[key] for key in keys if key in document and document[key] is not None}


def _candidate_keys(fields, document=None):
    document = document or {}
    explicit = document.get("keys") or document.get("primary_key") or document.get("key_fields")
    if isinstance(explicit, str):
        explicit = [explicit]
    if isinstance(explicit, (list, tuple, DiskSequence, CombinedSequence)) and all(isinstance(value, str) for value in explicit):
        return [{"fields": explicit, "status": "recorded", "uniqueness": "not independently rechecked"}]
    candidates = [field["name"] for field in fields if re.search(r"(?:^|_)(?:id|code|fips|geoid|npi|county|year|month|date|state|zip|zcta)(?:$|_)|^geoid|^npi$|^prscrbr_npi$", field["name"], re.I)]
    return [{"fields": candidates, "status": "candidate_from_field_names", "uniqueness": "unverified"}] if candidates else []


def _schema(row, fields, evidence, method="Recorded"):
    storage = getattr(fields, "store", None)
    normalized = storage.sequence("schema-fields-" + uuid.uuid4().hex) if storage else []
    for field in fields:
        definition = {key: value for key, value in field.items() if key not in {"evidence", "position", "sample", "field_id", "schema_ids"}}
        if field.get("duplicate_name"):
            definition["position"] = field.get("position")
        field_id = f"row-{row:02d}-field-{_identity(definition)}"
        normalized.append({**field, "field_id": field_id})
    if storage:
        identifiers = storage.sequence("schema-identifiers-" + uuid.uuid4().hex)
        identifiers.extend(field["field_id"] for field in normalized)
    else:
        identifiers = [field["field_id"] for field in normalized]
    schema_id = f"row-{row:02d}-schema-{_identity(identifiers)}"
    return {"schema_id": schema_id, "fields": normalized, "evidence": list(evidence), "evidence_class": method}


def _table(row, asset, schema, label, count, method, document=None, evidence=None):
    document = document or {}
    table = {"table_id": f"row-{row:02d}-table-{_identity(asset['asset_id'], label)}", "asset_id": asset["asset_id"],
            "product_id": asset["product_id"], "edition": asset.get("edition"), "name": label or asset["path"],
            "format": asset["format"], "row_count": count, "row_count_evidence": method if count is not None else "Unknown",
            "row_count_scope": "Records represented by this table/descriptor; not unique observations across artifacts",
            "schema_id": schema["schema_id"], "schema_evidence": schema["evidence_class"],
            "grain": document.get("grain") or document.get("observation_unit") or document.get("unit_of_observation") or document.get("native_geography") or "Unspecified in retained metadata",
            "keys": _candidate_keys(schema["fields"], document), "coverage": _coverage({**asset.get("metadata", {}), **document}),
            "evidence": list(evidence or schema["evidence"])}
    for key in ("validation", "key_values", "key_summaries", "coverage_summary", "uniqueness", "missingness", "suppression", "nonnumeric_markers", "native_geoid_prefixes", "categories", "ranges"):
        value = document.get(key, asset.get("metadata", {}).get(key))
        if value is not None:
            table[key] = value
    return table


def _payload_bytes(path, limit, budget):
    limit = max(1, int(limit))
    compressed = path.name.lower().endswith((".gz", ".bz2", ".xz"))
    reservation = limit + 1 if compressed else min(path.stat().st_size, limit + 1)
    if budget and not budget.reserve(reservation):
        raise MetadataLimit("Shared profile read allowance exhausted; retained metadata remains available")
    opener = gzip.open if path.name.lower().endswith(".gz") else bz2.open if path.name.lower().endswith(".bz2") else lzma.open if path.name.lower().endswith(".xz") else open
    try:
        with opener(path, "rb") as stream:
            payload = stream.read(limit + 1)
    except Exception:
        if budget:
            budget.record(reservation)
        raise
    if budget:
        budget.record(len(payload))
    complete = len(payload) <= limit
    return payload[:limit], complete, len(payload)


def _decode(payload):
    try:
        return payload.decode("utf-8-sig"), "utf-8-sig"
    except UnicodeDecodeError:
        # A reversible byte-to-codepoint interpretation is recorded, not a
        # claim that the publisher specified this encoding.
        return payload.decode("latin-1"), "latin-1 (reversible fallback; publisher encoding unverified)"


def _ensure_csv_field_limit(text_characters):
    """Permit a field as large as the text already admitted by the byte budget.

    csv's field limit is process-wide. Increase it monotonically so concurrent
    small-file readers cannot restore the 128 KiB default during a GIS read.
    This does not increase acquisition, decompression, or sample allowances.
    """
    required = max(1, int(text_characters))
    with _CSV_FIELD_LIMIT_LOCK:
        if csv.field_size_limit() < required:
            csv.field_size_limit(required)


def _field_samples(fields, rows):
    summaries = []
    for index, field in enumerate(fields):
        values = [row[index] for row in rows if index < len(row)]
        tokens = Counter(values)
        nonempty = [value for value in values if value != ""]
        integer = bool(nonempty) and all(re.fullmatch(r"[+-]?\d+", value) for value in nonempty)
        numeric = bool(nonempty) and all(re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", value) for value in nonempty)
        summaries.append({"name": field["name"], "sample_rows": len(values), "empty_string_count": tokens.get("", 0),
                          "distinct_values_in_sample": len(tokens), "observed_text_pattern": "integer-like" if integer else "numeric-like" if numeric else "text",
                          "observed_special_tokens": {value: tokens[value] for value in tokens if value.strip().lower() in {"", "na", "n/a", "null", "none", "suppressed", "missing", "unavailable", "-", ".", "*", "**", "***", "n"}},
                          "semantic_interpretation": "No missingness or suppression meaning inferred from spelling"})
    return summaries


def _text_table(path, asset, options, budget):
    return native_readers.text_profile(path, asset, options, budget, options.get("cancelled"))


def _parquet_profile(path, asset, options, budget):
    size = path.stat().st_size
    if size < 12:
        raise ValueError("Parquet object is shorter than its minimum footer")
    with path.open("rb") as stream:
        stream.seek(-8, os.SEEK_END)
        trailer = stream.read(8)
    if trailer[4:] != b"PAR1":
        raise ValueError("Parquet footer magic is absent")
    footer_size = struct.unpack("<I", trailer[:4])[0]
    allowance = int(options.get("metadata_max_bytes", 0))
    if footer_size + 8 > size:
        raise ValueError("Parquet footer length exceeds its object size")
    if allowance and footer_size > allowance:
        raise MetadataLimit(f"Parquet footer needs {footer_size:,} bytes; bounded allowance is {allowance:,}")
    if budget and not budget.reserve(footer_size + 65536):
        raise MetadataLimit("Shared metadata/profile read allowance exhausted before Parquet footer inspection")
    try:
        import pyarrow.parquet as parquet
    except ImportError:
        interpreter = options.get("parquet_interpreter") or options.get("python")
        # Different virtual environments can invoke symlinks to the same Python
        # binary while providing different packages. Compare invocation paths.
        if not interpreter or os.path.abspath(interpreter) == os.path.abspath(sys.executable):
            raise ReaderUnavailable("pyarrow is unavailable in this interpreter; retain recorded schemas and counts or configure the existing Parquet interpreter")
        program = "import json,sys; import pyarrow.parquet as p; f=p.ParquetFile(sys.argv[1]); print(json.dumps({'row_count':f.metadata.num_rows,'fields':[{'name':x.name,'data_type':str(x.type)} for x in f.schema_arrow],'row_groups':f.metadata.num_row_groups}))"
        completed = subprocess.run([str(interpreter), "-c", program, str(path)], capture_output=True, text=True, timeout=120, check=False)
        if completed.returncode:
            raise RuntimeError("Parquet footer reader failed: " + completed.stderr[-1200:])
        result = json.loads(completed.stdout)
        fields = _normalise_fields(result["fields"], [asset["path"]])
        count, row_groups = result["row_count"], result["row_groups"]
    else:
        source = parquet.ParquetFile(path)
        count, row_groups = source.metadata.num_rows, source.metadata.num_row_groups
        fields = _normalise_fields([{"name": field.name, "data_type": str(field.type)} for field in source.schema_arrow], [asset["path"]])
    if budget:
        budget.record(footer_size + 8)
    return {"fields": fields, "row_count": count, "evidence_class": "Measured", "bytes_read": footer_size + 8,
            "schema_complete": True, "schema_completion_method": "complete Parquet footer",
            "sampling": {"scope": "Parquet footer only", "row_groups": row_groups, "complete_record_count": True}}


def _xlsx_profiles(path, asset, options, budget):
    return native_readers.xlsx_profiles(path, asset, options, budget, options.get("cancelled"))


def _archive_profile(path, asset, options, budget, cancelled):
    return native_readers.archive_profile(path, asset, options, budget, cancelled,
                                         options.get("checkpoints"), options.get("fingerprint"))


def _retained_dictionary_fields(path, asset, options, budget, cancelled):
    """Extract documented variable definitions from explicit dictionary tables.

    Column meanings must be named in a retained header. No field name or source
    meaning is inferred from a free-text paragraph or an arbitrary data value.
    """
    storage = options.get("storage")
    definitions = storage.sequence("dictionary-definitions-" + uuid.uuid4().hex) if storage else []
    headers = {}
    aliases = {"field": "name", "fieldname": "name", "variablename": "name", "variable": "name", "columnname": "name", "column": "name",
               "description": "description", "definition": "description", "fielddescription": "description", "variabledescription": "description", "label": "description",
               "units": "unit", "unit": "unit", "datatype": "data_type", "type": "data_type", "universe": "universe", "denominator": "denominator"}
    def receive(sheet, values):
        normalized = [re.sub(r"[^a-z]", "", str(value).lower()) for value in values]
        detected = {index: aliases[name] for index, name in enumerate(normalized) if name in aliases}
        if "name" in detected.values() and "description" in detected.values():
            headers[sheet] = detected
            return
        header = headers.get(sheet)
        if not header:
            return
        item = {name: values[index] for index, name in header.items() if index < len(values)}
        if item.get("name") and item.get("description"):
            item["name"] = str(item["name"]).strip()
            item["evidence"] = [asset["path"] + "#" + sheet]
            definitions.append(item)
    local = {**options, "dictionary_callback": receive}
    fmt = asset["format"]
    if fmt in {"xlsx", "xlsm"}:
        _, read_bytes = native_readers.xlsx_profiles(path, asset, local, budget, cancelled)
    elif fmt == "xls":
        _, read_bytes = native_readers.xls_profiles(path, asset, local, budget, cancelled)
    else:
        with native_readers.open_binary(path) as binary:
            counter = native_readers.CountingReader(binary, budget, cancelled)
            text = io.TextIOWrapper(io.BufferedReader(counter), encoding="utf-8-sig", errors="replace", newline="")
            reader = csv.reader(text, delimiter="\t" if fmt.startswith("tsv") else ",")
            for values in reader:
                _check(cancelled)
                receive("dictionary", values)
            read_bytes = counter.bytes_read
    return _normalise_fields(definitions, [asset["path"]]), read_bytes


def profile_source(repository, snapshot, record, workspace, options, emit, cancelled):
    repository, workspace = Path(repository), Path(workspace)
    options = dict(options or {})
    options["cancelled"] = cancelled
    options["workspace"] = str(workspace)
    options["emit"] = emit
    storage = SQLiteStore(workspace / ("profile-catalog-" + uuid.uuid4().hex + ".sqlite"))
    options["storage"] = storage
    budget = options.get("probe_budget")
    row = int(record["row"])
    options["source_row"] = row
    # The inventory receipt is immutable. A new disk tree owns B's mutable
    # dispositions; no complete source-sized Python copy is constructed.
    result = storage.clone(record)
    assets = result["assets"]
    result["artifact_disposition_version"] = ARTIFACT_DISPOSITION_VERSION
    from substancenet_census_worker_bls_handoff import originals, link
    handoff = originals(repository, snapshot, row)
    for asset in assets:
        _check(cancelled)
        if handoff:
            link(repository, asset, handoff)
        _refine_asset_disposition(asset)
    # A failed profile can be the seed for an immediate repair retry. Keep A's
    # findings while recomputing B's current failures; resolved B errors must
    # not survive solely because they appeared in the preceding partial run.
    inventory_issues = storage.sequence("inventory-issues")
    inventory_issues.extend(dict(issue) for issue in result.get("inventory_issues", result.get("issues", [])))
    result["inventory_issues"] = inventory_issues
    issues = storage.sequence("issues")
    issues.extend(dict(issue) for issue in inventory_issues)
    tables, schemas, field_definitions = (storage.mapping(name) for name in ("tables", "schemas", "fields"))
    metadata_documents, field_documentation = storage.sequence("metadata-documents"), storage.mapping("field-documentation")
    metadata_pending, pending_assets, completed_assets = storage.mapping("metadata-pending"), storage.mapping("pending-assets"), storage.set("completed-assets")
    checkpoints = _Checkpoint(workspace, storage)
    metadata_bytes, payload_bytes, profiled, native_schema_assets, cached_profiles = 0, 0, 0, storage.set("native-schema-assets"), 0
    assets_by_path, assets_by_name, assets_by_digest = (storage.mapping(name) for name in ("assets-by-path", "assets-by-name", "assets-by-digest"))
    for asset in assets:
        assets_by_path[asset["path"]] = asset
        if asset.get("storage_role") == "private_operational_artifact":
            # A fixture or recovery copy cannot make an otherwise unique
            # registered filename/schema pairing ambiguous.
            continue
        assets_by_name.setdefault(PurePosixPath(asset["path"]).name, []).append(asset)
        if isinstance(asset.get("sha256"), str) and asset["sha256"]:
            assets_by_digest.setdefault(asset["sha256"], []).append(asset)

    def register_schema(fields, evidence, method="Recorded"):
        enriched = storage.sequence("enriched-schema-" + uuid.uuid4().hex)
        for field in fields:
            field = dict(field)
            candidates = field_documentation.get(field["name"], [])
            for key in ("description", "unit", "special_values", "data_type", "role"):
                if not field.get(key) or field.get(key) == "unspecified":
                    values = [candidate[key] for candidate in candidates if candidate.get(key) and candidate.get(key) != "unspecified"]
                    distinct = {json_digest(value): value for value in values}
                    if len(distinct) == 1:
                        field[key] = next(iter(distinct.values()))
                        field["evidence"] = sorted(set(field.get("evidence", []) + [reference for candidate in candidates for reference in candidate.get("evidence", [])]))
            enriched.append(field)
        schema = _schema(row, enriched, evidence, method)
        previous = schemas.get(schema["schema_id"])
        if previous:
            previous["evidence"] = sorted(set(previous["evidence"] + schema["evidence"]))
            return previous
        schemas[schema["schema_id"]] = schema
        for field in schema["fields"]:
            definition = field_definitions.setdefault(field["field_id"], {**field, "source_row": row, "schema_ids": []})
            if schema["schema_id"] not in definition["schema_ids"]:
                definition["schema_ids"].append(schema["schema_id"])
        return schema

    def choose_asset(document, descriptor, label):
        names = [document.get(key) for key in ("source_file", "original_file_name", "file_name", "filename", "path", "table_path", "source") if isinstance(document.get(key), str)]
        if label and any(label.lower().endswith("." + extension) for extension in ("csv", "tsv", "parquet", "jsonl", "csv.gz", "jsonl.gz")):
            names.insert(0, label)
        for name in names:
            target = assets_by_path.get(name) or assets_by_path.get(str(PurePosixPath(descriptor["path"]).parent / name))
            if target:
                return target
            candidates = assets_by_name.get(PurePosixPath(name).name, [])
            if len(candidates) == 1:
                return candidates[0]
        for key in ("source_sha256", "input_sha256", "sha256"):
            digest = document.get(key)
            # Some retained receipts map filenames to digests. Such a mapping
            # is not itself a scalar object identity and cannot index this map.
            if not isinstance(digest, str):
                continue
            candidates = [item for item in assets_by_digest.get(digest, []) if item["role"] != "metadata"]
            if len(candidates) == 1:
                return candidates[0]
        stripped = re.sub(r"\.(?:sidecar|receipt)\.json(?:\.gz)?$", "", descriptor["path"])
        if stripped != descriptor["path"] and stripped in assets_by_path:
            return assets_by_path[stripped]
        return descriptor

    try:
        for asset in assets:
            _check(cancelled)
            if asset.get("storage_role") == "private_operational_artifact":
                continue
            if not asset.get("local_path") or asset["format"] not in {"csv", "tsv", "csv.gz", "tsv.gz", "xlsx", "xlsm", "xls"} or not re.search(r"dictionary|codebook|variables|layout", asset["path"], re.I):
                continue
            path = Path(asset["local_path"])
            fingerprint = _identity(EVIDENCE_VERSION, path.stat().st_size, path.stat().st_mtime_ns, "retained-dictionary")
            cached = checkpoints.get("profiles", asset["asset_id"] + "#dictionary", fingerprint)
            try:
                if cached is None:
                    fields, read_bytes = _retained_dictionary_fields(path, asset, options, budget, cancelled)
                    metadata_bytes += read_bytes
                    cached = {"fields": fields, "complete": True}
                    checkpoints.put("profiles", asset["asset_id"] + "#dictionary", fingerprint, cached)
                for field in cached["fields"]:
                    field_documentation.setdefault(field["name"], []).append(field)
            except InterruptedError:
                raise
            except (MetadataLimit, ReadAllowanceExhausted) as error:
                metadata_pending[asset["asset_id"]] = {"reason": str(error), "kind": "resource"}
                issues.append(_issue(row, "resource", str(error), [asset["path"]], "Resume the retained dictionary read with sufficient allowance.", "pending"))
            except Exception as error:
                raise_memory_error(error)
                metadata_pending[asset["asset_id"]] = {"reason": str(error), "kind": "execution"}
                issues.append(_error_issue(row, error, [asset["path"]]))
        for index, asset in enumerate(assets):
            _check(cancelled)
            if asset["role"] != "metadata" or asset["format"] not in {"json", "json.gz"} or not asset.get("local_path"):
                continue
            try:
                document, read_bytes = _cached_document(Path(asset["local_path"]), checkpoints, int(options.get("metadata_max_bytes", 0)), budget)
                metadata_bytes += read_bytes
                if not isinstance(document, (Mapping, list, tuple, DiskSequence, CombinedSequence)):
                    raise ValueError("Metadata document is not a JSON object or array")
                nodes = storage.sequence("document-nodes-" + uuid.uuid4().hex)
                if row == 29 and isinstance(document, Mapping):
                    nodes.extend(_cms_qies_members(document, [asset["path"]], cancelled))
                if not nodes:
                    nodes.extend(_document_nodes(document, [asset["path"]]))
                if isinstance(document, Mapping) and re.search(r"dictionary|variables|schema|layout", asset["path"], re.I):
                    mapped = storage.mapping("mapped-definitions-" + uuid.uuid4().hex)
                    for name, definition in document.items():
                        if isinstance(definition, Mapping) and any(definition.get(key) is not None for key in ("definition", "description", "field_description", "unit", "units", "codes", "categories")):
                            mapped[name] = definition
                    if mapped:
                        nodes.append(("", {"schema_only": True}, _normalise_fields(mapped, [asset["path"]])))
                # Store nodes once; the full native dictionaries are not copied
                # into each annual data-asset record.
                metadata_documents.append((asset, document, nodes))
                if re.search(r"variables|dictionary|schema|layout", asset["path"], re.I):
                    for _, _, fields in nodes:
                        for field in fields:
                            field_documentation.setdefault(field["name"], []).append(field)
            except (MetadataLimit, ReadAllowanceExhausted) as error:
                metadata_pending[asset["asset_id"]] = {"reason": str(error), "kind": "resource"}
                issues.append(_issue(row, "resource", str(error), [asset["path"]], "Resume the required metadata read with sufficient explicit allowance.", "pending"))
            except (OSError, UnicodeError, ValueError, TypeError) as error:
                metadata_pending[asset["asset_id"]] = {"reason": str(error), "kind": "execution"}
                issues.append(_error_issue(row, error, [asset["path"]]))
            if index % 100 == 0:
                _emit(emit, f"Row {row}: extracting retained schemas and field documentation", artifact=asset["path"], operation="metadata profile", done=index, total=len(assets), unit="assets")

        from substancenet_census_worker_split_text import locate, SplitStream
        split_inputs = {}
        for descriptor, document, nodes in metadata_documents:
            _check(cancelled)
            if isinstance(document, Mapping) and descriptor['path'].endswith('.sidecar.json'):
                target = assets_by_path.get(descriptor['path'].removesuffix('.sidecar.json'))
                if target and not target.get('local_path'):
                    parts = locate(target, descriptor, document, assets_by_path, cancelled)
                    if parts:
                        split_inputs[target['asset_id']] = (descriptor['path'], parts)
            for label, node, fields in nodes:
                schema = register_schema(fields, [descriptor["path"]])
                target = choose_asset({**(_compact_metadata(document) if isinstance(document, Mapping) else {}), **node}, descriptor, label)
                if node.get("cms_qies_bundle") is True and row == 29:
                    if target["format"] != "zip" or target.get("sha256") != node["sha256"] or PurePosixPath(target["path"]).name != node["file_name"]:
                        continue
                    target["recorded_archive_control_members"] = ["pages.json", "statistics-before.json", "statistics-after.json"]
                schema_only = target["asset_id"] == descriptor["asset_id"] and bool(re.search(r"(?:variables|dictionary|schema|layout)\.(?:json|json\.gz)$", descriptor["path"], re.I))
                if schema_only:
                    descriptor.setdefault("described_schema_ids", []).append(schema["schema_id"])
                    continue
                table = _table(row, target, schema, label or target["path"], _count(node), "Recorded", node, [descriptor["path"]])
                if table["row_count"] is None and isinstance(document, Mapping) and len(nodes) == 1:
                    table["row_count"] = _count(document)
                    table["row_count_evidence"] = "Recorded" if table["row_count"] is not None else "Unknown"
                    table["coverage"].update(_coverage(document))
                table["profile_method"] = "retained metadata"
                table["schema_complete"] = _recorded_schema_complete(target, node, document)
                table["evidence_version"] = EVIDENCE_VERSION
                for key in ("validation", "coverage", "key_values", "key_summaries", "unique_keys", "distinct_keys", "uniqueness", "unmatched", "ambiguous", "missingness", "suppression", "nonnumeric_markers", "native_geoid_prefixes", "categories", "ranges"):
                    if key in node:
                        table.setdefault("recorded_evidence", {})[key] = node[key]
                if target["format"] in {"zip", "tar", "tar.gz", "tar.bz2", "tar.xz"} and label:
                    table["archive_member"] = label
                    target.setdefault("recorded_archive_members", []).append(label)
                if label and target["asset_id"] == descriptor["asset_id"]:
                    table["representation_note"] = "Table described by retained metadata; payload ownership remains explicit in its descriptor"
                existing = tables.get(table["table_id"])
                if existing and existing["schema_id"] != table["schema_id"]:
                    table["table_id"] += "-" + _identity(schema["schema_id"])
                tables[table["table_id"]] = table
                if table["schema_complete"]:
                    native_schema_assets.add(target["asset_id"])
                target.setdefault("recorded_table_ids", []).append(table["table_id"])
            if isinstance(document, Mapping) and isinstance(document.get("parts"), (list, tuple, DiskSequence, CombinedSequence)) and nodes:
                # Partition metadata can establish all part schemas/counts from
                # one logical-table descriptor without opening each payload.
                _, node, fields = nodes[0]
                schema = register_schema(fields, [descriptor["path"]])
                for part in document["parts"]:
                    if not isinstance(part, Mapping):
                        continue
                    target = choose_asset(part, descriptor, "")
                    if target["asset_id"] == descriptor["asset_id"]:
                        continue
                    table = _table(row, target, schema, target["path"], _count(part), "Recorded", node, [descriptor["path"]])
                    table["logical_table_metadata_id"] = descriptor["asset_id"]
                    table["profile_method"] = "retained partition schema/count"
                    table["schema_complete"] = _recorded_schema_complete(target, node, document)
                    table["evidence_version"] = EVIDENCE_VERSION
                    tables[table["table_id"]] = table
                    if table["schema_complete"]:
                        native_schema_assets.add(target["asset_id"])

        if row == 56:
            from substancenet_census_worker_lodes_od import FIELDS, SPEC, matches
            schema = None
            for descriptor, document, _ in metadata_documents:
                _check(cancelled)
                path = descriptor['path']
                if not path.endswith('.sidecar.json') or not isinstance(document, Mapping):
                    continue
                target = assets_by_path.get(path.removesuffix('.sidecar.json'))
                if not target or target['asset_id'] in native_schema_assets or not matches(target, document):
                    continue
                if schema is None:
                    schema = register_schema(_normalise_fields(FIELDS, [SPEC]), [SPEC])
                table = _table(row, target, schema, target['path'],
                               _nonnegative_int(document.get('block_pair_records')),
                               'Recorded', document, [path, SPEC])
                table.update(profile_method='publisher LODES 8.5 OD layout and matched sidecar',
                             schema_complete=True, evidence_version=EVIDENCE_VERSION)
                tables[table['table_id']] = table
                target.setdefault('recorded_table_ids', []).append(table['table_id'])
                native_schema_assets.add(target['asset_id'])

        # ACS collectors retain release-specific E/M sequence dictionaries.
        # Apply those exact schemas to matching registered sequence partitions;
        # no inspection of thousands of identically specified payloads is due.
        if row == 47:
            sequence_assets = storage.mapping("sequence-assets")
            for asset in assets:
                match = re.search(r"(?:^|/)(\d{4})/([em])\.csv(?:\.gz)?$", asset["path"], re.I)
                if match:
                    years = _YEAR.findall(asset["path"][:match.start()])
                    period_end = years[-1][1] or years[-1][0] if years else None
                    sequence_assets.setdefault((match[1], match[2].lower(), period_end), []).append(asset)
            for descriptor, document, _ in metadata_documents:
                if not isinstance(document, Mapping) or not isinstance(document.get("sequences"), Mapping):
                    continue
                years = _YEAR.findall(descriptor["path"])
                dictionary_year = years[-1][1] or years[-1][0] if years else None
                if dictionary_year is None:
                    continue
                for sequence, variants in document["sequences"].items():
                    _check(cancelled)
                    if not isinstance(variants, Mapping):
                        continue
                    for kind in ("e", "m"):
                        definition = variants.get(kind)
                        if not isinstance(definition, Mapping):
                            continue
                        fields = _normalise_fields(definition.get("fields"), [descriptor["path"]])
                        labels = definition.get("labels", [])
                        if len(labels) == len(fields):
                            for field, label in zip(fields, labels):
                                field["description"] = str(label) if label is not None else None
                        if not fields:
                            continue
                        schema = register_schema(fields, [descriptor["path"]])
                        for target in sequence_assets.get((str(sequence).zfill(4), kind, dictionary_year), []):
                            table = _table(row, target, schema, target["path"], _count(target.get("metadata", {})), "Recorded", target.get("metadata", {}), [descriptor["path"], *target.get("evidence", [])])
                            table["profile_method"] = "Exact ACS release/sequence/E-M dictionary mapping"
                            table["schema_complete"] = True
                            table["evidence_version"] = EVIDENCE_VERSION
                            table["coverage"]["native_sequence"] = str(sequence).zfill(4)
                            table["coverage"]["native_estimate_margin_variant"] = kind
                            tables[table["table_id"]] = table
                            native_schema_assets.add(target["asset_id"])

        # Every acquired payload has its own evidence disposition. Statistical
        # sampling does not remove files, archive members, or schema variants.
        archive_formats = {"zip", "tar", "tar.gz", "tar.bz2", "tar.xz"}
        text_formats = {"csv", "tsv", "txt", "dat", "asc", "csv.gz", "tsv.gz", "txt.gz", "csv.bz2", "tsv.bz2", "csv.xz", "jsonl", "ndjson", "jsonl.gz", "ndjson.gz"}
        for index, asset in enumerate(assets):
            _check(cancelled)
            if index % 25 == 0:
                _emit(emit, f"Row {row}: native evidence complete for {len(completed_assets):,}/{len(assets):,} assets; examined {index:,}", artifact=asset["path"], operation="native profile", done=len(completed_assets), total=len(assets), unit="assets")
            identifier = asset["asset_id"]
            file_format = asset["format"]
            if native_readers.documentary_name(asset["path"]):
                # Valid A receipts remain reusable; refine a known standalone
                # notice's disposition without repeating the inventory pass.
                asset["role"] = "documentation"
            if identifier in metadata_pending:
                asset["profile_status"] = "required metadata pending"
                pending_assets[identifier] = {"asset_id": identifier, "path": asset["path"], **metadata_pending[identifier], "next_action": "Complete the retained metadata read."}
                continue
            if not asset.get("acquired", True):
                asset["profile_status"] = "non-acquired control or exclusion evidence described"
                completed_assets.add(identifier)
                continue
            if asset["role"] in {"metadata", "documentation", "transport_part"}:
                asset["profile_status"] = "documented metadata" if asset["role"] == "metadata" else "documentary evidence" if asset["role"] == "documentation" else "transport part; logical parent inventoried"
                asset["native_structure"] = {"format": file_format, "role": asset["role"], "evidence": asset.get("evidence", []), "size_bytes": asset.get("size_bytes"), "scope": "retained source evidence; no scientific table inferred"}
                completed_assets.add(identifier)
                continue
            if identifier in native_schema_assets and file_format not in archive_formats:
                asset["profile_status"] = "recorded native schema reused"
                completed_assets.add(identifier)
                continue
            split = split_inputs.get(identifier)
            if not asset.get("local_path") and not split:
                if identifier in native_schema_assets:
                    asset["profile_status"] = "recorded native tables and remote object described"
                    completed_assets.add(identifier)
                    continue
                reason = f"Native structure for acquired remote object {asset['path']} is not linked to a retained reader/schema or confirmed local copy"
                pending_assets[identifier] = {"asset_id": identifier, "path": asset["path"], "reason": reason, "kind": "execution", "next_action": "Resolve the acquired object's existing descriptor or local provenance; repair its reader mapping. Do not bulk reacquire the collection."}
                issues.append(_issue(row, "execution", reason, asset.get("evidence", []), pending_assets[identifier]["next_action"], "error"))
                asset["profile_status"] = "native evidence pending"
                continue
            path = Path(asset["local_path"]) if not split else None
            fingerprint = _identity(EVIDENCE_VERSION, identifier, asset.get("sha256"), asset.get("size_bytes"), asset.get("local_mtime_ns"),
                                    options.get("sample_rows", 1000), options.get("sample_bytes", 2 * 1024 ** 2))
            if split:
                fingerprint = _identity(fingerprint, split)
                asset['split_profile_evidence'] = split[0]
            saved = checkpoints.get("profiles", identifier, fingerprint)
            if saved is None and not split and file_format in {"csv", "tsv", "csv.gz", "tsv.gz", "csv.bz2", "tsv.bz2", "csv.xz", "parquet"}:
                # Complete positional headers and complete Parquet footers are
                # reusable. Old JSON/workbook/archive samples cannot establish
                # all field variants or members and therefore are re-inspected.
                for old_maximum in (16 * 1024 ** 2, options.get("metadata_max_bytes", 0)):
                    legacy = _identity(VERSION, identifier, asset.get("sha256"), asset.get("size_bytes"), asset.get("local_mtime_ns"), options.get("sample_rows", 1000), options.get("sample_bytes", 2 * 1024 ** 2), old_maximum)
                    candidate = checkpoints.get("profiles", identifier, legacy)
                    if candidate and candidate.get("status") == "complete" and candidate.get("profiles") and all(profile.get("fields") for profile in candidate["profiles"]):
                        saved = candidate
                        saved["schema_complete"] = True
                        saved["evidence_version"] = EVIDENCE_VERSION
                        for profile in saved["profiles"]:
                            profile["schema_complete"] = True
                        checkpoints.put("profiles", identifier, fingerprint, saved)
                        break
            if saved is not None and saved.get("status") == "complete" and saved.get("schema_complete"):
                cached_profiles += 1
            else:
                saved = None
                try:
                    local_options = {**options, "checkpoints": checkpoints, "fingerprint": fingerprint}
                    if row == 61:
                        import substancenet_census_worker_county_climate as county_climate
                    if row == 61 and county_climate.NAME.fullmatch(PurePosixPath(asset['path']).name):
                        profile = county_climate.profile(path, asset, local_options, budget, cancelled)
                        saved = {"status": "complete", "profiles": [profile], "bytes_read": profile["bytes_read"], "schema_complete": profile["schema_complete"]}
                    elif file_format in text_formats:
                        if split:
                            with SplitStream(split[1]) as stream:
                                profile = _text_table(stream, asset, local_options, budget)
                        else:
                            profile = _text_table(path, asset, local_options, budget)
                        profiles = profile.pop("profiles", None)
                        saved = {"status": "complete", "profiles": profiles if profiles is not None else [profile], "bytes_read": profile.get("bytes_read", 0), "schema_complete": profile.get("schema_complete", False)}
                    elif file_format == "parquet":
                        profile = _parquet_profile(path, asset, local_options, budget)
                        saved = {"status": "complete", "profiles": [profile], "bytes_read": profile["bytes_read"], "schema_complete": True}
                    elif file_format in {"xlsx", "xlsm"}:
                        profiles, read_bytes = _xlsx_profiles(path, asset, local_options, budget)
                        saved = {"status": "complete", "profiles": profiles, "bytes_read": read_bytes, "schema_complete": True}
                    elif file_format == "xls":
                        profiles, read_bytes = native_readers.xls_profiles(path, asset, local_options, budget, cancelled)
                        saved = {"status": "complete", "profiles": profiles, "bytes_read": read_bytes, "schema_complete": True}
                    elif file_format in archive_formats:
                        local_options["recorded_members"] = {table["archive_member"]: {"fields": schemas[table["schema_id"]]["fields"], "row_count": table["row_count"], "evidence_class": "Recorded", "schema_complete": True,
                                                                         "sampling": {"scope": "retained native reader descriptor", "complete_record_count": table["row_count"] is not None}}
                                                             for table in tables.values() if table["asset_id"] == identifier and table.get("archive_member") and table.get("schema_complete") and table["schema_id"] in schemas}
                        profile = _archive_profile(path, asset, {**local_options, "source_row": row}, budget, cancelled)
                        member_profiles = profile.pop("member_profiles", [])
                        saved = {"status": "complete" if profile.get("schema_complete") else "pending", "archive": profile, "profiles": member_profiles, "bytes_read": profile["bytes_read"], "schema_complete": profile.get("schema_complete", False),
                                 "pending_kind": "resource" if profile.get("pending_members") and all(item["kind"] == "resource" for item in profile["pending_members"]) else "execution"}
                        if profile.get("pending_members"):
                            for item in profile["pending_members"]:
                                issues.append(_issue(row, item["kind"], f"{asset['path']}#{item['member']}: {item['reason']}", [asset["path"]], "Complete this archive member's native reader; completed members are cached.", "pending" if item["kind"] == "resource" else "error"))
                    elif file_format in {"json", "json.gz", "geojson", "geojson.gz"}:
                        profile = native_readers.json_profile(path, asset, local_options, budget, cancelled)
                        saved = {"status": "complete", **profile}
                    elif file_format in {"dbf", "dbf.gz"}:
                        profile = native_readers.dbf_profile(path, asset, local_options, budget, cancelled)
                        saved = {"status": "complete", "profiles": [profile], "bytes_read": profile["bytes_read"], "schema_complete": True}
                    elif file_format == "shp":
                        profile = native_readers.shapefile_profile(path, asset, local_options, budget, cancelled)
                        saved = {"status": "complete", "profiles": [profile], "bytes_read": profile["bytes_read"], "schema_complete": True}
                    elif file_format in {"xml", "gml"}:
                        profile = native_readers.xml_profile(path, asset, local_options, budget, cancelled)
                        saved = {"status": "complete", "profiles": [profile], "bytes_read": profile["bytes_read"], "schema_complete": True}
                    elif file_format in {"sqlite", "sqlite3", "db", "gpkg"}:
                        profile = native_readers.sqlite_profiles(path, asset, local_options, budget, cancelled)
                        saved = {"status": "complete", **profile}
                    elif file_format in native_readers._DOCUMENT_FORMATS:
                        saved = {"status": "complete", "profiles": [], "bytes_read": 0, "schema_complete": True,
                                 "native_structure": {"format": file_format, "scope": "format companion or document; scientific table fields not inferred", "evidence": [asset["path"]]}}
                    else:
                        raise ReaderUnavailable(f"A native {file_format} reader or exact retained schema is still required for {asset['path']}")
                    saved["evidence_version"] = EVIDENCE_VERSION
                    checkpoints.put("profiles", identifier, fingerprint, saved)
                    payload_bytes += saved.get("bytes_read", 0)
                except InterruptedError:
                    raise
                except (MetadataLimit, ReadAllowanceExhausted) as error:
                    saved = {"status": "pending", "message": str(error), "profiles": [], "schema_complete": False, "pending_kind": "resource"}
                    issues.append(_issue(row, "resource", f"{asset['path']}: {error}", asset.get("evidence", []) + [asset["path"]], "Resume unfinished evidence with sufficient explicit allowance; valid completed receipts are retained.", "pending"))
                except Exception as error:
                    raise_memory_error(error)
                    saved = {"status": "failed", "message": str(error), "profiles": [], "schema_complete": False, "pending_kind": "execution"}
                    issues.append(_error_issue(row, error, [asset["path"]]))
            if saved.get("archive"):
                asset["archive_inventory"] = saved["archive"]
            if saved.get("native_structure"):
                asset["native_structure"] = saved["native_structure"]
            for profile in saved.get("profiles", []):
                if not profile.get("fields") and not profile.get("schema_complete"):
                    continue
                schema = register_schema(profile.get("fields", []), [asset["path"]], profile.get("evidence_class", "Measured"))
                table = _table(row, asset, schema, profile.get("label", asset["path"]), profile.get("row_count"), profile.get("evidence_class", "Measured"), asset.get("metadata", {}))
                table["sampling"] = profile.get("sampling", {})
                table["profile_method"] = "complete native schema; explicitly scoped record statistics"
                table["schema_complete"] = profile.get("schema_complete", False)
                table["evidence_version"] = EVIDENCE_VERSION
                for key in ("native_structure", "archive_member", "member_uncompressed_size_bytes", "json_container"):
                    if key in profile:
                        table[key] = profile[key]
                if profile.get("native_structure", {}).get("row_count_scope"):
                    table["row_count_scope"] = profile["native_structure"]["row_count_scope"]
                if table["row_count"] is None:
                    recorded_count = _count(asset.get("metadata", {}))
                    if recorded_count is not None:
                        table.update(row_count=recorded_count, row_count_evidence="Recorded")
                tables[table["table_id"]] = table
                if profile.get("schema_complete"):
                    native_schema_assets.add(identifier)
            if saved.get("schema_complete") and saved.get("status") == "complete":
                asset["profile_status"] = "native structure complete"
                completed_assets.add(identifier)
            else:
                reason = saved.get("message") or "One or more native archive members still require executable evidence work"
                pending_assets[identifier] = {"asset_id": identifier, "path": asset["path"], "reason": reason, "kind": saved.get("pending_kind", "execution"), "next_action": "Complete the specific native reader or allowance and resume; completed artifact/member receipts are retained."}
                asset["profile_status"] = "native evidence pending"
        profiled = len(completed_assets)
        for name, values in (("tables", tables), ("schemas", schemas), ("fields", field_definitions)):
            catalog = storage.sequence("result-" + name)
            catalog.extend(values.ordered_values())
            result[name] = catalog
        undescribed_fields = sum(not item.get("description") for item in field_definitions.values())
        tables_without_counts = sum(item.get("row_count") is None for item in tables.values())
        unclassified = sum(item["role"] == "unclassified" for item in assets)
        if undescribed_fields:
            issues.append(_issue(row, "documentation", f"{undescribed_fields:,} source-qualified field definitions have no supported meaning in the retained documentation read by this census.", result.get("evidence", []), "Resolve the specific field definitions from retained publisher dictionaries; leave unsupported meanings explicit."))
        if tables_without_counts:
            issues.append(_issue(row, "representation", f"{tables_without_counts:,} described tables have no complete recorded or measured row count; bounded prefixes are not full counts.", result.get("evidence", []), "Use existing complete receipts/footer counts where available; do not scale a prefix count into an exact total."))
        if unclassified:
            issues.append(_issue(row, "documentation", f"{unclassified:,} payload objects lack sufficient provenance to classify them as originals versus derivatives.", result.get("evidence", []), "Resolve roles from existing generation/acquisition receipts; omit them from claimed exact original-byte totals until resolved."))
        unique_issues = storage.mapping("unique-issues")
        for item in issues:
            unique_issues[item["issue_id"]] = item
        issue_catalog = storage.sequence("result-issues")
        issue_catalog.extend(unique_issues.values())
        result["issues"] = issue_catalog
        def qualify_reference(value):
            if not isinstance(value, str):
                return value
            base, separator, fragment = value.partition("#")
            target = assets_by_path.get(base)
            return target["evidence_reference"] + (separator + fragment if separator else "") if target else value
        def qualify_evidence(value):
            if isinstance(value, Mapping):
                for key, child in value.items():
                    if key == "evidence" and isinstance(child, (list, tuple, DiskSequence, CombinedSequence)):
                        value[key] = list(dict.fromkeys(qualify_reference(item) for item in child))
                    elif isinstance(child, (Mapping, list, tuple, DiskSequence, CombinedSequence)):
                        qualify_evidence(child)
            elif isinstance(value, (list, tuple, DiskSequence, CombinedSequence)):
                for child in value:
                    if isinstance(child, (Mapping, list, tuple, DiskSequence, CombinedSequence)):
                        qualify_evidence(child)
        for catalog in (result["assets"], result["tables"], result["schemas"], result["fields"], result["issues"]):
            qualify_evidence(catalog)
        result["profiled_utc"] = _now()
        product_members = storage.mapping("product-members")
        for asset in assets:
            if asset.get("acquired", True) and asset["role"] not in {"metadata", "documentation", "transport_part"}:
                product_members.setdefault(asset["product_id"], []).append(asset["asset_id"])
        products_complete = sum(all(identifier in completed_assets for identifier in members) for members in product_members.values())
        for product in result.get("products", []):
            members = product_members.get(product["product_id"], [])
            product["native_evidence_complete"] = bool(members) and all(identifier in completed_assets for identifier in members)
            product["native_assets_total"] = len(members)
            product["native_assets_complete"] = sum(identifier in completed_assets for identifier in members)
        pending_catalog = storage.sequence("result-pending")
        pending_catalog.extend(pending_assets.values())
        result["evidence_completion"] = {"version": EVIDENCE_VERSION, "complete": not pending_assets and not metadata_pending,
                                         "assets_required": len(assets), "assets_complete": len(completed_assets), "assets_pending": len(pending_assets),
                                         "products_required": len(product_members), "products_complete": products_complete,
                                         "products_pending": len(product_members) - products_complete,
                                         "metadata_pending": len(metadata_pending), "pending": pending_catalog,
                                         "definition": "All acquired objects have complete native schema/structure or a documented non-tabular/exclusion disposition; resource and executable reader gaps remain unfinished"}
        result["metrics"] = {**result.get("metrics", {}), "assets_profiled": profiled, "assets_examined": len(assets), "assets_pending": len(pending_assets), "assets_with_native_schema": len(native_schema_assets),
                             "products_total": len(product_members), "products_profiled": products_complete, "products_pending": len(product_members) - products_complete,
                             "tables_described": len(tables), "schemas_described": len(schemas), "fields_described": len(field_definitions),
                             "profile_limitations": sum(item["kind"] in {"representation", "documentation", "source_limitation"} for item in result["issues"]),
                             "profile_execution_errors": sum(item["kind"] == "execution" for item in result["issues"]),
                             "profile_metadata_bytes_read": metadata_bytes, "profile_payload_decoded_or_metadata_bytes_read": payload_bytes,
                             "artifact_profiles_reused": cached_profiles}
        _emit(emit, f"Row {row}: {profiled:,}/{len(assets):,} assets complete; {len(pending_assets):,} pending; {len(tables):,} tables, {len(schemas):,} schemas", operation="native evidence complete" if result["evidence_completion"]["complete"] else "native evidence pending", done=profiled, total=len(assets), unit="assets")
        return result
    finally:
        checkpoints.close()
