#!/usr/bin/env python3
"""Collect approved CMS/FCC native originals without redundant reconstruction."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

sys.path.insert(0, str(Path(__file__).resolve().parent))
import source_pipeline as common

VERSION = "2026-12-native-originals-1"
FCC_TRANSFER_VERSION = "2026-12-fcc-transfer-3"
FCC_TRANSFER_ATTEMPTS = 5
FCC_SOCKET_IDLE_SECONDS = 180
FCC_RETRY_BACKOFF_SECONDS = 300
FCC_MAX_RETRY_BACKOFF_SECONDS = 1800
FCC_WORKSPACE_BYTES = 12_000_000_000
FCC_PREPARATION_REVISION = "2026-12-fcc-parallel-1"
FCC_PARTITION_REVISION = "2026-12-fcc-partitions-1"
FCC_PARTITION_SLICE_BYTES = 512_000_000
FCC_TASK_TIMEOUT_SECONDS = 86_400
FCC_REQUEST_INTERVAL_SECONDS = 5
CMS_HOLDS = {
    ("qies", "2025-01-01"): "CMS catalog label conflicts with the CLIA filename; retain the existing hold.",
}
MIN_FREE = 5_000_000_000
PART_LIMIT = 1_900_000_000
BUFFER = 1024 * 1024
AGENT = "SubstanceNet-collector (research dataset; University of Missouri-Kansas City)"


def now():
    return datetime.now(timezone.utc).isoformat()


def _json(path, default=None):
    return common.read(path) if Path(path).exists() else default


def cms_inventory(repository, snapshot):
    paths = sorted((repository / "access_test/row_29").glob("*/storage-inventory.csv"))
    if not paths:
        return [], ["CMS storage inventory is missing."], None
    # The existing collector also binds this one saved storage inventory.
    if len(paths) != 1:
        raise ValueError("CMS inventory is ambiguous; select a specific saved inventory.")
    manifest = _json(repository / "snapshots" / snapshot / "row_29/manifest.json", {})
    known = {item["source_address"] for item in manifest.get("external_originals", {}).values()}
    rows, gaps, identities = [], [], set()
    with paths[0].open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["scope"] != "in-period observation":
                continue
            family, quarter = row["family"], row["quarter_start"]
            if family not in {"qies", "iqies", "clia"} or not re.fullmatch(r"20(?:1[7-9]|2[0-5])-(?:01|04|07|10)-01", quarter):
                raise ValueError("CMS inventory contains an unsupported product or study-period quarter.")
            if row["csv_url"] in known:
                continue
            if (family, quarter) in CMS_HOLDS:
                gaps.append(f"CMS {family} {quarter}: {CMS_HOLDS[(family, quarter)]}")
                continue
            address = urlsplit(row["csv_url"])
            if (address.scheme, address.hostname) != ("https", "data.cms.gov") or address.query or address.fragment:
                raise ValueError("CMS inventory contains an unapproved data host or query.")
            name = unquote(Path(address.path).name)
            if not name.lower().endswith(".csv") or Path(name).name != name:
                raise ValueError("CMS native original has an invalid filename.")
            identity = family, quarter
            if identity in identities:
                raise ValueError("CMS inventory repeats a family and quarter.")
            identities.add(identity)
            rows.append(dict(row, file_name=name, inventory_path=str(paths[0].relative_to(repository))))
    return sorted(rows, key=lambda row: (row["family"], row["quarter_start"])), gaps, paths[0]


def fcc_inventory(repository, snapshot):
    from fcc_paged_pipeline import registered_api_complete
    path = repository / "collection_records/fcc-form477/2017-06/inventory.json"
    if not path.exists():
        return [], ["FCC historical Form 477 catalog inventory is missing."], None
    inventory = common.read(path)
    manifest = _json(repository / "snapshots" / snapshot / "row_50/manifest.json", {})
    known = {item["source_address"] for item in manifest.get("external_originals", {}).values()}
    by_date = {}
    for release in inventory["releases"]:
        date = release["observation_date"]
        if not "2017-01-01" <= date <= "2025-12-31":
            continue
        identifier = release["id"]
        expected = f"https://opendata.fcc.gov/api/v3/views/{identifier}/export.csv?accessType=DOWNLOAD"
        if not re.fullmatch(r"[a-z0-9]{4}-[a-z0-9]{4}", identifier) or release["bulk_csv"] != expected:
            raise ValueError("FCC inventory route is not the reviewed historical Form 477 export.")
        match = re.search(r"\bV([0-9]+)\b", release["title"], re.I)
        edition = int(match.group(1)) if match else 0
        prior = by_date.get(date)
        if prior is None or edition > prior[0]:
            by_date[date] = edition, release
        elif edition == prior[0] and identifier != prior[1]["id"]:
            raise ValueError("FCC has multiple undistinguished editions for one date.")
    selected = [release for _, release in sorted(by_date.values(), key=lambda item: item[1]["observation_date"])
                if release["bulk_csv"] not in known and not registered_api_complete(repository, snapshot, release, manifest)]
    gaps = ["FCC: saved approved historical catalog ends June 2021. Later historical Form 477 periods are not represented by this inventory; no Broadband Data Collection substitute is selected."]
    return selected, gaps, path


def build_tasks(repository, snapshot, work_root, runtime_path):
    """Produce finite tasks from saved publisher inventories, without network I/O."""
    repository, work_root, runtime_path = map(lambda path: Path(path).resolve(), (repository, work_root, runtime_path))
    tasks, publication_paths, gaps = [], {}, []
    adapter = runtime_path / "adapters/cms_fcc_pipeline.py"
    integrate = runtime_path / "adapters/source_pipeline.py"
    base = work_root / "source-workflows" / snapshot
    cms, cms_gaps, _ = cms_inventory(repository, snapshot)
    fcc, fcc_gaps, _ = fcc_inventory(repository, snapshot)
    gaps.extend(cms_gaps + fcc_gaps)
    for mode, entries, row in (("cms", cms, "row_29"), ("fcc", fcc, "row_50")):
        for item in entries:
            key = f"cms-{item['family']}-{item['quarter_start']}" if mode == "cms" else f"fcc-{item['id']}"
            workspace = base / key
            prepare_id, import_id = key + "-prepare", key + "-import"
            argument = f"{item['family']}:{item['quarter_start']}" if mode == "cms" else item["id"]
            source_adapter = adapter if mode == "cms" else runtime_path / "adapters/fcc_paged_pipeline.py"
            argv = ["{python}", str(source_adapter), mode if mode == "cms" else "run", "--repo", str(repository), "--snapshot", snapshot,
                    "--workspace", str(workspace), "--work-root", str(work_root), "--item", argument]
            reserve = max(512_000_000, int(item.get("advertised_bytes") or 0) * 2) if mode == "cms" else FCC_WORKSPACE_BYTES
            description = f"Collect, check and publish native {key}" if mode == "cms" else f"Collect, check and publish historical {key} source responses"
            dependencies = []
            partitioned = False
            if mode == "fcc":
                # A complete old acquisition or prepared package keeps its old
                # task definition and packaging receipts. Only unfinished
                # acquisitions need a new partition plan.
                legacy_state = _json(workspace / "api-pages-v1/state.json", {})
                prepared = (workspace / "complete.json").is_file() and (workspace / "package/package.json").is_file()
                complete_legacy = legacy_state.get("status") == "complete"
                partitioned = not (prepared or complete_legacy)
                if partitioned:
                    seed_id = key + "-seed"
                    common_arguments = argv[3:]
                    tasks.append(dict(id=seed_id, description=f"Plan small download jobs for FCC {item['id']}",
                                      argv=["{python}", str(source_adapter), "seed", *common_arguments],
                                      cwd=str(workspace), resources=[f"fcc-release:{item['id']}"],
                                      timeout_seconds=900, resumable=True, reserve_bytes=64_000_000,
                                      outputs=[str(workspace / "api-pages-v1/partition-seed.json")],
                                      revision=FCC_PARTITION_REVISION))
                    dependencies.append(seed_id)
                    partition_plan = _json(workspace / "api-pages-v1/partition-plan.json", {})
                    partitions = partition_plan.get("partitions", [])
                    if partition_plan and (partition_plan.get("dataset_id") != item['id'] or not isinstance(partitions, list)):
                        raise ValueError("FCC partition plan does not match the selected edition.")
                    seen = set()
                    for partition in partitions:
                        partition_id = partition.get("id", "")
                        if not re.fullmatch(r"p[0-9]{4}", partition_id) or partition_id in seen:
                            raise ValueError("FCC partition plan contains a repeated or invalid job identifier.")
                        seen.add(partition_id)
                        task_id = key + "-partition-" + partition_id
                        label = str(partition.get("label") or partition.get("predicate") or partition_id)
                        tasks.append(dict(id=task_id, description=f"Download FCC {item['id']} {partition_id}: {label}",
                                          argv=["{python}", str(source_adapter), "partition", *common_arguments,
                                                "--partition", partition_id, "--page-budget", "5"],
                                          cwd=str(workspace), dependencies=[seed_id],
                                          resources=[f"fcc-partition:{item['id']}:{partition_id}"],
                                          timeout_seconds=1800, resumable=True,
                                          reserve_bytes=FCC_PARTITION_SLICE_BYTES, yield_exit_code=75,
                                          outputs=[str(workspace / "api-pages-v1/partitions" / partition_id / "complete.json")],
                                          revision=FCC_PARTITION_REVISION))
                        dependencies.append(task_id)
                    argv[2] = "finalize"
                    description = f"Bundle and publish completed FCC {item['id']} source responses"
            tasks.append(dict(id=prepare_id, description=description, argv=argv,
                              cwd=str(workspace), resources=["host:cms" if mode == "cms" else f"fcc-release:{item['id']}"],
                              timeout_seconds=14400 if mode == "cms" else FCC_TASK_TIMEOUT_SECONDS,
                              resumable=True, reserve_bytes=reserve,
                              outputs=[str(workspace / "complete.json")],
                              revision=FCC_PARTITION_REVISION if partitioned else FCC_PREPARATION_REVISION if mode == "fcc" else VERSION))
            if partitioned:
                tasks[-1].update(dependencies=dependencies, dispatch_priority=20)
            tasks.append(dict(id=import_id, description=f"Register native {key}" if mode == "cms" else f"Register {key} source responses",
                              argv=["{python}", str(integrate), "integrate", "--repo", str(repository),
                                    "--snapshot", snapshot, "--workspace", str(workspace / "integration"),
                                    "--candidate", str(workspace / "package")],
                              cwd=str(workspace), dependencies=[prepare_id], writes_checkout=True,
                              timeout_seconds=600, resumable=True, outputs=[str(workspace / "integration/complete.json")], revision=VERSION))
            if partitioned:
                tasks[-1]["dispatch_priority"] = 30
            publication_paths[import_id] = [f"snapshots/{snapshot}/{row}", f"snapshots/{snapshot}/manifest.json"]
    return dict(tasks=tasks, publication_paths=publication_paths, gaps=gaps)


def cms_profile(path):
    """One read for schema, count and native identifiers; preserve original bytes."""
    states, blanks = Counter(), 0
    with Path(path).open(encoding="utf-8-sig", errors="surrogateescape", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        fields = next(reader)
        positions = {field.upper(): index for index, field in enumerate(fields)}
        if len(fields) != len(positions) or not {"PRVDR_NUM", "STATE_CD", "ZIP_CD"} <= positions.keys():
            raise ValueError("CMS native CSV schema lacks provider, state or ZIP identifiers.")
        for record in reader:
            if len(record) != len(fields):
                raise ValueError(f"CMS CSV width differs at record {reader.line_num}.")
            states[record[positions["STATE_CD"]]] += 1
            blanks += not record[positions["PRVDR_NUM"]]
    if not states:
        raise ValueError("CMS CSV has no facility records.")
    return dict(fields=fields, records=sum(states.values()), records_by_state_label=dict(states),
                blank_provider_identifiers=blanks,
                reading_encoding="utf-8-sig", reading_errors="surrogateescape",
                encoding_policy="Invalid UTF-8 bytes are retained by surrogateescape; original bytes remain unchanged.",
                geography="native provider/address identifiers; no inferred county assignment",
                validation="CSV readability, record widths, required identifiers and record counts")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def prior_production_roots(work_root):
    """Find old production receipts beside the mounted volume's execution tree."""
    work_root = Path(work_root).resolve()
    roots = []
    for parent in (work_root, *work_root.parents):
        candidate = parent / "production-jobs"
        if candidate.is_dir() and candidate not in roots:
            roots.append(candidate)
        if parent.is_mount():
            break
    return roots


