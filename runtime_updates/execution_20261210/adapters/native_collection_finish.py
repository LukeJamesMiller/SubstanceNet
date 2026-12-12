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
CHAS_EMPTY_202_RECOVERY = "2026-12-chas-empty-202-1"
SAIPE_PAGE = "https://www.census.gov/data/datasets/2025/demo/saipe/2025-state-and-county.html"
SAIPE_DIRECTORY = "https://www2.census.gov/programs-surveys/saipe/datasets/2025/2025-state-and-county/"
SAIPE_LAYOUT = "https://www2.census.gov/programs-surveys/saipe/technical-documentation/file-layouts/state-county/2025-estimate-layout.txt"


def report(progress, message):
    if progress:
        progress(message)
    else:
        print(message, flush=True)


def verified_chas_recovery(address):
    """Load only the pinned byte-exact originals accompanying this update."""
    allowed = {f"https://www.huduser.gov/portal/datasets/cp/{edition}-050-csv.zip" for edition in CHAS_EDITIONS}
    if address not in allowed:
        return None
    path = Path(__file__).resolve().parents[1] / "execution_update/CHAS_SOURCE_RECOVERY.json"
    if not path.is_file():
        return None
    config = common.read(path)
    filename = address.rsplit("/", 1)[-1]
    original = config.get("originals", {}).get(filename)
    if original is None:
        return None
    commit = config.get("commit", "")
    if config.get("version") != 1 or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("CHAS original recovery config has no pinned data commit")
    source = original.get("source_receipt", {})
    if (original.get("source_address") != address or source.get("source_address") != address
            or original.get("sha256") != source.get("sha256")
            or original.get("file_bytes") != source.get("file_bytes")
            or not re.fullmatch(r"[0-9a-f]{64}", str(original.get("sha256", "")))
            or type(original.get("file_bytes")) is not int or not 0 < original["file_bytes"] <= 90_000_000):
        raise ValueError("CHAS recovery original differs from its publisher retrieval receipt")
    parts = original.get("parts", [])
    prefix = f"https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/{commit}/collection_records/hud-chas/recovery-20261212/"
    names = set()
    if not parts or len(parts) > 16:
        raise ValueError("CHAS recovery has no bounded ordered delivery parts")
    for part in parts:
        name = part.get("name", "")
        if (not name or Path(name).name != name or name in names
                or not str(part.get("url", "")).startswith(prefix)
                or not re.fullmatch(r"[0-9a-f]{64}", str(part.get("sha256", "")))
                or type(part.get("file_bytes")) is not int or part["file_bytes"] <= 0):
            raise ValueError("CHAS recovery part has invalid pinned identity")
        names.add(name)
    if sum(part["file_bytes"] for part in parts) != original["file_bytes"]:
        raise ValueError("CHAS recovery part lengths do not equal the publisher original")
    return {**original, "commit": commit}


