#!/usr/bin/env python3
"""Finish the bounded search for, and collection of, 2017–2025 NPPES originals.

Discover actual monthly filenames before downloading. CMS source ZIPs mirrored
by NBER remain distinct from NBER's processed tables. Publish and checkpoint one
month before proceeding; never accumulate the entire historical archive locally.
"""
from __future__ import annotations

import argparse
import calendar
import csv
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import errno
import hashlib
from html.parser import HTMLParser
from http.client import HTTPException
import io
import json
import os
from pathlib import Path
import re
import shutil
import time
from types import SimpleNamespace
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen
import zipfile

try:
    from . import source_pipeline as common
    from .cms_fcc_pipeline import PART_LIMIT, split_original
except ImportError:
    import source_pipeline as common
    from cms_fcc_pipeline import PART_LIMIT, split_original

VERSION = "2026-12-nppes-finish-1"
USER_AGENT = "SubstanceNet-collector (research dataset; University of Missouri-Kansas City)"
CMS_INDEX = "https://download.cms.gov/nppes/NPI_Files.html"
NBER_PAGE = "https://www.nber.org/research/data/national-plan-and-provider-enumeration-system-nppesnpi"
NBER_RAW = "https://data.nber.org/npi/zip/"
CMS_DISSEMINATION = "https://www.cms.gov/medicare/regulations-guidance/administrative-simplification/data-dissemination"
CMS_REUSE = "https://data.cms.gov/about"
MONTHS = tuple(f"{year}-{month:02d}" for year in range(2017, 2026) for month in range(1, 13))
METADATA_LIMIT = 4 * 1024 ** 2
ORIGINAL_LIMIT = 8 * 1024 ** 3
BLOCK = 1024 ** 2
REQUIRED_FIELDS = {"NPI", "Entity Type Code", "Provider Business Practice Location Address State Name",
                   "Provider Business Practice Location Address Postal Code", "Healthcare Provider Taxonomy Code_1"}
LOCAL_ERRNOS = {errno.ENOSPC, errno.EACCES, errno.EROFS, errno.EIO, errno.EMFILE, errno.ENOMEM}


class SourceUnavailable(Exception):
    """Finite saved source attempts failed; retain the precise access evidence."""


class CollectionBlocked(Exception):
    """Local resources, publication or collector state prevented completion."""


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path, default=None):
    return common.read(path) if Path(path).is_file() else default


def report(progress, message):
    if progress:
        progress(message)
    else:
        print(message, flush=True)


def cancelled(args):
    if getattr(args, "cancelled", lambda: False)():
        raise InterruptedError("Collection stopped; NPPES receipts and original bytes retained")


def reserve(args):
    return int(float(getattr(args, "reserve_gb", 5)) * 1024 ** 3)


def pause(args, progress, seconds, label):
    deadline = time.monotonic() + max(0, seconds)
    while time.monotonic() < deadline:
        cancelled(args)
        remaining = deadline - time.monotonic()
        report(progress, f"NPPES: {label}; {remaining:.0f} seconds remaining")
        time.sleep(min(10, remaining))


def cooldown(args, address, progress):
    host = urlsplit(address).hostname
    saved = read(args.workspace / "cooldowns.json", {})
    until = saved.get(host, {}).get("until", 0)
    if until > time.time():
        pause(args, progress, until - time.time(), f"{host} publisher cooldown")


def save_cooldown(args, address, error):
    if not isinstance(error, HTTPError):
        return
    value = error.headers.get("Retry-After")
    if value is None and error.code != 429:
        return
    try:
        until = time.time() + int(value)
    except (ValueError, TypeError):
        try:
            until = parsedate_to_datetime(value).timestamp()
        except (ValueError, TypeError, AttributeError):
            until = time.time() + 300
    path = args.workspace / "cooldowns.json"
    saved = read(path, {})
    saved[urlsplit(address).hostname] = dict(until=max(until, time.time() + 1),
                                            address=address, retry_after=value, recorded_utc=now())
    common.save(path, saved)


def allowed_address(address, metadata=False):
    parsed = urlsplit(address)
    hosts = {"download.cms.gov", "data.nber.org"}
    if metadata:
        hosts |= {"www.nber.org", "web.archive.org"}
    return (parsed.scheme in ("http", "https") and parsed.hostname in hosts
            and parsed.username is None and parsed.password is None)


