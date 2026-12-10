#!/usr/bin/env python3
"""Collect the existing approved D77 plan using its existing browser and ledger.

This adapter uses the established WONDER lock, success records, 65-second start
interval and persistent publisher cooldown. It does not initialize or clear the
ledger. The actual public D77 agreement is captured once before approved queries.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import source_pipeline as common

VERSION = "2026-12-d77-3"
AGREEMENT_VERSION = "2026-12-d77-1"
DIAGNOSTIC_NAME = "d77-recovery-diagnostic.json"
QUERY_FIELDS = ("job_id", "database", "outcome", "underlying", "multiple_cause", "group_induced_parent",
                "frequency", "start", "end", "measures", "release_status")
SOURCE_DEATH_MARKERS = {"Missing": "unavailable_in_source", "Suppressed": "suppressed_by_source",
                        "0": "released_zero"}


class D77ValidationError(ValueError):
    def __init__(self, check, detail):
        self.check, self.detail = check, detail
        super().__init__(f"D77 validation [{check}]: {detail}")


class D77RecoveryHold(RuntimeError):
    pass


def planned_query_fingerprint(job):
    query = {field: job[field] for field in QUERY_FIELDS}
    return hashlib.sha256(json.dumps(query, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validation_provenance():
    return dict(adapter="adapters/wonder_d77_pipeline.py", version=VERSION,
                sha256=common.digest(Path(__file__)))


def validate_d77_export(body, year, months, outcome, selected, annual_columns, outcomes):
    """Retain the collector predicates; D77 also publishes literal Missing deaths.

    Missing is unavailable in the source. It is neither a suppressed count nor a
    released zero. This check reads the native TSV without replacing any bytes,
    headers, markers, values, or footer text.
    """
    def require(condition, check, detail):
        if not condition:
            raise D77ValidationError(check, detail)

    try:
        text = body.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text.split('"---"', 1)[0]), delimiter="\t")
        rows = list(reader)
        columns = reader.fieldnames or []
        required = ["Deaths"] if months else annual_columns
        require(all(field in columns for field in required), "required-measures",
                f"Missing required columns: {[field for field in required if field not in columns]}")
        county_field = next((field for field in columns if "County" in field and field.endswith(" Code")), None)
        require(county_field is not None, "county-code-column", "No native County Code column is present")
        require(rows and all(len(row[county_field]) == 5 and row[county_field].isdigit() and
                            not row[county_field].startswith("72") for row in rows),
                "county-identifiers", "County codes must be five digits and exclude Puerto Rico")
        period_field = "Month Code" if months else "Year Code"
        periods = set(selected) if months else {str(year)}
        require({row[period_field] for row in rows} == periods, "requested-periods",
                "Native period codes differ from the approved request")
        group_field = "UCD - Drug/Alcohol Induced Code"
        if outcome == "suicide":
            require(group_field not in columns, "suicide-grouping", "Unexpected drug/alcohol grouping")
            require("Intentional self-harm (suicide)" in text.split("Query Parameters:", 1)[1],
                    "suicide-footer", "The query footer does not identify intentional self-harm (suicide)")
        elif outcomes[outcome][1]:
            require(group_field not in columns, "drug-grouping", "Unexpected drug/alcohol grouping")
            settings = text.split("Query Parameters:", 1)[1].split("Group By:", 1)[0]
            require("MCD - ICD-10 Codes:" in settings, "multiple-cause-footer", "Missing MCD ICD-10 query footer")
            require(set(re.findall(r"\bT\d{2}\.\d\b", settings)) == set(outcomes[outcome][1]),
                    "multiple-cause-codes", "The query footer differs from the approved multiple-cause codes")
            for category in ("X40-X44", "X60-X64", "X85", "Y10-Y14"):
                require(category in settings, "underlying-cause-codes", f"Missing approved category {category}")
            require("Alcohol-induced causes" not in settings, "underlying-cause-scope",
                    "Unexpected alcohol-induced causes in a drug-specific query")
        else:
            require({row[group_field] for row in rows} == {"A", "D"}, "induced-groups",
                    "Native induced groups must be exactly A and D")
        require(all(row["Notes"] != "Total" for row in rows), "totals", "Unexpected total record")
        keys = {(row[county_field], row[period_field], row.get(group_field, outcome)) for row in rows}
        require(len(keys) == len(rows) == (2 if outcome == "drug-and-alcohol" else 1) * len(periods) *
                len({row[county_field] for row in rows}), "record-coverage",
                "Duplicate or incomplete county, period, and outcome combinations")
        require(all(row["Deaths"] in ("Missing", "Suppressed", "0") or
                    (row["Deaths"].isdecimal() and int(row["Deaths"]) >= 10) for row in rows),
                "death-markers", "Deaths must be literal Missing, Suppressed, 0, or a decimal count of at least 10")
        if not months:
            require("Calculate Rates Per: 100,000" in text, "rate-units", "Missing rate units of 100,000")
        require("Show Totals: Disabled" in text, "totals-footer", "Missing disabled-totals query footer")
        for required in ("Suggested Citation:", "Caveats:", "Query Parameters:",
                         "Show Suppressed: True", "Show Zero Values: True"):
            require(required in text, "required-footer", f"Missing source footer field: {required}")
    except KeyError as error:
        raise D77ValidationError("native-schema", f"Required native column or query field is absent: {str(error.args[0])[:120]}") from None
    except (UnicodeError, csv.Error, IndexError, TypeError) as error:
        raise D77ValidationError("native-schema", f"Native export cannot satisfy the existing schema: {type(error).__name__}") from None
    return dict(stage="validated export", rows=len(rows), columns=columns,
                counties=len({row[county_field] for row in rows}))


def write_diagnostic(engine, control, workspace, status, job, attempt=None, record=None, error=None, body=None):
    """Export safe validation facts, never browser HTML, session text, or row values."""
    record = record or {}
    report = dict(schema=1, status=status, database="D77", job_id=job.get("job_id"),
                  attempt_id=Path(attempt).name if attempt else None,
                  checked_utc=datetime.now(timezone.utc).isoformat(),
                  validation_adapter=validation_provenance(), next_start_utc=control.data.get("next_start_utc"),
                  receipt_stage=record.get("stage"), original_failure_type=record.get("failure_type"),
                  source_death_markers=SOURCE_DEATH_MARKERS)
    if error is not None:
        report.update(failure_type=type(error).__name__, validation_check=getattr(error, "check", "recovery-evidence"),
                      detail=getattr(error, "detail", str(error))[:1500])
    if body is not None:
        report["original"] = dict(file_name=job.get("job_id", "") + ".tsv", file_bytes=len(body),
                                  sha256=hashlib.sha256(body).hexdigest())
        try:
            reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig").split('"---"', 1)[0]), delimiter="\t")
            rows = list(reader)
            report.update(columns=reader.fieldnames, rows=len(rows),
                          source_death_marker_counts={marker: sum(row.get("Deaths") == marker for row in rows)
                                                      for marker in SOURCE_DEATH_MARKERS})
        except (UnicodeError, csv.Error, TypeError):
            pass
    elif record:
        report["recorded_original"] = {key: record.get(key) for key in ("file_name", "file_bytes", "sha256")}
    path = workspace / DIAGNOSTIC_NAME
    engine.atomic_json(path, report)
    return path


@contextmanager
def d77_validation(engine, control, workspace):
    """Apply the confirmed D77 marker rule only in this D77 adapter process."""
    browser = importlib.import_module("wonder_browser")
    original_export, original_browser_export, original_inspect = engine.validate_export, browser.validate_export, engine.inspect
    inspection_record = None

    def validate(body, year, months, outcome, selected):
        if year != 2017:
            return original_export(body, year, months, outcome, selected)
        try:
            return validate_d77_export(body, year, months, outcome, selected, browser.ANNUAL, browser.OUTCOMES)
        except D77ValidationError as error:
            active = control.data.get("active") or {}
            write_diagnostic(engine, control, workspace, "validation-failed", active.get("job", {}),
                             active.get("attempt"), inspection_record, error=error, body=body)
            raise

    def inspect(job, attempt, terms, record, *callbacks):
        nonlocal inspection_record
        inspection_record = record
        if job["database"] == "D77":
            record["validation_adapter"] = validation_provenance()
        return original_inspect(job, attempt, terms, record, *callbacks)

    engine.validate_export = browser.validate_export = validate
    engine.inspect = inspect
    try:
        yield
    finally:
        engine.validate_export, browser.validate_export, engine.inspect = original_export, original_browser_export, original_inspect


def recover_active_attempt(engine, control, manifest, terms, workspace, revision):
    """Recover one proven local original under the existing lock, without CDC access.

    An absent, partial, altered, differently scoped, or throttled attempt remains
    claimed. Original receipt bytes and error evidence survive promotion.
    """
    active = control.data["active"]
    if active is None:
        return None
    job = active.get("job", {})
    attempt, record, body = None, None, None

    def require(condition, detail):
        if not condition:
            raise D77RecoveryHold(detail)

    try:
        matches = [item for item in manifest["jobs"] if item["job_id"] == job.get("job_id")]
        require(len(matches) == 1 and job.get("database") == "D77", "Active attempt is not an approved D77 job")
        approved = matches[0]
        require(engine.query(approved) == job, "Active query differs from the approved D77 plan")
        attempt = engine.get_attempt(active)
        record = engine.read_json(attempt / "receipt.json")
        require(record.get("stage") in ("validate original", "validated export"),
                "A complete downloaded original with validation-stage provenance is required")
        require(not record.get("throttled"), "Throttled attempt requires targeted review; publisher cooldown is retained")
        require(record.get("job") == job and record.get("attempt_id") == attempt.name and
                record.get("agreement_sha256") == hashlib.sha256(terms).hexdigest() and
                record.get("address") == engine.ENTRY["D77"], "Saved receipt query, attempt, or agreement differs")
        require(all(field in record for field in ("collector_commit", "clicked_utc", "downloaded_utc")),
                "Saved receipt lacks original collection or agreement-acceptance provenance")
        candidate = dict(record, stage="validated export")
        body = engine.verify_bytes(attempt / (job["job_id"] + ".tsv"), candidate)
        controls = record["controls"]
        date_control = controls["F_D77.V1"]
        year, months = int(job["start"][:4]), job["frequency"] == "monthly"
        require(controls["B_1"] == "D77.V9-level2" and controls["O_show_zeros"] is True and
                controls["O_show_suppressed"] is True and controls["O_show_totals"] is False,
                "Saved geography, zero, suppression, or totals controls differ")
        if months:
            expected = range(int(job["start"][-2:]), int(job["end"][-2:]) + 1)
            require(isinstance(date_control, list) and len(date_control) == len(expected) and
                    all(re.fullmatch(fr"{year}[^0-9]?{month:02}", code) for month, code in zip(expected, date_control)),
                    "Saved month controls differ from the approved job")
        else:
            require(date_control == str(year), "Saved year control differs from the approved job")
        parsed = engine.validate_export(body, year, months, job["outcome"], date_control if months else None)
        if record["stage"] == "validated export":
            require(all(record.get(key) == value for key, value in parsed.items()), "Saved parsed metrics differ")
        candidate.update(parsed)
        existing = control.data["successes"].get(job["job_id"])
        if existing is not None:
            require(existing["job"] == job and Path(existing["attempt"]) == attempt and
                    existing["receipt_sha256"] == common.digest(attempt / "receipt.json"),
                    "Existing success differs from the active attempt; preserve both for review")
            engine.validate_artifact(attempt, approved, terms)
            entry = existing
        else:
            require(approved["state"] != engine.COMPLETED,
                    "Registered job has no matching success entry; preserve its published receipt")
            receipt_path = attempt / "receipt.json"
            backup = attempt / "receipt.before-d77-recovery.json"
            require(not backup.is_symlink(), "Recovery receipt evidence must not be a symbolic link")
            previous = record.get("d77_validation_recovery")
            if previous:
                require(backup.is_file() and common.digest(backup) == previous["original_receipt_sha256"],
                        "Original recovery receipt evidence is missing or changed")
                original_receipt_sha256 = previous["original_receipt_sha256"]
            else:
                prior_bytes = receipt_path.read_bytes()
                if backup.exists():
                    require(backup.read_bytes() == prior_bytes, "Conflicting prior recovery receipt evidence")
                else:
                    descriptor = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                    with os.fdopen(descriptor, "wb") as stream:
                        stream.write(prior_bytes)
                        stream.flush()
                        os.fsync(stream.fileno())
                    engine.sync_directory(attempt)
                original_receipt_sha256 = hashlib.sha256(prior_bytes).hexdigest()
            candidate["validation_adapter"] = validation_provenance()
            candidate["d77_validation_recovery"] = dict(
                original_receipt_file=backup.name, original_receipt_sha256=original_receipt_sha256,
                validated_utc=datetime.now(timezone.utc).isoformat(), validation_commit=revision,
                publisher_request_made=False, source_death_markers=SOURCE_DEATH_MARKERS)
            engine.atomic_json(receipt_path, candidate)
            engine.validate_artifact(attempt, approved, terms)
            entry = engine.staged_entry(attempt, approved)
        control.data["successes"][job["job_id"]] = entry
        control.data["resolved"].append(dict(active, action="recover",
            reason="Saved D77 original revalidated locally; literal Missing retained as unavailable in source",
            reviewed_utc=datetime.now(timezone.utc).isoformat(), validation_adapter=validation_provenance()))
        control.data["active"] = None
        control.save()
        write_diagnostic(engine, control, workspace, "recovered", job, attempt, candidate, body=body)
        return entry
    except D77ValidationError as error:
        write_diagnostic(engine, control, workspace, "validation-failed", job, attempt, record, error, body)
        raise
    except (RuntimeError, ValueError, KeyError, TypeError, OSError) as error:
        path = write_diagnostic(engine, control, workspace, "held", job, attempt, record, error, body)
        raise D77RecoveryHold(f"WONDER recovery hold: {error}; active claim retained; see {path}") from None


def build_tasks(repository, snapshot, work_root, runtime_path, pending):
    repository, work_root, runtime_path = map(lambda value: Path(value).resolve(), (repository, work_root, runtime_path))
    root = work_root / "source-workflows" / snapshot
    adapter = runtime_path / "adapters/wonder_d77_pipeline.py"
    integration = runtime_path / "adapters/source_pipeline.py"
    browser_python = str(Path.home() / "wonder-browser/bin/python")
    tasks, publication_paths = [], {}
    def pair(identifier, action, label, extra=(), dependencies=(), query_fingerprint=None):
        workspace = root / identifier
        tasks.append(dict(id=identifier, description=label,
            argv=[browser_python, "-B", str(adapter), action, "--repo", str(repository),
                  "--snapshot", snapshot, "--workspace", str(workspace), *extra], cwd=str(workspace),
            dependencies=list(dependencies), resources=["host:wonder"], timeout_seconds=7200,
            resumable=True, reserve_bytes=500_000_000,
            revision=AGREEMENT_VERSION if action == "agreement" else VERSION + ":" + query_fingerprint[:16],
            outputs=[str(workspace / "complete.json")]))
        registration = identifier + "-register"
        tasks.append(dict(id=registration, description=f"Register {label}",
            argv=["{python}", "-B", str(integration), "integrate", "--repo", str(repository),
                  "--snapshot", snapshot, "--workspace", str(workspace / "integration"),
                  "--candidate", str(workspace / "package")], cwd=str(workspace),
            dependencies=[identifier], writes_checkout=True, timeout_seconds=600, resumable=True,
            revision=AGREEMENT_VERSION, outputs=[str(workspace / "integration/complete.json")]))
        publication_paths[registration] = [f"snapshots/{snapshot}/row_09", f"snapshots/{snapshot}/manifest.json",
                                           "collection_records/wonder"]
        return registration
    terms = pair("wonder-d77-agreement", "agreement", "Capture the public D77 agreement")
    for job in pending:
        fingerprint = planned_query_fingerprint(job)
        pair("wonder-" + job["job_id"].lower(), "collect", f"Collect {job['job_id']}",
             ["--job-id", job["job_id"], "--query-fingerprint", fingerprint], [terms], fingerprint)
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


def resolve_or_recover_active(engine, control, manifest, terms, workspace, revision, *, allow_window_split=False):
    """Separate completed-download validation from a failed read-only request."""
    from wonder_timeout_recovery import resolve_terminal_timeout, WonderTimeoutHold
    active = control.data.get("active")
    if active is None:
        return None
    attempt = engine.get_attempt(active)
    record = engine.read_json(attempt / "receipt.json")
    if record.get("stage") in ("validate original", "validated export"):
        return recover_active_attempt(engine, control, manifest, terms, workspace, revision)
    try:
        result = resolve_terminal_timeout(engine, control, manifest, terms, allow_window_split=allow_window_split)
    except WonderTimeoutHold as error:
        path = write_diagnostic(engine, control, workspace, "held", active["job"], attempt, record, error)
        raise D77RecoveryHold(f"WONDER recovery hold: {error}; inspect {path}") from None
    write_diagnostic(engine, control, workspace, "timeout-resolved", active["job"], attempt, record)
    print(f"WONDER {active['job']['job_id']}: timed-out request recorded; its files and publisher pacing are retained", flush=True)
    return result


def run_with_timeout_recovery(engine, control, root, job, manifest, terms, workspace, revision):
    """At most two starts for one exact query, with failures durable across restarts."""
    from wonder_timeout_recovery import query_retry_allowed
    while query_retry_allowed(engine, control, job):
        wait_for_pacing(control)
        engine.check_space(root)
        try:
            return engine.run_one(control, root, job, terms, revision)
        except RuntimeError:
            diagnostic = workspace / DIAGNOSTIC_NAME
            active = control.data.get("active") or {}
            report = common.read(diagnostic) if diagnostic.exists() else {}
            if report.get("status") == "validation-failed" and report.get("attempt_id") == Path(active.get("attempt", "")).name:
                raise D77ValidationError(report["validation_check"], report["detail"]) from None
            if not active:
                raise
            record = engine.read_json(engine.get_attempt(active) / "receipt.json")
            if record.get("stage") != "submit query and download TSV" or record.get("failure_type") != "TimeoutError":
                raise
            resolution = resolve_or_recover_active(engine, control, manifest, terms, workspace, revision)
            if resolution.get("retry_allowed"):
                print(f"WONDER {job['job_id']}: scheduling bounded retry after the publisher interval", flush=True)
            else:
                break
    raise RuntimeError(f"WONDER retry is exhausted or the query was rejected for {job['job_id']}; "
                       "saved transport receipts retained; later WONDER jobs can continue")


def runtime_state_directory(repository):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from substancenet_execution_state import canonical_repository_identity, state_path
    origin = subprocess.check_output(["git", "-C", str(repository), "remote", "get-url", "origin"],
                                     text=True, timeout=15).strip()
    return state_path(canonical_repository_identity(origin))


@contextmanager
def preparation_lock(repository):
    """Prevent offline plan mutation while either execution entrypoint is running."""
    directory = runtime_state_directory(repository)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = os.open(directory / "supervisor.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "a+b") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("The agent is running. Stop it and wait for its shell prompt before preparing WONDER.") from None
        yield directory


def prepare_locked_plan(engine, control, repository, workspace, publisher):
    """Commit only an equivalent query-window plan; never make a CDC request."""
    from wonder_timeout_recovery import split_pending_monthly_plan
    relative = "collection_records/wonder/job-plan.json"
    path = repository / relative
    journal = workspace / "prepared-plan.json"
    revision = publisher.git("rev-parse", "HEAD")
    committed = engine.git_bytes(repository, revision, Path(relative))
    working = path.read_bytes()
    if working != committed:
        prior = common.read(journal) if journal.exists() else {}
        if (hashlib.sha256(working).hexdigest() != prior.get("after_sha256") or
                hashlib.sha256(committed).hexdigest() != prior.get("before_sha256")):
            raise RuntimeError("WONDER plan has unrelated uncommitted changes; they were preserved")
        publisher.commit_paths([relative], "finish the prepared D77 query-window update")
        revision = publisher.git("rev-parse", "HEAD")
    if publisher.git("diff", "--cached", "--name-only"):
        raise RuntimeError("The Git index contains staged work; no WONDER plan mutation was made")
    manifest = engine.get_plan(repository, revision)
    engine.check_program(repository, revision)
    terms = (repository / "collection_records/wonder/d77-agreement.txt").read_bytes()
    with d77_validation(engine, control, workspace):
        resolve_or_recover_active(engine, control, manifest, terms, workspace, revision, allow_window_split=True)
    protected = set(control.data["successes"])
    proposed, summary = split_pending_monthly_plan(engine, manifest, protected_job_ids=protected)
    if proposed == manifest:
        print("WONDER monthly windows are already prepared; no plan commit was needed", flush=True)
        return dict(changed=False, commit=revision, summary=summary)
    before = path.read_bytes()
    after = (json.dumps(proposed, indent=2) + "\n").encode()
    common.save(journal, dict(version=VERSION, prior_revision=revision,
                             before_sha256=hashlib.sha256(before).hexdigest(),
                             after_sha256=hashlib.sha256(after).hexdigest(), summary=summary))
    engine.atomic_json(path, proposed)
    committed_revision = publisher.commit_paths([relative], "split pending D77 monthly queries after download timeouts")
    # Validate the committed plan with the existing exact-scope checker.
    engine.get_plan(repository, committed_revision or revision)
    result = dict(changed=True, commit=committed_revision, summary=summary)
    common.save(workspace / "complete.json", result)
    print(f"Prepared D77 monthly windows in local commit {committed_revision}; "
          "same months and outcomes, annual queries and completed exports retained", flush=True)
    return result


def prepare(args):
    engine = load_engine(args.repo)
    with preparation_lock(args.repo) as state_directory:
        from substancenet_execution_publication import GitPublication
        publisher = GitPublication(args.repo, state_directory, lambda *a, **k: None,
                                   deadline=time.monotonic() + 300, enabled=False)
        if publisher.git("branch", "--show-current") != "main":
            raise RuntimeError("Prepare the D77 plan from the main checkout")
        with engine.control_lock(engine.CONTROL):
            return prepare_locked_plan(engine, engine.Control(engine.CONTROL), args.repo, args.workspace, publisher)


def collect(args):
    engine = load_engine(args.repo)
    # Existing recovery tools require real attempt paths beneath production-jobs.
    root = engine.WORKSPACES / "deterministic-wonder" / hashlib.sha256(str(args.repo).encode()).hexdigest()[:16] / args.snapshot
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(root, 0o700)
    engine.private_directory(root)
    os.environ["TMPDIR"] = str(root)
    with engine.control_lock(engine.CONTROL):
        # Query identity is read while holding the same lock as recovery and dispatch.
        revision = subprocess.check_output(["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True).strip()
        manifest = engine.get_plan(args.repo, revision)
        jobs = [job for job in manifest["jobs"] if job["job_id"] == args.job_id and job["database"] == "D77"]
        if len(jobs) != 1:
            raise ValueError("D77 task is not in the current approved plan")
        job = jobs[0]
        expected_fingerprint = getattr(args, "query_fingerprint", None)
        if expected_fingerprint and expected_fingerprint != planned_query_fingerprint(job):
            raise D77RecoveryHold("WONDER query plan changed after queue creation; restart to load the revised windows")
        engine.check_program(args.repo, revision)
        terms = (args.repo / "collection_records/wonder/d77-agreement.txt").read_bytes()
        if not terms.strip():
            raise ValueError("Public D77 agreement text is empty")
        control = engine.Control(engine.CONTROL)
        with d77_validation(engine, control, args.workspace):
            resolve_or_recover_active(engine, control, manifest, terms, args.workspace, revision)
            entry = control.data["successes"].get(job["job_id"])
            if entry is None:
                if job["state"] != "pending":
                    raise RuntimeError("The current WONDER job state does not authorize a new request")
                entry = run_with_timeout_recovery(engine, control, root, job, manifest, terms, args.workspace, revision)
            elif entry["job"] != engine.query(job):
                raise ValueError("Saved D77 query differs from the approved task")
            attempt = engine.get_attempt(entry)
            if common.digest(attempt / "receipt.json") != entry["receipt_sha256"]:
                raise ValueError("Private D77 receipt changed")
            record = engine.validate_artifact(attempt, job, terms)
            original = attempt / record["file_name"]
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
        source_death_markers=SOURCE_DEATH_MARKERS,
        validation_adapter=record.get("validation_adapter"),
        notes="Unchanged original TSV. Retain source Missing as unavailable, suppression, released zeros, citation, caveats and query footer.")
    sidecar_path = args.workspace / (original.name + ".sidecar.json")
    common.save(sidecar_path, sidecar)
    common.add_file(package, sidecar_path, sidecar_path.name)
    package["wonder_job_updates"] = {job["job_id"]: {"query": engine.query(job)}}
    common.finish(args.workspace, package)
    print(f"D77 {job['job_id']}: {record['rows']:,} validated county records", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("agreement", "collect", "prepare"))
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--snapshot", default="first-2025-12")
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--job-id")
    parser.add_argument("--query-fingerprint")
    args = parser.parse_args()
    args.repo = args.repo.resolve(strict=True)
    if args.workspace is None:
        if args.action != "prepare":
            parser.error("--workspace is required for agreement and collect")
        args.workspace = runtime_state_directory(args.repo) / "execution/d77-plan-preparation"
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