def old_cms_cooldown(args):
    until = 0
    shared = Path.home() / "substancenet-release-staging" / args.snapshot / "provider-of-services/retry-after.txt"
    if shared.exists():
        until = max(until, float(shared.read_text()))
    for root in prior_production_roots(args.work_root):
        for receipt in root.glob("*/*/*/cms-*/*/transfer.json"):
            record = common.read(receipt)
            until = max(until, float(record.get("cooldown_until_epoch", 0)))
    return until


def find_prior_cms_original(args, row):
    """Adopt a completed old transfer; never repeat its download or reconstruction."""
    name, quarter, family = row["file_name"], row["quarter_start"], row["family"]
    shared = Path.home() / "substancenet-release-staging" / args.snapshot / "provider-of-services" / family / quarter
    candidates = [shared / (name + ".sidecar.json")]
    for production in prior_production_roots(args.work_root):
        candidates.extend(production.glob(f"*/*/*/cms-{family}/{quarter}/{name}.sidecar.json"))
        candidates.extend(production.glob(f"*/*/*/staging/{args.snapshot}/provider-of-services/{family}/{quarter}/{name}.sidecar.json"))
    matches = []
    for sidecar in candidates:
        if not sidecar.is_file():
            continue
        record = common.read(sidecar)
        original = sidecar.with_name(name)
        if record.get("source_address") != row["csv_url"] or not original.is_file():
            continue
        if original.stat().st_size != record.get("file_bytes"):
            continue
        matches.append((original, record))
    digests = {record["sha256"] for _, record in matches}
    if len(digests) > 1:
        raise ValueError("Prior completed CMS transfers disagree; preserve them for targeted review.")
    return matches[0] if matches else None