def metadata(args, address, progress):
    """Small GETs, at most two source failures per URL, persisted across starts."""
    if not allowed_address(address, metadata=True):
        raise CollectionBlocked(f"Unapproved metadata address in discovered index: {address}")
    key = hashlib.sha256(address.encode()).hexdigest()[:24]
    receipt_path = args.workspace / "metadata" / f"{key}.json"
    body_path = receipt_path.with_suffix(".body")
    receipt = read(receipt_path, dict(address=address, attempts=[]))
    if receipt.get("address") != address:
        raise CollectionBlocked("NPPES metadata receipt address changed")
    if receipt.get("complete"):
        if not body_path.is_file() or body_path.stat().st_size != receipt["bytes"]:
            raise CollectionBlocked("A completed NPPES metadata body is missing or changed")
        return body_path.read_bytes(), receipt
    for item in receipt["attempts"]:
        if item.get("status") == "started":
            item.update(status="interrupted", ended_utc=now())
    common.save(receipt_path, receipt)
    while sum(a["status"] == "failed" for a in receipt["attempts"]) < 2:
        if len(receipt["attempts"]) >= 6:
            raise CollectionBlocked("Repeated interrupted metadata requests require a stable local run")
        cancelled(args)
        cooldown(args, address, progress)
        if shutil.disk_usage(args.workspace).free < reserve(args) + METADATA_LIMIT:
            raise CollectionBlocked("Insufficient free space for bounded NPPES metadata")
        attempt = dict(started_utc=now(), status="started", method="GET")
        receipt["attempts"].append(attempt)
        common.save(receipt_path, receipt)
        report(progress, f"NPPES metadata: {address}")
        try:
            with urlopen(Request(address, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}),
                         timeout=45) as response:
                attempt.update(http_status=response.status, final_address=response.geturl(),
                               content_type=response.headers.get("Content-Type"))
                if not allowed_address(response.geturl(), metadata=True):
                    raise CollectionBlocked("NPPES metadata redirected outside the approved source hosts")
                body = response.read(METADATA_LIMIT + 1)
                if len(body) > METADATA_LIMIT:
                    raise CollectionBlocked("Metadata exceeds the collector's 4 MiB response allowance; source availability remains unresolved")
                if response.status != 200 or not body:
                    raise SourceUnavailable("Metadata response was empty or non-200")
            body_path.parent.mkdir(parents=True, exist_ok=True)
            body_path.write_bytes(body)
            attempt.update(status="complete", ended_utc=now(), bytes=len(body))
            receipt.update(complete=True, bytes=len(body), sha256=hashlib.sha256(body).hexdigest(),
                           retrieved_utc=now(), final_address=attempt["final_address"])
            common.save(receipt_path, receipt)
            return body, receipt
        except (InterruptedError, CollectionBlocked):
            raise
        except (OSError, HTTPException) as error:
            if not isinstance(error, (HTTPError, URLError)) and getattr(error, "errno", None) in LOCAL_ERRNOS:
                raise CollectionBlocked(str(error)) from error
            attempt.update(status="failed", ended_utc=now(), error=type(error).__name__,
                           message=str(error)[:700], http_status=getattr(error, "code", attempt.get("http_status")))
            save_cooldown(args, address, error)
        except SourceUnavailable as error:
            attempt.update(status="failed", ended_utc=now(), error=type(error).__name__, message=str(error))
        common.save(receipt_path, receipt)
        if attempt.get("http_status") in (401, 403, 404, 410):
            receipt["terminal_http_status"] = attempt["http_status"]
            common.save(receipt_path, receipt)
            break
        if sum(a["status"] == "failed" for a in receipt["attempts"]) < 2:
            pause(args, progress, 10, "bounded metadata retry")
    return None, receipt


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.links.extend(value for key, value in attrs if key.lower() == "href" and value)


def links(body, base):
    parser = Links()
    parser.feed(body.decode("utf-8", "replace"))
    for value in parser.links:
        value = re.sub(r"^(?:https?://web\.archive\.org)?/web/[0-9]+(?:id_)?/(https?://)", r"\1", value)
        yield urljoin(base, value)


def raw_month(address):
    """Accept only actual raw monthly ZIP links, never synthesize filenames."""
    if not allowed_address(address):
        return None
    parsed = urlsplit(address)
    name = unquote(parsed.path.rsplit("/", 1)[-1])
    found = re.fullmatch(r"npi_raw_(20[0-9]{2})(0[1-9]|1[0-2])\.zip", name, re.I)
    if found and parsed.hostname == "data.nber.org" and parsed.path.startswith("/npi/zip/"):
        return f"{found[1]}-{found[2]}"
    found = re.fullmatch(r"NPPES_Data_Dissemination_([A-Za-z]+)_(20[0-9]{2})(?:_V[12])?\.zip", name, re.I)
    month_names = {name.lower(): index for index, name in enumerate(calendar.month_name) if name}
    if found and found[1].lower() in month_names and parsed.path.startswith(("/nppes/", "/npi/zip/")):
        return f"{found[2]}-{month_names[found[1].lower()]:02d}"
    return None


