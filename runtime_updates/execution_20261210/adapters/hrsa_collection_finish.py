#!/usr/bin/env python3
"""Prepare the finite HRSA recovery pass for ordinary snapshot registration.

No network requests or new historical observations are produced. The caller
registers the returned candidate with source_pipeline.integrate under its Git
lock, then publishes the explicit paths and applies the disposition.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

try:
    from . import source_pipeline as common
except ImportError:
    import source_pipeline as common


ROW = "row_27"
RECORD = Path("collection_records/hrsa-shortage-areas/archive-recovery")
EVIDENCE = Path("historical-evidence")
LISTING_ADDRESS = "https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn"
ORIGINAL_NAMES = {
    "primary-care": "D_BCD_HPSA_H1_FederalRegister.xlsx",
    "mental-health": "F_BCD_HPSA_H7_FederalRegister.xlsx",
}


def existing_coverage(row, manifest):
    """Read existing successful registrations without re-auditing their bytes."""
    issues = common.read(row / "issues.json")
    products = {}
    dates = set()
    for product, filename in ORIGINAL_NAMES.items():
        sidecar = common.read(row / (filename + ".sidecar.json"))
        for name in (filename, filename + ".sidecar.json", product + ".csv"):
            if name not in manifest["files"] or not (row / name).is_file():
                raise ValueError(f"Missing registered dated HRSA input: {name}")
        if (sidecar["sha256"] != manifest["files"][filename]
                or sidecar["file_bytes"] != (row / filename).stat().st_size
                or sidecar["coverage_start"] != sidecar["coverage_end"]
                or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", sidecar["coverage_start"])):
            raise ValueError(f"Inconsistent existing HRSA registration: {filename}")
        profile = issues["products"][product]
        if profile["source_file"] != filename or profile["sha256"] != sidecar["sha256"]:
            raise ValueError(f"HRSA product receipt differs: {product}")
        dates.add(sidecar["coverage_start"])
        products[product] = dict(original=filename, table=product + ".csv",
                                 records=profile["records"], observation_as_of=sidecar["coverage_start"])
    if len(dates) != 1:
        raise ValueError("Existing HRSA products have different observation dates")
    for name in ("NOTICE.md", "ODbL-1.0.txt", "2024-25624.htm", "notice-coverage.json"):
        if name not in manifest["files"] or not (row / name).is_file():
            raise ValueError(f"Missing registered HRSA date or terms evidence: {name}")
    return dates.pop(), products


def run(args):
    """Return a prepared disposition and explicit paths; do not publish or close."""
    repo, workspace = Path(args.repo).resolve(), Path(args.workspace).resolve()
    row_relative = Path("snapshots") / args.snapshot / ROW
    row = common.checked_path(repo, row_relative)
    records = repo / RECORD
    manifest = common.read(row / "manifest.json")
    verified_date, products = existing_coverage(row, manifest)
    report = common.read(records / "final-pass/report.json")
    candidates = common.read(records / "replay-candidates.json")
    if report.get("row") != 27 or report.get("existing_verified_as_of") != verified_date:
        raise ValueError("HRSA final-pass report does not match the dated snapshot")
    targets = {}
    for candidate in candidates:
        stamp = candidate["timestamp"]
        if (not re.fullmatch(r"\d{14}", stamp) or stamp in targets
                or not candidate["original"].startswith("https://data.hrsa.gov/DataDownload/FRN/")):
            raise ValueError("Invalid or repeated HRSA archive target")
        targets[stamp] = candidate
    if len(targets) != 11:
        raise ValueError("HRSA finite recovery inventory changed; review before closing")

    package = common.new_package(args.snapshot, ROW)
    package["validation"] = (
        "Saved HRSA retrieval and date-review receipts; ordinary file framing, "
        "size and SHA-256 for newly registered originals; existing dated registrations reused"
    )
    recovered = {}
    listing_documents = []

    def add_original(source, receipt, target, byte_count, checksum, receipt_source, documentation=False):
        stamp = target["timestamp"]
        source = Path(source)
        filename = source.name
        if not documentation and filename != Path(urlsplit(target["original"]).path).name:
            raise ValueError("HRSA saved original name differs from its publisher address")
        destination = (EVIDENCE / stamp / filename).as_posix()
        if source.stat().st_size != byte_count:
            raise ValueError(f"HRSA original size differs from its receipt: {source}")
        registered = manifest["files"].get(destination)
        if registered is not None:
            if (registered != checksum or not (row / destination).is_file()
                    or (row / destination).stat().st_size != byte_count):
                raise ValueError(f"Previously registered HRSA evidence differs: {destination}")
        elif common.digest(source) != checksum:
            raise ValueError(f"HRSA original differs from its receipt: {source}")
        with source.open("rb") as stream:
            signature = stream.read(8)
        if ((source.suffix.lower() == ".pdf" and not signature.startswith(b"%PDF-"))
                or (source.suffix.lower() == ".xlsx" and not signature.startswith(b"PK\x03\x04"))):
            raise ValueError(f"Unexpected HRSA original format: {filename}")
        common.add_file(package, source, destination, checksum)
        sidecar = dict(
            source_row=27, source_name="HRSA shortage area designations",
            source_address=target["original"], retrieval_route="Internet Archive Wayback Machine",
            archive_capture_timestamp=stamp, archive_replay_url=target["replay_url"],
            retrieved_utc=receipt["retrieved_utc"], file_name=filename, file_bytes=byte_count,
            sha256=checksum, observation_as_of=None, coverage_start=None, coverage_end=None,
            evidence_class=("publisher_listing_documentation" if documentation else "undated_publisher_original"),
            eligible_for_dated_analysis=False,
            date_basis=("Listing states an existing observation date; archive capture is not an observation date"
                        if documentation else "No verified observation date binds this exact original"),
            native_geography="Native county/equivalent labels and facility, population group or geographic area designations",
            geography_limitation="County labels do not imply whole-county designation; no FIPS or designation IDs inferred",
            publisher_license_authority="Q-016", archive_access_authority="Q-043",
            terms_file=(row_relative / "ODbL-1.0.txt").as_posix(),
            attribution_file=(row_relative / "NOTICE.md").as_posix(),
            source_receipt=receipt_source, retrieval_receipt=receipt, snapshot=args.snapshot,
        )
        if documentation:
            sidecar["documented_listing_as_of"] = verified_date
        sidecar_relative = destination + ".sidecar.json"
        sidecar_path = workspace / "prepared" / sidecar_relative
        common.save(sidecar_path, sidecar)
        common.add_file(package, sidecar_path, sidecar_relative)
        entry = dict(file=destination, sha256=checksum, bytes=byte_count,
                     archive_capture_timestamp=stamp, observation_as_of=None,
                     eligible_for_dated_analysis=False)
        if documentation:
            entry["documented_listing_as_of"] = verified_date
            listing_documents.append(entry)
        else:
            if stamp in recovered or target["original"] != targets.get(stamp, {}).get("original"):
                raise ValueError("Unexpected or duplicate HRSA recovered original")
            recovered[stamp] = entry

    for review, period in (("march-review", "march-2024"), ("september-review", "september-2024")):
        for product in ORIGINAL_NAMES:
            directory = records / review / period / product
            receipt = common.read(directory / "receipt.json")
            target = receipt["index_entry"]
            if (receipt.get("http_status") != 200 or not receipt.get("verified_publisher_pdf")
                    or receipt.get("verified_observation_as_of") is not None
                    or receipt.get("final_url") != target["replay_url"]):
                raise ValueError(f"HRSA saved replay needs review: {directory}")
            source = common.checked_path(directory, receipt["local_response_file"])
            add_original(source, receipt, target, receipt["file_bytes"], receipt["sha256"],
                         (directory / "receipt.json").relative_to(repo).as_posix())
    if set(report.get("reused_capture_timestamps", [])) != set(recovered):
        raise ValueError("HRSA reused-capture inventory is incomplete")

    for receipt in report["results"]:
        target = receipt["target"]
        stamp = target["timestamp"]
        documentation = target["original"] == LISTING_ADDRESS
        if (not re.fullmatch(r"\d{14}", stamp) or receipt.get("status") != 200
                or receipt.get("observation_as_of") is not None or receipt.get("error")):
            raise ValueError("HRSA final-pass target has unresolved retrieval or date evidence")
        source = common.checked_path(records / "final-pass" / stamp, receipt["file"])
        if documentation:
            if stamp != "20250824063641" or listing_documents:
                raise ValueError("HRSA listing-page recovery scope changed")
            text = source.read_text(errors="replace")
            if verified_date != "2024-10-15" or not re.search(r"as\s+of\s+October\s+15,?\s+2024", text, re.I):
                raise ValueError("Saved HRSA listing does not corroborate the existing observation date")
        elif receipt.get("explicit_date_text"):
            raise ValueError("Recovered HRSA data contains date evidence requiring review")
        add_original(source, receipt, target, receipt["bytes"], receipt["sha256"],
                     (RECORD / "final-pass/report.json").as_posix(), documentation)
    if set(recovered) != set(targets) or len(listing_documents) != 1:
        raise ValueError("HRSA finite recovery pass is incomplete")

    report_files = {
        "final-pass/report.json": "final-pass.json",
        "replay-candidates.json": "replay-candidates.json",
        "march-review/march-2024-audit.json": "march-2024-audit.json",
        "march-review/march-2024-structural-check.json": "march-2024-structural-check.json",
        "march-review/README.md": "march-2024-review.md",
        "september-review/september-2024-audit.json": "september-2024-audit.json",
        "september-review/README.md": "september-2024-review.md",
    }
    for original, destination in report_files.items():
        common.add_file(package, records / original, (EVIDENCE / "reports" / destination).as_posix())
    disposition = dict(
        version=1, row=27, source="HRSA shortage area designations", snapshot=args.snapshot,
        status="Complete with limitations", observation_as_of=verified_date,
        reason=(f"All 11 recovered archive targets are integrated as undated evidence. The usable primary-care and mental-health observations remain dated {verified_date}; no additional historical or 2025 observation date was established. Archive dates are not observation dates."),
        verified_products=products, new_verified_observation_dates=[],
        historical_targets=len(targets), historical_targets_resolved=len(recovered),
        undated_publisher_originals=[recovered[key] for key in sorted(recovered)],
        listing_documentation=listing_documents, remaining_targets=[],
        historical_disposition="Finite recovery completed; undated originals retained as evidence",
        excluded_use="The 11 undated originals are excluded from dated longitudinal observations",
        limitations=[
            "Historical captures do not establish additional dated observations; no 2025 designation listing is verified.",
            "Archive capture and PDF creation/modification timestamps are not observation dates.",
            "County labels do not imply whole-county designation; no geographic identifiers, row status or zeros are inferred.",
        ],
        closeout_basis="All 11 finite archive targets and the final listing page are saved and registered as evidence; existing dated tables are retained",
        required_registration=(row_relative / "collection-disposition.json").as_posix(),
    )
    disposition_path = workspace / "prepared/collection-disposition.json"
    common.save(disposition_path, disposition)
    common.add_file(package, disposition_path, "collection-disposition.json")
    readme = workspace / "prepared" / EVIDENCE / "README.md"
    readme.parent.mkdir(parents=True, exist_ok=True)
    readme.write_text(
        "# HRSA historical recovery evidence\n\n"
        f"Dated coverage remains {verified_date}. The registered primary-care and mental-health "
        "workbooks and CSV tables remain the usable dated observations.\n\n"
        "This directory preserves nine publisher PDFs, two publisher XLSX workbooks, and one "
        "listing HTML document in their original formats, with retrieval receipts and date classifications. "
        "The 14-digit directories identify Wayback captures, not observation dates. Open the PDF or XLSX "
        "originals directly to inspect their native content. No derived historical designation records "
        "were created from undated originals.\n\n"
        "The listing page repeats October 15, 2024; it does not establish a 2025 observation. "
        "The finite recovery inventory is exhausted. These undated files are excluded from dated "
        "longitudinal analysis and retained as source evidence. County labels do not imply whole-county "
        "designation. The existing HRSA NOTICE.md and ODbL-1.0.txt apply. Internet Archive is the retrieval "
        "route; HRSA is the publisher. Reports preserve the prior acquisition and date-review findings.\n"
    )
    common.add_file(package, readme, (EVIDENCE / "README.md").as_posix())
    common.finish(workspace, package)
    publication_paths = [(row_relative / name).as_posix() for name in sorted(package["files"])]
    publication_paths += [(row_relative / "manifest.json").as_posix(),
                          (Path("snapshots") / args.snapshot / "manifest.json").as_posix()]
    return dict(row=27, status=disposition["status"], registration_required=True,
                candidate=str(workspace / "package"), disposition=disposition,
                publication_paths=publication_paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--snapshot", default="first-2025-12")
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--work-root", type=Path)
    print(json.dumps(run(parser.parse_args()), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
