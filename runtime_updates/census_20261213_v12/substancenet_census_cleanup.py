"""Reclaim only superseded runtime catalogs after successful publication.

Source data, artifact checkpoints, owner state, repair workspaces, current
receipts, and active catalog handles are outside the deletion candidates.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import uuid

from substancenet_census_storage import stream_json


_CATALOG_NAME = re.compile(
    r"(?:decoded-cache-|profile-catalog-|(?:inventory|profile|write_metadata_checkpoint\.result|synthesize\.result)\.(?:legacy-)?catalog-)"
    r"[0-9a-f]{32}\.sqlite"
)
_RECEIPT_NAME = re.compile(r"(?:inventory|profile|write_metadata_checkpoint\.result|synthesize\.result)\.json(?:\.catalog-import\.json)?")


def _metadata(path):
    value = path.stat(follow_symlinks=False)
    return {"device": value.st_dev, "inode": value.st_ino, "size_bytes": value.st_size,
            "mtime_ns": value.st_mtime_ns, "mode": value.st_mode, "uid": value.st_uid, "links": value.st_nlink}


def _ordinary(value):
    return stat.S_ISREG(value["mode"]) and value["uid"] == os.geteuid() and value["links"] == 1


def _catalog_file(path):
    """Recognize this runtime's database format without executing any code."""
    connection = None
    try:
        connection = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
        if connection.execute("PRAGMA user_version").fetchone()[0] not in {1, 2}:
            return False
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        return tables == {"nodes", "children", "names"}
    except sqlite3.Error:
        return False
    finally:
        if connection is not None:
            connection.close()


def inspect_runtime_catalogs(workspace, protected_paths=()):
    supplied = Path(workspace).expanduser()
    if supplied.is_symlink():
        return {"state": "held", "blocked_reasons": ["Workspace is a symbolic link"], "candidates": [], "reclaimable_bytes": 0}
    root = supplied.resolve(strict=True)
    protected = set()
    blocked = []
    for name in protected_paths:
        path = Path(name).resolve()
        if path.is_relative_to(root):
            protected.add(path)

    def retain_reference(receipt, value):
        if not isinstance(value, dict) or value.get("version") != 1 or not isinstance(value.get("catalog_file"), str):
            blocked.append("Unrecognized catalog reference in " + str(receipt.relative_to(root)))
            return
        candidate = receipt.parent / value["catalog_file"]
        resolved = candidate.resolve()
        if (not resolved.is_relative_to(root) or candidate.is_symlink() or not resolved.is_file()
                or any(parent.is_symlink() for parent in candidate.parents if parent != root and parent.is_relative_to(root))):
            blocked.append("Missing or unsafe catalog reference in " + str(receipt.relative_to(root)))
            return
        protected.add(resolved)

    def references(receipt, value):
        if isinstance(value, dict):
            if "_census_storage" in value:
                retain_reference(receipt, value["_census_storage"])
            if "catalog_file" in value:
                retain_reference(receipt, value)
            for key, child in value.items():
                if key != "_census_storage" and isinstance(child, (dict, list)):
                    references(receipt, child)
        elif isinstance(value, list):
            for child in value:
                references(receipt, child)

    potential = []
    def walk_error(error):
        blocked.append("Workspace directory could not be inspected: " + str(error.filename or root))

    for directory, directories, filenames in os.walk(root, followlinks=False, onerror=walk_error):
        location = Path(directory)
        for name in directories:
            if (location / name).is_symlink():
                blocked.append("Uninspected symbolic-link directory: " + str((location / name).relative_to(root)))
        directories[:] = [name for name in directories if not (location / name).is_symlink()]
        for filename in filenames:
            path = location / filename
            if path.is_symlink():
                if path.suffix == ".json":
                    blocked.append("Uninspected symbolic-link receipt: " + str(path.relative_to(root)))
                continue
            relative = path.relative_to(root)
            if (_CATALOG_NAME.fullmatch(filename) and (len(relative.parts) == 1 or
                    (len(relative.parts) == 2 and re.fullmatch(r"row_[0-9]{2}", relative.parts[0])))):
                metadata = _metadata(path)
                if _ordinary(metadata) and _catalog_file(path):
                    potential.append({"path": str(path), "relative_path": str(relative), **metadata})
            if path.suffix != ".json":
                continue
            # Receipt handles are small. Large legacy payloads do not become
            # deletion authority; if they contain a reference, retain all
            # candidate catalogs until that reference is understood.
            if path.stat().st_size > 128 * 1024:
                marker = False
                with path.open("rb") as stream:
                    tail = b""
                    while chunk := stream.read(65536):
                        body = tail + chunk
                        if b'"catalog_file"' in body or b'"_census_storage"' in body:
                            marker = True
                            break
                        tail = body[-32:]
                if marker:
                    blocked.append("Large catalog-reference document requires retention: " + str(relative))
                continue
            body = path.read_bytes()
            try:
                value = json.loads(body)
            except (ValueError, UnicodeError):
                if _RECEIPT_NAME.fullmatch(filename) or b'"catalog_file"' in body or b'"_census_storage"' in body:
                    blocked.append("Malformed receipt reference: " + str(relative))
                continue
            if filename.endswith(".catalog-import.json"):
                if not isinstance(value, dict) or "reference" not in value:
                    blocked.append("Malformed legacy receipt reference: " + str(relative))
                else:
                    retain_reference(path, value["reference"])
            elif _RECEIPT_NAME.fullmatch(filename) and (
                    not isinstance(value, dict) or ("_census_storage" not in value and not isinstance(value.get("record"), dict))):
                blocked.append("Unrecognized source receipt: " + str(relative))
            references(path, value)

    candidates = [item for item in potential if Path(item["path"]) not in protected]
    return {"state": "held" if blocked else "ready", "workspace": str(root),
            "catalogs_total": len(potential), "catalog_bytes": sum(item["size_bytes"] for item in potential),
            "protected_catalogs": sum(Path(item["path"]) in protected for item in potential),
            "unreferenced_catalogs": len(candidates), "reclaimable_bytes": sum(item["size_bytes"] for item in candidates),
            "protected_paths": sorted(map(str, protected)), "blocked_reasons": list(dict.fromkeys(blocked)),
            "candidates": candidates}