def discovery(args, progress):
    path = args.workspace / "inventory.json"
    saved = read(path)
    if saved:
        if saved.get("version") != VERSION or saved.get("study_months") != list(MONTHS):
            raise CollectionBlocked("NPPES discovery cache belongs to another scope or collector")
        return saved
    found, evidence, notes, observed_other_months, unresolved_raw_links = {}, {}, [], set(), {}

    def get(address):
        body, receipt = metadata(args, address, progress)
        evidence[address] = receipt
        return body

    def parse(body, base, evidence_address):
        if body is None:
            return
        for address in links(body, base):
            month = raw_month(address)
            if not month:
                parsed = urlsplit(address)
                if (parsed.hostname == "data.nber.org" and parsed.path.startswith("/npi/zip/")
                        and parsed.path.lower().endswith(".zip")
                        and not re.search(r"weekly|deactivat", parsed.path, re.I)):
                    year = re.search(r"(?<![0-9])(20[0-9]{2})", parsed.path)
                    if not year or 2017 <= int(year[1]) <= 2025:
                        unresolved_raw_links[address] = dict(address=address, listing_address=evidence_address,
                            reason="A raw ZIP link was found but its month cannot be inferred from the recognized source filename formats")
                continue
            if month not in MONTHS:
                observed_other_months.add(month)
                continue
            candidate = dict(month=month, address=address, listing_address=evidence_address,
                             kind="CMS original" if urlsplit(address).hostname == "download.cms.gov" else "NBER mirror of CMS original")
            group = found.setdefault(month, [])
            if address not in {item["address"] for item in group}:
                group.append(candidate)

    current = get(CMS_INDEX)
    parse(current, CMS_INDEX, CMS_INDEX)
    raw = get(NBER_RAW)
    parse(raw, NBER_RAW, NBER_RAW)
    # These are directory metadata routes, not guessed original filenames. All
    # nine year directories are also documented in the prior archived raw index.
    consecutive_failures = 0
    for year in range(2025, 2016, -1):
        address = NBER_RAW + f"{year}/"
        body = get(address)
        parse(body, address, address)
        consecutive_failures = consecutive_failures + 1 if body is None else 0
        if consecutive_failures >= (1 if raw is None else 2):
            notes.append("Stopped further NBER year probes after repeated actual raw-index request failures; unqueried years are unverified.")
            break
        pause(args, progress, 1, "metadata request pacing")
    if len(found) < len(MONTHS):
        # Query the single, exact historical download index, not wildcard bulk
        # ZIP captures. Captured links still point to the original CMS host.
        cdx = "https://web.archive.org/cdx/search/cdx?" + urlencode(dict(
            url="download.cms.gov/nppes/NPI_Files.html", output="json", filter="statuscode:200",
            **{"from": "2017", "to": "2025", "collapse": "timestamp:6", "fl": "timestamp,original", "limit": "108"}))
        body = get(cdx)
        captures = []
        if body:
            try:
                rows = json.loads(body)
                if isinstance(rows, list) and rows and rows[0] == ["timestamp", "original"]:
                    captures = rows[1:]
                else:
                    notes.append("The archive index returned no usable dated CMS index capture inventory.")
            except (ValueError, TypeError):
                notes.append("The archive index response was not a usable JSON capture inventory.")
        consecutive_failures = 0
        for capture in captures[:108]:
            if (not isinstance(capture, list) or len(capture) != 2 or not re.fullmatch(r"20[0-9]{12}", str(capture[0]))
                    or urlsplit(capture[1]).hostname != "download.cms.gov"):
                continue
            stamp, original = capture
            address = f"https://web.archive.org/web/{stamp}id_/{original}"
            body = get(address)
            parse(body, original, address)
            consecutive_failures = consecutive_failures + 1 if body is None else 0
            if consecutive_failures >= 2 or len(found) == len(MONTHS):
                break
            pause(args, progress, 1, "historical index pacing")
    for group in found.values():
        group.sort(key=lambda item: (urlsplit(item["address"]).hostname != "download.cms.gov", item["address"]))
    result = dict(version=VERSION, completed_utc=now(), study_months=list(MONTHS), candidates=found,
                  discovered_months=sorted(found), undiscovered_months=sorted(set(MONTHS) - set(found)),
                  out_of_scope_months=sorted(observed_other_months), evidence=list(evidence.values()), notes=notes,
                  unresolved_raw_links=list(unresolved_raw_links.values()), user_agent=USER_AGENT,
                  source_page=NBER_PAGE, doi="https://doi.org/10.60592/bjwk-8n62",
                  scope="Actual raw monthly ZIP links for January 2017 through December 2025; no current-vintage substitution")
    common.save(path, result)
    return result


