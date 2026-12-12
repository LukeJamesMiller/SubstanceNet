"""Collect the verified missing CHAS editions and the December 2026 SAIPE release.

Native originals, layouts and compact reader descriptions are retained. Existing
editions are not reconstructed or compared with equivalent file formats.
"""
from __future__ import annotations

from collections import Counter
import csv
from email.utils import parsedate_to_datetime
import hashlib
from http.client import IncompleteRead
from html.parser import HTMLParser
import io
from pathlib import Path
import re
import shutil
import time
from urllib.parse import urljoin
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import zipfile

try:
    from . import source_pipeline as common
except ImportError:
    import source_pipeline as common

USER_AGENT = "SubstanceNet-collector (research dataset; University of Missouri-Kansas City)"
CHAS_EDITIONS = ("2015thru2019", "2017thru2021", "2018thru2022", "2019thru2023")
CHAS_PAGE = "https://www.huduser.gov/portal/datasets/cp.html"
SAIPE_PAGE = "https://www.census.gov/data/datasets/2025/demo/saipe/2025-state-and-county.html"
SAIPE_DIRECTORY = "https://www2.census.gov/programs-surveys/saipe/datasets/2025/2025-state-and-county/"
SAIPE_LAYOUT = "https://www2.census.gov/programs-surveys/saipe/technical-documentation/file-layouts/state-county/2025-estimate-layout.txt"


def report(progress, message):
    if progress:
        progress(message)
    else:
        print(message, flush=True)


def acquire(address, target, args, progress=None, limit=90_000_000):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    receipt_path = target.with_name(target.name + ".transfer.json")
    receipt = common.read(receipt_path) if receipt_path.exists() else {}
    if (receipt.get("complete") and receipt.get("source_address") == address
            and target.exists() and target.stat().st_size == receipt.get("file_bytes")):
        return receipt
    attempts = receipt.get("attempts", [])
    for previous in attempts:
        if previous.get("status") == "started":
            previous["status"] = "interrupted"
    partial = target.with_name(target.name + ".partial")
    cooldown_path = args.workspace / "publisher-cooldowns.json"
    host = urlsplit(address).hostname
    cooldowns = common.read(cooldown_path) if cooldown_path.exists() else {}
    until = cooldowns.get(host, {}).get("until", 0)
    while until > time.time():
        if getattr(args, "cancelled", lambda: False)():
            raise InterruptedError("Collection stopped; completed receipts retained")
        remaining = until - time.time()
        report(progress, f"{host}: publisher cooldown; {remaining:.0f} seconds remaining")
        time.sleep(min(30, remaining))
    if attempts and attempts[-1].get("retryable") is False:
        raise RuntimeError(f"{target.name}: prior non-transient response requires targeted repair; see {receipt_path}")
    last_error = None
    for attempt in range(len(attempts), 3):
        if getattr(args, "cancelled", lambda: False)():
            raise InterruptedError("Collection stopped; completed receipts retained")
        if shutil.disk_usage(args.workspace).free < int(args.reserve_gb * 1e9) + limit:
            raise OSError("Insufficient free space above the collection disk reserve")
        started = common.datetime.now(common.timezone.utc).isoformat()
        checksum, total = hashlib.sha256(), 0
        record = {"started_utc": started, "method": "GET", "source_address": address, "status": "started"}
        attempts.append(record)
        common.save(receipt_path, {"source_address": address, "complete": False, "attempts": attempts})
        try:
            report(progress, f"Downloading {target.name}; attempt {attempt + 1}/3")
            with urlopen(Request(address, headers={"User-Agent": USER_AGENT}), timeout=180) as response:
                record.update(http_status=response.status, final_url=response.url,
                              content_type=response.headers.get("Content-Type"),
                              content_length=response.headers.get("Content-Length"))
                if response.status != 200:
                    raise ValueError("Expected a complete HTTP 200 original")
                with partial.open("wb") as stream:
                    while block := response.read(1024 * 1024):
                        if getattr(args, "cancelled", lambda: False)():
                            raise InterruptedError("Collection stopped; completed receipts retained")
                        total += len(block)
                        if total > limit:
                            raise ValueError("Source exceeds the bounded size for this small native product")
                        stream.write(block)
                        checksum.update(block)
                if record["content_length"] and total != int(record["content_length"]):
                    raise ValueError("Incomplete response body")
            if not total:
                raise ValueError("Empty response body")
            partial.replace(target)
            record.update(complete=True, status="complete", file_bytes=total, sha256=checksum.hexdigest())
            receipt = {**record, "attempts": attempts, "file_name": target.name, "retrieved_utc": started}
            common.save(receipt_path, receipt)
            return receipt
        except InterruptedError:
            record.update(status="interrupted", bytes=total)
            common.save(receipt_path, {"source_address": address, "complete": False, "attempts": attempts})
            raise
        except Exception as error:
            last_error = error
            status = error.code if isinstance(error, HTTPError) else record.get("http_status")
            retryable = (status in (408, 429, 500, 502, 503, 504) or
                         (not isinstance(error, HTTPError) and
                          isinstance(error, (TimeoutError, URLError, ConnectionError, IncompleteRead))))
            record.update(status="failed", error=type(error).__name__, message=str(error)[:500],
                          bytes=total, http_status=status, retryable=retryable)
            common.save(receipt_path, {"source_address": address, "complete": False, "attempts": attempts})
            retry_after = error.headers.get("Retry-After") if isinstance(error, HTTPError) else None
            if retry_after is not None or status == 429:
                try:
                    until = time.time() + max(0, int(retry_after))
                except (TypeError, ValueError):
                    try:
                        until = parsedate_to_datetime(retry_after).timestamp()
                    except (TypeError, ValueError, AttributeError):
                        until = time.time() + 300
                cooldowns[host] = {"until": max(time.time() + 1, until), "retry_after": retry_after}
                common.save(cooldown_path, cooldowns)
                raise RuntimeError(f"{target.name}: publisher cooldown saved; completed files retained") from error
            if not retryable:
                raise RuntimeError(f"{target.name}: non-transient {type(error).__name__}; see {receipt_path}") from error
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"{target.name}: three transfer attempts failed; see {receipt_path}") from last_error


