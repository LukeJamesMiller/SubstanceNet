"""Read-only inventory and bounded native profiling for the SubstanceNet census.

No publisher request, source rewrite, content rehash, or scientific conversion is
performed here.  Existing receipts supply recorded facts; bounded local reads
supply measured facts.  Every table and field keeps its evidence and scope.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
import bz2
import csv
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
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
import zipfile


VERSION = "2026-12-census-inventory-1"
_PRODUCTION_CACHE = {}
_PRODUCTION_LOCK = threading.Lock()
_CSV_FIELD_LIMIT_LOCK = threading.Lock()
_SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
_YEAR = re.compile(r"(?<![0-9])((?:19|20)[0-9]{2})(?:(?:thru|[-_])((?:19|20)[0-9]{2}))?(?![0-9])")
_ROW = re.compile(r"(?:^|[/_-])row[-_]?0*([1-9][0-9]?)(?:[/_.-]|$)", re.I)
_PART = re.compile(r"(?:\.part[-_]?\d+|[._-]part[._-]?\d+)(?:\.[a-z0-9]+)?$", re.I)
_METADATA_NAMES = re.compile(r"(?:sidecar|receipt|manifest|inventory|profile|schema|variables|dictionary|native.reader|descriptor|coverage|validation|verification|issues|failures|access.errors|disposition|reassembly|provenance|layout|metadata|checks|diagnostics|checkpoint|api-pages[/\\][^/\\]+\.json$)", re.I)
_DOC_EXTENSIONS = {".pdf", ".md", ".html", ".htm", ".doc", ".docx", ".rtf", ".png", ".jpg", ".jpeg", ".svg"}
_FORMAT_SUFFIXES = (".csv.gz", ".tsv.gz", ".jsonl.gz", ".ndjson.gz", ".json.gz", ".tar.gz", ".tar.bz2", ".tar.xz", ".csv.bz2", ".tsv.bz2", ".csv.xz")
_METADATA_KEYS = ("source_row", "source_name", "source_address", "source_file", "original_file_name", "file_name", "filename", "path", "staging_path", "source_path", "table_path", "source_sha256", "input_sha256", "table_sha256", "file_bytes", "size_bytes", "bytes", "records", "row_count", "num_rows", "record_count", "table_records", "input_records", "native_records", "block_pair_records", "table_bytes", "coverage_start", "coverage_end", "period_start", "period_end", "observation_date", "observation_period", "extraction_date", "release_date", "release", "edition", "year", "geography", "geography_vintage", "geographic_unit", "grain", "observation_unit", "unit_of_observation", "population", "universe", "units", "denominator", "retrieved_utc", "acquired_utc", "representation", "native_format", "format", "encoding", "reader", "validation", "source_order_preserved", "limitations", "table_note", "notes")
_COVERAGE_KEYS = ("coverage_start", "coverage_end", "period_start", "period_end", "observation_date", "observation_period", "extraction_date", "release_date", "geography", "geography_vintage", "geographic_unit", "population", "universe", "denominator", "units", "year", "source_markers", "nonnumeric_markers", "flag_to_dependent_fields")
_FIELD_KEYS = ("fields", "columns", "field_names", "headers", "variables", "schema")
_COUNT_KEYS = ("row_count", "num_rows", "records", "rows", "record_count", "native_records", "table_records", "following_records", "block_pair_records")
_METADATA_KEYS = (*_METADATA_KEYS, "rows", "source_observation_date", "native_geography", "native_time_step", "county_vintage")


def _now():
    return datetime.now(timezone.utc).isoformat()


def _identity(*values):
    encoded = json.dumps(values, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:24]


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


def _read_json(path, maximum=16 * 1024 ** 2):
    path = Path(path)
    opener = gzip.open if path.name.lower().endswith(".gz") else open
    with opener(path, "rb") as stream:
        body = stream.read(maximum + 1)
    if len(body) > maximum:
        raise MetadataLimit(f"Metadata exceeds the {maximum:,}-byte decoded read allowance: {path}")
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
    if not isinstance(document, dict):
        return {}
    result = {}
    for key in _METADATA_KEYS:
        value = document.get(key)
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            result[key] = value if not isinstance(value, str) else value[:4000]
        elif isinstance(value, (list, dict)) and len(json.dumps(value, default=str)) <= 4000:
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
        closeout, _ = _read_json(closeout_path, 64 * 1024 ** 2)
        if closeout.get("snapshot") != snapshot:
            raise ValueError("Collection closeout identifies a different snapshot")
        for number, record in closeout.get("sources", {}).items():
            if str(number).isdigit() and int(number) in sources and isinstance(record, dict):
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
    if isinstance(value, list):
        for index, item in enumerate(value):
            if isinstance(item, str):
                if not _SHA256.fullmatch(item):
                    yield item, {}
            elif isinstance(item, dict):
                name = next((item.get(key) for key in ("path", "file_name", "filename", "name", "original_file_name", "key") if isinstance(item.get(key), str)), None)
                if name:
                    yield name, item
                else:
                    yield from _manifest_entries(item, prefix)
        return
    if not isinstance(value, dict):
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
    key = str(Path(production_root).resolve())
    if key in _PRODUCTION_CACHE:
        return _PRODUCTION_CACHE[key]
    waiting = time.monotonic()
    while not _PRODUCTION_LOCK.acquire(timeout=1):
        _check(cancelled)
        if time.monotonic() - waiting > 10:
            _emit(emit, "Waiting for the shared production-file inventory", operation="inventory", waiting_reason="shared metadata scan")
            waiting = time.monotonic()
    try:
        if key in _PRODUCTION_CACHE:
            return _PRODUCTION_CACHE[key]
        by_name, by_row, unassigned, errors = defaultdict(list), defaultdict(list), [], []
        excluded_directories = []
        count, physical_bytes = 0, 0
        root = Path(key)
        if root.exists():
            root_is_mount = os.path.ismount(root)
            def scan_error(error):
                errors.append({"path": getattr(error, "filename", key), "error": str(error)})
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
                  "files": count, "logical_file_bytes": physical_bytes, "root": key, "measured_utc": _now()}
        _PRODUCTION_CACHE[key] = result
        return result
    finally:
        _PRODUCTION_LOCK.release()


class _Checkpoint:
    def __init__(self, workspace):
        Path(workspace).mkdir(parents=True, exist_ok=True)
        self.database = sqlite3.connect(str(Path(workspace) / "artifact-checkpoints.sqlite"), timeout=60)
        self.database.execute("PRAGMA journal_mode=WAL")
        self.database.execute("CREATE TABLE IF NOT EXISTS profiles (asset_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, result TEXT NOT NULL)")
        self.database.execute("CREATE TABLE IF NOT EXISTS documents (path TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, result TEXT NOT NULL)")
        self.pending = 0

    def get(self, table, key, fingerprint):
        column = "path" if table == "documents" else "asset_id"
        row = self.database.execute(f"SELECT result FROM {table} WHERE {column}=? AND fingerprint=?", (key, fingerprint)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, table, key, fingerprint, result):
        column = "path" if table == "documents" else "asset_id"
        self.database.execute(f"INSERT OR REPLACE INTO {table} ({column}, fingerprint, result) VALUES (?, ?, ?)",
                              (key, fingerprint, json.dumps(result, ensure_ascii=False, separators=(",", ":"), default=str)))
        self.pending += 1
        if self.pending >= 32:
            self.database.commit()
            self.pending = 0

    def close(self):
        self.database.commit()
        self.database.close()


def _cached_document(path, checkpoints, maximum=16 * 1024 ** 2, budget=None):
    stat = path.stat()
    fingerprint = _identity(VERSION, stat.st_size, stat.st_mtime_ns, maximum)
    saved = checkpoints.get("documents", str(path), fingerprint)
    if saved is not None:
        return saved["document"], 0
    reserved = min(stat.st_size, maximum + 1) if not path.name.endswith(".gz") else maximum + 1
    if budget and not budget.reserve(reserved):
        raise MetadataLimit("The shared metadata/profile read allowance is exhausted")
    try:
        document, size = _read_json(path, maximum)
    except Exception:
        if budget:
            budget.record(reserved)
        raise
    if budget:
        budget.record(size)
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
    if not isinstance(manifest, dict):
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
        metadata = metadata if isinstance(metadata, dict) else {}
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
            if not isinstance(document, dict):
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
        if isinstance(ordered, dict):
            parts = list(ordered.items())
        elif isinstance(ordered, list):
            parts = [(item if isinstance(item, str) else next((item.get(key) for key in ("file_name", "filename", "name", "path", "key") if item.get(key)), ""), item if isinstance(item, dict) else {}) for item in ordered]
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
    if isinstance(value, dict):
        for container in ("fields", "columns", "field_names", "headers"):
            if container in value and isinstance(value[container], (dict, list)):
                return _normalise_fields(value[container], evidence)
        entries = []
        for key, item in value.items():
            detail = item if isinstance(item, dict) else {"data_type": item} if isinstance(item, str) and re.fullmatch(r"(?i)(?:string|text|str|bool|boolean|int\d*|integer|float\d*|double|decimal|date|datetime|timestamp|binary|object)", item) else {"description": item}
            entries.append({"name": key, **detail})
    elif isinstance(value, list):
        entries = value
    else:
        return []
    fields = []
    for index, item in enumerate(entries):
        if isinstance(item, str):
            item = {"name": item}
        elif isinstance(item, (list, tuple)) and item and isinstance(item[0], str):
            item = {"name": item[0], "start": item[1], "end": item[2]} if len(item) > 2 and isinstance(item[1], int) and isinstance(item[2], int) else {"name": item[0], "data_type": item[1] if len(item) > 1 else None}
        if not isinstance(item, dict):
            continue
        name = next((item.get(key) for key in ("fieldName", "field_name", "variable", "name", "field", "column", "id", "label") if isinstance(item.get(key), str)), None)
        if name is None:
            continue
        field = {"name": name, "data_type": item.get("data_type") or item.get("dataTypeName") or item.get("type") or item.get("dtype"),
                 "description": item.get("description") or item.get("field_description") or item.get("definition") or item.get("label"),
                 "unit": item.get("unit") or item.get("units"), "role": item.get("role") or "unspecified",
                 "special_values": item.get("special_values") or item.get("missing_values") or item.get("codes") or {},
                 "evidence": list(evidence), "position": index}
        for key in ("concept", "universe", "categories", "max_length", "start", "end", "width", "offset", "source_markers"):
            if item.get(key) is not None:
                field[key] = item[key]
        fields.append(field)
    return fields


def _document_nodes(document, evidence, limit=250000):
    """Yield schema-bearing metadata nodes, never scalar data-record arrays."""
    stack = [(document, "", 0)]
    visited = 0
    while stack:
        node, label, depth = stack.pop()
        visited += 1
        if visited > limit:
            raise MetadataLimit("Metadata structural-node allowance exceeded")
        if not isinstance(node, dict) or depth > 12:
            continue
        fields = []
        for key in _FIELD_KEYS:
            fields = _normalise_fields(node.get(key), evidence)
            if fields:
                break
        if fields:
            labels = node.get("labels")
            if isinstance(labels, list) and len(labels) == len(fields):
                for field, description in zip(fields, labels):
                    if description is not None and not field["description"]:
                        field["description"] = str(description)
            yield label, node, fields
        # Native fixed-width records can expose [name,start,end] tuples under a
        # layout. Field definitions remain documented even without data bytes.
        for key, value in node.items():
            if key in _FIELD_KEYS or key in {"files", "external_originals", "external_derived", "evidence", "attempts", "records", "data", "rows", "features"}:
                continue
            if isinstance(value, dict):
                if key in {"tables", "profiles", "partitions", "sequences", "products", "members"}:
                    for name, child in reversed(list(value.items())):
                        if isinstance(child, dict):
                            stack.append((child, str(name), depth + 1))
                else:
                    stack.append((value, f"{label}/{key}" if label else key, depth + 1))
            elif isinstance(value, list) and key in {"tables", "profiles", "partitions", "products"}:
                for index, child in enumerate(value):
                    if isinstance(child, dict):
                        stack.append((child, str(child.get("path") or child.get("name") or index), depth + 1))


def _count(document):
    for key in _COUNT_KEYS:
        count = _nonnegative_int(document.get(key))
        if count is not None:
            return count
    pages = document.get("pages")
    if isinstance(pages, list) and pages and all(isinstance(page, dict) and _nonnegative_int(page.get("rows")) is not None and (page.get("file") is not None or page.get("offset") is not None) for page in pages):
        identities = [str(page.get("file") if page.get("file") is not None else page["offset"]) for page in pages]
        if len(identities) == len(set(identities)):
            return sum(_nonnegative_int(page["rows"]) for page in pages)
    return None


def _coverage(document):
    keys = (*_COVERAGE_KEYS, "source_observation_date", "native_geography", "native_time_step", "county_vintage")
    return {key: document[key] for key in keys if key in document and document[key] is not None}


def _candidate_keys(fields, document=None):
    document = document or {}
    explicit = document.get("keys") or document.get("primary_key") or document.get("key_fields")
    if isinstance(explicit, str):
        explicit = [explicit]
    if isinstance(explicit, list) and all(isinstance(value, str) for value in explicit):
        return [{"fields": explicit, "status": "recorded", "uniqueness": "not independently rechecked"}]
    candidates = [field["name"] for field in fields if re.search(r"(?:^|_)(?:id|code|fips|geoid|npi|county|year|month|date|state|zip|zcta)(?:$|_)|^geoid|^npi$|^prscrbr_npi$", field["name"], re.I)]
    return [{"fields": candidates, "status": "candidate_from_field_names", "uniqueness": "unverified"}] if candidates else []


def _schema(row, fields, evidence, method="Recorded"):
    normalized = []
    for field in fields:
        definition = {key: value for key, value in field.items() if key not in {"evidence", "position", "sample", "field_id", "schema_ids"}}
        field_id = f"row-{row:02d}-field-{_identity(definition)}"
        normalized.append({**field, "field_id": field_id})
    schema_id = f"row-{row:02d}-schema-{_identity([field['field_id'] for field in normalized])}"
    return {"schema_id": schema_id, "fields": normalized, "evidence": list(evidence), "evidence_class": method}


def _table(row, asset, schema, label, count, method, document=None, evidence=None):
    document = document or {}
    return {"table_id": f"row-{row:02d}-table-{_identity(asset['asset_id'], label)}", "asset_id": asset["asset_id"],
            "product_id": asset["product_id"], "edition": asset.get("edition"), "name": label or asset["path"],
            "format": asset["format"], "row_count": count, "row_count_evidence": method if count is not None else "Unknown",
            "row_count_scope": "Records represented by this table/descriptor; not unique observations across artifacts",
            "schema_id": schema["schema_id"], "schema_evidence": schema["evidence_class"],
            "grain": document.get("grain") or document.get("observation_unit") or document.get("unit_of_observation") or document.get("native_geography") or "Unspecified in retained metadata",
            "keys": _candidate_keys(schema["fields"], document), "coverage": _coverage({**asset.get("metadata", {}), **document}),
            "evidence": list(evidence or schema["evidence"])}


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
    limit = int(options.get("sample_bytes", 2 * 1024 ** 2))
    payload, complete, read_bytes = _payload_bytes(path, limit, budget)
    text, encoding = _decode(payload)
    partial_record_omitted = False
    if not complete and not text.endswith(("\n", "\r")):
        boundary = max(text.rfind("\n"), text.rfind("\r"))
        if boundary < 0:
            raise MetadataLimit("Native header/first record exceeds the bounded prefix; use its retained schema or a targeted larger header read")
        text = text[:boundary + 1]
        partial_record_omitted = True
    lower = asset["format"].lower()
    sample_rows = max(1, int(options.get("sample_rows", 1000)))
    rows, headers, exhausted, total_records = [], None, False, 0
    name = Path(asset["path"]).name
    adjacency = name == "county_adjacency2010.txt"
    crosswalk = name == "ct_cou_to_cousub_crosswalk.txt"
    hrsa = name in {"2025-11-16-sites.csv.gz", "Health_Center_Service_Delivery_and_LookAlike_Sites.csv"}
    layout_note = None
    glossary = False
    if lower.startswith(("jsonl", "ndjson")):
        lines = text.splitlines()
        if not complete and lines:
            lines.pop()
        for line in lines:
            if not line.strip():
                continue
            value = json.loads(line)
            if headers is None and isinstance(value, list) and all(isinstance(item, str) for item in value):
                headers = value
                continue
            if isinstance(value, dict):
                if headers is None:
                    headers = list(value)
                if set(value) != set(headers):
                    raise ValueError("JSON Lines record fields change within the bounded sample")
                values = [json.dumps(value[key], ensure_ascii=False) if isinstance(value[key], (dict, list)) else "" if value[key] is None else str(value[key]) for key in headers]
            elif isinstance(value, list) and headers is not None:
                values = ["" if value is None else str(value) for value in value]
            else:
                raise ValueError("JSON Lines data has no supported record/header structure")
            if len(values) != len(headers):
                raise ValueError("JSON Lines row width differs from its header")
            total_records += 1
            if len(rows) < sample_rows:
                rows.append(values)
            if len(rows) >= sample_rows and not complete:
                break
        else:
            exhausted = complete
    else:
        delimiter = "\t" if lower.startswith("tsv") else ","
        if adjacency:
            delimiter = "\t"
        elif crosswalk:
            delimiter = "|"
        elif lower.startswith("txt"):
            try:
                delimiter = csv.Sniffer().sniff(text[:16384], delimiters=",\t|").delimiter
            except csv.Error:
                raise MetadataLimit("Text is not established as delimited; preserve its native reader/layout instead of guessing fixed-width fields")
        stream = io.StringIO(text)
        _ensure_csv_field_limit(len(text))
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        try:
            for values in reader:
                if not values:
                    continue
                if headers is None:
                    if len(values) == 1 and delimiter not in values[0] and values[0].startswith(("#", "Notes", "---")):
                        continue
                    if adjacency:
                        headers = [f"column_{index}" for index in range(1, 5)]
                        layout_note = "Headerless native TSV; field names are positional labels, and continuation blanks are preserved"
                    else:
                        headers = values
                        if hrsa and len(headers) == 56 and headers[-2:] == ["Data Warehouse Record Create Date", ""]:
                            headers = headers[:-1]
                            layout_note = "Excluded the unnamed trailing header token after Data Warehouse Record Create Date; records must have 55 fields"
                        continue
                if crosswalk and len(headers) == 13 and values == ["GLOSSARY"]:
                    glossary = True
                    # Any truncated bytes are in the documentary tail, not a table record.
                    partial_record_omitted = False
                    exhausted = True
                    layout_note = "Table ends at the GLOSSARY marker; trailing documentary text is not counted as records"
                    break
                if len(values) != len(headers):
                    if asset.get("metadata", {}).get("source_name", "").startswith("CDC WONDER") and len(values) == 1:
                        break
                    raise ValueError(f"Delimited row {reader.line_num} has {len(values)} fields; header has {len(headers)}")
                total_records += 1
                if len(rows) < sample_rows:
                    rows.append(values)
                if len(rows) >= sample_rows and not complete:
                    break
            else:
                exhausted = complete
        except csv.Error as error:
            if complete or not headers or "unexpected end of data" not in str(error):
                raise
            # Only a byte-boundary truncation may end an otherwise readable
            # sample inside a quoted field. No complete-file error is hidden.
            exhausted = False
            partial_record_omitted = True
    if not headers:
        raise ValueError("No native header was available in the bounded input")
    if len(set(headers)) != len(headers):
        raise ValueError("Native header contains duplicate field names; preserve positions and resolve before assigning identifiers")
    fields = [{"name": name, "data_type": "string (native spelling retained)", "description": None, "unit": None,
               "role": "unspecified", "special_values": {}, "evidence": [asset["path"]], "position": index} for index, name in enumerate(headers)]
    return {"fields": fields, "row_count": total_records if exhausted else None, "evidence_class": "Measured",
            "sampling": {"rows": len(rows), "decoded_bytes_read": read_bytes, "complete_object": exhausted and not glossary, "encoding": encoding,
                         "layout_note": layout_note,
                         "complete_field_statistics": exhausted and total_records == len(rows),
                         "partial_record_omitted": partial_record_omitted,
                         "boundary_note": "The bounded prefix ends before a complete record; the unfinished record was omitted and no full row count was inferred" if partial_record_omitted else None,
                         "scope": ("table before glossary" if total_records == len(rows) else "bounded field statistics; table count before glossary") if glossary else "entire object" if exhausted and total_records == len(rows) else "bounded prefix field statistics; complete byte-bounded record count" if exhausted else "bounded prefix", "fields": _field_samples(fields, rows)}, "bytes_read": read_bytes}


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
    allowance = int(options.get("metadata_max_bytes", 16 * 1024 ** 2))
    if footer_size + 8 > size or footer_size > allowance:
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
            raise MetadataLimit("pyarrow is unavailable in this interpreter; retain recorded schemas and counts or configure the existing Parquet interpreter")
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
            "sampling": {"scope": "Parquet footer only", "row_groups": row_groups, "complete_record_count": True}}


def _xlsx_profiles(path, asset, options, budget):
    maximum = int(options.get("metadata_max_bytes", 16 * 1024 ** 2))
    sample_rows = max(1, int(options.get("sample_rows", 1000)))
    namespace = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    total_read, output = 0, []
    with zipfile.ZipFile(path) as archive:
        def read_member(name, cap=maximum):
            nonlocal total_read
            info = archive.getinfo(name)
            allowance = min(info.file_size, cap)
            if budget and not budget.reserve(allowance):
                raise MetadataLimit("Shared profile allowance exhausted before workbook metadata")
            with archive.open(info) as source:
                body = source.read(allowance)
            total_read += len(body)
            if budget:
                budget.record(len(body))
            return body, info.file_size <= allowance
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            body, complete = read_member("xl/sharedStrings.xml")
            if complete:
                shared = ["".join(element.itertext()) for element in ET.fromstring(body).findall("s:si", namespace)]
        workbook_body, complete = read_member("xl/workbook.xml")
        if not complete:
            raise MetadataLimit("Workbook directory exceeds the finite metadata allowance")
        relationship_body, _ = read_member("xl/_rels/workbook.xml.rels")
        relationships = {element.attrib["Id"]: element.attrib["Target"] for element in ET.fromstring(relationship_body)}
        for sheet in ET.fromstring(workbook_body).findall("s:sheets/s:sheet", namespace):
            reference = sheet.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            target = relationships.get(reference)
            if not target:
                raise ValueError("Workbook sheet has no XML relationship")
            member = target.lstrip("/") if target.startswith("/") else "xl/" + target
            member = str(PurePosixPath(member))
            body, complete = read_member(member, int(options.get("sample_bytes", 2 * 1024 ** 2)))
            parser = ET.XMLPullParser(events=("end",))
            rows, dimension = [], None
            parse_failed = None
            try:
                for offset in range(0, len(body), 65536):
                    parser.feed(body[offset:offset + 65536])
                    for _, element in parser.read_events():
                        if element.tag.endswith("}dimension"):
                            dimension = element.attrib.get("ref")
                        if not element.tag.endswith("}row"):
                            continue
                        values = {}
                        for cell in element.findall("s:c", namespace):
                            reference_text = cell.attrib.get("r", "A1")
                            letters = re.match(r"[A-Z]+", reference_text)
                            number = 0
                            for letter in letters[0] if letters else "A":
                                number = number * 26 + ord(letter) - 64
                            value = cell.findtext("s:v", default="", namespaces=namespace)
                            if cell.attrib.get("t") == "s":
                                value = shared[int(value)] if value.isdigit() and int(value) < len(shared) else f"[unresolved shared string {value}]"
                            elif cell.attrib.get("t") == "inlineStr":
                                value = "".join(cell.find("s:is", namespace).itertext()) if cell.find("s:is", namespace) is not None else ""
                            values[number - 1] = value
                        if values:
                            rows.append([values.get(index, "") for index in range(max(values) + 1)])
                        element.clear()
                    if len(rows) >= sample_rows + 1:
                        break
                if complete and len(rows) < sample_rows + 1:
                    parser.close()
            except ET.ParseError as error:
                if complete:
                    raise
                parse_failed = str(error)
            if not rows:
                output.append({"label": sheet.attrib.get("name", member), "fields": [], "row_count": None, "evidence_class": "Measured", "sampling": {"scope": "bounded worksheet XML", "dimension": dimension, "rows": 0}})
                continue
            # A sheet's first nonempty row is a candidate header, not necessarily
            # a dictionary-approved tabular schema (titles/preambles are common).
            headers = rows[0]
            fields = [{"name": f"column_{index + 1}", "data_type": "workbook cell", "description": None, "unit": None, "role": "unspecified", "special_values": {},
                       "candidate_header": name, "evidence": [asset["path"] + "#" + sheet.attrib.get("name", member)]} for index, name in enumerate(headers)]
            output.append({"label": sheet.attrib.get("name", member), "fields": fields, "row_count": None, "evidence_class": "Measured",
                           "sampling": {"scope": "bounded worksheet XML", "dimension": dimension, "sampled_rows": len(rows), "header_status": "candidate first nonempty row; worksheet titles are not silently treated as field definitions", "truncated_xml": parse_failed}})
    return output, total_read


def _archive_profile(path, asset, options, budget, cancelled):
    maximum = int(options.get("metadata_max_bytes", 16 * 1024 ** 2))
    entries, total_read, complete, member_profiles = [], 0, True, []
    if asset["format"] == "zip":
        # ZipFile reads the central directory, not all member payloads. Bound
        # that metadata before constructing its Python entry objects.
        size = path.stat().st_size
        with path.open("rb") as stream:
            stream.seek(max(0, size - 65557))
            tail = stream.read(65557)
        position = tail.rfind(b"PK\x05\x06")
        if position < 0 or len(tail) - position < 22:
            raise ValueError("ZIP has no end-of-central-directory record")
        directory_size = struct.unpack_from("<I", tail, position + 12)[0]
        if directory_size == 0xFFFFFFFF or directory_size > maximum:
            raise MetadataLimit("ZIP64 or oversized archive directory requires its existing recorded member inventory")
        if budget and not budget.reserve(directory_size + len(tail)):
            raise MetadataLimit("Shared profile allowance exhausted before archive directory")
        with zipfile.ZipFile(path) as archive:
            sampled_families = set()
            for information in archive.infolist():
                _check(cancelled)
                if information.is_dir():
                    continue
                entries.append({"name": information.filename, "size_bytes": information.file_size,
                                "compressed_size_bytes": information.compress_size, "size_evidence": "Recorded",
                                "crc32": f"{information.CRC:08x}", "format": _format(information.filename)})
                # These headerless companion files describe variables, not population records.
                pep_stem = Path(asset["path"]).stem
                if (re.fullmatch(r"PEP_20(?:15|16|17|18)_PEP(?:ANN|CUM)CHG\.ST05", pep_stem)
                        and Path(information.filename).name == pep_stem + "_metadata.csv"):
                    entries[-1]["profile_exclusion"] = "Publisher variable metadata; not a rectangular observation table"
                    continue
                member_format = _format(information.filename)
                family = _YEAR.sub("{edition}", re.sub(r"(?:^|/)(?:[a-z]{2}|[0-9]{5})(?=/)", "/{jurisdiction}", information.filename, flags=re.I))
                if member_format not in {"csv", "tsv"} or family in sampled_families or len(sampled_families) >= 8:
                    continue
                allowance = min(information.file_size, int(options.get("sample_bytes", 2 * 1024 ** 2)), 131072)
                if budget and not budget.reserve(allowance):
                    continue
                with archive.open(information) as member:
                    body = member.read(allowance)
                if budget:
                    budget.record(len(body))
                total_read += len(body)
                text, encoding = _decode(body)
                all_member_bytes = len(body) == information.file_size
                if not all_member_bytes and not text.endswith(("\r", "\n")):
                    boundary = max(text.rfind("\r"), text.rfind("\n"))
                    if boundary < 0:
                        continue
                    text = text[:boundary + 1]
                _ensure_csv_field_limit(len(text))
                reader = csv.reader(io.StringIO(text), delimiter="\t" if member_format == "tsv" else ",", strict=True)
                fields, sampled, exhausted = None, 0, False
                try:
                    for values in reader:
                        if not values:
                            continue
                        if fields is None:
                            fields = _normalise_fields(values, [asset["path"] + "#" + information.filename])
                            continue
                        if len(values) != len(fields):
                            raise ValueError(f"Archive member row width differs from its header: {information.filename}:{reader.line_num}")
                        sampled += 1
                        if sampled >= min(int(options.get("sample_rows", 1000)), 20):
                            break
                    else:
                        exhausted = all_member_bytes
                except csv.Error as error:
                    if all_member_bytes or "unexpected end of data" not in str(error):
                        raise
                if fields:
                    member_profiles.append({"label": information.filename, "fields": fields, "row_count": sampled if exhausted else None,
                                            "evidence_class": "Measured", "sampling": {"scope": "bounded archive member prefix", "rows": sampled,
                                            "decoded_bytes_read": len(body), "complete_object": exhausted, "encoding": encoding}})
                    sampled_families.add(family)
        total_read += directory_size + len(tail)
        if budget:
            budget.record(directory_size + len(tail))
    elif asset["format"] == "tar":
        with path.open("rb") as stream:
            offset, count = 0, 0
            size = path.stat().st_size
            while offset + 512 <= size:
                _check(cancelled)
                if total_read + 512 > maximum or budget and not budget.reserve(512):
                    complete = False
                    break
                stream.seek(offset)
                block = stream.read(512)
                total_read += len(block)
                if budget:
                    budget.record(len(block))
                if block == b"\0" * 512:
                    break
                information = tarfile.TarInfo.frombuf(block, "utf-8", "surrogateescape")
                if information.isfile():
                    entries.append({"name": information.name, "size_bytes": information.size, "size_evidence": "Recorded", "format": _format(information.name)})
                elif information.type in {tarfile.XHDTYPE, tarfile.XGLTYPE, tarfile.GNUTYPE_LONGNAME, tarfile.GNUTYPE_LONGLINK}:
                    # Preserve structural inventory conservatively where PAX
                    # overrides would change the next header interpretation.
                    complete = False
                    break
                offset += 512 + ((information.size + 511) // 512) * 512
                count += 1
    else:
        raise MetadataLimit("Compressed tar requires recorded member metadata; a census does not decompress the entire archive merely to list it")
    return {"members": entries, "complete_member_inventory": complete, "bytes_read": total_read, "member_profiles": member_profiles,
            "member_uncompressed_bytes": sum(item["size_bytes"] for item in entries), "scope": "archive structural metadata"}


def profile_source(repository, snapshot, record, workspace, options, emit, cancelled):
    repository, workspace = Path(repository), Path(workspace)
    options = dict(options or {})
    budget = options.get("probe_budget")
    row = int(record["row"])
    result = dict(record)
    assets = result["assets"]
    issues = list(result.get("issues", []))
    tables, schemas, field_definitions = {}, {}, {}
    metadata_documents, field_documentation = [], defaultdict(list)
    checkpoints = _Checkpoint(workspace)
    metadata_bytes, payload_bytes, profiled, native_schema_assets, cached_profiles = 0, 0, 0, set(), 0
    assets_by_path = {item["path"]: item for item in assets}
    assets_by_name = defaultdict(list)
    assets_by_digest = defaultdict(list)
    for asset in assets:
        assets_by_name[PurePosixPath(asset["path"]).name].append(asset)
        if asset.get("sha256"):
            assets_by_digest[asset["sha256"]].append(asset)

    def register_schema(fields, evidence, method="Recorded"):
        enriched = []
        for field in fields:
            field = dict(field)
            candidates = field_documentation.get(field["name"], [])
            for key in ("description", "unit", "special_values", "data_type", "role"):
                if not field.get(key) or field.get(key) == "unspecified":
                    values = [candidate[key] for candidate in candidates if candidate.get(key) and candidate.get(key) != "unspecified"]
                    distinct = {json.dumps(value, sort_keys=True, default=str): value for value in values}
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
            candidates = [item for item in assets_by_digest.get(document.get(key), []) if item["role"] != "metadata"]
            if len(candidates) == 1:
                return candidates[0]
        stripped = re.sub(r"\.(?:sidecar|receipt)\.json(?:\.gz)?$", "", descriptor["path"])
        if stripped != descriptor["path"] and stripped in assets_by_path:
            return assets_by_path[stripped]
        return descriptor

    try:
        for index, asset in enumerate(assets):
            _check(cancelled)
            if asset["role"] != "metadata" or asset["format"] not in {"json", "json.gz"} or not asset.get("local_path"):
                continue
            try:
                document, read_bytes = _cached_document(Path(asset["local_path"]), checkpoints, int(options.get("metadata_max_bytes", 16 * 1024 ** 2)), budget)
                metadata_bytes += read_bytes
                if not isinstance(document, (dict, list)):
                    raise ValueError("Metadata document is not a JSON object or array")
                nodes = list(_document_nodes(document, [asset["path"]]))
                # Store nodes once; the full native dictionaries are not copied
                # into each annual data-asset record.
                metadata_documents.append((asset, document, nodes))
                if re.search(r"variables|dictionary|schema|layout", asset["path"], re.I):
                    for _, _, fields in nodes:
                        for field in fields:
                            field_documentation[field["name"]].append(field)
            except MetadataLimit as error:
                issues.append(_issue(row, "representation", str(error), [asset["path"]], "Use a targeted metadata read or the retained source dictionary; record any residual unsupported structure."))
            except (OSError, UnicodeError, ValueError, TypeError) as error:
                issues.append(_error_issue(row, error, [asset["path"]]))
            if index % 100 == 0:
                _emit(emit, f"Row {row}: extracting retained schemas and field documentation", artifact=asset["path"], operation="metadata profile", done=index, total=len(assets), unit="assets")

        for descriptor, document, nodes in metadata_documents:
            _check(cancelled)
            for label, node, fields in nodes:
                schema = register_schema(fields, [descriptor["path"]])
                target = choose_asset({**(_compact_metadata(document) if isinstance(document, dict) else {}), **node}, descriptor, label)
                schema_only = target is descriptor and bool(re.search(r"(?:variables|dictionary|schema|layout)\.(?:json|json\.gz)$", descriptor["path"], re.I))
                if schema_only:
                    descriptor.setdefault("described_schema_ids", []).append(schema["schema_id"])
                    continue
                table = _table(row, target, schema, label or target["path"], _count(node), "Recorded", node, [descriptor["path"]])
                if table["row_count"] is None and isinstance(document, dict) and len(nodes) == 1:
                    table["row_count"] = _count(document)
                    table["row_count_evidence"] = "Recorded" if table["row_count"] is not None else "Unknown"
                    table["coverage"].update(_coverage(document))
                table["profile_method"] = "retained metadata"
                if label and target is descriptor:
                    table["representation_note"] = "Table described by retained metadata; payload ownership remains explicit in its descriptor"
                existing = tables.get(table["table_id"])
                if existing and existing["schema_id"] != table["schema_id"]:
                    table["table_id"] += "-" + _identity(schema["schema_id"])
                tables[table["table_id"]] = table
                native_schema_assets.add(target["asset_id"])
                target.setdefault("recorded_table_ids", []).append(table["table_id"])
            if isinstance(document, dict) and isinstance(document.get("parts"), list) and nodes:
                # Partition metadata can establish all part schemas/counts from
                # one logical-table descriptor without opening each payload.
                _, node, fields = nodes[0]
                schema = register_schema(fields, [descriptor["path"]])
                for part in document["parts"]:
                    if not isinstance(part, dict):
                        continue
                    target = choose_asset(part, descriptor, "")
                    if target is descriptor:
                        continue
                    table = _table(row, target, schema, target["path"], _count(part), "Recorded", node, [descriptor["path"]])
                    table["logical_table_metadata_id"] = descriptor["asset_id"]
                    table["profile_method"] = "retained partition schema/count"
                    tables[table["table_id"]] = table
                    native_schema_assets.add(target["asset_id"])

        # ACS collectors retain release-specific E/M sequence dictionaries.
        # Apply those exact schemas to matching registered sequence partitions;
        # no inspection of thousands of identically specified payloads is due.
        if row == 47:
            sequence_assets = defaultdict(list)
            for asset in assets:
                match = re.search(r"(?:^|/)(\d{4})/([em])\.csv(?:\.gz)?$", asset["path"], re.I)
                if match:
                    years = _YEAR.findall(asset["path"][:match.start()])
                    period_end = years[-1][1] or years[-1][0] if years else None
                    sequence_assets[(match[1], match[2].lower(), period_end)].append(asset)
            for descriptor, document, _ in metadata_documents:
                if not isinstance(document, dict) or not isinstance(document.get("sequences"), dict):
                    continue
                years = _YEAR.findall(descriptor["path"])
                dictionary_year = years[-1][1] or years[-1][0] if years else None
                if dictionary_year is None:
                    continue
                for sequence, variants in document["sequences"].items():
                    _check(cancelled)
                    if not isinstance(variants, dict):
                        continue
                    for kind in ("e", "m"):
                        definition = variants.get(kind)
                        if not isinstance(definition, dict):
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
                            table["coverage"]["native_sequence"] = str(sequence).zfill(4)
                            table["coverage"]["native_estimate_margin_variant"] = kind
                            tables[table["table_id"]] = table
                            native_schema_assets.add(target["asset_id"])

        family_samples = set()
        for index, asset in enumerate(assets):
            _check(cancelled)
            if index % 25 == 0:
                _emit(emit, f"Row {row}: profiled or described {profiled:,}/{len(assets):,} assets", artifact=asset["path"], operation="native profile", done=profiled, total=len(assets), unit="assets")
            if asset["role"] in {"metadata", "documentation", "transport_part"}:
                asset["profile_status"] = "documented metadata" if asset["role"] == "metadata" else "documentary evidence" if asset["role"] == "documentation" else "transport part; logical parent inventoried"
                profiled += 1
                continue
            if asset["asset_id"] in native_schema_assets:
                asset["profile_status"] = "recorded native schema reused"
                profiled += 1
                continue
            if not asset.get("local_path"):
                asset["profile_status"] = "recorded remote object; payload not read"
                if asset.get("storage_role") != "split_logical_original":
                    issues.append(_issue(row, "representation", f"Native schema/count not established from retained local metadata: {asset['path']}", asset.get("evidence", []), "Use its existing reader/profile or a targeted authorized read; bulk reacquisition is outside the census."))
                profiled += 1
                continue
            path = Path(asset["local_path"])
            fingerprint = _identity(VERSION, asset["asset_id"], asset.get("sha256"), asset.get("size_bytes"), asset.get("local_mtime_ns"),
                                    options.get("sample_rows", 1000), options.get("sample_bytes", 2 * 1024 ** 2), options.get("metadata_max_bytes", 16 * 1024 ** 2))
            saved = checkpoints.get("profiles", asset["asset_id"], fingerprint)
            if saved is not None and saved.get("status") == "complete":
                cached_profiles += 1
            else:
                try:
                    family = _identity(asset["product_id"], asset["format"])
                    local_options = dict(options)
                    if family in family_samples:
                        # Read only enough to establish the actual header of a
                        # repeated schema family; do not infer unchanged fields.
                        local_options["sample_rows"] = 1
                        local_options["sample_bytes"] = min(int(options.get("sample_bytes", 2 * 1024 ** 2)), 16384)
                    file_format = asset["format"]
                    if file_format in {"csv", "tsv", "txt", "csv.gz", "tsv.gz", "csv.bz2", "tsv.bz2", "csv.xz", "jsonl", "ndjson", "jsonl.gz", "ndjson.gz"}:
                        profile = _text_table(path, asset, local_options, budget)
                        saved = {"status": "complete", "profiles": [profile], "bytes_read": profile["bytes_read"]}
                        family_samples.add(family)
                    elif file_format == "parquet":
                        profile = _parquet_profile(path, asset, options, budget)
                        saved = {"status": "complete", "profiles": [profile], "bytes_read": profile["bytes_read"]}
                    elif file_format in {"xlsx", "xlsm"}:
                        profiles, read_bytes = _xlsx_profiles(path, asset, options, budget)
                        saved = {"status": "complete", "profiles": profiles, "bytes_read": read_bytes}
                    elif file_format in {"zip", "tar", "tar.gz", "tar.bz2", "tar.xz"}:
                        profile = _archive_profile(path, asset, options, budget, cancelled)
                        member_profiles = profile.pop("member_profiles", [])
                        saved = {"status": "complete", "archive": profile, "profiles": member_profiles, "bytes_read": profile["bytes_read"]}
                    elif file_format in {"json", "json.gz", "geojson"}:
                        body, complete, read_bytes = _payload_bytes(path, int(options.get("sample_bytes", 2 * 1024 ** 2)), budget)
                        if not complete:
                            raise MetadataLimit("JSON object exceeds the bounded prefix read; use its existing recorded schema/reader")
                        data = json.loads(body.decode("utf-8-sig"))
                        if isinstance(data, dict) and data.get("type") == "FeatureCollection":
                            values = data.get("features", [])
                            items = [item.get("properties", {}) for item in values[:int(options.get("sample_rows", 1000))]]
                            geometry_types = sorted({str(item.get("geometry", {}).get("type")) for item in values if isinstance(item.get("geometry"), dict)})
                        elif isinstance(data, list):
                            values = data
                            items = values[:int(options.get("sample_rows", 1000))]
                            geometry_types = None
                        else:
                            values, items, geometry_types = [data], [data], None
                        if not all(isinstance(item, dict) for item in items):
                            raise MetadataLimit("JSON has positional/scalar native structure; retain its reader instead of inventing column meanings")
                        names = sorted({name for item in items for name in item})
                        fields = _normalise_fields(names, [asset["path"]])
                        saved = {"status": "complete", "profiles": [{"fields": fields, "row_count": len(values), "evidence_class": "Measured",
                                  "sampling": {"scope": "complete JSON object; fields from bounded records", "rows": len(items), "geometry_types": geometry_types}}], "bytes_read": read_bytes}
                    else:
                        raise MetadataLimit(f"No bounded native reader for {file_format}; retained object and documentation are inventoried")
                    checkpoints.put("profiles", asset["asset_id"], fingerprint, saved)
                    payload_bytes += saved.get("bytes_read", 0)
                except InterruptedError:
                    raise
                except MetadataLimit as error:
                    saved = {"status": "limited", "message": str(error), "profiles": []}
                    asset["profile_status"] = "explicit representation limitation"
                    issues.append(_issue(row, "representation", f"{asset['path']}: {error}", asset.get("evidence", []) + [asset["path"]], "Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly."))
                except Exception as error:
                    saved = {"status": "failed", "message": str(error), "profiles": []}
                    asset["profile_status"] = "execution error"
                    issues.append(_error_issue(row, error, [asset["path"]]))
            if saved.get("archive"):
                asset["archive_inventory"] = saved["archive"]
                asset["profile_status"] = "archive directory described"
                if not saved["archive"].get("complete_member_inventory"):
                    issues.append(_issue(row, "representation", f"Partial archive member inventory: {asset['path']}", [asset["path"]], "Use retained member inventory to resolve names outside the bounded directory scan."))
            for profile in saved.get("profiles", []):
                if not profile.get("fields"):
                    issues.append(_issue(row, "representation", f"No established table schema for {asset['path']}#{profile.get('label', '')}", [asset["path"]], "Retain its workbook/native structure and resolve the header from documentation."))
                    continue
                schema = register_schema(profile["fields"], [asset["path"]], profile.get("evidence_class", "Measured"))
                table = _table(row, asset, schema, profile.get("label", asset["path"]), profile.get("row_count"), profile.get("evidence_class", "Measured"), asset.get("metadata", {}))
                table["sampling"] = profile.get("sampling", {})
                table["profile_method"] = "bounded local native inspection"
                if table["row_count"] is None:
                    recorded_count = _count(asset.get("metadata", {}))
                    if recorded_count is not None:
                        table.update(row_count=recorded_count, row_count_evidence="Recorded")
                tables[table["table_id"]] = table
                native_schema_assets.add(asset["asset_id"])
                asset["profile_status"] = "native structure described"
            profiled += 1
        result["tables"] = sorted(tables.values(), key=lambda item: item["table_id"])
        result["schemas"] = sorted(schemas.values(), key=lambda item: item["schema_id"])
        result["fields"] = sorted(field_definitions.values(), key=lambda item: item["field_id"])
        undescribed_fields = sum(not item.get("description") for item in field_definitions.values())
        tables_without_counts = sum(item.get("row_count") is None for item in tables.values())
        unclassified = sum(item["role"] == "unclassified" for item in assets)
        if undescribed_fields:
            issues.append(_issue(row, "documentation", f"{undescribed_fields:,} source-qualified field definitions have no supported meaning in the retained documentation read by this census.", result.get("evidence", []), "Resolve the specific field definitions from retained publisher dictionaries; leave unsupported meanings explicit."))
        if tables_without_counts:
            issues.append(_issue(row, "representation", f"{tables_without_counts:,} described tables have no complete recorded or measured row count; bounded prefixes are not full counts.", result.get("evidence", []), "Use existing complete receipts/footer counts where available; do not scale a prefix count into an exact total."))
        if unclassified:
            issues.append(_issue(row, "documentation", f"{unclassified:,} payload objects lack sufficient provenance to classify them as originals versus derivatives.", result.get("evidence", []), "Resolve roles from existing generation/acquisition receipts; omit them from claimed exact original-byte totals until resolved."))
        result["issues"] = list({item["issue_id"]: item for item in issues}.values())
        def qualify_reference(value):
            if not isinstance(value, str):
                return value
            base, separator, fragment = value.partition("#")
            target = assets_by_path.get(base)
            return target["evidence_reference"] + (separator + fragment if separator else "") if target else value
        def qualify_evidence(value):
            if isinstance(value, dict):
                for key, child in value.items():
                    if key == "evidence" and isinstance(child, list):
                        value[key] = list(dict.fromkeys(qualify_reference(item) for item in child))
                    elif isinstance(child, (dict, list)):
                        qualify_evidence(child)
            elif isinstance(value, list):
                for child in value:
                    if isinstance(child, (dict, list)):
                        qualify_evidence(child)
        for catalog in (result["assets"], result["tables"], result["schemas"], result["fields"], result["issues"]):
            qualify_evidence(catalog)
        result["profiled_utc"] = _now()
        result["metrics"] = {**result.get("metrics", {}), "assets_profiled": profiled, "assets_with_native_schema": len(native_schema_assets),
                             "tables_described": len(tables), "schemas_described": len(schemas), "fields_described": len(field_definitions),
                             "profile_limitations": sum(item["kind"] in {"representation", "documentation", "source_limitation"} for item in result["issues"]),
                             "profile_execution_errors": sum(item["kind"] == "execution" for item in result["issues"]),
                             "profile_metadata_bytes_read": metadata_bytes, "profile_payload_decoded_or_metadata_bytes_read": payload_bytes,
                             "artifact_profiles_reused": cached_profiles}
        _emit(emit, f"Row {row}: {profiled:,} assets described; {len(tables):,} tables, {len(schemas):,} distinct schemas", operation="profile complete", done=profiled, total=len(assets), unit="assets")
        return result
    finally:
        checkpoints.close()