def download(args, candidate, month_workspace, progress):
    address = candidate["address"]
    if raw_month(address) != candidate["month"]:
        raise CollectionBlocked("NPPES candidate is not an inventoried raw monthly original")
    name = unquote(urlsplit(address).path.rsplit("/", 1)[-1])
    key = hashlib.sha256(address.encode()).hexdigest()[:16]
    directory = month_workspace / "originals" / key
    directory.mkdir(parents=True, exist_ok=True)
    target, partial, receipt_path = directory / name, directory / (name + ".partial"), directory / "transfer.json"
    receipt = read(receipt_path, dict(source_address=address, file_name=name, attempts=[]))
    if receipt.get("source_address") != address:
        raise CollectionBlocked("NPPES transfer receipt address changed")
    if receipt.get("complete"):
        if not target.is_file() or target.stat().st_size != receipt["file_bytes"]:
            raise CollectionBlocked("Completed NPPES original missing before package checkpoint")
        return target, receipt
    for previous in receipt["attempts"]:
        if previous.get("status") == "started":
            previous.update(status="interrupted", ended_utc=now())
    common.save(receipt_path, receipt)
    while sum(item["status"] == "failed" for item in receipt["attempts"]) < 3:
        if len(receipt["attempts"]) >= 8:
            raise CollectionBlocked("Repeated interrupted NPPES transfers require a stable local run")
        cancelled(args)
        cooldown(args, address, progress)
        if shutil.disk_usage(args.workspace).free < reserve(args) + 64 * BLOCK:
            raise CollectionBlocked("Insufficient free space above the NPPES collection reserve")
        offset = partial.stat().st_size if partial.is_file() else 0
        etag = receipt.get("etag")
        validator = (etag if etag and not etag.startswith("W/") else None) or receipt.get("last_modified")
        if not validator or receipt.get("resume_disabled"):
            offset = 0
        headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
        if offset:
            headers.update(Range=f"bytes={offset}-", **{"If-Range": validator})
        attempt = dict(started_utc=now(), status="started", offset=offset, method="GET")
        receipt["attempts"].append(attempt)
        common.save(receipt_path, receipt)
        report(progress, f"NPPES {candidate['month']}: downloading {name}, starting at {offset:,} bytes")
        try:
            with urlopen(Request(address, headers=headers), timeout=300) as response:
                if not allowed_address(response.geturl()):
                    raise CollectionBlocked("NPPES original redirected outside the approved source hosts")
                attempt.update(http_status=response.status, final_address=response.geturl(),
                               content_type=response.headers.get("Content-Type"))
                expected = response.headers.get("Content-Length")
                expected = int(expected) if expected is not None else None
                if response.status == 206:
                    span = re.fullmatch(r"bytes ([0-9]+)-([0-9]+)/([0-9]+)", response.headers.get("Content-Range", ""))
                    if not offset or not span or int(span[1]) != offset or int(span[2]) + 1 != int(span[3]):
                        receipt["resume_disabled"] = True
                        raise SourceUnavailable("Source returned an inconsistent resume byte range")
                    if expected is not None and expected != int(span[2]) - offset + 1:
                        receipt["resume_disabled"] = True
                        raise SourceUnavailable("Source range and content length disagree")
                    current_validator = response.headers.get("ETag") if validator == etag else response.headers.get("Last-Modified")
                    if current_validator and current_validator != validator:
                        receipt["resume_disabled"] = True
                        raise SourceUnavailable("Source validator changed during a ranged transfer; a complete restart is required")
                    total_expected = int(span[3])
                elif response.status == 200:
                    offset = 0
                    total_expected = expected
                else:
                    raise SourceUnavailable(f"Unexpected original HTTP status {response.status}")
                if total_expected and total_expected > ORIGINAL_LIMIT:
                    raise CollectionBlocked("NPPES original exceeds this collector's 8 GiB file allowance")
                if total_expected and shutil.disk_usage(args.workspace).free < reserve(args) + total_expected - offset:
                    raise CollectionBlocked("Insufficient free space for the announced NPPES original")
                receipt.update(etag=response.headers.get("ETag"), last_modified=response.headers.get("Last-Modified"),
                               final_address=response.geturl(), expected_bytes=total_expected, resume_disabled=False)
                common.save(receipt_path, receipt)
                checksum, size = hashlib.sha256(), offset
                last_time, last_bytes = time.monotonic(), size
                if offset:
                    with partial.open("rb") as prefix:
                        while chunk := prefix.read(BLOCK):
                            cancelled(args)
                            checksum.update(chunk)
                            if time.monotonic() - last_time >= 10:
                                report(progress, f"NPPES {candidate['month']}: resuming saved original prefix")
                                last_time = time.monotonic()
                with partial.open("ab" if offset else "wb") as output:
                    while chunk := response.read(BLOCK):
                        cancelled(args)
                        if size + len(chunk) > ORIGINAL_LIMIT:
                            raise CollectionBlocked("NPPES original exceeded the 8 GiB per-file allowance")
                        if shutil.disk_usage(directory).free < reserve(args) + len(chunk):
                            raise CollectionBlocked("NPPES disk reserve reached; partial original retained")
                        output.write(chunk)
                        checksum.update(chunk)
                        size += len(chunk)
                        if size - last_bytes >= 64 * BLOCK or time.monotonic() - last_time >= 10:
                            attempt["bytes_saved"] = size
                            common.save(receipt_path, receipt)
                            report(progress, f"NPPES {candidate['month']}: {size:,} bytes saved")
                            last_time, last_bytes = time.monotonic(), size
                    output.flush()
                    os.fsync(output.fileno())
                if not size or (total_expected is not None and size != total_expected):
                    raise SourceUnavailable("NPPES response ended before the complete advertised original")
            partial.replace(target)
            attempt.update(status="complete", ended_utc=now(), bytes_saved=size)
            receipt.update(complete=True, file_bytes=size, sha256=checksum.hexdigest(), retrieved_utc=now())
            common.save(receipt_path, receipt)
            report(progress, f"NPPES {candidate['month']}: original saved ({size:,} bytes)")
            return target, receipt
        except (InterruptedError, CollectionBlocked):
            raise
        except (OSError, HTTPException) as error:
            if not isinstance(error, (HTTPError, URLError)) and getattr(error, "errno", None) in LOCAL_ERRNOS:
                raise CollectionBlocked(str(error)) from error
            if isinstance(error, HTTPError) and error.code == 416 and offset:
                receipt["resume_disabled"] = True
                attempt.update(status="restart_required", ended_utc=now(), http_status=416)
                common.save(receipt_path, receipt)
                continue
            attempt.update(status="failed", ended_utc=now(), error=type(error).__name__,
                           message=str(error)[:700], http_status=getattr(error, "code", attempt.get("http_status")))
            save_cooldown(args, address, error)
        except SourceUnavailable as error:
            attempt.update(status="failed", ended_utc=now(), error=type(error).__name__, message=str(error))
        common.save(receipt_path, receipt)
        if attempt.get("http_status") in (401, 403, 404, 410):
            break
        if sum(item["status"] == "failed" for item in receipt["attempts"]) < 3:
            pause(args, progress, 10, "bounded original transfer retry")
    raise SourceUnavailable(f"Finite original access attempts failed: {receipt_path.relative_to(args.workspace)}")


