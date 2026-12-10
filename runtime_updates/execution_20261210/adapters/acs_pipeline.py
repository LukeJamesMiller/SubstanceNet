#!/usr/bin/env python3
"""Finite ACS acquisition and native county readers for the missing editions.

2017–2020 use Census sequence files. 2021–2023 use table-based files.
Already published 2016 and 2024 editions are not processed again. Estimates,
margins of error, pooled periods, identifiers and literal source markers remain
distinct; none is converted to a point estimate for an individual year.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack, contextmanager
import csv
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import gzip
import hashlib
import http.client
from html.parser import HTMLParser
import importlib
import inspect
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
import tarfile
import tempfile
import time
from urllib.parse import unquote, urlsplit
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
import xml.etree.ElementTree as ET
from zipfile import ZIP_STORED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import source_pipeline as common
from cms_fcc_pipeline import split_original

VERSION = "2026-12-acs-native-1"
BASE = "https://www2.census.gov/programs-surveys/acs/summary_file/"
FIRST, LAST = 2017, 2023
BUFFER = 4 * 1024 * 1024
MIN_FREE = 5_000_000_000
FILE_LIMIT = 24_000_000_000
AGENT = "SubstanceNet-collector (research dataset; University of Missouri-Kansas City)"


def now():
    return datetime.now(timezone.utc).isoformat()


class ChildLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        raw = dict(attrs).get("href", "")
        parsed = urlsplit(raw)
        name = unquote(parsed.path)
        if not parsed.scheme and not parsed.netloc and not parsed.query and not parsed.fragment and name not in ("", ".", "..", "../") and "/" not in name.rstrip("/"):
            self.links.add(name)


def saved_links(repository, relative):
    path = repository / "collection_records/acs-summary-file/listings" / relative / "index.html"
    if not path.is_file():
        raise ValueError(f"Saved ACS directory listing is unavailable: {relative}")
    parser = ChildLinks()
    parser.feed(path.read_text(encoding="latin-1"))
    return parser.links


def edition_items(repository, year):
    """Resolve exact publisher child names from the existing saved listings."""
    if year not in range(FIRST, LAST + 1):
        raise ValueError("ACS recipe is limited to missing 2017–2023 editions.")
    if year <= 2020:
        directory = f"{year}/data/5_year_entire_sf/"
        names = saved_links(repository, directory)
        data_names = [name for name in names if re.fullmatch(r"All_Geographies_Not_Tracts_Block_Groups\.(?:tar(?:\.gz)?|zip)", name)]
        if len(data_names) != 1:
            raise ValueError(f"ACS {year} county-containing archive is missing or ambiguous.")
        geography = f"{year}_ACS_Geography_Files.zip"
        template = f"{year}_5yr_Summary_FileTemplates.zip"
        if geography not in names or template not in saved_links(repository, f"{year}/data/"):
            raise ValueError(f"ACS {year} geography or template companion is absent from its listing.")
        values = [("data", directory + data_names[0]), ("geography", directory + geography), ("templates", f"{year}/data/" + template)]
    else:
        directory = f"{year}/table-based-SF/"
        if "5YRData.zip" not in saved_links(repository, directory + "data/5YRData/"):
            raise ValueError(f"ACS {year} national table archive is absent from its listing.")
        documentation = saved_links(repository, directory + "documentation/")
        geography, shells = f"Geos{year}5YR.txt", f"ACS{year}5YR_Table_Shells.txt"
        if not {geography, shells} <= documentation:
            raise ValueError(f"ACS {year} geography or table shells are absent from its listing.")
        values = [("data", directory + "data/5YRData/5YRData.zip"), ("geography", directory + "documentation/" + geography),
                  ("shells", directory + "documentation/" + shells)]
    return [dict(year=year, role=role, source_address=BASE + relative, file_name=Path(relative).name,
                 listed_in="collection_records/acs-summary-file/listings/" + relative.rpartition("/")[0] + "/index.html")
            for role, relative in values]


def build_tasks(repository, snapshot, work_root, runtime_path):
    repository, work_root, runtime_path = map(lambda path: Path(path).resolve(), (repository, work_root, runtime_path))
    row_manifest = repository / "snapshots" / snapshot / "row_47/manifest.json"
    manifest = common.read(row_manifest) if row_manifest.exists() else {}
    registered = {entry["source_address"] for entry in manifest.get("external_originals", {}).values()}
    tasks, publication_paths, gaps = [], {}, []
    for year in range(FIRST, LAST + 1):
        try:
            items = edition_items(repository, year)
        except ValueError as error:
            gaps.append(str(error))
            continue
        addresses = {item["source_address"] for item in items}
        if addresses <= registered:
            continue
        if addresses.intersection(registered):
            gaps.append(f"ACS {year}: partial prior publication needs a targeted manifest merge; existing originals are retained.")
            continue
        workspace = work_root / "source-workflows" / snapshot / f"acs-{year}"
        prepare, integrate = f"acs-{year}-prepare", f"acs-{year}-import"
        tasks.append(dict(id=prepare, description=f"Collect and publish ACS {year - 4}–{year} native originals",
                          argv=["{python}", str(runtime_path / "adapters/acs_pipeline.py"), "prepare", "--repo", str(repository),
                                "--snapshot", snapshot, "--workspace", str(workspace), "--work-root", str(work_root), "--year", str(year)],
                          cwd=str(workspace), resources=["host:census"], timeout_seconds=14400, resumable=True,
                          reserve_bytes=32_000_000_000, outputs=[str(workspace / "complete.json")], revision=VERSION))
        tasks.append(dict(id=integrate, description=f"Register ACS {year - 4}–{year} native originals and county reader metadata",
                          argv=["{python}", str(runtime_path / "adapters/source_pipeline.py"), "integrate", "--repo", str(repository),
                                "--snapshot", snapshot, "--workspace", str(workspace / "integration"), "--candidate", str(workspace / "package")],
                          cwd=str(workspace), dependencies=[prepare], writes_checkout=True, timeout_seconds=600, resumable=True,
                          outputs=[str(workspace / "integration/complete.json")], revision=VERSION))
        publication_paths[integrate] = [f"snapshots/{snapshot}/row_47", f"snapshots/{snapshot}/manifest.json"]
    gaps.append("ACS: preserve the already collected 2015 inputs; no pre-2017 reconstruction is required. The saved inventory does not contain a 2025 edition.")
    return dict(tasks=tasks, publication_paths=publication_paths, gaps=gaps)


def summarize_acs(repository, snapshot="first-2025-12"):
    """Summarize registered native coverage using manifests/listings only.

    This does not open, hash, reconstruct, or fetch any original or derived data.
    Published baseline counts reuse the existing validation outcome; the function
    checks their registered inventory counts rather than revalidating their cells.
    """
    repository = Path(repository).resolve()
    path = repository / "snapshots" / snapshot / "row_47/manifest.json"
    manifest = common.read(path) if path.is_file() else {}
    files = set(manifest.get("files", {}))
    addresses = {entry.get("source_address") for entry in manifest.get("external_originals", {}).values()}
    expected_addresses, missing_inventory = set(), []
    for year in range(FIRST, LAST + 1):
        try:
            expected_addresses.update(item["source_address"] for item in edition_items(repository, year))
        except ValueError as error:
            missing_inventory.append(str(error))
    registered = len(expected_addresses.intersection(addresses))
    expected = 3 * (LAST - FIRST + 1)
    estimates = {name.removesuffix("/e.csv.gz") for name in files
                 if re.fullmatch(r"2012-2016/[a-z]{2}/[0-9]{4}/e\.csv\.gz", name)}
    margins = {name.removesuffix("/m.csv.gz") for name in files
               if re.fullmatch(r"2012-2016/[a-z]{2}/[0-9]{4}/m\.csv\.gz", name)}
    paired_count = len(estimates.intersection(margins))
    table_count = sum(name.startswith("2020-2024/") and name.endswith("/county.parquet") for name in files)
    baseline_ready = paired_count == 6344 and table_count == 1199
    reading_present = {year for year in range(FIRST, LAST + 1) if f"native-originals/{year}/reading.json" in files}
    missing_readers = sorted(set(range(FIRST, LAST + 1)) - reading_present)
    remaining = expected - registered
    closed = not remaining and not missing_inventory and not missing_readers and baseline_ready
    detail = (f"{registered}/{expected} native originals for the 2017–2023 editions are registered; "
              f"{len(reading_present)}/7 native county-reader descriptors are registered. "
              f"Previously validated 2016 sequence pairs: {paired_count}/6344; 2024 county tables: {table_count}/1199. "
              "Five-year pooled periods and estimates/margins remain separate. "
              "The saved inventory has no 2025 edition. Unpublished 2015 staging is not unfinished study-period work.")
    return dict(state="Complete with limitations" if closed else "In progress", detail=detail,
                registered=registered, expected=expected, remaining=remaining,
                reader_editions_registered=len(reading_present), reader_editions_remaining=missing_readers,
                existing_editions_ready=baseline_ready, baseline_2016_sequence_pairs=paired_count,
                baseline_2024_county_tables=table_count, inventory_issues=missing_inventory)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def acquire(args, item):
    directory = args.workspace / "originals"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / item["file_name"]
    receipt_path = path.with_name(path.name + ".receipt.json")
    record = common.read(receipt_path) if receipt_path.exists() else {}
    if record:
        if item.get("source_address") and record.get("source_address") != item["source_address"]:
            raise ValueError("Existing ACS transfer belongs to a different source address.")
        if record.get("status") == "complete" and path.exists() and path.stat().st_size == record["file_bytes"]:
            return path, record
        if record.get("source_address") != item["source_address"]:
            raise ValueError("Existing ACS partial belongs to a different source address.")
    staged = Path.home() / "substancenet-release-staging" / args.snapshot / "acs-summary-file" / str(args.year) / path.name
    staged_sidecar = staged.with_name(staged.name + ".sidecar.json")
    if staged.is_file() and staged_sidecar.is_file():
        prior = common.read(staged_sidecar)
        if prior.get("source_address") != item["source_address"] or staged.stat().st_size != prior.get("file_bytes"):
            raise ValueError("Existing staged ACS input does not match its source receipt.")
        try:
            os.link(staged, path)
        except OSError:
            shutil.copyfile(staged, path)
        record = dict(prior, status="complete", reused_existing_transfer=True)
        common.save(receipt_path, record)
        return path, record
    temporary = path.with_name(path.name + ".partial")
    record.update(item)
    record.setdefault("started_utc", now())
    forced_restart = False
    for attempt in range(3):
        remaining_cooldown = record.get("retry_after_epoch", 0) - time.time()
        while remaining_cooldown > 0:
            print(f"ACS {args.year}: publisher cooldown, {remaining_cooldown:.0f}s remaining", flush=True)
            time.sleep(min(30, remaining_cooldown))
            remaining_cooldown = record.get("retry_after_epoch", 0) - time.time()
        prior_headers = record.get("response_headers", {})
        etag = prior_headers.get("ETag", "")
        validator = etag if etag and not etag.startswith("W/") else prior_headers.get("Last-Modified")
        offset = temporary.stat().st_size if temporary.exists() and validator and not forced_restart else 0
        headers = {"User-Agent": AGENT, "Accept-Encoding": "identity"}
        if offset:
            headers.update(Range=f"bytes={offset}-", **{"If-Range": validator})
        record.update(status="started", attempt_started_utc=now(), resumed_from_byte=offset,
                      attempts_total=record.get("attempts_total", 0) + 1)
        common.save(receipt_path, record)
        checksum, size, last = hashlib.sha256(), offset, time.monotonic()
        try:
            with build_opener(NoRedirect()).open(Request(item["source_address"], headers=headers), timeout=120) as response:
                if response.status not in (200, 206):
                    raise ValueError("ACS original request returned an unexpected status.")
                if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                    raise ValueError("ACS content encoding does not support byte-preserving range resumption.")
                mode = "wb"
                if response.status == 206:
                    content_range = re.fullmatch(r"bytes ([0-9]+)-([0-9]+)/([0-9]+)", response.headers.get("Content-Range", ""))
                    if not offset or not content_range or int(content_range.group(1)) != offset:
                        raise ValueError("ACS Content-Range does not match the saved partial offset.")
                    start, end, expected = map(int, content_range.groups())
                    if not start <= end < expected:
                        raise ValueError("ACS Content-Range is inconsistent.")
                    advertised = response.headers.get("Content-Length")
                    if advertised is not None and int(advertised) != end - start + 1:
                        raise ValueError("ACS range Content-Length is inconsistent.")
                    current_validator = response.headers.get("ETag") if etag and not etag.startswith("W/") else response.headers.get("Last-Modified")
                    if current_validator is not None and current_validator != validator:
                        raise ValueError("ACS validator changed in a partial response.")
                    # Hash the incomplete prefix once only when actually resuming it.
                    with temporary.open("rb") as prefix:
                        for block in iter(lambda: prefix.read(BUFFER), b""):
                            checksum.update(block)
                    mode = "ab"
                else:
                    # A server may ignore Range. Start a full response from byte zero;
                    # never append HTTP 200 bytes to a saved partial.
                    size = 0
                    expected = int(response.headers["Content-Length"]) if response.headers.get("Content-Length") else None
                if expected is not None and not 0 < expected <= FILE_LIMIT:
                    raise ValueError("ACS original exceeds its declared size bound.")
                if expected is not None and shutil.disk_usage(directory).free < 2 * expected - size + MIN_FREE:
                    raise RuntimeError("Insufficient processing space for this ACS original and its Release parts.")
                record["response_headers"] = {key: response.headers[key] for key in
                    ("ETag", "Last-Modified", "Content-Length", "Content-Range", "Accept-Ranges") if response.headers.get(key) is not None}
                record["expected_file_bytes"] = expected
                record["transfer_mode"] = "resumed" if response.status == 206 else "restart_after_ignored_range" if offset else "full_response"
                common.save(receipt_path, record)
                with temporary.open(mode) as stream:
                    while block := response.read(BUFFER):
                        size += len(block)
                        if size > FILE_LIMIT or shutil.disk_usage(directory).free < MIN_FREE + len(block):
                            raise RuntimeError("ACS transfer reached its storage reserve.")
                        if mode == "wb" and size == len(block) and block.lstrip().lower().startswith((b"<!doctype html", b"<html")):
                            raise ValueError("ACS returned an HTML page instead of an original.")
                        stream.write(block)
                        checksum.update(block)
                        if time.monotonic() - last >= 30:
                            print(f"ACS {args.year}: {path.name} {size:,} bytes", flush=True)
                            last = time.monotonic()
                if not size or (expected is not None and size != expected):
                    raise http.client.IncompleteRead(b"", max(0, (expected or 1) - size))
            temporary.replace(path)
            record.update(status="complete", file_bytes=size, sha256=checksum.hexdigest(), retrieved_utc=now())
            record.pop("retry_after_epoch", None)
            common.save(receipt_path, record)
            return path, record
        except Exception as error:
            record.update(status="failed", error=type(error).__name__,
                          partial_bytes=temporary.stat().st_size if temporary.exists() else 0, failed_utc=now())
            retry = isinstance(error, (TimeoutError, ConnectionError, URLError, http.client.IncompleteRead, http.client.RemoteDisconnected))
            if isinstance(error, HTTPError):
                record["http_status"] = error.code
                retry = error.code in (408, 429, 500, 502, 503, 504)
                if error.code == 416 and offset:
                    forced_restart = True
                    retry = True
                if error.headers.get("Retry-After"):
                    raw = error.headers["Retry-After"]
                    try:
                        record["retry_after_epoch"] = time.time() + int(raw) if raw.isdigit() else parsedate_to_datetime(raw).timestamp()
                    except (ValueError, TypeError, OverflowError):
                        record["retry_after_epoch"] = time.time() + 60
            common.save(receipt_path, record)
            if not retry or attempt == 2:
                raise
            delay = 2 ** (attempt + 1)
            print(f"ACS {args.year}: transient {type(error).__name__}; retry {attempt + 1}/2 in {delay}s", flush=True)
            time.sleep(delay)


class ArchiveMemberSlice(io.RawIOBase):
    """Seek within a stored ZIP member without scanning its compressed children."""
    def __init__(self, path, offset, size):
        super().__init__()
        self.source = Path(path).open("rb")
        self.offset, self.size, self.position = offset, size, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        if whence not in (io.SEEK_SET, io.SEEK_CUR, io.SEEK_END):
            raise ValueError("Invalid seek origin for an ACS archive member.")
        position = offset + (0 if whence == io.SEEK_SET else self.position if whence == io.SEEK_CUR else self.size)
        if position < 0:
            raise ValueError("Negative seek position for an ACS archive member.")
        self.position = position
        return position

    def read(self, size=-1):
        remaining = max(0, self.size - self.position)
        size = remaining if size is None or size < 0 else min(size, remaining)
        self.source.seek(self.offset + self.position)
        data = self.source.read(size)
        self.position += len(data)
        return data

    def close(self):
        self.source.close()
        super().close()


def stored_zip_member(path, archive, name):
    """Open the publisher's uncompressed outer member as a bounded byte view."""
    entry = archive.getinfo(name)
    if entry.compress_type != ZIP_STORED or entry.compress_size != entry.file_size:
        raise ValueError(f"ACS nested sequence ZIP is not a stored outer member: {name}")
    # Let ZipFile validate the local header, name, encryption and overlaps. Do not
    # seek through ZipExtFile: even stored members would be reread to reach EOF.
    with archive.open(name):
        pass
    with Path(path).open("rb") as stream:
        stream.seek(entry.header_offset)
        header = stream.read(30)
    if len(header) != 30 or header[:4] != b"PK\x03\x04":
        raise ValueError(f"ACS nested sequence ZIP has an invalid local header: {name}")
    name_bytes, extra_bytes = struct.unpack_from("<HH", header, 26)
    return ArchiveMemberSlice(path, entry.header_offset + 30 + name_bytes + extra_bytes, entry.file_size)


