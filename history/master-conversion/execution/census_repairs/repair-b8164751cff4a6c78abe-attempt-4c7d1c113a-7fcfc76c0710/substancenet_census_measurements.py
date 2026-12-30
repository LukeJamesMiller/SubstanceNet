"""Finite, resumable representation measurements derived from census coverage.

Sampling limits limit a measurement, never native evidence or census completion.
Compatible source/format/type-layout groups share representative measurements.
One larger refinement is available for an incomplete/unstable primary. Objects
outside a demonstrated conversion remain in the complete native representation.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from itertools import chain

from substancenet_census_analysis import _bounded_working_set, _workspace, _json_chunks, _memory_failure_text
from substancenet_census_storage import SQLiteStore, read_json
import errno
import hashlib
import json
import math
import os
import sqlite3
import uuid
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit


VERSION = "2026-12-census-measurements-2"


def _identity(prefix, value):
    digest = hashlib.sha256()
    for chunk in _json_chunks(value, compact=False, public=False, ensure_ascii=True):
        digest.update(chunk.encode("utf-8"))
    return prefix + "-" + digest.hexdigest()[:24]


def _local_path(asset):
    for candidate in chain([asset.get("local_path")], asset.get("locations", [])):
        if isinstance(candidate, Mapping):
            candidate = candidate.get("path") or candidate.get("location")
        if candidate and not urlsplit(str(candidate)).scheme and "::" not in str(candidate):
            path = Path(candidate)
            if path.is_file():
                return path
    return None


def _format(name):
    lower = str(name).lower()
    for suffix in (".csv.gz", ".tsv.gz", ".csv.bz2", ".tsv.bz2", ".csv.xz", ".tsv.xz", ".jsonl.gz", ".ndjson.gz"):
        if lower.endswith(suffix):
            return suffix[1:]
    return Path(lower).suffix.lstrip(".")


def _locator(asset, table):
    path = _local_path(asset)
    if path is None:
        return None
    fmt = str(asset.get("format") or _format(path)).lower()
    member = table.get("member_name") or table.get("archive_member")
    label = str(table.get("label") or table.get("name") or table.get("path") or "")
    if isinstance(member, Mapping):
        member = member.get("name") or member.get("path")
    if fmt in {"zip", "tar", "tar.gz", "tar.bz2", "tar.xz"}:
        if not member:
            member = label.split("::", 1)[-1].split("#", 1)[-1]
        if not member or member in {str(path), str(asset.get("path")), path.name}:
            return None
        return {"path": str(path), "container": fmt, "member": str(member), "format": _format(member), "json_container": table.get("json_container") or label}
    if fmt in {"xlsx", "xlsm"}:
        return {"path": str(path), "format": fmt, "sheet": table.get("sheet") or label.split("#")[-1]}
    return {"path": str(path), "format": fmt, "json_container": table.get("json_container") or label}


def native_layout(row, locator, evidence):
    """Classify physical layouts for both new plans and persisted jobs."""
    locator = dict(locator)
    filename = Path(locator.get("member") or locator["path"]).name.lower()
    native_reason = None
    if row == 46 and locator["format"] == "txt" and "#" in (locator.get("json_container") or ""):
        native_reason = "Fixed-width ASR record variants share a payload; a delimited probe cannot measure them independently"
    elif row == 37 and filename.startswith("est") and filename.endswith("all.txt"):
        native_reason = "Headerless fixed-width SAIPE layout requires a positional encoder"
    elif row == 45 and (filename.endswith("2020_2021.csv.sidecar.json") or (
        filename.endswith("2020_2021.csv") and locator.get("json_container") == "request"
        and any(Path(str(item)).name.lower() == filename + ".sidecar.json" for item in evidence)
    )):
        # Legacy jobs bind the sidecar's request object to the CSV's path.
        native_reason = "Request provenance sidecar is retained as JSON metadata, not encoded as an observation table"
    elif (row == 2 and filename == "co-est2020.csv") or (row == 45 and filename.endswith("2020_2021.csv")):
        if any("dictionary.json" in str(item) or ".variables.json" in str(item) for item in evidence):
            native_reason = "Dictionary field list is not a verified full physical CSV header; no subset encoding extrapolation"
    if row == 1 and filename.startswith("national_gcn_") and filename.endswith(".txt"):
        locator["layout_delimiter"] = "|"
    elif row == 33 and filename.startswith("sahie_") and filename.endswith(".txt"):
        locator.update(layout_delimiter="|", header_search=True)
    elif row == 42 and filename.endswith("islandareas.txt"):
        locator.update(layout_delimiter=",", header_search=True)
    elif row == 61 and filename == "county-to-climdivs.txt":
        locator.update(whitespace_layout=True, header_search=True)
    return locator, native_reason


@_bounded_working_set
def build_plan(source_records, settings):
    """Plan only useful representation estimates; share compatible layouts."""
    settings = dict(settings or {})
    first_bytes = int(settings.get("per_file_bytes", 2 * 1024 ** 2))
    first_rows = int(settings.get("max_records", 1000))
    if first_bytes <= 0 or first_rows <= 0:
        raise ValueError("A representation sample must admit positive bytes and records")
    groups, native_retained = {}, []
    supported = {"csv", "tsv", "txt", "csv.gz", "tsv.gz", "csv.bz2", "tsv.bz2", "csv.xz", "tsv.xz", "jsonl", "ndjson", "jsonl.gz", "ndjson.gz", "json", "json.gz", "geojson", "xlsx", "xlsm"}
    for source in source_records:
        row = int(source["row"])
        schemas = {}
        for schema in source.get("schemas", []):
            names, layout = [], []
            for field in schema.get("fields", []):
                names.append(field if isinstance(field, str) else field.get("name"))
                layout.append(["unspecified" if isinstance(field, str) else str(field.get("data_type") or field.get("type") or "unspecified"),
                               None if isinstance(field, str) else field.get("native_format")])
            schemas[schema["schema_id"]] = {"names": names, "layout_id": _identity("ordered-layout", layout)}
        assets = {asset["asset_id"]: {key: asset[key] for key in ("asset_id", "local_path", "locations", "format", "path", "acquired", "size_bytes", "product_id", "sha256") if key in asset}
                  for asset in source.get("assets", [])}
        for table in source.get("tables", []):
            asset = assets.get(table.get("asset_id"))
            if not asset or asset.get("acquired") is False:
                continue
            schema = schemas.get(table.get("schema_id"), {})
            fields = schema.get("names", [])
            retained = {"row": row, "asset_id": asset["asset_id"], "table_id": table.get("table_id"),
                        "source_path": asset.get("path"), "format": asset.get("format"),
                        "representation": "retained native object", "evidence": table.get("evidence", [])}
            locator = _locator(asset, table)
            if not locator:
                native_retained.append({**retained, "reason": "No retained local payload locator; recorded native sizes and schemas are used without reacquisition"})
                continue
            locator, native_reason = native_layout(row, locator, table.get("evidence", []))
            if native_reason:
                native_retained.append({**retained, "schema_id": table.get("schema_id"),
                    "pending_native_evidence": not bool(fields),
                    "reason": native_reason, "encoding_estimate": "Unknown",
                    "next_action": "Use recorded native sizes; retain the schema evidence and original payload"})
                continue
            if locator.get("container") in {"tar.gz", "tar.bz2", "tar.xz"}:
                native_retained.append({**retained,
                    "reason": "A sequentially compressed TAR member cannot be reached within the stated sample read allowance without a retained seek index or extracted local copy",
                    "encoding_estimate": "Unknown", "next_action": "Use a retained extracted part, seek index or saved encoding measurement when available; the original archive's recorded bytes remain in the native master estimate"})
                continue
            if locator["format"] not in supported or locator.get("json_container") == "object metadata":
                native_retained.append({**retained, "reason": "Existing typed/non-tabular native representation is retained; no new encoding is needed for its native master-size estimate"})
                continue
            if not fields:
                native_retained.append({**retained, "reason": "Schema metadata is unfinished", "pending_native_evidence": True})
                continue
            size = table.get("member_uncompressed_size_bytes") or table.get("uncompressed_size_bytes") or table.get("size_bytes")
            if size is None and not locator.get("member") and locator["format"] in {"csv", "tsv", "txt", "jsonl", "ndjson"}:
                size = asset.get("size_bytes")
            if not isinstance(size, int) or isinstance(size, bool) or size < 0:
                size = None
            count = table.get("row_count")
            count_known = type(count) is int and count >= 0 and table.get("row_count_evidence") in {"Recorded", "Measured"}
            if not count_known and size is None:
                native_retained.append({**retained, "reason": "No complete recorded count or decoded size supports full-table encoding extrapolation; its actual native size remains in the master estimate",
                    "encoding_estimate": "Unknown", "next_action": "Use a retained count/decoded-size receipt if available; do not perform a full-record validation only to count this file"})
                continue
            # Evidence paths and variable spellings do not define a different
            # physical layout. We estimate compatible source/format/type layouts
            # together, with an explicit conditional rather than exact claim.
            key = [row, locator["format"], schema["layout_id"], len(fields), table.get("grain"), table.get("representation")]
            group_id = _identity("layout-measurement-group", key)
            if group_id not in groups:
                groups[group_id] = {"group_id": group_id, "row": row, "format": locator["format"], "grain": table.get("grain"),
                    "layout_id": schema["layout_id"], "column_count": len(fields), "schema_fields": {}, "tables": {}, "known_native_bytes": 0,
                    "selection": "One retained table with a supported count/decoded size per compatible source/format/ordered-type-layout/grain group; refine only observed instability or an incomplete record",
                    "applicability": "Conditional encoding-density estimate across the listed compatible layouts. Semantic meanings and exact value distributions may differ; this is not a confidence interval or a universal compression bound."}
            group = groups[group_id]
            group["schema_fields"][table["schema_id"]] = fields
            # Encode shared field names once per schema, on demand. Stream the
            # remaining components with the same separators as _identity.
            if "encoded_names" not in schema:
                schema["encoded_names"] = b"".join(chunk.encode("utf-8") for chunk in
                    _json_chunks(fields, compact=False, public=False, ensure_ascii=True))
            stat = Path(locator["path"]).stat()
            member = {"row": row, "asset_id": asset["asset_id"], "table_id": table.get("table_id"), "schema_id": table.get("schema_id"),
                "product_id": table.get("product_id") or asset.get("product_id"), "source_path": asset.get("path"), "locator": locator,
                "source_sha256": asset.get("sha256"), "row_count": count, "row_count_evidence": table.get("row_count_evidence"),
                "decoded_size_bytes": size, "physical_size_bytes": asset.get("size_bytes"),
                "sampling": {key: table.get("sampling", {}).get(key) for key in ("encoding", "delimiter")}, "evidence": table.get("evidence", [])}
            # Keep the old input identity formula so successful v9 measurements
            # remain reusable when the exact source/table identity is unchanged.
            head = [VERSION, asset["asset_id"], table.get("table_id"), locator, stat.st_size, stat.st_mtime_ns]
            digest = hashlib.sha256()
            digest.update(b"".join(chunk.encode("utf-8") for chunk in
                _json_chunks(head, compact=False, public=False, ensure_ascii=True))[:-1])
            digest.update(b", ")
            digest.update(schema["encoded_names"])
            digest.update(b", ")
            tail = _json_chunks([count, size], compact=False, public=False, ensure_ascii=True)
            next(tail)  # The opening bracket belongs to head.
            for chunk in tail:
                digest.update(chunk.encode("utf-8"))
            member["input_fingerprint"] = "measurement-input-" + digest.hexdigest()[:24]
            group["tables"].setdefault(table["table_id"], member)
            group["known_native_bytes"] += size or 0
    planned = sorted(groups.values(), key=lambda group: (-group["known_native_bytes"], group["row"], group["group_id"]))
    for group in planned:
        group["tables"] = sorted(group["tables"].values(), key=lambda item: (item.get("row_count") is None, -(item.get("decoded_size_bytes") or item.get("physical_size_bytes") or 0), item["table_id"]))
        group["table_count"] = len(group["tables"])
        group["schema_variants"] = len(group["schema_fields"])
        group["primary_table_id"] = group["tables"][0]["table_id"]
        group["field_names"] = group["schema_fields"][group["tables"][0]["schema_id"]]
        group["primary_bytes"], group["primary_records"] = first_bytes, first_rows
        group["refinement_bytes"], group["refinement_records"] = 4 * first_bytes, 4 * first_rows
        group["refinement_rule"] = "Refine only if the primary does not fit a complete record or its two measured chunk densities differ by more than 25%; another partition alone does not require a probe"
        group["plan_fingerprint"] = _identity("metadata-measurement-plan-v3", [[item["input_fingerprint"] for item in group["tables"]], first_bytes, first_rows, group["layout_id"]])
    automatic_bytes, automatic_seconds, automatic_samples = len(planned) * first_bytes * 5, len(planned) * 600, len(planned) * 2
    effective = {"max_bytes": int(settings.get("max_bytes") or automatic_bytes), "max_seconds": float(settings.get("max_seconds") or automatic_seconds),
        "max_samples": int(settings.get("max_samples") or automatic_samples), "per_file_bytes": first_bytes, "max_records": first_rows,
        "refinement_bytes": first_bytes * 4, "refinement_records": first_rows * 4, "temporary_peak_bytes": 32 * first_bytes,
        "python": str(settings.get("python") or sys.executable), "temporary_directory": str(settings.get("temporary_directory") or tempfile.gettempdir()),
        "reserve_bytes": int(settings.get("reserve_bytes", 5_000_000_000)),
        "limit_modes": {key: "explicit" if float(settings.get(key) or 0) > 0 else "automatic"
                        for key in ("max_bytes", "max_seconds", "max_samples")}}
    if any(effective[key] < 0 for key in ("max_bytes", "max_seconds", "max_samples", "reserve_bytes")):
        raise ValueError("Representation allowances cannot be negative")
    return {"version": VERSION, "planning_policy": "metadata-first-compatible-layout-v3", "groups": planned, "native_retained": native_retained,
        "group_count": len(planned), "table_count": sum(group["table_count"] for group in planned), "native_retained_table_count": len(native_retained),
        "automatic_allowance": {"bytes": automatic_bytes, "seconds": automatic_seconds, "samples": automatic_samples}, "configuration": effective,
        "method": "Automatically resolve useful representation estimates by compatible source/format/ordered-type-layout/grain, reusing prior measurements; native sizes are published independently",
        "exhaustion_behavior": "Explicitly restricted or failed measurements remain pending with their existing results; the current census overview remains published"}



PROBE_PROGRAM = r'''
import bz2,csv,gzip,io,json,lzma,math,pathlib,sys,tarfile,zipfile
import xml.etree.ElementTree as ET
import pyarrow as pa
import pyarrow.parquet as pq
r=json.loads(sys.argv[1]) if sys.argv[1].lstrip().startswith('{') else json.loads(pathlib.Path(sys.argv[1]).read_text()); path=pathlib.Path(r['path']); limit=r['max_bytes']
csv.field_size_limit(max(csv.field_size_limit(),limit))
used=0; complete=False; truncated=False; owners=[]; fmt=r['format']; header=[]; rows=[]; json_record_kinds=set(); verified_header_array=False
class LimitReached(Exception): pass
if r.get('container')=='zip':
 archive=zipfile.ZipFile(path); owners.append(archive); stream=archive.open(r['member'])
elif r.get('container','').startswith('tar'):
 if r.get('container') in ('tar.gz','tar.bz2','tar.xz') or str(path).lower().endswith(('.tar.gz','.tar.bz2','.tar.xz','.tgz','.tbz2','.txz')):
  raise ValueError('Sequentially compressed TAR requires a retained seek index or extracted part for a bounded representation sample')
 archive=tarfile.open(path,'r:'); owners.append(archive); stream=archive.extractfile(r['member'])
 if stream is None: raise ValueError('Archive member is not a regular native payload')
else:
 stream=path.open('rb')
if fmt.endswith('.gz'): stream=gzip.GzipFile(fileobj=stream)
elif fmt.endswith('.bz2'): stream=bz2.BZ2File(stream)
elif fmt.endswith('.xz'): stream=lzma.LZMAFile(stream)
def lines():
 global used,complete
 first=True
 while True:
  remaining=limit-used
  if remaining<=0: raise LimitReached()
  value=stream.readline(remaining)
  used+=len(value)
  if used>=limit and value and not value.endswith(b'\n'): raise LimitReached()
  if not value: complete=True; return
  encoding=r.get('encoding') or 'utf-8-sig'
  if encoding.startswith('latin-1 '): encoding='latin-1'
  if not first and encoding.lower().replace('_','-')=='utf-8-sig': encoding='utf-8'
  first=False
  yield value.decode(encoding)
def append(values):
 if len(values)!=len(header): raise ValueError('Native row width differs from the verified schema')
 rows.append(values)
try:
 if fmt in ('xlsx','xlsm'):
  stream.close(); archive=zipfile.ZipFile(path); owners.append(archive)
  ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
  links=ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))
  targets={i.attrib['Id']:i.attrib['Target'] for i in links}
  book=ET.fromstring(archive.read('xl/workbook.xml')); sheets=book.find('m:sheets',ns)
  sheet=next((x for x in sheets if x.attrib.get('name')==r.get('sheet')),None)
  if sheet is None and len(sheets)==1: sheet=sheets[0]
  if sheet is None: raise ValueError('Verified worksheet name was not found')
  target=targets[sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']]
  target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
  # Retain shared-string indexes with the original workbook as required sidecar.
  def cell_value(cell):
   typ=cell.attrib.get('t','n'); value=cell.find('m:v',ns)
   if typ=='inlineStr': return ''.join(t.text or '' for t in cell.findall('.//m:t',ns))
   return json.dumps({'native_type':typ,'native_value':None if value is None else value.text,'formula':None if cell.find('m:f',ns) is None else cell.find('m:f',ns).text},ensure_ascii=False,separators=(',',':'))
  stream=archive.open(target); header=list(r['field_names']); maximum=len(header)
  header=['__native_worksheet_row_number',*header]
  class Counted:
   def read(self,n=-1):
    global used
    n=min(n if n>=0 else 65536,max(0,limit-used))
    if n<=0: raise LimitReached()
    v=stream.read(n); used+=len(v); return v
  for event,node in ET.iterparse(Counted(),events=('end',)):
   if node.tag.endswith('}row'):
    values=['']*maximum
    for cell in node:
     ref=cell.attrib.get('r',''); letters=''.join(c for c in ref if c.isalpha()); col=0
     for c in letters: col=col*26+ord(c.upper())-64
     if 0<col<=maximum: values[col-1]=cell_value(cell)
    if any(values): append([node.attrib.get('r',''),*values])
    node.clear()
    if len(rows)>=r['max_records']: truncated=True; break
  else: complete=True
 elif fmt.startswith(('jsonl','ndjson')):
  header=list(r['field_names'])
  first_record=True
  for line in lines():
   if not line.strip(): continue
   value=json.loads(line)
   if first_record and isinstance(value,list) and value==header:
    verified_header_array=True; first_record=False; continue
   first_record=False
   if isinstance(value,dict):
    json_record_kinds.add('object')
    if any(k not in header for k in value): raise ValueError('Native schema omitted a JSON field')
    append([json.dumps({'present':name in value,'value':value.get(name)},ensure_ascii=False,separators=(',',':')) for name in header])
   elif isinstance(value,list):
    json_record_kinds.add('ordered array')
    if len(value)!=len(header): raise ValueError('Native ordered JSON array width differs from the recorded schema')
    append([json.dumps({'present':True,'value':item},ensure_ascii=False,separators=(',',':')) for item in value])
   elif len(header)==1:
    json_record_kinds.add('scalar')
    append([json.dumps({'present':True,'value':value},ensure_ascii=False,separators=(',',':'))])
   else: raise ValueError('Native JSON scalar does not match the recorded multi-field schema')
   if len(rows)>=r['max_records']: truncated=True; break
 elif fmt in ('json','json.gz','geojson'):
  sys.path.insert(0,r['runtime_directory'])
  from substancenet_census_readers import _json_records
  class CountedJSON(io.RawIOBase):
   def readable(self): return True
   def readinto(self,b):
    global used
    amount=min(len(b),limit-used)
    if amount<=0: raise LimitReached()
    value=stream.read(amount); used+=len(value); b[:len(value)]=value; return len(value)
  text=io.TextIOWrapper(io.BufferedReader(CountedJSON()),encoding='utf-8-sig')
  header=list(r['field_names'])
  for container,value in _json_records(text):
   if container!=r.get('json_container'): continue
   if not isinstance(value,dict): value={'$value':value}
   if any(k not in header for k in value): raise ValueError('Native schema omitted a JSON field')
   append([json.dumps({'present':name in value,'value':value.get(name)},ensure_ascii=False,separators=(',',':')) for name in header])
   if len(rows)>=r['max_records']: truncated=True; break
  else: complete=True
 else:
  text=lines()
  delimiter=r.get('layout_delimiter') or r.get('delimiter') or ('\t' if fmt.startswith('tsv') else ',')
  def records():
   if r.get('whitespace_layout'): return (line.split() for line in text)
   return csv.reader(text,delimiter=delimiter,strict=True)
  if r.get('header_search'):
   # Preamble prose need not itself be valid CSV. Match the entire ordered
   # schema (including duplicate or empty names) before parsing any data.
   for line in text:
    try:
     values=line.split() if r.get('whitespace_layout') else next(csv.reader([line],delimiter=delimiter,strict=True))
    except csv.Error:
     continue
    if values==r['field_names']: header=values; break
   reader=records()
  else:
   reader=records()
   for values in reader:
    if values: header=values; break
  if header!=r['field_names']: raise ValueError('Payload header differs from the recorded complete native schema within the bounded sample')
  for values in reader:
   if not values: continue
   append(values)
   if len(rows)>=r['max_records']: truncated=True; break
except LimitReached: truncated=True
finally:
 stream.close()
 for owner in owners: owner.close()
if not header: raise ValueError('No complete native header in the measurement')
if not rows and not complete: raise ValueError('No complete native record fits the measurement allowance')
names=['field_'+str(i).zfill(6) for i in range(len(header))]
schema=pa.schema([(name,pa.string()) for name in names],metadata={b'source_field_names':json.dumps(header,ensure_ascii=False).encode(),b'native_format':fmt.encode(),b'native_json_record_kinds':json.dumps(sorted(json_record_kinds)).encode(),b'verified_header_array':json.dumps(verified_header_array).encode()})
def encode(part,name):
 table=pa.Table.from_arrays([pa.array([v[i] for v in part],type=pa.string()) for i in range(len(header))],schema=schema)
 dest=pathlib.Path(r['directory'])/name
 pq.write_table(table,dest,compression='zstd',row_group_size=max(1,min(r['max_records'],len(part))),use_dictionary=True)
 return dest.stat().st_size
empty=encode([],'empty.parquet'); full=encode(rows,'sample.parquet'); halves=[]; middle=max(1,len(rows)//2)
for index,part in enumerate((rows[:middle],rows[middle:])):
 if part:
  size=encode(part,'chunk_'+str(index)+'.parquet')
  halves.append({'records':len(part),'bytes':size,'payload_bytes_per_record':max(0,size-empty)/len(part)})
print(json.dumps({'sample_rows':len(rows),'sample_input_bytes':used,'sample_encoded_bytes':full,'empty_schema_bytes':empty,'column_count':len(header),'source_field_names':header,'native_json_record_kinds':sorted(json_record_kinds),'verified_header_array':verified_header_array,'payload_bytes_per_record':max(0,full-empty)/max(1,len(rows)),'chunk_statistics':halves,'complete_input':bool(complete and not truncated),'codec':'zstd','dictionary_encoding':True,'native_format':fmt,'row_group_size':max(1,min(r['max_records'],len(rows)))}))
'''


def _prediction(table, samples):
    exact = next((s for s in samples if s["table_id"] == table["table_id"] and s.get("complete_input")), None)
    if exact:
        return {"table_id": table["table_id"], "asset_id": table["asset_id"], "row": table["row"], "evidence_label": "Measured", "low_bytes": exact["sample_encoded_bytes"], "high_bytes": exact["sample_encoded_bytes"], "basis": "Complete native table measured", "measurement_ids": [exact["measurement_id"]]}
    count = table.get("row_count")
    counts_known = isinstance(count, int) and not isinstance(count, bool) and count >= 0 and table.get("row_count_evidence") in {"Measured", "Recorded"}
    nonempty = [s for s in samples if s.get("sample_rows", 0)]
    if not nonempty:
        return {"table_id": table["table_id"], "asset_id": table["asset_id"], "row": table["row"], "evidence_label": "Unknown", "low_bytes": None, "high_bytes": None, "basis": "No nonempty measured representative", "native_fallback": True}
    overhead = max(s["empty_schema_bytes"] for s in nonempty)
    if counts_known:
        densities = [v for s in nonempty for v in [s["payload_bytes_per_record"], *[c["payload_bytes_per_record"] for c in s.get("chunk_statistics", [])]]]
        partitions = math.ceil(count / max(s["sample_rows"] for s in nonempty)) if count else 1
        low, high = math.ceil(overhead * partitions + min(densities) * count), math.ceil(overhead * partitions + max(densities) * count)
        basis = "Recorded complete table count multiplied by measured compatible source/format/type-layout row densities"
    elif isinstance(table.get("decoded_size_bytes"), int):
        ratios = [s["sample_encoded_bytes"] / s["sample_input_bytes"] for s in nonempty if s.get("sample_input_bytes", 0)]
        low = max(overhead, math.ceil(table["decoded_size_bytes"] * min(ratios)))
        high = max(overhead, math.ceil(table["decoded_size_bytes"] * max(ratios)))
        basis = "Known decoded table bytes multiplied by measured compatible source/format/type-layout encoding density; header/partition overhead included in density"
    else:
        return {"table_id": table["table_id"], "asset_id": table["asset_id"], "row": table["row"], "evidence_label": "Unknown", "low_bytes": None, "high_bytes": None, "basis": "Neither complete row count nor decoded table bytes is supported; compressed-container size is not substituted", "next_action": "Retain the native object in the all-information master; an all-Parquet construction would require a full count/decoded-size pass for this table", "native_fallback": True, "measurement_ids": [s["measurement_id"] for s in nonempty]}
    return {"table_id": table["table_id"], "asset_id": table["asset_id"], "row": table["row"], "evidence_label": "Estimated", "low_bytes": low, "high_bytes": high, "basis": basis, "measurement_ids": [s["measurement_id"] for s in nonempty], "uncertainty": "Conditional compatible-layout density scenario; variable meanings/value distributions may differ. This is not a confidence interval or unconditional bound"}


@_bounded_working_set
def execute_plan(plan, run_probe, atomic_json, issue, now, emit=None, cancelled=None):
    config = plan["configuration"]
    temporary_root = Path(config["temporary_directory"])
    temporary_root.mkdir(parents=True, exist_ok=True)
    checkpoint = temporary_root / "representation-groups.json"
    workspace = _workspace()
    receipt_store = SQLiteStore(temporary_root / "representation-groups.sqlite3")
    receipt_metadata = receipt_store.mapping("metadata")
    receipts = receipt_store.mapping(VERSION)
    if not receipt_metadata.get("legacy_imported"):
        if checkpoint.is_file():
            saved = read_json(checkpoint, store=workspace.store, name=workspace.name("legacy-measurement-receipts"))
            if saved.get("version") == VERSION:
                for identity, receipt in saved.get("groups", {}).items():
                    if identity not in receipts:
                        receipts[identity] = receipt
        receipt_metadata["legacy_imported"] = True
        receipt_store.commit()

    def save_receipts():
        # SQLite commits each completed sample/group. The small JSON locator is
        # readable without repeatedly rewriting every earlier prediction.
        receipt_store.commit()
        atomic_json(checkpoint, {"version": VERSION, "updated_utc": now(),
            "receipt_database": "representation-groups.sqlite3", "groups_saved": len(receipts)})
    started = time.monotonic(); deadline = started + config["max_seconds"]
    allowance = {**config, "version": VERSION, "planned_groups": plan["group_count"], "planned_tables": plan["table_count"], "native_retained_tables": plan["native_retained_table_count"], "automatic_allowance": plan["automatic_allowance"], "input_bytes_used": 0, "samples_attempted": 0, "samples_measured": 0, "groups_completed": 0, "groups_pending": 0, "cached_groups": 0, "refinement_passes": 0, "elapsed_seconds": 0.0, "pending": [], "scope": plan["method"], "native_retained": plan["native_retained"], "exhaustion_behavior": plan["exhaustion_behavior"]}
    measurements = workspace.sequence(prefix="measurements")
    predictions = workspace.sequence(prefix="representation-predictions")
    issues = workspace.sequence(prefix="measurement-issues")
    allowance["pending"] = workspace.sequence(prefix="pending-measurement-groups")

    def publish_progress(message, group=None, table=None, operation="representation measurements"):
        if emit is None:
            return
        live = {key: allowance[key] for key in ("max_bytes", "max_seconds", "max_samples", "per_file_bytes", "max_records", "refinement_bytes", "refinement_records", "temporary_peak_bytes", "planned_groups", "planned_tables", "input_bytes_used", "samples_attempted", "samples_measured", "groups_completed", "cached_groups", "refinement_passes")}
        live.update(groups_pending=plan["group_count"] - allowance["groups_completed"],
                    elapsed_seconds=round(time.monotonic() - started, 3),
                    remaining_input_bytes=max(0, config["max_bytes"] - allowance["input_bytes_used"]),
                    limits_resolved=True)
        details = {"stage": "E", "operation": operation, "done": allowance["groups_completed"],
                   "total": plan["group_count"], "unit": "measurement groups", "probe_allowance": live}
        if group is not None:
            details["row"] = group["row"]
        if table is not None:
            details["artifact"] = table["source_path"]
        emit(message, **details)

    publish_progress("Resolved targeted representation measurement plan", operation="measurement plan")
    # A new grouping policy must not invalidate successful measurements of the
    # same unchanged input. Index their immutable receipts once, then reuse them
    # even when their old group ID was based on an evidence-specific schema ID.
    available_samples = {}
    for old_receipt in receipts.values():
        for sample in old_receipt.get("measurements", []):
            fingerprint = sample.get("input_fingerprint")
            if fingerprint and sample.get("status") == "measured":
                available_samples.setdefault(fingerprint, []).append(sample)
    def needs_new_probe(group):
        receipt = receipts.get(group["group_id"], {})
        if receipt.get("plan_fingerprint") == group["plan_fingerprint"] and receipt.get("complete"):
            return False
        samples = [sample for table in group["tables"] for sample in available_samples.get(table["input_fingerprint"], [])]
        if not samples:
            return True
        primary = next((sample for sample in samples if sample.get("pass") == "primary"), samples[0])
        densities = [chunk["payload_bytes_per_record"] for chunk in primary.get("chunk_statistics", [])]
        unstable = bool(densities and max(densities) > max(1e-12, min(densities)) * 1.25)
        return unstable and not any(sample.get("pass") == "refinement" for sample in samples)
    needs_interpreter = any(needs_new_probe(group) for group in plan["groups"])
    interpreter_error = None
    if needs_interpreter:
        try:
            check = subprocess.run([config["python"], "-c", "import pyarrow,pyarrow.parquet"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=30)
            if check.returncode:
                if _memory_failure_text(check.stderr):
                    raise MemoryError("Representation interpreter exhausted its assigned memory: " + check.stderr[-1500:].strip())
                interpreter_error = check.stderr[-1500:].strip()
        except (OSError, subprocess.TimeoutExpired) as error:
            if isinstance(error, OSError) and error.errno == errno.ENOMEM:
                raise MemoryError("Representation interpreter could not be admitted to memory") from error
            interpreter_error = str(error)
    for group in plan["groups"]:
        if cancelled and cancelled(): raise InterruptedError("Census representation measurements interrupted")
        receipt = receipts.get(group["group_id"], {})
        if receipt.get("plan_fingerprint") != group["plan_fingerprint"]: receipt = {}
        if receipt.get("complete"):
            measurements.extend(receipt["measurements"]); predictions.extend(receipt["predictions"])
            allowance["groups_completed"] += 1; allowance["cached_groups"] += 1
            publish_progress("Reused a completed representation measurement group", group, group["tables"][0], "cached measurement group")
            continue
        samples = list(receipt.get("measurements", []))
        if not samples:
            seen_samples = set()
            for table in group["tables"]:
                for existing in available_samples.get(table["input_fingerprint"], []):
                    identity = existing.get("measurement_id")
                    if identity in seen_samples:
                        continue
                    seen_samples.add(identity)
                    sample = dict(existing)
                    sample["prior_group_id"] = sample.get("group_id")
                    sample["group_id"] = group["group_id"]
                    sample["reused_input_measurement"] = True
                    samples.append(sample)
            if samples and not any(sample.get("pass") == "primary" for sample in samples):
                samples[0] = {**samples[0], "prior_pass": samples[0].get("pass"), "pass": "primary"}
        pending = None
        primary = group["tables"][0]
        primary_sample = next((s for s in samples if s.get("pass") == "primary"), None)
        tasks = [("primary", primary, group["primary_bytes"], group["primary_records"], 120)] if primary_sample is None else []
        needs_refinement = False
        if primary_sample:
            densities = [c["payload_bytes_per_record"] for c in primary_sample.get("chunk_statistics", [])]
            needs_refinement |= bool(densities and max(densities) > max(1e-12, min(densities)) * 1.25)
        if not tasks and needs_refinement and not any(s.get("pass") == "refinement" for s in samples):
            tasks.append(("refinement", group["tables"][-1] if len(group["tables"]) > 1 else primary, group["refinement_bytes"], group["refinement_records"], 480))
        if interpreter_error and tasks:
            pending = {"row": group["row"], "group_id": group["group_id"], "kind": "execution", "reason": "Existing Parquet interpreter cannot run measurements: " + interpreter_error}
        primary_failure = None
        while tasks and pending is None:
            label, table, max_bytes, max_records, seconds = tasks.pop(0)
            if isinstance(table.get("decoded_size_bytes"), int):
                max_bytes = min(max_bytes, table["decoded_size_bytes"] + 1)
            if config["max_bytes"] - allowance["input_bytes_used"] < max_bytes or allowance["samples_attempted"] >= config["max_samples"] or time.monotonic() >= deadline:
                pending = {"row": group["row"], "group_id": group["group_id"], "kind": "resource", "reason": "The explicit finite probe allowance is exhausted before the remaining measurement", "next_action": "Resume; successful group/sample receipts are retained. Increase an explicit smaller allowance if it cannot admit one sample"}
                break
            if shutil.disk_usage(temporary_root).free < config["reserve_bytes"] + config["temporary_peak_bytes"]:
                pending = {"row": group["row"], "group_id": group["group_id"], "kind": "resource", "reason": "Insufficient free temporary space above the retained disk reserve", "next_action": "Provide free working space and resume without deleting census receipts"}
                break
            publish_progress("Measuring source/schema representation group", group, table, label + " representation measurement")
            allowance["samples_attempted"] += 1
            if label == "refinement": allowance["refinement_passes"] += 1
            with tempfile.TemporaryDirectory(prefix="census-probe-", dir=temporary_root) as directory:
                request = {**table["locator"], "directory": directory, "runtime_directory": str(Path(__file__).parent), "max_bytes": max_bytes, "max_records": max_records, "field_names": group.get("schema_fields", {}).get(table.get("schema_id"), group["field_names"]), "encoding": table["sampling"].get("encoding") or "utf-8-sig", "delimiter": table["sampling"].get("delimiter")}
                try:
                    request_path = Path(directory) / "request.json"
                    atomic_json(request_path, request)
                    result = run_probe([config["python"], "-c", PROBE_PROGRAM, str(request_path)], cancelled, min(deadline, time.monotonic() + seconds))
                    allowance["input_bytes_used"] += int(result["sample_input_bytes"])
                    if result.get("complete_input") and isinstance(table.get("row_count"), int) and result["sample_rows"] != table["row_count"]:
                        raise ValueError("Complete measurement disagrees with recorded native row count")
                    sample = {"measurement_id": _identity("measurement", [table["input_fingerprint"], label, max_bytes, max_records]), "group_id": group["group_id"], "status": "measured", "pass": label, "row": table["row"], "asset_id": table["asset_id"], "table_id": table["table_id"], "source_path": table["source_path"], "input_fingerprint": table["input_fingerprint"], "measurement_date": now(), "native_row_count": table["row_count"], "native_row_count_evidence": table["row_count_evidence"], "evidence_label": "Measured", "group_applicability": group.get("applicability"), "information_preservation": "All sampled cell spellings or JSON presence/value states retained; workbook native types/formulas retained with the original shared-string sidecar. Originals remain retained.", **result}
                    samples.append(sample); allowance["samples_measured"] += 1
                    publish_progress("Completed a representation measurement sample", group, table, label + " sample complete")
                    if label == "primary":
                        densities = [c["payload_bytes_per_record"] for c in result.get("chunk_statistics", [])]
                        refine = bool(densities and max(densities) > max(1e-12, min(densities)) * 1.25)
                        if refine and not any(s.get("pass") == "refinement" for s in samples):
                            tasks.append(("refinement", group["tables"][-1] if len(group["tables"]) > 1 else primary, group["refinement_bytes"], group["refinement_records"], 480))
                except InterruptedError: raise
                except (OSError, ValueError, RuntimeError, TimeoutError) as error:
                    if isinstance(error, OSError) and error.errno == errno.ENOMEM:
                        raise MemoryError("Representation measurement exceeded available memory") from error
                    allowance["input_bytes_used"] += max_bytes
                    if label == "primary" and "No complete native record fits" in str(error):
                        primary_failure = str(error)
                        publish_progress("Primary measurement needs its larger refinement: " + str(error), group, table, "refinement queued")
                        tasks.append(("refinement", primary, group["refinement_bytes"], group["refinement_records"], 480))
                    else:
                        pending = {"row": group["row"], "group_id": group["group_id"], "table_id": table["table_id"], "kind": "resource" if isinstance(error, TimeoutError) and time.monotonic() >= deadline else "execution", "reason": str(error), "next_action": "Repair the recorded conversion failure and resume the unfinished measurement"}
            receipts[group["group_id"]] = {"plan_fingerprint": group["plan_fingerprint"], "complete": False, "measurements": samples}
            save_receipts()
        if pending is not None:
            allowance["pending"].append(pending)
            publish_progress("Representation measurement pending: " + pending["reason"], group, primary, "unfinished representation measurement")
            issues.append(issue(pending["kind"], pending["reason"], pending.get("next_action", "Repair the existing measurement environment and resume"), [group["group_id"]], group["row"], severity="error" if pending["kind"] == "execution" else "pending", code="unfinished_representation_measurement"))
            measurements.extend(samples)
            continue
        group_predictions = workspace.sequence((_prediction(table, samples) for table in group["tables"]), "group-predictions")
        for sample in samples:
            prediction = next((p for p in group_predictions if p["table_id"] == sample["table_id"]), None)
            if prediction and prediction.get("low_bytes") is not None:
                sample.update(scenario_low_bytes=prediction["low_bytes"], scenario_high_bytes=prediction["high_bytes"], scenario_evidence_label=prediction["evidence_label"])
        receipts[group["group_id"]] = {"plan_fingerprint": group["plan_fingerprint"], "complete": True, "measurements": samples, "predictions": group_predictions, "primary_failure_refined": primary_failure}
        save_receipts()
        measurements.extend(samples); predictions.extend(group_predictions); allowance["groups_completed"] += 1
        publish_progress("Completed a representation measurement group", group, primary, "measurement group complete")
    allowance["groups_pending"] = plan["group_count"] - allowance["groups_completed"]
    allowance["complete"] = not allowance["groups_pending"]
    allowance["elapsed_seconds"] = round(time.monotonic() - started, 3)
    allowance["remaining_input_bytes"] = max(0, config["max_bytes"] - allowance["input_bytes_used"])
    allowance["predictions"] = predictions
    allowance["tables_with_estimated_encoding"] = sum(p.get("low_bytes") is not None for p in predictions)
    allowance["tables_retained_native_without_extrapolation"] = sum(p.get("native_fallback", False) for p in predictions)
    allowance["rows_with_pending_measurements"] = sorted({entry["row"] for entry in allowance["pending"]})
    publish_progress("Representation measurement queue checkpoint saved", operation="measurement queue checkpoint")
    receipt_store.close()
    return measurements, allowance, issues


JOB_VERSION = "2026-12-census-measurement-jobs-1"


def _plain_job(value):
    if isinstance(value, Mapping):
        return {key: _plain_job(item) for key, item in value.items()}
    if isinstance(value, (str, bytes)) or value is None:
        return value
    if isinstance(value, (list, tuple)) or hasattr(value, "__len__") and hasattr(value, "__getitem__") and not isinstance(value, (int, float, bool)):
        return [_plain_job(item) for item in value]
    return value


def _process_identity(pid):
    try:
        fields = Path(f"/proc/{int(pid)}/stat").read_text().rsplit(")", 1)[1].split()
        return None if fields[0] == "Z" else fields[19]
    except (OSError, ValueError, IndexError):
        return None


class MeasurementLedger:
    """Coarse cross-process sample/disk reservations; memory belongs to the parent."""
    def __init__(self, path, epoch):
        self.path, self.epoch = Path(path), str(epoch)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(str(self.path), timeout=30)
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute("PRAGMA synchronous=FULL")
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS budgets(epoch TEXT PRIMARY KEY, configuration TEXT NOT NULL,
                revision INTEGER NOT NULL DEFAULT 1, started REAL, input_bytes INTEGER NOT NULL DEFAULT 0,
                samples_attempted INTEGER NOT NULL DEFAULT 0, samples_measured INTEGER NOT NULL DEFAULT 0,
                automatic_extensions INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS leases(lease_id TEXT PRIMARY KEY, epoch TEXT NOT NULL, work_id TEXT NOT NULL,
                pid INTEGER NOT NULL, process_identity TEXT, disk_bytes INTEGER NOT NULL, sample_bytes INTEGER NOT NULL DEFAULT 0);
        """)
        self.connection.commit()

    def close(self):
        self.connection.close()

    def configure(self, configuration):
        configuration = _plain_job(configuration)
        encoded = json.dumps(configuration, sort_keys=True, separators=(",", ":"))
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            row = self.connection.execute("SELECT configuration,revision FROM budgets WHERE epoch=?", (self.epoch,)).fetchone()
            if row is None:
                self.connection.execute("INSERT INTO budgets(epoch,configuration) VALUES (?,?)", (self.epoch, encoded))
            elif json.loads(row[0]) != configuration:
                self.connection.execute("UPDATE budgets SET configuration=?,revision=revision+1 WHERE epoch=?", (encoded, self.epoch))
            self.connection.commit()
        except BaseException:
            self.connection.rollback()
            raise
        return self.snapshot()

    def _recover(self):
        for lease, epoch, pid, identity, amount in self.connection.execute("SELECT lease_id,epoch,pid,process_identity,sample_bytes FROM leases").fetchall():
            if _process_identity(pid) == identity and identity is not None:
                continue
            # A killed conversion cannot report exactly how many bytes it read.
            # Charge its finite reservation rather than silently reset a cap.
            if amount:
                self.connection.execute("UPDATE budgets SET input_bytes=input_bytes+? WHERE epoch=?", (amount, epoch))
            self.connection.execute("DELETE FROM leases WHERE lease_id=?", (lease,))

    def _row(self):
        row = self.connection.execute("SELECT configuration,revision,started,input_bytes,samples_attempted,samples_measured,automatic_extensions FROM budgets WHERE epoch=?", (self.epoch,)).fetchone()
        if row is None:
            raise ValueError("Measurement budget epoch has not been prepared")
        return {"configuration": json.loads(row[0]), "configuration_revision": row[1], "started_monotonic": row[2],
                "input_bytes_used": row[3], "samples_attempted": row[4], "samples_measured": row[5], "automatic_extensions": row[6]}

    def _snapshot(self):
        result = self._row()
        reserved, disk, active = self.connection.execute("SELECT COALESCE(SUM(sample_bytes),0),COALESCE(SUM(disk_bytes),0),COUNT(*) FROM leases WHERE epoch=?", (self.epoch,)).fetchone()
        result.update(input_bytes_reserved=reserved, temporary_bytes_reserved=disk, active_groups=active,
                      elapsed_seconds=max(0.0, time.monotonic() - result["started_monotonic"]) if result["started_monotonic"] is not None else 0.0,
                      budget_epoch=self.epoch)
        result["remaining_input_bytes"] = max(0, int(result["configuration"]["max_bytes"]) - result["input_bytes_used"] - reserved)
        return result

    def snapshot(self):
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            self._recover()
            result = self._snapshot()
            self.connection.commit()
            return result
        except BaseException:
            self.connection.rollback()
            raise

    def claim_disk(self, lease_id, work_id, temporary_root, amount):
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            self._recover()
            config = self._row()["configuration"]
            reserved = self.connection.execute("SELECT COALESCE(SUM(disk_bytes),0) FROM leases").fetchone()[0]
            free = shutil.disk_usage(temporary_root).free
            if free < int(config.get("reserve_bytes", 0)) + reserved + amount:
                self.connection.commit()
                return {"granted": False, "reason_class": "temporary_disk", "reason": "Temporary space is not available above the configured reserve and active measurement reservations", "retry_after_active_work": bool(reserved)}
            self.connection.execute("INSERT INTO leases VALUES (?,?,?,?,?,?,0)", (lease_id, self.epoch, work_id, os.getpid(), _process_identity(os.getpid()), int(amount)))
            self.connection.commit()
            return {"granted": True}
        except BaseException:
            self.connection.rollback()
            raise

    def reserve_sample(self, lease_id, amount, seconds, allow_automatic_extension=False):
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            self._recover()
            state = self._snapshot()
            config = dict(state["configuration"])
            modes = config.get("limit_modes", {})
            elapsed = state["elapsed_seconds"]
            requests = {"max_bytes": state["input_bytes_used"] + state["input_bytes_reserved"] + int(amount),
                        "max_samples": state["samples_attempted"] + 1,
                        "max_seconds": elapsed + float(seconds)}
            extensions = 0
            for key in ("max_bytes", "max_samples", "max_seconds"):
                # A time scope only needs to be extended when no admitted time
                # remains; a sample is otherwise stopped at the current deadline.
                exhausted = elapsed >= config[key] if key == "max_seconds" else requests[key] > config[key]
                if not exhausted:
                    continue
                if modes.get(key) == "automatic" and allow_automatic_extension:
                    config[key] = requests[key]
                    extensions += 1
                    continue
                temporary = key == "max_bytes" and bool(state["input_bytes_reserved"]) and state["input_bytes_used"] + amount <= config[key]
                self.connection.commit()
                return {"granted": False, "reason_class": "reserved_capacity" if temporary else "measurement_allowance",
                        "reason": f"The {'explicit owner' if modes.get(key) == 'explicit' else 'derived plan'} {key} allowance cannot admit the next finite measurement sample",
                        "limit": key, "retry_after_active_work": temporary, "budget": state}
            if self.connection.execute("SELECT 1 FROM leases WHERE lease_id=? AND epoch=?", (lease_id, self.epoch)).fetchone() is None:
                raise ValueError("Measurement sample has no admitted temporary-space lease")
            started = state["started_monotonic"] if state["started_monotonic"] is not None else time.monotonic()
            self.connection.execute("UPDATE budgets SET configuration=?,started=?,samples_attempted=samples_attempted+1,automatic_extensions=automatic_extensions+? WHERE epoch=?", (json.dumps(config, sort_keys=True), started, extensions, self.epoch))
            self.connection.execute("UPDATE leases SET sample_bytes=? WHERE lease_id=?", (int(amount), lease_id))
            self.connection.commit()
            return {"granted": True, "deadline": min(started + config["max_seconds"], time.monotonic() + seconds), "automatic_extensions": extensions}
        except BaseException:
            self.connection.rollback()
            raise

    def settle_sample(self, lease_id, actual_bytes=None, measured=False):
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            row = self.connection.execute("SELECT sample_bytes FROM leases WHERE lease_id=? AND epoch=?", (lease_id, self.epoch)).fetchone()
            if row is not None:
                reserved = int(row[0])
                actual = reserved if actual_bytes is None else max(0, int(actual_bytes))
                self.connection.execute("UPDATE budgets SET input_bytes=input_bytes+?,samples_measured=samples_measured+? WHERE epoch=?", (actual, int(bool(measured)), self.epoch))
                self.connection.execute("UPDATE leases SET sample_bytes=0 WHERE lease_id=?", (lease_id,))
            self.connection.commit()
        except BaseException:
            self.connection.rollback()
            raise

    def release(self, lease_id):
        self.settle_sample(lease_id)
        self.connection.execute("DELETE FROM leases WHERE lease_id=?", (lease_id,))
        self.connection.commit()


