#!/usr/bin/env python3
"""Deterministic adapters for approved SubstanceNet collection workflows.

Private preparation and serialized registration are separate commands. Each
written artifact has one receipt. Prior unchanged published inputs are not
rehash-audited, and output is never reconstructed into the original byte stream.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import csv
from datetime import datetime, timezone
import fcntl
import errno
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib.request import Request, urlopen
from urllib.parse import quote
import zipfile

VERSION = "2026-12-deterministic-1"
GIT_LIMIT = 95_000_000
JOB_TYPES = tuple(f"JT0{i}" for i in range(6))
LEHD_FIELDS = "w_geocode h_geocode S000 SA01 SA02 SA03 SE01 SE02 SE03 SI01 SI02 SI03 createdate".split()
COUNT_FIELDS = LEHD_FIELDS[2:-1]
LEHD_NAME = re.compile(r"([a-z]{2})_od_(aux|main)_(JT0[0-5])_([0-9]{4})\.csv\.gz")


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stat_identity(path):
    st = Path(path).stat()
    return [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def checked_path(root, name):
    root = Path(root).resolve()
    target = root / name
    if Path(name).is_absolute() or ".." in Path(name).parts or not target.resolve().is_relative_to(root):
        raise ValueError("Package path leaves its source directory")
    return target


def add_file(package, source, relative, sha256=None):
    source = Path(source).resolve(strict=True)
    checked_path(Path("/safe"), relative)
    if source.stat().st_size >= GIT_LIMIT:
        raise ValueError(f"Artifact requires Release storage: {source.name}")
    entry = dict(path=str(source), sha256=sha256 or digest(source), bytes=source.stat().st_size,
                 stat=stat_identity(source))
    prior = package["files"].get(relative)
    if prior and prior["sha256"] != entry["sha256"]:
        raise ValueError(f"Conflicting prepared artifact: {relative}")
    package["files"][relative] = entry


def add_repository_file(package, source, relative, sha256=None):
    """Register the explicitly supported WONDER public receipts outside snapshots."""
    path = Path(relative)
    if path.parent.as_posix() != "collection_records/wonder" or path.suffix not in (".json", ".txt"):
        raise ValueError("Unsupported repository evidence destination")
    source = Path(source).resolve(strict=True)
    package.setdefault("repository_files", {})[relative] = dict(path=str(source), bytes=source.stat().st_size,
        sha256=sha256 or digest(source), stat=stat_identity(source))


def new_package(snapshot, row):
    return dict(version=1, snapshot=snapshot, row=row, files={}, external_originals={}, remote_assets={},
                validation="ordinary schema, identifiers, values, units, record counts and provenance; no reconstruction")


def finish(workspace, package):
    workspace = Path(workspace).resolve()
    package["workspace"] = str(workspace)
    candidates = package.setdefault("reclaim_candidates", [])
    for relative, entry in package["files"].items():
        path = Path(entry["path"])
        if path.is_relative_to(workspace) and path.suffix.lower() not in (".json", ".md", ".log", ".txt"):
            candidates.append(dict(path=str(path), bytes=entry["bytes"], sha256=entry["sha256"],
                                   stat=entry["stat"], registered_file=relative))
    save(workspace / "package/package.json", package)
    save(workspace / "complete.json", dict(version=VERSION, row=package["row"],
         files=len(package["files"]), originals=len(package["external_originals"])))


def registered_file(row, manifest, relative):
    """Reuse a successful registration; changed source inputs are handled upstream."""
    return relative in manifest.get("files", {}) and (row / relative).is_file()


def integrate(args):
    package = read(args.candidate / "package.json")
    if package["snapshot"] != args.snapshot or not re.fullmatch(r"row_[0-9]{2}", package["row"]):
        raise ValueError("Candidate targets a different snapshot or invalid row")
    snapshot = args.repo / "snapshots" / args.snapshot
    row = snapshot / package["row"]
    overall = read(snapshot / "manifest.json")
    row.mkdir(parents=True, exist_ok=True)
    manifest = read(row / "manifest.json") if (row / "manifest.json").exists() else {
        **{key: overall[key] for key in ("snapshot", "end_month", "snapshot_date") if key in overall},
        "files": {}, "external_originals": {}}
    manifest.setdefault("external_originals", {})
    for name, entry in package["files"].items():
        target = checked_path(row, name)
        existing = manifest["files"].get(name)
        if existing is not None:
            if existing != entry["sha256"] or not target.is_file() or target.stat().st_size != entry["bytes"]:
                raise ValueError(f"Existing registered destination differs: {name}")
            continue
        source = Path(entry["path"])
        if stat_identity(source) != entry["stat"]:
            # Check only this changed candidate, not previous source files.
            if source.stat().st_size != entry["bytes"] or digest(source) != entry["sha256"]:
                raise ValueError(f"Candidate changed before integration: {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if target.stat().st_size != entry["bytes"] or digest(target) != entry["sha256"]:
                raise ValueError(f"Unregistered destination differs: {name}")
        else:
            temporary = target.with_name(target.name + ".installing")
            shutil.copyfile(source, temporary)
            if temporary.stat().st_size != entry["bytes"]:
                raise ValueError("Incomplete local copy")
            temporary.replace(target)
        manifest["files"][name] = entry["sha256"]
        overall["files"][f'{package["row"]}/{name}'] = entry["sha256"]
    for name, entry in package["external_originals"].items():
        prior = manifest["external_originals"].get(name)
        if prior is not None and prior != entry:
            raise ValueError(f"Registered external original differs: {name}")
        manifest["external_originals"][name] = entry
    if package.get("remote_assets"):
        remote_path = row / "public-release-verification.json"
        remote = read(remote_path) if remote_path.exists() else {"assets": {}}
        remote["assets"].update(package["remote_assets"])
        remote["deterministic_update_basis"] = "GitHub completed upload asset metadata; no repeated original download"
        save(remote_path, remote)
        checksum = digest(remote_path)
        manifest["files"][remote_path.name] = checksum
        overall["files"][f'{package["row"]}/{remote_path.name}'] = checksum
    save(row / "manifest.json", manifest)
    overall["files"][f'{package["row"]}/manifest.json'] = digest(row / "manifest.json")
    save(snapshot / "manifest.json", overall)
    for name, entry in package.get("repository_files", {}).items():
        relative = Path(name)
        if relative.parent.as_posix() != "collection_records/wonder" or relative.suffix not in (".json", ".txt"):
            raise ValueError("Unsupported repository evidence destination")
        source = Path(entry["path"])
        if stat_identity(source) != entry["stat"] and digest(source) != entry["sha256"]:
            raise ValueError("Prepared public evidence changed")
        target = checked_path(args.repo, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if digest(target) != entry["sha256"]:
                raise ValueError("Existing public receipt differs; preserve it")
        else:
            temporary = target.with_name(target.name + ".installing")
            shutil.copyfile(source, temporary)
            temporary.replace(target)
    if package.get("wonder_job_updates"):
        plan_path = args.repo / "collection_records/wonder/job-plan.json"
        plan = read(plan_path)
        jobs = {job["job_id"]: job for job in plan["jobs"]}
        for identifier, update in package["wonder_job_updates"].items():
            job = jobs[identifier]
            if any(job[field] != value for field, value in update["query"].items()):
                raise ValueError("WONDER query scope changed before registration")
            receipt_name = f"collection_records/wonder/{identifier}.json"
            if receipt_name not in package.get("repository_files", {}):
                raise ValueError("WONDER completion is missing its public receipt")
            job.update(state="validated-private-original", receipt=receipt_name)
        save(plan_path, plan)
    save(args.workspace / "complete.json", dict(row=package["row"], files=len(package["files"]),
         registered=True, git_publication="performed separately by runtime"))
    print(f"Registered {package['row']}: {len(package['files'])} prepared files", flush=True)


def parse_wonder_records(content, sidecar, filename):
    body, separator, footer = content.decode("utf-8-sig").partition('"---"')
    if not separator or not all(label in footer for label in ("Suggested Citation:", "Caveats:", "Query Parameters:")):
        raise ValueError("WONDER export lacks its source footer")
    identifiers = ["Notes", "Residence County (without Puerto Rico)",
                   "Residence County (without Puerto Rico) Code", "Month", "Month Code"]
    group = ["UCD - Drug/Alcohol Induced", "UCD - Drug/Alcohol Induced Code"]
    measures = ["Deaths", "Population", "Crude Rate", "Crude Rate Lower 95% Confidence Interval",
                "Crude Rate Upper 95% Confidence Interval"]
    expected = identifiers + (group if "drug-and-alcohol" in filename else []) + measures
    reader = csv.DictReader(io.StringIO(body), delimiter="\t")
    if reader.fieldnames != expected:
        raise ValueError(f"Unexpected WONDER monthly columns: {filename}")
    records, keys, counts = [], set(), Counter()
    start, end = sidecar["coverage_start"], sidecar["coverage_end"]
    status = sidecar["status_in_source"]
    if sidecar["native_time_step"] != "monthly" or status not in ("final", "provisional"):
        raise ValueError("Unexpected WONDER time step or release status")
    for record in reader:
        county = record[identifiers[2]]
        month = record["Month Code"].replace("/", "-")
        if None in record or None in record.values() or not re.fullmatch(r"[0-9]{5}", county) or county.startswith("72"):
            raise ValueError("Invalid WONDER county or record width")
        if not start <= month <= end:
            raise ValueError("WONDER month lies outside recorded query coverage")
        key = county, month, record.get(group[1])
        if key in keys or (group[1] in record and record[group[1]] not in ("A", "D")):
            raise ValueError("Duplicate WONDER cell or invalid induced grouping")
        keys.add(key)
        deaths = record["Deaths"]
        if deaths == "Suppressed":
            flag = "suppressed_by_source"
        elif deaths == "Not Available":
            flag = "unavailable_in_source"
        elif deaths == "0" or (deaths.isdecimal() and int(deaths) >= 10):
            flag = "provisional" if status == "provisional" else "observed"
        else:
            raise ValueError("Unexpected WONDER death marker or small released count")
        for field in measures[1:]:
            if record[field] not in ("Not Applicable", "Not Available"):
                raise ValueError(f"Unexpected monthly rate or denominator in {Path(filename).name}: "
                                 f"field={field}, county={county}, month={month}")
        counts[flag] += 1
        counts["zero_deaths"] += deaths == "0"
        record["Deaths flag"] = flag
        records.append(record)
    if not records:
        raise ValueError("WONDER export has no county records")
    return records, dict(counts)


def wonder(args):
    import pyarrow as arrow
    import pyarrow.parquet as parquet
    row = args.repo / "snapshots" / args.snapshot / "row_09"
    manifest = read(row / "manifest.json")
    package = new_package(args.snapshot, "row_09")
    output = args.workspace / "tables"
    output.mkdir(exist_ok=True)
    for name in sorted(manifest["files"]):
        if not re.fullmatch(rf"D176-{re.escape(args.year)}-.+-monthly-[0-9]+\.tsv", name):
            continue
        relative = f"monthly-tables/{Path(name).stem}.parquet"
        if registered_file(row, manifest, relative):
            continue
        source = row / name
        sidecar = read(source.with_suffix(".tsv.sidecar.json"))
        if sidecar["sha256"] != manifest["files"][name] or source.stat().st_size != sidecar["file_bytes"]:
            raise ValueError("WONDER original and registered metadata disagree")
        receipt_path = output / (source.stem + ".json")
        target = output / (source.stem + ".parquet")
        receipt = read(receipt_path) if receipt_path.exists() else None
        if not (receipt and receipt.get("sha256") == sidecar["sha256"] and target.exists()
                and target.stat().st_size == receipt.get("table_bytes")):
            records, counts = parse_wonder_records(source.read_bytes(), sidecar, name)
            table = arrow.Table.from_pylist(records).replace_schema_metadata({
                "original": name, "sha256": sidecar["sha256"], "status_in_source": sidecar["status_in_source"],
                "source_release": sidecar["release"]})
            temporary = target.with_suffix(".parquet.part")
            parquet.write_table(table, temporary, compression="zstd")
            metadata = parquet.ParquetFile(temporary).metadata
            if metadata.num_rows != len(records) or metadata.num_columns != table.num_columns:
                raise ValueError("WONDER Parquet shape mismatch")
            temporary.replace(target)
            receipt = dict(original=name, sha256=sidecar["sha256"], table_sha256=digest(target),
                           table_bytes=target.stat().st_size, records=len(records), death_flags=counts,
                           validation="schema, identifiers, query coverage, duplicate cells, source markers and Parquet metadata")
            save(receipt_path, receipt)
        add_file(package, target, relative, receipt["table_sha256"])
        add_file(package, receipt_path, f"monthly-tables/{receipt_path.name}")
        print(f"WONDER {name}: {receipt['records']:,} rows", flush=True)
    finish(args.workspace, package)


def repository_modules(repository):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(repository / "collectors"))


def release_credential():
    for name in ("SUBSTANCENET_RELEASE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN", "GITHUB_API_TOKEN"):
        if os.environ.get(name):
            os.environ["SUBSTANCENET_RELEASE_TOKEN"] = os.environ[name]
            return
    raise RuntimeError("Existing GitHub credential is absent from this process environment")


@contextmanager
def release_lock(workspace, tag=None):
    """Serialize one release while respecting older snapshot-wide publishers."""
    workspace = Path(workspace)
    with (workspace.parent / ".release-upload.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX if tag is None else fcntl.LOCK_SH)
        if tag is None:
            yield
        else:
            identifier = hashlib.sha256(tag.encode()).hexdigest()
            with (workspace.parent / (".release-upload-" + identifier + ".lock")).open("a") as scoped_lock:
                fcntl.flock(scoped_lock, fcntl.LOCK_EX)
                yield


@contextmanager
def release_catalog_lock(workspace):
    """Keep catalog transactions short; remote requests do not hold this lock."""
    with (Path(workspace).parent / ".release-draft-catalog.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def find_release_for_upload(service, api_path, workspace, tag, prior_receipt=None, refresh=False):
    """Use targeted reads; cache the private draft catalog for five minutes."""
    if prior_receipt and prior_receipt.get("release_id"):
        release = service.request("GET", f"{api_path}/releases/{int(prior_receipt['release_id'])}", {200, 404})
        if release.get("id"):
            if release.get("tag_name") != tag:
                raise ValueError("Known Release ID no longer identifies the intended tag")
            return release
    release = service.request("GET", f"{api_path}/releases/tags/{quote(tag, safe='')}", {200, 404})
    if release.get("id"):
        if release.get("tag_name") != tag:
            raise ValueError("Release tag lookup returned a different tag")
        return release
    path = Path(workspace).parent / ".release-draft-catalog.json"
    with release_catalog_lock(workspace):
        cache = read(path) if path.exists() else {}
        identity = stat_identity(path) if path.exists() else None
        age = time.time() - cache.get("checked_epoch", 0)
        if not refresh and cache.get("api_path") == api_path and 0 <= age < 300:
            return cache.get("drafts", {}).get(tag)
    drafts = {}
    for item in service.pages(api_path + "/releases"):
        if item.get("draft"):
            if item["tag_name"] in drafts:
                raise RuntimeError("More than one draft uses the intended release catalog tag")
            drafts[item["tag_name"]] = {key: item[key] for key in ("id", "tag_name", "target_commitish", "draft")}
    cache = dict(api_path=api_path, checked_epoch=time.time(), drafts=drafts)
    with release_catalog_lock(workspace):
        current_identity = stat_identity(path) if path.exists() else None
        # A concurrent creation/publication can change the catalog while the
        # remote listing is in flight. Keep its update and use this fresh
        # response only for the current lookup instead of overwriting it.
        if current_identity == identity:
            save(path, cache)
    return drafts.get(tag)


def release_target_revision(service, api_path):
    """Use a commit GitHub already knows; local checkpoints may await a push."""
    reference = service.request("GET", api_path + "/git/ref/heads/main", {200})
    target = reference.get("object", {})
    if target.get("type") != "commit" or not re.fullmatch(r"[0-9a-f]{40}", str(target.get("sha", ""))):
        raise RuntimeError("GitHub main did not identify a valid published commit for the new Release")
    return target["sha"]


def remember_release(workspace, api_path, release):
    path = Path(workspace).parent / ".release-draft-catalog.json"
    with release_catalog_lock(workspace):
        cache = read(path) if path.exists() else dict(api_path=api_path, checked_epoch=time.time(), drafts={})
        if release["draft"]:
            cache.setdefault("drafts", {})[release["tag_name"]] = {
                key: release[key] for key in ("id", "tag_name", "target_commitish", "draft")}
        else:
            cache.setdefault("drafts", {}).pop(release["tag_name"], None)
        save(path, cache)


def create_release_with_recovery(service, transfer, workspace, tag, revision, description):
    """Reconcile an uncertain create before making one further create attempt."""
    try:
        from .release_api import ReleaseAPIError, MUTATION_ATTEMPTS, wait_before_retry
    except ImportError:
        from release_api import ReleaseAPIError, MUTATION_ATTEMPTS, wait_before_retry
    for attempt in range(MUTATION_ATTEMPTS):
        try:
            return service.request("POST", transfer.API_PATH + "/releases", {201}, body={
                "tag_name": tag, "target_commitish": revision, "name": tag, "draft": True,
                "body": description})
        except ReleaseAPIError as error:
            duplicate = error.status == 422 and "already_exists" in error.codes
            if not duplicate and not error.retryable:
                raise
            if error.retryable:
                wait_before_retry(error, attempt)
            found = find_release_for_upload(service, transfer.API_PATH, workspace, tag, refresh=True)
            if found is not None:
                if found.get("tag_name") != tag or found.get("target_commitish") != revision:
                    raise RuntimeError("Reconciled Release differs from the intended tag or target; preserve it")
                return found
            if duplicate or attempt + 1 == MUTATION_ATTEMPTS:
                raise


def recover_empty_release_asset(service, transfer, workspace, release, tag, path, record, asset, remote):
    """Recover a confirmed starter upload; reported size is not completion evidence."""
    try:
        from .release_api import ReleaseAPIError, MUTATION_ATTEMPTS, wait_before_retry
    except ImportError:
        from release_api import ReleaseAPIError, MUTATION_ATTEMPTS, wait_before_retry
    if (type(release.get("id")) is not int or release["id"] <= 0
            or release.get("tag_name") != tag or release.get("draft") is not True
            or path.name != record.get("file_name") or path.stat().st_size != record.get("file_bytes")
            or record.get("file_bytes", 0) <= 0):
        raise RuntimeError("Release upload recovery does not match the intended draft and local original")
    identity = dict(release_id=release["id"], tag=tag, name=path.name,
                    expected_bytes=record["file_bytes"], expected_sha256=record["sha256"])
    journal_path = Path(workspace) / "release-recovery" / (
        str(release["id"]) + "-" + hashlib.sha256(path.name.encode()).hexdigest()[:24] + ".json")
    journal = read(journal_path) if journal_path.exists() else dict(identity, delete_attempts=0)
    if any(journal.get(key) != value for key, value in identity.items()):
        raise RuntimeError("Saved upload recovery belongs to a different original")
    asset_id = asset.get("id")
    reported_size = asset.get("size")
    if (type(asset_id) is not int or asset_id <= 0 or asset.get("name") != path.name
            or asset.get("state") != "starter" or asset.get("digest") not in (None, "")
            or type(reported_size) is not int or reported_size < 0):
        raise RuntimeError("Release asset is not a recoverable incomplete upload; existing asset is preserved")
    if journal.get("empty_asset_id", asset_id) != asset_id:
        raise RuntimeError("The one incomplete-upload recovery was already used; transport receipts and the new failed asset are retained")
    # Keep the historical ID field so existing recovery journals retain their
    # identity and retry limit. GitHub can report the expected nonzero size for
    # a failed starter, so record that value without treating it as saved data.
    journal.update(empty_asset_id=asset_id, asset_state="starter", reported_asset_bytes=reported_size,
                   asset_digest=asset.get("digest"))
    # A previous DELETE may have succeeded despite a lost response. Check the
    # release membership before sending any mutation, including on restart.
    while True:
        refreshed = service.list_assets(release)
        remote.clear()
        remote.update(refreshed)
        observed = refreshed.get(path.name)
        if observed is None:
            journal["deletion_confirmed"] = True
            save(journal_path, journal)
            return None
        if observed.get("state") == "uploaded":
            transfer.check_remote(observed, record)
            journal["completed_asset_reused"] = observed["id"]
            save(journal_path, journal)
            return observed
        if (observed.get("id") != asset_id or observed.get("name") != path.name
                or observed.get("state") != "starter" or observed.get("digest") not in (None, "")
                or type(observed.get("size")) is not int or observed.get("size") != reported_size):
            raise RuntimeError("Release asset changed during incomplete-upload recovery; existing asset is preserved")
        if journal["delete_attempts"] >= MUTATION_ATTEMPTS:
            raise RuntimeError("Incomplete-upload deletion attempt limit reached; transport receipts and source original are retained")
        journal["delete_attempts"] += 1
        save(journal_path, journal)
        try:
            service.request("DELETE", f"{transfer.API_PATH}/releases/assets/{asset_id}", {204, 404})
        except ReleaseAPIError as error:
            if not error.retryable:
                raise
            wait_before_retry(error, journal["delete_attempts"] - 1)
        # A successful response also requires a confirming membership read.


def upload_asset_with_recovery(service, transfer, workspace, release, tag, path, record, remote):
    """Reconcile failed uploads and permit one retransmission without clobbering."""
    try:
        from .release_api import ReleaseAPIError, MUTATION_ATTEMPTS, wait_before_retry
    except ImportError:
        from release_api import ReleaseAPIError, MUTATION_ATTEMPTS, wait_before_retry
    attempts = MUTATION_ATTEMPTS
    if path.name in remote:
        asset = recover_empty_release_asset(service, transfer, workspace, release, tag, path, record,
                                            remote[path.name], remote)
        if asset is not None:
            return asset
        attempts = 1  # One replacement for this already failed upload.
    for attempt in range(attempts):
        try:
            return service.upload(release, path)
        except ReleaseAPIError as error:
            duplicate = error.status == 422 and "already_exists" in error.codes
            if not duplicate and not error.retryable:
                raise
            if error.retryable:
                wait_before_retry(error, attempt)
            refreshed = service.list_assets(release)
            remote.clear()
            remote.update(refreshed)
            if path.name in refreshed:
                asset = refreshed[path.name]
                if asset.get("state") == "uploaded":
                    return asset
                if attempt + 1 == attempts:
                    raise
                completed = recover_empty_release_asset(service, transfer, workspace, release, tag, path,
                                                        record, asset, remote)
                if completed is not None:
                    return completed
            elif duplicate or attempt + 1 == attempts:
                raise


def publish_release_with_recovery(service, transfer, release):
    """Confirm an uncertain publication before repeating the same draft update."""
    try:
        from .release_api import ReleaseAPIError, MUTATION_ATTEMPTS, wait_before_retry
    except ImportError:
        from release_api import ReleaseAPIError, MUTATION_ATTEMPTS, wait_before_retry
    route = f"{transfer.API_PATH}/releases/{int(release['id'])}"
    for attempt in range(MUTATION_ATTEMPTS):
        try:
            service.publish(release)
        except ReleaseAPIError as error:
            # Reads already used their bounded retries in the transport. Only
            # an uncertain PATCH requires a publication-state reconciliation.
            if error.details.get("method") != "PATCH" or not error.retryable:
                raise
            wait_before_retry(error, attempt)
            observed = service.request("GET", route, {200})
            if observed.get("id") != release["id"] or observed.get("tag_name") != release["tag_name"]:
                raise RuntimeError("Release publication lookup changed identity; existing uploads are retained")
            if observed.get("draft") is False and observed.get("published_at"):
                return observed
            if observed.get("draft") is not True or attempt + 1 == MUTATION_ATTEMPTS:
                raise
        else:
            return service.request("GET", route, {200})


def publish_originals(args, records, originals, tag, release_description):
    """Resume named uploads. Never overwrite an asset or rewrite its release tag."""
    try:
        from .release_api import make_release_service
    except ImportError:
        from release_api import make_release_service
    repository_modules(args.repo)
    transfer = importlib.import_module("lehd_origin_destination").transfer
    release_credential()
    transfer.MUTATION_INTERVAL = 8.0
    receipt_path = args.workspace / (tag + "-release.json")
    receipt = None
    if receipt_path.exists():
        receipt = read(receipt_path)
        if (set(receipt["assets"]) == set(records) and not receipt.get("draft", True)
                and all(receipt["assets"][name].get("digest") == "sha256:" + record["sha256"]
                        and receipt["assets"][name].get("size") == record["file_bytes"]
                        for name, record in records.items())):
            return receipt
    with release_lock(args.workspace, tag):
        service = make_release_service(transfer, args.workspace)
        release = find_release_for_upload(service, transfer.API_PATH, args.workspace, tag, receipt)
        if release is None:
            revision = release_target_revision(service, transfer.API_PATH)
            service.verify_tag(tag, revision, may_be_absent=True)
            release = create_release_with_recovery(service, transfer, args.workspace, tag, revision,
                                                   release_description)
            remember_release(args.workspace, transfer.API_PATH, release)
        save(receipt_path, dict(tag=tag, release_id=release["id"], draft=release["draft"],
                               release_target_commitish=release.get("target_commitish"),
                               assets=receipt.get("assets", {}) if receipt else {}))
        remote = service.list_assets(release)
        for name, record in records.items():
            if name not in remote or remote[name].get("state") == "starter":
                if not release["draft"]:
                    raise RuntimeError("Published release is missing an expected original; do not change its membership automatically")
                remote[name] = upload_asset_with_recovery(service, transfer, args.workspace, release, tag,
                                                         originals[name], record, remote)
            transfer.check_remote(remote[name], record)
            save(receipt_path, dict(tag=tag, release_id=release["id"], draft=release["draft"],
                                   release_target_commitish=release.get("target_commitish"),
                                   assets={k: remote[k] for k in records if k in remote}))
            print(f"Release {tag}: {name}", flush=True)
        if set(remote) != set(records):
            raise RuntimeError("Release contains an unexpected inventory; preserve it for targeted review")
        published = publish_release_with_recovery(service, transfer, release)
        if published.get("draft") is not False or published.get("tag_name") != tag or not published.get("published_at"):
            raise RuntimeError("Release publication was not confirmed; existing uploads are retained")
        remember_release(args.workspace, transfer.API_PATH, published)
        result = dict(tag=tag, release_id=release["id"], draft=False, assets={k: remote[k] for k in records},
                      release_target_commitish=published.get("target_commitish", release.get("target_commitish")),
                      published_utc=published["published_at"],
                      validation="server-reported size, SHA-256 and uploaded state; checked once per new asset")
        save(receipt_path, result)
        return result


def fetch_registered_original(row, manifest, name, destination):
    """Retrieve a missing processing input for substantive parsing, never for an audit."""
    if (row / name).exists():
        return row / name
    sidecar = read(row / (name + ".sidecar.json"))
    stage = Path.home() / "substancenet-release-staging"
    if sidecar.get("staging_path") and (stage / sidecar["staging_path"]).exists():
        return stage / sidecar["staging_path"]
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / name
    if target.exists() and target.stat().st_size == sidecar["file_bytes"]:
        return target
    if not sidecar.get("asset_url", "").startswith("https://github.com/LukeJamesMiller/SubstanceNet/releases/download/"):
        raise ValueError("Missing original has no registered approved Release URL")
    temporary = target.with_suffix(target.suffix + ".partial")
    checksum = hashlib.sha256()
    with urlopen(Request(sidecar["asset_url"], headers={"User-Agent": "SubstanceNet-collector"}), timeout=120) as response:
        with temporary.open("wb") as out:
            while block := response.read(1024 * 1024):
                out.write(block)
                checksum.update(block)
    if temporary.stat().st_size != sidecar["file_bytes"] or checksum.hexdigest() != sidecar["sha256"]:
        raise ValueError("Downloaded processing original differs from registered receipt")
    temporary.replace(target)
    return target


def existing_layout_staging_path(original, snapshot, row):
    """Keep old readers compatible using a same-volume hard link, not a duplicate."""
    staging = (Path.home() / "substancenet-release-staging").resolve()
    original = Path(original).resolve()
    if original.is_relative_to(staging):
        return original.relative_to(staging).as_posix()
    relative = Path(snapshot) / "deterministic" / row / original.name
    target = staging / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if not os.path.samefile(target, original) and (target.stat().st_size != original.stat().st_size or digest(target) != digest(original)):
            raise ValueError("Existing external original differs in shared staging")
    else:
        try:
            os.link(original, target)
        except OSError as error:
            if error.errno != errno.EXDEV:
                raise
            shutil.copyfile(original, target)
    return relative.as_posix()


def add_public_asset(package, name, asset):
    package["remote_assets"][name] = {key: asset[key] for key in
        ("name", "size", "digest", "id", "browser_download_url", "state")}


def track_external_reclaim(package, logical_name, path, external_entry, staging_path=None):
    """Record a private processing copy, never delete it before publication."""
    path = Path(path).resolve()
    item = dict(path=str(path), bytes=external_entry["file_bytes"], sha256=external_entry["sha256"],
                stat=stat_identity(path), external_original=logical_name)
    if staging_path:
        item["owned_staging_alias"] = staging_path
    package.setdefault("reclaim_candidates", []).append(item)


def track_split_reclaim(package, path, checksum, size, logical_parts):
    path = Path(path).resolve()
    package.setdefault("reclaim_candidates", []).append(dict(path=str(path), bytes=size, sha256=checksum,
        stat=stat_identity(path), split_original_parts=list(logical_parts)))


def reclaim_package(repository, candidate, allowed_work_root, logger=None):
    """Remove explicitly owned processing copies after the caller confirms push.

    The caller must serialize this with registration and must not call it while
    another task is reading this preparation workspace. No public object, source
    checkout file, prior-job original, receipt, or unregistered original is removed.
    """
    candidate = Path(candidate).resolve()
    package = read(candidate / "package.json")
    workspace = Path(package["workspace"]).resolve()
    allowed = Path(allowed_work_root).resolve()
    repository = Path(repository).resolve()
    if not workspace.is_relative_to(allowed) or workspace.is_relative_to(repository):
        raise ValueError("Cleanup workspace is outside the approved processing root")
    row = repository / "snapshots" / package["snapshot"] / package["row"]
    manifest = read(row / "manifest.json")
    removed, skipped, released = [], [], 0
    unlinked_inodes = set()
    unique = {entry["path"]: entry for entry in package.get("reclaim_candidates", [])}
    for entry in unique.values():
        path = Path(entry["path"])
        if not path.exists():
            continue
        current_identity = stat_identity(path)
        expected_identity = entry.get("stat", current_identity)
        identity_matches = (current_identity == expected_identity or
                            (tuple(current_identity[:2]) in unlinked_inodes and current_identity[:4] == expected_identity[:4]))
        if (not path.is_relative_to(workspace) or path.is_symlink() or path.resolve() != path
                or not path.is_file() or not identity_matches):
            skipped.append(str(path))
            continue
        registered = False
        if "registered_file" in entry:
            relative = entry["registered_file"]
            target = checked_path(row, relative)
            registered = (manifest["files"].get(relative) == entry["sha256"] and target.exists()
                          and target.stat().st_size == entry["bytes"])
        elif "external_original" in entry:
            record = manifest.get("external_originals", {}).get(entry["external_original"], {})
            registered = record.get("sha256") == entry["sha256"] and record.get("file_bytes") == entry["bytes"]
        elif "split_original_parts" in entry:
            parts = [manifest.get("external_originals", {}).get(name, {}) for name in entry["split_original_parts"]]
            registered = bool(parts) and all(p.get("sha256") and p.get("release_asset_id") for p in parts)
            registered = registered and sum(p["file_bytes"] for p in parts) == entry["bytes"]
        elif "derived_outputs" in entry:
            registered = bool(entry["derived_outputs"]) and all(manifest["files"].get(name) == checksum
                         for name, checksum in entry["derived_outputs"].items())
        if not registered or path.stat().st_size != entry["bytes"]:
            skipped.append(str(path))
            continue
        if entry.get("owned_staging_alias"):
            staging = (Path.home() / "substancenet-release-staging").resolve()
            alias = staging / entry["owned_staging_alias"]
            owned = staging / package["snapshot"] / "deterministic" / package["row"]
            if alias.is_relative_to(owned) and alias.exists() and not alias.is_symlink() and os.path.samefile(path, alias):
                alias.unlink()
        status = path.stat()
        if status.st_nlink == 1:
            released += status.st_blocks * 512
        path.unlink()
        unlinked_inodes.add((status.st_dev, status.st_ino))
        removed.append(str(path))
    result = dict(removed=len(removed), released_bytes=released, skipped=skipped,
                  basis="Previously prepared identities and published manifest entries; no rehash of unchanged data")
    save(candidate / "reclaimed.json", result)
    if logger:
        logger("processing_copies_reclaimed", **{key: result[key] for key in ("removed", "released_bytes")})
    return result


def fbi_transport_events(receipt_directory):
    """Read the broker's safe receipts without exposing signed query strings."""
    events = []
    for receipt in Path(receipt_directory).rglob("*.json"):
        try:
            event = read(receipt)
        except (OSError, ValueError):
            continue
        if isinstance(event, dict):
            events.append((receipt.name, event))
    return events