def download_cms(args, row, directory):
    path = directory / row["file_name"]
    receipt_path = directory / "transfer.json"
    record = _json(receipt_path)
    if record and record.get("status") == "complete" and path.exists() and path.stat().st_size == record["file_bytes"]:
        return path, record
    prior = find_prior_cms_original(args, row)
    if prior:
        source, receipt = prior
        if not path.exists():
            try:
                os.link(source, path)
            except OSError:
                shutil.copyfile(source, path)
        record = dict(status="complete", source_address=row["csv_url"], file_name=path.name,
                      file_bytes=path.stat().st_size, sha256=receipt["sha256"],
                      retrieved_utc=receipt["retrieved_utc"], adopted_existing_transfer=True)
        common.save(receipt_path, record)
        return path, record
    if record and not (record.get("status") == "started" or record.get("http_status") in (408, 429, 500, 502, 503, 504)
                       or record.get("error") in ("TimeoutError", "ConnectionResetError", "ConnectionAbortedError", "URLError", "IncompleteRead", "RemoteDisconnected")):
        raise RuntimeError("Prior CMS failure is not a transient transfer error; preserve it for targeted repair.")
    cooldown_path = args.workspace.parent / "cms-cooldown.json"
    cooldown = _json(cooldown_path, {})
    if max(cooldown.get("until", 0), old_cms_cooldown(args)) > time.time():
        raise RuntimeError("CMS publisher cooldown is still active; other sources can continue.")
    time.sleep(max(0, 5 - (time.time() - cooldown.get("last_request", 0))))
    common.save(cooldown_path, dict(last_request=time.time(), until=0))
    advertised = int(row["advertised_bytes"]) if row["advertised_bytes"] else None
    maximum = max(advertised or 0, 2_000_000_000)
    if shutil.disk_usage(directory).free < MIN_FREE + (advertised or maximum):
        raise RuntimeError("Insufficient processing space for the CMS original.")
    partial = path.with_name(path.name + ".partial")
    record = dict(status="started", source_address=row["csv_url"], started_utc=now(), file_name=path.name)
    common.save(receipt_path, record)
    checksum, size = hashlib.sha256(), 0
    try:
        with build_opener(NoRedirect()).open(Request(row["csv_url"], headers={"User-Agent": AGENT}), timeout=120) as response:
            if response.status != 200:
                raise ValueError("CMS response is not HTTP 200.")
            expected = int(response.headers["Content-Length"]) if response.headers.get("Content-Length") else advertised
            # CMS recovery starts a complete accepted response; partial CSVs are
            # never appended without a server-validated Range response.
            with partial.open("wb") as stream:
                while block := response.read(BUFFER):
                    size += len(block)
                    if size > maximum or shutil.disk_usage(directory).free < MIN_FREE + len(block):
                        raise ValueError("CMS transfer exceeded its size or disk-space bound.")
                    if size == len(block) and block.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"<"):
                        raise ValueError("CMS returned HTML instead of its CSV original.")
                    stream.write(block)
                    checksum.update(block)
            if not size or (expected is not None and size != expected) or (advertised is not None and size != advertised):
                raise ValueError("CMS transfer length differs from its recorded length.")
        partial.replace(path)
        record.update(status="complete", file_bytes=size, sha256=checksum.hexdigest(), retrieved_utc=now())
        common.save(receipt_path, record)
        return path, record
    except HTTPError as error:
        record.update(status="failed", http_status=error.code, failed_utc=now(), partial_bytes=size)
        if error.code == 429:
            raw = error.headers.get("Retry-After", "300")
            until = time.time() + int(raw) if raw.isdigit() else parsedate_to_datetime(raw).timestamp()
            common.save(cooldown_path, dict(last_request=time.time(), until=max(until, time.time() + 300)))
        common.save(receipt_path, record)
        raise
    except Exception as error:
        record.update(status="failed", error=type(error).__name__, failed_utc=now(), partial_bytes=size)
        common.save(receipt_path, record)
        raise