def _job_configuration(plan, updates=None):
    config = _plain_job(plan["configuration"])
    if updates:
        config.update({key: value for key, value in updates.items() if key in {"max_bytes", "max_samples", "max_seconds", "reserve_bytes", "limit_modes"}})
    automatic = plan.get("automatic_allowance", {})
    modes = dict(config.get("limit_modes", {}))
    for key, fallback in (("max_bytes", "bytes"), ("max_samples", "samples"), ("max_seconds", "seconds")):
        if updates and key in updates:
            modes[key] = "explicit" if float(updates[key]) > 0 else "automatic"
        if not config.get(key):
            config[key] = automatic.get(fallback, 0)
        if float(config[key]) < 0:
            raise ValueError("Representation allowances cannot be negative")
        modes.setdefault(key, "automatic")
    if int(config.get("reserve_bytes", 0)) < 0:
        raise ValueError("Temporary reserve cannot be negative")
    config["limit_modes"] = modes
    return config


def _read_job_json(path, default=None):
    path = Path(path)
    if not path.is_file():
        return {} if default is None else default
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def _group_status_path(receipt_path):
    return Path(str(receipt_path) + ".status.json")


def _write_group_receipt(receipt_path, receipt):
    """Commit predictions separately; status stays small for active supervision."""
    from substancenet_census_analysis import _atomic_json
    receipt_path = Path(receipt_path)
    receipt = dict(receipt)
    if "predictions" in receipt:
        values = receipt.pop("predictions")
        destination = receipt_path.with_suffix(".predictions.jsonl")
        handle, temporary = tempfile.mkstemp(prefix="." + destination.name, dir=destination.parent)
        digest, count = hashlib.sha256(), 0
        try:
            with os.fdopen(handle, "wb") as stream:
                for prediction in values:
                    encoded = (json.dumps(_plain_job(prediction), ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
                    stream.write(encoded)
                    digest.update(encoded)
                    count += 1
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise
        receipt.update(predictions_file=str(destination), prediction_records=count, prediction_sha256=digest.hexdigest(),
                       prediction_bytes=destination.stat().st_size)
    _atomic_json(receipt_path, receipt, public=False)
    keys = ("version", "group_id", "work_id", "row", "plan_fingerprint", "state", "complete", "attempted", "attempts",
            "reason", "pending", "binding_revision", "budget_configuration_revision", "pid", "process_identity", "updated_utc",
            "reused_from_v11", "reused_input_measurement", "recovered_utc", "prediction_records", "prediction_sha256", "prediction_bytes", "predictions_file", "last_attempt")
    status = {key: receipt[key] for key in keys if key in receipt}
    status.update(receipt_path=str(receipt_path), saved_measurements=len(receipt.get("measurements", [])))
    _atomic_json(_group_status_path(receipt_path), status, public=False)
    return receipt


def _read_group_status(receipt_path):
    status = _read_job_json(_group_status_path(receipt_path))
    return status or _read_job_json(receipt_path)


def _completed_group_outputs_current(receipt):
    if not receipt.get("complete"):
        return False
    if not receipt.get("predictions_file"):
        return "predictions" in receipt
    try:
        path = Path(receipt["predictions_file"])
        return path.is_file() and path.stat().st_size == receipt.get("prediction_bytes")
    except OSError:
        return False


def _group_predictions(receipt):
    if receipt.get("predictions_file"):
        with Path(receipt["predictions_file"]).open(encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    yield json.loads(line)
    else:
        yield from receipt.get("predictions", [])


def _next_group_pass(group, receipt):
    samples = receipt.get("measurements", [])
    primary = next((sample for sample in samples if sample.get("pass") == "primary"), None)
    refinement = next((sample for sample in samples if sample.get("pass") == "refinement"), None)
    if refinement is not None:
        return None
    if primary is None:
        return "refinement" if receipt.get("primary_failure") else "primary"
    densities = [chunk["payload_bytes_per_record"] for chunk in primary.get("chunk_statistics", [])]
    return "refinement" if densities and max(densities) > max(1e-12, min(densities)) * 1.25 else None


def prepare_group_jobs(plan, workspace=None, *, run_id=None):
    """Expose coarse resumable jobs; perform no conversion or interpreter probe."""
    from substancenet_census_analysis import _atomic_json, _now
    root = Path(workspace or plan["configuration"]["temporary_directory"]).resolve()
    root.mkdir(parents=True, exist_ok=True)
    jobs_directory, results_directory = root / "measurement-jobs", root / "measurement-results"
    jobs_directory.mkdir(exist_ok=True)
    results_directory.mkdir(exist_ok=True)
    manifest_path = root / "measurement-jobs.json"
    previous_manifest = _read_job_json(manifest_path)
    epoch = str(run_id or previous_manifest.get("budget_epoch") or uuid.uuid4().hex)
    ledger_path = root / "measurement-admission.sqlite3"
    configuration = _job_configuration(plan)
    ledger = MeasurementLedger(ledger_path, epoch)
    try:
        existing = ledger.connection.execute("SELECT configuration FROM budgets WHERE epoch=?", (epoch,)).fetchone()
        # Preparing the same launch again must not reset live owner overrides,
        # accounted work, or explicitly reported automatic retry extensions.
        if existing is None:
            ledger.configure(configuration)
        else:
            configuration = json.loads(existing[0])
    finally:
        ledger.close()
    old_store = SQLiteStore(root / "representation-groups.sqlite3")
    old_receipts = old_store.mapping(VERSION)
    legacy_path = root / "representation-groups.json"
    if not old_receipts and legacy_path.is_file():
        legacy = read_json(legacy_path, store=old_store, name="v12-legacy-representation-import")
        if legacy.get("version") == VERSION:
            for identity, receipt in legacy.get("groups", {}).items():
                old_receipts[identity] = receipt
            old_store.commit()
    available_samples = defaultdict(list)
    for receipt in old_receipts.values():
        for sample in receipt.get("measurements", []):
            if sample.get("status") == "measured" and sample.get("input_fingerprint"):
                available_samples[sample["input_fingerprint"]].append(_plain_job(sample))
    # Current job receipts also seed changed groupings by exact input identity.
    for receipt_path in results_directory.glob("*.json"):
        if receipt_path.name.endswith(".status.json"):
            continue
        for sample in _read_job_json(receipt_path).get("measurements", []):
            if sample.get("status") == "measured" and sample.get("input_fingerprint"):
                available_samples[sample["input_fingerprint"]].append(sample)
    descriptors = []
    try:
        for group in plan["groups"]:
            identifier = group["group_id"]
            work_id = "measurement:" + identifier
            receipt_path = results_directory / (identifier + ".json")
            saved = _read_job_json(receipt_path)
            if saved.get("complete") and not _completed_group_outputs_current(saved):
                saved.update(state="pending", complete=False, reason="Saved predictions are unavailable; successful samples remain reusable")
                saved = _write_group_receipt(receipt_path, saved)
            if saved.get("plan_fingerprint") != group["plan_fingerprint"]:
                legacy = old_receipts.get(identifier, {})
                if legacy.get("plan_fingerprint") == group["plan_fingerprint"] and legacy.get("complete"):
                    saved = {"version": JOB_VERSION, "group_id": identifier, "work_id": work_id, "row": group["row"],
                        "plan_fingerprint": group["plan_fingerprint"], "state": "completed", "complete": True,
                        "attempted": True, "attempts": 0, "measurements": legacy.get("measurements", []), "predictions": legacy.get("predictions", []),
                        "reused_from_v11": True, "updated_utc": _now()}
                else:
                    samples, seen = [], set()
                    for table in group["tables"]:
                        for sample in available_samples.get(table["input_fingerprint"], []):
                            if sample.get("measurement_id") not in seen:
                                seen.add(sample.get("measurement_id"))
                                samples.append({**sample, "prior_group_id": sample.get("group_id"), "group_id": identifier, "reused_input_measurement": True})
                    saved = {"version": JOB_VERSION, "group_id": identifier, "work_id": work_id, "row": group["row"],
                        "plan_fingerprint": group["plan_fingerprint"], "state": "pending", "complete": False,
                        "attempted": False, "attempts": 0, "measurements": samples, "updated_utc": _now()}
                    if samples and _next_group_pass(group, saved) is None:
                        saved.update(state="completed", complete=True, predictions=[_prediction(table, samples) for table in group["tables"]], reused_input_measurement=True)
                saved = _write_group_receipt(receipt_path, saved)
            elif not _group_status_path(receipt_path).is_file():
                saved = _write_group_receipt(receipt_path, saved)
            job_signature = _identity("measurement-job", [group["plan_fingerprint"], epoch, configuration])
            job_path = jobs_directory / (identifier + "-" + job_signature.rsplit("-", 1)[-1] + ".json")
            if not job_path.exists():
                _atomic_json(job_path, {"version": JOB_VERSION, "group": group, "configuration": configuration,
                    "work_id": work_id, "input_signature": group["plan_fingerprint"], "receipt_path": str(receipt_path),
                    "ledger_path": str(ledger_path), "budget_epoch": epoch, "temporary_directory": str(root)}, public=False)
            descriptors.append({"work_id": work_id, "group_id": identifier, "row": group["row"], "stage": "E",
                "operation": "representation measurement", "module": "substancenet_census_worker_measurement", "function": "run_group_job",
                "task_argument": str(job_path), "job_path": str(job_path), "receipt_path": str(receipt_path), "result_path": str(receipt_path),
                "input_signature": group["plan_fingerprint"], "state": saved.get("state", "pending"),
                "memory_estimate_bytes": max(512 * 1024**2, 32 * int(group["refinement_bytes"])),
                "temporary_peak_bytes": int(configuration["temporary_peak_bytes"])})
        manifest = {"version": JOB_VERSION, "manifest_path": str(manifest_path), "budget_epoch": epoch, "ledger_path": str(ledger_path),
            "configuration": configuration, "automatic_allowance": plan["automatic_allowance"], "groups": descriptors,
            "planned_groups": plan["group_count"], "planned_tables": plan["table_count"], "native_retained_tables": plan["native_retained_table_count"],
            "updated_utc": _now(), "method": "Independent admitted group jobs; completed samples and groups are durable across repairs and relaunches"}
        _atomic_json(manifest_path, manifest, public=False)
        return manifest
    finally:
        old_store.close()


def reconfigure_measurement_budget(manifest_path, effective_configuration):
    from substancenet_census_analysis import _atomic_json
    manifest = _read_job_json(manifest_path)
    ledger = MeasurementLedger(manifest["ledger_path"], manifest["budget_epoch"])
    try:
        current = ledger.snapshot()["configuration"]
        configuration = _job_configuration({"configuration": current, "automatic_allowance": manifest["automatic_allowance"]}, effective_configuration)
        result = ledger.configure(configuration)
        manifest["configuration"] = configuration
        _atomic_json(manifest_path, manifest, public=False)
        return result
    finally:
        ledger.close()


def recover_measurement_jobs(manifest_path):
    from substancenet_census_analysis import _atomic_json, _now
    manifest = _read_job_json(manifest_path)
    ledger = MeasurementLedger(manifest["ledger_path"], manifest["budget_epoch"])
    try:
        ledger.snapshot()  # Recover conservative sample charges and disk leases.
    finally:
        ledger.close()
    for job in manifest["groups"]:
        receipt = _read_job_json(job["receipt_path"])
        identity = _process_identity(receipt.get("pid", -1))
        if receipt.get("state") == "running" and (identity is None or identity != receipt.get("process_identity")):
            receipt.update(state="pending", complete=False, reason="Previous measurement worker ended before a final group receipt; completed samples are retained", recovered_utc=_now())
            _write_group_receipt(job["receipt_path"], receipt)
    return measurement_snapshot(manifest_path)


def measurement_snapshot(manifest_path):
    manifest = _read_job_json(manifest_path)
    ledger = MeasurementLedger(manifest["ledger_path"], manifest["budget_epoch"])
    try:
        budget = ledger.snapshot()
    finally:
        ledger.close()
    counts = {state: 0 for state in ("pending", "running", "completed", "failed", "blocked")}
    unfinished, attempted, reused, result_revisions = [], 0, 0, []
    for job in manifest["groups"]:
        receipt = _read_group_status(job["receipt_path"])
        state = receipt.get("state", "pending")
        state = "completed" if receipt.get("complete") else state if state in counts else "pending"
        counts[state] += 1
        result_revisions.append([job["work_id"], job["input_signature"], state, receipt.get("updated_utc"),
                                 receipt.get("saved_measurements"), receipt.get("prediction_sha256")])
        attempted += bool(receipt.get("attempted"))
        reused += bool(receipt.get("reused_from_v11") or receipt.get("reused_input_measurement"))
        if state != "completed":
            unfinished.append({"work_id": job["work_id"], "group_id": job["group_id"], "row": job["row"], "state": state,
                               "attempted": bool(receipt.get("attempted")), "reason": receipt.get("reason"), "receipt_path": job["receipt_path"],
                               "pending": receipt.get("pending"), "binding_revision": receipt.get("binding_revision")})
    return {**budget, "planned_groups": manifest["planned_groups"], "planned_tables": manifest["planned_tables"],
            "groups_completed": counts["completed"], "groups_pending": manifest["planned_groups"] - counts["completed"],
            "groups_unattempted": sum(not item["attempted"] for item in unfinished), "groups_attempted": attempted,
            "groups_running": counts["running"], "groups_failed": counts["failed"], "groups_blocked": counts["blocked"],
            "groups_resumable_pending": counts["pending"], "cached_groups": reused, "pending": unfinished,
            "complete": counts["completed"] == manifest["planned_groups"],
            "measurement_result_revision": _identity("measurement-results", result_revisions)}


@_bounded_working_set
def collect_group_results(plan, manifest_path=None, issue=None, now=None):
    """Collect saved evidence only; no measurement subprocess is launched here."""
    from substancenet_census_analysis import _issue, _now
    issue, now = issue or _issue, now or _now
    manifest_path = Path(manifest_path or Path(plan["configuration"]["temporary_directory"]) / "measurement-jobs.json")
    manifest = _read_job_json(manifest_path)
    snapshot = measurement_snapshot(manifest_path)
    workspace = _workspace()
    measurements = workspace.sequence(prefix="measurements")
    predictions = workspace.sequence(prefix="representation-predictions")
    issues = workspace.sequence(prefix="measurement-issues")
    pending = workspace.sequence(prefix="pending-measurement-groups")
    for job in manifest["groups"]:
        receipt = _read_job_json(job["receipt_path"])
        measurements.extend(receipt.get("measurements", []))
        if receipt.get("complete"):
            predictions.extend(_group_predictions(receipt))
            continue
        state = receipt.get("state", "pending")
        item = {"row": job["row"], "group_id": job["group_id"], "work_id": job["work_id"], "state": state,
            "attempted": bool(receipt.get("attempted")), "kind": "execution" if state == "failed" else "resource" if state == "blocked" else "pending",
            "reason": receipt.get("reason") or "Measurement group has not completed", "evidence": [job["receipt_path"]],
            "next_action": "Apply a checked repair to this failed group" if state == "failed" else "Resume this unfinished group when its recorded dependency or allowance permits"}
        pending.append(item)
        if state in {"failed", "blocked"}:
            issues.append(issue(item["kind"], item["reason"], item["next_action"], item["evidence"], job["row"],
                                severity="error" if state == "failed" else "pending", code="unfinished_representation_measurement"))
    allowance = {**snapshot["configuration"], **{key: value for key, value in snapshot.items() if key not in {"configuration", "pending"}},
        "version": VERSION, "automatic_allowance": plan["automatic_allowance"], "native_retained_tables": plan["native_retained_table_count"],
        "scope": plan["method"], "native_retained": plan["native_retained"], "exhaustion_behavior": plan["exhaustion_behavior"],
        "pending": pending, "predictions": predictions, "refinement_passes": sum(sample.get("pass") == "refinement" for sample in measurements),
        "tables_with_estimated_encoding": sum(item.get("low_bytes") is not None for item in predictions),
        "tables_retained_native_without_extrapolation": sum(item.get("native_fallback", False) for item in predictions),
        "rows_with_pending_measurements": sorted({item["row"] for item in pending}), "collected_utc": now()}
    return measurements, allowance, issues
