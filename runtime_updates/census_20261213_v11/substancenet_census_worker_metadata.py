"""Metadata-first census of retained SubstanceNet products.

An artifact is accounted for by an evidenced descriptor, a targeted format
inspection, or an explicit unresolved metadata finding.  Payload-wide structural
validation and value statistics are deliberately not prerequisites for a census.
Catalog mutations use ordinary Python containers; durable cache writes occur once
per completed artifact, never per observed record or field value.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from contextlib import contextmanager
from datetime import datetime, timezone
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sqlite3
import sys
import time
import zipfile
import xml.etree.ElementTree as ET

EVIDENCE_VERSION = "census-metadata-1"
_METADATA_FORMATS = {"json", "json.gz"}
_TEXT_FORMATS = {"csv", "tsv", "txt", "dat", "asc", "csv.gz", "tsv.gz", "txt.gz", "csv.bz2", "tsv.bz2", "csv.xz"}
_ARCHIVES = {"zip", "tar", "tar.gz", "tar.bz2", "tar.xz"}
_TIME_KEYS = ("coverage_start", "coverage_end", "period_start", "period_end", "observation_date", "observation_period", "source_observation_date", "native_time_step", "frequency", "periodicity", "pooled_period", "year", "release", "release_date", "edition", "geography_vintage", "county_vintage", "geo_vintage")
_CONTEXT_KEYS = (*_TIME_KEYS, "native_geography", "geography", "geographic_unit", "grain", "observation_unit", "unit_of_observation", "population", "universe", "denominator", "units", "source_markers", "flag_to_dependent_fields", "nonnumeric_markers", "value_handling", "table_note", "notes", "schema_complete", "complete_schema", "fields_complete", "format", "representation")
_DOC_NAMES = re.compile(r"(?:dictionary|variables|schema|layout|native.reader|reading|manifest|receipt|sidecar|verification|coverage|descriptor)", re.I)


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _digest(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()[:24]


def _plain(value):
    if isinstance(value, Mapping):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (str, bytes, bytearray)) or value is None:
        return value
    if isinstance(value, (list, tuple)) or hasattr(value, "__len__") and hasattr(value, "__getitem__") and not isinstance(value, (int, float, bool)):
        return [_plain(item) for item in value]
    return value


def _context(document):
    """Known metadata wrappers are merged; observations/data arrays are untouched."""
    result = {}
    if not isinstance(document, Mapping):
        return result
    for wrapper in ("source", "original_at_collection", "provenance", "metadata", "coverage", "coverage_summary"):
        nested = document.get(wrapper)
        if isinstance(nested, Mapping):
            result.update(_context(nested))
    result.update({key: _plain(document[key]) for key in _CONTEXT_KEYS if document.get(key) is not None})
    if isinstance(result.get("pooled_period"), list) and len(result["pooled_period"]) == 2:
        result.setdefault("period_start", result["pooled_period"][0])
        result.setdefault("period_end", result["pooled_period"][1])
        result.setdefault("native_time_step", "pooled period")
    return result


def _count(document):
    if not isinstance(document, Mapping):
        return None
    # county_rows describes derived county tables; native_records can refer to
    # the entire upstream source and must not replace that narrower count.
    for key in ("row_count", "num_rows", "records", "rows", "record_count", "feature_count", "county_rows", "native_records", "table_records", "following_records"):
        value = document.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None


def _raw_fields(document):
    if not isinstance(document, Mapping):
        return None
    for key in ("fields", "columns", "field_names", "headers", "header", "fieldnames", "column_names", "variables", "schema", "layout", "variable_dictionary", "data_dictionary"):
        value = document.get(key)
        if isinstance(value, (list, tuple, Mapping)) and value:
            return value
    return None


def _schema_nodes(document, label=""):
    """Walk descriptor containers, never records/features/rows or field values."""
    if not isinstance(document, Mapping):
        return
    raw = _raw_fields(document)
    if raw is not None:
        yield label, document, raw
    for key, value in document.items():
        if key in {"fields", "columns", "field_names", "headers", "header", "fieldnames", "column_names", "variables", "schema", "layout", "variable_dictionary", "data_dictionary", "records", "data", "rows", "features", "sample", "samples", "attempts", "files", "external_originals", "external_derived", "parts", "outputs", "inputs", "terms_file"}:
            continue
        if key in {"tables", "profiles", "partitions", "sequences", "products", "members"} and isinstance(value, Mapping):
            for name, child in value.items():
                if isinstance(child, Mapping):
                    yield from _schema_nodes(child, f"{label}/{name}".strip("/"))
        elif key in {"tables", "profiles", "partitions", "products"} and isinstance(value, list):
            for index, child in enumerate(value):
                if isinstance(child, Mapping):
                    yield from _schema_nodes(child, str(child.get("path") or child.get("name") or index))
        elif isinstance(value, Mapping):
            yield from _schema_nodes(value, f"{label}/{key}".strip("/"))


def _dictionary_fields(document, label):
    if not isinstance(document, Mapping) or not re.search(r"dictionary|variables|schema|layout", label, re.I):
        return None
    output = {}
    for name, definition in document.items():
        if isinstance(definition, Mapping) and any(key in definition for key in ("source_field", "definition", "description", "field_description", "unit", "units", "codes", "categories")):
            native = definition.get("source_field", {})
            output[name] = {**(native if isinstance(native, Mapping) else {}), **definition, "name": name}
    return output or None


class ArtifactCache:
    """A coarse JSON receipt per inspected artifact, with optional v9 reuse."""
    def __init__(self, workspace):
        self.database = sqlite3.connect(str(Path(workspace) / "metadata-artifacts.sqlite"), timeout=60)
        self.database.execute("PRAGMA journal_mode=WAL")
        self.database.execute("CREATE TABLE IF NOT EXISTS results (asset_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, result TEXT NOT NULL)")
        self.legacy = None
        path = Path(workspace) / "artifact-checkpoints.sqlite"
        if path.is_file():
            self.legacy = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=30)
        self.pending = 0

    def get(self, identifier, fingerprint):
        row = self.database.execute("SELECT result FROM results WHERE asset_id=? AND fingerprint=?", (identifier, fingerprint)).fetchone()
        return json.loads(row[0]) if row else None

    def previous(self, identifier, fingerprint):
        if self.legacy is None:
            return None
        try:
            row = self.legacy.execute("SELECT result FROM profiles WHERE asset_id=? AND fingerprint=?", (identifier, fingerprint)).fetchone()
        except sqlite3.OperationalError:
            return None
        if not row:
            return None
        result = json.loads(row[0])
        # Completed profiles and valid profiles within an unfinished archive are
        # evidence. A historical success flag does not suppress current gaps.
        return result if result.get("profiles") else None

    def put(self, identifier, fingerprint, result):
        self.database.execute("INSERT OR REPLACE INTO results VALUES (?,?,?)", (identifier, fingerprint, _json(result)))
        self.pending += 1
        if self.pending >= 25:
            self.database.commit()
            self.pending = 0

    def close(self):
        self.database.commit()
        self.database.close()
        if self.legacy is not None:
            self.legacy.close()


def migrate_profile_evidence(record, emit=None):
    old = record.get("evidence_completion", {})
    names = ("assets_required", "assets_complete", "assets_pending", "products_required", "products_complete", "products_pending")
    valid = (old.get("version") == "native-evidence-2" and old.get("complete") is True
             and all(isinstance(old.get(key), int) and not isinstance(old.get(key), bool) and old[key] >= 0 for key in names)
             and not old.get("pending") and not old.get("metadata_pending")
             and old["assets_pending"] == old["products_pending"] == 0
             and old["assets_required"] == old["assets_complete"] and old["products_required"] == old["products_complete"]
             and not any(issue.get("kind") == "execution" and issue.get("severity", "error") in {"error", "fatal"} for issue in record.get("issues", [])))
    if not valid:
        raise ValueError("Only a completed, validated native-evidence-2 receipt can be migrated without profiling")
    result = dict(record)
    result["evidence_completion"] = {**dict(old), "version": EVIDENCE_VERSION,
        "definition": "All acquired products have evidenced census descriptions or explicit metadata dispositions; retained complete native evidence reused.",
        "method": "Reused completed v9 evidence", "migrated_from": "native-evidence-2"}
    result["census_summary"] = {"method": "Reused completed v9 source evidence; no payload reread", "version": EVIDENCE_VERSION,
                                "previous_profiled_utc": record.get("profiled_utc"), "payload_probes": 0}
    if emit:
        emit("Reusing completed source schemas, counts and coverage; no payload reread", operation="metadata checkpoint reuse")
    return result


def _type(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    return "array" if isinstance(value, list) else "object"


def _probe_json(path, asset, options, readers, budget, cancelled, name=None):
    """A declared sample establishes inferred types, not exhaustive JSON schema."""
    label = str(name or asset["path"])
    maximum_rows = max(1, int(options.get("sample_rows", 1000)))
    maximum_bytes = max(1, int(options.get("sample_bytes", 2 * 1024 ** 2)))
    names, observed, count = {}, defaultdict(set), 0
    complete = False
    with readers.open_binary(path, label) as binary:
        counter = readers.CountingReader(binary, budget, cancelled, options.get("emit"), label)
        text = io.TextIOWrapper(io.BufferedReader(counter), encoding="utf-8-sig")
        lines = asset["format"].startswith(("jsonl", "ndjson"))
        iterator = (("records", json.loads(line)) for line in text if line.strip()) if lines else readers._json_records(text, cancelled)
        for container, value in iterator:
            readers.check(cancelled)
            count += 1
            if isinstance(value, dict):
                record = value.get("properties", value.get("attributes", value)) if asset["format"].startswith("geojson") or container == "features" else value
            elif isinstance(value, list):
                record = {f"position_{index + 1}": item for index, item in enumerate(value)}
            else:
                record = {"$value": value}
            if not isinstance(record, dict):
                record = {"$value": record}
            for key, item in record.items():
                names.setdefault(str(key), len(names))
                observed[str(key)].add(_type(item))
            if count >= maximum_rows or counter.bytes_read >= maximum_bytes:
                break
        else:
            complete = True
    fields = [{"name": key, "position": index, "data_type": " | ".join(sorted(observed[key])), "type_evidence": "Observed" if complete else "Inferred from targeted sample", "description": None, "unit": None,
               "special_values": {}, "role": "unspecified", "evidence": [label]} for key, index in names.items()]
    return {"profiles": [{"label": label, "fields": fields, "row_count": count if complete else None,
                           "schema_complete": complete, "evidence_class": "Measured" if complete else "Inferred",
                           "schema_completion_method": "complete small JSON object" if complete else "field and type sample; unseen variants remain possible",
                           "sampling": {"rows": count, "complete_object": complete, "complete_record_count": complete,
                                        "sample_row_limit": maximum_rows, "sample_byte_target": maximum_bytes, "scope": "targeted metadata inference"}}],
            "bytes_read": counter.bytes_read, "schema_complete": complete, "metadata_assessed": True}


def _schema_input(raw):
    """Keep field declarations stable across artifact-specific provenance."""
    omitted = {"evidence", "field_id", "schema_ids", "sample"}
    def definition(value):
        return {key: item for key, item in value.items() if key not in omitted} if isinstance(value, Mapping) else value
    if isinstance(raw, Mapping):
        return {key: definition(value) for key, value in raw.items()}
    if isinstance(raw, (list, tuple)):
        return [definition(value) for value in raw]
    return raw


def _compact_sampling(value):
    """Retain inspection scope, not a field-statistics copy for every partition."""
    if not isinstance(value, Mapping):
        return value
    result = {key: item for key, item in value.items() if key != "fields"}
    if "fields" in value:
        result["field_statistics_retained"] = False
        result["field_statistics_note"] = "Scoped type patterns are represented once in the shared schema; per-partition value distributions are outside this census."
    return result


def _probe_csv(path, asset, options, readers, budget, cancelled, name=None):
    """Read each native header; sample types once per product/edition/layout.

    Reused types remain inferred from the named sample object. No other
    partition inherits its row count, missingness or distribution statistics.
    """
    label = str(name or asset["path"])
    fmt = str(asset["format"]).lower()
    maximum_rows = max(1, int(options.get("sample_rows", 1000)))
    sample_target = max(8192, int(options.get("sample_bytes", 2 * 1024 ** 2)))
    sample_cache = options.setdefault("type_samples_by_layout", {})
    with readers._CSV_LOCK:
        limit = sys.maxsize
        while True:
            try:
                csv.field_size_limit(limit)
                break
            except OverflowError:
                limit //= 10
    with readers.open_binary(path, label) as binary:
        counter = readers.CountingReader(binary, budget, cancelled, options.get("emit"), label)
        text = io.TextIOWrapper(io.BufferedReader(counter, buffer_size=8192), encoding="utf-8-sig", errors="surrogateescape", newline="")
        delimiter = "\t" if fmt.startswith("tsv") else ","
        if fmt.startswith(("txt", "dat", "asc")):
            first = text.readline()
            if not first:
                raise ValueError("Native text object is empty")
            try:
                delimiter = csv.Sniffer().sniff(first, delimiters=",\t|;").delimiter
            except csv.Error as error:
                raise readers.ReaderUnavailable("Text requires its retained fixed-width/native layout; no delimited header was established") from error
            from itertools import chain
            source = chain([first], text)
        else:
            source = text
        reader = csv.reader(source, delimiter=delimiter, strict=True)
        notes = []
        header = None
        for values in reader:
            readers.check(cancelled)
            if not values:
                continue
            if len(values) == 1 and values[0].lstrip().startswith(("#", "Notes", "---")):
                notes.append({"line": reader.line_num, "text": values[0]})
                continue
            header = values
            break
        if header is None:
            raise ValueError("No native header was established")
        undecodable = any(any(0xDC80 <= ord(character) <= 0xDCFF for character in value) for value in header)
        if undecodable:
            header = [value.encode("utf-8", "surrogateescape").decode("latin-1") for value in header]
        context = _context(asset.get("metadata", {}))
        key = _digest([asset.get("product_id"), asset.get("edition"), context, fmt, delimiter, header])
        sample = sample_cache.get(key)
        rows, complete = [], False
        reused = sample is not None
        if sample is None:
            wonder = "wonder" in str(asset.get("metadata", {}).get("source_name", "")).lower() or bool(re.match(r"D\d+-", PurePosixPath(label).name))
            for values in reader:
                readers.check(cancelled)
                if not values:
                    continue
                if wonder and len(values) == 1 and values[0].strip().startswith(("---", "Notes:", "Query Parameters:", "Suggested Citation")):
                    notes.append({"line": reader.line_num, "text": values[0]})
                    complete = True
                    break
                if len(values) != len(header):
                    raise ValueError(f"Native delimited row {reader.line_num} has {len(values)} fields; header has {len(header)}")
                rows.append(values)
                if len(rows) >= maximum_rows or counter.bytes_read >= sample_target:
                    # A boundary is a sample, never a claimed exact table count.
                    break
            else:
                complete = True
            fields = readers.fields_from_names(header, label)
            patterns = [item.get("observed_text_pattern") for item in readers._samples(fields, rows)]
            sample = {"artifact": label, "rows": len(rows), "patterns": patterns, "decoded_bytes_read": counter.bytes_read,
                      "complete_object": complete, "sample_row_limit": maximum_rows, "sample_byte_target": sample_target}
            sample_cache[key] = sample
        fields = readers.fields_from_names(header, label)
        for field, pattern in zip(fields, sample["patterns"]):
            field.update(storage_type="text", logical_type=None,
                         logical_type_evidence="Unresolved; text transport and observed spellings do not establish a declared logical type",
                         type_evidence="Native delimited text; observed pattern inferred from a compatible product/edition/layout sample",
                         observed_text_pattern=pattern)
        values = {"fields": fields, "schema_complete": True, "schema_completion_method": "complete positional header of this object",
                  "row_count": len(rows) if complete and not reused else None, "evidence_class": "Measured", "bytes_read": counter.bytes_read,
                  "sampling": {"scope": "this artifact's native header; type sample shared only within matching product/edition/layout",
                               "rows": len(rows), "complete_object": complete and not reused, "complete_record_count": complete and not reused,
                               "complete_field_statistics": False, "field_statistics_retained": False, "delimiter": delimiter,
                               "encoding": "latin-1 header fallback; publisher encoding unverified" if undecodable else "utf-8-sig",
                               "non_tabular_notes": notes,
                               "type_inference": {key: value for key, value in sample.items() if key != "patterns"},
                               "type_sample_reused": reused}}
        return {"profiles": [values], "bytes_read": counter.bytes_read, "schema_complete": True, "metadata_assessed": True}


def _probe_xlsx(path, asset, options, readers, budget, cancelled):
    # openpyxl's read-only iterator reads initial rows only. Dimension metadata
    # remains a recorded worksheet range, not an asserted nonempty row count.
    try:
        import openpyxl
    except ImportError as error:
        raise readers.ReaderUnavailable("A retained workbook schema or openpyxl is needed for worksheet headers") from error
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=False)
    output = []
    try:
        for sheet in workbook.worksheets:
            readers.check(cancelled)
            iterator = sheet.iter_rows(values_only=True)
            header = next((row for row in iterator if any(item is not None for item in row)), ())
            fields = [{"name": str(item) if item is not None else f"column_{index + 1}", "position": index,
                       "data_type": "workbook cell", "type_evidence": "Header inspection", "description": None, "unit": None,
                       "role": "unspecified", "special_values": {}, "evidence": [asset["path"] + "#" + sheet.title]} for index, item in enumerate(header)]
            output.append({"label": sheet.title, "fields": fields, "row_count": None, "schema_complete": False,
                           "evidence_class": "Inferred", "schema_completion_method": "worksheet first nonempty row; layout interpretation remains explicit",
                           "native_structure": {"worksheet_dimension": sheet.calculate_dimension(), "dimension_row_bound": sheet.max_row,
                                                "dimension_scope": "Workbook dimension metadata; not a measured data-row count"},
                           "sampling": {"scope": "worksheet header only", "rows": 0, "complete_record_count": False}})
    finally:
        workbook.close()
    return {"profiles": output, "bytes_read": 0, "schema_complete": False, "metadata_assessed": True,
            "io_accounting": "ZIP metadata/header accesses; no decoded payload total measured"}


def _probe(path, asset, options, inventory, readers, budget, cancelled, name=None):
    fmt = asset["format"]
    if fmt in _TEXT_FORMATS:
        return _probe_csv(path, asset, options, readers, budget, cancelled, name)
    if fmt.startswith(("jsonl", "ndjson")) or fmt in {"json", "json.gz", "geojson", "geojson.gz"}:
        return _probe_json(path, asset, options, readers, budget, cancelled, name)
    if fmt == "parquet":
        profile = inventory._parquet_profile(Path(path), asset, options, budget)
        return {"profiles": [profile], "bytes_read": profile.get("bytes_read", 0), "schema_complete": True, "metadata_assessed": True}
    if fmt in {"dbf", "dbf.gz", "shp"}:
        function = readers.shapefile_profile if fmt == "shp" else readers.dbf_profile
        profile = function(path, asset, options, budget, cancelled, name)
        return {"profiles": [profile], "bytes_read": profile.get("bytes_read", 0), "schema_complete": True, "metadata_assessed": True}
    if fmt in {"sqlite", "sqlite3", "db", "gpkg"}:
        return {**readers.sqlite_profiles(path, asset, options, budget, cancelled), "metadata_assessed": True}
    if fmt in {"xlsx", "xlsm"}:
        return _probe_xlsx(path, asset, options, readers, budget, cancelled)
    if fmt == "xls":
        profiles, size = readers.xls_profiles(path, asset, {**options, "storage": None}, budget, cancelled)
        return {"profiles": profiles, "bytes_read": size, "schema_complete": True, "metadata_assessed": True}
    if fmt == "zip":
        profiles, members, bytes_read = [], [], 0
        with zipfile.ZipFile(path) as archive:
            for member in archive.infolist():
                readers.check(cancelled)
                if member.is_dir():
                    continue
                member_format = inventory._format(member.filename)
                documentary = readers.documentary_name(member.filename) or member_format in readers._DOCUMENT_FORMATS or PurePosixPath(member.filename).name in options.get("documentary_response_names", ())
                members.append({"member": member.filename, "uncompressed_bytes": member.file_size, "compressed_bytes": member.compress_size,
                                "disposition": "retained documentation/implementation" if documentary else "data or native companion"})
                if documentary:
                    continue
                if member_format not in _TEXT_FORMATS | {"json", "geojson", "jsonl", "ndjson", "dbf", "shp"}:
                    raise readers.ReaderUnavailable(f"Archive member {member.filename} needs its retained metadata/layout; no full-file conversion is required")
                with archive.open(member) as stream:
                    child_asset = {**asset, "format": member_format, "path": asset["path"] + "#" + member.filename}
                    value = _probe(stream, child_asset, options, inventory, readers, budget, cancelled, member.filename)
                bytes_read += value.get("bytes_read", 0)
                for profile in value.get("profiles", []):
                    profiles.append({**profile, "archive_member": member.filename, "member_uncompressed_size_bytes": member.file_size,
                                     "label": member.filename + ("#" + profile["label"] if profile.get("label") not in {None, child_asset["path"], member.filename} else "")})
        return {"profiles": profiles, "bytes_read": bytes_read, "metadata_assessed": True,
                "schema_complete": all(item.get("schema_complete") for item in profiles),
                "archive": {"directory_complete": True, "members": members, "member_count": len(members), "method": "ZIP central directory and targeted member headers"}}
    if fmt in _ARCHIVES:
        raise readers.ReaderUnavailable("Sequential compressed archive requires its retained member/schema descriptor; an unrequested full archive scan was not started")
    raise readers.ReaderUnavailable(f"Metadata for format {fmt} requires a retained descriptor or targeted reader")


def profile_source(repository, snapshot, record, workspace, options, emit, cancelled):
    from substancenet_census_storage import DiskMapping, read_source_receipt
    import substancenet_census_inventory as inventory
    import substancenet_census_readers as readers

    # Keep unchanged nested catalog evidence lazy. ACS candidate-location lists
    # can contain thousands of alternatives per asset and are not schema input.
    def working_copy(value):
        if not isinstance(value, DiskMapping):
            return _plain(value)
        copied = dict(value.items())
        if isinstance(copied.get("metadata"), DiskMapping):
            copied["metadata"] = dict(copied["metadata"].items())
        if "described_schema_ids" in copied:
            copied["described_schema_ids"] = list(copied["described_schema_ids"])
        return copied

    repository, workspace = Path(repository), Path(workspace)
    workspace.mkdir(parents=True, exist_ok=True)
    options = {**(options or {}), "storage": None, "emit": emit}
    budget = options.get("probe_budget")
    row = int(record["row"])
    excluded = {"assets", "tables", "schemas", "fields", "issues", "evidence_completion", "census_summary"}
    result = {key: _plain(record[key]) for key in record if key not in excluded and key != "products"}
    result["products"] = [working_copy(value) for value in record.get("products", [])]
    assets = [working_copy(value) for value in record.get("assets", [])]
    result["assets"] = assets
    result["artifact_disposition_version"] = inventory.ARTIFACT_DISPOSITION_VERSION
    issues = [_plain(value) for value in record.get("inventory_issues", record.get("issues", []))]
    result["inventory_issues"] = list(issues)
    by_path, by_name, by_digest = {}, defaultdict(list), defaultdict(list)
    for asset in assets:
        inventory._check(cancelled)
        inventory._refine_asset_disposition(asset)
        by_path[asset["path"]] = asset
        by_name[PurePosixPath(asset["path"]).name].append(asset)
        if isinstance(asset.get("sha256"), str):
            by_digest[asset["sha256"]].append(asset)
    tables, schemas, field_definitions, schema_input_cache = {}, {}, {}, {}
    schema_evidence_references = defaultdict(set)
    documented_fields, directory_contexts, dictionary_schemas = defaultdict(list), {}, []
    assigned, pending, completed = defaultdict(set), {}, set()
    metadata_bytes = payload_bytes = reused_profiles = payload_probes = metadata_documents = 0
    temporal = {}
    source_grains = set()
    documentary_response_names = set()
    last_emit = 0.0
    acs_2016_templates = {}
    acs_2016_schemas = {}
    acs_sequence_assets = defaultdict(list)
    for asset in assets:
        match = re.search(r"(?:^|/)(\d{4})/([em])\.csv(?:\.gz)?$", asset["path"], re.I)
        if match:
            years = re.findall(r"(?:19|20)\d{2}", asset["path"][:match.start()])
            if years:
                acs_sequence_assets[(years[-1], match[1], match[2].lower())].append(asset)

    def activity(message, artifact=None, operation="metadata profile", done=None):
        nonlocal last_emit
        now = time.monotonic()
        if now - last_emit >= 2 or done is not None:
            inventory._emit(emit, f"Row {row}: {message}", artifact=artifact, operation=operation,
                            done=len(completed) if done is None else done, total=len(assets), unit="assets")
            last_emit = now

    def evidence(asset):
        return asset.get("evidence_reference") or str(PurePosixPath("snapshots") / snapshot / f"row_{row:02d}" / asset["path"])

    def add_facts(context, reference):
        for key in _TIME_KEYS:
            value = context.get(key)
            if value is None:
                continue
            identifier = (key, _json(value))
            if identifier not in temporal:
                temporal[identifier] = {"kind": key, "value": value, "evidence_class": "Recorded", "evidence": [reference], "supporting_descriptors": 0}
            temporal[identifier]["supporting_descriptors"] += 1
        for key in ("native_geography", "geographic_unit", "grain", "observation_unit", "unit_of_observation"):
            if context.get(key) is not None:
                source_grains.add(str(context[key]))

    def target_for(name, descriptor):
        if not isinstance(name, str) or not name:
            return None
        normalized = name.replace("\\", "/")
        prefix = f"snapshots/{snapshot}/row_{row:02d}/"
        if normalized.startswith(prefix):
            normalized = normalized[len(prefix):]
        if normalized in by_path:
            return by_path[normalized]
        relative = str(PurePosixPath(descriptor["path"]).parent / normalized)
        if relative in by_path:
            return by_path[relative]
        choices = by_name.get(PurePosixPath(normalized).name, [])
        return choices[0] if len(choices) == 1 else None

    def targets(document, descriptor, label=""):
        selected = {}
        if not isinstance(document, Mapping):
            return []
        for key in ("source_file", "original_file_name", "file_name", "filename", "path", "table_path", "source", "name"):
            target = target_for(document.get(key), descriptor)
            if target is not None:
                selected[target["asset_id"]] = target
        target = target_for(label, descriptor)
        if target is not None:
            selected[target["asset_id"]] = target
        stripped = re.sub(r"\.(?:sidecar|receipt)\.json(?:\.gz)?$", "", descriptor["path"])
        if stripped != descriptor["path"] and stripped in by_path:
            target = by_path[stripped]
            selected[target["asset_id"]] = target
        for key in ("source_sha256", "input_sha256", "sha256"):
            value = document.get(key)
            if isinstance(value, str):
                choices = [item for item in by_digest.get(value, []) if item.get("role") not in {"metadata", "documentation"}]
                if len(choices) == 1:
                    selected[choices[0]["asset_id"]] = choices[0]
        return list(selected.values())

    def context_for(asset, extra=None):
        value = {}
        # Only slash-terminated ancestors can match. Preserve shallow-to-deep
        # precedence without sorting/scanning all partition descriptors per table.
        path = asset["path"]
        for index, character in enumerate(path):
            if character == "/":
                context = directory_contexts.get(path[:index + 1])
                if context is not None:
                    value.update(context)
        value.update(_context(asset.get("metadata", {})))
        if extra:
            value.update(_context(extra))
        return value

    def documentation_scope(reference):
        local = re.split(r"(?:^|/)row_\d+/", str(reference))[-1]
        years = re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", local)
        return years[-1] if years else None

    def register_schema(raw, reference, method="Recorded", default_type=None, labels=None):
        # Deduplicate the raw declaration BEFORE field enrichment and cataloging.
        scope = documentation_scope(reference)
        key = _digest([_schema_input(raw), default_type, labels, scope, method])
        previous = schema_input_cache.get(key)
        if previous is not None:
            schema = schemas[previous]
            if reference not in schema_evidence_references[previous]:
                schema["evidence"].append(reference)
                schema_evidence_references[previous].add(reference)
            return schema
        fields = inventory._normalise_fields(raw, [reference])
        if labels and len(labels) == len(fields):
            for field, label in zip(fields, labels):
                if label is not None and not field.get("description"):
                    field["description"] = str(label)
        for field in fields:
            if default_type and not field.get("data_type"):
                field["data_type"] = default_type
                field["storage_type"] = default_type
                field["logical_type"] = None
                field["logical_type_evidence"] = "Unresolved; recorded transport strings do not establish a logical field type"
                field["type_evidence"] = "Recorded representation declaration"
            elif default_type:
                field.setdefault("storage_type", default_type)
            candidates = [item for item in documented_fields.get(field["name"], [])
                          if not scope or not item.get("_documentation_scope") or item["_documentation_scope"] == scope]
            for attribute in ("description", "unit", "data_type", "special_values", "role"):
                if not field.get(attribute) or field.get(attribute) == "unspecified":
                    choices = {_json(item.get(attribute)): item.get(attribute) for item in candidates if item.get(attribute) not in (None, "", "unspecified")}
                    if len(choices) == 1:
                        field[attribute] = next(iter(choices.values()))
            if field.get("logical_type") is None:
                logical_choices = {_json(item.get("logical_type") or item.get("logical_data_type") or item.get("semantic_type") or item.get("data_type")):
                    item.get("logical_type") or item.get("logical_data_type") or item.get("semantic_type") or item.get("data_type")
                    for item in candidates if item.get("logical_type") or item.get("logical_data_type") or item.get("semantic_type") or item.get("data_type")}
                if len(logical_choices) == 1:
                    field["logical_type"] = next(iter(logical_choices.values()))
                    field["logical_type_evidence"] = "Recorded retained field dictionary"
                elif "logical_type" not in field:
                    explicit_logical = field.get("logical_data_type") or field.get("semantic_type")
                    native_declared = field.get("data_type")
                    generic = {"native text", "text", "native JSON", "workbook cell", "native shapefile record", "native XML element or attribute"}
                    if explicit_logical or native_declared and native_declared not in generic and not default_type:
                        field["logical_type"] = explicit_logical or native_declared
                        field["logical_type_evidence"] = method + " field type declaration" if method != "Inferred" else "Inferred from targeted sample"
                    else:
                        field["logical_type"] = None
                        field["logical_type_evidence"] = "Unknown logical type; native representation retained"
            field.setdefault("type_evidence", method if field.get("data_type") else "Unknown logical type; native representation retained")
        schema = inventory._schema(row, fields, [reference], method)
        previous = schemas.get(schema["schema_id"])
        if previous is not None:
            if reference not in schema_evidence_references[previous["schema_id"]]:
                previous["evidence"].append(reference)
                schema_evidence_references[previous["schema_id"]].add(reference)
            schema = previous
        else:
            schemas[schema["schema_id"]] = schema
            schema_evidence_references[schema["schema_id"]].update(schema["evidence"])
            for field in schema["fields"]:
                entry = field_definitions.setdefault(field["field_id"], {**field, "source_row": row, "schema_ids": []})
                if schema["schema_id"] not in entry["schema_ids"]:
                    entry["schema_ids"].append(schema["schema_id"])
        schema_input_cache[key] = schema["schema_id"]
        return schema

    inferred_keys_by_schema = {}

    def register_table(asset, schema, document, reference, label=None, count=None, method="Recorded", complete=True, **extra):
        context = context_for(asset, document)
        actual_count = _count(document) if count is None else count
        if actual_count is None:
            actual_count = _count(asset.get("metadata", {}))
        inferred_keys = None
        if not any(context.get(key) for key in ("keys", "primary_key", "key_fields")):
            schema_id = schema["schema_id"]
            if schema_id not in inferred_keys_by_schema:
                inferred_keys_by_schema[schema_id] = inventory._candidate_keys(schema["fields"])
            inferred_keys = inferred_keys_by_schema[schema_id]
        value = inventory._table(row, asset, schema, label or asset["path"], actual_count,
                                 method, context, [reference], inferred_keys=inferred_keys)
        value["coverage"].update({key: context[key] for key in _TIME_KEYS if key in context})
        value.update(profile_method="Retained metadata" if method == "Recorded" else "Targeted metadata inspection",
                     schema_complete=bool(complete), schema_evidence=method, evidence_version=EVIDENCE_VERSION,
                     census_metadata_assessed=True)
        value.update(extra)
        old = tables.get(value["table_id"])
        if old is not None:
            if old["schema_id"] != value["schema_id"]:
                value["table_id"] += "-" + _digest(value["schema_id"])
            else:
                old["coverage"].update(value["coverage"])
                old["evidence"] = list(dict.fromkeys(old["evidence"] + value["evidence"]))
                if value["row_count"] is not None:
                    old.update(row_count=value["row_count"], row_count_evidence=method)
                assigned[asset["asset_id"]].add(old["table_id"])
                return old
        tables[value["table_id"]] = value
        assigned[asset["asset_id"]].add(value["table_id"])
        add_facts(context, reference)
        return value

    def failure(asset, error, kind="execution"):
        readers.check(cancelled)
        reason = f"{asset['path']}: {type(error).__name__}: {error}"
        pending[asset["asset_id"]] = {"asset_id": asset["asset_id"], "path": asset["path"], "kind": kind, "reason": reason,
            "next_action": "Resolve this retained descriptor/header or add a targeted metadata reader. Reuse existing data; do not restart collection or full-record validation."}
        issues.append(inventory._issue(row, kind, reason, [evidence(asset)], pending[asset["asset_id"]]["next_action"], "error" if kind == "execution" else "pending"))

    def read_document(asset):
        nonlocal metadata_bytes, metadata_documents
        inventory._check(cancelled)
        path = Path(asset["local_path"])
        with readers.open_binary(path, asset["path"]) as binary:
            counter = readers.CountingReader(binary, budget, cancelled, emit, asset["path"])
            document = json.load(io.TextIOWrapper(io.BufferedReader(counter), encoding="utf-8-sig"))
        metadata_bytes += counter.bytes_read
        metadata_documents += 1
        if not isinstance(document, (dict, list)):
            raise ValueError("Metadata document is not an object or descriptor list")
        return document

    def default_type(document):
        description = str(document.get("format", "")) + " " + str(document.get("representation", ""))
        return "string" if re.search(r"string (?:record )?arrays|ordered string|string.column", description, re.I) else None

    if row == 47:
        import substancenet_census_worker_acs_archives as acs_archives
    acs_archive_documents, acs_archive_receipts = {}, {}
    acs_geography_layout = None
    acs_native_sequence_links = {}

    def apply_document(descriptor, document):
        nonlocal acs_geography_layout
        if row == 47 and isinstance(document, Mapping):
            path = descriptor["path"]
            if path in acs_archives.DESCRIPTORS:
                acs_archive_documents[path] = (document, evidence(descriptor))
                if path == acs_archives.CATALOG:
                    return  # Bind the complete native member inventory below.
            elif path == acs_archives.DICTIONARY:
                layout = document.get("templates/2016_SFGeoFileTemplate.xls")
                if isinstance(layout, Mapping):
                    acs_geography_layout = (layout, evidence(descriptor))
            elif match := acs_archives.RECEIPT.fullmatch(path):
                acs_archive_receipts[match[1]] = ({key: document[key] for key in ("table_id", "member", "member_zip_crc32", "source_member_rows", "provenance") if key in document}, evidence(descriptor))
        reference = evidence(descriptor)
        if not isinstance(document, Mapping):
            return
        context = _context(document)
        add_facts(context, reference)
        if PurePosixPath(descriptor["path"]).name in {"reading.json", "reader.json", "description.json"}:
            directory_contexts[str(PurePosixPath(descriptor["path"]).parent) + "/"] = context
        terms = document.get("terms_file", [])
        if isinstance(terms, list):
            documentary_response_names.update(PurePosixPath(item.get("path", "")).name for item in terms if isinstance(item, Mapping))
        matching_targets = targets(document, descriptor)
        for target in matching_targets:
            target.setdefault("metadata", {}).update(context)
            count = _count(document)
            if count is not None:
                target["metadata"].setdefault("row_count", count)
            if isinstance(document.get("original_response"), Mapping):
                target["metadata"]["original_response"] = {key: document["original_response"][key] for key in ("member", "sha256", "bytes") if key in document["original_response"]}
        dictionary = _dictionary_fields(document, descriptor["path"])
        if dictionary:
            schema = register_schema(dictionary, reference)
            dictionary_schemas.append((descriptor, schema))
            descriptor.setdefault("described_schema_ids", []).append(schema["schema_id"])
        root_schema = None
        for label, node, raw in _schema_nodes(document):
            schema = register_schema(raw, reference, default_type=default_type(document), labels=node.get("labels"))
            if not label:
                root_schema = schema
            selected = targets(node, descriptor, label)
            if not selected and not label:
                selected = matching_targets
            for target in selected:
                if target.get("role") not in {"metadata", "documentation"}:
                    register_table(target, schema, {**context, **node}, reference, label=label or target["path"])
            descriptor.setdefault("described_schema_ids", [])
            if schema["schema_id"] not in descriptor["described_schema_ids"]:
                descriptor["described_schema_ids"].append(schema["schema_id"])
        if root_schema:
            # A complete ordered partition schema is a recorded declaration.
            # JSON need not repeat schema_complete:true when it explicitly
            # describes the representation and enumerates its exact parts.
            for collection in ("parts", "outputs", "partitions"):
                entries = document.get(collection, [])
                if isinstance(entries, Mapping):
                    entries = [{"path": name, **(detail if isinstance(detail, Mapping) else {})} for name, detail in entries.items()]
                if not isinstance(entries, list):
                    continue
                for part in entries:
                    if isinstance(part, str):
                        part = {"path": part}
                    if not isinstance(part, Mapping):
                        continue
                    for target in targets(part, descriptor):
                        register_table(target, root_schema, {**context, **part}, reference, count=_count(part),
                                       logical_table_metadata_id=descriptor["asset_id"], schema_binding="Explicit retained partition declaration")
            # CMS and analogous collectors retain the original identity inside
            # source.original_at_collection with a verified lossless mapping.
            source = document.get("source", {})
            original = source.get("original_at_collection", {}) if isinstance(source, Mapping) else {}
            if isinstance(original, Mapping):
                for target in targets(original, descriptor):
                    register_table(target, root_schema, {**context, **original}, reference, count=_count(document),
                                   schema_binding="Original identity in retained reconstruction descriptor")
        # Target-specific counts/coverage from receipts with no full schema.
        outputs = document.get("outputs", {})
        if isinstance(outputs, Mapping):
            for name, details in outputs.items():
                target = target_for(name, descriptor)
                if target and isinstance(details, Mapping):
                    target.setdefault("metadata", {}).update(context)
                    if _count(details) is not None:
                        target["metadata"]["row_count"] = _count(details)
                    target["metadata"]["descriptor_evidence"] = reference
        if row == 47:
            if descriptor["path"] == "2012-2016/template-dictionary.json.gz":
                acs_2016_templates.update({name: (template, reference) for name, template in document.items()
                                           if isinstance(template, Mapping) and re.fullmatch(r"templates/Seq\d+\.xls", name)})
            members = document.get("members", {})
            if isinstance(members, Mapping):
                for kind in ("e", "m"):
                    target = target_for(kind + ".csv.gz", descriptor)
                    details = members.get(kind)
                    if target and isinstance(details, Mapping):
                        target.setdefault("metadata", {}).update(context)
                        if _count(details) is not None:
                            target["metadata"]["row_count"] = _count(details)
                        target["metadata"]["descriptor_evidence"] = reference
                        template_name = document.get("template_member")
                        if (re.fullmatch(r"2012-2016/[^/]+/\d{4}/receipt\.json", descriptor["path"])
                                and template_name in acs_2016_templates and details.get("sha256")
                                and details["sha256"] == target.get("sha256")):
                            template, template_reference = acs_2016_templates[template_name]
                            width = details.get("columns")
                            if (type(width) is int and template.get("sha256")
                                    and template["sha256"] == details.get("template_sha256")
                                    and details.get("worksheet") == kind.upper()):
                                trailing = details.get("trailing_unlabeled_blank_columns")
                                key = (template_name, kind, width, trailing if type(trailing) is int else None)
                                if key not in acs_2016_schemas:
                                    for sheet in template.get("sheets", []):
                                        if sheet.get("name") != kind.upper():
                                            continue
                                        rows = sheet.get("rows", [])
                                        active = sheet.get("active_columns")
                                        if not rows or type(active) is not int or not 0 < active <= min(width, len(rows[0])):
                                            break
                                        if width - active != details.get("trailing_unlabeled_blank_columns"):
                                            break
                                        names = rows[0][:active] + [f"__source_column_{i:03}" for i in range(active + 1, width + 1)]
                                        labels = rows[1][:active] if len(rows) > 1 else []
                                        fields = [{"name": name, "storage_type": "text", "description": labels[i] if i < len(labels) else None}
                                                  for i, name in enumerate(names)]
                                        acs_2016_schemas[key] = register_schema(fields, template_reference, default_type="text")
                                        break
                                if key in acs_2016_schemas:
                                    original = document.get("inputs", {}).get(acs_archives.SEQUENCE, {})
                                    member = details.get("source_member")
                                    if isinstance(member, str) and original.get("sha256"):
                                        acs_native_sequence_links[member] = (
                                            original["sha256"], details.get("source_bytes"), details.get("native_records"),
                                            acs_2016_schemas[key], reference)
                                    count = details.get("county_rows")
                                    register_table(target, acs_2016_schemas[key], context, reference,
                                                   count=count if type(count) is int else None,
                                                   schema_binding="Verified ACS 2016 workbook, worksheet and collected CSV width")
            sequences = document.get("sequences")
            if isinstance(sequences, Mapping):
                match = re.search(r"(?:^|/)(?:native-originals/)?((?:19|20)\d{2})(?:/|$)", descriptor["path"])
                dictionary_year = match[1] if match else None
                directory = str(PurePosixPath(descriptor["path"]).parent) + "/"
                archive_targets = [asset for asset in assets if asset["format"] in _ARCHIVES and asset["path"].startswith(directory)
                                   and re.search(r"data|All_Geographies|Summary_File", PurePosixPath(asset["path"]).name, re.I)
                                   and not re.search(r"Templates|Geography", PurePosixPath(asset["path"]).name, re.I)]
                for sequence, variants in sequences.items():
                    if not isinstance(variants, Mapping):
                        continue
                    for kind in ("e", "m"):
                        definition = variants.get(kind)
                        if not isinstance(definition, Mapping) or not _raw_fields(definition):
                            continue
                        schema = register_schema(_raw_fields(definition), reference, labels=definition.get("labels"))
                        for target in acs_sequence_assets.get((dictionary_year, str(sequence).zfill(4), kind), []):
                            register_table(target, schema, context_for(target), reference,
                                           schema_binding="Exact ACS release/sequence/estimate-margin dictionary")
                        for target in archive_targets:
                            register_table(target, schema, context_for(target), reference,
                                           label=f"retained-reader/sequence-{sequence}/{kind}",
                                           representation_scope="Schema exposed by retained county reader; original preserves upstream geographies",
                                           schema_binding="Release-specific native reader dictionary")
                geography = document.get("geography", {})
                if isinstance(geography, Mapping) and _raw_fields(geography):
                    geography_schema = register_schema(_raw_fields(geography), reference, labels=geography.get("labels"))
                    for target in assets:
                        if target["format"] in _ARCHIVES and target["path"].startswith(directory) and re.search(r"Geography_Files", target["path"], re.I):
                            register_table(target, geography_schema, context_for(target), reference, label="retained-reader/geography",
                                           schema_binding="Exact release geography template retained with native reader")
                for target in assets:
                    if target["format"] in _ARCHIVES and target["path"].startswith(directory) and re.search(r"Summary_FileTemplates", target["path"], re.I):
                        target["census_documentary_disposition"] = {"reason": "Native template archive; extracted field definitions are retained in the release dictionary", "evidence": [reference]}

    cache = ArtifactCache(workspace)
    try:
        metadata_assets = [asset for asset in assets if asset.get("local_path") and asset["format"] in _METADATA_FORMATS
                           and (asset.get("role") == "metadata" or _DOC_NAMES.search(asset["path"])
                                or (row == 47 and asset["path"] in acs_archives.DESCRIPTORS))
                           and asset.get("storage_role") != "private_operational_artifact"]
        dictionary_assets = [asset for asset in metadata_assets if re.search(r"dictionary|variables|schema|layout", asset["path"], re.I)]
        # Load only native declarations into the field-meaning index. Individual
        # repeated receipts never expand it into per-record/per-artifact copies.
        acs_template_document = None
        for descriptor in dictionary_assets:
            try:
                document = read_document(descriptor)
                if row == 47 and descriptor["path"] == acs_archives.DICTIONARY:
                    acs_template_document = document
                dictionary = _dictionary_fields(document, descriptor["path"])
                raw_groups = [dictionary] if dictionary else []
                raw_groups.extend(raw for _, _, raw in _schema_nodes(document))
                for raw in raw_groups:
                    for field in inventory._normalise_fields(raw, [evidence(descriptor)]):
                        field["_documentation_scope"] = documentation_scope(evidence(descriptor))
                        if any(field.get(key) for key in ("description", "unit", "data_type")):
                            current = documented_fields[field["name"]]
                            if not any(_digest(item) == _digest(field) for item in current):
                                current.append(field)
            except (OSError, UnicodeError, ValueError, TypeError) as error:
                failure(descriptor, error)
        dictionary_ids = {item["asset_id"] for item in dictionary_assets}
        ordered_metadata = sorted(metadata_assets, key=lambda item: (0 if PurePosixPath(item["path"]).name == "reading.json" else 1 if item["asset_id"] in dictionary_ids else 2, item["path"]))
        for descriptor in ordered_metadata:
            inventory._check(cancelled)
            if descriptor["asset_id"] in pending:
                continue
            try:
                if row == 47 and descriptor["path"] == acs_archives.DICTIONARY and acs_template_document is not None:
                    document, acs_template_document = acs_template_document, None
                else:
                    document = read_document(descriptor)
                apply_document(descriptor, document)
            except (OSError, UnicodeError, ValueError, TypeError) as error:
                failure(descriptor, error)
            activity(f"describing retained metadata; {metadata_documents:,} documents read", descriptor["path"])
        if row == 47:
            acs_archives.bind(by_path, acs_archive_documents, acs_geography_layout,
                              acs_archive_receipts, register_schema, register_table, acs_native_sequence_links)
            acs_native_sequence_links.clear()
            acs_archive_documents.clear()
            acs_archive_receipts.clear()
        # FHWA retains the precise release dictionary alongside every paged
        # original. Its terms/metadata responses are documentary archive members.
        if row == 59:
            for descriptor, schema in dictionary_schemas:
                release = re.sub(r"[-_]variable[-_]dictionary\.json(?:\.gz)?$", "", PurePosixPath(descriptor["path"]).name, flags=re.I)
                for asset in assets:
                    context = context_for(asset)
                    if (asset.get("acquired", True) and asset["format"] == "zip" and str(context.get("release")) == release
                            and isinstance(asset.get("metadata", {}).get("original_response", {}).get("member"), str)):
                        register_table(asset, schema, context, evidence(descriptor), count=_count(asset.get("metadata", {})),
                                       label="features", schema_binding="Exact retained FHWA edition dictionary and original-response receipt",
                                       native_structure={"geometry": "Retained feature geometry; no county overlay", "metadata_responses": sorted(documentary_response_names)})
        options["documentary_response_names"] = sorted(documentary_response_names)

        # Reuse supported pieces of the preceding interrupted profile, but only
        # for identical observed objects still missing a declaration. Metadata
        # mappings above always take precedence over old inferred JSON positions.
        retained = options.get("retained_profile_path")
        needs_prior = {asset["asset_id"] for asset in assets if not assigned[asset["asset_id"]] and asset.get("acquired", True)
                       and asset.get("role") not in {"metadata", "documentation", "transport_part"}}
        if retained and Path(retained).is_file() and needs_prior:
            envelope = read_source_receipt(Path(retained))
            prior = envelope.get("record", {})
            current_assets = {asset["asset_id"]: asset for asset in assets}
            valid = set()
            for old in prior.get("assets", []):
                identifier = old.get("asset_id")
                if identifier not in needs_prior:
                    continue
                current = current_assets[identifier]
                archive_complete = (current["format"] not in _ARCHIVES or old.get("archive_inventory", {}).get("schema_complete") is True
                                    or old.get("profile_status") in {"native structure complete", "recorded native tables and remote object described"})
                if archive_complete and all(old.get(key) == current.get(key) for key in ("path", "sha256", "size_bytes", "local_mtime_ns")):
                    valid.add(identifier)
            wanted_tables, wanted_schemas = [], set()
            for table in prior.get("tables", []):
                if table.get("asset_id") in valid and table.get("schema_complete"):
                    value = {key: _plain(item) for key, item in table.items() if key != "sampling"}
                    if table.get("sampling") is not None:
                        value["sampling"] = _plain(_compact_sampling(table["sampling"]))
                    wanted_tables.append(value)
                    wanted_schemas.add(value["schema_id"])
            prior_schemas = {}
            for schema in prior.get("schemas", []):
                if schema.get("schema_id") in wanted_schemas:
                    value = _plain(schema)
                    prior_schemas[value["schema_id"]] = register_schema(value["fields"], value.get("evidence", [str(retained)])[0], value.get("evidence_class", "Recorded"))
            for table in wanted_tables:
                schema = prior_schemas.get(table["schema_id"])
                if schema:
                    table["schema_id"] = schema["schema_id"]
                    table["evidence_version"] = EVIDENCE_VERSION
                    table["profile_method"] = "Reused completed artifact evidence from prior source attempt"
                    table["census_metadata_assessed"] = True
                    tables[table["table_id"]] = table
                    assigned[table["asset_id"]].add(table["table_id"])
                    reused_profiles += 1
            if hasattr(prior, "close"):
                prior.close()
        for index, asset in enumerate(assets):
            inventory._check(cancelled)
            identifier = asset["asset_id"]
            if identifier in pending:
                continue
            if not asset.get("acquired", True) or asset.get("role") in {"metadata", "documentation", "transport_part", "working_artifact"} or asset.get("census_documentary_disposition"):
                asset["profile_status"] = "metadata/documentary/transport disposition recorded"
                asset["native_structure"] = {"role": asset.get("role"), "format": asset["format"], "size_bytes": asset.get("size_bytes"),
                                             "scope": "retained evidence or linked transport; no scientific table asserted"}
                completed.add(identifier)
                continue
            if assigned[identifier]:
                asset["profile_status"] = "retained schema, count and coverage references reused"
                asset["recorded_table_ids"] = sorted(assigned[identifier])
                completed.add(identifier)
                continue
            if not asset.get("local_path"):
                failure(asset, readers.ReaderUnavailable("Acquired remote object has no linked retained schema or confirmed local descriptor"))
                continue
            fingerprint = inventory._identity(EVIDENCE_VERSION, identifier, asset.get("sha256"), asset.get("size_bytes"), asset.get("local_mtime_ns"), options.get("sample_rows", 1000), options.get("sample_bytes", 2 * 1024 ** 2))
            saved = cache.get(identifier, fingerprint)
            if saved is None:
                previous_fingerprint = inventory._identity("native-evidence-2", identifier, asset.get("sha256"), asset.get("size_bytes"), asset.get("local_mtime_ns"), options.get("sample_rows", 1000), options.get("sample_bytes", 2 * 1024 ** 2))
                candidate = cache.previous(identifier, previous_fingerprint)
                if candidate and candidate.get("status") == "complete" and candidate.get("schema_complete"):
                    saved = {**candidate, "metadata_assessed": True}
            if saved is not None:
                reused_profiles += 1
            else:
                try:
                    saved = _probe(Path(asset["local_path"]), asset, options, inventory, readers, budget, cancelled)
                    payload_probes += 1
                    payload_bytes += saved.get("bytes_read", 0)
                    cache.put(identifier, fingerprint, saved)
                except InterruptedError:
                    raise
                except (inventory.MetadataLimit, readers.ReadAllowanceExhausted) as error:
                    failure(asset, error, "resource")
                    continue
                except Exception as error:
                    inventory.raise_memory_error(error)
                    failure(asset, error)
                    continue
            for profile in saved.get("profiles", []):
                schema = register_schema(profile.get("fields", []), evidence(asset), profile.get("evidence_class", "Measured"))
                table = register_table(asset, schema, asset.get("metadata", {}), evidence(asset),
                                       label=profile.get("label") or asset["path"], count=profile.get("row_count") if profile.get("row_count") is not None else _count(asset.get("metadata", {})),
                                       method=profile.get("evidence_class", "Measured"), complete=profile.get("schema_complete", False))
                if profile.get("row_count") is None and _count(asset.get("metadata", {})) is not None:
                    table["row_count_evidence"] = "Recorded"
                for key in ("sampling", "native_structure", "archive_member", "member_uncompressed_size_bytes", "schema_completion_method"):
                    if key in profile:
                        table[key] = _compact_sampling(profile[key]) if key == "sampling" else profile[key]
                if not profile.get("schema_complete"):
                    issues.append(inventory._issue(row, "metadata_uncertainty", f"{asset['path']}: field/type description is inferred from targeted inspection; an authoritative schema was not retained in the linked metadata.",
                                                  [evidence(asset)], "Use the retained publisher dictionary when available; preserve the inferred scope and potential unseen variants."))
            if saved.get("archive"):
                asset["archive_inventory"] = saved["archive"]
            if saved.get("metadata_assessed") or saved.get("schema_complete"):
                completed.add(identifier)
                asset["profile_status"] = "targeted metadata inspection recorded"
                asset["recorded_table_ids"] = sorted(assigned[identifier])
            else:
                failure(asset, readers.ReaderUnavailable("Targeted inspection did not establish a usable census description"))
            if index % 25 == 0:
                activity(f"{len(completed):,}/{len(assets):,} objects described; {payload_probes:,} targeted inspections", asset["path"], "native metadata census", len(completed))
    finally:
        cache.close()

    product_members = defaultdict(list)
    for asset in assets:
        if asset.get("acquired", True) and asset.get("role") not in {"metadata", "documentation", "transport_part", "working_artifact"}:
            product_members[asset["product_id"]].append(asset["asset_id"])
    products_complete = sum(all(identifier in completed for identifier in members) for members in product_members.values())
    for product in result.get("products", []):
        members = product_members.get(product["product_id"], [])
        product.update(native_evidence_complete=bool(members) and all(identifier in completed for identifier in members),
                       native_assets_total=len(members), native_assets_complete=sum(identifier in completed for identifier in members))
    missing_descriptions = sum(not field.get("description") for field in field_definitions.values())
    missing_types = sum(not (field.get("logical_type") or field.get("logical_data_type") or field.get("semantic_type")) for field in field_definitions.values())
    unknown_counts = sum(table.get("row_count") is None for table in tables.values())
    if missing_descriptions:
        issues.append(inventory._issue(row, "documentation", f"{missing_descriptions:,} fields have no extracted definition; source dictionary references and native names are retained.", result.get("evidence", []), "Resolve meanings from the specific retained dictionary; no data-row scan can establish an undocumented meaning."))
    if missing_types:
        issues.append(inventory._issue(row, "metadata_uncertainty", f"{missing_types:,} fields lack a declared logical type; native storage representation is retained.", result.get("evidence", []), "Use declared types or explicitly scoped type inference; do not claim a sampled type is exhaustive."))
    if unknown_counts:
        issues.append(inventory._issue(row, "representation", f"{unknown_counts:,} described tables have no recorded exact row count. Physical sizes remain measured/recorded; no full row-count pass was required.", result.get("evidence", []), "Use retained counts/footer metadata for estimates; keep any unsupported exact count unknown."))
    if not temporal and any(asset.get("acquired", True) and asset.get("role") not in {"metadata", "documentation", "transport_part"} for asset in assets):
        issues.append(inventory._issue(row, "temporal_metadata", "No explicit observation period/frequency was found in the retained descriptors examined. Filename years remain hints, not observed temporal coverage.", result.get("evidence", []), "Resolve the period from the retained source documentation or a targeted temporal-field query."))
    result.update(tables=list(tables.values()), schemas=list(schemas.values()), fields=list(field_definitions.values()),
                  issues=list({item["issue_id"]: item for item in issues}.values()), profiled_utc=datetime.now(timezone.utc).isoformat())
    result["evidence_completion"] = {"version": EVIDENCE_VERSION, "complete": not pending,
        "assets_required": len(assets), "assets_complete": len(completed), "assets_pending": len(pending),
        "products_required": len(product_members), "products_complete": products_complete, "products_pending": len(product_members) - products_complete,
        "metadata_pending": sum(asset.get("role") == "metadata" and asset["asset_id"] in pending for asset in assets), "pending": list(pending.values()),
        "definition": "Every retained object has a census description or explicit non-data disposition. Technical metadata gaps remain pending. Recorded, measured and inferred facts retain their evidence scope; exhaustive record validation is not implied."}
    result["metrics"] = {**result.get("metrics", {}), "assets_profiled": len(completed), "assets_examined": len(assets), "assets_pending": len(pending),
        "assets_with_native_schema": sum(bool(value) for value in assigned.values()), "products_total": len(product_members), "products_profiled": products_complete,
        "products_pending": len(product_members) - products_complete, "tables_described": len(tables), "schemas_described": len(schemas), "fields_described": len(field_definitions),
        "profile_metadata_bytes_read": metadata_bytes, "profile_payload_decoded_or_metadata_bytes_read": payload_bytes,
        "profile_execution_errors": sum(item.get("kind") == "execution" for item in result["issues"]),
        "profile_limitations": sum(item.get("severity") == "limitation" for item in result["issues"]), "artifact_profiles_reused": reused_profiles,
        "targeted_payload_inspections": payload_probes, "schema_declarations_reused": len(schema_input_cache)}
    result["census_summary"] = {"method": "Retained metadata first; targeted inspections for missing declarations", "version": EVIDENCE_VERSION,
        "temporal_coverage": list(temporal.values()), "temporal_filename_hints": sorted({str(asset["edition"]) for asset in assets if asset.get("edition") and str(asset.get("edition_evidence", "")).startswith("Filename")}),
        "formats": dict(Counter(asset["format"] for asset in assets)), "grains": sorted(source_grains),
        "schema_evidence": dict(Counter(schema["evidence_class"] for schema in schemas.values())),
        "data_types": dict(Counter(str(field.get("data_type") or "Unknown") for field in field_definitions.values())),
        "physical_types": dict(Counter(str(field.get("storage_type") or field.get("physical_type") or field.get("native_type")) for field in field_definitions.values() if field.get("storage_type") or field.get("physical_type") or field.get("native_type"))),
        "logical_types": dict(Counter(str(field.get("logical_type") or field.get("logical_data_type") or field.get("semantic_type")) for field in field_definitions.values() if field.get("logical_type") or field.get("logical_data_type") or field.get("semantic_type"))),
        "inferred_logical_types": sum("inferred" in str(field.get("logical_type_evidence", "")).lower() for field in field_definitions.values()),
        "metadata_documents_read": metadata_documents, "payload_probes": payload_probes, "artifact_profiles_reused": reused_profiles,
        "source_limitation": record.get("limitation"), "unknown_exact_table_counts": unknown_counts,
        "unresolved_logical_types": missing_types, "unextracted_field_definitions": missing_descriptions}
    activity(f"{len(completed):,}/{len(assets):,} objects described; {len(pending):,} technical gaps; {len(schemas):,} distinct schemas", operation="native metadata census", done=len(completed))
    return result