def fbi_accepted_robots_event(event):
    return (event.get("public_address") in (
        "https://cde.ucr.cjis.gov/robots.txt",
        "https://cde-prd-data.s3.us-gov-east-1.amazonaws.com/robots.txt")
        and event.get("result") == "no_robots_rule_for_checked_paths"
        and not event.get("error"))


def fbi_access_scope(events, key):
    """Separate an actual broker denial from one object or accepted robots response."""
    from urllib.parse import parse_qs, urlsplit
    def broker_event(event):
        address = urlsplit(event.get("unsigned_broker_request", ""))
        return (address.scheme == "https" and address.netloc == "cde.ucr.cjis.gov"
                and address.path == "/LATEST/s3/signedurl" and not address.fragment
                and parse_qs(address.query) == {"key": [key]})
    def object_event(event):
        return (event.get("destination_host") == "cde-prd-data.s3.us-gov-east-1.amazonaws.com"
                and event.get("destination_path") == "/" + key)
    denied = [(name, event) for name, event in events
              if event.get("http_status") in (401, 403) and not fbi_accepted_robots_event(event)]
    ignored = sum(event.get("http_status") in (401, 403) and fbi_accepted_robots_event(event)
                  for _, event in events)
    result = dict(scope="none", denied_responses=len(denied), accepted_robots_denials=ignored,
                  official_broker_refresh_allowed=False)
    if not denied:
        return result
    result["status"] = max(event["http_status"] for _, event in denied)
    if any(broker_event(event) for _, event in denied):
        result["scope"] = "broker"
    elif all(name in ("size.json", "transfer.json") and object_event(event) for name, event in denied):
        result["scope"] = "object"
        result["official_broker_refresh_allowed"] = all(event["http_status"] == 403 for _, event in denied) and any(
            name == "broker.json" and event.get("http_status") == 200 and not event.get("error")
            and broker_event(event) and object_event(event) for name, event in events)
    else:
        result["scope"] = "unknown"
    return result


