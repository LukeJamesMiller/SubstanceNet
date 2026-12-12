#!/usr/bin/env python3
"""Recover the Q1 2025 QIES extract from its CMS versioned public API.

The saved catalog's CLIA download filename is not used. CMS explicitly maps
the fixed UUID below to Q1 2025 QIES. Raw response bytes are retained in gzip
pages and published together; their JSON values remain unchanged.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import zipfile

try:
    from . import source_pipeline as common
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import source_pipeline as common

VERSION = "2026-12-cms-qies-api-1"
DATASET_UUID = "315bbdac-3888-43d9-9012-a9a2e29ca179"
BASE = f"https://data.cms.gov/data-api/v1/dataset/{DATASET_UUID}"
DOCUMENTATION = ("https://data.cms.gov/provider-characteristics/hospitals-and-other-facilities/"
                 "provider-of-services-file-quality-improvement-and-evaluation-system/api-docs")
DESCRIPTOR = "api-pages/qies-2025-01-01.json"
PAGE_SIZE = 2000
MAX_RESPONSE_BYTES = 128_000_000
AGENT = "SubstanceNet-collector (research dataset; University of Missouri-Kansas City)"
REQUIRED_FIELDS = {"PRVDR_NUM", "STATE_CD", "ZIP_CD", "FAC_NAME", "PRVDR_CTGRY_CD",
                   "FIPS_STATE_CD", "FIPS_CNTY_CD", "BED_CNT", "ALCHL_DRUG_SRVC_CD"}


def now():
    return datetime.now(timezone.utc).isoformat()


def _read(path, default=None):
    return common.read(path) if Path(path).is_file() else default


def _report(progress, message):
    if progress:
        progress(message)
    else:
        print(message, flush=True)


def _reserve(args):
    return int(float(getattr(args, "reserve_gb", 5)) * 1024 ** 3)


def _pause(args, progress, seconds, label):
    deadline = time.monotonic() + seconds
    while deadline > time.monotonic():
        if getattr(args, "cancelled", lambda: False)():
            raise InterruptedError("Collection stopped; completed CMS pages retained")
        remaining = deadline - time.monotonic()
        _report(progress, f"CMS Q1 2025: {label}; {remaining:.0f} seconds remaining")
        time.sleep(min(30, remaining))


def _request(args, address, key, progress):
    """Three attempts per request, saved across restarts; no expired reset loop."""
    if getattr(args, "cancelled", lambda: False)():
        raise InterruptedError("Collection stopped; completed CMS pages retained")
    path = args.workspace / "requests" / f"{key}.json"
    receipt = _read(path, dict(address=address, attempts=[]))
    if receipt["address"] != address:
        raise ValueError("CMS request receipt addresses differ")
    cooldown_path = args.workspace / "cooldown.json"
    cooldown = _read(cooldown_path, {})
    if cooldown.get("until", 0) > time.time():
        _pause(args, progress, cooldown["until"] - time.time(), "publisher cooldown")
    for previous in receipt["attempts"]:
        if previous.get("status") == "started":
            previous.update(status="interrupted", ended_utc=now())
    common.save(path, receipt)
    if receipt["attempts"] and receipt["attempts"][-1].get("retryable") is False:
        raise RuntimeError(f"CMS request has a saved non-transient failure; see {path}")
    while len(receipt["attempts"]) < 3:
        if getattr(args, "cancelled", lambda: False)():
            raise InterruptedError("Collection stopped; completed CMS pages retained")
        if shutil.disk_usage(args.workspace).free < _reserve(args) + MAX_RESPONSE_BYTES:
            raise OSError("Insufficient free space for a CMS response; completed pages retained")
        _pause(args, progress, 2, "request pacing")
        attempt = dict(started_utc=now(), status="started", bytes=0)
        receipt["attempts"].append(attempt)
        common.save(path, receipt)
        try:
            request = Request(address, headers={"User-Agent": AGENT, "Accept": "application/json",
                                                "Accept-Encoding": "identity"})
            with urlopen(request, timeout=300) as response:
                attempt.update(http_status=response.status,
                               content_type=response.headers.get("Content-Type"),
                               final_address=response.geturl())
                if response.status != 200 or not response.geturl().startswith(BASE + "/"):
                    raise ValueError("CMS API returned an unexpected status or redirect")
                parts, size = [], 0
                while block := response.read(1024 * 1024):
                    if getattr(args, "cancelled", lambda: False)():
                        raise InterruptedError("Collection stopped; completed CMS pages retained")
                    size += len(block)
                    if size > MAX_RESPONSE_BYTES:
                        raise ValueError("CMS API response exceeded its per-page bound")
                    parts.append(block)
                body = b"".join(parts)
                expected = response.headers.get("Content-Length")
                if not body or (expected is not None and size != int(expected)):
                    raise ValueError("CMS API response was empty or truncated")
                value = json.loads(body)
            attempt.update(status="complete", ended_utc=now(), bytes=len(body),
                           sha256=hashlib.sha256(body).hexdigest())
            common.save(path, receipt)
            return body, value
        except Exception as exc:
            status = exc.code if isinstance(exc, HTTPError) else attempt.get("http_status")
            attempt.update(status="failed", ended_utc=now(), error=type(exc).__name__,
                           message=str(exc), http_status=status)
            if isinstance(exc, InterruptedError):
                attempt["status"] = "interrupted"
                common.save(path, receipt)
                raise
            retryable = (status in (408, 429, 500, 502, 503, 504)
                         or (not isinstance(exc, HTTPError)
                             and isinstance(exc, (TimeoutError, URLError, ConnectionError))))
            attempt["retryable"] = retryable
            retry_after = exc.headers.get("Retry-After") if isinstance(exc, HTTPError) else None
            if retry_after is not None or status == 429:
                try:
                    until = time.time() + int(retry_after)
                except (TypeError, ValueError):
                    try:
                        until = parsedate_to_datetime(retry_after).timestamp()
                    except (TypeError, ValueError, AttributeError):
                        until = time.time() + 300
                common.save(cooldown_path, dict(until=max(until, time.time() + 1), address=address))
                attempt["retry_after"] = retry_after
                common.save(path, receipt)
                raise RuntimeError("CMS publisher cooldown saved; completed pages retained") from exc
            common.save(path, receipt)
            if not retryable or len(receipt["attempts"]) >= 3:
                raise
            _pause(args, progress, 10 * len(receipt["attempts"]), "retry after transport error")
    raise RuntimeError(f"CMS request exhausted its saved attempts: {path}")


def _statistics(args, label, progress):
    path = args.workspace / f"statistics-{label}.json"
    if path.is_file():
        return common.read(path)
    body, value = _request(args, BASE + "/data-viewer/stats", f"statistics-{label}", progress)
    total = value.get("data", {}).get("total_rows")
    if not value.get("meta", {}).get("success") or not isinstance(total, int) or not 0 < total < 1_000_000:
        raise ValueError("CMS QIES statistics have no plausible source record count")
    record = dict(total_rows=total, response=value, source_address=BASE + "/data-viewer/stats",
                  response_sha256=hashlib.sha256(body).hexdigest(), retrieved_utc=now())
    common.save(path, record)
    return record


def _collect_pages(args, progress):
    state_path = args.workspace / "pages.json"
    state = _read(state_path, dict(version=VERSION, dataset_uuid=DATASET_UUID, pages=[], fields=None,
                                  records=0, records_by_state={}, status="collecting"))
    if state.get("dataset_uuid") != DATASET_UUID or state.get("version") != VERSION:
        raise ValueError("CMS workspace belongs to a different extract or collector")
    initial = _statistics(args, "before", progress)
    expected = initial["total_rows"]
    state["expected_records"] = expected
    for page in state["pages"]:
        path = args.workspace / page["file"]
        if not path.is_file() or path.stat().st_size != page["bytes"]:
            raise ValueError("Saved CMS response page is missing or changed")
    if sum(page["records"] for page in state["pages"]) != state["records"]:
        raise ValueError("Saved CMS page counts disagree")
    seen_responses = {page["response_sha256"] for page in state["pages"]}
    counts = Counter(state["records_by_state"])
    while state["records"] < expected:
        if getattr(args, "cancelled", lambda: False)():
            raise InterruptedError("Collection stopped; completed CMS pages retained")
        offset = state["records"]
        size = min(PAGE_SIZE, expected - offset)
        name = f"page-{len(state['pages']) + 1:05d}.json.gz"
        path = args.workspace / "pages" / name
        address = BASE + f"/data?size={size}&offset={offset}"
        _report(progress, f"CMS Q1 2025: requesting records {offset + 1:,}–{offset + size:,} of {expected:,}")
        body, records = _request(args, address, path.stem, progress)
        if not isinstance(records, list) or len(records) != size:
            raise ValueError("CMS page count differs from its fixed-version statistics")
        fields = list(records[0]) if records and isinstance(records[0], dict) else []
        if not REQUIRED_FIELDS <= set(fields):
            raise ValueError("CMS Q1 2025 API lacks the required QIES hospital/non-hospital fields")
        if state["fields"] is not None and fields != state["fields"]:
            raise ValueError("CMS QIES schema changed between pages")
        state["fields"] = fields
        blanks = 0
        for record in records:
            if not isinstance(record, dict) or list(record) != fields:
                raise ValueError("CMS QIES page contains inconsistent fields")
            if any(value is not None and not isinstance(value, str) for value in record.values()):
                raise ValueError("CMS QIES identifier/value representation changed")
            counts[record["STATE_CD"] or ""] += 1
            blanks += not record["PRVDR_NUM"]
        raw_digest = hashlib.sha256(body).hexdigest()
        if raw_digest in seen_responses:
            raise ValueError("CMS repeated a prior response at a different offset")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".partial")
        with temporary.open("wb") as output:
            with gzip.GzipFile(fileobj=output, mode="wb", filename="", mtime=0) as compressed:
                compressed.write(body)
        temporary.replace(path)
        page = dict(file=str(path.relative_to(args.workspace)), bytes=path.stat().st_size,
                    sha256=common.digest(path), response_sha256=raw_digest, response_bytes=len(body),
                    source_address=address, records=len(records), offset=offset, requested_size=size,
                    blank_provider_identifiers=blanks, retrieved_utc=now())
        state["pages"].append(page)
        state["records"] += len(records)
        state["records_by_state"] = dict(counts)
        seen_responses.add(raw_digest)
        common.save(state_path, state)
        _report(progress, f"CMS Q1 2025: {state['records']:,}/{expected:,} records saved; {len(state['pages'])} pages")
    if state.get("status") != "complete":
        final = _statistics(args, "after", progress)
        if final["total_rows"] != expected:
            raise ValueError("CMS extract count changed during acquisition; pages retained for review")
        _, terminal = _request(args, BASE + f"/data?size=1&offset={expected}", "terminal", progress)
        if terminal != []:
            raise ValueError("CMS returned records beyond its reported total")
        state.update(status="complete", completed_utc=now())
        common.save(state_path, state)
    return state


def run(args, checkpoint=None, progress=None):
    args.repo, args.workspace = Path(args.repo), Path(args.workspace)
    args.workspace.mkdir(parents=True, exist_ok=True)
    package_dir = args.workspace / "package"
    registered = args.repo / "snapshots" / args.snapshot / "row_29" / DESCRIPTOR
    manifest = _read(registered.parent.parent / "manifest.json", {})
    if DESCRIPTOR in manifest.get("files", {}) and registered.is_file():
        descriptor = common.read(registered)
        if descriptor.get("dataset_uuid") != DATASET_UUID or descriptor.get("status") != "complete":
            raise ValueError("Registered CMS recovery descriptor is inconsistent")
        reclaimed = _read(package_dir / "reclaimed.json")
        if checkpoint and (package_dir / "package.json").is_file() and (not reclaimed or reclaimed.get("skipped")):
            checkpoint(package_dir)
        return dict(row=29, status="collected", state="Complete with limitations", records=descriptor["records"],
                    reason="Q1 2025 QIES is already registered from its versioned CMS API.", evidence=DESCRIPTOR)
    if (package_dir / "package.json").is_file():
        package = common.read(package_dir / "package.json")
        if package.get("row") != "row_29" or package.get("snapshot") != args.snapshot:
            raise ValueError("CMS prepared package belongs to another snapshot")
        if checkpoint:
            checkpoint(package_dir)
        return dict(row=29, status="collected" if checkpoint else "prepared",
                    state="Complete with limitations" if checkpoint else "In progress", package=str(package_dir),
                    registration_required=not bool(checkpoint),
                    reason="Q1 2025 QIES recovery package is ready.", evidence=DESCRIPTOR)
    state = _collect_pages(args, progress)
    name = f"{args.snapshot}-cms-qies-2025-01-01-api-pages.zip"
    archive = args.workspace / name
    if not archive.is_file():
        if shutil.disk_usage(args.workspace).free < _reserve(args) + sum(page["bytes"] for page in state["pages"]):
            raise OSError("Insufficient free space to bundle CMS pages; saved pages retained")
        temporary = archive.with_suffix(".zip.partial")
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as bundle:
            for page in state["pages"]:
                bundle.write(args.workspace / page["file"], page["file"])
            bundle.write(args.workspace / "pages.json", "pages.json")
            for label in ("before", "after"):
                bundle.write(args.workspace / f"statistics-{label}.json", f"statistics-{label}.json")
        temporary.replace(archive)
    record = dict(file_name=name, file_bytes=archive.stat().st_size, sha256=common.digest(archive),
                  source_address=BASE + "/data")
    _report(progress, f"CMS Q1 2025: publishing {state['records']:,} records in {len(state['pages'])} saved response pages")
    published = common.publish_originals(args, {name: record}, {name: archive},
        f"{args.snapshot}-cms-qies-2025-01-01-api-pages",
        "CMS Q1 2025 QIES hospital and non-hospital provider extract. Original API response bytes retained "
        "in gzip pages inside a ZIP bundle. This is an API representation, not the ambiguous CLIA CSV. "
        "No federal endorsement is implied.")
    asset = published["assets"][name]
    external = dict(release_asset_id=asset["id"], asset_url=asset["browser_download_url"],
                    file_bytes=record["file_bytes"], sha256=record["sha256"], source_address=BASE + "/data",
                    dataset_uuid=DATASET_UUID, representation="CMS JSON API response pages")
    package = common.new_package(args.snapshot, "row_29")
    package["external_originals"][name] = external
    common.add_public_asset(package, name, asset)
    common.track_external_reclaim(package, name, archive, external)
    descriptor = dict(state, source_row=29, source_name="Centers for Medicare & Medicaid Services",
        documentation=DOCUMENTATION, api_documentation="https://data.cms.gov/api-docs",
        source_address=BASE + "/data", source_quarter="Q1 2025", observation_date="2025-01-01",
        coverage_start="2025-01-01", coverage_end="2025-01-01",
        native_time_step="point-in-time quarterly extract", family="qies",
        time_interpretation="The date is the Q1 2025 quarter-start label. It is not an independently verified "
                            "extraction day or an observation interval of facility activity. Do not carry records "
                            "across January through March without a separate construction decision.",
        source_label_basis="CMS API documentation maps Q1 2025 QIES to this exact dataset UUID",
        representation="ZIP of unchanged JSON response bytes compressed separately with gzip",
        native_reader="Open ZIP; for each pages entry in listed order, gzip.decompress(member), then json.loads. "
                      "Concatenate the arrays without converting strings or missing values.",
        bundle=dict(file_name=name, **external),
        native_geography="Native provider addresses and county identifiers; no inferred location or boundary vintage",
        limitation="API representation is retained separately. No assertion of byte equality to the catalog's conflicting CSV.",
        validation="QIES-specific fields, consistent schema, string identifiers, page counts, fixed UUID, "
                   "total count before and after, and empty terminal response", reuse_decision="Existing CMS Q-032 authorization",
        collector=dict(path="adapters/cms_qies_collection_finish.py", version=VERSION))
    descriptor_path = args.workspace / "qies-2025-01-01.json"
    common.save(descriptor_path, descriptor)
    common.add_file(package, descriptor_path, DESCRIPTOR)
    for page in state["pages"]:
        path = args.workspace / page["file"]
        package.setdefault("reclaim_candidates", []).append(dict(path=str(path), bytes=page["bytes"],
            sha256=page["sha256"], stat=common.stat_identity(path),
            derived_outputs={DESCRIPTOR: package["files"][DESCRIPTOR]["sha256"]}))
    common.finish(args.workspace, package)
    if checkpoint:
        checkpoint(package_dir)
    return dict(row=29, status="collected" if checkpoint else "prepared",
                state="Complete with limitations" if checkpoint else "In progress", records=state["records"],
                registration_required=not bool(checkpoint),
                package=str(package_dir), evidence=DESCRIPTOR,
                reason=("Recovered Q1 2025 QIES from its CMS versioned API; catalog CLIA filename not used."
                        if checkpoint else "Q1 2025 QIES API recovery is prepared and requires snapshot registration."))