def split_original(path, receipt, directory, limit=PART_LIMIT):
    """Lossless byte chunks only when required by Release asset size limits."""
    path, directory = Path(path), Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    asset_name = re.sub(r"[^A-Za-z0-9_.-]", ".", path.name)
    if path.stat().st_size <= limit:
        target = directory / asset_name
        if not target.exists():
            try:
                os.link(path, target)
            except OSError:
                shutil.copyfile(path, target)
        return {asset_name: dict(file_name=asset_name, file_bytes=receipt["file_bytes"], sha256=receipt["sha256"])}, {asset_name: target}
    parts_path = directory / "parts.json"
    prior = _json(parts_path)
    if prior and prior.get("source_sha256") == receipt["sha256"]:
        records = prior["parts"]
        if all((directory / name).exists() and (directory / name).stat().st_size == item["file_bytes"] for name, item in records.items()):
            return records, {name: directory / name for name in records}
    records, index = {}, 0
    with path.open("rb") as stream:
        while True:
            first = stream.read(min(BUFFER, limit))
            if not first:
                break
            index += 1
            name = f"{asset_name}.part{index:04d}"
            target = directory / name
            temporary = target.with_name(target.name + ".partial")
            checksum, size = hashlib.sha256(), 0
            with temporary.open("wb") as out:
                block = first
                while block:
                    if shutil.disk_usage(directory).free < MIN_FREE + len(block):
                        raise RuntimeError("Insufficient space to split the original into Release assets.")
                    out.write(block)
                    checksum.update(block)
                    size += len(block)
                    if size == limit:
                        break
                    block = stream.read(min(BUFFER, limit - size))
            temporary.replace(target)
            records[name] = dict(file_name=name, file_bytes=size, sha256=checksum.hexdigest())
    common.save(parts_path, dict(source_sha256=receipt["sha256"], original_file_name=path.name, parts=records))
    return records, {name: directory / name for name in records}