@contextmanager
def archive_members(path, nested_sequences=False):
    """Read directories and selected members without extracting an archive.

    2017 uses a TAR of state ZIPs; 2018–2020 store those ZIPs in an outer ZIP.
    Nested source names use ``outer.zip!inner.txt`` to retain both member names.
    """
    path = Path(path)
    with ExitStack() as stack:
        if path.suffix.lower() == ".zip":
            archive = stack.enter_context(ZipFile(path))
            names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
            if len(names) != len(set(names)):
                raise ValueError("ACS ZIP repeats a member name.")
            opener = archive.open
            nested_opener = lambda name: stored_zip_member(path, archive, name)
        else:
            archive = stack.enter_context(tarfile.open(path, "r:*"))
            members = {}
            for member in archive:
                if member.isfile():
                    if member.name in members:
                        raise ValueError("ACS TAR repeats a member name.")
                    members[member.name] = member
            names = list(members)
            opener = lambda name: archive.extractfile(members[name])
            nested_opener = opener
        if not names or any(Path(name).is_absolute() or ".." in Path(name).parts for name in names):
            raise ValueError("ACS archive has an empty or unsafe member directory.")
        nested_members = {}
        if nested_sequences:
            for name in names:
                if not re.search(r"(?:^|/)[^/]+_All_Geographies_Not_Tracts_Block_Groups\.zip$", name, re.I):
                    continue
                raw = stack.enter_context(nested_opener(name))
                nested = stack.enter_context(ZipFile(raw))
                entries = [entry.filename for entry in nested.infolist() if not entry.is_dir()]
                if not entries or len(entries) != len(set(entries)) or any(
                        Path(entry).is_absolute() or ".." in Path(entry).parts for entry in entries):
                    raise ValueError(f"ACS nested ZIP has an empty, repeated or unsafe member directory: {name}")
                for entry in entries:
                    nested_members[f"{name}!{entry}"] = (nested, entry)

        def open_member(name):
            if name in nested_members:
                nested, member = nested_members[name]
                return nested.open(member)
            return opener(name)

        yield names + list(nested_members), open_member


