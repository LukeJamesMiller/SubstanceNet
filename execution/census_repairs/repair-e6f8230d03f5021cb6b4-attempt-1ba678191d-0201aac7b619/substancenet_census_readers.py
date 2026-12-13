"""Streaming native evidence readers for the acquired SubstanceNet census.

Schema discovery is not stopped by the descriptive-statistics sample size.
Delimited headers define every positional field. JSON records are enumerated to
discover schema variants. Archives enumerate every member. A caller-supplied
positive I/O ceiling raises ReadAllowanceExhausted and leaves evidence pending.
"""
from __future__ import annotations

from collections import Counter, OrderedDict
from collections.abc import Mapping
from contextlib import closing, contextmanager
import bz2
import csv
import gzip
import io
import json
import lzma
import os
from pathlib import Path, PurePosixPath
import re
import sqlite3
import struct
import sys
import tarfile
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
import zipfile
import uuid
from substancenet_census_storage import iter_json_chunks, raise_memory_error

EVIDENCE_VERSION = "native-evidence-2"
_CSV_LOCK = threading.Lock()
_DOCUMENT_FORMATS = {"pdf", "md", "html", "htm", "doc", "docx", "rtf", "png", "jpg", "jpeg", "svg", "prj", "cpg", "xsd", "sbn", "sbx", "shx"}


def documentary_name(name):
    """Recognize conventional standalone notices, without guessing data roles."""
    basename = PurePosixPath(str(name)).name.lower()
    suffix = PurePosixPath(basename).suffix
    if suffix not in {"", ".txt", ".md", ".rst", ".html", ".htm", ".pdf", ".rtf", ".doc", ".docx"}:
        return False
    if re.fullmatch(r"(?:readme|license|licence|copying|copyright|acknowledg(?:e)?ments?)(?:[._ -].*)?", basename):
        return True
    # Publisher downloads also retain the license under its formal identifier.
    # Match the complete notice filename, never a data filename containing one
    # of these words. In particular ODbL-1.0.txt is not a fixed-width table.
    stem = basename[:-len(suffix)] if suffix else basename
    return bool(re.fullmatch(r"(?:odbl[-_.]1[._]0|odc[-_.]by[-_.]1[._]0|pddl[-_.]1[._]0|"
                             r"cc0[-_.]1[._]0|cc[-_.]by(?:[-_.](?:sa|nc|nd)){0,2}[-_.][1-4][._]0)", stem))


class ReadAllowanceExhausted(Exception):
    """User-configured I/O ceiling interrupted required evidence work."""


class ReaderUnavailable(Exception):
    """An executable reader or retained schema is still needed."""


def check(cancelled):
    if cancelled and cancelled():
        raise InterruptedError("Native evidence inspection interrupted; completed artifact receipts are retained")


class CountingReader(io.RawIOBase):
    """Count decoded bytes and check cancellation without reading the whole file."""
    def __init__(self, stream, budget=None, cancelled=None, emit=None, label=None):
        self.stream, self.budget, self.cancelled = stream, budget, cancelled
        self.bytes_read = 0
        self.emit, self.label, self.last_activity = emit, label, time.monotonic()

    def readable(self):
        return True

    def readinto(self, buffer):
        check(self.cancelled)
        amount = len(buffer)
        available = getattr(self.budget, "available", None) if self.budget else None
        if callable(available):
            remaining = available()
            if remaining is not None:
                if remaining <= 0:
                    raise ReadAllowanceExhausted("The configured profile read allowance was exhausted before native evidence was complete")
                amount = min(amount, remaining)
        if self.budget and not self.budget.reserve(amount):
            raise ReadAllowanceExhausted("The configured profile read allowance was exhausted before native evidence was complete")
        body = self.stream.read(amount)
        count = len(body)
        buffer[:count] = body
        self.bytes_read += count
        if self.emit and time.monotonic() - self.last_activity >= 5:
            self.emit(f"Reading native evidence: {self.bytes_read:,} decoded bytes", artifact=self.label, operation="stream native structure", done=self.bytes_read, total=None, unit="decoded bytes")
            self.last_activity = time.monotonic()
        if self.budget:
            self.budget.record(count)
            refund = getattr(self.budget, "refund", None)
            if refund and amount > count:
                refund(amount - count)
        return count


@contextmanager
def open_binary(path, name=None):
    """Open one local object or a caller-owned archive-member stream."""
    stream = path if hasattr(path, "read") else open(path, "rb")
    own = not hasattr(path, "read")
    label = str(name or path).lower()
    decoded = gzip.GzipFile(fileobj=stream) if label.endswith(".gz") else bz2.BZ2File(stream) if label.endswith(".bz2") else lzma.LZMAFile(stream) if label.endswith(".xz") else stream
    try:
        yield decoded
    finally:
        if decoded is not stream:
            decoded.close()
        if own:
            stream.close()


def fields_from_names(names, evidence, data_type="string (native spelling retained)"):
    occurrences = Counter(names)
    return [{"name": str(name), "position": index, "data_type": data_type,
             "description": None, "unit": None, "role": "unspecified", "special_values": {},
             "duplicate_name": occurrences[name] > 1, "evidence": [evidence]}
            for index, name in enumerate(names)]


def _collection(options, name):
    storage = options.get("storage")
    return storage.sequence(name + "-" + uuid.uuid4().hex) if storage else []