def profile(path, candidate, receipt, month_workspace):
    cache = month_workspace / "profile.json"
    previous = read(cache)
    if previous and previous.get("source_sha256") == receipt["sha256"]:
        return previous
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        core = [member for member in members if re.search(r"(?:^|/)npidata_pfile_[0-9]{8}-([0-9]{8})\.csv$", member.filename, re.I)]
        if len(core) != 1:
            raise SourceUnavailable("Archive does not contain one unchanged CMS NPPES main CSV")
        match = re.search(r"-([0-9]{8})\.csv$", core[0].filename, re.I)
        snapshot_date = datetime.strptime(match[1], "%Y%m%d").date().isoformat()
        # Release-month labels and the actual extraction date are different
        # source facts. Do not silently substitute an unrelated/current extract.
        release_date = datetime.strptime(candidate["month"] + "-01", "%Y-%m-%d").date()
        extraction_date = datetime.strptime(snapshot_date, "%Y-%m-%d").date()
        if (not "2017-01-01" <= snapshot_date <= "2025-12-31"
                or abs((extraction_date - release_date).days) > 62):
            raise SourceUnavailable("Monthly ZIP contains an unrelated extraction vintage")
        rows, missing_npi, nonstandard_npi = 0, 0, 0
        with archive.open(core[0]) as binary, io.TextIOWrapper(binary, encoding="utf-8-sig", errors="surrogateescape", newline="") as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames or []
            if not REQUIRED_FIELDS <= set(fields) or len(fields) != len(set(fields)):
                raise SourceUnavailable("Raw NPPES CSV lacks the expected native identifier/location/taxonomy fields")
            for item in reader:
                if None in item or None in item.values():
                    raise SourceUnavailable("NPPES CSV sample is not rectangular")
                rows += 1
                missing_npi += not item["NPI"]
                nonstandard_npi += bool(item["NPI"]) and not bool(re.fullmatch(r"[0-9]{10}", item["NPI"]))
                if rows >= 100:
                    break
        if not rows:
            raise SourceUnavailable("NPPES main CSV is empty")
    result = dict(source_sha256=receipt["sha256"], release_month=candidate["month"], extraction_date=snapshot_date,
                  main_csv=core[0].filename, columns=fields, sample_rows_checked=rows,
                  sample_missing_npi=missing_npi, sample_nonstandard_npi=nonstandard_npi,
                  total_records=None, record_count_basis="Not counted; bounded header and 100-row schema sample only",
                  native_time_step="monthly provider registry snapshot", native_geography="native provider practice and mailing address fields",
                  reader="zip_csv", encoding="utf-8-sig", decode_errors="surrogateescape", preserve_values_as="source strings and blanks",
                  members=[dict(name=item.filename, compressed_bytes=item.compress_size, uncompressed_bytes=item.file_size) for item in members],
                  representation="Unchanged complete CMS source ZIP; no NBER processed-table substitution")
    common.save(cache, result)
    return result