def retryable_fcc_transfer(receipt):
    """Retry transport interruptions, not access denials or invalid exports."""
    if receipt.get("status") == "started":
        return True
    if receipt.get("status") != "failed":
        return False
    status = receipt.get("http_status")
    reason = str(receipt.get("error") or "")
    if re.match(r"^(?:Source task failed:\s*)?(?:[\w.]*\.)?(?:ValueError|TypeError|KeyError|IndexError|ParserError|JSONDecodeError|Unicode\w*Error|AssertionError|PermissionError):", reason):
        return False
    curl_failure = re.search(r"\bFCC curl exit\s+(\d+)\s*,\s*HTTP\b|\bcurl:\s*\((\d+)\)(?=\s|$)", reason, re.I)
    if curl_failure:
        # curl's local write/memory/size errors are not interrupted transfers.
        # Exit 22 follows the actual HTTP status; never retry an access denial.
        reported_status = re.search(r"\bHTTP\s+(\d{3})\b|\brequested URL returned error:\s*(\d{3})\b", reason, re.I)
        reported_status = int(next(value for value in reported_status.groups() if value)) if reported_status else None
        retryable_statuses = (408, 429, 500, 502, 503, 504)
        if any(value not in (None, 0, 200, *retryable_statuses) for value in (status, reported_status)):
            return False
        exit_code = int(next(value for value in curl_failure.groups() if value))
        if exit_code == 22:
            return status in retryable_statuses or reported_status in retryable_statuses
        return exit_code in {5, 6, 7, 18, 28, 52, 55, 56, 92}
    if status in (408, 429, 500, 502, 503, 504):
        return True
    if status not in (None, 200):
        return False
    return reason in {"IncompleteRead", "RemoteDisconnected", "ConnectionResetError", "ConnectionAbortedError",
                      "ConnectionRefusedError", "BrokenPipeError", "URLError", "TimeoutError", "BadStatusLine",
                      "Empty or truncated response"} or "timed out" in reason.lower()


