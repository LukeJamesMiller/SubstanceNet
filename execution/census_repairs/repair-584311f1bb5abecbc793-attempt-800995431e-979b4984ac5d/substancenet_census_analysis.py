"""Evidence-based SubstanceNet census synthesis; no collection or construction.

The inputs are the inventory/profiling records produced by the census runtime.
All counts retain their scope. Candidate identifier links are not measured joins.
Large catalogs use bounded JSONL shards and all publications use atomic replaces.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from contextvars import ContextVar
from datetime import datetime, timezone
import csv
import errno
import functools
import hashlib
import heapq
from itertools import chain, islice
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

VERSION = "2026-12-census-analysis-2"
CATALOG_SHARD_BYTES = 16 * 1024 * 1024
KNOWN_EVIDENCE = {"Measured", "Recorded"}
ORIGINAL_ROLES = {"original", "logical_original"}
INTERPRETATION_ROLES = {"metadata", "documentation", "dictionary", "sidecar"}


class _Workspace:
    """Disk-backed intermediate catalogs with a fixed SQLite page cache.

    The directory belongs to the store, so returned lazy containers remain
    readable until the caller has serialized and released them. No source
    payload, metadata record, field, or measurement group is discarded.
    """
    def __init__(self, directory=None):
        from substancenet_census_storage import SQLiteStore
        self.owner = tempfile.TemporaryDirectory(prefix="census-analysis-", dir=directory)
        self.path = Path(self.owner.name)
        self.store = SQLiteStore(self.path / "records.sqlite3")
        self.store._analysis_temporary_directory = self.owner
        self.ordering = sqlite3.connect(self.path / "indexes.sqlite3")
        self.ordering.execute("PRAGMA cache_size=-2048")
        self.ordering.execute("PRAGMA temp_store=FILE")
        self.ordering.execute("CREATE TABLE unique_values (namespace TEXT, value TEXT, PRIMARY KEY(namespace,value)) WITHOUT ROWID")
        self.ordering.execute("CREATE TABLE ordered_members (namespace TEXT, member TEXT, ordering TEXT)")
        self.ordering.create_collation("python_order", lambda a, b: (json.loads(a) > json.loads(b)) - (json.loads(a) < json.loads(b)))
        self.counter = 0

    def name(self, prefix):
        self.counter += 1
        return prefix + "-" + str(self.counter)

    def mapping(self, prefix="map"):
        return self.store.mapping(self.name(prefix))

    def sequence(self, values=(), prefix="sequence"):
        result = self.store.sequence(self.name(prefix))
        result.extend(values)
        return result

    def unique(self):
        return _DiskSet(self, self.name("unique"))

    def sorted_values(self, values, key):
        name = self.name("ordering")
        for identity, value in values.items():
            self.ordering.execute("INSERT INTO ordered_members VALUES (?,?,?)", (name, identity, json.dumps(key(value), ensure_ascii=False)))
        try:
            for (identity,) in self.ordering.execute("SELECT member FROM ordered_members WHERE namespace=? ORDER BY ordering COLLATE python_order", (name,)):
                yield values[identity]
        finally:
            self.ordering.execute("DELETE FROM ordered_members WHERE namespace=?", (name,))


class _DiskSet:
    def __init__(self, workspace, namespace):
        self.workspace, self.namespace = workspace, namespace

    def add(self, value):
        encoded = json.dumps(value, sort_keys=True, ensure_ascii=False)
        cursor = self.workspace.ordering.execute("INSERT OR IGNORE INTO unique_values VALUES (?,?)", (self.namespace, encoded))
        return bool(cursor.rowcount)

    def __contains__(self, value):
        encoded = json.dumps(value, sort_keys=True, ensure_ascii=False)
        return self.workspace.ordering.execute("SELECT 1 FROM unique_values WHERE namespace=? AND value=?", (self.namespace, encoded)).fetchone() is not None

    def __len__(self):
        return self.workspace.ordering.execute("SELECT count(*) FROM unique_values WHERE namespace=?", (self.namespace,)).fetchone()[0]

    def clear(self):
        self.workspace.ordering.execute("DELETE FROM unique_values WHERE namespace=?", (self.namespace,))

    def __iter__(self):
        for (value,) in self.workspace.ordering.execute("SELECT value FROM unique_values WHERE namespace=? ORDER BY value COLLATE python_order", (self.namespace,)):
            yield json.loads(value)


_ACTIVE_WORKSPACE = ContextVar("census_analysis_workspace", default=None)


def _workspace():
    return _ACTIVE_WORKSPACE.get() or _Workspace()


def _bounded_working_set(function):
    @functools.wraps(function)
    def run(*args, **kwargs):
        if _ACTIVE_WORKSPACE.get() is not None:
            return function(*args, **kwargs)
        workspace = _Workspace()
        token = _ACTIVE_WORKSPACE.set(workspace)
        try:
            return function(*args, **kwargs)
        finally:
            workspace.store.close()
            workspace.ordering.close()
            _ACTIVE_WORKSPACE.reset(token)
    return run


def _json_chunks(value, *, compact=True, public=True, ensure_ascii=False):
    """Encode lazy records incrementally without converting them to dict/list."""
    separator = "," if compact else ", "
    colon = ":" if compact else ": "
    if isinstance(value, Mapping):
        yield "{"
        first = True
        for key in sorted(value, key=str):
            if public and (str(key).startswith("_") or key in {"probe_budget", "cancelled", "emit"}):
                continue
            if not first:
                yield separator
            first = False
            yield from _json_chunks(str(key), compact=compact, public=public, ensure_ascii=ensure_ascii)
            yield colon
            yield from _json_chunks(value[key], compact=compact, public=public, ensure_ascii=ensure_ascii)
        yield "}"
    elif isinstance(value, (Sequence, set)) and not isinstance(value, (str, bytes, bytearray)):
        yield "["
        for position, item in enumerate(value):
            if position:
                yield separator
            yield from _json_chunks(item, compact=compact, public=public, ensure_ascii=ensure_ascii)
        yield "]"
    elif isinstance(value, str):
        if public:
            try:
                from substancenet_execution_state import redact
                value = redact(value)
            except ImportError:
                for name, secret in os.environ.items():
                    if len(secret) >= 8 and any(part in name.upper() for part in ("TOKEN", "PASSWORD", "SECRET", "API_KEY")):
                        value = value.replace(secret, "[REDACTED]")
        yield '"'
        for start in range(0, len(value), 65536):
            yield json.dumps(value[start:start + 65536], ensure_ascii=ensure_ascii)[1:-1]
        yield '"'
    elif value is None or isinstance(value, (int, float, bool)):
        yield json.dumps(value)
    elif isinstance(value, Path) or not public:
        yield from _json_chunks(str(value), compact=compact, public=public, ensure_ascii=ensure_ascii)
    else:
        yield "null"


def _now():
    return datetime.now(timezone.utc).isoformat()


def _identity(prefix, value):
    digest = hashlib.sha256()
    for chunk in _json_chunks(value, compact=False, public=False):
        digest.update(chunk.encode("utf-8"))
    return prefix + "-" + digest.hexdigest()[:24]


def _safe(value):
    """Public receipts never serialize runtime objects or credential values."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    # Filtering and redaction happen in the streaming serializer. Returning a
    # lazy catalog here must not duplicate its nested records in Python RAM.
    if isinstance(value, (Mapping, Sequence, set)):
        return value
    return None


def _encoded(value):
    return "".join(_json_chunks(value))


def _atomic_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            if isinstance(text, str):
                stream.write(text)
            else:
                for chunk in text:
                    stream.write(chunk)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
    return path