def prepare_month(args, candidate, month_workspace, progress):
    package_path = month_workspace / "package" / "package.json"
    if package_path.exists():
        return package_path.parent
    path, receipt = download(args, candidate, month_workspace, progress)
    details = profile(path, candidate, receipt, month_workspace)
    if path.stat().st_size > PART_LIMIT and shutil.disk_usage(month_workspace).free < reserve(args) + path.stat().st_size:
        raise CollectionBlocked("Insufficient free space to split the oversized source ZIP above the configured disk reserve")
    cancelled(args)
    records, originals = split_original(path, receipt, month_workspace / "release-assets")
    month_args = SimpleNamespace(**{**vars(args), "workspace": month_workspace})
    report(progress, f"NPPES {candidate['month']}: publishing original Release asset")
    publication = common.publish_originals(month_args, records, originals,
        f"{args.snapshot}-nppes-{candidate['month']}",
        "CMS NPPES original monthly public-use ZIP. NBER is identified when it supplied the unchanged source mirror. "
        "Sequential byte parts are used only when required by the asset limit. No federal or NBER endorsement is implied.")
    package = common.new_package(args.snapshot, "row_26")
    # Names are scoped by month to avoid collisions between publisher variants.
    logical_prefix = f"nppes/{candidate['month']}/"
    for name, asset in publication["assets"].items():
        logical = logical_prefix + name
        entry = dict(release_asset_id=asset["id"], asset_url=asset["browser_download_url"],
                     file_bytes=records[name]["file_bytes"], sha256=records[name]["sha256"],
                     source_address=receipt["source_address"], release_asset_name=name)
        package["external_originals"][logical] = entry
        common.add_public_asset(package, logical, asset)
        common.track_external_reclaim(package, logical, originals[name], entry)
    if len(records) == 1:
        logical = logical_prefix + next(iter(records))
        common.track_external_reclaim(package, logical, path, package["external_originals"][logical])
    else:
        common.track_split_reclaim(package, path, receipt["sha256"], receipt["file_bytes"], list(package["external_originals"]))
    public = dict(version=VERSION, source_row=26, source_name="Centers for Medicare & Medicaid Services, NPPES",
                  snapshot=args.snapshot, release_month=candidate["month"], extraction_date=details["extraction_date"],
                  coverage_start=details["extraction_date"], coverage_end=details["extraction_date"],
                  native_time_step=details["native_time_step"], native_geography=details["native_geography"],
                  file_name=path.name, file_bytes=receipt["file_bytes"], sha256=receipt["sha256"],
                  source_address=candidate["address"], listing_address=candidate["listing_address"],
                  retrieved_utc=receipt["retrieved_utc"], source_delivery=candidate["kind"],
                  source_page=NBER_PAGE, doi="https://doi.org/10.60592/bjwk-8n62", profile=details,
                  terms=dict(source_policy=CMS_DISSEMINATION, federal_works_reuse=CMS_REUSE,
                             mirror_general_terms="https://www.nber.org/terms-and-conditions",
                             basis="Unchanged CMS federal public-use source original; retain attribution and imply no endorsement. "
                                   "CMS discusses public sharing of its dissemination files. NBER general terms recognize permissions from its licensors; "
                                   "this assessment does not waive those terms or cover NBER processed derivatives.",
                             deactivation_note="CMS recommends that public website displays limit deactivated NPIs to NPI and deactivation date."),
                  assets=[dict(logical_name=name, **entry) for name, entry in package["external_originals"].items()],
                  reassembly="If multiple assets are listed, concatenate their bytes in listed order to restore the original ZIP before reading.",
                  validation="Streaming source SHA-256, ZIP member inventory and bounded native schema sample; no full CSV rescan",
                  temporal_note="Release month labels a published snapshot; the native CSV filename supplies extraction date. Neither is an event interval.")
    sidecar = month_workspace / "original.sidecar.json"
    common.save(sidecar, public)
    common.add_file(package, sidecar, logical_prefix + "original.sidecar.json")
    common.finish(month_workspace, package)
    report(progress, f"NPPES {candidate['month']}: month package ready for durable checkpoint")
    return package_path.parent