def acquire_verified_chas_original(address, target, args, recovery, prior_receipt, progress):
    """Deliver the unchanged HUD original through its verified GitHub byte parts."""
    part_directory = target.parent / "verified-github" / recovery["commit"]
    part_directory.mkdir(parents=True, exist_ok=True)
    deliveries = []
    report(progress, f"{target.name}: HUD returned an empty 202; using the pinned verified original from GitHub")
    reused_target = target.exists()
    if reused_target:
        if target.stat().st_size != recovery["file_bytes"] or common.digest(target) != recovery["sha256"]:
            raise ValueError("Existing unregistered CHAS file differs from the verified original; preserved for review")
    else:
        for part in recovery["parts"]:
            local = part_directory / part["name"]
            delivery = acquire(part["url"], local, args, progress, limit=part["file_bytes"])
            if delivery["file_bytes"] != part["file_bytes"] or delivery["sha256"] != part["sha256"]:
                raise ValueError(f"CHAS delivery part differs from its pinned receipt: {part['name']}")
            deliveries.append(delivery)
        if shutil.disk_usage(args.workspace).free < int(args.reserve_gb * 1e9) + recovery["file_bytes"]:
            raise OSError("Insufficient free space to assemble the verified CHAS original above the disk reserve")
        temporary = target.with_name(target.name + ".github.partial")
        checksum, total = hashlib.sha256(), 0
        with temporary.open("wb") as output:
            for part in recovery["parts"]:
                with (part_directory / part["name"]).open("rb") as source:
                    while block := source.read(1024 * 1024):
                        if getattr(args, "cancelled", lambda: False)():
                            raise InterruptedError("Collection stopped; completed delivery parts retained")
                        output.write(block)
                        checksum.update(block)
                        total += len(block)
        if total != recovery["file_bytes"] or checksum.hexdigest() != recovery["sha256"]:
            raise ValueError("Assembled CHAS bytes differ from the original publisher receipt")
        temporary.replace(target)
    source_receipt = recovery["source_receipt"]
    receipt = {**prior_receipt, **source_receipt, "complete": True, "status": "complete",
               "source_address": address, "file_name": target.name,
               "attempts": prior_receipt.get("attempts", []), "source_receipt": source_receipt,
               "retrieval_route": ("Existing local HUD original reused after matching its pinned publisher size/SHA-256"
                                   if reused_target else "Unchanged HUD original delivered through pinned SubstanceNet GitHub byte parts"),
               "acquisition": {"commit": recovery["commit"], "delivered_utc": common.datetime.now(common.timezone.utc).isoformat(),
                               "parts": recovery["parts"], "transfer_receipts": deliveries,
                               "local_original_reused": reused_target,
                               "verification": ("Existing original size/SHA-256 matched the pinned publisher receipt; no new part transfers"
                                                if reused_target else "Per-part size/SHA-256 and exact assembled publisher-original size/SHA-256"),
                               "reassembly": "Concatenate parts in listed order; no ZIP recompression or value conversion"}}
    common.save(target.with_name(target.name + ".transfer.json"), receipt)
    return receipt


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
    if attempts and attempts[-1].get("http_status") == 202 and attempts[-1].get("content_length") == "0" and attempts[-1].get("bytes") == 0:
        verified_original = verified_chas_recovery(address)
        if verified_original:
            return acquire_verified_chas_original(address, target, args, verified_original, receipt, progress)
    partial = target.with_name(target.name + ".partial")
    recovery = receipt.get("empty_202_recovery")
    legacy = attempts[-1] if attempts else {}
    if (not recovery and address in {f"https://www.huduser.gov/portal/datasets/cp/{edition}-050-csv.zip" for edition in CHAS_EDITIONS}
            and legacy.get("http_status") == 202 and legacy.get("content_length") == "0"
            and legacy.get("bytes") == 0 and legacy.get("retryable") is False
            and legacy.get("message") == "Expected a complete HTTP 200 original"):
        recovery = dict(version=CHAS_EMPTY_202_RECOVERY, prior_attempts=len(attempts), additional_attempts=3,
                        opened_utc=common.datetime.now(common.timezone.utc).isoformat(),
                        reason="HUD returned HTTP 202 with an empty HTML body. No original ZIP or CSV was received; allow one bounded normal-GET access retry window.")
        receipt["empty_202_recovery"] = recovery
        common.save(receipt_path, {**receipt, "source_address": address, "complete": False, "attempts": attempts})
        report(progress, f"{target.name}: {recovery['reason']}")
    if recovery:
        if (recovery.get("version") != CHAS_EMPTY_202_RECOVERY
                or type(recovery.get("prior_attempts")) is not int
                or not 0 < recovery["prior_attempts"] <= len(attempts)
                or recovery.get("additional_attempts") != 3):
            raise ValueError("Native transfer recovery receipt has inconsistent bounds")
        window_start = recovery["prior_attempts"]
    else:
        window_start = 0
    attempt_limit = window_start + 3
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
    if attempts and attempts[-1].get("retryable") is False and not (recovery and len(attempts) == window_start):
        previous = attempts[-1]
        detail = f"{previous.get('error', 'Error')}: {previous.get('message', 'No saved detail')}"
        raise RuntimeError(f"{target.name}: prior non-transient response requires targeted repair: {detail}; see {receipt_path}")
    last_error = None
    for attempt in range(len(attempts), attempt_limit):
        if getattr(args, "cancelled", lambda: False)():
            raise InterruptedError("Collection stopped; completed receipts retained")
        if shutil.disk_usage(args.workspace).free < int(args.reserve_gb * 1e9) + limit:
            raise OSError("Insufficient free space above the collection disk reserve")
        started = common.datetime.now(common.timezone.utc).isoformat()
        checksum, total = hashlib.sha256(), 0
        record = {"started_utc": started, "method": "GET", "source_address": address, "status": "started"}
        attempts.append(record)
        common.save(receipt_path, {**receipt, "source_address": address, "complete": False, "attempts": attempts})
        try:
            report(progress, f"Downloading {target.name}; {'recovery ' if recovery else ''}attempt {attempt - window_start + 1}/3")
            with urlopen(Request(address, headers={"User-Agent": USER_AGENT}), timeout=180) as response:
                record.update(http_status=response.status, final_url=response.url,
                              content_type=response.headers.get("Content-Type"),
                              content_length=response.headers.get("Content-Length"),
                              content_encoding=response.headers.get("Content-Encoding", "identity"),
                              content_range=response.headers.get("Content-Range"))
                if response.status != 200:
                    if response.status == 202 and record["content_length"] == "0":
                        record["access_reason"] = f"{host} returned HTTP 202 and no original bytes; this is an access response, not a CSV schema failure"
                        raise ValueError(record["access_reason"])
                    raise ValueError(f"Expected HTTP 200 original; received HTTP {response.status}, "
                                     f"Content-Range={record['content_range']!r}")
                with partial.open("wb") as stream:
                    while block := response.read(1024 * 1024):
                        if getattr(args, "cancelled", lambda: False)():
                            raise InterruptedError("Collection stopped; completed receipts retained")
                        total += len(block)
                        if total > limit:
                            raise ValueError("Source exceeds the bounded size for this small native product")
                        stream.write(block)
                        checksum.update(block)
                if record["content_length"]:
                    try:
                        expected_bytes = int(record["content_length"])
                    except ValueError as error:
                        raise ValueError(f"Invalid Content-Length header: {record['content_length']!r}") from error
                    if total != expected_bytes:
                        raise ValueError(f"Incomplete HTTP 200 body: received {total:,} bytes; "
                                         f"Content-Length declares {expected_bytes:,}")
            if not total:
                raise ValueError("Empty HTTP 200 original response body")
            partial.replace(target)
            record.update(complete=True, status="complete", file_bytes=total, sha256=checksum.hexdigest())
            receipt = {**receipt, **record, "attempts": attempts, "file_name": target.name, "retrieved_utc": started}
            common.save(receipt_path, receipt)
            return receipt
        except InterruptedError:
            record.update(status="interrupted", bytes=total)
            common.save(receipt_path, {**receipt, "source_address": address, "complete": False, "attempts": attempts})
            raise
        except Exception as error:
            last_error = error
            status = error.code if isinstance(error, HTTPError) else record.get("http_status")
            retryable = (status == 202 and record.get("content_length") == "0" and total == 0 or
                         status in (408, 429, 500, 502, 503, 504) or
                         (not isinstance(error, HTTPError) and
                          isinstance(error, (TimeoutError, URLError, ConnectionError, IncompleteRead))))
            record.update(status="failed", error=type(error).__name__, message=str(error)[:500],
                          bytes=total, http_status=status, retryable=retryable)
            common.save(receipt_path, {**receipt, "source_address": address, "complete": False, "attempts": attempts})
            if status == 202 and record.get("content_length") == "0" and total == 0:
                verified_original = verified_chas_recovery(address)
                if verified_original:
                    return acquire_verified_chas_original(address, target, args, verified_original,
                                                          {**receipt, "attempts": attempts}, progress)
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
                raise RuntimeError(f"{target.name}: non-transient {type(error).__name__}: {error}; see {receipt_path}") from error
            if attempt + 1 < attempt_limit:
                time.sleep(5 * (attempt - window_start + 1))
    detail = str(last_error) if last_error else str(attempts[-1].get("message", "No saved detail")) if attempts else "No request was recorded"
    raise RuntimeError(f"{target.name}: the {'one additional ' if recovery else ''}three-attempt transfer window is exhausted: {detail}; see {receipt_path}") from last_error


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
        if not members or not dictionaries and edition != "2018thru2022":
            raise ValueError("CHAS archive lacks native tables or the bundled variable dictionary")
        for member in members:
            records, geographies, markers, geoid_prefixes = 0, set(), Counter(), Counter()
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
                            or item["geoid"] not in ("05000US" + state + county, "0500000US" + state + county)
                            or item["geoid"] in geographies):
                        raise ValueError(f"Unexpected CHAS edition or county identifier: {member}")
                    geographies.add(item["geoid"])
                    geoid_prefixes[item["geoid"][:-5]] += 1
                    for field in fields[6:]:
                        if not item[field].isdigit():
                            markers[item[field]] += 1
                    records += 1
            if records == 0:
                raise ValueError("Empty CHAS table")
            tables[member] = {"records": records, "columns": fields, "nonnumeric_markers": dict(markers),
                              "native_geoid_prefixes": dict(geoid_prefixes)}
    start, end = edition.split("thru")
    return {"reader": "zip_csv", "encoding": "cp1252", "tables": tables,
            "dictionary_members": dictionaries, "coverage_start": start + "-01-01", "coverage_end": end + "-12-31",
            "dictionary_status": "bundled" if dictionaries else "not bundled in the publisher's 2018–2022 county ZIP",
            "limitations": [] if dictionaries else ["The 2018–2022 original county ZIP has no bundled dictionary; native column names and values are retained without inferred measure labels."],
            "native_time_step": "pooled five-year ACS period", "native_geography": "publisher county identifiers",
            "units": ("households or housing units as specified in the bundled dictionary; margins retained separately" if dictionaries
                      else "Native publisher column names and values retained; edition-specific measure definitions are not supplied in the ZIP"),
            "missingness": "Native tokens and blanks are retained without substituting zeros or a suppression interpretation.",
            "validation": "CSV schemas, rectangularity, source period, county identifiers, uniqueness and record counts; source ZIP CRC during one read"}