def fbi_current_host_hold(workspace):
    """Migrate only a legacy hold whose saved receipts establish its actual scope."""
    host_hold = workspace.parent / "fbi-access-hold.json"
    with (workspace.parent / ".fbi-access-hold.lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        hold = read(host_hold) if host_hold.exists() else {}
        if hold.get("status") in (401, 403) and not hold.get("scope"):
            receipt_directory = hold.get("receipt_directory")
            evidence = fbi_transport_events(receipt_directory) if isinstance(receipt_directory, str) and Path(receipt_directory).is_absolute() else []
            classification = fbi_access_scope(evidence, hold.get("object_key", ""))
            migrated = dict(hold, scope=classification["scope"], scope_evidence=classification,
                            prior_hold=dict(hold))
            if classification["scope"] == "none":
                if classification["accepted_robots_denials"]:
                    migrated.update(status=None, resolution="The recorded robots denial was accepted by the source collector; it was not a data access denial.")
                else:
                    migrated.update(scope="unknown", resolution="Saved receipts do not identify the denied request.")
            save(host_hold, migrated)
            hold = migrated
        return hold


def collect_fbi_original(args, key, acquisition):
    """Bound transport retries; one signed-link refresh never becomes an access bypass."""
    original = acquisition / "originals" / key
    original_receipt = original.with_suffix(".json")
    if original_receipt.exists() and original.exists():
        entry = read(original_receipt)
        if entry.get("object_key") == key and original.stat().st_size == entry.get("size_bytes"):
            return acquisition, entry
    retry_path = args.workspace / "fbi-retry.json"
    retry = read(retry_path) if retry_path.exists() else {"retries": 0}
    host_hold = args.workspace.parent / "fbi-access-hold.json"
    hold = fbi_current_host_hold(args.workspace)
    if hold.get("status") in (401, 403) and hold.get("scope") != "object":
        raise RuntimeError(f"FBI shared broker or unidentified access hold HTTP {hold['status']}; inspect the saved fbi-access-hold.json receipt_directory before retrying")
    if hold.get("until", 0) > time.time():
        print(f"FBI publisher cooldown: {hold['until'] - time.time():.0f} seconds", flush=True)
        while hold["until"] > time.time():
            time.sleep(min(1.0, max(0, hold["until"] - time.time())))
    while retry.get("next_attempt_utc_epoch", 0) > time.time():
        time.sleep(min(1.0, max(0, retry["next_attempt_utc_epoch"] - time.time())))
    while True:
        batch_path = acquisition / "batch.json"
        original = acquisition / "originals" / key
        original_receipt = original.with_suffix(".json")
        if original_receipt.exists() and original.exists():
            entry = read(original_receipt)
            if entry.get("object_key") == key and original.stat().st_size == entry.get("size_bytes"):
                return acquisition, entry
        interrupted_partial = not batch_path.exists() and any(acquisition.glob("originals/**/*.partial"))
        if not batch_path.exists() and not interrupted_partial:
            subprocess.run([sys.executable, "-B", str(args.repo / "collectors/fbi_broker_batch.py"),
                            str(args.repo), key, "--max-bytes", "1900000000"], cwd=acquisition)
        batch = read(batch_path) if batch_path.exists() else {}
        entries = [entry for entry in batch.get("staged_not_published", []) if entry.get("object_key") == key]
        if len(entries) == 1:
            return acquisition, entries[0]
        receipt_events = fbi_transport_events(acquisition / "receipts")
        events = [event for _, event in receipt_events if not fbi_accepted_robots_event(event)]
        statuses = {event["http_status"] for event in events if "http_status" in event}
        errors = {item.get("error") for item in batch.get("failures", [])}
        access = fbi_access_scope(receipt_events, key)
        refresh_link = (access["scope"] == "object" and access["official_broker_refresh_allowed"]
                        and retry.get("signed_link_refreshes", 0) == 0 and retry["retries"] < 2)
        if access["scope"] in ("broker", "unknown"):
            record = dict(access, object_key=key, receipt_directory=str(acquisition / "receipts"))
            with (args.workspace.parent / ".fbi-access-hold.lock").open("a+b") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                save(host_hold, record)
            raise RuntimeError(f"FBI shared broker or unidentified HTTP {access['status']} access denial preserved; inspect fbi-access-hold.json")
        if access["scope"] == "object" and not refresh_link:
            save(args.workspace / "fbi-object-access-hold.json", dict(access, object_key=key,
                 receipt_directory=str(acquisition / "receipts"), signed_link_refreshes=retry.get("signed_link_refreshes", 0)))
            raise RuntimeError("FBI object access denied; saved transport receipts retained. Other object keys may continue.")
        transient = interrupted_partial or bool(statuses & {408, 429, 500, 502, 503, 504}) or bool(errors & {
            "TimeoutError", "URLError", "ConnectionResetError", "ConnectionAbortedError"})
        if not (transient or refresh_link) or retry["retries"] >= 2:
            raise RuntimeError("FBI acquisition has no complete original; inspect saved transport receipts for this task")
        delay = 30 * (retry["retries"] + 1)
        if 429 in statuses:
            values = [event.get("headers", {}).get("Retry-After", "") for event in events]
            delay = max([300] + [int(value) for value in values if value.isdecimal()])
            with (args.workspace.parent / ".fbi-access-hold.lock").open("a+b") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                existing = read(host_hold) if host_hold.exists() else {}
                if existing.get("status") not in (401, 403) or existing.get("scope") == "object":
                    save(host_hold, {"status": 429, "until": time.time() + delay, "object_key": key})
        retry["retries"] += 1
        if refresh_link:
            retry["signed_link_refreshes"] = retry.get("signed_link_refreshes", 0) + 1
        retry["next_attempt_utc_epoch"] = time.time() + delay
        save(retry_path, retry)
        backup = acquisition.with_name(acquisition.name + f"-failed-{retry['retries']}")
        if backup.exists():
            raise RuntimeError("FBI retry evidence already exists; preserve it before another attempt")
        acquisition.rename(backup)
        acquisition.mkdir(mode=0o700)
        reason = "refreshing the official signed link once" if refresh_link else "transient transport failure"
        print(f"FBI {key}: {reason}; retry {retry['retries']}/2 after {delay}s", flush=True)
        while retry["next_attempt_utc_epoch"] > time.time():
            time.sleep(min(1.0, max(0, retry["next_attempt_utc_epoch"] - time.time())))


def fbi(args):
    import pyarrow as arrow
    import pyarrow.parquet as parquet
    repository_modules(args.repo)
    parser = importlib.import_module("derive_fbi_suspected_drugs")
    broker = importlib.import_module("fbi_broker_batch")
    row = args.repo / "snapshots" / args.snapshot / "row_46"
    manifest = read(row / "manifest.json")
    key = args.object_key
    match = re.fullmatch(r"nibrs/incident/(20[0-9]{2})/([A-Z]{2})-\1\.zip", key)
    if not match:
        raise ValueError("Invalid FBI inventory object key")
    year, state = match.groups()
    name = Path(key).name
    inventory, inventory_hash = broker.load_choices(args.repo, [key], False)
    original_registered = name in manifest.get("files", {}) or name in manifest.get("external_originals", {})
    acquisition = args.workspace / "acquisition"
    acquisition.mkdir(exist_ok=True)
    if original_registered:
        original = fetch_registered_original(row, manifest, name, acquisition)
        sidecar = read(row / (name + ".sidecar.json"))
    else:
        prior_index = args.workspace.parent / "recovery-index.json"
        recovered = read(prior_index).get(key) if prior_index.exists() else None
        if recovered and recovered.get("conflicting_saved_versions"):
            raise RuntimeError("Different privately staged FBI versions need a targeted version selection")
        if recovered:
            acquisition = Path(recovered["acquisition"])
            entry = recovered["entry"]
            print(f"Reusing completed private FBI original: {name}", flush=True)
        else:
            acquisition, entry = collect_fbi_original(args, key, acquisition)
        original = checked_path(acquisition, entry["path"])
        if original.stat().st_size != entry["size_bytes"]:
            raise ValueError("Staged FBI original size changed")
        sidecar = dict(source_row=46, source_name="FBI Crime Data Explorer", source_address=entry["unsigned_broker_request"],
                       request={"method": "GET", "key": key}, retrieved_utc=entry["publisher_retrieval_complete_utc"],
                       file_name=name, file_bytes=entry["size_bytes"], sha256=entry["sha256"], release=year,
                       status_in_source="not stated", terms_acceptance="No agreement accepted; Q-040",
                       native_geography="reporting agency", native_time_step="incident and reporting month",
                       coverage_start=year, coverage_end=year, snapshot=args.snapshot,
                       collector="substancenet deterministic source adapter", manual_steps="none",
                       notes=broker.CITE + ". No FBI endorsement. Reporting labels are not publication dates.",
                       source_terms_record=str(broker.FINDINGS))
    package = new_package(args.snapshot, "row_46")
    derived = args.workspace / "derived"
    derived.mkdir(exist_ok=True)
    checks_path = derived / "checks.json"
    if checks_path.exists():
        checks = read(checks_path)
        if checks["input_sha256"] != sidecar["sha256"]:
            raise ValueError("FBI receipt identifies another original")
    else:
        checks = derive_fbi(parser, original, sidecar, state, year, derived, arrow, parquet)
        save(checks_path, checks)
    for artifact in checks["outputs"]:
        add_file(package, derived / artifact, f"{Path(name).stem}/{artifact}", checks["outputs"][artifact]["sha256"])
    add_file(package, checks_path, f"{Path(name).stem}/checks.json")
    if not original_registered:
        if original.stat().st_size < GIT_LIMIT:
            add_file(package, original, name, sidecar["sha256"])
        else:
            publication = publish_originals(args, {name: sidecar}, {name: original},
                                           f"{args.snapshot}-fbi-{Path(name).stem.lower()}",
                                           "FBI Crime Data Explorer original. Source provenance is in the SubstanceNet snapshot.")
            asset = publication["assets"][name]
            sidecar.update(release_asset_id=asset["id"], asset_url=asset["browser_download_url"],
                           staging_path=existing_layout_staging_path(original, args.snapshot, "row_46"),
                           publication_status="published Release asset")
            package["external_originals"][name] = {field: sidecar[field] for field in
                ("release_asset_id", "asset_url", "file_bytes", "sha256", "source_address")}
            add_public_asset(package, name, asset)
            track_external_reclaim(package, name, original, package["external_originals"][name], sidecar["staging_path"])
        sidecar_path = derived / (name + ".sidecar.json")
        save(sidecar_path, sidecar)
        add_file(package, sidecar_path, sidecar_path.name)
    finish(args.workspace, package)


FBI_CONTEXT_FLAGS = ("drug_record_key_flag", "property_context_flag", "incident_context_flag",
                     "agency_context_flag", "drug_type_context_flag", "drug_measure_context_flag",
                     "incident_date_flag")


def resolve_fbi_members(parser, archive):
    """Find one native drug table; resolve context only within its package directory."""
    names = [member.filename for member in archive.infolist() if not member.is_dir()]
    expected = (parser.MEMBER, *parser.REQUIRED_CONTEXT, parser.README)
    candidates = {name: [path for path in names if Path(path).name.casefold() == name.casefold()]
                  for name in expected}
    drug_members = candidates[parser.MEMBER]
    package = Path(drug_members[0]).parent if len(drug_members) == 1 else None
    selected = {name: [path for path in matches if package is None or Path(path).parent == package]
                for name, matches in candidates.items()}
    members = {name: matches[0] if len(matches) == 1 else None for name, matches in selected.items()}
    flags = {name: "resolved" if len(matches) == 1 else
             "ambiguous_member_in_package" if matches else "missing_member_in_package"
             for name, matches in selected.items()}
    return members, dict(selected_package=str(package) if package is not None else None,
                         member_candidates=candidates, member_flags=flags)


def fbi_legacy_layout(parser, archive, members):
    """Read only the ASCII schema; a decoder's read-ahead must not reject later cells."""
    with archive.open(members[parser.MEMBER]) as stream, io.TextIOWrapper(
            stream, encoding="utf-8-sig", errors="surrogateescape", newline="") as text:
        fields = tuple(next(csv.reader(text, strict=True), ()))
    if fields not in (parser.NATIVE, parser.LEGACY_HEADERS[parser.MEMBER]):
        raise ValueError(f"Unexpected FBI native CSV header: {members[parser.MEMBER]}")
    return fields == parser.LEGACY_HEADERS[parser.MEMBER]


def read_fbi_table(parser, archive, member, required, headers, *, exact=False, legacy=False, decoding=None):
    """Keep published cells and headers; filename case does not change a CSV schema."""
    invalid_utf8 = re.compile(r"[\udc80-\udcff]")
    decoding_record = dict(primary_encoding="utf-8-sig", invalid_utf8_cells=0,
                           projected_fallback_cells=0, projected_fallback_columns=[],
                           fallback_encoding="cp1252", fallback_basis="Strict reversible fallback for invalid UTF-8 projected cells; not a publisher encoding declaration.")
    fallback_columns = set()
    with archive.open(member) as stream, io.TextIOWrapper(
            stream, encoding="utf-8-sig", errors="surrogateescape", newline="") as text:
        reader = csv.reader(text, strict=True)
        fields = tuple(next(reader, ()))
        if any(invalid_utf8.search(field) for field in fields):
            raise ValueError(f"Invalid UTF-8 in FBI CSV header: {member}")
        if legacy:
            canonical = next(name for name in parser.LEGACY_HEADERS
                             if name.casefold() == Path(member).name.casefold())
            if fields != parser.LEGACY_HEADERS[canonical]:
                raise ValueError(f"Unexpected legacy FBI CSV schema: {member}")
        elif not fields or not all(fields) or len(set(fields)) != len(fields):
            raise ValueError(f"Invalid FBI CSV header: {member}")
        source_fields = tuple(field.upper() for field in required) if legacy else required
        if not (fields == source_fields if exact else all(fields.count(field) == 1 for field in source_fields)):
            raise ValueError(f"Unexpected FBI CSV schema: {member}")
        if headers.setdefault(member, fields) != fields:
            raise ValueError(f"Changed FBI CSV header: {member}")
        positions = [fields.index(field) for field in source_fields]
        for line in reader:
            if len(line) != len(fields):
                raise ValueError(f"Invalid FBI CSV row width: {member}:{reader.line_num}")
            invalid_positions = {index for index, cell in enumerate(line)
                                 if not cell.isascii() and invalid_utf8.search(cell)}
            decoding_record["invalid_utf8_cells"] += len(invalid_positions)
            projected = {}
            for field, position in zip(required, positions, strict=True):
                cell = line[position]
                if position in invalid_positions:
                    raw = cell.encode("utf-8", errors="surrogateescape")
                    try:
                        cell = raw.decode("cp1252", errors="strict")
                    except UnicodeDecodeError as error:
                        raise ValueError(f"FBI CSV encoding is unresolved: {member}:{reader.line_num}:{field}; original bytes retained") from error
                    if cell.encode("cp1252", errors="strict") != raw:
                        raise ValueError(f"FBI CSV decoding was not reversible: {member}:{reader.line_num}:{field}")
                    decoding_record["projected_fallback_cells"] += 1
                    fallback_columns.add(field)
                projected[field] = cell
            yield projected
    decoding_record["projected_fallback_columns"] = sorted(fallback_columns)
    if decoding is not None and decoding.setdefault(member, decoding_record) != decoding_record:
        raise ValueError(f"FBI CSV decoding changed between ordinary parsing passes: {member}")


def derive_fbi(parser, original, sidecar, state, year, output, arrow, parquet):
    """Retain every native drug row, including rows without uniquely linked context."""
    counts, records, outputs = Counter(), 0, {}
    context_counts = {field: Counter() for field in FBI_CONTEXT_FLAGS}
    with zipfile.ZipFile(original) as archive:
        members, diagnostics = resolve_fbi_members(parser, archive)
        if members[parser.MEMBER] is None:
            save(output / "member-diagnostic.json", diagnostics)
            raise ValueError("FBI native drug table is missing or ambiguous; inspect derived/member-diagnostic.json")
        legacy = fbi_legacy_layout(parser, archive, members)
        headers, decoding = {}, {}
        def read_table(*args, **kwargs):
            return read_fbi_table(parser, *args, **kwargs, decoding=decoding)
        indexes = relevant_fbi_context(parser, archive, members, headers, legacy=legacy,
                                      read_table=read_table, diagnostics=diagnostics)
        fields = (*parser.NATIVE, *parser.EXTRA, parser.PUBLISHED_DATE,
                  "source_record_number", *FBI_CONTEXT_FLAGS)
        nullable = {"geo_code", "period_start", "period_end", "suspected_drug_code", "suspected_drug_name",
                    "drug_measure_code", "drug_measure_name", "incident_id", "agency_id", "report_date_flag",
                    parser.PUBLISHED_DATE}
        schema = arrow.schema([arrow.field(field, arrow.string(), nullable=field in nullable) for field in fields])
        batch, number = [], 0
        def write_batch(rows):
            nonlocal number
            filename = f"suspected-drugs-wide-{number:05d}.parquet"
            target = output / filename
            parquet.write_table(arrow.Table.from_pylist(rows, schema=schema), target, compression="zstd")
            if parquet.ParquetFile(target).metadata.num_rows != len(rows):
                raise ValueError("FBI Parquet row count mismatch")
            outputs[filename] = dict(bytes=target.stat().st_size, sha256=digest(target))
            number += 1
        for record in resolved_fbi_rows(parser, archive, members, indexes, state, year, headers,
                                        diagnostics, read_table=read_table, legacy=legacy):
            records += 1
            counts[record["value_flag"]] += 1
            for field in FBI_CONTEXT_FLAGS:
                context_counts[field][record[field]] += 1
            batch.append(record)
            if len(batch) == 100_000:
                write_batch(batch)
                batch = []
        if batch or not records:
            write_batch(batch)
        if records != diagnostics["native_records"]:
            raise ValueError("FBI output does not retain every native drug row")
    return dict(format="fbi-suspected-drugs-ordinary-v2", parser_version="source-context-flags-v3",
                input_sha256=sidecar["sha256"], records=records, source_order_preserved=True,
                quantity_flags=dict(counts), context_flags={field: dict(values) for field, values in context_counts.items()},
                csv_headers=headers, csv_decoding=decoding, member_paths=members, legacy_layout=legacy,
                selected_package=diagnostics["selected_package"], member_candidates=diagnostics["member_candidates"],
                member_flags=diagnostics["member_flags"], context_index_counts=diagnostics["context_index_counts"],
                outputs=outputs, fields=list(fields), nullable_context_fields=sorted(nullable),
                context_policy="Missing or ambiguous links are null and explicitly flagged. No candidate is chosen; "
                               "all source context remains in the unchanged original ZIP.",
                unit="Native code and label retained; no conversion or addition of incompatible units",
                geography="Native reporting agency. County attribution is a separate construction decision.",
                validation="source schemas, source-order row counts, explicit context and date flags, numeric and missing quantities, Parquet row counts")


def relevant_fbi_context(parser, archive, members, headers, *, legacy, read_table=None, diagnostics=None):
    """Keep only referenced lookup rows; a duplicate key never selects a winner."""
    read_table = read_table or parser.read_table
    diagnostics = diagnostics if diagnostics is not None else {}
    wanted_properties, wanted_types, wanted_units = set(), set(), set()
    drug_key_counts, native_records = Counter(), 0
    for record in read_table(archive, members[parser.MEMBER], parser.NATIVE, headers, exact=True, legacy=legacy):
        wanted_properties.add(record["property_id"])
        wanted_types.add(record.get("suspected_drug_type_id"))
        wanted_units.add(record.get("drug_measure_type_id"))
        drug_key_counts[record[parser.NATIVE[-1]]] += 1
        native_records += 1
    diagnostics.update(native_records=native_records, drug_key_counts=drug_key_counts, context_index_counts={})

    def selected_index(member, field, wanted):
        wanted = {key for key in wanted if key}
        result, duplicate_rows = {}, 0
        if wanted and members.get(member) is not None:
            for record in read_table(archive, members[member], parser.REQUIRED_CONTEXT[member], headers, legacy=legacy):
                key = record[field]
                if key not in wanted:
                    continue
                if key in result:
                    result[key] = None
                    duplicate_rows += 1
                else:
                    result[key] = record
        diagnostics["context_index_counts"][member] = dict(
            referenced_keys=len(wanted), resolved_keys=sum(row is not None for row in result.values()),
            ambiguous_keys=sum(row is None for row in result.values()), missing_keys=len(wanted - result.keys()),
            additional_duplicate_rows=duplicate_rows)
        return result

    properties = selected_index("NIBRS_PROPERTY.csv", "property_id", wanted_properties)
    incidents = selected_index("NIBRS_incident.csv", "incident_id",
                               {row["incident_id"] for row in properties.values() if row is not None})
    agencies = selected_index("agencies.csv", "agency_id",
                              {row["agency_id"] for row in incidents.values() if row is not None})
    types = selected_index("NIBRS_SUSPECTED_DRUG_TYPE.csv", "suspected_drug_type_id", wanted_types)
    units = selected_index("NIBRS_DRUG_MEASURE_TYPE.csv", "drug_measure_type_id", wanted_units)
    return properties, incidents, agencies, types, units


def resolved_fbi_rows(parser, archive, members, indexes, state, release, headers, diagnostics, *, read_table, legacy):
    """Emit one row per published observation with no guessed or multiplied joins."""
    from decimal import Decimal, InvalidOperation
    properties, incidents, agencies, types, units = indexes

    def lookup(index, key, member):
        if key is None:
            return None, "unresolved_upstream_context"
        if not key:
            return None, "blank_key_in_source"
        if members.get(member) is None:
            return None, diagnostics["member_flags"][member]
        if key not in index:
            return None, "missing_in_source"
        if index[key] is None:
            return None, "ambiguous_in_source"
        row = index[key]
        if "data_year" in row and row["data_year"] != release:
            return None, "data_year_mismatch"
        return row, "resolved"

    for number, drug in enumerate(read_table(archive, members[parser.MEMBER], parser.NATIVE, headers,
                                            exact=True, legacy=legacy), 1):
        if drug["data_year"] != release:
            raise ValueError("FBI native drug reporting year differs from the selected archive")
        property_row, property_flag = lookup(properties, drug["property_id"], "NIBRS_PROPERTY.csv")
        incident_id = property_row["incident_id"] if property_row is not None else None
        incident, incident_flag = lookup(incidents, incident_id, "NIBRS_incident.csv")
        agency_id = incident["agency_id"] if incident is not None else None
        agency, agency_flag = lookup(agencies, agency_id, "agencies.csv")
        if agency is not None and agency["state_postal_abbr"] != state:
            agency, agency_flag = None, "state_mismatch"
        elif agency is not None and not agency["ori"]:
            agency_flag = "missing_geography_in_source"
        drug_type, type_flag = lookup(types, drug["suspected_drug_type_id"], "NIBRS_SUSPECTED_DRUG_TYPE.csv")
        unit, unit_flag = lookup(units, drug["drug_measure_type_id"], "NIBRS_DRUG_MEASURE_TYPE.csv")
        published_date = incident["incident_date"] if incident is not None else None
        period, date_flag = None, "unresolved_incident_context"
        if published_date == "":
            date_flag = "missing_in_source"
        elif published_date is not None:
            try:
                period = parser.incident_period(published_date, incident["data_year"], legacy=legacy)
                date_flag = "resolved"
            except (AssertionError, ValueError):
                date_flag = "unparsed_in_source"
        value = drug[parser.VARIABLE]
        if value:
            try:
                valid_quantity = Decimal(value).is_finite()
            except InvalidOperation:
                valid_quantity = False
            if not valid_quantity:
                raise ValueError("Unexpected FBI quantity marker; review without recoding")
        drug_key = drug[parser.NATIVE[-1]]
        key_flag = "blank_key_in_source" if not drug_key else (
            "ambiguous_in_source" if diagnostics["drug_key_counts"][drug_key] > 1 else "resolved")
        yield dict(drug, geo_type="agency", geo_code=agency["ori"] if agency is not None else None,
                   geo_vintage="not stated", period_start=period, period_end=period, variable=parser.VARIABLE,
                   value_as_published=value, value=value, value_flag="observed" if value else "missing_in_source",
                   source_release=release,
                   suspected_drug_code=drug_type["suspected_drug_code"] if drug_type is not None else None,
                   suspected_drug_name=drug_type["suspected_drug_name"] if drug_type is not None else None,
                   drug_measure_code=unit["drug_measure_code"] if unit is not None else None,
                   drug_measure_name=unit["drug_measure_name"] if unit is not None else None,
                   incident_id=incident_id, agency_id=agency_id,
                   report_date_flag=incident["report_date_flag"] if incident is not None else None,
                   **{parser.PUBLISHED_DATE: published_date}, source_record_number=str(number),
                   drug_record_key_flag=key_flag, property_context_flag=property_flag,
                   incident_context_flag=incident_flag, agency_context_flag=agency_flag,
                   drug_type_context_flag=type_flag, drug_measure_context_flag=unit_flag, incident_date_flag=date_flag)


def aggregate_lehd_batches(batches, kind, arrow, compute):
    """Aggregate native block codes to their containing source-vintage counties.

    No crosswalk to a different year's counties is performed. Main and auxiliary
    records and all six job types retain distinct provenance until an annual
    same-job-type total is assembled.
    """
    totals, records = {}, 0
    for batch in batches:
        table = arrow.Table.from_batches([batch])
        if table.column_names != LEHD_FIELDS:
            raise ValueError("Unexpected LEHD columns")
        workplace, residence = table["w_geocode"], table["h_geocode"]
        for column in (workplace, residence):
            if column.null_count or not compute.all(compute.match_substring_regex(column, r"^[0-9]{15}$")).as_py():
                raise ValueError("Invalid LEHD block identifier")
        workplace_state = compute.utf8_slice_codeunits(workplace, 0, 2)
        residence_state = compute.utf8_slice_codeunits(residence, 0, 2)
        valid = compute.equal(workplace_state, residence_state) if kind == "main" else compute.not_equal(workplace_state, residence_state)
        if not compute.all(valid).as_py():
            raise ValueError("LEHD main/aux state relationship differs from source convention")
        columns = {"workplace_county": compute.utf8_slice_codeunits(workplace, 0, 5),
                   "residence_county": compute.utf8_slice_codeunits(residence, 0, 5)}
        for field in COUNT_FIELDS:
            column = table[field]
            if column.null_count or not compute.all(compute.match_substring_regex(column, r"^[0-9]+$")).as_py():
                raise ValueError("Invalid LEHD count or missing marker")
            columns[field] = compute.cast(column, arrow.int64(), safe=True)
        grouped = arrow.table(columns).group_by(["workplace_county", "residence_county"]).aggregate(
            [(field, "sum") for field in COUNT_FIELDS])
        for group in grouped.to_pylist():
            key = group["workplace_county"], group["residence_county"]
            accumulator = totals.setdefault(key, [0] * len(COUNT_FIELDS))
            for index, field in enumerate(COUNT_FIELDS):
                accumulator[index] += group[field + "_sum"]
        records += batch.num_rows
    return totals, records


def lehd_input_batches(original, wide_directory, arrow, parquet, arrow_csv):
    """Reuse the existing native Parquet if present; otherwise read the original."""
    checks_path = wide_directory / "checks.json"
    if checks_path.exists():
        checks = read(checks_path)
        for entry in checks["parts"]:
            path = wide_directory / entry["file"]
            if not path.exists() or path.stat().st_size != entry["bytes"]:
                raise ValueError("Registered native LEHD table part is missing or changed in size")
            yield from parquet.ParquetFile(path).iter_batches(batch_size=262_144)
        return
    schema = arrow.schema([(field, arrow.string()) for field in LEHD_FIELDS])
    with arrow_csv.open_csv(original,
            read_options=arrow_csv.ReadOptions(block_size=16 * 1024 * 1024, encoding="ascii"),
            convert_options=arrow_csv.ConvertOptions(column_types=schema, strings_can_be_null=False)) as reader:
        yield from reader


def write_county_table(totals, target, year, job_type, arrow, parquet):
    schema = arrow.schema([("workplace_county", arrow.string()), ("residence_county", arrow.string()),
                           ("year", arrow.int16()), ("job_type", arrow.string()),
                           *[(field, arrow.int64()) for field in COUNT_FIELDS]])
    rows = [dict(workplace_county=workplace, residence_county=residence, year=int(year), job_type=job_type,
                 **dict(zip(COUNT_FIELDS, values))) for (workplace, residence), values in sorted(totals.items())]
    table = arrow.Table.from_pylist(rows, schema=schema).replace_schema_metadata({
        "geography": "First five digits of publisher block identifiers; counties at source block vintage",
        "job_types": "Separate overlapping definitions; never sum different JT types",
        "missing_pairs": "Absent pairs are not inferred to be observed zero",
        "unit": "jobs"})
    temporary = target.with_suffix(".parquet.part")
    parquet.write_table(table, temporary, compression="zstd")
    if parquet.ParquetFile(temporary).metadata.num_rows != len(rows):
        raise ValueError("County flow Parquet row count differs")
    temporary.replace(target)
    return dict(records=len(rows), file_bytes=target.stat().st_size, sha256=digest(target))


def lehd(args):
    import pyarrow as arrow
    import pyarrow.compute as compute
    import pyarrow.csv as arrow_csv
    import pyarrow.parquet as parquet
    repository_modules(args.repo)
    collector = importlib.import_module("lehd_origin_destination")
    transfer = collector.transfer
    inventory = transfer.release_groups(transfer.source_assets(), args.snapshot)[args.year]
    row = args.repo / "snapshots" / args.snapshot / "row_56"
    manifest = read(row / "manifest.json")
    package = new_package(args.snapshot, "row_56")
    data, metadata = transfer.paths_for(args.workspace / "staging" / args.snapshot, args.year)
    data.mkdir(parents=True, exist_ok=True)
    metadata.mkdir(parents=True, exist_ok=True)
    partials = args.workspace / "county-parts"
    partials.mkdir(exist_ok=True)
    terms = {address: dict(path=str(path.relative_to(args.repo)), sha256=digest(path), accepted=False)
             for address, path in [(transfer.LEHD_TERMS, collector.SOURCE_DOC), (transfer.CENSUS_TERMS, collector.OPEN_DOC)]}
    revision = subprocess.check_output(["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True).strip()
    approved = dict(snapshot=args.snapshot, terms=terms, collector_commit=revision)
    source, originals, records, partial_receipts = None, {}, {}, {}
    shared_data, shared_metadata = transfer.paths_for(collector.STAGING / args.snapshot, args.year)
    recovery_path = args.workspace.parent / "recovery-index.json"
    recovery = read(recovery_path) if recovery_path.exists() else {}
    for asset in inventory:
        name = asset["filename"]
        match = LEHD_NAME.fullmatch(name)
        workplace, kind, job_type, year = match.groups()
        registered = name in manifest.get("external_originals", {})
        partial_path = partials / (name.removesuffix(".csv.gz") + ".parquet")
        partial_receipt_path = partial_path.with_suffix(".json")
        sidecar_path = metadata / (name + ".sidecar.json")
        shared_sidecar = shared_metadata / (name + ".sidecar.json")
        wide_directory = row / "wide" / name.removesuffix(".csv.gz")
        original = None
        recovered = recovery.get("lehd:" + name)
        if recovered and recovered.get("conflicting_saved_versions"):
            raise RuntimeError("Conflicting privately staged LEHD versions require targeted review")
        if registered:
            record = read(row / (name + ".sidecar.json"))
            if not (wide_directory / "checks.json").exists() and not partial_receipt_path.exists():
                original = fetch_registered_original(row, manifest, name, data)
        elif recovered:
            record = recovered["entry"]
            original = Path(recovered["original"])
            if original.stat().st_size != record["file_bytes"] or record["source_address"] != asset["url"]:
                raise ValueError("Recovered LEHD original conflicts with inventory")
            print(f"Reusing private LEHD original: {name}", flush=True)
        elif shared_sidecar.exists() and (shared_data / name).exists():
            record = read(shared_sidecar)
            original = shared_data / name
            if original.stat().st_size != record["file_bytes"]:
                raise ValueError("Shared staged LEHD original size differs")
        elif sidecar_path.exists() and (data / name).exists():
            record = read(sidecar_path)
            original = data / name
            if original.stat().st_size != record["file_bytes"] or record["source_address"] != asset["url"]:
                raise ValueError("Private staged LEHD original differs")
        else:
            if source is None:
                source = collector.initial_source()
            version_path = metadata / f"{workplace}-version.txt"
            if not version_path.exists():
                version = source.metadata(f"{transfer.CURRENT}{workplace}/version.txt")
                transfer.safe_write(version_path, version)
            version = version_path.read_text().strip()
            if not re.search(r"(?m)^Release Format Version 8\.\d+$", version):
                raise ValueError("Unrecognized LEHD release format")
            record = transfer.collect(source, asset, data, metadata, approved, version)
            original = data / name
        record = dict(record)
        record.setdefault("planned_asset_url", asset["asset_url"])
        records[name] = record
        if original:
            originals[name] = original
        cached = read(partial_receipt_path) if partial_receipt_path.exists() else None
        if not (cached and cached.get("source_sha256") == record["sha256"] and partial_path.exists()
                and partial_path.stat().st_size == cached.get("file_bytes")):
            if original is None and not (wide_directory / "checks.json").exists():
                original = fetch_registered_original(row, manifest, name, data)
                originals[name] = original
            batches = lehd_input_batches(original, wide_directory, arrow, parquet, arrow_csv)
            totals, count = aggregate_lehd_batches(batches, kind, arrow, compute)
            if record.get("block_pair_records") is not None and count != record["block_pair_records"]:
                raise ValueError("LEHD source record count differs from existing receipt")
            cached = dict(write_county_table(totals, partial_path, year, job_type, arrow, parquet),
                          source=name, source_sha256=record["sha256"], input_records=count, state_file_part=kind)
            save(partial_receipt_path, cached)
        record["block_pair_records"] = cached["input_records"]
        partial_receipts[name] = cached
        print(f"LEHD {name}: {cached['input_records']:,} native rows → {cached['records']:,} county pairs", flush=True)
    new_originals = set(records) - set(manifest.get("external_originals", {}))
    if new_originals:
        # An annual release contains every inventoried original. Prior uploaded
        # assets are reconciled by server metadata, without downloading them again.
        publication = publish_originals(args, records, originals, inventory[0]["release_tag"],
                                       "Original U.S. Census Bureau LEHD origin-destination Gzip CSVs. "
                                       "Job types remain distinct. Provenance and county aggregates are in the snapshot.")
        for name in sorted(new_originals):
            record = records[name]
            asset = publication["assets"][name]
            record.update(release_asset_id=asset["id"], asset_url=asset["browser_download_url"],
                          publication_status="published Release asset", release_published_utc=publication["published_utc"],
                          staging_path=existing_layout_staging_path(originals[name], args.snapshot, "row_56"))
            candidate = args.workspace / "sidecars" / (name + ".sidecar.json")
            save(candidate, record)
            add_file(package, candidate, candidate.name)
            package["external_originals"][name] = {field: record[field] for field in
                ("release_asset_id", "asset_url", "file_bytes", "sha256", "source_address")}
            add_public_asset(package, name, asset)
            track_external_reclaim(package, name, originals[name], package["external_originals"][name], record["staging_path"])
    combined = args.workspace / "county-flows"
    combined.mkdir(exist_ok=True)
    for job_type in sorted({a["job_type"] for a in inventory}):
        relative = f"county-flows/{args.year}-{job_type}.parquet"
        if registered_file(row, manifest, relative):
            continue
        totals, selected = {}, []
        for name, receipt in partial_receipts.items():
            if LEHD_NAME.fullmatch(name).group(3) != job_type:
                continue
            selected.append(dict(original=name, sha256=receipt["source_sha256"], records=receipt["input_records"]))
            part = partials / (name.removesuffix(".csv.gz") + ".parquet")
            for batch in parquet.ParquetFile(part).iter_batches(batch_size=65536):
                for record in batch.to_pylist():
                    key = record["workplace_county"], record["residence_county"]
                    accumulator = totals.setdefault(key, [0] * len(COUNT_FIELDS))
                    for position, field in enumerate(COUNT_FIELDS):
                        accumulator[position] += record[field]
        target = combined / f"{args.year}-{job_type}.parquet"
        receipt = dict(write_county_table(totals, target, args.year, job_type, arrow, parquet),
                       source_files=selected, input_records=sum(item["records"] for item in selected),
                       job_type=job_type, year=args.year,
                       geography="County prefixes of source block identifiers. No observation-year boundary crosswalk or county reassignment.",
                       interpretation="Counts are jobs. Job types overlap and must not be added together. Main and aux parts combined within the same job type.",
                       fields=COUNT_FIELDS, validation="source schemas, block IDs, main/aux relationship, nonnegative counts, source record counts and Parquet metadata")
        receipt_path = target.with_suffix(".json")
        save(receipt_path, receipt)
        add_file(package, target, relative, receipt["sha256"])
        add_file(package, receipt_path, f"county-flows/{receipt_path.name}")
    derived_outputs = {name: entry["sha256"] for name, entry in package["files"].items() if name.endswith(".parquet")}
    for name, receipt in partial_receipts.items():
        part = partials / (name.removesuffix(".csv.gz") + ".parquet")
        package.setdefault("reclaim_candidates", []).append(dict(path=str(part), bytes=part.stat().st_size,
             sha256=receipt["sha256"], stat=stat_identity(part), derived_outputs=derived_outputs))
    for name, original in originals.items():
        if name not in new_originals:
            track_external_reclaim(package, name, original, manifest["external_originals"][name])
    finish(args.workspace, package)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("wonder", "fbi", "lehd", "integrate"))
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--year")
    parser.add_argument("--object-key")
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    args.repo = args.repo.resolve(strict=True)
    args.workspace = args.workspace.resolve()
    args.workspace.mkdir(parents=True, exist_ok=True)
    if args.workspace.is_relative_to(args.repo):
        raise ValueError("Preparation workspace must be outside the repository")
    globals()[args.action](args)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # HTTP exceptions can contain signed request URLs. Do not dump traceback.
        detail = str(error)[:500] if isinstance(error, (ValueError, RuntimeError, AssertionError, FileNotFoundError, ModuleNotFoundError)) else "Inspect this task's private receipts."
        for name, value in os.environ.items():
            if len(value) > 8 and any(marker in name.upper() for marker in ("TOKEN", "KEY", "PASSWORD", "SECRET")):
                detail = detail.replace(value, "[REDACTED]")
        detail = re.sub(r"https?://[^\s]+\?[^\s]+", "[URL QUERY WITHHELD]", detail)
        print(f"Source task failed: {type(error).__name__}: {detail}", file=sys.stderr)
        sys.exit(1)