def registered_month(args, month):
    row = args.repo / "snapshots" / args.snapshot / "row_26"
    manifest = read(row / "manifest.json", {})
    relative = f"nppes/{month}/original.sidecar.json"
    if relative not in manifest.get("files", {}) or not (row / relative).is_file():
        return False
    sidecar = common.read(row / relative)
    return (sidecar.get("release_month") == month and bool(sidecar.get("assets"))
            and all(manifest.get("external_originals", {}).get(item["logical_name"], {}).get("sha256") == item["sha256"]
                    for item in sidecar["assets"]))


def final_package(args, disposition, inventory, failures):
    workspace = args.workspace / "closure"
    workspace.mkdir(parents=True, exist_ok=True)
    package = common.new_package(args.snapshot, "row_26")
    for name, value in (("disposition.json", disposition), ("inventory.json", inventory), ("month-access-failures.json", failures)):
        path = workspace / name
        common.save(path, value)
        common.add_file(package, path, f"collection-finish/{name}")
    common.finish(workspace, package)
    prefix = f"snapshots/{args.snapshot}/row_26/"
    return dict(row=26, status=disposition["status"], disposition=disposition, registration_required=True,
                candidate=str(workspace / "package"),
                publication_paths=[prefix + name for name in package["files"]] +
                                  [prefix + "manifest.json", f"snapshots/{args.snapshot}/manifest.json"])