def sequence_member_index(names, year):
    """Require one native E/M pair per jurisdiction/sequence in the same archive."""
    result, pairs, scopes = {}, {}, {}
    for name in names:
        scope, _, member = name.rpartition("!")
        match = re.search(rf"(?:^|/)([em]){year}5([a-z]{{2}})([0-9]{{4}})000\.txt$", member, re.I)
        if not match:
            continue
        kind, state, sequence = match.groups()
        kind, state = kind.lower(), state.lower()
        key = state, sequence
        kinds = pairs.setdefault(key, set())
        if kind in kinds:
            raise ValueError(f"ACS sequence archive repeats a native {kind} member for {state}/{sequence}: {name}")
        if key in scopes and scopes[key] != scope:
            raise ValueError(f"ACS sequence estimate/margin members occur in different nested archives: {state}/{sequence}")
        scopes[key] = scope
        kinds.add(kind)
        result[name] = kind, state, sequence
    missing = [f"{state}/{sequence}: missing {''.join(sorted({'e', 'm'} - kinds))}"
               for (state, sequence), kinds in pairs.items() if kinds != {"e", "m"}]
    if not pairs or missing:
        detail = "; ".join(missing[:5]) if missing else f"no {year} five-year sequence text members; sample members: {names[:5]!r}"
        raise ValueError(f"ACS sequence archive lacks paired estimate/margin members: {detail}")
    return result