def save_fcc_cooldown(path, receipt, attempts=None):
    """Anchor publisher and transport cooldowns to saved failure times once."""
    headers = receipt.get("headers", {})
    raw = headers.get("Retry-After")
    publisher_wait = receipt.get("http_status") == 429 or raw is not None
    transport_wait = attempts is not None and attempts > 0 and retryable_fcc_transfer(receipt)
    if not publisher_wait and not transport_wait:
        return
    cooldown = _json(path, {})
    identity = [receipt.get("address"), receipt.get("started_utc"), receipt.get("ended_utc"), raw]
    try:
        failed_at = datetime.fromisoformat(receipt.get("ended_utc") or receipt.get("started_utc")).timestamp()
    except (TypeError, ValueError):
        failed_at = time.time()
    changed = False
    if publisher_wait and cooldown.get("retry_after_receipt") != identity:
        try:
            until = failed_at + int(raw) if str(raw).isdigit() else parsedate_to_datetime(raw).timestamp()
        except (TypeError, ValueError, AttributeError, OverflowError):
            until = failed_at + 300
        cooldown["until"] = max(cooldown.get("until", 0), until,
                                failed_at + (300 if receipt.get("http_status") == 429 else 0))
        cooldown["retry_after_receipt"] = identity
        changed = True
    transport_identity = [FCC_TRANSFER_VERSION, *identity, receipt.get("http_status"),
                          receipt.get("error"), receipt.get("bytes"), attempts]
    if transport_wait and cooldown.get("transport_failure_receipt") != transport_identity:
        delay = min(FCC_MAX_RETRY_BACKOFF_SECONDS, FCC_RETRY_BACKOFF_SECONDS * 2 ** (attempts - 1))
        cooldown["until"] = max(cooldown.get("until", 0), failed_at + delay)
        cooldown["transport_failure_receipt"] = transport_identity
        changed = True
    if changed:
        common.save(path, cooldown)


def wait_fcc_cooldown(path, attempts):
    """Wait locally with visible progress; other source workers can continue."""
    cooldown = _json(path, {})
    while cooldown.get("until", 0) > time.time():
        remaining = cooldown["until"] - time.time()
        print(f"FCC publisher/transport cooldown: {remaining:.0f} seconds before attempt "
              f"{attempts + 1}/{FCC_TRANSFER_ATTEMPTS}", flush=True)
        time.sleep(min(30, remaining))
        cooldown = _json(path, {})
    return cooldown


