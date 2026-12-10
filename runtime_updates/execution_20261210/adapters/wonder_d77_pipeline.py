#!/usr/bin/env python3
"""Collect the existing approved D77 plan using its existing browser and ledger.

This adapter uses the established WONDER lock, success records, 65-second start
interval and persistent publisher cooldown. It does not initialize or clear the
ledger. The actual public D77 agreement is captured once before approved queries.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib
import os
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import source_pipeline as common

VERSION = "2026-12-d77-1"


def build_tasks(repository, snapshot, work_root, runtime_path, pending):
    repository, work_root, runtime_path = map(lambda value: Path(value).resolve(), (repository, work_root, runtime_path))
    root = work_root / "source-workflows" / snapshot
    adapter = runtime_path / "adapters/wonder_d77_pipeline.py"
    integration = runtime_path / "adapters/source_pipeline.py"
    browser_python = str(Path.home() / "wonder-browser/bin/python")
    tasks, publication_paths = [], {}
    def pair(identifier, action, label, extra=(), dependencies=()):
        workspace = root / identifier
        tasks.append(dict(id=identifier, description=label,
            argv=[browser_python, "-B", str(adapter), action, "--repo", str(repository),
                  "--snapshot", snapshot, "--workspace", str(workspace), *extra], cwd=str(workspace),
            dependencies=list(dependencies), resources=["host:wonder"], timeout_seconds=7200,
            resumable=True, reserve_bytes=500_000_000, revision=VERSION,
            outputs=[str(workspace / "complete.json")]))
        registration = identifier + "-register"
        tasks.append(dict(id=registration, description=f"Register {label}",
            argv=["{python}", "-B", str(integration), "integrate", "--repo", str(repository),
                  "--snapshot", snapshot, "--workspace", str(workspace / "integration"),
                  "--candidate", str(workspace / "package")], cwd=str(workspace),
            dependencies=[identifier], writes_checkout=True, timeout_seconds=600, resumable=True,
            revision=VERSION, outputs=[str(workspace / "integration/complete.json")]))
        publication_paths[registration] = [f"snapshots/{snapshot}/row_09", f"snapshots/{snapshot}/manifest.json",
                                           "collection_records/wonder"]
        return registration
    terms = pair("wonder-d77-agreement", "agreement", "Capture the public D77 agreement")
    for job in pending:
        pair("wonder-" + job["job_id"].lower(), "collect", f"Collect {job['job_id']}",
             ["--job-id", job["job_id"]], [terms])
    return dict(tasks=tasks, publication_paths=publication_paths, gaps=[])


def load_engine(repository):
    common.repository_modules(repository)
    engine = importlib.import_module("wonder_batch")
    engine.mounted()
    return engine


def wait_for_pacing(control):
    """Wait locally for the existing absolute deadline; this spends no model tokens."""
    last_message = 0.0
    while control.remaining_wait() > 0:
        if time.monotonic() - last_message >= 30:
            print(f"WONDER publisher pacing: {control.remaining_wait():.0f} seconds remaining", flush=True)
            last_message = time.monotonic()
        time.sleep(min(1.0, max(0, control.remaining_wait())))


def capture_agreement(engine, control, workspace):
    from playwright.sync_api import sync_playwright
    address = engine.ENTRY["D77"]
    target = workspace / "d77-agreement.txt"
    receipt = workspace / "d77-agreement-retrieval.json"
    wait_for_pacing(control)
    if control.data["active"] is not None:
        raise RuntimeError("Unresolved WONDER attempt exists; preserve its active claim and receipts")
    with sync_playwright() as playwright:
        environment = {name: value for name, value in os.environ.items()
                       if not re.search(r"(?:TOKEN|API_KEY|PASSWORD)$", name)}
        browser = playwright.chromium.launch(env=environment)
        try:
            page = browser.new_page(user_agent="SubstanceNet-collector", service_workers="block")
            throttled = {"value": False}
            def response_seen(response):
                if response.status == 429:
                    throttled["value"] = True
                    control.throttle(response.headers.get("retry-after"))
            page.on("response", response_seen)
            page.route("**/*", lambda route: route.abort() if throttled["value"] else route.continue_())
            control.begin_network()
            response = page.goto(address, wait_until="domcontentloaded", timeout=180000)
            if response is None or response.status != 200 or throttled["value"]:
                raise RuntimeError("D77 public agreement navigation failed; publisher cooldown remains intact")
            displayed = page.locator("body").inner_text()
            if page.get_by_role("button", name="I Agree", exact=True).count() != 1 or len(displayed.strip()) < 200:
                (workspace / "unexpected-entry.txt").write_text(displayed)
                raise RuntimeError("D77 entry is not the expected public agreement form")
            target.write_text(displayed, encoding="utf-8")
            common.save(receipt, dict(public_address=address, retrieved_utc=datetime.now(timezone.utc).isoformat(),
                        sha256=common.digest(target), accepted_during_capture=False,
                        authority="Existing owner CDC WONDER authorization; acceptance occurs in each approved query"))
        finally:
            browser.close()
    return target, receipt


def agreement(args):
    engine = load_engine(args.repo)
    destination = args.repo / "collection_records/wonder/d77-agreement.txt"
    retrieval = args.repo / "collection_records/wonder/d77-agreement-retrieval.json"
    if destination.exists():
        terms = destination
        receipt = retrieval if retrieval.exists() else None
    else:
        with engine.control_lock(engine.CONTROL):
            control = engine.Control(engine.CONTROL)
            terms, receipt = capture_agreement(engine, control, args.workspace)
    package = common.new_package(args.snapshot, "row_09")
    common.add_repository_file(package, terms, "collection_records/wonder/d77-agreement.txt")
    if receipt:
        common.add_repository_file(package, receipt, "collection_records/wonder/d77-agreement-retrieval.json")
    common.finish(args.workspace, package)


def collect(args):
    engine = load_engine(args.repo)
    revision = subprocess.check_output(["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True).strip()
    manifest = engine.get_plan(args.repo, revision)
    jobs = [job for job in manifest["jobs"] if job["job_id"] == args.job_id and job["database"] == "D77"]
    if len(jobs) != 1:
        raise ValueError("D77 task is not in the current approved plan")
    job = jobs[0]
    engine.check_program(args.repo, revision)
    terms = (args.repo / "collection_records/wonder/d77-agreement.txt").read_bytes()
    if not terms.strip():
        raise ValueError("Public D77 agreement text is empty")
    # Existing recovery tools require real attempt paths beneath production-jobs.
    root = engine.WORKSPACES / "deterministic-wonder" / hashlib.sha256(str(args.repo).encode()).hexdigest()[:16] / args.snapshot
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(root, 0o700)
    engine.private_directory(root)
    os.environ["TMPDIR"] = str(root)
    with engine.control_lock(engine.CONTROL):
        control = engine.Control(engine.CONTROL)
        if control.data["active"] is not None:
            raise RuntimeError("A prior WONDER attempt remains unresolved; it is preserved for targeted recovery")
        entry = control.data["successes"].get(job["job_id"])
        if entry is None:
            if job["state"] != "pending":
                raise RuntimeError("The current WONDER job state does not authorize a new request")
            wait_for_pacing(control)
            engine.check_space(root)
            entry = engine.run_one(control, root, job, terms, revision)
        elif entry["job"] != engine.query(job):
            raise ValueError("Saved D77 query differs from the approved task")
        attempt = engine.get_attempt(entry)
        record = common.read(attempt / "receipt.json")
        if common.digest(attempt / "receipt.json") != entry["receipt_sha256"]:
            raise ValueError("Private D77 receipt changed")
        original = attempt / record["file_name"]
        if original.stat().st_size != record["file_bytes"] or record["agreement_sha256"] != hashlib.sha256(terms).hexdigest():
            raise ValueError("Saved D77 original or agreement differs")
    package = common.new_package(args.snapshot, "row_09")
    common.add_file(package, original, original.name, record["sha256"])
    receipt_target = f"collection_records/wonder/{job['job_id']}.json"
    common.add_repository_file(package, attempt / "receipt.json", receipt_target, entry["receipt_sha256"])
    sidecar = dict(source_row=9, source_name="CDC WONDER Multiple Cause of Death", source_address=engine.ENTRY["D77"],
        request=engine.query(job), retrieved_utc=record["downloaded_utc"], file_name=original.name,
        file_bytes=record["file_bytes"], sha256=record["sha256"], release="D77 1999–2020 final; selected 2017",
        status_in_source=job["release_status"], terms_file="collection_records/wonder/d77-agreement.txt",
        terms_sha256=record["agreement_sha256"], terms_accepted_utc=record["clicked_utc"],
        native_geography="US county of residence excluding Puerto Rico", native_time_step=job["frequency"],
        coverage_start=job["start"], coverage_end=job["end"], snapshot=args.snapshot,
        collector=dict(repository_commit=record["collector_commit"], adapter_version=VERSION), manual_steps="none",
        notes="Unchanged original TSV. Retain source suppression, released zeros, citation, caveats and query footer.")
    sidecar_path = args.workspace / (original.name + ".sidecar.json")
    common.save(sidecar_path, sidecar)
    common.add_file(package, sidecar_path, sidecar_path.name)
    package["wonder_job_updates"] = {job["job_id"]: {"query": engine.query(job)}}
    common.finish(args.workspace, package)
    print(f"D77 {job['job_id']}: {record['rows']:,} validated county records", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("agreement", "collect"))
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--job-id")
    args = parser.parse_args()
    args.repo = args.repo.resolve(strict=True)
    args.workspace = args.workspace.resolve()
    args.workspace.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(args.workspace, 0o700)
    if args.workspace.is_relative_to(args.repo):
        raise ValueError("WONDER workspace must be private and outside the checkout")
    globals()[args.action](args)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        detail = str(error) if isinstance(error, (RuntimeError, ValueError, FileNotFoundError)) else "Inspect private browser receipts."
        print(f"WONDER task stopped: {type(error).__name__}: {detail[:500]}", file=sys.stderr)
        sys.exit(1)