def archive_profile(path, year, role):
    """Check archive directory and a representative header; no full CRC audit."""
    if Path(path).suffix.lower() not in {".zip", ".tar", ".gz"}:
        with Path(path).open("rt", encoding="utf-8-sig", newline="") as stream:
            header = stream.readline().rstrip("\r\n").split("|")
            records = sum(1 for _ in stream)
        if not records or len(header) < 2:
            raise ValueError("ACS native text companion has no readable schema or records.")
        return dict(fields=header, following_records=records, native_format="pipe-delimited text")
    with archive_members(path, nested_sequences=role == "data" and year <= 2020) as (names, opener):
        if not names or any(Path(name).is_absolute() or ".." in Path(name).parts for name in names):
            raise ValueError("ACS archive has an empty or unsafe member directory.")
        profile = dict(members=len(names), member_names=names, native_format="archive", validation="archive directory and representative schema; member data are checked when read")
        if role == "data" and year >= 2021:
            choices = [name for name in names if re.search(rf"acsdt5y{year}[-_]b[0-9]+[a-z]*\.dat$", name, re.I)]
            if not choices:
                raise ValueError("ACS table archive has no expected Detailed Table members.")
            with opener(choices[0]) as stream:
                fields = stream.readline().decode("utf-8-sig").rstrip("\r\n").split("|")
            if fields[0] != "GEO_ID" or len(fields) != len(set(fields)):
                raise ValueError("ACS table has an unexpected geography or duplicate field header.")
            profile.update(sample_member=choices[0], sample_fields=fields)
        elif role == "data":
            index = sequence_member_index(names, year)
            containers = sorted({name.rpartition("!")[0] for name in index if "!" in name})
            profile.update(sequence_pairs=len(index) // 2, jurisdictions=sorted({state for _, state, _ in index.values()}),
                           sequence_containers=containers)
        return profile