def chas(args, checkpoint=None, progress=None):
    row_directory = args.repo / "snapshots" / args.snapshot / "row_43"
    completed, failures, limitations = [], [], []
    for edition in CHAS_EDITIONS:
        name = edition + "-050-csv.zip"
        relative = f"chas-{edition}/{name}"
        manifest = common.read(row_directory / "manifest.json")
        if (relative in manifest.get("files", {}) and
                (f"chas-{edition}/native-reader.json" in manifest["files"] or
                 f"chas-{edition}/derived/checks.json" in manifest["files"])):
            completed.append(edition)
            reader_path = row_directory / f"chas-{edition}/native-reader.json"
            if reader_path.is_file():
                limitations.extend(common.read(reader_path).get("limitations", []))
            report(progress, f"CHAS {edition}: registered; reused")
            continue
        directory = args.workspace / edition
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / name
        address = "https://www.huduser.gov/portal/datasets/cp/" + name
        registered_original = relative in manifest.get("files", {})
        try:
            if registered_original:
                target = row_directory / relative
                sidecar_relative = relative + ".sidecar.json"
                if not target.is_file() or sidecar_relative not in manifest["files"]:
                    raise ValueError("Registered CHAS original or its provenance sidecar is missing")
                receipt = common.read(row_directory / sidecar_relative)
                if (receipt.get("sha256") != manifest["files"][relative]
                        or receipt.get("file_bytes") != target.stat().st_size
                        or receipt.get("source_address") != address):
                    raise ValueError("Registered CHAS original differs from its provenance receipt")
                report(progress, f"CHAS {edition}: reusing registered original for its native reader; no HUD request")
            else:
                receipt = acquire(address, target, args, progress)
            profile = profile_chas(target, edition)
            limitations.extend(profile.get("limitations", []))
        except InterruptedError:
            raise
        except Exception as error:
            transfer_path = target.with_name(target.name + ".transfer.json")
            transfer = common.read(transfer_path) if transfer_path.is_file() else {}
            last_attempt = transfer.get("attempts", [])[-1:]
            failures.append({"edition": edition, "error": type(error).__name__, "reason": str(error), "url": address,
                             "last_transfer_attempt": last_attempt[0] if last_attempt else None})
            report(progress, f"CHAS {edition}: {error}; continuing independent editions")
            continue
        package = common.new_package(args.snapshot, "row_43")
        sidecar = directory / (name + ".sidecar.json")
        reader = directory / "native-reader.json"
        common.save(reader, {**profile, "source_file": name, "sha256": receipt["sha256"]})
        if not registered_original:
            common.save(sidecar, {**receipt, "source_row": 43, "source_name": "HUD CHAS county custom tabulations",
                        "source_page": CHAS_PAGE, "snapshot": args.snapshot, "release": edition,
                        "coverage_start": profile["coverage_start"], "coverage_end": profile["coverage_end"],
                        "native_time_step": profile["native_time_step"], "native_geography": profile["native_geography"],
                        "reuse_basis": "Same official HUD source and public CHAS product already approved and collected in row 43",
                        "credit": "U.S. Department of Housing and Urban Development; U.S. Census Bureau ACS custom tabulations"})
            common.add_file(package, target, relative, receipt["sha256"])
            common.add_file(package, sidecar, relative + ".sidecar.json")
            delivery = receipt.get("acquisition", {})
            for part in delivery.get("parts", []):
                local = directory / "verified-github" / delivery["commit"] / part["name"]
                if local.is_file():
                    package.setdefault("reclaim_candidates", []).append(dict(
                        path=str(local), bytes=part["file_bytes"], sha256=part["sha256"],
                        stat=common.stat_identity(local), derived_outputs={relative: receipt["sha256"]}))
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
            "limitations": sorted(set(limitations)),
            "reason": ("Four verified county ZIP editions added to the earlier 2013–2017, 2014–2018 and 2016–2020 windows. "
                       "Available pooled windows now extend through 2019–2023. Native estimates, margins and geography remain distinct. "
                       "No later pooled window is claimed. " + " ".join(sorted(set(limitations)))) if not failures else
                      f"{len(failures)} CHAS editions unresolved; {failures[0]['edition']}: {failures[0]['reason']}"}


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