def _samples(fields, rows, storage=None, mapping_positions=False):
    result = storage.sequence("field-samples-" + uuid.uuid4().hex) if storage else []
    for index, field in enumerate(fields):
        values = [row.get(index if mapping_positions else field["name"], "" if mapping_positions else None)
                  if isinstance(row, Mapping) else row[index] for row in rows if isinstance(row, Mapping) or index < len(row)]
        values = [value if isinstance(value, str) else "".join(iter_json_chunks(value)) for value in values]
        tokens = Counter(values)
        nonempty = [value for value in values if value != ""]
        numeric = bool(nonempty) and all(re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", value) for value in nonempty)
        result.append({"name": field["name"], "position": index, "sample_rows": len(values),
                       "absent_position_count": len(rows) - len(values),
                       "empty_string_count": tokens.get("", 0), "distinct_values_in_sample": len(tokens),
                       "observed_text_pattern": "numeric-like" if numeric else "text",
                       "observed_special_tokens": {value: count for value, count in tokens.items() if value.strip().lower() in {"", "na", "n/a", "null", "none", "suppressed", "missing", "unavailable", "-", ".", "*", "**", "***", "n"}},
                       "semantic_interpretation": "Native spellings preserved; no missingness/suppression interpretation inferred"})
    return result


def text_profile(path, asset, options, budget=None, cancelled=None, name=None):
    """Read the complete native header and a declared statistical sample.

    No byte boundary can silently cut a quoted record. The byte target only
    ends descriptive sampling after a complete record. Header width is never
    inferred from a different edition or a sampled family member.
    """
    label = str(name or asset["path"])
    fmt = str(asset["format"]).lower()
    if fmt.startswith(("jsonl", "ndjson")):
        return json_profile(path, asset, options, budget, cancelled, name=label, lines=True)
    maximum_rows = max(1, int(options.get("sample_rows", 1000)))
    sample_target = max(8192, int(options.get("sample_bytes", 2 * 1024 ** 2)))
    with _CSV_LOCK:
        limit = sys.maxsize
        while True:
            try:
                csv.field_size_limit(limit)
                break
            except OverflowError:
                limit //= 10
    # UTF-8 surrogateescape preserves undecodable bytes reversibly without
    # rereading the file or claiming a guessed publisher encoding.
    with open_binary(path, label) as binary:
        counter = CountingReader(binary, budget, cancelled, options.get("emit"), label)
        buffered = io.BufferedReader(counter, buffer_size=8192)
        text = io.TextIOWrapper(buffered, encoding="utf-8-sig", errors="surrogateescape", newline="")
        delimiter = "\t" if fmt.startswith("tsv") else ","
        headers, rows, notes, complete = None, [], [], False
        wonder = "wonder" in str(asset.get("metadata", {}).get("source_name", "")).lower() or bool(re.match(r"D\d+-", PurePosixPath(label).name))
        sahie = re.fullmatch(r"sahie_\d{4}\.(csv|txt)", PurePosixPath(label.rsplit("#", 1)[-1]).name)
        if sahie:
            from itertools import chain
            delimiter = "|" if sahie.group(1) == "txt" else ","
            prefix = delimiter.join(("year", "version", "statefips", "countyfips", "geocat")) + delimiter
            first = text.readline()
            if first.startswith("Filename:"):
                for line_number, line in enumerate(chain([first], text), 1):
                    check(cancelled)
                    if line.startswith(prefix):
                        first = line
                        break
                    notes.append({"line": line_number, "text": line.rstrip("\r\n")})
                else:
                    raise ReaderUnavailable("SAHIE preamble has no native data header")
            if not first.startswith(prefix):
                raise ReaderUnavailable("SAHIE native data header not established")
            source = chain([first], text)
        elif fmt.startswith(("txt", "dat", "asc")):
            first = text.readline()
            if not first:
                raise ValueError("Native text object is empty")
            try:
                delimiter = csv.Sniffer().sniff(first, delimiters=",\t|;").delimiter
            except csv.Error as error:
                raise ReaderUnavailable("Text requires its retained fixed-width/native layout; no delimited header was established") from error
            from itertools import chain
            source = chain([first], text)
        else:
            source = text
        reader = csv.reader(source, delimiter=delimiter, strict=True)
        # These HRSA exports include a trailing unnamed header position,
        # which records may omit. Keep the position and distinguish omission
        # from an explicitly empty cell; all named positions stay mandatory.
        hrsa_export = PurePosixPath(label).name in {
            "2025-11-16-sites.csv.gz",
            "Health_Center_Service_Delivery_and_LookAlike_Sites.csv",
        }
        def valid_width(values):
            return len(values) == len(headers) or (
                hrsa_export and len(headers) == 56 and
                headers[-2:] == ["Data Warehouse Record Create Date", ""] and
                len(values) == 55
            )

        bea_member = re.fullmatch(r"CAINC35_[A-Z]{2}_\d{4}_\d{4}\.csv", PurePosixPath(label.rsplit("#", 1)[-1]).name)

        def bea_footer(values):
            if not (bea_member and headers and headers[:8] == [
                "GeoFIPS", "GeoName", "Region", "TableName", "LineCode",
                "IndustryClassification", "Description", "Unit",
            ] and values == ["Note: See the included footnote file."]):
                return False
            notes.append({"line": reader.line_num, "text": values[0]})
            for prefix in ("CAINC35: ", "Last updated: ", "U.S. Bureau of Economic Analysis"):
                check(cancelled)
                record = next(reader, [])
                if len(record) != 1 or not record[0].startswith(prefix):
                    raise ValueError(f"Invalid CAINC35 footer at line {reader.line_num}")
                notes.append({"line": reader.line_num, "text": record[0]})
            for record in reader:
                check(cancelled)
                if record:
                    raise ValueError(f"Unexpected record after CAINC35 footer at line {reader.line_num}")
            return True

        for values in reader:
            check(cancelled)
            if not values:
                continue
            # CDC WONDER appends a non-tabular notes block. Its bytes remain
            # in the acquired original and its start is explicitly recorded.
            if wonder and headers is not None and len(values) == 1 and values[0].strip().startswith(("---", "Notes:", "Query Parameters:", "Suggested Citation")):
                notes.append({"line": reader.line_num, "text": values[0]})
                complete = True
                break
            if headers is None:
                if len(values) == 1 and values[0].lstrip().startswith(("#", "Notes", "---")):
                    notes.append({"line": reader.line_num, "text": values[0]})
                    continue
                headers = values
                continue
            if bea_footer(values):
                complete = True
                break
            if not valid_width(values):
                raise ValueError(f"Native delimited row {reader.line_num} has {len(values)} fields; header has {len(headers)}")
            rows.append(values)
            if len(rows) >= maximum_rows or counter.bytes_read >= sample_target:
                # One-record lookahead distinguishes a small complete table
                # from a sampled table without assuming byte-prefetch is EOF.
                try:
                    following = next(reader)
                except StopIteration:
                    complete = True
                else:
                    if bea_footer(following):
                        complete = True
                        break
                    if following and not valid_width(following) and not (wonder and len(following) == 1 and following[0].strip().startswith(("---", "Notes:", "Query Parameters:"))):
                        raise ValueError(f"Native delimited row {reader.line_num} has {len(following)} fields; header has {len(headers)}")
                    complete = not following and not text.read(1)
                break
        else:
            complete = True
        if headers is None:
            raise ValueError("No native header was established")
        def safe_text(value):
            return value.encode("utf-8", "surrogateescape").decode("latin-1")
        undecodable = any(any(0xDC80 <= ord(char) <= 0xDCFF for char in value) for value in headers + [value for row in rows for value in row])
        if undecodable:
            headers = [safe_text(value) for value in headers]
            rows = [[safe_text(value) for value in row] for row in rows]
        fields = fields_from_names(headers, label)
        return {"fields": fields, "schema_complete": True, "schema_completion_method": "complete positional header of this object",
                "row_count": len(rows) if complete else None, "evidence_class": "Measured", "bytes_read": counter.bytes_read,
                "sampling": {"rows": len(rows), "decoded_bytes_read": counter.bytes_read, "complete_object": complete,
                             "complete_record_count": complete, "complete_field_statistics": complete, "delimiter": delimiter,
                             "encoding": "utf-8-sig" if not undecodable else "latin-1 (byte-preserving fallback; publisher encoding unverified)",
                             "scope": "entire table" if complete else "prefix statistics; full native header", "fields": _samples(fields, rows),
                             "non_tabular_notes": notes, "sample_row_limit": maximum_rows, "sample_byte_target": sample_target}}


class _JSONStream:
    """Incremental JSON values; arrays are iterated one record at a time."""
    def __init__(self, stream, cancelled=None):
        self.stream, self.cancelled = stream, cancelled
        self.buffer, self.position, self.eof = "", 0, False
        self.decoder = json.JSONDecoder()

    def fill(self):
        check(self.cancelled)
        self.buffer = self.buffer[self.position:]
        self.position = 0
        block = self.stream.read(65536)
        self.buffer += block
        self.eof = not block

    def peek(self):
        while True:
            while self.position < len(self.buffer) and self.buffer[self.position].isspace():
                self.position += 1
            if self.position < len(self.buffer):
                return self.buffer[self.position]
            if self.eof:
                return ""
            self.fill()

    def consume(self, token):
        if self.peek() != token:
            raise ValueError(f"Expected JSON {token!r}")
        self.position += 1

    def value(self):
        self.peek()
        while True:
            try:
                value, end = self.decoder.raw_decode(self.buffer, self.position)
            except json.JSONDecodeError:
                if self.eof:
                    raise
                self.fill()
                continue
            # A number can end at a buffer boundary while more digits follow.
            if end == len(self.buffer) and not self.eof:
                self.fill()
                continue
            self.position = end
            return value

    def array(self):
        self.consume("[")
        first = True
        while self.peek() != "]":
            if not first:
                self.consume(",")
            yield self.value()
            first = False
        self.consume("]")


def _json_records(stream, cancelled=None):
    parser = _JSONStream(stream, cancelled)
    initial = parser.peek()
    if initial == "[":
        yield from (("records", value) for value in parser.array())
    elif initial == "{":
        parser.consume("{")
        first, scalar_fields = True, {}
        while parser.peek() != "}":
            if not first:
                parser.consume(",")
            key = parser.value()
            if not isinstance(key, str):
                raise ValueError("JSON object key is not text")
            parser.consume(":")
            if parser.peek() == "[":
                for value in parser.array():
                    yield key, value
            else:
                scalar_fields[key] = parser.value()
            first = False
        parser.consume("}")
        if scalar_fields:
            yield "object metadata", scalar_fields
    else:
        yield "scalar", parser.value()
    if parser.peek():
        raise ValueError("Trailing non-whitespace after the JSON document")


def _json_paths(value, prefix=""):
    stack = [(value, prefix)]
    while stack:
        item, path = stack.pop()
        kind = "null" if item is None else "boolean" if isinstance(item, bool) else "integer" if isinstance(item, int) else "number" if isinstance(item, float) else "string" if isinstance(item, str) else "array" if isinstance(item, list) else "object"
        if path:
            yield path, kind
        if isinstance(item, dict):
            for name, child in reversed(list(item.items())):
                escaped = str(name).replace("~", "~0").replace("/", "~1")
                stack.append((child, path + "/" + escaped))
        elif isinstance(item, list):
            for child in item:
                stack.append((child, path + "/*"))


def json_profile(path, asset, options, budget=None, cancelled=None, name=None, lines=False):
    label = str(name or asset["path"])
    maximum_rows = max(1, int(options.get("sample_rows", 1000)))
    maximum_sample_bytes = max(1, int(options.get("sample_bytes", 2 * 1024 ** 2)))
    retained_sample_bytes = 0
    storage = options.get("storage")
    descriptions = storage.mapping("json-descriptions-" + uuid.uuid4().hex) if storage else {}
    with open_binary(path, label) as binary:
        counter = CountingReader(binary, budget, cancelled, options.get("emit"), label)
        text = io.TextIOWrapper(io.BufferedReader(counter), encoding="utf-8-sig")
        iterator = (("records", json.loads(line)) for line in text if line.strip()) if lines else _json_records(text, cancelled)
        for container, value in iterator:
            check(cancelled)
            description = descriptions.setdefault(container, {"names": {}, "rows": 0, "sample": [], "sample_bytes": 0, "sample_closed": False, "variants": {}, "nested": {}})
            if isinstance(value, dict):
                record = value
            elif isinstance(value, list):
                record = {f"position_{index + 1}": item for index, item in enumerate(value)}
                description["native_record_kind"] = "positional JSON array; no header interpretation assumed"
            else:
                record = {"$value": value}
            description["rows"] += 1
            variant = tuple(sorted(record))
            description["variants"][variant] = description["variants"].get(variant, 0) + 1
            for key, value in record.items():
                kind = "null" if value is None else type(value).__name__
                kinds = description["names"].setdefault(key, [])
                if kind not in kinds:
                    kinds.append(kind)
                for nested_path, kind in _json_paths(value, "/" + str(key).replace("~", "~0").replace("/", "~1")):
                    kinds = description["nested"].setdefault(nested_path, [])
                    if kind not in kinds:
                        kinds.append(kind)
            if len(description["sample"]) < maximum_rows and not description["sample_closed"]:
                remaining = maximum_sample_bytes - retained_sample_bytes
                size = 0
                for chunk in iter_json_chunks(record):
                    size += len(chunk.encode("utf-8"))
                    if size > remaining:
                        break
                if size <= remaining:
                    description["sample"].append(record)
                    description["sample_bytes"] += size
                    retained_sample_bytes += size
                else:
                    # Stop retaining values; structural discovery continues
                    # through every later record and nested field.
                    description["sample_closed"] = True
        output = _collection(options, "json-profiles")
        for container, description in descriptions.items():
            fields = _collection(options, "json-fields")
            for position, (field_name, types) in enumerate(description["names"].items()):
                fields.append({"name": str(field_name), "position": position, "data_type": "native JSON", "description": None, "unit": None,
                               "role": "unspecified", "special_values": {}, "duplicate_name": False,
                               "evidence": [label + "#" + container], "observed_json_types": sorted(types)})
            rows = description["sample"]
            nested_paths, schema_variants = _collection(options, "json-nested-paths"), _collection(options, "json-schema-variants")
            for key, value in description["nested"].items():
                nested_paths.append({"path": key, "observed_types": sorted(value)})
            for key, value in description["variants"].items():
                schema_variants.append({"field_names": list(key), "records": value})
            output.append({"label": container, "json_container": container, "fields": fields, "row_count": description["rows"], "evidence_class": "Measured",
                           "schema_complete": True, "schema_completion_method": "every record and native nested field path inspected",
                           "native_structure": {"record_kind": description.get("native_record_kind", "JSON object"),
                                                "nested_paths": nested_paths, "schema_variants": schema_variants},
                           "sampling": {"rows": len(rows), "complete_object": True, "complete_record_count": True, "complete_field_statistics": len(rows) == description["rows"],
                                        "scope": "all records for schema; byte- and row-bounded prefix for statistics", "fields": _samples(fields, rows, storage=storage), "encoding": "utf-8-sig",
                                        "retained_sample_bytes": description["sample_bytes"], "sample_byte_limit_per_object": maximum_sample_bytes}})
        if not output:
            output = [{"label": "empty native array", "fields": [], "row_count": 0, "evidence_class": "Measured", "schema_complete": True,
                       "native_structure": {"kind": "empty JSON container", "field_names": []}, "sampling": {"complete_object": True, "rows": 0}}]
        return {"profiles": output, "bytes_read": counter.bytes_read, "schema_complete": True}


def dbf_profile(path, asset, options, budget=None, cancelled=None, name=None):
    label = str(name or asset["path"])
    with open_binary(path, label) as binary:
        counter = CountingReader(binary, budget, cancelled, options.get("emit"), label)
        stream = io.BufferedReader(counter)
        header = stream.read(32)
        if len(header) != 32:
            raise ValueError("DBF header is truncated")
        count, header_size, record_size = struct.unpack_from("<IHH", header, 4)
        if header_size < 33 or (header_size - 33) % 32:
            raise ValueError("DBF field descriptor directory size is invalid")
        fields = []
        for position in range((header_size - 33) // 32):
            descriptor = stream.read(32)
            if len(descriptor) != 32:
                raise ValueError("DBF field descriptor is truncated")
            name_value = descriptor[:11].split(b"\0", 1)[0].decode("ascii", "backslashreplace")
            fields.append({"name": name_value, "position": position, "data_type": chr(descriptor[11]), "width": descriptor[16], "decimal_count": descriptor[17],
                           "description": None, "unit": None, "role": "unspecified", "special_values": {}, "evidence": [label]})
        if stream.read(1) != b"\r":
            raise ValueError("DBF field descriptor terminator is absent")
        return {"fields": fields, "row_count": count, "evidence_class": "Measured", "schema_complete": True,
                "schema_completion_method": "complete DBF field directory", "bytes_read": counter.bytes_read,
                "native_structure": {"record_bytes": record_size, "deleted_record_marker": "DBF record deletion flag remains in the original"},
                "sampling": {"scope": "native DBF header", "complete_record_count": True, "row_count_includes_deleted_slots": True}}


def xml_profile(path, asset, options, budget=None, cancelled=None, name=None):
    """Enumerate XML paths and attributes without choosing a record grain."""
    label = str(name or asset["path"])
    storage = options.get("storage")
    paths = storage.mapping("xml-paths-" + uuid.uuid4().hex) if storage else Counter()
    pending_occurrences = Counter() if storage else paths
    pending_events = 0

    def flush_occurrences():
        if storage:
            for field_path, count in pending_occurrences.items():
                paths[field_path] = paths.get(field_path, 0) + count
            pending_occurrences.clear()

    stack, elements = [], []
    with open_binary(path, label) as binary:
        counter = CountingReader(binary, budget, cancelled, options.get("emit"), label)
        for event, element in ET.iterparse(io.BufferedReader(counter), events=("start", "end")):
            check(cancelled)
            if event == "start":
                elements.append(element)
                stack.append(element.tag)
                current = "/".join(stack)
                pending_occurrences[current] += 1
                for attribute in element.attrib:
                    field_path = current + "/@" + attribute
                    pending_occurrences[field_path] += 1
                pending_events += 1
                if storage and (len(pending_occurrences) >= 1024 or pending_events >= 4096):
                    flush_occurrences()
                    pending_events = 0
            else:
                stack.pop()
                elements.pop()
                element.clear()
                # clear() alone leaves every empty child attached to its
                # parent, retaining a tree proportional to the whole file.
                if elements:
                    elements[-1].remove(element)
        flush_occurrences()
        if storage:
            fields = _collection(options, "xml-fields")
            for position, (field_name, _) in enumerate(paths.ordered_items()):
                field = fields_from_names([field_name], label, "native XML element or attribute")[0]
                field["position"] = position
                fields.append(field)
        else:
            fields = fields_from_names(sorted(paths), label, "native XML element or attribute")
        return {"fields": fields, "row_count": None, "schema_complete": True, "evidence_class": "Measured", "bytes_read": counter.bytes_read,
                "schema_completion_method": "every XML element and attribute path enumerated", "native_structure": {"occurrences_by_path": paths if storage else dict(paths), "record_grain": "requires retained source schema; XML element counts are not unique observations"},
                "sampling": {"scope": "complete XML structure; source text remains in the acquired object", "complete_object": True}}


def shapefile_profile(path, asset, options, budget=None, cancelled=None, name=None):
    label = str(name or asset["path"])
    with open_binary(path, label) as binary:
        counter = CountingReader(binary, budget, cancelled, options.get("emit"), label)
        header = io.BufferedReader(counter).read(100)
    if len(header) != 100 or struct.unpack_from(">I", header, 0)[0] != 9994:
        raise ValueError("Shapefile native header is invalid")
    shape_type = struct.unpack_from("<I", header, 32)[0]
    bounds = struct.unpack_from("<8d", header, 36)
    fields = fields_from_names(["record_number", "content_length", "shape_type", "geometry"], label, "native shapefile record")
    return {"fields": fields, "row_count": None, "evidence_class": "Measured", "schema_complete": True, "bytes_read": counter.bytes_read,
            "schema_completion_method": "native shapefile binary record layout and complete header", "native_structure": {"shape_type": shape_type,
            "bounds": dict(zip(("xmin", "ymin", "xmax", "ymax", "zmin", "zmax", "mmin", "mmax"), bounds)),
            "attribute_dependency": str(PurePosixPath(label).with_suffix(".dbf")), "projection_dependency": str(PurePosixPath(label).with_suffix(".prj"))},
            "sampling": {"scope": "shapefile header and format record schema", "complete_record_count": False}}


def sqlite_profiles(path, asset, options, budget=None, cancelled=None, name=None):
    if hasattr(path, "read"):
        raise ReaderUnavailable("Archived SQLite requires a seekable retained local copy or recorded schema")
    connection = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        output = []
        for table_name, kind, definition in connection.execute("SELECT name,type,sql FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY name"):
            check(cancelled)
            escaped = table_name.replace('"', '""')
            fields = [{"name": column[1], "position": column[0], "data_type": column[2], "nullable": not bool(column[3]), "primary_key_position": column[5],
                       "description": None, "unit": None, "role": "unspecified", "special_values": {}, "evidence": [asset["path"] + "#" + table_name]}
                      for column in connection.execute('PRAGMA table_info("' + escaped + '")')]
            output.append({"label": table_name, "fields": fields, "row_count": None, "evidence_class": "Measured", "schema_complete": True,
                           "native_structure": {"type": kind, "definition": definition}, "sampling": {"scope": "SQLite schema metadata"}})
        return {"profiles": output, "schema_complete": True, "bytes_read": 0, "io_accounting": "SQLite metadata pages; engine I/O is not a decoded stream measurement"}
    finally:
        connection.close()


def xlsx_profiles(path, asset, options, budget=None, cancelled=None, name=None):
    """Inspect every worksheet position; never treat a title as an assured header."""
    label = str(name or asset["path"])
    namespace = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    output, total_read = _collection(options, "xlsx-profiles"), 0
    storage = options.get("storage")
    maximum_rows = max(1, int(options.get("sample_rows", 1000)))
    maximum_sample_bytes = max(1, int(options.get("sample_bytes", 2 * 1024 ** 2)))
    # Shared strings are disk indexed so a large text dictionary is not kept
    # once per concurrent source worker. Temporary files live in its workspace.
    temporary_root = options.get("workspace")
    with tempfile.TemporaryDirectory(prefix="census-xlsx-", dir=temporary_root) as temporary, closing(sqlite3.connect(str(Path(temporary) / "strings.sqlite"))) as dictionary:
        # This index is disposable. Journaling every shared-string insert adds
        # I/O without protecting any retained source or checkpoint.
        dictionary.execute("PRAGMA journal_mode=OFF")
        dictionary.execute("PRAGMA synchronous=OFF")
        dictionary.execute("CREATE TABLE strings (id INTEGER PRIMARY KEY, value TEXT)")
        shared_string_count = 0
        with zipfile.ZipFile(path) as archive:
            def member_stream(member):
                return CountingReader(archive.open(member), budget, cancelled, options.get("emit"), label + "#" + member)
            if "xl/sharedStrings.xml" in archive.namelist():
                counter = member_stream("xl/sharedStrings.xml")
                parser = ET.iterparse(io.BufferedReader(counter), events=("start", "end"))
                root = None
                pending_strings = []
                for event, element in parser:
                    if root is None:
                        root = element
                    if event == "end" and element.tag == namespace + "si":
                        pending_strings.append((shared_string_count, "".join(element.itertext())))
                        shared_string_count += 1
                        if len(pending_strings) >= 2048:
                            check(cancelled)
                            dictionary.executemany("INSERT INTO strings(id,value) VALUES (?,?)", pending_strings)
                            pending_strings.clear()
                        element.clear()
                        root.clear()
                if pending_strings:
                    dictionary.executemany("INSERT INTO strings(id,value) VALUES (?,?)", pending_strings)
                total_read += counter.bytes_read
                dictionary.commit()

            shared_string_cache, shared_string_cache_bytes = OrderedDict(), 0

            def shared_string(index):
                nonlocal shared_string_cache_bytes
                if index in shared_string_cache:
                    shared_string_cache.move_to_end(index)
                    return shared_string_cache[index]
                found = dictionary.execute("SELECT value FROM strings WHERE id=?", (index,)).fetchone()
                if found is None:
                    raise ValueError("Worksheet references an absent shared string")
                value = found[0]
                size = sys.getsizeof(value)
                # Cache bounds limit temporary RAM, never inspected evidence.
                # A larger value is returned normally without retaining a copy.
                if size <= 4 * 1024 ** 2:
                    while shared_string_cache and (len(shared_string_cache) >= 4096 or shared_string_cache_bytes + size > 4 * 1024 ** 2):
                        _, oldest = shared_string_cache.popitem(last=False)
                        shared_string_cache_bytes -= sys.getsizeof(oldest)
                    shared_string_cache[index] = value
                    shared_string_cache_bytes += size
                return value

            def xml(member):
                nonlocal total_read
                counter = member_stream(member)
                root = ET.parse(io.BufferedReader(counter)).getroot()
                total_read += counter.bytes_read
                return root
            workbook = xml("xl/workbook.xml")
            relationships = {item.attrib["Id"]: item.attrib["Target"] for item in xml("xl/_rels/workbook.xml.rels")}
            for sheet in workbook.findall(namespace + "sheets/" + namespace + "sheet"):
                check(cancelled)
                reference = sheet.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
                target = relationships.get(reference)
                if not target:
                    raise ValueError("Workbook sheet has no XML relationship")
                member = target.lstrip("/") if target.startswith("/") else "xl/" + target
                counter = member_stream(member)
                row_count, width, rows, dimension, formulas = 0, 0, [], None, 0
                first_values, retained_sample_bytes, sample_closed = None, 0, False
                dictionary_callback = options.get("dictionary_callback")
                dictionary_callback = dictionary_callback if callable(dictionary_callback) else None
                sheet_data = None
                for event, element in ET.iterparse(io.BufferedReader(counter), events=("start", "end")):
                    if event == "start":
                        if element.tag == namespace + "sheetData":
                            sheet_data = element
                        continue
                    if element.tag == namespace + "dimension":
                        dimension = element.attrib.get("ref")
                    if element.tag != namespace + "row":
                        continue
                    # Native structure still inspects every row and cell.
                    # Values beyond the declared sample need no decoding unless
                    # this is a retained dictionary being consumed in full.
                    check(cancelled)
                    decode_values = first_values is None or (len(rows) < maximum_rows and not sample_closed) or dictionary_callback is not None
                    values = {}
                    cells = element.findall(namespace + "c")
                    for cell in cells:
                        letters = re.match(r"[A-Za-z]+", cell.attrib.get("r", "A1"))
                        number = 0
                        for letter in letters[0].upper() if letters else "A":
                            number = number * 26 + ord(letter) - 64
                        width = max(width, number)
                        if cell.attrib.get("t") == "s":
                            index = int(cell.findtext(namespace + "v", default=""))
                            if not 0 <= index < shared_string_count:
                                raise ValueError("Worksheet references an absent shared string")
                            value = shared_string(index) if decode_values else None
                        elif decode_values:
                            if cell.attrib.get("t") == "inlineStr":
                                inline = cell.find(namespace + "is")
                                value = "".join(inline.itertext()) if inline is not None else ""
                            else:
                                value = cell.findtext(namespace + "v", default="")
                        if cell.find(namespace + "f") is not None:
                            formulas += 1
                        if decode_values:
                            values[number - 1] = value
                    if cells:
                        row_count += 1
                        if first_values is None:
                            first_values = values
                        if dictionary_callback is not None:
                            dictionary_callback(sheet.attrib.get("name", member), [values.get(index, "") for index in range(max(values) + 1)])
                        if len(rows) < maximum_rows and not sample_closed:
                            size = sum(len(str(value).encode("utf-8")) for value in values.values())
                            if retained_sample_bytes + size <= maximum_sample_bytes:
                                rows.append(values)
                                retained_sample_bytes += size
                            else:
                                sample_closed = True
                    element.clear()
                    if sheet_data is not None:
                        sheet_data.clear()
                total_read += counter.bytes_read
                fields = fields_from_names([f"column_{index + 1}" for index in range(width)], label + "#" + sheet.attrib.get("name", member), "workbook cell")
                for index, field in enumerate(fields):
                    field["candidate_header"] = first_values.get(index, "") if first_values else ""
                output.append({"label": sheet.attrib.get("name", member), "fields": fields, "row_count": row_count, "evidence_class": "Measured", "schema_complete": True,
                               "schema_completion_method": "all worksheet cell positions inspected", "native_structure": {"dimension": dimension, "formula_cells": formulas,
                                "row_count_scope": "nonempty worksheet rows including titles/headers; no tabular record grain inferred", "header_status": "first nonempty row retained as candidate; publisher dictionary required for meaning"},
                               "sampling": {"scope": "all cells for structure; first rows for displayed values", "rows": len(rows), "complete_record_count": True,
                                            "fields": _samples(fields, rows, storage=storage, mapping_positions=True),
                                            "retained_sample_bytes": retained_sample_bytes, "sample_byte_limit": maximum_sample_bytes}})
    return output, total_read


def file_format(name):
    lower = str(name).lower()
    for suffix in (".csv.gz", ".tsv.gz", ".jsonl.gz", ".ndjson.gz", ".geojson.gz", ".json.gz", ".tar.gz", ".tar.bz2", ".tar.xz", ".csv.bz2", ".tsv.bz2", ".csv.xz", ".txt.gz", ".dbf.gz"):
        if lower.endswith(suffix):
            return suffix[1:]
    return PurePosixPath(lower).suffix.lstrip(".") or "unknown"


def xls_profiles(path, asset, options, budget=None, cancelled=None, name=None):
    """Legacy workbook structure through xlrd's BIFF reader, without conversion."""
    try:
        import xlrd
    except ImportError as error:
        raise ReaderUnavailable("Legacy XLS requires xlrd in the runtime interpreter; install the documented xlrd dependency and resume") from error
    label = str(name or asset["path"])
    content = None
    if hasattr(path, "read"):
        counter = CountingReader(path, budget, cancelled, options.get("emit"), label)
        content = io.BufferedReader(counter).read()
        read_bytes = counter.bytes_read
    else:
        read_bytes = Path(path).stat().st_size
        if budget and not budget.reserve(read_bytes):
            raise ReadAllowanceExhausted("The explicit profile allowance cannot admit this legacy workbook")
        if budget:
            budget.record(read_bytes)
    workbook = xlrd.open_workbook(filename=str(path) if content is None else None, file_contents=content, on_demand=True)
    output = _collection(options, "xls-profiles")
    try:
        for sheet_name in workbook.sheet_names():
            check(cancelled)
            sheet = workbook.sheet_by_name(sheet_name)
            fields = fields_from_names([f"column_{index + 1}" for index in range(sheet.ncols)], label + "#" + sheet_name, "native workbook cell")
            for index, field in enumerate(fields):
                field["candidate_header"] = str(sheet.cell_value(0, index)) if sheet.nrows else ""
            rows, retained_sample_bytes = [], 0
            maximum_sample_bytes = max(1, int(options.get("sample_bytes", 2 * 1024 ** 2)))
            for index in range(min(sheet.nrows, max(1, int(options.get("sample_rows", 1000))))):
                values = sheet.row_values(index)
                size = sum(len(str(value).encode("utf-8")) for value in values)
                if retained_sample_bytes + size > maximum_sample_bytes:
                    break
                rows.append(values)
                retained_sample_bytes += size
            if callable(options.get("dictionary_callback")):
                for index in range(sheet.nrows):
                    check(cancelled)
                    options["dictionary_callback"](sheet_name, sheet.row_values(index))
            output.append({"label": sheet_name, "fields": fields, "row_count": sheet.nrows, "evidence_class": "Measured", "schema_complete": True,
                           "schema_completion_method": "complete BIFF worksheet dimensions and cell columns", "native_structure": {"row_count_scope": "worksheet rows including titles/headers; not unique scientific observations", "header_status": "candidate first row; no meaning inferred"},
                           "sampling": {"scope": "complete workbook structure; prefix cell statistics", "rows": len(rows), "complete_record_count": True, "fields": _samples(fields, rows),
                                        "retained_sample_bytes": retained_sample_bytes, "sample_byte_limit": maximum_sample_bytes}})
            workbook.unload_sheet(sheet_name)
    finally:
        workbook.release_resources()
    return output, read_bytes


def pep_transposed_header(stream, asset, options, budget, cancelled):
    # AFF documents this as transposed headers, with no observation rows.
    # Keep each record verbatim, including the extra repeated header token.
    label = asset["path"]
    counter = CountingReader(stream, budget, cancelled, options.get("emit"), label)
    records = []
    with io.TextIOWrapper(io.BufferedReader(counter), encoding="utf-8-sig",
                          errors="surrogateescape", newline="") as text:
        for record in csv.reader(text, strict=True):
            check(cancelled)
            if not record:
                continue
            if not (len(record) == 2 or record == ["GC.display-label", "Geography", "GC.display-label"]):
                raise ValueError("Unexpected AFF transposed header record layout")
            records.append(record)
    if not records:
        raise ValueError("Missing AFF transposed header records")
    if any(re.search(r"[\udc80-\udcff]", value) for row in records for value in row):
        records = [[value.encode("utf-8", "surrogateescape").decode("latin-1")
                    for value in row] for row in records]
        encoding = "latin-1 byte-preserving fallback"
    else:
        encoding = "utf-8-sig"
    fields = fields_from_names([value for row in records for value in row[::2]], label)
    for field, description in zip(fields, [row[1] for row in records for _ in row[::2]]):
        field["description"] = description
    return [{"fields": fields, "schema_complete": True, "evidence_class": "Measured",
             "row_count": None, "schema_completion_method": "complete AFF transposed header companion",
             "native_structure": {"transposed_header_records": records, "encoding": encoding},
             "sampling": {"scope": "complete metadata companion; no observation rows inspected",
                          "complete_record_count": False}}], counter.bytes_read


def profile_stream(stream, name, asset, options, budget=None, cancelled=None):
    fmt = file_format(name)
    member_asset = {**asset, "path": asset["path"] + "#" + name, "format": fmt}
    bundle = PurePosixPath(asset["path"]).stem
    if options.get("source_row") == 2 and bundle in {
        "PEP_2015_PEPAGESEX", "PEP_2015_PEPANNCHG.ST05",
        "PEP_2015_PEPANNRES", "PEP_2015_PEPCUMCHG.ST05",
    }:
        # The retained AFF README identifies these as notes and packaging
        # documentation, not fixed-width data. Keep their archive references.
        if name in {bundle + ".txt", "aff_download_readme_ann.txt"}:
            return [], 0
        if bundle in {"PEP_2015_PEPANNCHG.ST05", "PEP_2015_PEPCUMCHG.ST05"} and name == bundle + "_metadata.csv":
            return pep_transposed_header(stream, member_asset, options, budget, cancelled)
    if fmt in _DOCUMENT_FORMATS or documentary_name(name):
        return [], 0
    if fmt == "sql" and options.get("source_row") == 46 and PurePosixPath(name).name.lower() in {"database_dump.sql", "postgres_load.sql", "postgres_setup.sql"}:
        from substancenet_census_worker_fbi_sql import profiles
        return profiles(stream, member_asset, options, budget, cancelled)
    if fmt.startswith(("csv", "tsv", "txt", "dat", "asc", "jsonl", "ndjson")):
        value = text_profile(stream, member_asset, options, budget, cancelled, name=name)
        profiles = value.pop("profiles", None)
        return profiles if profiles is not None else [value], value.get("bytes_read", 0)
    if fmt in {"json", "json.gz", "geojson", "geojson.gz"}:
        value = json_profile(stream, member_asset, options, budget, cancelled, name=name)
        return value["profiles"], value["bytes_read"]
    if fmt in {"dbf", "dbf.gz"}:
        value = dbf_profile(stream, member_asset, options, budget, cancelled, name=name)
        return [value], value["bytes_read"]
    if fmt == "shp":
        value = shapefile_profile(stream, member_asset, options, budget, cancelled, name=name)
        return [value], value["bytes_read"]
    if fmt in {"xml", "gml"}:
        value = xml_profile(stream, member_asset, options, budget, cancelled, name=name)
        return [value], value["bytes_read"]
    if fmt in {"xlsx", "xlsm"}:
        return xlsx_profiles(stream, member_asset, options, budget, cancelled, name=name)
    if fmt == "xls":
        return xls_profiles(stream, member_asset, options, budget, cancelled, name=name)
    raise ReaderUnavailable(f"Archive member {name} requires its retained native schema or a {fmt} reader")


def geodatabase_profiles(path, container, asset, options, budget, cancelled):
    """Stage only this ZIP database, accounting for each decoded component."""
    import fiona

    prefix = container + "/"
    decoded = 0
    with tempfile.TemporaryDirectory(prefix="census-gdb-", dir=options.get("workspace")) as temporary:
        database = Path(temporary) / PurePosixPath(container).name
        database.mkdir()
        seen = set()
        with zipfile.ZipFile(path) as archive:
            for member in archive.infolist():
                check(cancelled)
                if member.is_dir() or not member.filename.startswith(prefix):
                    continue
                relative = member.filename[len(prefix):]
                parts = relative.split("/")
                if any(part in {"", ".", ".."} or "\\" in part for part in parts) or relative in seen:
                    raise ValueError("Unsafe or duplicate File Geodatabase component")
                seen.add(relative)
                destination = database.joinpath(*parts)
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as source, destination.open("xb") as target:
                    reader = CountingReader(source, budget, cancelled, options.get("emit"), container)
                    buffer = bytearray(256 * 1024)
                    remaining = member.file_size
                    while remaining:
                        count = reader.readinto(memoryview(buffer)[:remaining])
                        if not count:
                            raise ValueError("Truncated File Geodatabase component")
                        target.write(memoryview(buffer)[:count])
                        remaining -= count
                    decoded += reader.bytes_read
        check(cancelled)
        layers = fiona.listlayers(database)
        if not layers:
            raise ReaderUnavailable("OpenFileGDB returned no native layers")
        output = []
        for layer in layers:
            check(cancelled)
            label = asset["path"] + "#" + container + "#" + layer
            with fiona.open(database, layer=layer, enabled_drivers=["OpenFileGDB"]) as source:
                properties = source.schema["properties"]
                fields = fields_from_names(list(properties), label)
                for field in fields:
                    field["data_type"] = properties[field["name"]]
                output.append({"label": layer, "fields": fields, "row_count": None,
                               "evidence_class": "Measured", "schema_complete": True,
                               "schema_completion_method": "OpenFileGDB native layer schema",
                               "native_structure": {"geometry_type": source.schema["geometry"],
                                                    "crs_wkt": source.crs_wkt or None},
                               "sampling": {"scope": "layer schema metadata only", "complete_record_count": False}})
        return output, decoded


def archive_profile(path, asset, options, budget=None, cancelled=None, checkpoint=None, fingerprint=None):
    """All members are accounted for; completed member receipts survive a pause."""
    entries, profiles, pending, total_read = (_collection(options, "archive-members"), _collection(options, "archive-profiles"), _collection(options, "archive-pending"), 0)
    storage = options.get("storage")
    native_containers = storage.mapping("archive-containers-" + uuid.uuid4().hex) if storage else {}
    fmt = str(asset["format"])

    def inspect(member_name, size, stream_factory, descriptor):
        nonlocal total_read
        check(cancelled)
        entry = {"name": member_name, "size_bytes": size, "size_evidence": "Recorded", "format": file_format(member_name), **descriptor}
        entries.append(entry)
        if storage:
            entry = entries[-1]
        parts = PurePosixPath(member_name).parts
        container_index = next((index for index, part in enumerate(parts) if part.lower().endswith(".gdb")), None)
        if container_index is not None:
            container_name = str(PurePosixPath(*parts[:container_index + 1]))
            container = native_containers.setdefault(container_name, {"name": container_name, "format": "ESRI File Geodatabase", "member_count": 0, "size_bytes": 0})
            container["member_count"] += 1
            container["size_bytes"] += size
            entry.update(native_container=container_name, profile_status="component; see native container status")
            # Internal indexes, freelists and table fragments form one database.
            # Describe every component, but require a container reader rather
            # than inventing an independent table/schema for each fragment.
            return
        member_id = asset["asset_id"] + "#" + member_name
        member_signature = json.dumps([EVIDENCE_VERSION, fingerprint, member_name, size, descriptor], sort_keys=True)
        saved = checkpoint.get("profiles", member_id, member_signature) if checkpoint else None
        if saved is None and member_name in options.get("recorded_members", {}):
            saved = {"profiles": [options["recorded_members"][member_name]], "bytes_read": 0, "schema_complete": True,
                     "method": "exact archive member name in retained native reader descriptor"}
            if checkpoint:
                checkpoint.put("profiles", member_id, member_signature, saved)
        if saved is None or not saved.get("schema_complete"):
            try:
                with stream_factory() as stream:
                    member_profiles, read = profile_stream(stream, member_name, asset, options, budget, cancelled)
                saved = {"profiles": member_profiles, "bytes_read": read, "schema_complete": True}
                if checkpoint:
                    checkpoint.put("profiles", member_id, member_signature, saved)
                total_read += read
            except InterruptedError:
                raise
            except Exception as error:
                raise_memory_error(error)
                entry["profile_status"] = "pending"
                pending.append({"member": member_name, "reason": f"{type(error).__name__}: {error}", "kind": "resource" if isinstance(error, ReadAllowanceExhausted) else "execution"})
                return
        entry["profile_status"] = "native schema complete" if saved["profiles"] else "documentary/format companion described"
        for profile in saved["profiles"]:
            profile = dict(profile)
            profile["label"] = member_name + ("#" + profile["label"] if profile.get("label") else "")
            profile["archive_member"] = member_name
            profile["member_uncompressed_size_bytes"] = size
            profiles.append(profile)

    if fmt == "zip":
        with zipfile.ZipFile(path, allowZip64=True) as archive:
            for member in archive.infolist():
                if not member.is_dir():
                    inspect(member.filename, member.file_size, lambda member=member: archive.open(member),
                            {"compressed_size_bytes": member.compress_size, "crc32": f"{member.CRC:08x}"})
    else:
        # tarfile handles PAX/GNU/ZIP64-equivalent large numeric metadata.
        # Compressed TAR enumeration is inherently sequential and is reported
        # as such; it is never silently replaced by the first header block.
        with tarfile.open(path, mode="r|*") as archive:
            for member in archive:
                check(cancelled)
                if member.isfile():
                    inspect(member.name, member.size, lambda member=member: archive.extractfile(member), {"header_offset": member.offset})
                elif member.issym() or member.islnk():
                    entries.append({"name": member.name, "size_bytes": 0, "format": "archive link", "link_target": member.linkname,
                                    "profile_status": "link metadata preserved; no filesystem extraction performed"})
    for container in native_containers.values():
        name = container["name"]
        member_id = asset["asset_id"] + "#" + name
        signature = json.dumps([EVIDENCE_VERSION, fingerprint, name, "OpenFileGDB"], sort_keys=True)
        saved = checkpoint.get("profiles", member_id, signature) if checkpoint else None
        try:
            if fmt != "zip":
                raise ReaderUnavailable("OpenFileGDB staging currently requires a ZIP archive")
            if not saved or not saved.get("schema_complete"):
                layers, decoded = geodatabase_profiles(path, name, asset, options, budget, cancelled)
                total_read += decoded
                saved = {"profiles": layers, "bytes_read": decoded, "schema_complete": True}
                if checkpoint:
                    checkpoint.put("profiles", member_id, signature, saved)
            container["profile_status"] = "native schema complete"
            for layer in saved["profiles"]:
                profiles.append(dict(layer, label=name + "#" + layer["label"], archive_member=name,
                                     member_uncompressed_size_bytes=container["size_bytes"]))
        except InterruptedError:
            raise
        except Exception as error:
            raise_memory_error(error)
            pending.append({"member": name, "reason": f"{type(error).__name__}: {error}",
                            "kind": "resource" if isinstance(error, ReadAllowanceExhausted) else "execution"})
    containers = _collection(options, "archive-container-list")
    containers.extend(native_containers.values())
    return {"members": entries, "native_containers": containers, "complete_member_inventory": True, "schema_complete": not pending,
            "bytes_read": total_read, "member_profiles": profiles, "pending_members": pending,
            "member_uncompressed_bytes": sum(item["size_bytes"] for item in entries),
            "scope": "complete archive directory and native structures for every payload member",
            "io_accounting": "decoded member bytes; sequential compressed TAR transport traversal is additional" if fmt != "zip" else "decoded member bytes; ZIP central directory metadata is additional"}
