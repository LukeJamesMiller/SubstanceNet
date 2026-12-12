#!/usr/bin/env python3
"""Reconcile completed LEHD collection against its registered usable outputs.

The current snapshot already contains 2017--2024 originals and county flows.
This bounded finish step reads receipts and Parquet headers, plus two publisher
directory pages. It does not download originals or rescan their observations.
Missing registered inputs or derived outputs remain explicit failures.
"""
from __future__ import annotations

import argparse
from collections import Counter
import http.client
from html.parser import HTMLParser
import importlib
import json
from pathlib import Path
import re
import shutil
import time
from urllib.parse import urljoin
from urllib.request import Request, urlopen

try:
    from . import source_pipeline as common
except ImportError:
    import source_pipeline as common


ROOT_ADDRESS = "https://lehd.ces.census.gov/data/lodes/LODES8/"
ANNOUNCEMENT = "https://www.census.gov/programs-surveys/ces/news-and-updates/updates/11052026.html"
YEARS = tuple(str(year) for year in range(2017, 2025))
WORKPLACES = tuple("al ar az ca co ct dc de fl ga hi ia id il in ks ky la ma md me mi mn mo ms mt nc nd ne nh nj nm nv ny oh ok or pa ri sc sd tn tx ut va vt wa wi wv wy".split())
EVIDENCE_DIRECTORY = "collection-completion"
USER_AGENT = "SubstanceNet-collector (research dataset; University of Missouri-Kansas City)"
METADATA_LIMIT = 4_000_000


class MetadataUnavailable(RuntimeError):
    """Current metadata confirmation failed; prior collected data is retained."""


def report(progress, message):
    if progress:
        progress(message)
    else:
        print(message, flush=True)


def check_cancelled(args):
    if getattr(args, "cancelled", lambda: False)():
        raise InterruptedError("LEHD finish stopped; existing collection and receipts retained")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.addresses = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.addresses.extend(value for key, value in attrs if key == "href" and value)