def reclaim_runtime_catalogs(workspace, protected_paths=(), *, completed=False, published=False,
                             active_workers=0, analysis_active=False):
    if not completed or not published or active_workers or analysis_active:
        return {"state": "deferred", "deleted_catalogs": 0, "reclaimed_bytes": 0,
                "reason": "Cleanup requires a completed, confirmed-published census with no active workers or analysis"}
    try:
        inspection = inspect_runtime_catalogs(workspace, protected_paths)
    except (OSError, ValueError, RecursionError) as error:
        return {"state": "held", "deleted_catalogs": 0, "reclaimed_bytes": 0,
                "reason": "Runtime catalog references could not be verified: " + type(error).__name__}
    if inspection["blocked_reasons"]:
        return {**inspection, "deleted_catalogs": 0, "reclaimed_bytes": 0}
    root = Path(inspection["workspace"])
    audit_path = root / "runtime-catalog-cleanup" / (uuid.uuid4().hex + ".json")
    audit = {"version": 1, "state": "prepared", "created_utc": datetime.now(timezone.utc).isoformat(),
             "authorization": "Completed census and final publication confirmed; superseded runtime-only catalogs",
             "inspection": inspection, "deleted": [], "errors": []}
    try:
        stream_json(audit_path, audit)
    except OSError as error:
        return {"state": "held", "deleted_catalogs": 0, "reclaimed_bytes": 0,
                "reason": "Cleanup audit could not be saved: " + type(error).__name__}
    reclaimed = 0
    deleted = 0
    for item in inspection["candidates"]:
        path = Path(item["path"])
        try:
            if path.resolve() != path or not path.resolve().is_relative_to(root):
                raise ValueError("Catalog path changed after inspection")
            current = _metadata(path)
            if any(current[key] != item[key] for key in current) or not _ordinary(current):
                raise ValueError("Catalog changed after inspection")
            companions = []
            for suffix in ("-wal", "-shm"):
                companion = Path(str(path) + suffix)
                if companion.exists() or companion.is_symlink():
                    metadata = _metadata(companion)
                    if not _ordinary(metadata):
                        raise ValueError("Catalog companion is not an ordinary runtime file")
                    companions.append((companion, metadata))
            path.unlink()
            reclaimed += item["size_bytes"]
            deleted += 1
            audit["deleted"].append({"path": item["relative_path"], "size_bytes": item["size_bytes"]})
            for companion, metadata in companions:
                if _metadata(companion) != metadata:
                    raise ValueError("Catalog companion changed after inspection")
                companion.unlink()
                reclaimed += metadata["size_bytes"]
                audit["deleted"].append({"path": str(companion.relative_to(root)), "size_bytes": metadata["size_bytes"]})
        except (OSError, ValueError) as error:
            audit["errors"].append({"path": item["relative_path"], "error": type(error).__name__})
    audit.update(state="complete" if not audit["errors"] else "partial", deleted_catalogs=deleted, reclaimed_bytes=reclaimed)
    try:
        stream_json(audit_path, audit)
    except OSError as error:
        return {"state": "partial", "deleted_catalogs": deleted, "reclaimed_bytes": reclaimed,
                "audit_path": str(audit_path), "errors": audit["errors"],
                "reason": "Prepared cleanup audit retained; final audit save failed: " + type(error).__name__}
    return {"state": audit["state"], "deleted_catalogs": deleted, "reclaimed_bytes": reclaimed,
            "protected_catalogs": inspection["protected_catalogs"], "audit_path": str(audit_path), "errors": audit["errors"]}
