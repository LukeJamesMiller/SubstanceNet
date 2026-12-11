#!/usr/bin/env python3
"""Publish complete historical FCC API page sets, preserving publisher responses."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import time
from urllib.parse import parse_qsl, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cms_fcc_pipeline as native
import source_pipeline as common


VERSION = "2026-12-fcc-api-pages-1"
SNAPSHOT = "first-2025-12"
PART_LIMIT = 1_900_000_000
OVERRIDES_PATH = "execution/task_overrides.json"
REPRESENTATION = "tar bundle of unchanged gzip JSON API response pages; not a native whole CSV export"


def download_pages(args, release):
    from fcc_paged_download import download_pages as download
    return download(args, release)


def seed_partition_plan(args, release):
    from fcc_partition_download import seed_partition_plan as seed
    return seed(args, release)


def download_partition(args, release, partition_id, page_budget=5):
    from fcc_partition_download import download_partition as download
    return download(args, release, partition_id, page_budget=page_budget)


def finalize_partition_manifest(args, release):
    from fcc_partition_download import finalize_partition_manifest as finalize
    return finalize(args, release)


def source_address(identifier):
    if not re.fullmatch(r"[a-z0-9]{4}-[a-z0-9]{4}", identifier):
        raise ValueError("FCC dataset identity is invalid")
    return f"https://opendata.fcc.gov/resource/{identifier}.json"


def source_request_matches(address, identifier):
    parsed = urlsplit(address)
    expected = urlsplit(source_address(identifier))
    return ((parsed.scheme, parsed.netloc, parsed.path) == (expected.scheme, expected.netloc, expected.path)
            and not parsed.fragment and all(key in {"$select", "$where", "$order", "$limit", "$offset"}
                                           for key, _ in parse_qsl(parsed.query, keep_blank_values=True)))


def validate_completed_pages(release, manifest):
    """Check the small acquisition index without rereading page payloads."""
    identifier = release["id"]
    if (manifest.get("status") != "complete" or manifest.get("dataset_id") != identifier
            or manifest.get("source_address") != source_address(identifier)):
        raise ValueError("FCC API page set is incomplete or belongs to a different source")
    fields = manifest.get("fields")
    if not fields or fields != release.get("column_ids") or len(fields) != len(set(fields)):
        raise ValueError("FCC API field identities differ from the selected publisher inventory")
    identity = manifest.get("metadata_identity")
    if (not isinstance(manifest.get("columns"), list) or not isinstance(identity, dict)
            or identity.get("dataset_id") != identifier
            or manifest.get("observation_date", release["observation_date"]) != release["observation_date"]):
        raise ValueError("FCC API page set lacks its publisher metadata identity")
    pages = manifest.get("pages")
    if not isinstance(pages, list) or not pages:
        raise ValueError("FCC API page set has no completed pages")
    names, rows = set(), 0
    for page in pages:
        name = page.get("file", "")
        path = Path(name)
        if (not name or path.is_absolute() or ".." in path.parts or path.as_posix() != name
                or not name.endswith(".json.gz") or len(name.encode()) > 100 or name in names):
            raise ValueError("FCC API page name is unsafe, repeated, or not a gzip JSON response")
        if (type(page.get("rows")) is not int or page["rows"] <= 0 or type(page.get("bytes")) is not int
                or page["bytes"] <= 0 or not source_request_matches(page.get("source_address", ""), identifier)
                or any(not re.fullmatch(r"[0-9a-f]{64}", str(page.get(key, ""))) for key in ("sha256", "decoded_sha256"))):
            raise ValueError("FCC API page receipt lacks valid source, size, count, or digest evidence")
        names.add(name)
        rows += page["rows"]
    if (type(manifest.get("expected_rows")) is not int or type(manifest.get("rows")) is not int
            or rows != manifest["expected_rows"] or rows != manifest["rows"]):
        raise ValueError("FCC API page totals do not match the completed acquisition")


def registered_api_complete(repository, snapshot, release, row_manifest=None):
    """A published page or partial descriptor is never whole-source completion."""
    row = Path(repository) / "snapshots" / snapshot / "row_50"
    if row_manifest is None:
        row_manifest = common.read(row / "manifest.json") if (row / "manifest.json").exists() else {}
    relative = f"api-pages/{release['id']}.json"
    checksum = row_manifest.get("files", {}).get(relative)
    if not checksum:
        return False
    path = row / relative
    if not path.is_file() or path.is_symlink() or common.digest(path) != checksum:
        raise ValueError("Registered FCC API completion descriptor is missing or changed")
    descriptor = common.read(path)
    if descriptor.get("status") != "complete":
        return False
    validate_completed_pages(release, descriptor)
    if (descriptor.get("snapshot") != snapshot or descriptor.get("source_observation_date") != release["observation_date"]
            or descriptor.get("canonical_bulk_source_address") != release["bulk_csv"]):
        raise ValueError("Registered FCC API completion belongs to a different source edition")
    bundles = descriptor.get("bundles")
    if not isinstance(bundles, list) or not bundles:
        raise ValueError("Registered FCC API completion has no published page bundles")
    pages, names = [], set()
    for bundle in bundles:
        name = bundle.get("file_name")
        entry = row_manifest.get("external_originals", {}).get(name)
        if (not name or name in names or not isinstance(entry, dict)
                or any(entry.get(key) != bundle.get(key) or entry.get(key) is None for key in
                       ("release_asset_id", "asset_url", "file_bytes", "sha256", "source_address", "dataset_id"))
                or entry["dataset_id"] != release["id"] or entry["source_address"] != source_address(release["id"])):
            raise ValueError("Registered FCC API completion does not match its published bundle entries")
        names.add(name)
        pages.extend((page, name) for page in bundle.get("pages", []))
    if pages != [(page["file"], page.get("bundle")) for page in descriptor["pages"]]:
        raise ValueError("Registered FCC API completion does not cover every saved page exactly once")
    return True


def completed_bulk_original(args, release):
    """Look only for completed receipts for this exact existing FCC export."""
    current = args.workspace / "original/transfer.json"
    http2_wrapper_receipt = args.workspace / "2026-12-fcc-http2-1/transfer.json"
    candidates = [current, http2_wrapper_receipt]
    for root in native.prior_production_roots(args.work_root):
        candidates.extend(sorted(root.glob(f"**/originals/{args.snapshot}/{release['id']}/transfer.json")))
    found = []
    for receipt_path in candidates:
        if not receipt_path.is_file():
            continue
        receipt = common.read(receipt_path)
        if receipt.get("status") != "downloaded_unverified":
            continue
        if receipt.get("address") != release["bulk_csv"]:
            raise ValueError("Completed FCC transfer belongs to a different source")
        name = receipt.get("file_name", "")
        if name not in {release["id"] + ".csv", release["id"] + ".csv.gz"}:
            raise ValueError("Completed FCC transfer has an unexpected original filename")
        path = receipt_path.parent / name
        if not path.is_file():
            if receipt_path in (current, http2_wrapper_receipt):
                raise ValueError("Completed FCC transfer is missing its saved original")
            continue
        if path.is_symlink() or path.stat().st_size != receipt.get("bytes"):
            raise ValueError("Completed FCC original differs from its saved transfer receipt")
        if not re.fullmatch(r"[0-9a-f]{64}", str(receipt.get("sha256_of_saved_payload_bytes", ""))):
            raise ValueError("Completed FCC transfer lacks its recorded SHA-256")
        found.append((path, receipt))
    if len({receipt["sha256_of_saved_payload_bytes"] for _, receipt in found}) > 1:
        raise ValueError("Completed FCC originals disagree; preserve them for targeted review")
    return found[0] if found else None


def package_bulk_original(args, release, inventory_path, original, receipt):
    """Use the existing full-export profile/publication path without a new GET."""
    module_path = args.repo / "collectors/fcc_form477.py"
    spec = importlib.util.spec_from_file_location("substancenet_saved_fcc", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    checksum = receipt["sha256_of_saved_payload_bytes"]
    profile_path = args.workspace / "native-profile.json"
    saved = common.read(profile_path) if profile_path.exists() else {}
    if saved.get("source_sha256") == checksum:
        profile = saved["profile"]
    else:
        profile = module.profile_csv(original, release, receipt)
        if not profile.get("matched_cached_rows") or any(profile.get(key) for key in
                ("malformed_block_rows", "malformed_state_rows", "malformed_frn_rows")):
            raise ValueError("Completed FCC native original fails the saved source profile")
        common.save(profile_path, dict(source_sha256=checksum, profile=profile))
    record = dict(source_address=release["bulk_csv"], file_name=original.name, file_bytes=receipt["bytes"],
                  sha256=checksum, retrieved_utc=receipt["ended_utc"], content_encoding=receipt["content_encoding"],
                  release=release["title"], source_observation_date=release["observation_date"])
    inventory = common.read(inventory_path)
    native.package_original(args, "row_50", original, record, profile,
        f"{args.snapshot}-fcc-form477-{release['id']}", [release["observation_date"]] * 2,
        "Federal Communications Commission", inventory["terms"],
        "Historical Form 477 provider/technology claims at 2010 Census blocks. Reused completed native original; "
        "no county broadband metric, population weighting, or Broadband Data Collection substitution is inferred.")


def tar_bytes(pages):
    content = sum(512 + ((page["bytes"] + 511) // 512) * 512 for page in pages) + 1024
    return ((content + tarfile.RECORDSIZE - 1) // tarfile.RECORDSIZE) * tarfile.RECORDSIZE


class DigestingWriter:
    def __init__(self, stream):
        self.stream, self.digest, self.bytes = stream, hashlib.sha256(), 0

    def write(self, data):
        written = self.stream.write(data)
        self.digest.update(data[:written])
        self.bytes += written
        return written


def bundle_pages(args, release, directory, manifest, limit=PART_LIMIT):
    """Make deterministic tar assets once; reuse their identity-bound receipts."""
    validate_completed_pages(release, manifest)
    batches, current = [], []
    for page in manifest["pages"]:
        if tar_bytes([page]) > limit:
            raise ValueError("One saved FCC API page exceeds the Release bundle size limit")
        if current and tar_bytes(current + [page]) > limit:
            batches.append(current)
            current = []
        current.append(page)
    if current:
        batches.append(current)
    output = args.workspace / "api-page-bundles-v1"
    output.mkdir(parents=True, exist_ok=True)
    records, originals, membership = {}, {}, {}
    for number, pages in enumerate(batches, 1):
        name = f"fcc-{release['id']}-api-pages-{number:04d}.tar"
        target, receipt_path = output / name, output / (name + ".receipt.json")
        identity = hashlib.sha256(json.dumps(dict(version=VERSION, dataset_id=release["id"],
            metadata_identity=manifest["metadata_identity"], pages=pages), sort_keys=True).encode()).hexdigest()
        receipt = common.read(receipt_path) if receipt_path.exists() else None
        if receipt and receipt.get("input_identity") != identity:
            raise ValueError("Existing FCC page bundle belongs to a changed acquisition; preserve it")
        temporary = target.with_name(name + ".incoming")
        if receipt and receipt.get("status") == "prepared" and not target.exists() and temporary.exists():
            if temporary.is_symlink() or common.stat_identity(temporary) != receipt.get("stat"):
                raise ValueError("Prepared FCC page bundle changed before its final rename")
            temporary.replace(target)
        if target.exists():
            current_stat = common.stat_identity(target)
            if receipt and receipt.get("status") == "prepared" and current_stat[:4] == receipt.get("stat", [])[:4]:
                receipt.update(status="complete", stat=current_stat)
                common.save(receipt_path, receipt)
            if not receipt or target.is_symlink() or current_stat != receipt.get("stat"):
                raise ValueError("Existing FCC page bundle lacks an unchanged completion receipt")
        else:
            temporary.unlink(missing_ok=True)
            if shutil.disk_usage(output).free < native.MIN_FREE + tar_bytes(pages):
                raise RuntimeError("FCC page bundle cannot preserve the free-space reserve; completed pages retained")
            with temporary.open("xb") as stream:
                writer = DigestingWriter(stream)
                with tarfile.open(fileobj=writer, mode="w|", format=tarfile.USTAR_FORMAT) as archive:
                    for page in pages:
                        path = common.checked_path(directory, page["file"])
                        if path.is_symlink() or not path.is_file() or path.stat().st_size != page["bytes"]:
                            raise ValueError("Saved FCC API page differs from its completed receipt")
                        info = tarfile.TarInfo(page["file"])
                        info.size, info.mode, info.mtime = page["bytes"], 0o600, 0
                        with path.open("rb") as source:
                            archive.addfile(info, source)
                stream.flush()
                os.fsync(stream.fileno())
            if writer.bytes > limit or writer.bytes != tar_bytes(pages):
                raise ValueError("FCC tar bundle exceeds its expected bounded size")
            if receipt and (receipt.get("sha256") != writer.digest.hexdigest() or receipt.get("file_bytes") != writer.bytes):
                raise ValueError("Rebuilt FCC page bundle differs from its saved receipt")
            receipt = dict(version=VERSION, status="prepared", dataset_id=release["id"], input_identity=identity,
                           file_name=name, file_bytes=writer.bytes, sha256=writer.digest.hexdigest(),
                           stat=common.stat_identity(temporary), source_address=manifest["source_address"])
            common.save(receipt_path, receipt)
            temporary.replace(target)
            receipt.update(status="complete", stat=common.stat_identity(target))
            common.save(receipt_path, receipt)
        records[name] = {key: receipt[key] for key in ("file_name", "file_bytes", "sha256", "source_address")}
        originals[name] = target
        membership[name] = pages
    return records, originals, membership


def package_pages(args, release, inventory_path, directory, manifest):
    records, originals, membership = bundle_pages(args, release, directory, manifest)
    tag = f"{args.snapshot}-fcc-{release['id']}-api-pages"
    publication = common.publish_originals(args, records, originals, tag,
        "Federal Communications Commission historical Form 477. Unchanged gzip JSON API response pages in tar bundles; "
        "these are not native whole CSV exports. No federal endorsement is implied.")
    if set(publication["assets"]) != set(records):
        raise ValueError("FCC API publication differs from the completed bundle inventory")
    package = common.new_package(args.snapshot, "row_50")
    inventory = common.read(inventory_path)
    descriptor = dict(manifest, version=VERSION, snapshot=args.snapshot, source_row=50,
        release=release["title"], source_observation_date=release["observation_date"],
        canonical_bulk_source_address=release["bulk_csv"], representation=REPRESENTATION,
        native_geography="Provider/technology claims at 2010 Census blocks",
        native_time_step="semiannual reference date", coverage_start=release["observation_date"],
        coverage_end=release["observation_date"], terms_file=inventory["terms"],
        collector=dict(path="adapters/fcc_paged_pipeline.py", version=VERSION), bundles=[], pages=[])
    descriptor["notes"] = ("Every returned API page is retained without rewriting its JSON values or missing markers. "
        "The API representation may differ from the bulk CSV representation. No county broadband metric, "
        "population weighting, or Broadband Data Collection substitution is inferred.")
    for name, record in records.items():
        asset = publication["assets"][name]
        entry = dict(release_asset_id=asset["id"], asset_url=asset["browser_download_url"],
                     file_bytes=record["file_bytes"], sha256=record["sha256"], source_address=manifest["source_address"],
                     dataset_id=release["id"], representation=REPRESENTATION)
        package["external_originals"][name] = entry
        common.add_public_asset(package, name, asset)
        common.track_external_reclaim(package, name, originals[name], entry)
        descriptor["bundles"].append(dict(file_name=name, **entry, pages=[page["file"] for page in membership[name]]))
        descriptor["pages"].extend(dict(page, bundle=name) for page in membership[name])
        sidecar = args.workspace / "api-page-sidecars-v1" / (name + ".sidecar.json")
        common.save(sidecar, dict(version=VERSION, snapshot=args.snapshot, source_row=50,
            source_name="Federal Communications Commission", source_observation_date=release["observation_date"],
            file_name=name, fields=manifest["fields"], metadata_identity=manifest["metadata_identity"],
            pages=membership[name], **entry))
        common.add_file(package, sidecar, f"api-pages/{release['id']}/{sidecar.name}")
    descriptor_path = args.workspace / "api-page-sidecars-v1" / (release["id"] + ".json")
    common.save(descriptor_path, descriptor)
    relative = f"api-pages/{release['id']}.json"
    common.add_file(package, descriptor_path, relative)
    for page in manifest["pages"]:
        path = common.checked_path(directory, page["file"])
        if not path.is_file() or path.is_symlink() or path.stat().st_size != page["bytes"]:
            raise ValueError("Saved FCC API page changed before its package was completed")
        package.setdefault("reclaim_candidates", []).append(dict(path=str(path), bytes=page["bytes"],
            sha256=page["sha256"], stat=common.stat_identity(path), derived_outputs={relative: package["files"][relative]["sha256"]}))
    common.finish(args.workspace, package)


@contextmanager
def worker_lock(work_root, snapshot=SNAPSHOT, dataset_id=None, partition_id=None):
    """Allow independent partitions, excluding maintenance and edition finalization."""
    if dataset_id is not None:
        source_address(dataset_id)
    if partition_id is not None and (dataset_id is None or not isinstance(partition_id, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", partition_id)):
        raise ValueError("FCC partition identity is invalid")
    path = Path(work_root) / "source-workflows" / snapshot / "fcc-api-pages.lock"
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "a+b") as lock:
        try:
            # Reuse the old lock as a shared maintenance gate. An old worker's
            # exclusive lock still excludes this version during an upgrade.
            mode = fcntl.LOCK_EX if dataset_id is None else fcntl.LOCK_SH
            fcntl.flock(lock, mode | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("An FCC worker is active or preparation is in progress; wait before preparing or starting this workflow") from None
        if dataset_id is None:
            yield
        else:
            dataset_path = path.with_name(f"fcc-api-pages-{dataset_id}.lock")
            descriptor = os.open(dataset_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
            with os.fdopen(descriptor, "a+b") as dataset_lock:
                try:
                    mode = fcntl.LOCK_SH if partition_id is not None else fcntl.LOCK_EX
                    fcntl.flock(dataset_lock, mode | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise RuntimeError(f"An FCC worker for {dataset_id} is already active; its saved pages are in use") from None
                if partition_id is None:
                    yield
                else:
                    partition_path = path.with_name(f"fcc-api-pages-{dataset_id}-{partition_id}.lock")
                    descriptor = os.open(partition_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
                    with os.fdopen(descriptor, "a+b") as partition_lock:
                        try:
                            fcntl.flock(partition_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        except BlockingIOError:
                            raise RuntimeError(f"FCC partition {dataset_id}/{partition_id} is already active") from None
                        yield


def selected_release(args, *, validate_missing_selection=True):
    """Read the exact approved source; check catalog selection at edition gates."""
    inventory_path = args.repo / "collection_records/fcc-form477/2017-06/inventory.json"
    inventory = common.read(inventory_path)
    matches = [release for release in inventory["releases"] if release["id"] == args.item]
    if len(matches) != 1:
        raise ValueError("FCC task source identity is missing or ambiguous in the approved inventory")
    release = matches[0]
    if not "2017-01-01" <= release["observation_date"] <= "2025-12-31":
        raise ValueError("FCC task is not a selected historical edition")
    expected = f"https://opendata.fcc.gov/api/v3/views/{release['id']}/export.csv?accessType=DOWNLOAD"
    if release["bulk_csv"] != expected:
        raise ValueError("FCC inventory route is not the reviewed historical Form 477 export")
    if validate_missing_selection and saved_completion(args, release) != "registered":
        selected, _, _ = native.fcc_inventory(args.repo, args.snapshot)
        if not any(item["id"] == args.item for item in selected):
            raise ValueError("FCC task is not a currently missing selected historical edition")
    return release, inventory_path


def saved_completion(args, release):
    """Recognize registered and staged completion without reopening source data."""
    row_manifest_path = args.repo / "snapshots" / args.snapshot / "row_50/manifest.json"
    row_manifest = common.read(row_manifest_path) if row_manifest_path.exists() else {}
    if (any(entry.get("source_address") == release["bulk_csv"] for entry in row_manifest.get("external_originals", {}).values())
            or registered_api_complete(args.repo, args.snapshot, release, row_manifest)):
        return "registered"
    prepared = args.workspace / "package/package.json"
    if prepared.exists() and (args.workspace / "complete.json").exists():
        package = common.read(prepared)
        entries = package.get("external_originals", {})
        if (package.get("snapshot") != args.snapshot or package.get("row") != "row_50" or not entries
                or not all(entry.get("source_address") in {release["bulk_csv"], source_address(release["id"])}
                           for entry in entries.values())):
            raise ValueError("Prepared FCC package belongs to a different source")
        return "prepared"
    return None


def reuse_completion(args, release):
    completion = saved_completion(args, release)
    if completion == "registered":
        if not (args.workspace / "package/package.json").exists() or not (args.workspace / "complete.json").exists():
            common.finish(args.workspace, common.new_package(args.snapshot, "row_50"))
        print("FCC source is already registered; no acquisition or publication is needed", flush=True)
    elif completion == "prepared":
        print("Completed FCC source package retained; publication and registration can resume", flush=True)
    return completion


def seed(args):
    """Freeze existing pages and prepare independently schedulable remainder jobs."""
    with worker_lock(args.work_root, args.snapshot, args.item):
        release, _ = selected_release(args)
        completion = saved_completion(args, release)
        if completion or completed_bulk_original(args, release):
            plan = dict(dataset_id=release["id"], status=completion or "completed_bulk", partitions=[])
        else:
            plan = seed_partition_plan(args, release)
        common.save(args.workspace / "api-pages-v1/partition-seed.json", dict(status="complete",
            dataset_id=release["id"], partition_count=len(plan.get("partitions", [])),
            plan_status=plan.get("status"), plan_sha256=plan.get("plan_sha256")))
        print(json.dumps(dict(dataset_id=release["id"], status=plan.get("status"),
            partitions=len(plan.get("partitions", [])), preserved_rows=plan.get("prefix_rows", 0),
            expected_rows=plan.get("expected_rows"))), flush=True)
        return plan


def partition(args):
    """Run a bounded slice using its immutable plan, without rescanning releases."""
    partition_id = args.partition
    page_budget = getattr(args, "page_budget", 5)
    if type(page_budget) is not int or not 1 <= page_budget <= 100:
        raise ValueError("FCC partition page budget must be between 1 and 100")
    with worker_lock(args.work_root, args.snapshot, args.item, partition_id):
        # Seed already established the selected edition. Its immutable plan
        # binds every partition to that source and metadata identity. The DAG
        # delays edition publication and cleanup until all partitions finish.
        release, _ = selected_release(args, validate_missing_selection=False)
        return download_partition(args, release, partition_id, page_budget=page_budget)


def batch(args):
    """Run a fixed group in one process, retaining the existing partition locks."""
    from fcc_batch_download import download_batch
    with worker_lock(args.work_root, args.snapshot, args.item, args.batch):
        release, _ = selected_release(args, validate_missing_selection=False)
        return download_batch(args, release, args.batch, page_budget=args.page_budget,
            partition_lock=lambda identifier: worker_lock(args.work_root, args.snapshot, args.item, identifier))


def finalize(args):
    """Publish an edition only after every remainder partition has completed."""
    with worker_lock(args.work_root, args.snapshot, args.item):
        release, inventory_path = selected_release(args)
        if reuse_completion(args, release):
            return
        completed = completed_bulk_original(args, release)
        if completed:
            package_bulk_original(args, release, inventory_path, *completed)
            return
        directory, manifest = finalize_partition_manifest(args, release)
        package_pages(args, release, inventory_path, directory, manifest)


def run(args):
    """Keep the edition command compatible with saved and partitioned acquisitions."""
    with worker_lock(args.work_root, args.snapshot, args.item):
        release, inventory_path = selected_release(args)
        if reuse_completion(args, release):
            return
        completed = completed_bulk_original(args, release)
        if completed:
            package_bulk_original(args, release, inventory_path, *completed)
            return
        if (args.workspace / "api-pages-v1/partition-plan.json").exists():
            directory, manifest = finalize_partition_manifest(args, release)
        else:
            directory, manifest = download_pages(args, release)
        package_pages(args, release, inventory_path, directory, manifest)


def runtime_state_directory(repository):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from substancenet_execution_state import canonical_repository_identity, state_path
    origin = subprocess.check_output(["git", "-C", str(repository), "remote", "get-url", "origin"],
                                     text=True, timeout=15).strip()
    return state_path(canonical_repository_identity(origin))


@contextmanager
def preparation_lock(repository):
    directory = runtime_state_directory(repository)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = os.open(directory / "supervisor.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "a+b") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("The agent is running. Stop it and wait for its shell prompt before preparing FCC") from None
        yield directory


def known_http2_override(identifier, changes, args, approved_ids):
    match = re.fullmatch(r"collection-first-2025-12--fcc-([a-z0-9]{4}-[a-z0-9]{4})-prepare", identifier)
    if not match or match[1] not in approved_ids or not isinstance(changes, dict):
        return False
    revision = changes.get("revision", "")
    if not isinstance(revision, str) or not re.fullmatch(r"2026-12-fcc-http2-1(?:\+release-api-[0-9]+)?", revision):
        return False
    if set(changes) - {"argv", "revision", "timeout_seconds"} or changes.get("timeout_seconds", 14400) != 14400:
        return False
    workspace = args.work_root / "source-workflows" / args.snapshot / ("fcc-" + match[1])
    expected = ["{python}", str(args.repo / "collectors/fcc_http2_prepare.py"),
                str(args.runtime / "adapters/cms_fcc_pipeline.py"), "fcc", "--repo", str(args.repo),
                "--snapshot", args.snapshot, "--workspace", str(workspace), "--work-root", str(args.work_root),
                "--item", match[1]]
    return changes.get("argv") == expected


def prepare_locked_overrides(args, publisher):
    """Remove only the exact obsolete HTTP/2 wrappers, in one local scoped commit."""
    path = args.repo / OVERRIDES_PATH
    journal = args.work_root / "fcc-api-preparation" / "overrides.json"
    revision = publisher.git("rev-parse", "HEAD")
    code, committed, _ = publisher.git("show", f"{revision}:{OVERRIDES_PATH}", check=False, binary=True)
    if code:
        if path.exists():
            raise RuntimeError("FCC task overrides are uncommitted; they were preserved")
        return dict(changed=False, commit=revision, removed=[])
    if not path.is_file() or path.is_symlink():
        raise RuntimeError("FCC task overrides are missing or redirected; they were preserved")
    working = path.read_bytes()
    if working != committed:
        prior = common.read(journal) if journal.exists() else {}
        if (prior.get("version") != VERSION or hashlib.sha256(working).hexdigest() != prior.get("after_sha256")
                or hashlib.sha256(committed).hexdigest() != prior.get("before_sha256")):
            raise RuntimeError("FCC task overrides have unrelated uncommitted changes; they were preserved")
        publisher.commit_paths([OVERRIDES_PATH], "finish FCC API-page preparation")
        revision = publisher.git("rev-parse", "HEAD")
    if publisher.git("diff", "--cached", "--name-only"):
        raise RuntimeError("The Git index contains staged work; no FCC task override mutation was made")
    document = json.loads(path.read_bytes())
    if document.get("version") != 1 or not isinstance(document.get("tasks"), dict):
        raise ValueError("FCC preparation requires version 1 task overrides")
    inventory_path = args.repo / "collection_records/fcc-form477/2017-06/inventory.json"
    inventory = common.read(inventory_path)
    approved_ids = {release["id"] for release in inventory["releases"]
                    if "2017-01-01" <= release["observation_date"] <= "2025-12-31"}
    removed = [identifier for identifier, changes in document["tasks"].items()
               if known_http2_override(identifier, changes, args, approved_ids)]
    if not removed:
        return dict(changed=False, commit=revision, removed=[])
    proposed = dict(document, tasks={identifier: changes for identifier, changes in document["tasks"].items()
                                    if identifier not in removed})
    before = path.read_bytes()
    after = (json.dumps(proposed, indent=2, sort_keys=True) + "\n").encode()
    common.save(journal, dict(version=VERSION, before_sha256=hashlib.sha256(before).hexdigest(),
                             after_sha256=hashlib.sha256(after).hexdigest(), removed=removed))
    common.save(path, proposed)
    commit = publisher.commit_paths([OVERRIDES_PATH], "use resumable FCC API pages after full-transfer failures")
    result = dict(changed=True, commit=commit, removed=removed)
    common.save(journal.parent / "complete.json", result)
    return result


def prepare(args):
    with preparation_lock(args.repo) as state_directory, worker_lock(args.work_root, args.snapshot):
        sys.path.insert(0, str(args.runtime))
        from substancenet_execution_publication import GitPublication
        publisher = GitPublication(args.repo, state_directory, lambda *a, **k: None,
                                   deadline=time.monotonic() + 300, enabled=False)
        if publisher.git("branch", "--show-current") != "main":
            raise RuntimeError("Prepare FCC from the main checkout")
        result = prepare_locked_overrides(args, publisher)
        print(json.dumps(result, indent=2), flush=True)
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("run", "prepare", "seed", "partition", "batch", "finalize"):
        command = actions.add_parser(action)
        command.add_argument("--repo", type=Path, required=True)
        command.add_argument("--snapshot", default=SNAPSHOT)
        if action != "prepare":
            command.add_argument("--work-root", type=Path, required=True)
            command.add_argument("--workspace", type=Path, required=True)
            command.add_argument("--item", required=True)
            if action == "partition":
                command.add_argument("--partition", required=True)
                command.add_argument("--page-budget", type=int, default=5)
            elif action == "batch":
                command.add_argument("--batch", required=True)
                command.add_argument("--page-budget", type=int, default=100)
        else:
            command.add_argument("--runtime", type=Path, required=True)
            storage = command.add_mutually_exclusive_group(required=True)
            storage.add_argument("--work-root", type=Path)
            storage.add_argument("--production-root", type=Path)
    args = parser.parse_args(argv)
    args.repo = args.repo.resolve()
    if args.action == "prepare" and args.production_root is not None:
        storage = args.production_root.resolve()
        if not storage.is_dir():
            raise ValueError("FCC preparation requires the existing production volume directory")
        args.work_root = storage / "execution" / runtime_state_directory(args.repo).name
    args.work_root = args.work_root.resolve()
    if args.snapshot != SNAPSHOT or args.work_root.is_relative_to(args.repo):
        raise ValueError("FCC preparation requires the approved snapshot and a private volume work root")
    os.umask(0o077)
    if args.action == "prepare":
        args.runtime = args.runtime.resolve()
        if not args.runtime.is_dir() or args.runtime.is_relative_to(args.repo):
            raise ValueError("FCC preparation requires the separately installed runtime directory")
        prepare(args)
    else:
        args.workspace = args.workspace.resolve()
        if args.workspace.is_relative_to(args.repo) or not args.workspace.is_relative_to(args.work_root):
            raise ValueError("FCC collection workspace must be inside the private work root")
        args.workspace.mkdir(parents=True, exist_ok=True)
        if args.action == "partition":
            return 0 if partition(args) else 75
        if args.action == "batch":
            return 0 if batch(args) else 75
        {"run": run, "seed": seed, "finalize": finalize}[args.action](args)


if __name__ == "__main__":
    raise SystemExit(main())