def metadata(address, target, args, progress):
    """Save a bounded publisher page once, retaining failed attempt receipts."""
    receipt_path = target.with_suffix(target.suffix + ".receipt.json")
    receipt = common.read(receipt_path) if receipt_path.exists() else {}
    if (receipt.get("complete") and receipt.get("source_address") == address
            and target.is_file() and target.stat().st_size == receipt.get("file_bytes")):
        return receipt
    attempts = receipt.get("attempts", [])
    target.parent.mkdir(parents=True, exist_ok=True)
    if len(attempts) >= 3:
        raise MetadataUnavailable(f"Current LEHD metadata has three saved failed attempts: {address}")
    for attempt in range(len(attempts), 3):
        check_cancelled(args)
        if shutil.disk_usage(args.workspace).free < int(args.reserve_gb * 1e9) + 20_000_000:
            raise OSError("Insufficient free space above the collection disk reserve")
        started = common.datetime.now(common.timezone.utc).isoformat()
        try:
            report(progress, f"LEHD availability: {target.name}; attempt {attempt + 1}/3")
            request = Request(address, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
            with urlopen(request, timeout=45) as response:
                if response.status != 200 or not response.geturl().startswith(ROOT_ADDRESS):
                    raise ValueError("Unexpected current LODES metadata response")
                body = response.read(METADATA_LIMIT + 1)
            if not body or len(body) > METADATA_LIMIT:
                raise ValueError("Current LODES metadata is empty or exceeds its small-body bound")
            check_cancelled(args)
        except InterruptedError:
            raise
        except (OSError, ValueError, http.client.HTTPException) as error:
            attempts.append(dict(started_utc=started, status="failed", error=type(error).__name__,
                                 http_status=getattr(error, "code", None), reason=str(error)[:500]))
            common.save(receipt_path, dict(source_address=address, complete=False, attempts=attempts))
            if attempt == 2:
                raise MetadataUnavailable(f"Current LEHD metadata unavailable after three attempts: {address}") from error
            time.sleep(2 * (attempt + 1))
            continue
        # Local storage failures remain execution errors, not source-access findings.
        temporary = target.with_suffix(target.suffix + ".part")
        temporary.write_bytes(body)
        temporary.replace(target)
        receipt = dict(source_address=address, retrieved_utc=started, complete=True,
                       method="GET", http_status=200,
                       file_bytes=len(body), sha256=common.hashlib.sha256(body).hexdigest(),
                       attempts=attempts)
        common.save(receipt_path, receipt)
        return receipt


def registered_scope(row, manifest, args):
    """Match prior receipts and headers; no original byte or observation scan."""
    import pyarrow as arrow
    import pyarrow.parquet as parquet

    originals = manifest.get("external_originals", {})
    selected = {}
    failures = []
    for name, receipt in originals.items():
        match = common.LEHD_NAME.fullmatch(name)
        if match and match.group(4) in YEARS:
            selected[name] = receipt
    expected = {
        f"{state}_od_{part}_{job}_{year}.csv.gz"
        for year in YEARS for state in WORKPLACES if not (state == "mi" and year >= "2022")
        for part in ("main", "aux") for job in common.JOB_TYPES
    }
    missing = sorted(expected - set(selected))
    if missing:
        failures.append(dict(reason="Known collected original registrations are missing", count=len(missing), files=missing))
    for name, receipt in selected.items():
        state = common.LEHD_NAME.fullmatch(name).group(1)
        if (receipt.get("source_address") != f"{ROOT_ADDRESS}{state}/od/{name}"
                or not receipt.get("asset_url", "").startswith("https://github.com/LukeJamesMiller/SubstanceNet/releases/download/")
                or not receipt.get("release_asset_id") or not receipt.get("file_bytes", 0) > 0
                or not re.fullmatch(r"[0-9a-f]{64}", str(receipt.get("sha256", "")))):
            failures.append(dict(reason="Registered original lacks complete publication provenance", file=name))
    schema = arrow.schema([
        ("workplace_county", arrow.string()), ("residence_county", arrow.string()),
        ("year", arrow.int16()), ("job_type", arrow.string()),
        *[(field, arrow.int64()) for field in common.COUNT_FIELDS],
    ])
    outputs = []
    for year in YEARS:
        for job in common.JOB_TYPES:
            check_cancelled(args)
            relative = f"county-flows/{year}-{job}.parquet"
            receipt_relative = f"county-flows/{year}-{job}.json"
            try:
                if not all(name in manifest["files"] and (row / name).is_file()
                           for name in (relative, receipt_relative)):
                    raise ValueError("Registered county Parquet or receipt is missing")
                receipt = common.read(row / receipt_relative)
                table = parquet.ParquetFile(row / relative)
                if (receipt.get("year") != year or receipt.get("job_type") != job
                        or receipt.get("sha256") != manifest["files"][relative]
                        or receipt.get("file_bytes") != (row / relative).stat().st_size
                        or receipt.get("records") != table.metadata.num_rows
                        or not table.schema_arrow.remove_metadata().equals(schema)):
                    raise ValueError("County output header differs from its registered receipt")
                inputs = receipt["source_files"]
                names = [entry["original"] for entry in inputs]
                expected_inputs = {name for name in selected
                                   if common.LEHD_NAME.fullmatch(name).groups()[2:] == (job, year)}
                if (len(names) != len(set(names)) or set(names) != expected_inputs
                        or not expected_inputs or any(entry["sha256"] != selected[entry["original"]]["sha256"] for entry in inputs)
                        or receipt["input_records"] != sum(entry["records"] for entry in inputs)):
                    raise ValueError("County output does not cover its registered original inventory")
                outputs.append(dict(file=relative, receipt=receipt_relative, year=year, job_type=job,
                                    records=receipt["records"], source_files=len(inputs),
                                    input_records=receipt["input_records"], sha256=receipt["sha256"]))
            except (OSError, ValueError, KeyError, TypeError) as error:
                failures.append(dict(file=relative, reason=str(error)))
    return selected, outputs, failures


def run(args, checkpoint=None, progress=None):
    args.repo, args.workspace = Path(args.repo).resolve(), Path(args.workspace).resolve()
    args.workspace.mkdir(parents=True, exist_ok=True)
    if args.workspace.is_relative_to(args.repo):
        raise ValueError("LEHD preparation workspace must be outside the repository")
    row = args.repo / "snapshots" / args.snapshot / "row_56"
    manifest = common.read(row / "manifest.json")
    report(progress, "LEHD: reconciling registered 2017–2024 originals and 48 county-flow receipts")
    originals, outputs, failures = registered_scope(row, manifest, args)
    if failures:
        failure_path = args.workspace / "unresolved.json"
        common.save(failure_path, dict(row=56, failures=failures))
        return dict(row=56, state="In progress", status="blocked", failures=[{
            "reason": "Registered LEHD inputs or derived outputs need production repair",
            "count": len(failures), "receipt": str(failure_path),
            "examples": [{k: v for k, v in item.items() if k != "files"} for item in failures[:8]],
        }], reason="Missing or inconsistent registered LEHD outputs remain unresolved; no collection completion is claimed.")

    completed_relative = f"{EVIDENCE_DIRECTORY}/disposition.json"
    if completed_relative in manifest.get("files", {}):
        availability = common.read(row / EVIDENCE_DIRECTORY / "availability.json")
        saved_documents = availability.get("publisher_documents", {})
        if set(saved_documents) != {"lodes8-root.html", "al-od.html"}:
            raise ValueError("Registered LEHD availability evidence has a different scope")
        expected_evidence = ["disposition.json", "availability.json"]
        for name, receipt in saved_documents.items():
            expected_evidence.append(name + ".receipt.json")
            if receipt.get("complete"):
                expected_evidence.append(name)
        if not all(f"{EVIDENCE_DIRECTORY}/{name}" in manifest["files"]
                   and (row / EVIDENCE_DIRECTORY / name).is_file() for name in expected_evidence):
            raise ValueError("Registered LEHD completion evidence is incomplete")
        completed = common.read(row / completed_relative)
        yearly_counts = dict(sorted(Counter(common.LEHD_NAME.fullmatch(name).group(4) for name in originals).items()))
        if (completed.get("version") != 1 or completed.get("snapshot") != args.snapshot
                or completed.get("state") != "Complete with limitations"
                or completed.get("registered_originals") != len(originals)
                or completed.get("original_files_by_year") != yearly_counts
                or completed.get("county_outputs") != outputs):
            raise ValueError("Registered LEHD completion disposition differs from the current registered outputs")
        report(progress, "LEHD: completed registration reused; reclaimed private HTML is not fetched again")
        return completed

    common.repository_modules(args.repo)
    collector = importlib.import_module("lehd_origin_destination")
    evidence = args.workspace / "evidence"
    documents, confirmation_errors = {}, []
    for name, address in (("lodes8-root.html", ROOT_ADDRESS), ("al-od.html", ROOT_ADDRESS + "al/od/")):
        path = evidence / name
        try:
            receipt = metadata(address, path, args, progress)
        except MetadataUnavailable as error:
            receipt = common.read(path.with_suffix(path.suffix + ".receipt.json"))
            documents[name] = dict(receipt=receipt, links=[])
            confirmation_errors.append(dict(source_address=address, reason=str(error),
                                           evidence_file=f"{EVIDENCE_DIRECTORY}/{name}.receipt.json"))
            report(progress, "LEHD: current metadata unavailable; registered data and county-flow completion retained")
            continue
        parser = Links()
        parser.feed(path.read_text(errors="replace"))
        documents[name] = dict(receipt=receipt, links=[urljoin(address, link) for link in parser.addresses])
    if ROOT_ADDRESS + "al/" not in documents["lodes8-root.html"]["links"]:
        confirmation_errors.append(dict(source_address=ROOT_ADDRESS,
                                       reason="Current root could not corroborate the state-directory link"))
    listed = sorted({Path(address).name for address in documents["al-od.html"]["links"]
                     if address.startswith(ROOT_ADDRESS + "al/od/") and common.LEHD_NAME.fullmatch(Path(address).name)})
    advertised_years = sorted({common.LEHD_NAME.fullmatch(name).group(4) for name in listed})
    if "2024" not in advertised_years:
        confirmation_errors.append(dict(source_address=ROOT_ADDRESS + "al/od/",
                                       reason="Current bounded listing could not corroborate the registered latest year"))
    if any(year > "2024" for year in advertised_years):
        return dict(row=56, state="In progress", status="blocked", failures=[{
            "reason": "A newer observation year is advertised and requires collection", "years": advertised_years,
            "source_address": ROOT_ADDRESS + "al/od/",
        }], reason="New publisher coverage requires an explicit inventory extension; existing 2017–2024 coverage is retained.")

    yearly_counts = dict(sorted(Counter(common.LEHD_NAME.fullmatch(name).group(4) for name in originals).items()))
    disposition = dict(
        version=1, row=56, state="Complete with limitations", status="collected", snapshot=args.snapshot,
        coverage_start="2017-01-01", coverage_end="2024-12-31", registered_originals=len(originals),
        original_files_by_year=yearly_counts, county_tables=len(outputs), county_outputs=outputs,
        job_types=list(common.JOB_TYPES), native_parts=["main", "aux"],
        documented_publisher_release=dict(version="8.5", observation_year="2024", release_date="2026-11-05", source_address=ANNOUNCEMENT),
        unavailable_coverage=[
            dict(workplace="ak", years=list(YEARS), meaning="No workplace-state OD in the saved nationwide inventory"),
            dict(workplace="mi", years=["2022", "2023", "2024"], meaning="No workplace-state OD in the saved nationwide inventory"),
            dict(year="2025", meaning=("No 2025 file in the saved nationwide inventory; current availability confirmation is incomplete"
                                       if confirmation_errors else "No 2025 file in the saved nationwide inventory or checked Alabama listing; no new nationwide absence claim")),
        ],
        limitations=[
            "The current confirmation checks the LODES8 root and one state OD listing; it is not a new nationwide inventory.",
            "Missing workplace coverage and absent block/county pairs are not observed zeros; job types overlap and remain separate.",
            "County identifiers retain the source block vintage; observation years do not imply matching-year county boundaries.",
            "Historical as-released minor-version originals, including the pre-2017 edition, remain unverified.",
        ],
        validation="Existing manifest provenance, source membership in 48 county-flow receipts, and Parquet schema/row-count headers; no original or observation rescan",
        failures=[], current_metadata_failures=confirmation_errors,
        evidence=[ROOT_ADDRESS, ROOT_ADDRESS + "al/od/", ANNOUNCEMENT],
        reason=(f"{len(originals):,} original archives and all {len(outputs)} annual job-type county-flow tables are already registered "
                "for 2017–2024. Existing post-2020 collection is reused. Alaska and Michigan gaps and the unverified 2025 period "
                "remain explicit limitations; the stale progress description is reconciled with usable registered outputs."
                + (" Current metadata confirmation was unavailable or incomplete; collection completion rests on the retained source and output receipts."
                   if confirmation_errors else "")),
    )
    availability = dict(
        publisher_documents={name: value["receipt"] for name, value in documents.items()},
        checked_state="al", advertised_years=advertised_years,
        scope="Saved nationwide inventory plus bounded current root/state confirmation",
        current_confirmation_errors=confirmation_errors,
        saved_nationwide_record=(collector.SOURCE_DOC.parent.parent / "record.md").relative_to(args.repo).as_posix(),
        documented_publisher_release=disposition["documented_publisher_release"],
    )
    package = common.new_package(args.snapshot, "row_56")
    package["validation"] = disposition["validation"]
    for path in sorted(evidence.iterdir()):
        if path.suffix in (".html", ".json"):
            common.add_file(package, path, f"{EVIDENCE_DIRECTORY}/{path.name}")
    for name, value in (("availability.json", availability), ("disposition.json", disposition)):
        path = args.workspace / name
        common.save(path, value)
        common.add_file(package, path, f"{EVIDENCE_DIRECTORY}/{name}")
    common.finish(args.workspace, package)
    candidate = args.workspace / "package"
    if not checkpoint:
        return dict(row=56, state="In progress", status="prepared", candidate=str(candidate),
                    registration_required=True, disposition=disposition)
    checkpoint(candidate)
    report(progress, "LEHD: registered collection completion for 2017–2024; no original downloads were needed")
    return disposition


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--snapshot", default="first-2025-12")
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--work-root", type=Path)
    parser.add_argument("--reserve-gb", type=float, default=5.0)
    print(json.dumps(run(parser.parse_args()), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