def _xlsx_rows(payload):
    """Read published text-only template sheets using the standard ZIP/XML format."""
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with ZipFile(io.BytesIO(payload)) as book:
        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            strings = ["".join(text.text or "" for text in node.findall(".//s:t", ns))
                       for node in ET.fromstring(book.read("xl/sharedStrings.xml")).findall("s:si", ns)]
        relationships = {node.attrib["Id"]: node.attrib["Target"] for node in ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
        sheets = []
        for sheet in ET.fromstring(book.read("xl/workbook.xml")).findall("s:sheets/s:sheet", ns):
            relation = sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
            target = relationships[relation]
            member = target.lstrip("/") if target.startswith("/") else "xl/" + target
            rows = []
            for row in ET.fromstring(book.read(member)).findall("s:sheetData/s:row", ns)[:2]:
                values = []
                for cell in row.findall("s:c", ns):
                    letters = re.match(r"[A-Z]+", cell.attrib["r"]).group()
                    index = 0
                    for letter in letters:
                        index = index * 26 + ord(letter) - 64
                    while len(values) < index:
                        values.append(None)
                    if cell.find("s:f", ns) is not None:
                        raise ValueError("ACS template contains a formula instead of a literal field label.")
                    node = cell.find("s:v", ns)
                    value = node.text if node is not None else None
                    if cell.attrib.get("t") == "s" and value is not None:
                        value = strings[int(value)]
                    elif cell.attrib.get("t") == "inlineStr":
                        value = "".join(cell.find("s:is", ns).itertext())
                    values[index - 1] = value
                rows.append(values)
            sheets.append(dict(name=sheet.attrib["name"], rows=rows))
        return sheets


def sequence_dictionary(template_path, repository, workspace):
    """Read release-specific column IDs and labels, retaining E and M separately."""
    result = {"sequences": {}, "geography": None}
    common.repository_modules(repository)
    xls_reader = None
    with ZipFile(template_path) as archive:
        for name in archive.namelist():
            sequence = re.search(r"(?:^|/)Seq([0-9]+)\.xlsx?$", name, re.I)
            geo = "sfgeofiletemplate" in name.lower() and name.lower().endswith((".xls", ".xlsx"))
            if not sequence and not geo:
                continue
            payload = archive.read(name)
            if name.lower().endswith(".xlsx"):
                sheets = _xlsx_rows(payload)
            else:
                if xls_reader is None:
                    xls_reader = importlib.import_module("read_acs_xls").WorkbookReader()
                with tempfile.NamedTemporaryFile(suffix=".xls", dir=workspace) as temporary:
                    temporary.write(payload)
                    temporary.flush()
                    sheets = xls_reader.read_sheets(Path(temporary.name))
            if geo:
                codes = sheets[0]["rows"][0]
                required = {"STUSAB", "SUMLEVEL", "COMPONENT", "LOGRECNO", "STATE", "COUNTY", "GEOID"}
                if not required <= set(codes):
                    raise ValueError("ACS geography template lacks required join fields.")
                result["geography"] = dict(member=name, fields=codes, labels=sheets[0]["rows"][1])
            else:
                mapped = {}
                for sheet in sheets:
                    kind = sheet["name"].upper()
                    if kind not in {"E", "M"}:
                        continue
                    codes, labels = sheet["rows"][:2]
                    active = max(index for index, code in enumerate(codes, 1) if code is not None)
                    if codes[:6] != ["FILEID", "FILETYPE", "STUSAB", "CHARITER", "SEQUENCE", "LOGRECNO"]:
                        raise ValueError("ACS sequence template has an unexpected identity prefix.")
                    mapped[kind.lower()] = dict(fields=codes[:active], labels=labels[:active])
                if set(mapped) != {"e", "m"} or mapped["e"]["fields"] != mapped["m"]["fields"]:
                    raise ValueError("ACS estimate/margin template pairing is incomplete.")
                result["sequences"][f"{int(sequence.group(1)):04d}"] = mapped
    if not result["geography"] or not result["sequences"]:
        raise ValueError("ACS template archive lacks geography or measure definitions.")
    return result


def sequence_county_keys(geography_path, year, dictionary):
    fields = dictionary["geography"]["fields"]
    positions = {name: fields.index(name) for name in ("STUSAB", "SUMLEVEL", "COMPONENT", "LOGRECNO", "STATE", "COUNTY", "GEOID")}
    result = {}
    with ZipFile(geography_path) as archive:
        names = [name for name in archive.namelist() if re.search(rf"(?:^|/)g{year}5[a-z]{{2}}\.csv$", name, re.I)]
        if not names:
            raise ValueError("ACS geography archive has no expected native jurisdiction CSVs.")
        for name in names:
            with archive.open(name) as raw, io.TextIOWrapper(raw, encoding="latin-1", newline="") as stream:
                for row in csv.reader(stream):
                    if len(row) != len(fields):
                        raise ValueError("ACS geography width differs from its release-specific template.")
                    if (row[positions["SUMLEVEL"]], row[positions["COMPONENT"]]) != ("050", "00"):
                        continue
                    code = row[positions["STATE"]] + row[positions["COUNTY"]]
                    geoid = row[positions["GEOID"]]
                    if not re.fullmatch(r"[0-9]{5}", code) or not geoid.endswith("US" + code):
                        raise ValueError("ACS native county code and GEOID disagree.")
                    key = (row[positions["STUSAB"]].lower(), row[positions["LOGRECNO"]])
                    if not re.fullmatch(r"[a-z]{2}", key[0]) or not key[1].isdigit():
                        raise ValueError("ACS county geography has an invalid jurisdiction or logical record identifier.")
                    if key in result:
                        raise ValueError("ACS county geography repeats a logical record key.")
                    result[key] = code
    if not result:
        raise ValueError("ACS geography has no county records.")
    return result


def iter_sequence_counties(data_path, geography_path, year, dictionary, sequences=None):
    """Yield native county rows with labeled source variables; no NA/type coercion."""
    counties = sequence_county_keys(geography_path, year, dictionary)
    selected = {f"{int(sequence):04d}" for sequence in sequences} if sequences is not None else None
    with archive_members(data_path, nested_sequences=True) as (names, opener):
        for name, (kind, state, sequence) in sequence_member_index(names, year).items():
            if selected is not None and sequence not in selected:
                continue
            fields = dictionary["sequences"][sequence][kind]["fields"]
            seen = set()
            with opener(name) as raw, io.TextIOWrapper(raw, encoding="ascii", newline="") as stream:
                for row in csv.reader(stream):
                    if len(row) < len(fields) or any(row[len(fields):]) or row[:5] != ["ACSSF", f"{year}{kind}5", state, "000", sequence]:
                        raise ValueError("ACS sequence record does not match its native schema.")
                    key = state, row[5]
                    if key not in counties:
                        continue
                    if key in seen:
                        raise ValueError("ACS sequence repeats a county record.")
                    seen.add(key)
                    yield dict(geo_code=counties[key], coverage_start=f"{year - 4}-01-01", coverage_end=f"{year}-12-31",
                               measure_kind="estimate" if kind == "e" else "margin_of_error", sequence=sequence,
                               values=dict(zip(fields[6:], row[6:len(fields)])), source_member=name)
            expected = {key for key in counties if key[0] == state}
            if seen != expected:
                raise ValueError("ACS sequence county coverage differs from its native geography companion.")


def iter_table_counties(archive_path, year, table_ids=None):
    """Yield county rows with native E/M field names and literal missing markers."""
    selected = {table.upper() for table in table_ids} if table_ids is not None else None
    with ZipFile(archive_path) as archive:
        for name in archive.namelist():
            match = re.search(rf"acsdt5y{year}[-_]([a-z][a-z0-9]*)\.dat$", name, re.I)
            if not match or (selected is not None and match.group(1).upper() not in selected):
                continue
            table = match.group(1).upper()
            with archive.open(name) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
                fields = stream.readline().rstrip("\r\n").split("|")
                if fields[0] != "GEO_ID" or len(fields) != len(set(fields)):
                    raise ValueError("ACS table schema is invalid.")
                seen = set()
                for line in stream:
                    values = line.rstrip("\r\n").split("|")
                    if len(values) != len(fields):
                        raise ValueError("ACS table record width differs from its header.")
                    county = re.fullmatch(r"0500000US([0-9]{5})", values[0])
                    if not county:
                        continue
                    code = county.group(1)
                    if code in seen:
                        raise ValueError("ACS table repeats a county GEO_ID.")
                    seen.add(code)
                    yield dict(geo_code=code, coverage_start=f"{year - 4}-01-01", coverage_end=f"{year}-12-31",
                               table=table, values=dict(zip(fields[1:], values[1:])), source_member=name)


def reader_source_code():
    """Return reusable standalone readers, without acquisition/runtime imports."""
    imports = ('"""Native ACS county readers. Values retain publisher spellings; no NA/type inference."""\n'
               "from contextlib import ExitStack, contextmanager\nfrom pathlib import Path\nimport csv\nimport io\n"
               "import re\nimport struct\nimport tarfile\nfrom zipfile import ZIP_STORED, ZipFile\n\n")
    code = imports + "\n\n".join(inspect.getsource(function) for function in
                                (ArchiveMemberSlice, stored_zip_member, archive_members, sequence_member_index,
                                 sequence_county_keys, iter_sequence_counties, iter_table_counties))
    compile(code, "acs_native_readers.py", "exec")
    return code


def prepare(args):
    if (args.workspace / "complete.json").exists() and (args.workspace / "package/package.json").exists():
        print("ACS edition already prepared; reuse its saved publication package.", flush=True)
        return
    items = edition_items(args.repo, args.year)
    reader_file = args.workspace / "acs_native_readers.py"
    reader_file.write_text(reader_source_code(), encoding="utf-8")
    reader_provenance = dict(runtime_adapter=dict(path="adapters/acs_pipeline.py", version=VERSION,
                                                  sha256=common.digest(Path(__file__)),
                                                  location="Installed deterministic runtime update package; not assumed to be present in the dataset repository's collector commit"),
                             registered_reader=dict(path="native-readers/acs_native_readers.py", sha256=common.digest(reader_file)))
    acquired, profiles = {}, {}
    records, original_paths = {}, {}
    for item in items:
        path, receipt = acquire(args, item)
        acquired[item["role"]] = path, receipt
        profile_path = args.workspace / (path.name + ".profile.json")
        previous = common.read(profile_path) if profile_path.exists() else None
        if previous and previous.get("source_sha256") == receipt["sha256"]:
            profile = previous["profile"]
        else:
            profile = archive_profile(path, args.year, item["role"])
            common.save(profile_path, dict(source_sha256=receipt["sha256"], profile=profile))
        profiles[item["role"]] = profile
        asset_records, asset_paths = split_original(path, receipt, args.workspace / "release-assets")
        records.update(asset_records)
        original_paths.update(asset_paths)
    dictionary_path = None
    if args.year <= 2020:
        dictionary_path = args.workspace / "sequence-dictionary.json.gz"
        if dictionary_path.exists():
            with gzip.open(dictionary_path, "rt") as stream:
                dictionary = json.load(stream)
        else:
            dictionary = sequence_dictionary(acquired["templates"][0], args.repo, args.workspace)
            with gzip.open(dictionary_path, "wt") as stream:
                json.dump(dictionary, stream, separators=(",", ":"))
        county_keys = sequence_county_keys(acquired["geography"][0], args.year, dictionary)
        sample = next(iter_sequence_counties(acquired["data"][0], acquired["geography"][0], args.year, dictionary,
                                            sequences=[next(iter(dictionary["sequences"]))]), None)
        if sample is None:
            raise ValueError("ACS sequence original has no readable county sample.")
        reader_profile = dict(native_format="sequence", native_counties=len(county_keys),
                              variables_dictionary=f"native-originals/{args.year}/sequence-dictionary.json.gz",
                              reader="acs_native_readers.iter_sequence_counties")
    else:
        # One county sample establishes the native reader route without repeating
        # a county extraction for every table in the national archive.
        sample = next(iter_table_counties(acquired["data"][0], args.year), None)
        if sample is None:
            raise ValueError("ACS table original has no readable county sample.")
        reader_profile = dict(native_format="table-based", reader="acs_native_readers.iter_table_counties",
                              variable_definitions=acquired["shells"][0].name)
    publication = common.publish_originals(args, records, original_paths, f"{args.snapshot}-acs-summary-{args.year}",
        f"Source: U.S. Census Bureau, American Community Survey {args.year - 4}–{args.year} Five-Year Estimates. Unchanged native originals and ordered byte parts. Estimates and margins of error remain separate. No Census endorsement is implied.")
    package = common.new_package(args.snapshot, "row_47")
    prefix = f"native-originals/{args.year}"
    for role, (path, receipt) in acquired.items():
        asset_records, asset_paths = split_original(path, receipt, args.workspace / "release-assets")
        logical_parts = []
        sidecar = dict(receipt, source_row=47, source_name="ACS 5-year county tables", snapshot=args.snapshot,
                       native_time_step="five-year pooled estimate", coverage_start=f"{args.year - 4}-01-01", coverage_end=f"{args.year}-12-31",
                       role=role, release=f"{args.year - 4}–{args.year} ACS 5-Year Estimates", status_in_source="not stated",
                       profile=profiles[role], reader=reader_profile, reader_provenance=reader_provenance,
                       terms_file=[dict(ruling="Q-031", agency="U.S. Census Bureau")],
                       collector=dict(path="adapters/acs_pipeline.py", version=VERSION),
                       representation="unchanged native original, readable through the supplied county reader; no reconstructed table required")
        for asset_name, asset_record in asset_records.items():
            asset = publication["assets"][asset_name]
            logical = f"native-{args.year}/{asset_name}"
            logical_parts.append(logical)
            external = dict(release_asset_id=asset["id"], asset_url=asset["browser_download_url"], file_bytes=asset_record["file_bytes"],
                            sha256=asset_record["sha256"], source_address=receipt["source_address"], release_asset_name=asset_name)
            package["external_originals"][logical] = external
            common.add_public_asset(package, logical, asset)
            common.track_external_reclaim(package, logical, asset_paths[asset_name], external)
        if len(asset_records) == 1:
            sidecar.update(package["external_originals"][logical_parts[0]])
            common.track_external_reclaim(package, logical_parts[0], path, package["external_originals"][logical_parts[0]])
        else:
            sidecar["parts"] = [dict(key=key, **package["external_originals"][key]) for key in logical_parts]
            sidecar["reassembly"] = "Concatenate the listed part assets in order as binary bytes. Preserve the original filename. The original SHA-256 is recorded above."
            common.track_split_reclaim(package, path, receipt["sha256"], receipt["file_bytes"], logical_parts)
        sidecar_path = args.workspace / (path.name + ".sidecar.json")
        common.save(sidecar_path, sidecar)
        common.add_file(package, sidecar_path, f"{prefix}/{sidecar_path.name}")
    if dictionary_path:
        common.add_file(package, dictionary_path, f"{prefix}/sequence-dictionary.json.gz")
    common.add_file(package, reader_file, "native-readers/acs_native_readers.py", reader_provenance["registered_reader"]["sha256"])
    reading_path = args.workspace / "reading.json"
    common.save(reading_path, dict(year=args.year, pooled_period=[f"{args.year - 4}-01-01", f"{args.year}-12-31"],
                                  **reader_profile, reader_provenance=reader_provenance,
                                  instructions="Import the registered native-readers/acs_native_readers.py module. For sequence editions, load the registered sequence-dictionary.json.gz and pass the original data/geography archives. For table-based editions, pass the native data ZIP. Originals split into Release parts must first be concatenated in listed order. Read only required variables/tables through the optional selectors. These readers require only Python's standard library.",
                                  value_handling="Keep literal empty, suppression and special-value markers; do not coerce to zero.",
                                  existing_editions="Published 2016 and 2024 county tables remain unchanged."))
    common.add_file(package, reading_path, f"{prefix}/reading.json")
    common.finish(args.workspace, package)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("prepare",))
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    parser.add_argument("--year", type=int, required=True)
    args = parser.parse_args()
    args.repo, args.workspace, args.work_root = args.repo.resolve(), args.workspace.resolve(), args.work_root.resolve()
    if args.snapshot != "first-2025-12" or args.workspace.is_relative_to(args.repo) or not args.workspace.is_relative_to(args.work_root):
        raise ValueError("ACS recipe requires the approved first snapshot and a private processing volume workspace.")
    args.workspace.mkdir(parents=True, exist_ok=True)
    prepare(args)


if __name__ == "__main__":
    main()