def run(args, checkpoint=None, progress=None):
    args.repo, args.workspace = Path(args.repo), Path(args.workspace)
    args.workspace.mkdir(parents=True, exist_ok=True)
    inventory, failures, collected = None, read(args.workspace / "month-access-failures.json", {}), []
    try:
        # Reuse a registered final decision verbatim. Rebuilding it with a new
        # timestamp after a publication interruption would conflict with the
        # immutable snapshot files registered by the preceding run.
        row = args.repo / "snapshots" / args.snapshot / "row_26"
        manifest = read(row / "manifest.json", {})
        final_names = ("disposition.json", "inventory.json", "month-access-failures.json")
        if all(f"collection-finish/{name}" in manifest.get("files", {}) and (row / "collection-finish" / name).is_file()
               for name in final_names):
            previous = common.read(row / "collection-finish/disposition.json")
            if previous.get("version") == VERSION and previous.get("status") in ("collected", "excluded"):
                if not all(registered_month(args, month) for month in previous.get("collected_months", [])):
                    raise CollectionBlocked("Registered NPPES closeout refers to a missing monthly original registration")
                return final_package(args, previous, common.read(row / "collection-finish/inventory.json"),
                                     common.read(row / "collection-finish/month-access-failures.json"))
        inventory = discovery(args, progress)
        for month in MONTHS:
            cancelled(args)
            if registered_month(args, month):
                # If a prior run stopped after local integration but before a
                # push, repeat its idempotent checkpoint before trusting closure.
                prepared = args.workspace / "months" / month / "package"
                if checkpoint and (prepared / "package.json").is_file():
                    marker = prepared.parent / "checkpoint-complete.json"
                    if not marker.is_file():
                        checkpoint(prepared)
                        common.save(marker, dict(completed_utc=now()))
                collected.append(month)
                continue
            candidates = inventory["candidates"].get(month, [])
            for candidate in candidates:
                if candidate["address"] in failures.get(month, {}):
                    continue
                workspace = args.workspace / "months" / month
                workspace.mkdir(parents=True, exist_ok=True)
                try:
                    prepared = prepare_month(args, candidate, workspace, progress)
                except (SourceUnavailable, zipfile.BadZipFile, UnicodeError, csv.Error) as error:
                    key = hashlib.sha256(candidate["address"].encode()).hexdigest()[:16]
                    transfer = read(workspace / "originals" / key / "transfer.json", {})
                    failures.setdefault(month, {})[candidate["address"]] = dict(
                        reason=str(error), recorded_utc=now(), candidate=candidate, transfer=transfer)
                    common.save(args.workspace / "month-access-failures.json", failures)
                    report(progress, f"NPPES {month}: source candidate exhausted or unsuitable; access evidence retained")
                    continue
                if checkpoint is None:
                    disposition = dict(status="ready", state="Blocked", reason="One monthly original is prepared; durable checkpoint is required before the next month.",
                                       month=month, collected_months=collected, evidence=[candidate["listing_address"]])
                    return dict(row=26, status="ready", disposition=disposition, registration_required=True,
                                candidate=str(prepared), publication_paths=[f"snapshots/{args.snapshot}/row_26", f"snapshots/{args.snapshot}/manifest.json"])
                checkpoint(prepared)
                common.save(workspace / "checkpoint-complete.json", dict(completed_utc=now()))
                if not registered_month(args, month):
                    raise CollectionBlocked("Month callback returned without registering the NPPES original")
                collected.append(month)
                report(progress, f"NPPES {month}: publication and metadata checkpoint complete")
                break
        if inventory.get("unresolved_raw_links"):
            raise CollectionBlocked(f"{len(inventory['unresolved_raw_links'])} actual NBER raw ZIP links have unrecognized month filenames; "
                                    "known months were processed, but these links require parser support before the source can be closed")
        missing = sorted(set(MONTHS) - set(collected))
        disposition = dict(version=VERSION, status="collected" if collected else "excluded",
                           state="Complete with limitations" if collected else "Excluded from first version",
                           reason=(f"Collected and durably checkpointed {len(collected)} actual monthly CMS NPPES originals. "
                                   f"{len(missing)} study-period months remain excluded from this first version after the bounded documented source pass."
                                   if collected else "No study-period raw monthly original was obtainable through the bounded CMS/NBER source discovery and access pass. "
                                   "Row 26 is excluded from this first version on recorded technical access/availability evidence, not on a restriction inferred from NBER boilerplate."),
                           as_of_utc=inventory["completed_utc"], collected_months=collected, missing_months=missing,
                           expected_month_count=len(MONTHS), collected_original_count=len(collected),
                           observations_count=None if collected else 0, full_study_coverage=not missing,
                           missing_month_disposition="Excluded from this first version only; no claim of permanent global inaccessibility",
                           evidence=inventory["evidence"], access_evidence=failures,
                           evidence_files=["collection-finish/inventory.json", "collection-finish/month-access-failures.json"],
                           source_scope="Unchanged CMS public NPPES originals, including NBER raw mirrors; no processed derivative or 2026 substitute")
        common.save(args.workspace / "disposition.json", disposition)
        return final_package(args, disposition, inventory, failures)
    except InterruptedError:
        raise
    except Exception as error:
        disposition = dict(status="blocked", state="Blocked", reason=f"{type(error).__name__}: {error}",
                           recorded_utc=now(), collected_months=collected,
                           evidence_files=[str(args.workspace / "inventory.json"), str(args.workspace / "month-access-failures.json")],
                           retry_policy="Retain prepared originals, range checkpoints, publication receipts and finite source-attempt history; do not classify local/publication failures as exclusions")
        common.save(args.workspace / "disposition.json", disposition)
        return dict(row=26, status="blocked", disposition=disposition, registration_required=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--snapshot", default="first-2025-12")
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--work-root", type=Path)
    parser.add_argument("--reserve-gb", type=float, default=5)
    print(json.dumps(run(parser.parse_args()), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