def download_fcc(args, module, release, directory):
    """Reuse complete responses; bound fresh full GETs across process restarts."""
    receipt_path = directory / "transfer.json"
    archive_root = args.workspace / "fcc-failed-attempts"
    cooldown_path = args.workspace.parent / "fcc-cooldown.json"
    while True:
        receipt = _json(receipt_path)
        if receipt and receipt.get("address", release["bulk_csv"]) != release["bulk_csv"]:
            raise ValueError("FCC transfer receipt belongs to a different export.")
        if receipt and receipt.get("status") == "downloaded_unverified":
            original = directory / receipt["file_name"]
            if not original.is_file() or original.stat().st_size != receipt["bytes"]:
                raise ValueError("FCC original size differs from its completed transfer receipt.")
            return original, receipt
        archived = sorted(archive_root.glob("attempt-*"))
        if any(not (path / "transfer.json").is_file() for path in archived):
            raise ValueError("FCC failed-attempt archive has no receipt; preserve it for targeted review.")
        prior_receipts = [_json(path / "transfer.json") for path in archived]
        attempts = len(archived) + (receipt is not None)
        if attempts >= FCC_TRANSFER_ATTEMPTS:
            last = receipt or _json(archived[-1] / "transfer.json", {})
            detail = f"last HTTP {last.get('http_status')}, {last.get('error', last.get('status', 'unknown'))}, {last.get('bytes', 0):,} bytes saved"
            raise RuntimeError(f"FCC full-transfer attempt limit ({FCC_TRANSFER_ATTEMPTS} total) reached; {detail}; failed responses remain preserved in {args.workspace}.")
        if any(not retryable_fcc_transfer(item) for item in prior_receipts + ([receipt] if receipt else [])):
            raise RuntimeError("Prior FCC failure is not a transient transfer error; preserve it for targeted repair.")
        last_failure = receipt or (prior_receipts[-1] if prior_receipts else None)
        if last_failure:
            save_fcc_cooldown(cooldown_path, last_failure, attempts)
        # Failed payloads remain on disk. Reserve another copy of the next
        # complete original for Release byte parts within the same task budget.
        used = sum(path.stat().st_size for path in args.workspace.rglob("*") if path.is_file())
        margin = module.METADATA_MARGIN_BYTES
        limit = min(module.CAP_BYTES, (FCC_WORKSPACE_BYTES - used - margin) // 2,
                    (shutil.disk_usage(directory).free - max(MIN_FREE, module.RESERVE_BYTES) - margin) // 2)
        if limit <= 0:
            raise RuntimeError("Insufficient processing space for a fresh complete FCC response and its Release parts.")
        cooldown = wait_fcc_cooldown(cooldown_path, attempts)
        delay = max(0, FCC_REQUEST_INTERVAL_SECONDS - (time.time() - cooldown.get("last_request", 0)))
        time.sleep(delay)
        if receipt:
            archive_root.mkdir(exist_ok=True)
            archive = archive_root / f"attempt-{len(archived) + 1:02d}"
            if archive.exists():
                raise ValueError("FCC failed-attempt archive already exists; preserve both attempts for review.")
            directory.rename(archive)
            directory.mkdir()
        elif any(directory.iterdir()):
            raise ValueError("FCC original directory has files without a transfer receipt; preserve them for targeted review.")
        if attempts:
            archive = archive if receipt else archived[-1]
            profile_path = args.workspace / "native-profile.json"
            if profile_path.exists():
                if (archive / profile_path.name).exists():
                    raise ValueError("FCC failed-attempt profile already exists; preserve both profiles for review.")
                profile_path.rename(archive / profile_path.name)
        common.save(cooldown_path, dict(last_request=time.time(), until=0))
        original_socket_timeout = module.SOCKET_SECONDS
        module.SOCKET_SECONDS = max(original_socket_timeout, FCC_SOCKET_IDLE_SECONDS)
        try:
            module.transfer(release, directory, limit)
        except RuntimeError:
            failed = _json(receipt_path)
            if not failed:
                raise
            save_fcc_cooldown(cooldown_path, failed, attempts + 1)
            if not retryable_fcc_transfer(failed):
                raise
        finally:
            module.SOCKET_SECONDS = original_socket_timeout
        if not receipt_path.exists():
            raise RuntimeError("FCC transfer did not leave a receipt; preserve the workspace for targeted review.")


def package_original(args, row, path, record, profile, tag, coverage, source_name, terms, source_notes):
    records, files = split_original(path, record, args.workspace / "release-assets")
    publication = common.publish_originals(args, records, files, tag,
        f"Source: {source_name}. Unchanged native original, or sequential byte chunks when necessary. No federal endorsement is implied.")
    package = common.new_package(args.snapshot, row)
    assets = publication["assets"]
    logical_name = path.name
    public = dict(record, source_row=int(row[-2:]), source_name=source_name, snapshot=args.snapshot,
                  file_name=logical_name, coverage_start=coverage[0], coverage_end=coverage[1],
                  native_geography=profile.get("geography", profile.get("observation_geography")),
                  native_time_step="quarterly extract" if row == "row_29" else "semiannual reference date",
                  terms_file=terms, notes=source_notes, csv_profile=profile,
                  representation="unchanged native original; read directly, with no redundant reconstructed table",
                  collector=dict(path="adapters/cms_fcc_pipeline.py", version=FCC_TRANSFER_VERSION if row == "row_50" else VERSION),
                  publication_status="published Release asset" if len(assets) == 1 else "published Release byte parts")
    for name, asset in assets.items():
        logical = logical_name if len(assets) == 1 else name
        entry = dict(release_asset_id=asset["id"], asset_url=asset["browser_download_url"],
                     file_bytes=records[name]["file_bytes"], sha256=records[name]["sha256"],
                     source_address=record["source_address"])
        if name != logical:
            entry["release_asset_name"] = name
        package["external_originals"][logical] = entry
        common.add_public_asset(package, logical, asset)
        common.track_external_reclaim(package, logical, files[name], entry)
    if len(assets) == 1:
        public.update(package["external_originals"][logical_name])
        common.track_external_reclaim(package, logical_name, path, package["external_originals"][logical_name])
    else:
        public["parts"] = [dict(file_name=name, **package["external_originals"][name]) for name in records]
        public["reassembly"] = "Concatenate parts in this listed order, as binary bytes, to restore the original file. Decompress gzip only after concatenation. Original SHA-256 is recorded above."
        common.track_split_reclaim(package, path, record["sha256"], record["file_bytes"], list(records))
    sidecar = args.workspace / (logical_name + ".sidecar.json")
    common.save(sidecar, public)
    common.add_file(package, sidecar, f"native-originals/{sidecar.name}")
    profile_path = args.workspace / (logical_name + ".profile.json")
    common.save(profile_path, profile)
    common.add_file(package, profile_path, f"native-originals/{profile_path.name}")
    common.finish(args.workspace, package)


def cms(args):
    rows, _, inventory_path = cms_inventory(args.repo, args.snapshot)
    matches = [row for row in rows if f"{row['family']}:{row['quarter_start']}" == args.item]
    if len(matches) != 1:
        raise ValueError("CMS task is not a currently missing unambiguous inventory item.")
    row = matches[0]
    original_dir = args.workspace / "original"
    original_dir.mkdir(exist_ok=True)
    original, receipt = download_cms(args, row, original_dir)
    profile_path = args.workspace / "native-profile.json"
    saved = _json(profile_path)
    if saved and saved.get("source_sha256") == receipt["sha256"]:
        profile = saved["profile"]
    else:
        profile = cms_profile(original)
        common.save(profile_path, dict(source_sha256=receipt["sha256"], profile=profile))
    print(f"CMS {args.item}: {profile['records']:,} native CSV records; no reconstruction", flush=True)
    family, quarter = row["family"], row["quarter_start"]
    package_original(args, "row_29", original, receipt, profile, f"{args.snapshot}-pos-{family}-{quarter}",
                     row["observation_interval"].split("/"), "Centers for Medicare & Medicaid Services",
                     [dict(path=str(inventory_path.relative_to(args.repo)), ruling="Q-032")],
                     "Source catalog labels an extract interval, not facility operation dates. Native ZIP/county/address fields are retained without geocoding.")


def fcc(args):
    releases, _, inventory_path = fcc_inventory(args.repo, args.snapshot)
    matches = [release for release in releases if release["id"] == args.item]
    if len(matches) != 1:
        raise ValueError("FCC task is not a currently missing selected historical edition.")
    release = matches[0]
    module_path = args.repo / "collectors/fcc_form477.py"
    spec = importlib.util.spec_from_file_location("substancenet_existing_fcc", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    directory = args.workspace / "original"
    directory.mkdir(exist_ok=True)
    original, receipt = download_fcc(args, module, release, directory)
    profile_path = args.workspace / "native-profile.json"
    saved = _json(profile_path)
    checksum = receipt["sha256_of_saved_payload_bytes"]
    if saved and saved.get("source_sha256") == checksum:
        profile = saved["profile"]
    else:
        profile = module.profile_csv(original, release, receipt)
        if not profile["matched_cached_rows"] or profile["malformed_block_rows"] or profile["malformed_state_rows"]:
            raise ValueError("FCC native row count or geography identifiers differ from the saved release profile.")
        common.save(profile_path, dict(source_sha256=checksum, profile=profile))
    record = dict(source_address=release["bulk_csv"], file_name=original.name, file_bytes=receipt["bytes"],
                  sha256=checksum, retrieved_utc=receipt["ended_utc"], content_encoding=receipt["content_encoding"],
                  release=release["title"], source_observation_date=release["observation_date"])
    inventory = common.read(inventory_path)
    package_original(args, "row_50", original, record, profile, f"{args.snapshot}-fcc-form477-{release['id']}",
                     [release["observation_date"]] * 2, "Federal Communications Commission", inventory["terms"],
                     "Historical Form 477, not Broadband Data Collection. Counts describe provider/technology claims at 2010 Census blocks; no county broadband metric or population weighting is inferred.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("cms", "fcc"))
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    parser.add_argument("--item", required=True)
    args = parser.parse_args()
    args.repo, args.workspace, args.work_root = args.repo.resolve(), args.workspace.resolve(), args.work_root.resolve()
    if args.snapshot != "first-2025-12" or args.workspace.is_relative_to(args.repo) or not args.workspace.is_relative_to(args.work_root):
        raise ValueError("This adapter targets the approved first collection and a private volume workspace.")
    args.workspace.mkdir(parents=True, exist_ok=True)
    if (args.workspace / "complete.json").exists() and (args.workspace / "package/package.json").exists():
        print("Prepared native original already complete; reuse its package.", flush=True)
        return
    cms(args) if args.mode == "cms" else fcc(args)


if __name__ == "__main__":
    main()