def iter_chas_rows(path, member):
    """Read one native table without converting source strings or disclosure marks."""
    with zipfile.ZipFile(path) as archive:
        with archive.open(member) as binary, io.TextIOWrapper(binary, encoding="cp1252", newline="") as stream:
            yield from csv.DictReader(stream)


def profile_chas(path, edition):
    tables = {}
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate source ZIP member")
        members = [name for name in names if re.search(r"(?:^|/)Table[0-9]+[A-C]?\.csv$", name, re.I)]
        dictionaries = [name for name in names if "dictionary" in name.lower() and name.lower().endswith(".xlsx")]
        if not members or not dictionaries:
            raise ValueError("CHAS archive lacks native tables or the bundled variable dictionary")
        for member in members:
            records, geographies, markers = 0, set(), Counter()
            with archive.open(member) as binary, io.TextIOWrapper(binary, encoding="cp1252", newline="") as stream:
                reader = csv.DictReader(stream)
                fields = reader.fieldnames
                if not fields or fields[:6] != ["source", "sumlevel", "geoid", "name", "st", "cnty"] or len(fields) != len(set(fields)):
                    raise ValueError(f"Unexpected CHAS header: {member}")
                for item in reader:
                    if None in item or None in item.values():
                        raise ValueError(f"Nonrectangular CHAS table: {member}")
                    state, county = item["st"], item["cnty"]
                    if (item["source"] != edition or item["sumlevel"] != "050"
                            or not re.fullmatch(r"[0-9]{2}", state) or not re.fullmatch(r"[0-9]{3}", county)
                            or item["geoid"] != "0500000US" + state + county or item["geoid"] in geographies):
                        raise ValueError(f"Unexpected CHAS edition or county identifier: {member}")
                    geographies.add(item["geoid"])
                    for field in fields[6:]:
                        if not item[field].isdigit():
                            markers[item[field]] += 1
                    records += 1
            if records == 0:
                raise ValueError("Empty CHAS table")
            tables[member] = {"records": records, "columns": fields, "nonnumeric_markers": dict(markers)}
    start, end = edition.split("thru")
    return {"reader": "zip_csv", "encoding": "cp1252", "tables": tables,
            "dictionary_members": dictionaries, "coverage_start": start + "-01-01", "coverage_end": end + "-12-31",
            "native_time_step": "pooled five-year ACS period", "native_geography": "publisher county identifiers",
            "units": "households or housing units as specified in the bundled dictionary; margins retained separately",
            "missingness": "Native tokens and blanks are retained without substituting zeros or a suppression interpretation.",
            "validation": "CSV schemas, rectangularity, source period, county identifiers, uniqueness and record counts; source ZIP CRC during one read"}