def _atomic_json(path, value, public=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            for chunk in _json_chunks(value, public=public):
                stream.write(chunk)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
    return path


def _relative(repository, path):
    return Path(path).resolve().relative_to(Path(repository).resolve()).as_posix()


def _check(cancelled):
    if cancelled is not None and cancelled():
        raise InterruptedError("Census synthesis interrupted; completed catalogs are retained")


def _activity(emit, message, **details):
    if emit is not None:
        emit(message, **details)


def _catalog(repository, directory, name, records, cancelled=None):
    """Stream complete records into bounded shards and lossless fragments.

    Only a 1 MiB text fragment or small record is held in memory. A record with
    millions of members is serialized to temporary disk before fragmentation;
    neither its full JSON string nor a second UTF-8 copy is constructed.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    shards, fragment_shards = [], []
    shard_stream = None
    temporary = None
    byte_count = count = total_count = 0

    def flush():
        nonlocal shard_stream, temporary, byte_count, count
        if shard_stream is None:
            return
        shard_stream.flush()
        os.fsync(shard_stream.fileno())
        shard_stream.close()
        path = directory / (name + "-" + str(len(shards) + 1).zfill(5) + ".jsonl")
        os.replace(temporary, path)
        shards.append({"path": _relative(repository, path), "records": count, "bytes": byte_count})
        shard_stream, temporary, byte_count, count = None, None, 0, 0

    try:
        with tempfile.SpooledTemporaryFile(max_size=1024 * 1024, mode="w+", encoding="utf-8", dir=directory) as record_stream:
            for record in records:
                _check(cancelled)
                record_stream.seek(0)
                record_stream.truncate()
                digest, serialized_size = hashlib.sha256(), 0
                for chunk in _json_chunks(record):
                    data = chunk.encode("utf-8")
                    digest.update(data)
                    serialized_size += len(data)
                    record_stream.write(chunk)
                record_stream.seek(0)
                if serialized_size + 1 > CATALOG_SHARD_BYTES:
                    references, sequence = [], 0
                    record_digest = digest.hexdigest()
                    while True:
                        chunk = record_stream.read(1024 * 1024)
                        if not chunk:
                            break
                        _check(cancelled)
                        sequence += 1
                        fragment = {"record_sha256": record_digest, "sequence": sequence, "json_text": chunk}
                        path = directory / f"{name}-record-{record_digest[:20]}-fragment-{sequence:05d}.jsonl"
                        _atomic_json(path, fragment, public=False)
                        size = path.stat().st_size
                        if size > CATALOG_SHARD_BYTES:
                            raise ValueError("A metadata text fragment exceeds the catalog shard size")
                        entry = {"path": _relative(repository, path), "records": 1, "bytes": size, "sequence": sequence}
                        references.append(entry["path"])
                        fragment_shards.append(entry)
                    identity_keys = ("row", "asset_id", "table_id", "schema_id", "product_id", "object_id", "field_id", "relationship_id", "issue_id", "decision_id", "measurement_id", "name", "path", "role", "format", "row_count", "size_bytes")
                    descriptor = {key: record[key] for key in identity_keys if key in record and isinstance(record[key], (str, int, float, bool, type(None))) and len(str(record[key])) < 4096}
                    descriptor["fragmented_record"] = {"encoding": "JSON text segments", "fragments": references,
                        "serialized_utf8_bytes": serialized_size, "sha256": record_digest,
                        "reconstruction": "Read each fragment in listed order, concatenate json_text strings without separators, then parse JSON. The reconstructed object is the complete catalog record."}
                    record_stream.seek(0)
                    record_stream.truncate()
                    text = _encoded(descriptor)
                    record_stream.write(text)
                    record_stream.seek(0)
                    serialized_size = len(text.encode("utf-8"))
                if shard_stream is not None and byte_count + serialized_size + 1 > CATALOG_SHARD_BYTES:
                    flush()
                if shard_stream is None:
                    handle, temporary = tempfile.mkstemp(prefix="." + name + "-shard-", dir=directory)
                    shard_stream = os.fdopen(handle, "w", encoding="utf-8")
                while True:
                    chunk = record_stream.read(1024 * 1024)
                    if not chunk:
                        break
                    shard_stream.write(chunk)
                shard_stream.write("\n")
                byte_count += serialized_size + 1
                count += 1
                total_count += 1
        flush()
    finally:
        if shard_stream is not None:
            shard_stream.close()
        if temporary is not None:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass
    if not shards:
        path = directory / (name + "-00001.jsonl")
        _atomic_text(path, "")
        shards = [{"path": _relative(repository, path), "records": 0, "bytes": 0}]
    return {"name": name, "records": total_count, "shards": shards, "fragment_shards": fragment_shards,
            "fragmentation": "Oversized complete records use lossless referenced JSON text segments; no metadata fields or members are dropped" if fragment_shards else None}


def _asset_records(records):
    for source in records:
        row = int(source["row"])
        for entry in source.get("assets", []):
            item = dict(entry)
            item["row"] = row
            item.setdefault("asset_id", _identity("asset", [row, item.get("path"), item.get("product_id")]))
            yield item


def _table_records(records):
    for source in records:
        row = int(source["row"])
        for entry in source.get("tables", []):
            item = dict(entry)
            item["row"] = row
            item.setdefault("table_id", _identity("table", [row, item.get("asset_id"), item.get("path")]))
            yield item


def _schema_records(records):
    seen = _workspace().unique()
    for source in records:
        for entry in source.get("schemas", []):
            item = dict(entry)
            item["row"] = int(source["row"])
            if "schema_id" not in item:
                item["schema_id"] = _identity("schema", [item["row"], item.get("fields")])
            key = (item["row"], item["schema_id"])
            if key not in seen:
                seen.add(key)
                yield item


def _field_records(records):
    """A source-qualified field record is not a shared semantic variable."""
    seen = _workspace().unique()
    for source in records:
        for entry in source.get("fields", []):
            field = {"name": entry} if isinstance(entry, str) else dict(entry)
            field["row"] = int(source["row"])
            field.setdefault("field_id", _identity("field", [field["row"], field.get("schema_id"), field.get("name"), field.get("product_id")]))
            if field["field_id"] not in seen:
                seen.add(field["field_id"])
                yield field
    for schema in _schema_records(records):
        for position, entry in enumerate(schema.get("fields", [])):
            field = {"name": entry} if isinstance(entry, str) else dict(entry)
            field.update(row=schema["row"], schema_id=schema["schema_id"])
            field.setdefault("schema_ids", [schema["schema_id"]])
            field.setdefault("position", position)
            field.setdefault("field_id", _identity("field", [schema["row"], schema["schema_id"], position, field.get("name")]))
            if field["field_id"] not in seen:
                seen.add(field["field_id"])
                yield field


def _issue(kind, message, next_action, evidence=None, row=None, severity="limitation", **extra):
    item = {"kind": kind, "severity": severity, "message": message,
            "next_action": next_action, "evidence": evidence or [], **extra}
    if row is not None:
        item["row"] = int(row)
    item["issue_id"] = _identity("issue", [kind, row, message, evidence])
    return item


def _unique_issues(records, additional=()):
    workspace = _workspace()
    result, seen = workspace.sequence(prefix="issues"), workspace.unique()
    for source in records:
        for issue in source.get("issues", []):
            item = dict(issue) if isinstance(issue, Mapping) else {"message": str(issue)}
            item.setdefault("row", int(source["row"]))
            item.setdefault("kind", "documentation")
            item.setdefault("severity", "limitation")
            if "issue_id" not in item:
                item["issue_id"] = _identity("issue", item)
            if item["issue_id"] not in seen:
                result.append(item)
                seen.add(item["issue_id"])
    for issue in additional:
        if issue["issue_id"] not in seen:
            result.append(issue)
            seen.add(issue["issue_id"])
    return result


def _validate_references(source_records):
    workspace = _workspace()
    findings = workspace.sequence(prefix="reference-issues")
    for source in source_records:
        row = int(source["row"])
        identities = {}
        for category, field in (("asset", "asset_id"), ("table", "table_id"), ("schema", "schema_id")):
            identities[category] = workspace.unique()
            duplicate = False
            for item in source.get(category + "s", []):
                value = item.get(field)
                duplicate |= value is None or not identities[category].add(value)
            if duplicate and category in {"asset", "table"}:
                findings.append(_issue("execution", f"{category.capitalize()} identities are missing or repeated in the source catalog", "Repair the affected source catalog and resume the census", row=row, severity="error"))
        for table in source.get("tables", []):
            if table.get("asset_id") not in identities["asset"]:
                findings.append(_issue("execution", "A table refers to an asset absent from its source inventory", "Repair the table-to-asset reference and resume", [table.get("table_id"), table.get("asset_id")], row, severity="error"))
            if table.get("schema_id") is not None and table["schema_id"] not in identities["schema"]:
                findings.append(_issue("execution", "A table refers to a schema absent from its source profile", "Repair the table-to-schema reference and resume", [table.get("table_id"), table.get("schema_id")], row, severity="error"))
    return findings


def _evidence_coverage(source_records):
    """A successful old bounded pass is not a complete native evidence receipt."""
    workspace = _workspace()
    rows = []
    pending = workspace.sequence(prefix="pending-native-sources")
    findings = workspace.sequence(prefix="native-evidence-issues")
    for source in source_records:
        row = int(source["row"])
        coverage = source.get("evidence_completion") or {}
        excluded = source.get("collection_state") == "Excluded from first version"
        complete = bool(coverage.get("complete")) if coverage else excluded
        if complete:
            rows.append(row)
            continue
        pending.append({"row": row, "name": source.get("name"), "assets_pending": coverage.get("assets_pending"),
                        "products_pending": coverage.get("products_pending"), "metadata_pending": coverage.get("metadata_pending"),
                        "pending": coverage.get("pending", []), "reason": "Native evidence completion has not been established"})
        findings.append(_issue("resource" if any(item.get("kind") == "resource" for item in coverage.get("pending", [])) else "execution",
                               "Native census evidence remains unfinished for source row " + str(row),
                               "Resume the pending artifact/product work; earlier bounded profiling receipts are not completion evidence",
                               workspace.sequence((item.get("path") or item.get("asset_id") for item in coverage.get("pending", [])), "pending-evidence"), row,
                               severity="pending", code="unfinished_native_evidence"))
    return {"complete": not pending, "complete_source_rows": rows, "pending_sources": pending,
            "sources_complete": len(rows), "sources_pending": len(pending)}, findings


def _recorded_domains(source_records):
    """Keep complete key sets on disk; sample counts are never treated as sets."""
    workspace = _workspace()
    for source in source_records:
        row = int(source["row"])
        for table in source.get("tables", []):
            coverage_summary = table.get("coverage_summary")
            summaries = table.get("key_summaries") or (coverage_summary.get("key_summaries", []) if isinstance(coverage_summary, Mapping) else [])
            if isinstance(summaries, Mapping):
                summaries = [summaries]
            for summary in summaries or []:
                if not isinstance(summary, Mapping) or summary.get("complete") is not True:
                    continue
                values, namespace = summary.get("values"), summary.get("namespace")
                evidence = summary.get("evidence") or table.get("evidence", [])
                if not namespace or not isinstance(values, Sequence) or isinstance(values, str) or not evidence:
                    continue
                unique = workspace.unique()
                for value in values:
                    unique.add(_encoded(value))
                keys = workspace.sequence(unique, "domain-keys")
                dimensions = {name: summary.get(name) for name in ("namespace", "geography_vintage", "time_period", "population", "grain")}
                yield {"domain_id": _identity("key-domain", [row, table.get("table_id"), dimensions, keys]),
                       "row": row, "table_id": table.get("table_id"), "dimensions": dimensions,
                       "values": keys, "keys": len(keys), "fields": summary.get("fields", []),
                       "counts": summary.get("counts"), "evidence": evidence,
                       "evidence_label": "Recorded", "scope": "Complete recorded native key set; no payload join or common cohort selected"}


@_bounded_working_set
def _coverage_comparisons(source_records, baseline_rows=()):
    workspace = _workspace()
    connection = workspace.ordering
    table = workspace.name("coverage").replace("-", "_")
    connection.execute(f"CREATE TABLE {table} (scope TEXT, row INTEGER, value TEXT, PRIMARY KEY(scope,row,value)) WITHOUT ROWID")
    connection.execute(f"CREATE INDEX {table}_by_value ON {table}(scope,value,row)")
    scopes = workspace.mapping("coverage-scopes")
    for domain in _recorded_domains(source_records):
        scope = _encoded(domain["dimensions"])
        if scope not in scopes:
            scopes[scope] = {"domain_ids": [], "rows": []}
        detail = scopes[scope]
        detail["domain_ids"].append(domain["domain_id"])
        if domain["row"] not in detail["rows"]:
            detail["rows"].append(domain["row"])
        connection.executemany(f"INSERT OR IGNORE INTO {table} VALUES (?,?,?)", ((scope, domain["row"], key) for key in domain["values"]))
    results = workspace.sequence(prefix="coverage-comparisons")
    baseline_rows = set(baseline_rows)
    for scope, detail in scopes.items():
        dimensions = json.loads(scope)
        rows = sorted(detail["rows"])
        unresolved = [name for name in ("geography_vintage", "time_period", "population", "grain") if dimensions.get(name) is None]
        union = connection.execute(f"SELECT count(DISTINCT value) FROM {table} WHERE scope=?", (scope,)).fetchone()[0]
        joint = connection.execute(f"SELECT count(*) FROM (SELECT value FROM {table} WHERE scope=? GROUP BY value HAVING count(*)=?)", (scope, len(rows))).fetchone()[0]
        baseline_placeholders = ",".join("?" for _ in baseline_rows)
        for row in rows:
            count = connection.execute(f"SELECT count(*) FROM {table} WHERE scope=? AND row=?", (scope, row)).fetchone()[0]
            unique = connection.execute(f"SELECT count(*) FROM {table} a WHERE a.scope=? AND a.row=? AND NOT EXISTS (SELECT 1 FROM {table} b WHERE b.scope=a.scope AND b.value=a.value AND b.row!=a.row)", (scope, row)).fetchone()[0]
            new = connection.execute(f"SELECT count(*) FROM {table} a WHERE a.scope=? AND a.row=? AND NOT EXISTS (SELECT 1 FROM {table} b WHERE b.scope=a.scope AND b.value=a.value AND b.row IN ({baseline_placeholders}))", (scope, row, *baseline_rows)).fetchone()[0] if baseline_rows else None
            results.append({"comparison_id": _identity("coverage-effect", [scope, row]), "row": row,
                            "dimensions": dimensions, "source_keys": count, "available_source_rows": rows,
                            "alignment_established": not unresolved, "unresolved_alignment_dimensions": unresolved,
                            "union_keys": union, "joint_keys": joint, "keys_unique_to_source": unique,
                            "new_keys_above_available_baseline": new,
                            "baseline_rows_with_complete_domains": sorted(set(rows) & baseline_rows),
                            "all_baseline_sources_represented": baseline_rows <= set(rows) if baseline_rows else None,
                            "evidence_label": "Recorded", "evidence": detail["domain_ids"],
                            "scope": "Set counts of complete recorded native key domains in the stated namespace and supplied dimensions. Missing alignment dimensions remain unresolved; lexical key overlap does not establish a geographically or temporally aligned cohort. Counts are keys, not unique observations; row multiplicity and join sizes are not inferred."})
    connection.execute(f"DROP TABLE {table}")
    return results


def _decision_register(issues):
    workspace = _workspace()
    groups = workspace.mapping("decision-groups")
    for finding in issues:
        key = (finding.get("kind"), finding.get("code"), finding.get("next_action"), bool(finding.get("owner_input_required")))
        identity = _identity("decision", key)
        if identity not in groups:
            groups[identity] = {"decision_id": identity, "kind": finding.get("kind"),
                "severity": finding.get("severity"), "summary": finding.get("message"),
                "next_action": finding.get("next_action"), "owner_input_required": bool(finding.get("owner_input_required")),
                "source_rows": [], "issue_ids": [], "affected_findings": 0}
        entry = groups[identity]
        if finding.get("row") is not None and finding["row"] not in entry["source_rows"]:
            entry["source_rows"].append(finding["row"])
        entry["issue_ids"].append(finding["issue_id"])
        entry["affected_findings"] += 1
    for entry in groups.values():
        entry["source_rows"] = sorted(entry["source_rows"])
    return workspace.sequence(groups.values(), "decisions")


def _key_family(name):
    clean = re.sub(r"[^a-z0-9]", "", str(name).lower())
    if clean in {"npi", "prscrbrnpi", "provideridnpi", "nationalprovideridentifier"}:
        return "provider_npi"
    if clean in {"zip", "zipcode", "zip5", "prscrbrzip5", "providerzip", "mailingzipcode"} or clean.endswith("zipcode"):
        return "postal_zip"
    if "zcta" in clean:
        return "census_zcta"
    if clean in {"ori", "agencyori", "originatingagencyidentifier"}:
        return "agency_ori"
    if clean in {"countyfips", "fipscode", "fips", "countyfp", "countygeoid", "countycode", "geoidcounty", "originfips", "destinationfips", "residencecounty", "workcounty", "county1", "county2"} or ("county" in clean and "fips" in clean):
        return "county_code_candidate"
    if clean in {"statefips", "statefp", "statecode"}:
        return "state_code_candidate"
    if clean in {"geoid", "geoid2", "geographicidentifier", "geoiddata"}:
        return "geographic_identifier_unresolved"
    if clean in {"county", "countyname"}:
        return "county_name_candidate"
    return None


@_bounded_working_set
def build_relationships(source_records):
    """Aggregate memberships directly; retain no per-table occurrence copies."""
    workspace = _workspace()
    schemas = workspace.mapping("identifier-schema-names")
    for schema in _schema_records(source_records):
        schemas[_encoded([int(schema["row"]), schema["schema_id"]])] = workspace.sequence((name for field in schema.get("fields", []) if (name := (field if isinstance(field, str) else field.get("name"))) and _key_family(name)), "identifier-field-names")
    groups, per_source = {}, defaultdict(set)
    relationships = workspace.sequence(prefix="relationships")
    domain_ids = workspace.mapping("source-key-domain-ids")
    for domain in _recorded_domains(source_records):
        key = str(domain["row"])
        if key not in domain_ids:
            domain_ids[key] = []
        domain_ids[key].append(domain["domain_id"])
    for source in source_records:
        row = int(source["row"])
        for relationship in source.get("relationships", []):
            if not isinstance(relationship, Mapping):
                continue
            item = dict(relationship)
            item.setdefault("row", row)
            item.setdefault("status", "conditional")
            if item["status"] == "established" and not item.get("evidence"):
                item["status"] = "unresolved"
                item["reason"] = "Established relationship claim has no linked evidence"
            if "relationship_id" not in item:
                item["relationship_id"] = _identity("relationship", item)
            relationships.append(item)
        for table in source.get("tables", []):
            names = workspace.unique()
            for key in table.get("keys", []) or []:
                columns = [key] if isinstance(key, str) else key.get("columns") or key.get("fields") or [key.get("name")]
                if isinstance(columns, str):
                    columns = [columns]
                for name in columns:
                    if name:
                        names.add(name)
            for name in schemas.get(_encoded([row, table.get("schema_id")]), []):
                names.add(name)
            for name in names:
                family = _key_family(name)
                if not family:
                    continue
                if family not in groups:
                    groups[family] = {"members": workspace.mapping("identifier-members"), "rows": set(), "occurrences": 0}
                group = groups[family]
                group["rows"].add(row)
                group["occurrences"] += 1
                per_source[row].add(family)
                member_key = [row, table.get("schema_id"), name]
                member_id = _identity("identifier-member", [family, *member_key])
                if member_id not in group["members"]:
                    group["members"][member_id] = {
                        "relationship_id": member_id, "kind": "identifier_membership", "namespace": family,
                        "status": "conditional", "row": row, "schema_id": table.get("schema_id"), "field": name,
                        "table_count": 0, "example_table_ids": [],
                        "all_tables_selector": {"catalog": "tables", "row": row, "schema_id": table.get("schema_id")}, "evidence": []}
                entry = group["members"][member_id]
                entry["table_count"] += 1
                if len(entry["example_table_ids"]) < 16:
                    entry["example_table_ids"].append(table.get("table_id"))
                if len(entry["evidence"]) < 16:
                    entry["evidence"].extend(str(value) for value in islice(table.get("evidence", []), 16 - len(entry["evidence"])))
            names.clear()
    family_conditions = {
        "provider_npi": ["Check identifier validity and the entity type", "Align provider status and observation dates", "Measure multiplicity before joining"],
        "postal_zip": ["Postal ZIP is not a Census ZCTA", "Select the already acquired crosswalk edition and allocation rule", "Check residential/business/other weights and time support"],
        "census_zcta": ["Retain Census geographic vintage", "A polygon intersection is not a postal allocation weight"],
        "agency_ori": ["Agency geography is not automatically county geography", "Resolve coverage and reporting periods before aggregation"],
        "county_code_candidate": ["Verify identifier namespace and width", "Align county geography vintages, including Connecticut changes", "Check observation windows, population, denominator and joint coverage"],
        "state_code_candidate": ["Verify state identifier namespace", "State values require an explicit rule before county attribution"],
        "geographic_identifier_unresolved": ["Determine geographic level, namespace and vintage before linking"],
        "county_name_candidate": ["County names require state qualification", "Prefer verified codes; do not perform an automatic name join"],
    }
    for family, group in sorted(groups.items()):
        relationships.extend(group["members"].values())
        relationships.append({"relationship_id": _identity("relationship-family", family),
                              "kind": "identifier_family", "namespace": family, "status": "conditional", "source_rows": sorted(group["rows"]),
                              "member_groups": len(group["members"]), "table_field_occurrences": group["occurrences"],
                              "membership_selector": {"kind": "identifier_membership", "namespace": family}, "cardinality": "Unknown",
                              "unmatched_records": None, "ambiguous_records": None, "join_multiplication": None,
                              "conditions": family_conditions[family], "evidence_label": "Recorded",
                              "method": "Candidate family inferred from recorded field names; no payload join was performed"})
    for source in source_records:
        row = int(source["row"])
        excluded = source.get("collection_state") == "Excluded from first version"
        namespaces = sorted(per_source[row])
        tables = source.get("tables", [])
        domains = domain_ids.get(str(row), [])
        coverage = workspace.unique()
        for table in tables:
            if table.get("coverage"):
                coverage.add(_encoded(table["coverage"]))
        recorded_keys = sum(any(isinstance(key, Mapping) and key.get("status") == "recorded" for key in table.get("keys", [])) for table in tables)
        relationships.append({"relationship_id": _identity("source-assessment", row), "kind": "source_assessment", "row": row,
            "status": "not_applicable" if excluded else ("conditional" if namespaces else "unresolved"), "identifier_families": namespaces,
            "native_table_count": len(tables), "tables_with_recorded_key_definitions": recorded_keys,
            "tables_with_existing_validation": sum(bool(table.get("validation")) for table in tables),
            "complete_recorded_key_domains": len(domains), "recorded_key_domain_ids": domains,
            "available_coverage_descriptions": len(coverage),
            "native_key_evidence_selector": {"catalog": "tables", "row": row, "fields": ["keys", "key_summaries", "validation", "coverage", "sampling"]},
            "role": "disposition_evidence" if excluded else ("native_tables" if tables else "documentation_or_unresolved_structure"),
            "reason": ("No acquired provider dataset is asserted" if excluded else "Candidate links require namespace, vintage, temporal and population checks" if namespaces else "No supported shared identifier was established from the available native schemas"),
            "next_action": None if excluded else "Review native keys and documented crosswalks before selecting a dataset construction", "evidence": source.get("evidence", [])})
    for item in _coverage_comparisons(source_records):
        relationships.append({"relationship_id": item["comparison_id"], "kind": "recorded_key_coverage", "status": "established" if item["alignment_established"] else "conditional", **item})
    return relationships


def _nonnegative_integer(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


@_bounded_working_set
def _storage_objects(source_records):
    workspace = _workspace()
    assets = workspace.sequence(prefix="assets")
    by_id = workspace.mapping("assets-by-identity")
    objects = workspace.mapping("objects-by-content")
    issues = workspace.sequence(prefix="storage-issues")
    for asset in _asset_records(source_records):
        by_id[asset["asset_id"]] = asset
        assets.append(by_id[asset["asset_id"]])
    for asset in assets:
        if asset.get("acquired") is False or asset.get("storage_role") == "archive_member":
            continue
        role = asset.get("role", "unknown")
        parent_id = asset.get("logical_original_id") or asset.get("parent_asset_id")
        if role == "transport_part" and parent_id in by_id:
            continue
        size = _nonnegative_integer(asset.get("size_bytes"))
        size_evidence = asset.get("size_evidence", "Unknown")
        ordered = asset.get("ordered_assets") or []
        if size is None and ordered:
            total, complete = 0, True
            for item in ordered:
                part = by_id.get(item if isinstance(item, str) else item.get("asset_id"))
                part_size = _nonnegative_integer(part.get("size_bytes")) if part else None
                if part_size is None:
                    complete = False
                else:
                    total += part_size
            if complete:
                size, size_evidence = total, "Recorded"
        digest = str(asset.get("sha256") or "").lower()
        identity = "sha256:" + digest if re.fullmatch(r"[a-f0-9]{64}", digest) else "asset:" + asset["asset_id"]
        if identity not in objects:
            objects[identity] = {"object_id": _identity("object", identity), "identity_basis": identity,
                "sha256": digest if identity.startswith("sha256:") else None,
                "size_bytes": size, "size_evidence": size_evidence if size is not None else "Unknown",
                "source_rows": [], "asset_ids": [], "roles": [], "locations": [], "evidence": [],
                "logical_original": bool(asset.get("logical_original")), "ordered_assets": ordered}
        obj = objects[identity]
        if size is not None and obj["size_bytes"] is not None and size != obj["size_bytes"]:
            issues.append(_issue("execution", "Recorded sizes disagree for the same SHA-256 identity", "Resolve the conflicting metadata receipts without redownloading unchanged objects", [obj["asset_ids"], asset["asset_id"]], asset["row"], severity="error"))
            obj["size_conflict"] = sorted(set(chain(obj.get("size_conflict", []), [size, obj["size_bytes"]])))
            obj["size_bytes"], obj["size_evidence"] = None, "Unknown"
        elif obj["size_bytes"] is None and size is not None and not obj.get("size_conflict"):
            obj["size_bytes"], obj["size_evidence"] = size, size_evidence
        obj["source_rows"].append(int(asset["row"]))
        obj["asset_ids"].append(asset["asset_id"])
        obj["roles"].append(role)
        obj["locations"].extend(asset.get("locations", []))
        obj["evidence"].extend(asset.get("evidence", []))
        obj["logical_original"] |= bool(asset.get("logical_original"))
    for obj in objects.values():
        for key in ("source_rows", "asset_ids", "roles", "locations", "evidence"):
            unique = workspace.unique()
            order = workspace.sequence(prefix="unique-order") if key == "evidence" else None
            for value in obj[key]:
                value = int(value) if key == "source_rows" else str(value)
                added = unique.add(value)
                if order is not None and added:
                    order.append(value)
            obj[key] = order if order is not None else workspace.sequence(unique, "object-members")
            unique.clear()
    return assets, workspace.sequence(objects.values(), "objects"), issues


def _size_summary(objects):
    unknown = _workspace().sequence(prefix="unknown-object-ids")
    counts = Counter()
    subtotal = count = known_count = 0
    for item in objects:
        count += 1
        size = _nonnegative_integer(item.get("size_bytes"))
        if size is not None:
            subtotal += size
            known_count += 1
            counts[item.get("size_evidence", "Unknown")] += 1
        elif item.get("size_bytes") is None:
            unknown.append(item["object_id"])
    return {"known_bytes": subtotal, "known_gb": subtotal / 1e9, "known_gib": subtotal / (1024 ** 3),
            "objects": count, "objects_with_known_size": known_count, "unknown_objects": len(unknown),
            "unknown_object_ids": unknown, "evidence_counts": dict(counts),
            "total_bytes": subtotal if not unknown else None, "upper_bound_bytes": subtotal if not unknown else None,
            "interpretation": "Known subtotal plus unresolved objects" if unknown else "All cataloged object sizes are accounted for; remote bytes were not reverified"}


def _physical_locations(assets):
    workspace = _workspace()
    locations = workspace.mapping("physical-locations")
    for asset in assets:
        if asset.get("storage_role") == "archive_member":
            continue
        details = {str(item.get("location") or item.get("path") or item.get("url")): item
                   for item in asset.get("location_details", []) if isinstance(item, Mapping)}
        for location in asset.get("locations", []):
            if isinstance(location, Mapping):
                detail = location
                location = detail.get("location") or detail.get("path") or detail.get("url")
            else:
                detail = details.get(str(location), {})
            if not location or "::" in str(location):
                continue
            location = str(location)
            parsed = urlsplit(location)
            kind = detail.get("kind") or ("remote_registered" if parsed.scheme in {"http", "https", "gs", "s3"} else "local_recorded")
            size = _nonnegative_integer(detail.get("size_bytes", detail.get("file_bytes")))
            if size is None:
                size = _nonnegative_integer(asset.get("size_bytes"))
            # A split logical archive is not a second stored copy merely because
            # its descriptor lists the same delivery URLs as its component parts.
            if asset.get("ordered_assets") and not detail.get("physical_copy"):
                if parsed.scheme or not Path(location).is_file():
                    continue
            key = location
            if detail.get("device") is not None and detail.get("inode") is not None:
                key = "inode:" + str(detail["device"]) + ":" + str(detail["inode"])
            if key not in locations:
                locations[key] = {"location_id": _identity("location", key), "location": location,
                                              "kind": kind, "size_bytes": size,
                                              "evidence_label": detail.get("evidence_label", "Recorded"),
                                              "asset_ids": [], "source_rows": []}
            entry = locations[key]
            entry["asset_ids"].append(asset["asset_id"])
            entry["source_rows"].append(asset["row"])
            if entry["size_bytes"] != size and size is not None:
                entry["size_bytes"] = None
                entry["limitation"] = "Conflicting logical sizes for one physical location; use its transfer/stat receipt"
    for entry in locations.values():
        for key in ("asset_ids", "source_rows"):
            unique = workspace.unique()
            for value in entry[key]:
                unique.add(value)
            entry[key] = workspace.sequence(unique, "location-members")
            unique.clear()
    return workspace.sequence(locations.values(), "locations")


def _unassigned_production_records(source_records):
    workspace = _workspace()
    matched, matched_inodes = workspace.unique(), workspace.unique()
    for source in source_records:
        for asset in source.get("assets", []):
            for location in asset.get("locations", []):
                if isinstance(location, str):
                    matched.add(location)
            for item in asset.get("location_details", []):
                if isinstance(item, Mapping) and item.get("device") is not None and item.get("inode") is not None:
                    matched_inodes.add((item["device"], item["inode"]))
    seen, seen_inodes = workspace.unique(), workspace.unique()
    for source in source_records:
        for entry in source.get("unassigned_production_assets", []):
            path = str(entry.get("path") or "")
            inode = (entry.get("device"), entry.get("inode"))
            has_inode = all(value is not None for value in inode)
            if not path or path in matched or path in seen or (has_inode and (inode in matched_inodes or inode in seen_inodes)):
                continue
            seen.add(path)
            if has_inode:
                seen_inodes.add(inode)
            yield {"physical_inventory_id": _identity("unassigned-location", path), **entry,
                   "included_in_master_candidate": False,
                   "next_action": "Reconcile source ownership and retained snapshot references before a scientific or cleanup disposition"}


def _baseline(repository, source_records, run_context):
    selected = {int(source["row"]) for source in source_records}
    specification = None
    evidence = []
    if run_context.get("baseline_rows") is not None:
        specification = {"rows": run_context["baseline_rows"], "evidence": run_context.get("baseline_evidence")}
        evidence = [str(run_context.get("baseline_evidence") or "Explicit run configuration")]
    else:
        for relative in ("protocols/original_four_source_baseline.json", "protocols/census_baseline.json", "census/baseline.json"):
            path = Path(repository) / relative
            if path.is_file():
                specification = json.loads(path.read_text(encoding="utf-8"))
                evidence = [relative]
                break
    rows = []
    if isinstance(specification, Mapping):
        try:
            rows = [int(row) for row in specification.get("rows", specification.get("source_rows", []))]
        except (TypeError, ValueError):
            rows = []
        if len(rows) != 4 or len(set(rows)) != 4 or not set(rows) <= selected:
            raise ValueError("The explicit four-source baseline must name four distinct selected source row numbers")
        return {"state": "specified", "source_rows": sorted(rows), "evidence": evidence,
                "construction": specification.get("construction"),
                "construction_measured": False}, []
    issue = _issue("construction_decision", "The original four-source baseline is not identified by an explicit available specification", "Provide the existing baseline specification or four source row identities; its source-set storage comparison will then be computed without historical reconstruction", ["protocols/original_four_source_baseline.json", "protocols/census_baseline.json", "census/baseline.json"], severity="decision", owner_input_required=True)
    return {"state": "unresolved", "source_rows": [], "evidence": [], "construction_measured": False}, [issue]


def _products(source_records):
    workspace = _workspace()
    for source in source_records:
        groups = workspace.mapping("product-members")
        row = int(source["row"])
        for asset in source.get("assets", []):
            product_id = asset.get("product_id") or _identity("product", [row, "unclassified"])
            if product_id not in groups:
                groups[product_id] = {"product_id": product_id, "row": row, "editions": [], "asset_ids": [], "table_ids": [], "evidence": [], "grouping_evidence": asset.get("product_grouping_evidence", "Unresolved physical grouping"), "edition_evidence": asset.get("edition_evidence", "Unknown")}
            product = groups[product_id]
            if asset.get("edition") is not None:
                product["editions"].append(str(asset["edition"]))
            product["asset_ids"].append(asset.get("asset_id"))
        for table in source.get("tables", []):
            product_id = table.get("product_id") or _identity("product", [row, "unclassified"])
            if product_id not in groups:
                groups[product_id] = {"product_id": product_id, "row": row, "editions": [], "asset_ids": [], "table_ids": [], "evidence": []}
            product = groups[product_id]
            product["table_ids"].append(table.get("table_id"))
            product["evidence"].extend(table.get("evidence", []))
        for product in groups.values():
            for key in ("editions", "asset_ids", "table_ids", "evidence"):
                unique = workspace.unique()
                for item in product[key]:
                    if item is not None:
                        unique.add(str(item))
                product[key] = workspace.sequence(unique, "unique-product-members")
                unique.clear()
            product["asset_count"] = len(product["asset_ids"])
            product["table_count"] = len(product["table_ids"])
            product["all_members_selector"] = {"row": row, "product_id": product["product_id"], "catalogs": ["assets", "tables"]}
            if len(product["asset_ids"]) > 256:
                product["example_asset_ids"] = list(islice(product.pop("asset_ids"), 256))
            if len(product["table_ids"]) > 256:
                product["example_table_ids"] = list(islice(product.pop("table_ids"), 256))
            yield product


def _field_counts(source):
    names, count = _workspace().unique(), 0
    for field in _field_records([source]):
        count += 1
        if field.get("name"):
            names.add(field["name"])
    distinct = len(names)
    names.clear()
    return count, distinct


def _contributions(source_records, objects, relationships, baseline, emit=None, cancelled=None):
    baseline_rows = set(baseline.get("source_rows", []))
    source_by_row = {int(record["row"]): record for record in source_records}
    workspace = _workspace()
    members = workspace.mapping("source-storage-members")
    for obj in objects:
        for row in obj["source_rows"]:
            key = str(row)
            if key not in members:
                members[key] = []
            members[key].append(obj)
    result = workspace.sequence(prefix="contributions")
    key_comparisons = _coverage_comparisons(source_records, baseline_rows)
    for row, source in sorted(source_by_row.items()):
        _check(cancelled)
        _activity(emit, "Assessing source contribution and recorded coverage", stage="D", row=row, source=source.get("name"), operation="source contribution")
        contained = members.get(str(row), [])
        unique = (obj for obj in contained if len(obj["source_rows"]) == 1 and obj["source_rows"][0] == row)
        shared = workspace.sequence((obj for obj in contained if len(obj["source_rows"]) > 1), "shared-source-objects")
        field_count, distinct_names = _field_counts(source)
        tables = source.get("tables", [])
        native_counts = [{"table_id": table.get("table_id"), "row_count": table.get("row_count"),
                          "evidence_label": table.get("row_count_evidence", "Unknown"),
                          "grain": table.get("grain", "Unknown"), "coverage": table.get("coverage", {}),
                          "scope": "This native table/partition only; overlapping tables are not deduplicated"}
                         for table in tables[:32]]
        coverage_facts = workspace.mapping("source-coverage-descriptions")
        grains = workspace.mapping("native-grains")
        for table in tables:
            coverage = table.get("coverage", {})
            if coverage:
                identity = _identity("coverage", coverage)
                if identity not in coverage_facts:
                    coverage_facts[identity] = coverage
            grain = str(table.get("grain") or "Unspecified native grain")
            if grain not in grains:
                grains[grain] = {"grain": grain, "tables": 0, "tables_with_counts": 0, "partition_record_count_subtotal": 0,
                                                      "scope": "Sum of described native partitions at this grain; overlapping editions/products are not deduplicated observations"}
            grain_summary = grains[grain]
            grain_summary["tables"] += 1
            if isinstance(table.get("row_count"), int):
                grain_summary["tables_with_counts"] += 1
                grain_summary["partition_record_count_subtotal"] += table["row_count"]
        added = (obj for obj in contained if not (set(obj["source_rows"]) & baseline_rows)) if baseline_rows else None
        result.append({"row": row, "name": source.get("name"), "collection_state": source.get("collection_state"),
                       "limitation": source.get("limitation"), "asset_records": len(source.get("assets", [])),
                       "table_records": len(tables), "schema_variants": sum(1 for _ in _schema_records([source])),
                       "schema_field_entries": field_count,
                       "distinct_field_names": distinct_names,
                       "semantic_variable_count": None,
                       "standalone_storage": _size_summary(contained),
                       "original_storage": _size_summary(obj for obj in contained if set(obj["roles"]) & ORIGINAL_ROLES or obj["logical_original"]),
                       "removal_from_full_collection": _size_summary(unique),
                       "shared_objects": len(shared), "example_shared_object_ids": [obj["object_id"] for obj in shared[:256]],
                       "all_shared_objects_selector": {"catalog": "objects", "source_rows_contains": row, "source_rows_count_greater_than": 1},
                       "addition_to_four_source_baseline": _size_summary(added) if added is not None else None,
                       "example_native_record_counts": native_counts,
                       "all_native_record_counts_selector": {"catalog": "tables", "row": row},
                       "tables_with_recorded_counts": sum(table.get("row_count") is not None for table in tables),
                       "native_records_by_grain": workspace.sequence(grains.values(), "grain-counts"),
                       "recorded_key_coverage_effects": [item for item in key_comparisons if item["row"] == row],
                       "native_evidence_completion": source.get("evidence_completion"),
                       "distinct_coverage_descriptions": len(coverage_facts),
                       "coverage_examples": list(islice(coverage_facts.values(), 64)),
                       "relationship_ids": [relationship["relationship_id"] for relationship in relationships
                                            if (relationship.get("row") == row and relationship.get("kind") == "source_assessment") or row in relationship.get("source_rows", [])],
                       "construction_effect": "Retention is additive. Joint eligible coverage, missingness and join multiplication remain conditional on an explicit analytical construction.",
                       "field_count_note": "Source-qualified field records and distinct names are descriptive counts, not a count of semantically shared features",
                       "evidence": source.get("evidence", [])})
    return result


_PARQUET_PROBE_PROGRAM = r'''
import csv, gzip, io, json, math, os, pathlib, sys
import pyarrow as pa
import pyarrow.parquet as pq
request=json.loads(sys.argv[1])
path=pathlib.Path(request['path'])
limit=request['max_bytes']
# A native field may fill the admitted prefix. The fresh probe process must
# retain that allowance instead of reverting to csv's 128 KiB default.
csv.field_size_limit(max(csv.field_size_limit(),limit))
used=0
complete=False
class LimitReached(Exception): pass
stream=gzip.open(path,'rb') if path.name.lower().endswith('.gz') else path.open('rb')
def lines():
 global used,complete
 first_line=True
 while True:
  remaining=limit-used
  if remaining<=0: raise LimitReached()
  line=stream.readline(remaining)
  used+=len(line)
  if used>=limit and line and not line.endswith(b'\n'): raise LimitReached()
  if not line:
   complete=True
   return
  encoding=request.get('encoding','utf-8-sig')
  if encoding=='latin-1 (reversible fallback; publisher encoding unverified)': encoding='latin-1'
  if not first_line and encoding.lower().replace('_','-')=='utf-8-sig': encoding='utf-8'
  decoded=line.decode(encoding)
  first_line=False
  yield decoded
reader=csv.reader(lines(),delimiter=request['delimiter'],strict=True)
header=next(reader)
if not header: raise ValueError('Empty native header')
rows=[]
truncated=False
try:
 for row in reader:
  if len(rows)>=request['max_records']:
   truncated=True
   break
  if len(row)!=len(header):
   raise ValueError('Native row has '+str(len(row))+' cells but header has '+str(len(header)))
  rows.append(row)
except LimitReached:
 truncated=True
finally: stream.close()
if not rows: raise ValueError('No complete native records fit the probe allowance')
names=['field_'+str(i).zfill(6) for i in range(len(header))]
schema=pa.schema([(name,pa.string()) for name in names],metadata={b'source_field_names':json.dumps(header,ensure_ascii=False).encode()})
def encode(part,name):
 columns=[pa.array([row[i] for row in part],type=pa.string()) for i in range(len(header))]
 table=pa.Table.from_arrays(columns,schema=schema)
 dest=pathlib.Path(request['directory'])/name
 pq.write_table(table,dest,compression='zstd',row_group_size=min(10000,max(1,len(part))),use_dictionary=True)
 return dest.stat().st_size
empty_bytes=encode([],'empty.parquet')
full_bytes=encode(rows,'sample.parquet')
half=max(1,len(rows)//2)
chunk_stats=[]
for index,part in enumerate((rows[:half],rows[half:])):
 if part:
  encoded=encode(part,'chunk_'+str(index)+'.parquet')
  chunk_stats.append({'records':len(part),'bytes':encoded,'payload_bytes_per_record':max(0,encoded-empty_bytes)/len(part)})
print(json.dumps({'sample_rows':len(rows),'sample_input_bytes':used,'sample_encoded_bytes':full_bytes,
 'empty_schema_bytes':empty_bytes,'column_count':len(header),'source_field_names':header,
 'payload_bytes_per_record':max(0,full_bytes-empty_bytes)/len(rows),'chunk_statistics':chunk_stats,
 'complete_input':bool(complete and not truncated),'encoding':'all source cells retained as strings; original column names stored in schema metadata',
 'codec':'zstd','dictionary_encoding':True,'row_group_size':min(10000,len(rows))}))
'''


def _available_local_path(asset):
    for value in asset.get("locations", []):
        if isinstance(value, dict):
            value = value.get("path") or value.get("location")
        if not value or urlsplit(str(value)).scheme or "::" in str(value):
            continue
        path = Path(value)
        if path.is_file():
            return path
    local = asset.get("local_path")
    return Path(local) if local and Path(local).is_file() else None


def _run_probe(command, cancelled, deadline):
    try:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True)
    except OSError as error:
        if error.errno == errno.ENOMEM:
            raise MemoryError("Representation subprocess could not be admitted to memory") from error
        raise
    try:
        while True:
            _check(cancelled)
            if time.monotonic() >= deadline:
                raise TimeoutError("Bounded representation probe exhausted its elapsed-time allowance")
            try:
                stdout, stderr = process.communicate(timeout=min(1, max(0.01, deadline-time.monotonic())))
                break
            except subprocess.TimeoutExpired:
                continue
        if process.returncode:
            if _memory_failure_text(stderr):
                raise MemoryError("Representation subprocess exhausted its assigned memory: " + stderr[-2000:].strip())
            raise RuntimeError("Representation probe failed: " + stderr[-3000:].strip())
        return json.loads(stdout)
    except BaseException:
        process.terminate()
        try:
            process.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
        raise


def _memory_failure_text(text):
    """Propagate explicit allocator failures; a killed process alone is ambiguous."""
    return bool(re.search(r"(?:^|\n)(?:[\w.]+\.)?(?:ArrowMemoryError|MemoryError)(?::|\s*$)", text)
                or "std::bad_alloc" in text
                or re.search(r"cannot allocate memory|\[Errno 12\]", text, re.IGNORECASE))


def _representation_plan(source_records, run_context):
    from substancenet_census_measurements import build_plan
    return build_plan(source_records, run_context.get("probe_configuration") or {})


def _representation_probes(source_records, run_context, emit, cancelled):
    from substancenet_census_measurements import execute_plan
    plan = run_context.get("_representation_plan") or _representation_plan(source_records, run_context)
    measurements, allowance, issues = execute_plan(plan, _run_probe, _atomic_json, _issue, _now, emit, cancelled)
    return measurements, allowance, issues


def _storage_report(objects, assets, measurements, run_context, generated_bytes=0):
    retained = _size_summary(objects)
    originals = _size_summary(obj for obj in objects if set(obj["roles"]) & ORIGINAL_ROLES or obj["logical_original"])
    derivatives = _size_summary(obj for obj in objects if "derived" in obj["roles"] and not (set(obj["roles"]) & ORIGINAL_ROLES))
    interpretation = _size_summary(obj for obj in objects if set(obj["roles"]) & INTERPRETATION_ROLES)
    unclassified = _size_summary(obj for obj in objects if set(obj["roles"]) & {"unclassified", "unknown"})
    originals["unknown_classification_objects"] = unclassified["objects"]
    originals["category_total_bytes"] = originals["total_bytes"] if not unclassified["objects"] else None
    locations = _physical_locations(assets)
    location_known_count = sum(item.get("size_bytes") is not None for item in locations)
    location_known_bytes = sum(item["size_bytes"] for item in locations if item.get("size_bytes") is not None)
    by_kind = defaultdict(lambda: {"known_bytes": 0, "unknown_locations": 0, "locations": 0})
    for location in locations:
        summary = by_kind[location["kind"]]
        summary["locations"] += 1
        if location["size_bytes"] is None:
            summary["unknown_locations"] += 1
        else:
            summary["known_bytes"] += location["size_bytes"]
    measurement_scope = run_context.get("measurement_scope", {})
    predictions = measurement_scope.get("predictions", [])
    # The scenario covers every table in each measured compatible group; it is
    # not merely the bytes of the handful of probe files. Archive member tables
    # remain distinct, and repeated descriptors for one table count once.
    workspace = _workspace()
    prediction_by_table = workspace.mapping("encoding-predictions")
    for item in predictions:
        if isinstance(item.get("low_bytes"), int):
            prediction_by_table[item.get("encoding_identity") or item["table_id"]] = item
    encoded = workspace.sequence(prediction_by_table.values(), "unique-encoding-predictions")
    encoded_assets = workspace.unique()
    for item in encoded:
        encoded_assets.add(item["asset_id"])
    low = sum(item["low_bytes"] for item in encoded)
    high = sum(item["high_bytes"] for item in encoded)
    source_scope = run_context.get("source_scope", {})
    coverage_complete = source_scope.get("coverage_complete", True)
    native_total = retained["total_bytes"] if coverage_complete else None
    native_candidate = {"candidate_id": "native_retained_master", "representation": "Reference package of all source-assigned acquired native objects, existing derived tables and interpretation metadata, indexed without merging observations",
                        "evidence_label": "Recorded", "known_bytes": retained["known_bytes"] + generated_bytes,
                        "total_bytes": native_total + generated_bytes if native_total is not None else None,
                        "unknown_objects": retained["unknown_objects"], "new_catalog_bytes": generated_bytes,
                        "information_preservation": "Every source-assigned acquired object is retained once with all source references, including source-assigned unregistered outputs; no claim of a unified analytical table or semantic deduplication. Unassigned private material remains separately inventoried.",
                        "materialized": False}
    native_candidate["source_scope"] = source_scope
    native_candidate["coverage_complete"] = coverage_complete
    additive = {"candidate_id": "native_master_plus_planned_encodings",
                "representation": "Retain the complete native master and add lossless native-cell Parquet encodings for every supported table in measured source/schema/format/grain groups; retain other structures natively",
                "evidence_label": "Estimated" if any(item.get("evidence_label") == "Estimated" for item in encoded) else "Measured",
                "encoded_assets": len(encoded_assets), "encoded_tables": len(encoded), "additional_scenario_low_bytes": low,
                "additional_scenario_high_bytes": high,
                "known_total_scenario_low_bytes": retained["known_bytes"] + generated_bytes + low,
                "known_total_scenario_high_bytes": retained["known_bytes"] + generated_bytes + high,
                "total_scenario_low_bytes": native_total + generated_bytes + low if native_total is not None and measurement_scope.get("complete", False) else None,
                "total_scenario_high_bytes": native_total + generated_bytes + high if native_total is not None and measurement_scope.get("complete", False) else None,
                "unknown_native_objects": retained["unknown_objects"],
                "measurement_groups_total": measurement_scope.get("planned_groups", 0),
                "measurement_groups_complete": measurement_scope.get("groups_completed", 0),
                "measurement_groups_pending": measurement_scope.get("groups_pending", 0),
                "tables_retained_native_without_extrapolation": measurement_scope.get("tables_retained_native_without_extrapolation", 0),
                "native_only_tables": measurement_scope.get("native_retained_tables", 0),
                "information_preservation": "The all-information native master remains complete. No unknown compressed-size-to-row conversion is invented; unsupported and unbounded conversions remain native in this mixed representation.",
                "uncertainty": "Conditional representative density ranges across actual same-schema groups; full all-Parquet storage is unknown where complete counts/decoded bytes are absent",
                "materialized": False}
    largest = heapq.nlargest(20, (obj for obj in objects if obj.get("size_bytes") is not None), key=lambda obj: obj["size_bytes"])
    max_object = largest[0]["size_bytes"] if largest else 0
    return {"measurement_date": _now(), "units": "bytes", "source_scope": source_scope,
            "whole_snapshot_storage_bounded": coverage_complete and not retained["unknown_objects"], "acquired_originals": originals,
            "retained_native_objects": retained, "existing_derivatives": derivatives,
            "interpretation_metadata": interpretation, "unclassified_registered_objects": unclassified,
            "unregistered_private_objects": {"asset_records": sum(not item.get("registered", True) for item in assets),
                                             "included_in_master_candidate": True,
                                             "scope": "Source-assigned acquired objects retained in the native package; unrelated/unassigned production files are separately inventoried"},
            "archival_package": {**retained, "catalog_bytes": generated_bytes,
                                 "known_bytes_including_catalog": retained["known_bytes"] + generated_bytes,
                                 "note": "Shares retained native objects with the reference-native master; do not add the two totals"},
            "physical_locations": {"known_bytes": location_known_bytes,
                                   "unknown_locations": len(locations) - location_known_count,
                                   "by_kind": dict(by_kind),
                                   "scope": "Cataloged physical locations only. No remote existence or full-host filesystem audit.",
                                   "observed_filesystem": _safe(run_context.get("physical_footprint"))},
            "candidate_representations": [native_candidate, additive],
            "largest_known_objects": [{key: obj[key] for key in ("object_id", "source_rows", "size_bytes", "roles")} for obj in largest],
            "peak_working_space": {"scenario": "Sequential copy of retained objects into a new package, holding at most one additional complete object",
                                   "known_retained_bytes": retained["known_bytes"],
                                   "largest_known_temporary_object_bytes": max_object,
                                   "known_peak_subtotal_bytes": retained["known_bytes"] + generated_bytes + max_object,
                                   "complete_upper_bound": None if not coverage_complete or retained["unknown_objects"] else retained["known_bytes"] + generated_bytes + max_object,
                                   "assumptions": ["Existing objects can be streamed one at a time", "Decoded payload and alternative-build workspace are separate unresolved quantities"],
                                   "note": "Conditional storage scenario, not measured census peak RAM or actual completed master construction"},
            "future_snapshot_scenarios": [
                {"case": "All source objects unchanged and reusable", "new_payload_bytes": 0, "catalog_bytes_reference": generated_bytes, "evidence_label": "Estimated"},
                {"case": "One largest known physical object replaced; older object retained", "additional_known_payload_bytes": max_object, "evidence_label": "Estimated", "unknown_object_sizes": retained["unknown_objects"]},
                {"case": "Every acquired object replaced; older snapshot retained", "additional_known_payload_bytes": retained["known_bytes"], "unbounded_objects": retained["unknown_objects"], "evidence_label": "Estimated"}],
            "limitations": ["Object sizes are not scientific value rankings", "Heterogeneous row counts are not summed as unique observations", "Full analytical joins, indexes and graph materializations require explicit constructions"]}, locations


def _cleanup_records(objects, assets):
    asset_registered = _workspace().mapping("asset-registered")
    for asset in assets:
        asset_registered[asset["asset_id"]] = asset.get("registered", True)
    for obj in objects:
        unregistered = any(not asset_registered.get(identity, True) for identity in obj["asset_ids"])
        if unregistered:
            classification, action = "unique_or_unregistered_recovery", "Preserve until registration and lineage are reconciled"
        elif obj["logical_original"] or set(obj["roles"]) & ORIGINAL_ROLES:
            classification, action = "originals_and_snapshot_evidence", "Retain the authoritative original and its interpretation material"
        elif set(obj["roles"]) & INTERPRETATION_ROLES:
            classification, action = "interpretation_and_provenance", "Retain with every snapshot that depends on this object"
        elif "derived" in obj["roles"]:
            classification, action = "existing_analytical_output", "Retain; reproducibility and downstream references must be established before any proposed removal"
        else:
            classification, action = "unresolved_material", "Preserve and classify before a disposition decision"
        yield {"disposition_id": _identity("disposition", obj["object_id"]), "object_id": obj["object_id"],
               "source_rows": obj["source_rows"], "classification": classification, "proposal": action,
               "locations": obj["locations"], "known_object_bytes": obj["size_bytes"],
               "same_content_multiple_locations": len(obj["locations"]) > 1,
               "possible_redundancy": "Confirm actual complete copies and choose authoritative/recovery locations before estimating reclaimable bytes" if len(obj["locations"]) > 1 else None,
               "migration_requirements": ["Update all manifest/catalog references together", "Retain historical snapshot references or an explicit path mapping", "Treat Git history size separately from working-tree size"],
               "executed": False, "deletion_authorized": False}
    for asset in assets:
        if asset.get("registered", True):
            continue
        yield {"disposition_id": _identity("private-disposition", asset["asset_id"]),
               "asset_id": asset["asset_id"], "source_rows": [asset["row"]],
               "classification": "unregistered_private_or_control_material",
               "proposal": "Preserve pending ownership, recovery and reproducibility reconciliation; physical presence does not establish a new selected scientific product",
               "locations": asset.get("locations", []), "known_object_bytes": asset.get("size_bytes"),
               "executed": False, "deletion_authorized": False}


def _source_summaries(records):
    for source in records:
        field_count, distinct_names = _field_counts(source)
        yield {"row": int(source["row"]), "name": source.get("name"),
               "collection_state": source.get("collection_state"), "limitation": source.get("limitation"),
               "assets": len(source.get("assets", [])), "tables": len(source.get("tables", [])),
               "schemas": sum(1 for _ in _schema_records([source])), "schema_field_entries": field_count,
               "distinct_field_names": distinct_names,
               "issues": len(source.get("issues", [])), "metrics": source.get("metrics", {}),
               "evidence_completion": source.get("evidence_completion", {}),
               "evidence": source.get("evidence", []),
               "profiling_state": source.get("status", source.get("state", "recorded"))}


def _metadata_catalogs(repository, source_records, output_directory, relationships, cancelled):
    catalog = Path(output_directory) / "catalog"
    definitions = [
        ("sources", _source_summaries(source_records)),
        ("products", _products(source_records)),
        ("assets", _asset_records(source_records)),
        ("tables", _table_records(source_records)),
        ("schemas", _schema_records(source_records)),
        ("fields", _field_records(source_records)),
        ("relationships", iter(relationships)),
        ("key_domains", _recorded_domains(source_records)),
        ("unassigned_production", _unassigned_production_records(source_records)),
    ]
    return [_catalog(repository, catalog, name, records, cancelled) for name, records in definitions]


def _all_paths(index):
    return [shard["path"] for component in index for shard in [*component["shards"], *component.get("fragment_shards", [])]]


def _cell(value, limit=200):
    if value is None:
        return "Unknown"
    text = str(value).replace("\n", " ").replace("\r", " ").replace("|", "\\|")
    return text if len(text) <= limit else text[:limit-1] + "…"


def _size_display(summary):
    value = f"{summary['known_bytes']:,} bytes ({summary['known_gib']:.3f} GiB)"
    if summary.get("unknown_objects"):
        value += f" + {summary['unknown_objects']:,} unknown objects"
    if summary.get("unknown_classification_objects"):
        value += f"; {summary['unknown_classification_objects']:,} further registered objects have unresolved original/derived classification"
    return value


@_bounded_working_set
def write_metadata_checkpoint(repository, snapshot, source_records, output_directory,
                              run_context, emit=None, cancelled=None):
    repository, output_directory = Path(repository), Path(output_directory)
    _check(cancelled)
    _activity(emit, "Building conditional relationships and publishing the metadata catalog", stage="C", operation="metadata checkpoint")
    relationships = build_relationships(source_records)
    native_coverage, native_findings = _evidence_coverage(source_records)
    measurement_plan = _representation_plan(source_records, run_context)
    public_plan = {key: value for key, value in measurement_plan.items() if key not in {"groups", "native_retained"}}
    public_plan["groups"] = _workspace().sequence(({key: value for key, value in group.items() if key not in {"tables", "field_names"}} for group in measurement_plan["groups"]), "public-measurement-groups")
    plan_path = output_directory / "MEASUREMENT_PLAN.json"
    _atomic_json(plan_path, public_plan)
    resolved = measurement_plan["configuration"]
    _activity(emit, "Resolved the finite representation measurement plan", stage="C", operation="measurement plan",
              probe_allowance={key: resolved[key] for key in ("max_bytes", "max_seconds", "max_samples", "per_file_bytes", "max_records", "refinement_bytes", "refinement_records", "temporary_peak_bytes")} |
              {"planned_groups": measurement_plan["group_count"], "planned_tables": measurement_plan["table_count"],
               "groups_completed": 0, "groups_pending": measurement_plan["group_count"], "input_bytes_used": 0,
               "remaining_input_bytes": resolved["max_bytes"], "elapsed_seconds": 0.0, "samples_attempted": 0,
               "samples_measured": 0, "limits_resolved": True})
    index = _metadata_catalogs(repository, source_records, output_directory, relationships, cancelled)
    issue_records = _unique_issues(source_records, native_findings)
    index.append(_catalog(repository, output_directory / "catalog", "metadata_issues", issue_records, cancelled))
    manifest_path = output_directory / "METADATA_MANIFEST.json"
    _atomic_json(manifest_path, {"version": VERSION, "snapshot": snapshot, "created_utc": _now(),
                                "input": _safe(run_context), "catalogs": index,
                                "native_evidence_coverage": native_coverage, "measurement_plan": _relative(repository, plan_path),
                                "scope": "Acquired inventory, recorded native structure, and conditional relationship map"})
    source_count = len(source_records)
    table_count = sum(len(record.get("tables", [])) for record in source_records)
    schema_count = sum(1 for _ in _schema_records(source_records))
    field_count = sum(1 for _ in _field_records(source_records))
    text = ["# Census metadata checkpoint", "",
            f"Snapshot: {snapshot}. Source records: {source_count}; native evidence complete: {native_coverage['sources_complete']}; native evidence pending: {native_coverage['sources_pending']}.",
            f"Tables/partitions: {table_count:,}. Schema variants: {schema_count:,}. Schema-field entries: {field_count:,}.", "",
            "This checkpoint fixes the acquired inventory and available native structure. Identifier-family links are conditional; no joint cohort or analytical join is asserted.", "",
            "[Machine-readable component index](METADATA_MANIFEST.json)", "",
            "## Source inventory", "", "| Row | Source | Collection state | Assets | Tables | Fields |", "|---:|---|---|---:|---:|---:|"]
    for source in _source_summaries(source_records):
        text.append(f"| {source['row']} | {_cell(source['name'])} | {_cell(source['collection_state'])} | {source['assets']:,} | {source['tables']:,} | {source['schema_field_entries']:,} |")
    configuration = _safe(measurement_plan["configuration"])
    text += ["", "## Next measurements", "", f"The finite plan contains {measurement_plan['group_count']:,} source/schema/format/grain groups covering {measurement_plan['table_count']:,} native tables. Every group receives a primary measurement; one refinement is available where a record does not fit, density differs, or multiple partitions require comparison. Existing typed/native structures outside this conversion retain their recorded representation. Resource exhaustion leaves unfinished work pending.", "", "[Complete measurement plan](MEASUREMENT_PLAN.json)", "", "```json", json.dumps(configuration, indent=2, ensure_ascii=False), "```", "",
             f"Recorded metadata issues: {len(issue_records):,}. Full evidence is retained in the metadata issue catalog.", ""]
    report_path = output_directory / "METADATA_CHECKPOINT.md"
    _atomic_text(report_path, "\n".join(text))
    output_paths = _all_paths(index) + [_relative(repository, manifest_path), _relative(repository, report_path), _relative(repository, plan_path)]
    return {"state": "partial" if not native_coverage["complete"] else "complete_with_limitations" if issue_records else "complete", "stage": "C",
            "relationships": relationships, "catalogs": index, "output_paths": output_paths,
            "counts": {"sources": source_count, "tables": table_count, "schemas": schema_count, "schema_field_entries": field_count}}


def _report(repository, snapshot, records, run_context, contributions, relationships,
            baseline, storage, measurements, allowance, issues, catalogs, state):
    tally = Counter(record.get("collection_state", "Unknown") for record in records)
    field_count = next(item["records"] for item in catalogs if item["name"] == "fields")
    assets = sum(len(record.get("assets", [])) for record in records)
    tables = sum(len(record.get("tables", [])) for record in records)
    scope = run_context.get("source_scope", {})
    selected_total = scope.get("selected_sources_total", len(records))
    native_coverage = run_context.get("native_evidence_coverage", {})
    lines = ["# SubstanceNet census", "", f"Snapshot: **{snapshot}**. Census result: **{state}**.",
             f"Input revision: {_cell(run_context.get('input_revision', run_context.get('git_revision', 'Unknown')), 80)}.",
             f"Run: {_cell(run_context.get('run_id', 'Unknown'))}. Report generated: {_now()}.", "",
             f"Available census records cover **{len(records)}/{selected_total} selected sources**, **{assets:,} asset records**, **{tables:,} native table/partition records**, and **{field_count:,} source-qualified field records**.",
             "Asset records include provenance and multiple representations. Field slots are not a count of distinct scientific concepts, and table row counts are not summed into a global unique-observation count.", "",
             "Collection dispositions: " + "; ".join(f"{key}: {value}" for key, value in sorted(tally.items())) + ".", "",
             "[Catalog and evidence manifest](MANIFEST.json) · [Progress](PROGRESS.md) · [Metadata checkpoint](METADATA_CHECKPOINT.md)", "",
             ("**Incomplete source coverage.** Missing source rows: " + (", ".join(str(row) for row in scope.get("missing_source_rows", [])) or "identities not supplied in the run context") + ". Storage and contribution results below cover only the supplied source records; no complete-snapshot total is asserted." if not scope.get("coverage_complete", True) else "All selected source rows are represented. Evidence limitations remain explicit."), "",
             f"Native evidence complete: **{native_coverage.get('sources_complete', 0)}/{selected_total} sources**. Pending native sources: **{native_coverage.get('sources_pending', 0)}**. Measurement groups complete: **{allowance.get('groups_completed', 0)}/{allowance.get('planned_groups', 0)}**. These are evidence/work counts, not an elapsed-time percentage.", "",
             ("Executable work remains unfinished. This report preserves the supported partial results and is not a completed census." if native_coverage.get("sources_pending") or allowance.get("groups_pending") else "The applicable native evidence and planned representation measurements are complete; genuine source/documentation limitations remain in the decision register."), "",
             "## Storage", "", "| Quantity | Known subtotal and unresolved contribution |", "|---|---|"]
    lines = _workspace().sequence(lines, "report-lines")
    for title, key in (("Distinct acquired originals", "acquired_originals"), ("Source-assigned retained objects", "retained_native_objects"), ("Existing derived objects", "existing_derivatives"), ("Interpretation/provenance objects", "interpretation_metadata"), ("Retained objects with unresolved role", "unclassified_registered_objects")):
        lines.append("| " + title + " | " + _size_display(storage[key]) + " |")
    physical = storage["physical_locations"]
    lines += [f"| Cataloged physical locations | {physical['known_bytes']:,} bytes + {physical['unknown_locations']:,} locations without a supported size |", "",
              "The reference-native package retains every source-assigned acquired object and its catalog, including source-assigned private outputs. Originals and existing derived representations remain separately identifiable. Its archival package shares those same objects; adding both totals would double-count them. Unassigned production material remains separately inventoried. Git objects and decoded working space are not inferred from compressed sizes.", "",
              "### Candidate representations", "", "| Candidate | Scope | Size |", "|---|---|---|"]
    native, additive = storage["candidate_representations"]
    native_size = f"{native['known_bytes']:,} known bytes + {native['unknown_objects']:,} unresolved object sizes"
    added_size = f"{additive['additional_scenario_low_bytes']:,}–{additive['additional_scenario_high_bytes']:,} additional conditional bytes across {additive['encoded_tables']} native tables in {additive['encoded_assets']} acquired objects"
    lines += ["| Reference-native master | Retain every acquired object with explicit identities and interpretation metadata | " + native_size + " |",
              "| Mixed native/Parquet analytical representation | Add encodings for every supported table in measured compatible groups; retain all other native structures and originals | " + added_size + " |", "",
              f"The conversion plan covers {allowance.get('planned_tables', 0):,} tables in {allowance.get('planned_groups', 0):,} source/schema/format/grain groups. {allowance.get('tables_retained_native_without_extrapolation', 0):,} tables lack a supported full count or decoded size for extrapolation and remain native in this mixed scenario. Another {allowance.get('native_retained_tables', 0):,} typed, remote-recorded, or non-tabular structures retain their native representation. Their retained bytes remain in the whole-collection native subtotal. An all-Parquet total is not asserted where those conversions are unsupported.", "",
              "No complete master was constructed. Same-schema representative densities support explicitly conditional size scenarios. Compression ratios are not transferred between sources or schema variants. A material unknown remains explicit rather than receiving an invented finite bound.", "",
              "## Contributions by source", "",
              "Standalone sizes include shared objects. Removal bytes count only objects that no other selected source references. Adding or removing a source from a scientific dataset can have further coverage and alignment consequences that require an explicit construction.", "",
              "| Row | Source | Native evidence | Assets | Tables | Schema fields | Known retained bytes | Bytes removed with source | Unknown sizes |", "|---:|---|---|---:|---:|---:|---:|---:|---:|"]
    for item in contributions:
        native_state = "complete" if (item.get("native_evidence_completion") or {}).get("complete") or item.get("collection_state") == "Excluded from first version" else "pending"
        lines.append(f"| {item['row']} | {_cell(item['name'],100)} | {native_state} | {item['asset_records']:,} | {item['table_records']:,} | {item['schema_field_entries']:,} | {item['standalone_storage']['known_bytes']:,} | {item['removal_from_full_collection']['known_bytes']:,} | {item['standalone_storage']['unknown_objects']:,} |")
    lines += ["", "### Four-source reference", ""]
    if baseline["state"] == "specified":
        lines.append("The explicit baseline source rows are " + ", ".join(str(row) for row in baseline["source_rows"]) + ". The inclusion catalog reports additional object storage for each source relative to this source set. Historical bytes, analytical cohort and construction outcomes are not reconstructed.")
    else:
        lines.append("The original four-source construction was not identified from an explicit available specification. That decision remains open. Collection and source-removal views cover the available source records identified above; baseline-addition results remain unresolved rather than guessed.")
    lines += ["", "## Relationships and coverage", "", "| Identifier family | Sources | State |", "|---|---|---|"]
    for relationship in relationships:
        if relationship.get("kind") == "identifier_family":
            lines.append("| " + _cell(relationship["namespace"]) + " | " + ", ".join(str(row) for row in relationship["source_rows"]) + " | Conditional; cardinality and joint coverage unmeasured |")
    lines += ["", "Every source has an assessment in the relationship catalog. A shared field name does not establish a shared meaning. County/ZIP/ZCTA namespaces, geography vintage, pooled periods, populations and denominators remain explicit conditions. Native observation coverage and evidence are attached to each table.", "",
              "Complete recorded key summaries, where retained, are compared as sets within identical explicit namespace/vintage/time/population/grain scopes. The coverage-comparison catalog gives union, intersection, source-only keys, and baseline additions. These are key counts and do not assert a joined cohort, row multiplicity, or crosswalk allocation.", "",
              "## Representation measurements", "",
              f"Groups completed: {allowance.get('groups_completed',0)}/{allowance.get('planned_groups',0)}; pending: {allowance.get('groups_pending',0)}; cached groups reused: {allowance.get('cached_groups',0)}. Attempted {allowance.get('samples_attempted',0)} new probes; completed {allowance.get('samples_measured',0)}; refinement passes: {allowance.get('refinement_passes',0)}. Charged input allowance: {allowance.get('input_bytes_used',0):,} bytes. Elapsed probe time: {allowance.get('elapsed_seconds',0):.1f} seconds.", "",
              "[Measurement plan and limits](MEASUREMENT_PLAN.json) · [Actual allowances and pending work](MEASUREMENT_ALLOWANCE.json). Reaching an allowance leaves the remaining groups pending and prevents census completion.", "",
              "| Row | Asset | Sample records | Encoded sample bytes | Full-table scenario |", "|---:|---|---:|---:|---|"]
    for item in measurements:
        if item.get("status") == "measured":
            scenario = f"{item['scenario_low_bytes']:,}–{item['scenario_high_bytes']:,} bytes; {item.get('scenario_evidence_label', item.get('evidence_label'))}" if isinstance(item.get("scenario_low_bytes"), int) else "Native retention; full count/decoded bytes unavailable"
            lines.append(f"| {item.get('row','')} | {_cell(item.get('source_path',item.get('asset_id')),100)} | {item.get('sample_rows',0):,} | {item.get('sample_encoded_bytes',0):,} | {_cell(scenario)} |")
    if not measurements:
        lines.append("| — | No eligible completed conversion measurement | — | — | Native recorded sizes remain available |")
    lines += ["", "Convenience samples support the stated scenarios, not statistical confidence intervals. The catalog records row-count provenance, partition assumptions and all measurement exceptions.", "",
              "## Material limitations and decisions", ""]
    priorities = {"error":0,"pending":0,"decision":1,"limitation":2,"warning":3,"info":4}
    decision_records = _decision_register(issues)
    ordered = heapq.nsmallest(30, decision_records, key=lambda item:(priorities.get(item.get("severity"),3),item["decision_id"]))
    for item in ordered:
        prefix = "Rows " + ", ".join(str(row) for row in item["source_rows"]) + ": " if item["source_rows"] else ""
        lines.append("- " + prefix + _cell(item.get("summary"),500) + f" ({item['affected_findings']:,} linked findings.) Next: " + _cell(item.get("next_action", "Review linked evidence"),400) + (" Owner decision required." if item["owner_input_required"] else ""))
    if len(decision_records) > 30:
        lines.append(f"- The decision register contains {len(decision_records):,} grouped actions; all {len(issues):,} underlying findings remain linked in the issue catalog. The first 30 actions are shown here.")
    if not issues:
        lines.append("No additional unresolved findings were recorded by the census programs.")
    lines += ["", "## Future snapshots and proposed dispositions", "",
              "Unchanged objects can be shared by reference. Revised objects require storage at their actual replacement unit, while retained older snapshots continue to reference their earlier objects. A small record change does not imply a small new file.", "",
              "| Update scenario | Conditional additional payload |", "|---|---|"]
    for scenario in storage["future_snapshot_scenarios"]:
        quantity = scenario.get("additional_known_payload_bytes", scenario.get("new_payload_bytes",0))
        unknown = scenario.get("unbounded_objects", scenario.get("unknown_object_sizes",0))
        lines.append(f"| {_cell(scenario['case'])} | {quantity:,} known bytes" + (f" + {unknown} unresolved object sizes" if unknown else "") + " |")
    lines += ["", "The disposition catalog preserves originals, interpretation material, existing outputs and unregistered recovery work. Multiple identical locations are candidates for review after authoritative and recovery copies are selected. No files were deleted, relocated or rewritten by this census.", "",
              "Repository path changes must update manifests, catalog references and historical mappings together. Working-tree reductions do not imply equivalent reductions in Git history. Build/retention choices remain proposed decisions.", "",
              "## Evidence and reproduction", "",
              "The manifest records the input snapshot/revision, execution settings and machine-readable catalog components. Each measurement carries its scope, evidence, method and date. Recorded acquisition and validation receipts are reused; no release-to-release comparison or repeat-download audit was performed.", ""]
    return (chunk for position, line in enumerate(lines) for chunk in (("\n", line) if position else (line,)))


@_bounded_working_set
def synthesize(repository, snapshot, source_records, output_directory, run_context, emit, cancelled):
    repository, output_directory = Path(repository), Path(output_directory)
    records = sorted(source_records, key=lambda record: int(record["row"]))
    rows = [int(record["row"]) for record in records]
    if len(rows) != len(set(rows)):
        raise ValueError("Census source records contain duplicate source rows")
    selected_rows = sorted(set(int(row) for row in run_context.get("selected_source_rows", rows)))
    selected_total = int(run_context.get("selected_sources_total", len(selected_rows)))
    missing_rows = sorted(set(selected_rows) - set(rows))
    unexpected_rows = sorted(set(rows) - set(selected_rows))
    coverage_complete = not missing_rows and not unexpected_rows and len(rows) == selected_total
    scope = {"selected_sources_total": selected_total, "selected_source_rows": selected_rows,
             "supplied_source_rows": rows, "supplied_sources_total": len(rows),
             "missing_source_rows": missing_rows, "unexpected_source_rows": unexpected_rows,
             "coverage_complete": coverage_complete}
    run_context = {**run_context, "source_scope": scope}
    native_coverage, native_issues = _evidence_coverage(records)
    run_context["native_evidence_coverage"] = native_coverage
    coverage_issues = []
    if not coverage_complete:
        coverage_issues.append(_issue("execution", f"Census synthesis received {len(rows)} source records for {selected_total} selected sources; source coverage is incomplete",
                                      "Resolve the listed source failures and resume; already cataloged independent sources remain reusable",
                                      _safe(run_context.get("source_failures", [])), severity="error",
                                      code="incomplete_source_coverage", missing_source_rows=missing_rows,
                                      supplied_source_rows=rows, unexpected_source_rows=unexpected_rows))
    _check(cancelled)
    _activity(emit, "Mapping conditional identifier relationships", stage="C", operation="relationship catalog")
    relationships = build_relationships(records)
    assets, objects, storage_issues = _storage_objects(records)
    baseline, baseline_issues = _baseline(repository, records, run_context)
    contributions = _contributions(records, objects, relationships, baseline, emit, cancelled)
    _activity(emit, "Computing recorded storage and measuring selected representation cases", stage="E", operation="storage estimates")
    measurement_plan = _representation_plan(records, run_context)
    public_plan = {key: value for key, value in measurement_plan.items() if key not in {"groups", "native_retained"}}
    public_plan["groups"] = _workspace().sequence(({key: value for key, value in group.items() if key not in {"tables", "field_names"}} for group in measurement_plan["groups"]), "public-measurement-groups")
    plan_path = output_directory / "MEASUREMENT_PLAN.json"
    _atomic_json(plan_path, public_plan)
    run_context["_representation_plan"] = measurement_plan
    measurements, allowance, probe_issues = _representation_probes(records, run_context, emit, cancelled)
    run_context.pop("_representation_plan", None)
    run_context["measurement_scope"] = allowance
    storage, locations = _storage_report(objects, assets, measurements, run_context)
    reference_issues = _validate_references(records)
    additional_issues = _workspace().sequence(chain(storage_issues, baseline_issues, probe_issues, reference_issues, coverage_issues, native_issues), "additional-issues")
    unknown_count = storage["retained_native_objects"]["unknown_objects"]
    if unknown_count:
        additional_issues.append(_issue("documentation", f"{unknown_count} retained object sizes remain unsupported",
                                        "Use the object catalog to target missing transfer/stat receipts; do not redownload the full collection", ["catalog/objects-*.jsonl"]))
    unclassified_count = storage["unclassified_registered_objects"]["objects"]
    if unclassified_count:
        additional_issues.append(_issue("documentation", f"{unclassified_count} registered objects have unresolved original/derived/documentation classification",
                                        "Resolve roles from saved provenance receipts; their known bytes are retained but not silently counted as originals", ["catalog/assets-*.jsonl"]))
    unregistered_count = storage["unregistered_private_objects"]["asset_records"]
    if unregistered_count:
        additional_issues.append(_issue("documentation", f"{unregistered_count} source-assigned private production objects are retained in the native package without a completed publication registration",
                                        "Preserve these objects and reconcile their authoritative/recovery locations before choosing a disposition", ["catalog/assets-*.jsonl", "catalog/locations-*.jsonl"]))
    issues = _unique_issues(records, additional_issues)
    decisions = _decision_register(issues)
    _activity(emit, "Writing source contributions, storage scenarios and proposed dispositions", stage="F", operation="catalog publication")
    catalogs = _metadata_catalogs(repository, records, output_directory, relationships, cancelled)
    for name, entries in (("objects", objects), ("locations", locations), ("contributions", contributions),
                          ("measurements", measurements), ("issues", issues),
                          ("representation_estimates", allowance.get("predictions", [])),
                          ("coverage_comparisons", _coverage_comparisons(records, baseline.get("source_rows", []))),
                          ("decisions", decisions),
                          ("dispositions", _cleanup_records(objects, assets))):
        catalogs.append(_catalog(repository, output_directory / "catalog", name, entries, cancelled))
    outputs = _all_paths(catalogs) + [_relative(repository, plan_path)]
    catalog_bytes = sum(shard["bytes"] for item in catalogs for shard in [*item["shards"], *item.get("fragment_shards", [])])
    storage, _ = _storage_report(objects, assets, measurements, run_context, catalog_bytes)
    storage_path = output_directory / "STORAGE.json"
    _atomic_json(storage_path, storage)
    outputs.append(_relative(repository, storage_path))
    baseline_path = output_directory / "BASELINE.json"
    _atomic_json(baseline_path, baseline)
    outputs.append(_relative(repository, baseline_path))
    probe_path = output_directory / "MEASUREMENT_ALLOWANCE.json"
    _atomic_json(probe_path, allowance)
    outputs.append(_relative(repository, probe_path))
    # Execution inconsistencies remain failures, not source limitations.
    errors = _workspace().sequence((item for item in issues if item.get("kind") in {"execution", "publication"} and item.get("severity") == "error"), "execution-errors")
    pending_issues = sum(item.get("severity") == "pending" for item in issues)
    unfinished = not native_coverage["complete"] or not allowance.get("complete", False) or bool(pending_issues)
    limited = bool(issues or any(source.get("limitation") for source in records))
    state = "failed" if errors else "blocked" if unfinished else "complete_with_limitations" if limited else "complete"
    report_path = output_directory / "REPORT.md"
    _atomic_text(report_path, _report(repository, snapshot, records, run_context, contributions,
                                     relationships, baseline, storage, measurements, allowance, issues, catalogs, state))
    outputs.append(_relative(repository, report_path))
    counts = {"sources": len(records), "data_bearing_sources": sum(any(asset.get("acquired") is not False and asset.get("registered", True) and asset.get("role") in ORIGINAL_ROLES | {"derived"} for asset in source.get("assets", [])) for source in records),
              "selected_sources_total": selected_total, "supplied_sources_total": len(records),
              "missing_sources": max(len(missing_rows), selected_total-len(records)),
              "asset_records": len(assets), "distinct_objects": len(objects),
              "products": next(item["records"] for item in catalogs if item["name"] == "products"),
              "tables": sum(len(source.get("tables", [])) for source in records),
              "schemas": next(item["records"] for item in catalogs if item["name"] == "schemas"),
              "schema_field_entries": next(item["records"] for item in catalogs if item["name"] == "fields"),
              "relationships": len(relationships), "issues": len(issues), "execution_errors": len(errors),
              "native_sources_complete": native_coverage["sources_complete"], "native_sources_pending": native_coverage["sources_pending"],
              "measurement_groups_total": allowance.get("planned_groups", 0), "measurement_groups_complete": allowance.get("groups_completed", 0),
              "measurement_groups_pending": allowance.get("groups_pending", 0), "decisions": len(decisions),
              "known_retained_bytes": storage["retained_native_objects"]["known_bytes"],
              "unknown_object_sizes": unknown_count, "new_probe_measurements": allowance["samples_measured"]}
    output_metadata = []
    for relative in outputs:
        _check(cancelled)
        path = repository / relative
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        output_metadata.append({"path": relative, "size_bytes": path.stat().st_size,
                                "sha256": digest.hexdigest(), "identity_scope": "New census output, not an existing acquired payload"})
    stage_results = {stage: {"state": "complete_with_limitations" if limited else "complete"}
                     for stage in ("C", "D", "E", "F")}
    if errors:
        for stage in stage_results:
            stage_results[stage]["state"] = "partial" if not coverage_complete else "failed"
    if unfinished:
        for stage in stage_results:
            stage_results[stage]["state"] = "partial"
    substantive_errors = _workspace().sequence((item for item in errors if item.get("code") != "incomplete_source_coverage"), "substantive-errors")
    failed_rows = {item["row"] for item in substantive_errors if item.get("row") is not None}
    pending_measurement_rows = set(allowance.get("rows_with_pending_measurements", []))
    assessed_rows = sorted(set(native_coverage["complete_source_rows"]) - failed_rows - pending_measurement_rows) if not unexpected_rows and not any(item.get("row") is None for item in substantive_errors) else []
    manifest = {"version": VERSION, "snapshot": snapshot, "run_id": run_context.get("run_id"),
                "generated_utc": _now(), "state": state, "input": _safe({key: value for key, value in run_context.items() if key != "measurement_scope"}),
                "counts": counts, "coverage_complete": coverage_complete, "source_scope": scope,
                "native_evidence_coverage": native_coverage, "executable_work_complete": not unfinished and not errors,
                "assessed_source_rows": assessed_rows, "stage_results": stage_results, "catalogs": catalogs,
                "output_files": output_metadata, "measurement_allowance": allowance,
                "evidence_labels": {"Measured": "Completed measurement of a defined object", "Recorded": "Existing receipt, manifest or source metadata", "Estimated": "Explicit conditional scenario", "Unknown": "Evidence insufficient"},
                "preservation": {"originals_retained": True, "semantic_transformations_applied": False,
                                 "master_constructed": False, "cleanup_executed": False},
                "validation": {"source_rows_unique": True, "catalog_shards_below_limit": True,
                               "catalog_reference_errors": len(reference_issues), "checks_reused": "Existing source validation retained"}}
    manifest_path = output_directory / "MANIFEST.json"
    _atomic_json(manifest_path, manifest)
    outputs.append(_relative(repository, manifest_path))
    message = "Partial census catalogs are written; executable native evidence or measurements remain unfinished" if unfinished or errors else "Census catalogs and source assessments are complete; final publication is required"
    _activity(emit, message, stage="F", operation="final report", sources_cataloged=len(records), issues=len(issues))
    reference_issue_ids = _workspace().unique()
    for finding in reference_issues:
        reference_issue_ids.add(finding["issue_id"])
    return {"state": state, "coverage_complete": coverage_complete and native_coverage["complete"], "assessed_source_rows": assessed_rows,
            "missing_source_rows": missing_rows, "issues": issues, "output_paths": sorted(set(outputs)), "counts": counts,
            "stats": counts, "stage_results": stage_results, "contributions": contributions,
            "storage": storage, "measurement_allowance": allowance, "native_evidence_coverage": native_coverage,
            "repairable_issues": _workspace().sequence((item for item in errors if item.get("code") == "unfinished_representation_measurement" or item["issue_id"] in reference_issue_ids), "repairable-issues"),
            "stages_complete": [stage for stage, item in stage_results.items() if item["state"] in {"complete", "complete_with_limitations"}],
            "executable_work_complete": not unfinished and not errors}
