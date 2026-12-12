"""Evidence-based SubstanceNet census synthesis; no collection or construction.

The inputs are the inventory/profiling records produced by the census runtime.
All counts retain their scope. Candidate identifier links are not measured joins.
Large catalogs use bounded JSONL shards and all publications use atomic replaces.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

VERSION = "2026-12-census-analysis-1"
CATALOG_SHARD_BYTES = 16 * 1024 * 1024
KNOWN_EVIDENCE = {"Measured", "Recorded"}
ORIGINAL_ROLES = {"original", "logical_original"}
INTERPRETATION_ROLES = {"metadata", "documentation", "dictionary", "sidecar"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _identity(prefix, value):
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode()
    return prefix + "-" + hashlib.sha256(encoded).hexdigest()[:24]


def _safe(value):
    """Public receipts never serialize runtime objects or credential values."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()
                if not str(key).startswith("_") and key not in {"probe_budget", "cancelled", "emit"}}
    if isinstance(value, (list, tuple, set)):
        return [_safe(item) for item in value]
    return None


def _encoded(value):
    text = json.dumps(_safe(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    try:
        from substancenet_execution_state import redact
        text = redact(text)
    except ImportError:
        for name, secret in os.environ.items():
            if len(secret) >= 8 and any(part in name.upper() for part in ("TOKEN", "PASSWORD", "SECRET", "API_KEY")):
                text = text.replace(secret, "[REDACTED]")
    return text


def _atomic_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
    return path


def _atomic_json(path, value):
    return _atomic_text(path, _encoded(value) + "\n")


def _relative(repository, path):
    return Path(path).resolve().relative_to(Path(repository).resolve()).as_posix()


def _check(cancelled):
    if cancelled is not None and cancelled():
        raise InterruptedError("Census synthesis interrupted; completed catalogs are retained")


def _activity(emit, message, **details):
    if emit is not None:
        emit(message, **details)


def _catalog(repository, directory, name, records, cancelled=None):
    """Bound complete JSONL records into atomic, independently readable shards."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    shards, lines, byte_count, count, total_count = [], [], 0, 0, 0

    def flush():
        nonlocal lines, byte_count, count
        if not lines:
            return
        path = directory / (name + "-" + str(len(shards) + 1).zfill(5) + ".jsonl")
        _atomic_text(path, "".join(lines))
        shards.append({"path": _relative(repository, path), "records": count,
                       "bytes": byte_count})
        lines, byte_count, count = [], 0, 0

    for record in records:
        _check(cancelled)
        text = _encoded(record) + "\n"
        size = len(text.encode("utf-8"))
        if size > CATALOG_SHARD_BYTES:
            raise ValueError("One " + name + " catalog record exceeds the 16 MiB publication limit; split its nested metadata")
        if lines and byte_count + size > CATALOG_SHARD_BYTES:
            flush()
        lines.append(text)
        byte_count += size
        count += 1
        total_count += 1
    flush()
    if not shards:
        path = directory / (name + "-00001.jsonl")
        _atomic_text(path, "")
        shards = [{"path": _relative(repository, path), "records": 0, "bytes": 0}]
    return {"name": name, "records": total_count, "shards": shards}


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
    seen = set()
    for source in records:
        for entry in source.get("schemas", []):
            item = dict(entry)
            item["row"] = int(source["row"])
            item.setdefault("schema_id", _identity("schema", [item["row"], item.get("fields")]))
            key = (item["row"], item["schema_id"])
            if key not in seen:
                seen.add(key)
                yield item


def _field_records(records):
    """A source-qualified field record is not a shared semantic variable."""
    seen = set()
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
    result, seen = [], set()
    for source in records:
        for issue in source.get("issues", []):
            item = dict(issue) if isinstance(issue, dict) else {"message": str(issue)}
            item.setdefault("row", int(source["row"]))
            item.setdefault("kind", "documentation")
            item.setdefault("severity", "limitation")
            item.setdefault("issue_id", _identity("issue", item))
            if item["issue_id"] not in seen:
                result.append(item)
                seen.add(item["issue_id"])
    for issue in additional:
        if issue["issue_id"] not in seen:
            result.append(issue)
            seen.add(issue["issue_id"])
    return result


def _validate_references(source_records):
    findings = []
    for source in source_records:
        row = int(source["row"])
        assets = [item.get("asset_id") for item in source.get("assets", [])]
        tables = [item.get("table_id") for item in source.get("tables", [])]
        schemas = {item.get("schema_id") for item in source.get("schemas", [])}
        for category, values in (("asset", assets), ("table", tables)):
            if None in values or len(values) != len(set(values)):
                findings.append(_issue("execution", f"{category.capitalize()} identities are missing or repeated in the source catalog", "Repair the affected source catalog and resume the census", row=row, severity="error"))
        asset_set = set(assets)
        for table in source.get("tables", []):
            if table.get("asset_id") not in asset_set:
                findings.append(_issue("execution", "A table refers to an asset absent from its source inventory", "Repair the table-to-asset reference and resume", [table.get("table_id"), table.get("asset_id")], row, severity="error"))
            if table.get("schema_id") is not None and table["schema_id"] not in schemas:
                findings.append(_issue("execution", "A table refers to a schema absent from its source profile", "Repair the table-to-schema reference and resume", [table.get("table_id"), table.get("schema_id")], row, severity="error"))
    return findings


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


def build_relationships(source_records):
    """Generate identifier-family catalogs, never fabricate overlap or join counts."""
    schemas = {(int(s["row"]), s["schema_id"]): s for s in _schema_records(source_records)}
    groups = defaultdict(list)
    per_source = defaultdict(list)
    known = []
    for source in source_records:
        row = int(source["row"])
        for relationship in source.get("relationships", []):
            if not isinstance(relationship, dict):
                continue
            item = dict(relationship)
            item.setdefault("row", row)
            item.setdefault("status", "conditional")
            if item["status"] == "established" and not item.get("evidence"):
                item["status"] = "unresolved"
                item["reason"] = "Established relationship claim has no linked evidence"
            item.setdefault("relationship_id", _identity("relationship", item))
            known.append(item)
        for table in source.get("tables", []):
            schema = schemas.get((row, table.get("schema_id")), {})
            names = []
            for key in table.get("keys", []) or []:
                if isinstance(key, str):
                    names.append(key)
                elif isinstance(key, dict):
                    columns = key.get("columns") or key.get("fields") or [key.get("name")]
                    if isinstance(columns, str):
                        columns = [columns]
                    names.extend(x for x in columns if x)
            names.extend(field if isinstance(field, str) else field.get("name") for field in schema.get("fields", []))
            for name in dict.fromkeys(x for x in names if x):
                family = _key_family(name)
                if not family:
                    continue
                item = {"row": row, "table_id": table.get("table_id"), "schema_id": table.get("schema_id"), "field": name,
                        "grain": table.get("grain"), "coverage": table.get("coverage", {}),
                        "evidence": table.get("evidence", [])}
                groups[family].append(item)
                per_source[row].append(family)
    relationships = known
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
    for family, members in sorted(groups.items()):
        rows = sorted({entry["row"] for entry in members})
        grouped_members = {}
        for member in members:
            member_key = (member["row"], member.get("schema_id"), member["field"])
            entry = grouped_members.setdefault(member_key, {
                "relationship_id": _identity("identifier-member", [family, *member_key]),
                "kind": "identifier_membership", "namespace": family,
                "status": "conditional", "row": member["row"],
                "schema_id": member.get("schema_id"), "field": member["field"],
                "table_count": 0, "example_table_ids": [],
                "all_tables_selector": {"catalog": "tables", "row": member["row"], "schema_id": member.get("schema_id")},
                "evidence": []})
            entry["table_count"] += 1
            if len(entry["example_table_ids"]) < 16:
                entry["example_table_ids"].append(member.get("table_id"))
            if len(entry["evidence"]) < 16:
                entry["evidence"].extend(str(value) for value in member.get("evidence", [])[:16-len(entry["evidence"])])
        relationships.extend(grouped_members.values())
        relationships.append({"relationship_id": _identity("relationship-family", family),
                              "kind": "identifier_family", "namespace": family,
                              "status": "conditional", "source_rows": rows,
                              "member_groups": len(grouped_members), "table_field_occurrences": len(members),
                              "membership_selector": {"kind": "identifier_membership", "namespace": family}, "cardinality": "Unknown",
                              "unmatched_records": None, "ambiguous_records": None,
                              "join_multiplication": None, "conditions": family_conditions[family],
                              "evidence_label": "Recorded",
                              "method": "Candidate family inferred from recorded field names; no payload join was performed"})
    for source in source_records:
        row = int(source["row"])
        excluded = source.get("collection_state") == "Excluded from first version"
        namespaces = sorted(set(per_source[row]))
        relationships.append({"relationship_id": _identity("source-assessment", row),
                              "kind": "source_assessment", "row": row,
                              "status": "not_applicable" if excluded else ("conditional" if namespaces else "unresolved"),
                              "identifier_families": namespaces,
                              "role": "disposition_evidence" if excluded else ("native_tables" if source.get("tables") else "documentation_or_unresolved_structure"),
                              "reason": ("No acquired provider dataset is asserted" if excluded else
                                         "Candidate links require namespace, vintage, temporal and population checks" if namespaces else
                                         "No supported shared identifier was established from the available native schemas"),
                              "next_action": None if excluded else "Review native keys and documented crosswalks before selecting a dataset construction",
                              "evidence": source.get("evidence", [])})
    return relationships


def _nonnegative_integer(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def _storage_objects(source_records):
    assets = list(_asset_records(source_records))
    by_id = {asset["asset_id"]: asset for asset in assets}
    objects, issues = {}, []
    for asset in assets:
        if asset.get("acquired") is False or asset.get("storage_role") == "archive_member" or not asset.get("registered", True):
            continue
        role = asset.get("role", "unknown")
        parent_id = asset.get("logical_original_id") or asset.get("parent_asset_id")
        if role == "transport_part" and parent_id in by_id:
            continue
        size = _nonnegative_integer(asset.get("size_bytes"))
        size_evidence = asset.get("size_evidence", "Unknown")
        ordered = asset.get("ordered_assets") or []
        if size is None and ordered:
            parts = [by_id.get(item if isinstance(item, str) else item.get("asset_id")) for item in ordered]
            part_sizes = [_nonnegative_integer(part.get("size_bytes")) if part else None for part in parts]
            if parts and all(value is not None for value in part_sizes):
                size, size_evidence = sum(part_sizes), "Recorded"
        digest = str(asset.get("sha256") or "").lower()
        identity = "sha256:" + digest if re.fullmatch(r"[a-f0-9]{64}", digest) else "asset:" + asset["asset_id"]
        if identity not in objects:
            objects[identity] = {"object_id": _identity("object", identity), "identity_basis": identity,
                                 "sha256": digest if identity.startswith("sha256:") else None,
                                 "size_bytes": size, "size_evidence": size_evidence if size is not None else "Unknown",
                                 "source_rows": [], "asset_ids": [], "roles": [], "locations": [],
                                 "evidence": [], "logical_original": bool(asset.get("logical_original")),
                                 "ordered_assets": ordered}
        obj = objects[identity]
        if size is not None and obj["size_bytes"] is not None and size != obj["size_bytes"]:
            issues.append(_issue("execution", "Recorded sizes disagree for the same SHA-256 identity", "Resolve the conflicting metadata receipts without redownloading unchanged objects", [obj["asset_ids"], asset["asset_id"]], asset["row"], severity="error"))
            obj["size_conflict"] = sorted(set(obj.get("size_conflict", []) + [size, obj["size_bytes"]]))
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
        for key in ("source_rows", "asset_ids", "roles", "locations"):
            obj[key] = sorted(set(str(v) if key != "source_rows" else int(v) for v in obj[key]))
        obj["evidence"] = list(dict.fromkeys(str(v) for v in obj["evidence"]))
    return assets, list(objects.values()), issues


def _size_summary(objects):
    items = list(objects)
    known = [item for item in items if _nonnegative_integer(item.get("size_bytes")) is not None]
    counts = Counter(item.get("size_evidence", "Unknown") for item in known)
    subtotal = sum(item["size_bytes"] for item in known)
    unknown = [item["object_id"] for item in items if item.get("size_bytes") is None]
    return {"known_bytes": subtotal, "known_gb": subtotal / 1e9, "known_gib": subtotal / (1024 ** 3),
            "objects": len(items), "objects_with_known_size": len(known), "unknown_objects": len(unknown),
            "unknown_object_ids": unknown, "evidence_counts": dict(counts),
            "total_bytes": subtotal if not unknown else None,
            "upper_bound_bytes": subtotal if not unknown else None,
            "interpretation": "Known subtotal plus unresolved objects" if unknown else "All cataloged object sizes are accounted for; remote bytes were not reverified"}


def _physical_locations(assets):
    locations = {}
    for asset in assets:
        if asset.get("storage_role") == "archive_member":
            continue
        details = {str(item.get("location") or item.get("path") or item.get("url")): item
                   for item in asset.get("location_details", []) if isinstance(item, dict)}
        for location in asset.get("locations", []):
            if isinstance(location, dict):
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
            entry = locations.setdefault(key, {"location_id": _identity("location", key), "location": location,
                                              "kind": kind, "size_bytes": size,
                                              "evidence_label": detail.get("evidence_label", "Recorded"),
                                              "asset_ids": [], "source_rows": []})
            entry["asset_ids"].append(asset["asset_id"])
            entry["source_rows"].append(asset["row"])
            if entry["size_bytes"] != size and size is not None:
                entry["size_bytes"] = None
                entry["limitation"] = "Conflicting logical sizes for one physical location; use its transfer/stat receipt"
    for entry in locations.values():
        entry["asset_ids"] = sorted(set(entry["asset_ids"]))
        entry["source_rows"] = sorted(set(entry["source_rows"]))
    return list(locations.values())


def _unassigned_production_records(source_records):
    matched = {str(location) for source in source_records for asset in source.get("assets", [])
               for location in asset.get("locations", []) if isinstance(location, str)}
    matched_inodes = {(item.get("device"), item.get("inode")) for source in source_records
                      for asset in source.get("assets", []) for item in asset.get("location_details", [])
                      if isinstance(item, dict) and item.get("device") is not None and item.get("inode") is not None}
    seen, seen_inodes = set(), set()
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
    if isinstance(specification, dict):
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
    for source in source_records:
        groups = {}
        row = int(source["row"])
        for asset in source.get("assets", []):
            product_id = asset.get("product_id") or _identity("product", [row, "unclassified"])
            product = groups.setdefault(product_id, {"product_id": product_id, "row": row, "editions": [], "asset_ids": [], "table_ids": [], "evidence": [], "grouping_evidence": asset.get("product_grouping_evidence", "Unresolved physical grouping"), "edition_evidence": asset.get("edition_evidence", "Unknown")})
            if asset.get("edition") is not None:
                product["editions"].append(str(asset["edition"]))
            product["asset_ids"].append(asset.get("asset_id"))
        for table in source.get("tables", []):
            product_id = table.get("product_id") or _identity("product", [row, "unclassified"])
            product = groups.setdefault(product_id, {"product_id": product_id, "row": row, "editions": [], "asset_ids": [], "table_ids": [], "evidence": []})
            product["table_ids"].append(table.get("table_id"))
            product["evidence"].extend(table.get("evidence", []))
        for product in groups.values():
            for key in ("editions", "asset_ids", "table_ids", "evidence"):
                product[key] = sorted(set(str(item) for item in product[key] if item is not None))
            product["asset_count"] = len(product["asset_ids"])
            product["table_count"] = len(product["table_ids"])
            product["all_members_selector"] = {"row": row, "product_id": product["product_id"], "catalogs": ["assets", "tables"]}
            if len(product["asset_ids"]) > 256:
                product["example_asset_ids"] = product.pop("asset_ids")[:256]
            if len(product["table_ids"]) > 256:
                product["example_table_ids"] = product.pop("table_ids")[:256]
            yield product


def _contributions(source_records, objects, relationships, baseline, emit=None, cancelled=None):
    baseline_rows = set(baseline.get("source_rows", []))
    source_by_row = {int(record["row"]): record for record in source_records}
    members = defaultdict(list)
    for obj in objects:
        for row in obj["source_rows"]:
            members[row].append(obj)
    result = []
    for row, source in sorted(source_by_row.items()):
        _check(cancelled)
        _activity(emit, "Assessing source contribution and recorded coverage", stage="D", row=row, source=source.get("name"), operation="source contribution")
        contained = members[row]
        unique = [obj for obj in contained if obj["source_rows"] == [row]]
        shared = [obj for obj in contained if len(obj["source_rows"]) > 1]
        fields = [field for field in _field_records([source])]
        tables = source.get("tables", [])
        native_counts = [{"table_id": table.get("table_id"), "row_count": table.get("row_count"),
                          "evidence_label": table.get("row_count_evidence", "Unknown"),
                          "grain": table.get("grain", "Unknown"), "coverage": table.get("coverage", {}),
                          "scope": "This native table/partition only; overlapping tables are not deduplicated"}
                         for table in tables[:32]]
        coverage_facts = {}
        for table in tables:
            coverage = table.get("coverage", {})
            if coverage:
                coverage_facts.setdefault(_encoded(coverage), coverage)
        added = [obj for obj in contained if not (set(obj["source_rows"]) & baseline_rows)] if baseline_rows else None
        result.append({"row": row, "name": source.get("name"), "collection_state": source.get("collection_state"),
                       "limitation": source.get("limitation"), "asset_records": len(source.get("assets", [])),
                       "table_records": len(tables), "schema_variants": len(list(_schema_records([source]))),
                       "schema_field_entries": len(fields),
                       "distinct_field_names": len({field.get("name") for field in fields if field.get("name")}),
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
                       "distinct_coverage_descriptions": len(coverage_facts),
                       "coverage_examples": list(coverage_facts.values())[:64],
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
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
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


def _representation_probes(source_records, run_context, emit, cancelled):
    settings = dict(run_context.get("probe_configuration") or {})
    configured = {
        "max_bytes": int(settings.get("max_bytes", 128 * 1024 * 1024)),
        "per_file_bytes": int(settings.get("per_file_bytes", 16 * 1024 * 1024)),
        "max_records": int(settings.get("max_records", 10000)),
        "max_samples": int(settings.get("max_samples", 8)),
        "max_seconds": float(settings.get("max_seconds", 1800)),
        "python": str(settings.get("python") or sys.executable),
        "temporary_directory": str(settings.get("temporary_directory") or tempfile.gettempdir()),
    }
    if any(configured[key] < 0 for key in ("max_bytes", "per_file_bytes", "max_records", "max_samples", "max_seconds")):
        raise ValueError("Representation probe allowances cannot be negative")
    prior = [dict(item) for item in run_context.get("measurement_probes", []) if isinstance(item, dict)]
    for source in source_records:
        prior.extend(dict(item) for item in source.get("measurement_probes", source.get("probes", [])) if isinstance(item, dict))
    temporary_root = Path(configured["temporary_directory"])
    checkpoint_path = temporary_root / "representation-probes.json"
    if checkpoint_path.is_file():
        saved = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        if saved.get("version") == VERSION:
            prior.extend(item for item in saved.get("measurements", []) if isinstance(item, dict))
    assets = {item["asset_id"]: item for item in _asset_records(source_records)}
    fingerprints = {}
    for asset_id, asset in assets.items():
        path = _available_local_path(asset)
        if path is not None:
            stat = path.stat()
            fingerprints[asset_id] = _identity("probe-input", [asset_id, asset.get("sha256"), str(path), stat.st_size, stat.st_mtime_ns, configured["max_records"], configured["per_file_bytes"]])
    previous_by_asset = {}
    for item in prior:
        if item.get("status") == "measured" and item.get("input_fingerprint") == fingerprints.get(item.get("asset_id")):
            previous_by_asset[item["asset_id"]] = item
    prior = list(previous_by_asset.values())
    completed_ids = set(previous_by_asset)
    candidates = []
    for table in _table_records(source_records):
        asset = assets.get(table.get("asset_id"))
        if not asset or asset.get("acquired") is False or asset.get("asset_id") in completed_ids:
            continue
        path = _available_local_path(asset)
        if path is None or not re.search(r"\.(?:csv|tsv)(?:\.gz)?$", path.name, re.I):
            continue
        row_count = _nonnegative_integer(table.get("row_count"))
        if row_count is None or table.get("row_count_evidence") not in KNOWN_EVIDENCE:
            continue
        if not row_count:
            continue
        candidates.append((asset, table, path))
    candidates.sort(key=lambda value: (value[0].get("role") not in ORIGINAL_ROLES,
                                       -(value[0].get("size_bytes") or 0), str(value[2])))
    # Cover different source/format cases before a second sample from one source.
    unique, repeated, covered = [], [], set()
    for item in candidates:
        identity = (item[0]["row"], item[0].get("format"))
        (repeated if identity in covered else unique).append(item)
        covered.add(identity)
    candidates = unique + repeated
    allowance = {**configured, "eligible_tables": len(candidates), "input_bytes_used": 0,
                 "samples_attempted": 0, "samples_measured": 0, "elapsed_seconds": 0.0,
                 "scope": "Local delimited tables with trustworthy full-table row counts; no remote download"}
    issues, measurements = [], prior
    if not candidates or any(configured[key] == 0 for key in ("max_bytes", "per_file_bytes", "max_records", "max_samples", "max_seconds")):
        allowance["reason"] = "No eligible local delimited table requires a probe, or the configured allowance is zero"
        return measurements, allowance, issues
    try:
        check = subprocess.run([configured["python"], "-c", "import pyarrow, pyarrow.parquet"],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.PIPE, timeout=15, text=True)
        if check.returncode:
            raise RuntimeError(check.stderr[-1000:].strip())
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        allowance["reason"] = "Existing Parquet interpreter unavailable"
        issues.append(_issue("representation", "Bounded Parquet representation probes could not use the existing interpreter: " + str(error),
                             "Use the recorded native package estimate; resume with the existing Parquet interpreter if that alternative is material", severity="limitation"))
        return measurements, allowance, issues
    temporary_root.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    deadline = started + configured["max_seconds"]
    for asset, table, path in candidates[:configured["max_samples"]]:
        _check(cancelled)
        remaining = configured["max_bytes"] - allowance["input_bytes_used"]
        if remaining <= 0 or time.monotonic() >= deadline:
            break
        max_bytes = min(configured["per_file_bytes"], remaining)
        _activity(emit, "Measuring a bounded lossless string-column Parquet representation", stage="E",
                  row=asset["row"], artifact=asset.get("path"), operation="representation probe",
                  input_bytes=allowance["input_bytes_used"], input_byte_limit=configured["max_bytes"])
        allowance["samples_attempted"] += 1
        with tempfile.TemporaryDirectory(prefix="census-probe-", dir=temporary_root) as directory:
            request = {"path": str(path), "directory": directory, "max_bytes": max_bytes,
                       "max_records": configured["max_records"],
                       "encoding": table.get("sampling", {}).get("encoding") or "utf-8-sig",
                       "delimiter": table.get("sampling", {}).get("delimiter") or ("\t" if re.search(r"\.tsv(?:\.gz)?$", path.name, re.I) else ",")}
            try:
                measured = _run_probe([configured["python"], "-c", _PARQUET_PROBE_PROGRAM,
                                       json.dumps(request)], cancelled, deadline)
                used = int(measured["sample_input_bytes"])
                allowance["input_bytes_used"] += used
                allowance["samples_measured"] += 1
                total_rows = table["row_count"]
                if measured["complete_input"] and measured["sample_rows"] != total_rows:
                    issues.append(_issue("representation", "A complete probe read disagrees with the recorded native row count",
                                         "Resolve the count scope or header convention before extrapolating this table", [table.get("table_id"), asset["asset_id"]], asset["row"]))
                    continue
                densities = [measured["payload_bytes_per_record"]] + [item["payload_bytes_per_record"] for item in measured["chunk_statistics"]]
                partitions = math.ceil(total_rows / measured["sample_rows"])
                overhead = partitions * measured["empty_schema_bytes"]
                if measured["complete_input"]:
                    lower = upper = measured["sample_encoded_bytes"]
                    evidence_label = "Measured"
                else:
                    lower = math.ceil(overhead + total_rows * min(densities))
                    upper = math.ceil(overhead + total_rows * max(densities))
                    evidence_label = "Estimated"
                measurement = {"measurement_id": _identity("probe", [asset["asset_id"], VERSION, configured["max_records"]]),
                               "status": "measured", "row": asset["row"], "asset_id": asset["asset_id"],
                               "input_fingerprint": fingerprints[asset["asset_id"]],
                               "table_id": table["table_id"], "source_sha256": asset.get("sha256"),
                               "source_path": asset.get("path"), "measurement_date": _now(),
                               "evidence_label": evidence_label, "native_row_count": total_rows,
                               "native_row_count_evidence": table["row_count_evidence"], **measured,
                               "scenario_low_bytes": lower, "scenario_high_bytes": upper,
                               "partition_rows": measured["sample_rows"],
                               "assumptions": ["Every native cell remains a string; original field names are carried in schema metadata",
                                               "The remainder follows the sampled schema and observed encoding densities",
                                               "Repeated partitions use the measured sample-row partition size"],
                               "uncertainty": "Convenience-sample scenario range, not a confidence interval or unconditional bound",
                               "information_preservation": "Originals remain retained; the probe does not establish semantic normalization or replace source files"}
                measurements.append(measurement)
                _atomic_json(checkpoint_path, {"version": VERSION, "updated_utc": _now(), "measurements": measurements})
            except InterruptedError:
                raise
            except (OSError, ValueError, RuntimeError, TimeoutError) as error:
                # The child may have consumed the allowance before failing. Charge
                # the full reserved budget rather than pretend failed I/O was free.
                allowance["input_bytes_used"] += max_bytes
                issues.append(_issue("representation", "Bounded representation probe did not finish: " + str(error),
                                     "Retain the native asset and inspect the recorded probe failure before refining this representation",
                                     [table.get("table_id"), asset["asset_id"]], asset["row"]))
    allowance["elapsed_seconds"] = round(time.monotonic() - started, 3)
    allowance["remaining_input_bytes"] = max(0, configured["max_bytes"] - allowance["input_bytes_used"])
    allowance["refinement_passes"] = 0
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
    location_known = [item for item in locations if item.get("size_bytes") is not None]
    by_kind = defaultdict(lambda: {"known_bytes": 0, "unknown_locations": 0, "locations": 0})
    for location in locations:
        summary = by_kind[location["kind"]]
        summary["locations"] += 1
        if location["size_bytes"] is None:
            summary["unknown_locations"] += 1
        else:
            summary["known_bytes"] += location["size_bytes"]
    probes = [probe for probe in measurements if probe.get("status") == "measured" and isinstance(probe.get("scenario_low_bytes"), int)]
    # Several table descriptors can point to the same asset. A materialized
    # encoding is charged once for a given input identity and codec scenario.
    probe_by_asset = {}
    for probe in probes:
        probe_by_asset.setdefault(probe["asset_id"], probe)
    probes = list(probe_by_asset.values())
    low = sum(probe["scenario_low_bytes"] for probe in probes)
    high = sum(probe["scenario_high_bytes"] for probe in probes)
    source_scope = run_context.get("source_scope", {})
    coverage_complete = source_scope.get("coverage_complete", True)
    native_total = retained["total_bytes"] if coverage_complete else None
    native_candidate = {"candidate_id": "native_retained_master", "representation": "Reference package of registered source-native objects, existing derived tables and interpretation metadata, indexed without merging observations",
                        "evidence_label": "Recorded", "known_bytes": retained["known_bytes"] + generated_bytes,
                        "total_bytes": native_total + generated_bytes if native_total is not None else None,
                        "unknown_objects": retained["unknown_objects"], "new_catalog_bytes": generated_bytes,
                        "information_preservation": "Every registered acquired object is retained once with all source references; no claim of a unified analytical table or semantic deduplication. Unregistered private material requires reconciliation.",
                        "materialized": False}
    native_candidate["source_scope"] = source_scope
    native_candidate["coverage_complete"] = coverage_complete
    additive = {"candidate_id": "native_master_plus_probed_encodings",
                "representation": "Retain the native master and add only the explicitly measured string-column Parquet encodings",
                "evidence_label": "Estimated" if any(probe.get("evidence_label") == "Estimated" for probe in probes) else "Measured",
                "encoded_assets": len(probes), "additional_scenario_low_bytes": low,
                "additional_scenario_high_bytes": high,
                "known_total_scenario_low_bytes": retained["known_bytes"] + generated_bytes + low,
                "known_total_scenario_high_bytes": retained["known_bytes"] + generated_bytes + high,
                "total_scenario_low_bytes": native_total + generated_bytes + low if native_total is not None else None,
                "total_scenario_high_bytes": native_total + generated_bytes + high if native_total is not None else None,
                "unknown_native_objects": retained["unknown_objects"],
                "information_preservation": "Additive storage scenario; originals are retained. Encodings outside the measured set are not assumed.",
                "uncertainty": "Conditional density ranges; unmeasured conversions and semantic construction costs are outside this finite scenario",
                "materialized": False}
    largest = sorted((obj for obj in objects if obj.get("size_bytes") is not None), key=lambda obj: obj["size_bytes"], reverse=True)[:20]
    max_object = largest[0]["size_bytes"] if largest else 0
    return {"measurement_date": _now(), "units": "bytes", "source_scope": source_scope,
            "whole_snapshot_storage_bounded": coverage_complete and not retained["unknown_objects"], "acquired_originals": originals,
            "retained_native_objects": retained, "existing_derivatives": derivatives,
            "interpretation_metadata": interpretation, "unclassified_registered_objects": unclassified,
            "unregistered_private_objects": {"asset_records": sum(not item.get("registered", True) for item in assets),
                                             "included_in_master_candidate": False,
                                             "scope": "Physical inventory only until source/snapshot ownership is reconciled"},
            "archival_package": {**retained, "catalog_bytes": generated_bytes,
                                 "known_bytes_including_catalog": retained["known_bytes"] + generated_bytes,
                                 "note": "Shares retained native objects with the reference-native master; do not add the two totals"},
            "physical_locations": {"known_bytes": sum(item["size_bytes"] for item in location_known),
                                   "unknown_locations": len(locations) - len(location_known),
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
    asset_by_id = {asset["asset_id"]: asset for asset in assets}
    for obj in objects:
        acquired = [asset_by_id[identity] for identity in obj["asset_ids"] if identity in asset_by_id]
        unregistered = [asset["asset_id"] for asset in acquired if not asset.get("registered", True)]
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
        fields = list(_field_records([source]))
        yield {"row": int(source["row"]), "name": source.get("name"),
               "collection_state": source.get("collection_state"), "limitation": source.get("limitation"),
               "assets": len(source.get("assets", [])), "tables": len(source.get("tables", [])),
               "schemas": len(list(_schema_records([source]))), "schema_field_entries": len(fields),
               "distinct_field_names": len({item.get("name") for item in fields if item.get("name")}),
               "issues": len(source.get("issues", [])), "metrics": source.get("metrics", {}),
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
        ("unassigned_production", _unassigned_production_records(source_records)),
    ]
    return [_catalog(repository, catalog, name, records, cancelled) for name, records in definitions]


def _all_paths(index):
    return [shard["path"] for component in index for shard in component["shards"]]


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


def write_metadata_checkpoint(repository, snapshot, source_records, output_directory,
                              run_context, emit=None, cancelled=None):
    repository, output_directory = Path(repository), Path(output_directory)
    _check(cancelled)
    _activity(emit, "Building conditional relationships and publishing the metadata catalog", stage="C", operation="metadata checkpoint")
    relationships = build_relationships(source_records)
    index = _metadata_catalogs(repository, source_records, output_directory, relationships, cancelled)
    issue_records = _unique_issues(source_records)
    index.append(_catalog(repository, output_directory / "catalog", "metadata_issues", issue_records, cancelled))
    manifest_path = output_directory / "METADATA_MANIFEST.json"
    _atomic_json(manifest_path, {"version": VERSION, "snapshot": snapshot, "created_utc": _now(),
                                "input": _safe(run_context), "catalogs": index,
                                "scope": "Acquired inventory, recorded native structure, and conditional relationship map"})
    source_count = len(source_records)
    table_count = sum(len(record.get("tables", [])) for record in source_records)
    schema_count = sum(1 for _ in _schema_records(source_records))
    field_count = sum(1 for _ in _field_records(source_records))
    text = ["# Census metadata checkpoint", "",
            f"Snapshot: {snapshot}. Sources assessed for inventory/native metadata: {source_count}.",
            f"Tables/partitions: {table_count:,}. Schema variants: {schema_count:,}. Schema-field entries: {field_count:,}.", "",
            "This checkpoint fixes the acquired inventory and available native structure. Identifier-family links are conditional; no joint cohort or analytical join is asserted.", "",
            "[Machine-readable component index](METADATA_MANIFEST.json)", "",
            "## Source inventory", "", "| Row | Source | Collection state | Assets | Tables | Fields |", "|---:|---|---|---:|---:|---:|"]
    for source in _source_summaries(source_records):
        text.append(f"| {source['row']} | {_cell(source['name'])} | {_cell(source['collection_state'])} | {source['assets']:,} | {source['tables']:,} | {source['schema_field_entries']:,} |")
    configuration = _safe(run_context.get("probe_configuration", {}))
    text += ["", "## Next measurements", "", "Compute source contributions and recorded storage totals. Measure only eligible local delimited tables within the following finite representation-probe allowance. No collection is reopened.", "", "```json", json.dumps(configuration, indent=2, ensure_ascii=False), "```", "",
             f"Recorded metadata issues: {len(issue_records):,}. Full evidence is retained in the metadata issue catalog.", ""]
    report_path = output_directory / "METADATA_CHECKPOINT.md"
    _atomic_text(report_path, "\n".join(text))
    output_paths = _all_paths(index) + [_relative(repository, manifest_path), _relative(repository, report_path)]
    return {"state": "complete_with_limitations" if issue_records else "complete", "stage": "C",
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
    lines = ["# SubstanceNet census", "", f"Snapshot: **{snapshot}**. Census result: **{state}**.",
             f"Input revision: {_cell(run_context.get('input_revision', run_context.get('git_revision', 'Unknown')), 80)}.",
             f"Run: {_cell(run_context.get('run_id', 'Unknown'))}. Report generated: {_now()}.", "",
             f"Available census records cover **{len(records)}/{selected_total} selected sources**, **{assets:,} asset records**, **{tables:,} native table/partition records**, and **{field_count:,} source-qualified field records**.",
             "Asset records include provenance and multiple representations. Field slots are not a count of distinct scientific concepts, and table row counts are not summed into a global unique-observation count.", "",
             "Collection dispositions: " + "; ".join(f"{key}: {value}" for key, value in sorted(tally.items())) + ".", "",
             "[Catalog and evidence manifest](MANIFEST.json) · [Progress](PROGRESS.md) · [Metadata checkpoint](METADATA_CHECKPOINT.md)", "",
             ("**Incomplete source coverage.** Missing source rows: " + (", ".join(str(row) for row in scope.get("missing_source_rows", [])) or "identities not supplied in the run context") + ". Storage and contribution results below cover only the supplied source records; no complete-snapshot total is asserted." if not scope.get("coverage_complete", True) else "All selected source rows are represented. Evidence limitations remain explicit."), "",
             "## Storage", "", "| Quantity | Known subtotal and unresolved contribution |", "|---|---|"]
    for title, key in (("Distinct acquired originals", "acquired_originals"), ("Registered retained objects", "retained_native_objects"), ("Existing derived objects", "existing_derivatives"), ("Interpretation/provenance objects", "interpretation_metadata"), ("Registered objects with unresolved role", "unclassified_registered_objects")):
        lines.append("| " + title + " | " + _size_display(storage[key]) + " |")
    physical = storage["physical_locations"]
    lines += [f"| Cataloged physical locations | {physical['known_bytes']:,} bytes + {physical['unknown_locations']:,} locations without a supported size |", "",
              "The reference-native package reuses the registered objects and their catalog. It retains originals and existing derived representations separately; it is not a claim that their observations have been merged into one analytical master. Its archival package shares those same objects; adding both totals would double-count them. Unregistered private outputs remain physical inventory pending reconciliation. Git objects and decoded working space are not inferred from registered compressed sizes.", "",
              "### Candidate representations", "", "| Candidate | Scope | Size |", "|---|---|---|"]
    native, additive = storage["candidate_representations"]
    native_size = f"{native['known_bytes']:,} known bytes + {native['unknown_objects']:,} unresolved object sizes"
    added_size = f"{additive['additional_scenario_low_bytes']:,}–{additive['additional_scenario_high_bytes']:,} additional conditional bytes across {additive['encoded_assets']} encoded assets"
    lines += ["| Reference-native master | Retain every acquired object with explicit identities and interpretation metadata | " + native_size + " |",
              "| Reference-native master plus measured encodings | Add only the lossless string-column Parquet encodings actually probed; retain originals | " + added_size + " |", "",
              "No complete master was constructed. The optional encoding scenario does not extrapolate one source's compression to other sources. A material unknown remains an explicit unknown rather than an invented finite upper bound.", "",
              "## Contributions by source", "",
              "Standalone sizes include shared objects. Removal bytes count only objects that no other selected source references. Adding or removing a source from a scientific dataset can have further coverage and alignment consequences that require an explicit construction.", "",
              "| Row | Source | Assets | Tables | Schema fields | Known retained bytes | Bytes removed with source | Unknown sizes |", "|---:|---|---:|---:|---:|---:|---:|---:|"]
    for item in contributions:
        lines.append(f"| {item['row']} | {_cell(item['name'],100)} | {item['asset_records']:,} | {item['table_records']:,} | {item['schema_field_entries']:,} | {item['standalone_storage']['known_bytes']:,} | {item['removal_from_full_collection']['known_bytes']:,} | {item['standalone_storage']['unknown_objects']:,} |")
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
              "## Representation measurements", "",
              f"Attempted {allowance.get('samples_attempted',0)} new probes; completed {allowance.get('samples_measured',0)}. Charged input allowance: {allowance.get('input_bytes_used',0):,} bytes. Elapsed probe time: {allowance.get('elapsed_seconds',0):.1f} seconds.", "",
              "| Row | Asset | Sample records | Encoded sample bytes | Full-table scenario |", "|---:|---|---:|---:|---|"]
    for item in measurements:
        if item.get("status") == "measured":
            lines.append(f"| {item.get('row','')} | {_cell(item.get('source_path',item.get('asset_id')),100)} | {item.get('sample_rows',0):,} | {item.get('sample_encoded_bytes',0):,} | {item.get('scenario_low_bytes',0):,}–{item.get('scenario_high_bytes',0):,} bytes; {_cell(item.get('evidence_label'))} |")
    if not measurements:
        lines.append("| — | No eligible completed conversion measurement | — | — | Native recorded sizes remain available |")
    lines += ["", "Convenience samples support the stated scenarios, not statistical confidence intervals. The catalog records row-count provenance, partition assumptions and all measurement exceptions.", "",
              "## Material limitations and decisions", ""]
    priorities = {"error":0,"decision":1,"limitation":2,"warning":3,"info":4}
    ordered = sorted(issues, key=lambda item:(priorities.get(item.get("severity"),3),item.get("row",0),item["issue_id"]))
    for item in ordered[:30]:
        prefix = f"Row {item['row']}: " if item.get("row") is not None else ""
        lines.append("- " + prefix + _cell(item.get("message"),500) + " Next: " + _cell(item.get("next_action", "Review linked evidence"),400))
    if len(issues) > 30:
        lines.append(f"- The machine-readable decision/issue register contains all {len(issues):,} findings. The first 30 are shown here.")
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
    return "\n".join(lines)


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
    measurements, allowance, probe_issues = _representation_probes(records, run_context, emit, cancelled)
    storage, locations = _storage_report(objects, assets, measurements, run_context)
    reference_issues = _validate_references(records)
    additional_issues = storage_issues + baseline_issues + probe_issues + reference_issues + coverage_issues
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
        additional_issues.append(_issue("documentation", f"{unregistered_count} private production objects are outside the registered master-size subtotal",
                                        "Reconcile source ownership, registration and recovery value using the physical inventory before choosing a disposition", ["catalog/assets-*.jsonl", "catalog/locations-*.jsonl"]))
    issues = _unique_issues(records, additional_issues)
    _activity(emit, "Writing source contributions, storage scenarios and proposed dispositions", stage="F", operation="catalog publication")
    catalogs = _metadata_catalogs(repository, records, output_directory, relationships, cancelled)
    for name, entries in (("objects", objects), ("locations", locations), ("contributions", contributions),
                          ("measurements", measurements), ("issues", issues),
                          ("dispositions", _cleanup_records(objects, assets))):
        catalogs.append(_catalog(repository, output_directory / "catalog", name, entries, cancelled))
    outputs = _all_paths(catalogs)
    catalog_bytes = sum(shard["bytes"] for item in catalogs for shard in item["shards"])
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
    errors = [item for item in issues if item.get("kind") in {"execution", "publication"} and item.get("severity") == "error"]
    limited = bool(issues or any(source.get("limitation") for source in records))
    state = "failed" if errors else "complete_with_limitations" if limited else "complete"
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
    substantive_errors = [item for item in errors if item.get("code") != "incomplete_source_coverage"]
    assessed_rows = rows if not substantive_errors and not unexpected_rows else []
    manifest = {"version": VERSION, "snapshot": snapshot, "run_id": run_context.get("run_id"),
                "generated_utc": _now(), "state": state, "input": _safe(run_context),
                "counts": counts, "coverage_complete": coverage_complete, "source_scope": scope,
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
    message = "Census catalogs are written; execution inconsistencies remain unresolved" if errors else "Census catalogs and source assessments are complete; final publication is required"
    _activity(emit, message, stage="F", operation="final report", sources_cataloged=len(records), issues=len(issues))
    return {"state": state, "coverage_complete": coverage_complete, "assessed_source_rows": assessed_rows,
            "missing_source_rows": missing_rows, "issues": issues, "output_paths": sorted(set(outputs)), "counts": counts,
            "stats": counts, "stage_results": stage_results, "contributions": contributions,
            "storage": storage, "measurement_allowance": allowance}