def chas(args, checkpoint=None, progress=None):
    row_directory = args.repo / "snapshots" / args.snapshot / "row_43"
    completed, failures = [], []
    for edition in CHAS_EDITIONS:
        name = edition + "-050-csv.zip"
        relative = f"chas-{edition}/{name}"
        manifest = common.read(row_directory / "manifest.json")
        if (relative in manifest.get("files", {}) and
                (f"chas-{edition}/native-reader.json" in manifest["files"] or
                 f"chas-{edition}/derived/checks.json" in manifest["files"])):
            completed.append(edition)
            report(progress, f"CHAS {edition}: registered; reused")
            continue
        directory = args.workspace / edition
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / name
        address = "https://www.huduser.gov/portal/datasets/cp/" + name
        try:
            receipt = acquire(address, target, args, progress)
            profile = profile_chas(target, edition)
        except InterruptedError:
            raise
        except Exception as error:
            failures.append({"edition": edition, "error": type(error).__name__, "reason": str(error), "url": address})
            report(progress, f"CHAS {edition}: {error}; continuing independent editions")
            continue
        package = common.new_package(args.snapshot, "row_43")
        sidecar = directory / (name + ".sidecar.json")
        reader = directory / "native-reader.json"
        common.save(sidecar, {**receipt, "source_row": 43, "source_name": "HUD CHAS county custom tabulations",
                    "source_page": CHAS_PAGE, "snapshot": args.snapshot, "release": edition,
                    "coverage_start": profile["coverage_start"], "coverage_end": profile["coverage_end"],
                    "native_time_step": profile["native_time_step"], "native_geography": profile["native_geography"],
                    "reuse_basis": "Same official HUD source and public CHAS product already approved and collected in row 43",
                    "credit": "U.S. Department of Housing and Urban Development; U.S. Census Bureau ACS custom tabulations"})
        common.save(reader, {**profile, "source_file": name, "sha256": receipt["sha256"]})
        common.add_file(package, target, relative, receipt["sha256"])
        common.add_file(package, sidecar, relative + ".sidecar.json")
        common.add_file(package, reader, f"chas-{edition}/native-reader.json")
        common.finish(directory, package)
        if not checkpoint:
            return {"row": 43, "status": "prepared", "candidate": str(directory / "package"), "registration_required": True}
        checkpoint(directory / "package")
        completed.append(edition)
        report(progress, f"CHAS {edition}: {len(profile['tables'])} native county tables registered and published")
    return {"row": 43, "state": "In progress" if failures else "Complete with limitations",
            "status": "blocked" if failures else "collected", "editions_added_or_reused": completed,
            "failures": failures, "evidence": [CHAS_PAGE],
            "reason": ("Four verified county ZIP editions added to the earlier 2013–2017, 2014–2018 and 2016–2020 windows. "
                       "Available pooled windows now extend through 2019–2023. Native estimates, margins and geography remain distinct. "
                       "No later pooled window is claimed.") if not failures else "Verified accessible CHAS editions still require the listed transfer or schema repair."}


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.extend(value for key, value in attrs if key == "href" and value)


def saipe(args, checkpoint=None, progress=None):
    row = args.repo / "snapshots" / args.snapshot / "row_37"
    manifest = common.read(row / "manifest.json")
    if "est25all.txt" in manifest["files"] and "saipe-2025-native-reader.json" in manifest["files"]:
        return {"row": 37, "state": "Complete with limitations", "status": "collected", "reason": "2025 SAIPE national county estimates and their native reader are already registered; earlier 2015–2024 outputs retained.", "evidence": [SAIPE_PAGE]}
    directory = args.workspace
    directory.mkdir(parents=True, exist_ok=True)
    listing = directory / "2025-index.html"
    acquire(SAIPE_DIRECTORY, listing, args, progress, limit=5_000_000)
    parser = LinkParser()
    parser.feed(listing.read_text(errors="replace"))
    candidates = {urljoin(SAIPE_DIRECTORY, link) for link in parser.links if link.rsplit("/", 1)[-1] == "est25all.txt"}
    if len(candidates) != 1:
        raise ValueError("Census 2025 directory does not establish one national original; retain coverage gap")
    target = directory / "est25all.txt"
    receipt = acquire(candidates.pop(), target, args, progress, limit=5_000_000)
    layout = directory / "2025-estimate-layout.txt"
    acquire(SAIPE_LAYOUT, layout, args, progress, limit=1_000_000)
    layout_text = layout.read_text(errors="replace")
    if "2025" not in layout_text or not re.search(r"194\s*-\s*238", layout_text):
        raise ValueError("Census 2025 layout no longer supports the established native reader")
    fields = []
    for match in re.finditer(r"(?m)^\s*(\d+)\s*-\s*(\d+)\s+(.+)", layout_text):
        start, end = int(match[1]), int(match[2])
        if 8 <= start <= end <= 192:
            fields.append({"start": start, "end": end, "description_first_line": match[3].strip()})
    if len(fields) != 27:
        raise ValueError("Unexpected SAIPE measure layout; original preserved for targeted repair")
    geography_counts, county_codes, markers = Counter(), set(), Counter()
    for line in target.read_text(encoding="ascii").splitlines():
        if len(line) != 264 or not line[:2].strip().isdigit() or not line[3:6].strip().isdigit():
            raise ValueError("Unexpected SAIPE fixed-width record")
        state, county = int(line[:2]), int(line[3:6])
        kind = "county" if county else "state" if state else "nation"
        if kind == "county":
            code = f"{state:02d}{county:03d}"
            if code in county_codes:
                raise ValueError("Duplicate SAIPE county identifier")
            county_codes.add(code)
        geography_counts[kind] += 1
        for field in fields:
            token = line[field["start"] - 1:field["end"]].strip()
            if not re.fullmatch(r"\d+(?:\.\d+)?", token):
                markers[token] += 1
    if geography_counts["county"] < 3000 or geography_counts["nation"] != 1:
        raise ValueError("SAIPE national original has incomplete geography coverage")
    package = common.new_package(args.snapshot, "row_37")
    sidecar = directory / "est25all.txt.sidecar.json"
    descriptor = directory / "saipe-2025-native-reader.json"
    common.save(sidecar, {**receipt, "source_row": 37, "source_name": "Census Small Area Income and Poverty Estimates", "snapshot": args.snapshot,
                "source_page": SAIPE_PAGE, "release": "2025", "release_date": "2026-12-10", "native_time_step": "annual",
                "coverage_start": "2025-01-01", "coverage_end": "2025-12-31", "native_geography": "nation, state and county",
                "reuse_basis": "Existing Census public-data authorization for the same row 37 product"})
    common.save(descriptor, {"reader": "fixed_width", "source_file": target.name, "sha256": receipt["sha256"], "encoding": "ascii",
                "record_width": 264, "fields": fields, "layout": layout.name, "records": dict(geography_counts), "source_markers": dict(markers),
                "state_columns": [1, 2], "county_columns": [4, 6], "name_columns": [194, 238], "postal_columns": [240, 241],
                "native_values": "Read tokens unchanged; retain blank and dot markers, intervals and source definitions. No county-vintage reassignment."})
    for path in (target, sidecar, layout, descriptor):
        common.add_file(package, path, path.name)
    common.finish(directory, package)
    if checkpoint:
        checkpoint(directory / "package")
    return {"row": 37, "state": "Complete with limitations" if checkpoint else "In progress", "status": "collected" if checkpoint else "prepared",
            "registration_required": not bool(checkpoint), "candidate": str(directory / "package"), "records": dict(geography_counts), "evidence": [SAIPE_PAGE, SAIPE_LAYOUT],
            "reason": "The December 10, 2026 release adds 2025 income and poverty observations. Native national text, 27-measure layout and reader are registered; earlier 2015–2024 outputs remain usable. Blanks and dots retain source meaning, and geography vintage is not inferred."}
