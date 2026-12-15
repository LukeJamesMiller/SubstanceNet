#!/usr/bin/env python3
"""Run the finite SubstanceNet census with shared console/GitHub progress."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import nullcontext
import copy
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
import uuid

from substancenet_execution_publication import GitPublication
from substancenet_census_auth import census_git_authentication
from substancenet_census_sync import synchronize_census_repository
from substancenet_execution_state import (
    EventLog, atomic_json, canonical_repository_identity, read_spending, redact,
    state_path, utc_now,
)
from substancenet_worker_capacity import probe_capacity

VERSION = "2026-12-census-5"
# Acquisition receipts remain compatible. Native evidence has a separate
# completion contract: an old bounded pass cannot certify the new census.
SOURCE_CHECKPOINT_VERSION = "2026-12-census-1"
NATIVE_EVIDENCE_VERSION = "native-evidence-2"
STAGES = {
    "A": "acquisition inventory",
    "B": "native tables, fields and coverage",
    "C": "relationships and metadata checkpoint",
    "D": "source contributions",
    "E": "master and storage estimates",
    "F": "future snapshots and cleanup proposal",
}
TERMINAL = {"complete", "complete_with_limitations"}
STATUS_BEGIN = "<!-- substancenet-census:start -->"
STATUS_END = "<!-- substancenet-census:end -->"


def native_evidence_complete(evidence):
    """A completion flag cannot override unfinished artifact/product counters."""
    counters = ("assets_required", "assets_complete", "assets_pending", "products_required", "products_complete", "products_pending")
    return (all(type(evidence.get(key)) is int and evidence[key] >= 0 for key in counters)
            and evidence.get("version") == NATIVE_EVIDENCE_VERSION
            and evidence.get("complete") is True
            and not evidence.get("pending") and not evidence.get("metadata_pending")
            and evidence.get("assets_pending") == 0 and evidence.get("products_pending") == 0
            and evidence.get("assets_complete") == evidence.get("assets_required")
            and evidence.get("products_complete") == evidence.get("products_required"))


def load_json(path, default=None):
    path = Path(path)
    if not path.is_file():
        return copy.deepcopy(default)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as error:
        raise ValueError(f"Cannot read {path}: {error}") from error


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".census-tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        stream.write(redact(text))
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def repository_identity(repository):
    result = subprocess.run(
        ["git", "-C", str(repository), "remote", "get-url", "origin"],
        text=True, capture_output=True, timeout=30,
    )
    if result.returncode:
        raise ValueError("--repo must be the existing SubstanceNet Git checkout.")
    return canonical_repository_identity(result.stdout.strip())


def current_revision(repository):
    return subprocess.check_output(
        ["git", "-C", str(repository), "rev-parse", "HEAD"],
        text=True, timeout=30,
    ).strip()


def safe_component(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value):
        raise argparse.ArgumentTypeError("Use a snapshot label containing letters, digits, '.', '_' or '-'.")
    return value


def worker_argument(value):
    if value == "auto":
        return value
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("--workers must be auto or an integer from 1 to 16.") from None
    if not 1 <= number <= 16:
        raise argparse.ArgumentTypeError("--workers must be auto or an integer from 1 to 16.")
    return number


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--repo", type=Path, required=True)
    result.add_argument("--production-root", type=Path, default=Path("/mnt/substancenet_data"))
    result.add_argument("--snapshot", type=safe_component, default="first-2025-12")
    result.add_argument("--workers", type=worker_argument, default="auto")
    result.add_argument("--max-workers", type=int, default=8)
    result.add_argument("--batches", type=int, default=24)
    result.add_argument("--minutes", type=float, default=0, help="0 finishes the finite queue; positive limits preserve resumable work.")
    result.add_argument("--reserve-gb", type=float, default=5)
    result.add_argument("--profile-read-gib", type=float, default=0,
                        help="0 imposes no total profiling read cutoff. A positive per-launch allowance leaves unfinished evidence pending.")
    result.add_argument("--sample-rows", type=int, default=1000,
                        help="Rows for explicitly sampled value statistics; does not cap native field/schema enumeration.")
    result.add_argument("--sample-bytes", type=int, default=2 * 1024 * 1024,
                        help="Working read size for sampled values; a schema is never completed by truncating required fields.")
    result.add_argument("--metadata-max-mib", type=float, default=0,
                        help="0 permits complete retained metadata. A positive document limit leaves oversized metadata pending.")
    result.add_argument("--probe-read-mib", type=float, default=0,
                        help="0 derives a finite measurement allowance from all planned representation strata.")
    result.add_argument("--probe-minutes", type=float, default=0,
                        help="0 derives finite probe time from the complete measurement plan.")
    result.add_argument("--max-probes", type=int, default=0,
                        help="0 admits the complete finite measurement plan. A positive cap leaves remaining probes pending.")
    result.add_argument("--shell-seconds", type=float, default=30)
    result.add_argument("--github-seconds", type=float, default=300)
    result.add_argument("--console-format", choices=("human", "json"), default="human")
    result.add_argument("--status", action="store_true")
    result.add_argument("--stop", action="store_true")
    result.add_argument("--no-publish", action="store_true", help="Local report generation only; no fetch, commit or push.")
    result.add_argument("--budget-usd", type=float, default=10, help="Shared bounded repair allowance; 0 disables model repairs.")
    result.add_argument("--project-budget-usd", type=float, default=650, help="Existing cumulative spending ceiling; the ledger is retained.")
    result.add_argument("--max-model-calls", type=int, default=40)
    result.add_argument("--max-repair-packets", type=int, default=0,
                        help="0 uses the model-call ceiling rather than a separate packet cutoff.")
    result.add_argument("--repair-minutes", type=float, default=15, help="Maximum minutes per bounded repair attempt.")
    result.add_argument("--reasoning-effort", choices=("low", "medium", "high"), default="low")
    result.add_argument("--no-development", action="store_true", help="Disable model repairs; deterministic census work continues.")
    return result


class ByteBudget:
    """Optional per-launch I/O allowance, separate from RAM and lifetime totals."""

    def __init__(self, limit, receipt, previous=None):
        self.limit = int(limit)
        self.receipt = Path(receipt)
        previous = previous or {}
        self.previous_reserved = int(previous.get("lifetime_reserved_bytes", previous.get("reserved_bytes", 0)))
        self.previous_actual = int(previous.get("lifetime_read_bytes", previous.get("read_bytes", 0)))
        self.reserved = 0
        self.actual = 0
        self.exhausted = False
        self.lock = threading.RLock()

    def reserve(self, amount):
        amount = max(0, int(amount))
        with self.lock:
            if self.limit and self.reserved + amount > self.limit:
                self.exhausted = True
                return False
            self.reserved += amount
            return True

    def record(self, amount):
        with self.lock:
            self.actual += max(0, int(amount))

    def refund(self, amount):
        """Return an admitted buffer's unread tail without erasing actual I/O."""
        with self.lock:
            self.reserved = max(self.actual, self.reserved - max(0, int(amount)))

    def available(self):
        with self.lock:
            return max(0, self.limit - self.reserved) if self.limit else None

    def snapshot(self):
        with self.lock:
            return {
                "limit_bytes": self.limit, "reserved_bytes": self.reserved,
                "read_bytes": self.actual, "remaining_bytes": max(0, self.limit - self.reserved) if self.limit else None,
                "unlimited": not bool(self.limit), "exhausted": self.exhausted,
                "lifetime_reserved_bytes": self.previous_reserved + self.reserved,
                "lifetime_read_bytes": self.previous_actual + self.actual,
                "scope": "profile/decoded reads this launch; 0 means no total cutoff; separate from memory admission",
            }

    def save(self):
        atomic_json(self.receipt, self.snapshot())


def age_seconds(timestamp):
    if not timestamp:
        return None
    try:
        return max(0, int((datetime.now(timezone.utc) - datetime.fromisoformat(timestamp.replace("Z", "+00:00"))).total_seconds()))
    except (ValueError, TypeError):
        return None


def markdown_value(value, limit=500):
    return str(value if value is not None else "unknown").replace("|", r"\|").replace("\n", " ")[:limit]


def print_census_status(value, json_console=False):
    """Also called by the existing runtime's installed --status hook."""
    report = value.get("census", value)
    if json_console:
        print(redact(json.dumps(report, indent=2, ensure_ascii=False, default=str)), flush=True)
        return
    counts = report.get("counters", {})
    stage = report.get("stage", "preparation")
    total = counts.get("sources_total", 0)
    publication = report.get("publication", {})
    confirmed = publication.get("last_confirmed", {})
    spending = report.get("model", {})
    capacity = report.get("capacity", {})
    repair = report.get("repair", {})
    probe = report.get("probe_allowance", {})
    lines = [
        f"{report.get('updated_utc', 'unknown')} CENSUS {report.get('state', 'unknown')} | stage={stage} {STAGES.get(stage, '')}",
        f"Run: {report.get('run_id', 'unknown')} | snapshot: {report.get('snapshot', 'unknown')}",
        f"Sources assessed: {counts.get('sources_assessed', 0)}/{total}; inventoried: {counts.get('sources_inventoried', 0)}/{total}; "
        f"profiled: {counts.get('sources_profiled', 0)}/{counts.get('data_sources_total', 'not fixed')}",
        f"Artifacts inventoried: {counts.get('artifacts_inventoried', 0)}"
        + (f"/{counts.get('artifacts_total')}" if counts.get("inventory_fixed") else " (total not yet fixed)")
        + f"; tables described: {counts.get('tables_described', 0)}; fields: {counts.get('fields_described', 0)}; stages finished: {len(report.get('stages_finished', []))}/6",
        f"Native evidence: {counts.get('assets_profiled', 0)}/{counts.get('assets_required', 'not fixed')} applicable artifacts; "
        f"products {counts.get('products_assessed', 0)}/{counts.get('products_total', 'not fixed')}; "
        f"unfinished artifacts {counts.get('assets_pending', 0)}.",
        f"Workers: {len(report.get('workers', []))}/{capacity.get('admitted_workers', 0)}; pending: {counts.get('pending', 0)}; "
        f"failed: {counts.get('failed', 0)}; blocked: {counts.get('blocked', 0)}; limited: {counts.get('limited', 0)}",
    ]
    for worker in report.get("workers", []):
        local = ""
        if worker.get("done") is not None:
            local = f" | {worker['done']}/{worker.get('total', '?')} {worker.get('unit', '')}"
        lines.append(
            f"Worker {worker.get('worker_id')}: row {worker.get('row', '-')} {worker.get('source', '')} | "
            f"{worker.get('artifact', '')} | {worker.get('operation') or worker.get('message', '')}{local}"
        )
    if report.get("activity"):
        lines.append("Activity: " + str(report["activity"]))
    if probe.get("planned_groups") is not None:
        lines.append(f"Representation measurements: {probe.get('groups_completed', 0)}/{probe['planned_groups']} groups; "
                     f"probe input {probe.get('input_bytes_used', 0)}/{probe.get('max_bytes', 0)} bytes; "
                     f"elapsed {probe.get('elapsed_seconds', 0):g}/{probe.get('max_seconds', 0):g} seconds; "
                     f"pending {probe.get('groups_pending', 0)} groups.")
    elif probe.get("mode"):
        lines.append("Representation measurements: " + probe["mode"] + ".")
    if report.get("stop_reason"):
        lines.append("Stop reason: " + str(report["stop_reason"].get("message", report["stop_reason"])))
    retained = report.get("previous_checkpoint", {})
    if not total and retained:
        counts_before = retained.get("counters") or {}
        lines.append(
            "Retained prior checkpoint (awaiting input validation): "
            f"{counts_before.get('sources_inventoried', 0)}/{counts_before.get('sources_total', '?')} inventoried; "
            f"{counts_before.get('sources_profiled', 0)}/{counts_before.get('data_sources_total', '?')} profiled."
        )
    if capacity.get("reason"):
        lines.append("Capacity: " + capacity["reason"])
    authentication = report.get("authentication", {})
    if authentication:
        access = "push preflight passed" if authentication.get("authentication_verified") else "push access not verified"
        lines.append("Git authentication: " + str(authentication.get("mode", "unknown"))
                     + "; environment source: " + str(authentication.get("credential_environment") or "none")
                     + "; " + access + ".")
    active_issues = report.get("active_issues", [])
    for issue in active_issues[:8]:
        lines.append(f"Issue {issue.get('issue_id', '')}: {issue.get('message', '')} | next: {issue.get('next_action', '')}")
    if len(active_issues) > 8:
        lines.append(f"{len(active_issues) - 8} additional issues in census/PROGRESS.md and the issue catalog.")
    if publication.get("reason"):
        lines.append("Publication issue: " + str(publication["reason"]))
    if repair:
        lines.append(
            f"Repair supervisor: {repair.get('state', 'preparing')}; packets: {repair.get('packets_started', 0)}/"
            f"{repair.get('max_packets', 3)}; model calls: {repair.get('model_calls', 0)}/"
            f"{repair.get('max_model_calls', 40)} | {repair.get('message', '')}"
        )
    lines.extend([
        f"Last useful progress: {report.get('last_progress_utc', 'none')} | GitHub: {publication.get('state', 'pending')}; "
        f"last confirmed: {confirmed.get('time', 'none')}/{confirmed.get('commit', 'none')}; "
        f"lag: {age_seconds(confirmed.get('time')) if confirmed.get('time') else 'not yet published'} seconds",
        f"Profile reads this launch: {report.get('profile_budget', {}).get('read_bytes', 0)} bytes; "
        f"read allowance: {str(report.get('profile_budget', {}).get('limit_bytes', 0)) + ' bytes' if report.get('profile_budget', {}).get('limit_bytes') else 'no total cutoff'}; "
        f"routine model calls: 0; repair model calls: {repair.get('model_calls', 0)}; "
        f"run USD {spending.get('run_usd', 0):.4f}; project USD {spending.get('project_usd', 0):.4f}",
    ])
    print(redact("\n".join(lines)), flush=True)


def read_census_status(state_directory):
    report = load_json(state_directory / "census/latest.json", {})
    if not report:
        return {"state": "not_started", "activity": "No census run has been recorded."}
    lock_path = state_directory / "supervisor.lock"
    held = False
    if lock_path.exists():
        with lock_path.open("rb") as stream:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(stream, fcntl.LOCK_UN)
            except BlockingIOError:
                held = True
    active = load_json(state_directory / "execution/active.json", {}) if held else {}
    census_active = held and active.get("run_id") == report.get("run_id")
    report["supervisor_lock_held"] = census_active
    if not census_active and report.get("state") in {"running", "preparing", "repairing", "finalizing", "publishing"}:
        report["state"] = "interrupted"
        report["activity"] = "The prior census process ended; rerun the launch command to resume saved work."
        report["workers"] = []
    return report


class CensusRun:
    def __init__(self, args, state_directory, identity):
        self.args = args
        self.repository = args.repo.resolve()
        self.state_directory = state_directory
        self.identity = identity
        self.control = state_directory / "census"
        self.execution = state_directory / "execution"
        self.control.mkdir(parents=True, exist_ok=True)
        self.execution.mkdir(parents=True, exist_ok=True)
        self.run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-census-" + uuid.uuid4().hex[:8]
        self.workspace = args.production_root / "census" / state_directory.name / args.snapshot
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.output = self.repository / "census" / args.snapshot
        self.output.mkdir(parents=True, exist_ok=True)
        self.logger = EventLog(self.control / f"{self.run_id}.jsonl", args.console_format == "json")
        self.stop_event = threading.Event()
        self.stop_reason = None
        self.stop_reason_logged = False
        self.monitor_done = threading.Event()
        self.publish_requested = threading.Event()
        self.publication_done = threading.Event()
        self.record_lock = threading.RLock()
        self.local_lock = threading.RLock()
        self.publication_lock = threading.RLock()
        self.publisher = GitPublication(self.repository, state_directory, self.logger, enabled=not args.no_publish, publish_every=1)
        self.repository_synchronized = bool(args.no_publish)
        self.authentication = {}
        self.repair_supervisor = None
        previous = load_json(self.control / "latest.json", {})
        self.previous_checkpoint = ({key: previous.get(key) for key in ("run_id", "updated_utc", "state", "counters")}
                                    if previous.get("snapshot") == args.snapshot else {})
        if not (self.previous_checkpoint.get("counters") or {}).get("sources_total"):
            self.previous_checkpoint = previous.get("previous_checkpoint", self.previous_checkpoint)
        prior_publication = previous.get("publication", {}) if previous.get("snapshot") == args.snapshot else {}
        prior_confirmed = prior_publication.get("last_confirmed", {})
        if not prior_confirmed and prior_publication.get("state") == "published":
            prior_confirmed = prior_publication
        self.publication = {"state": "local_only" if args.no_publish else "pending", "last_confirmed": prior_confirmed}
        self.public_paths = set()
        self.sources = {}
        self.records = {}
        self.workers = {}
        self.analysis_work = None
        self.probe_allowance = {"mode": "finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint",
                                "requested_bytes": int(args.probe_read_mib * 1024 ** 2),
                                "requested_seconds": args.probe_minutes * 60, "requested_samples": args.max_probes,
                                "zero_means": "automatic workload-derived allowance"}
        self.issues = []
        self.stage = "preparation"
        self.state = "preparing"
        self.activity = "Synchronizing the repository and checking the closed collection."
        self.started_utc = utc_now()
        self.last_progress_utc = self.started_utc
        self.started_epoch = time.time()
        self.deadline = time.monotonic() + args.minutes * 60 if args.minutes else None
        self.stages_finished = []
        self.input_revision = None
        self.source_tree_ids = {}
        self.collection = {}
        self.inventory_fixed = False
        self.sequence = 0
        self.capacity = {"admitted_workers": 1, "reason": "Capacity is being measured."}
        self.profile_budget = ByteBudget(int(args.profile_read_gib * 1024 ** 3), self.workspace / "profile-budget.json",
                                         load_json(self.workspace / "profile-budget.json", {}))
        self.final_summary = None
        self.checks_performed = []
        self.plan_id = "census-" + args.snapshot
        self.configuration = {
            "version": VERSION, "snapshot": args.snapshot, "sample_rows": args.sample_rows,
            "sample_bytes": args.sample_bytes, "metadata_max_bytes": int(args.metadata_max_mib * 1024 ** 2),
            "profile_read_limit_bytes": self.profile_budget.limit,
            "probe_read_limit_bytes": int(args.probe_read_mib * 1024 ** 2),
            "probe_seconds": args.probe_minutes * 60, "maximum_probes": args.max_probes,
            "maximum_workers": args.max_workers, "batches": args.batches, "minutes": args.minutes,
            "repair_budget_usd": args.budget_usd, "project_budget_usd": args.project_budget_usd,
            "max_model_calls": args.max_model_calls, "max_repair_packets": args.max_repair_packets,
            "repair_minutes": args.repair_minutes, "reasoning_effort": args.reasoning_effort,
        }

    def request_stop(self, kind, message, **details):
        # Signal handlers call this method; defer filesystem and log writes to
        # ordinary worker/heartbeat execution in cancelled().
        if self.stop_reason is None:
            self.stop_reason = {"kind": kind, "message": message, "requested_utc": utc_now(), **details}
        self.stop_event.set()

    def cancelled(self):
        for path in (self.control / "stop.json", self.execution / "stop.json"):
            if path.exists():
                self.request_stop("stop_file", "A saved stop request was received: " + str(path), path=str(path))
                break
        if self.deadline and time.monotonic() >= self.deadline:
            self.request_stop("deadline", f"Configured run limit reached: {self.args.minutes:g} minutes.",
                              minutes=self.args.minutes, elapsed_seconds=round(time.time() - self.started_epoch, 3))
        if self.stop_event.is_set():
            self.request_stop("unspecified", "The run received a stop request.")
            with self.record_lock:
                should_log = not self.stop_reason_logged
                self.stop_reason_logged = True
            if should_log:
                self.logger("census_stop_requested", **self.stop_reason)
        return self.stop_event.is_set()

    def mark_progress(self, message, **details):
        with self.record_lock:
            stage = details.get("stage")
            if stage in STAGES and stage != self.stage:
                self.stage = stage
                self.publish_requested.set()
            self.activity = redact(message)
            self.last_progress_utc = utc_now()
            if isinstance(details.get("probe_allowance"), dict):
                self.probe_allowance = copy.deepcopy(details["probe_allowance"])
            row = details.get("row")
            if row is not None and int(row) in self.sources:
                self.sources[int(row)]["message"] = redact(message)
            if self.stage in {"C", "D", "E", "F"}:
                self.analysis_work = {
                    "worker_id": "analysis", "row": row,
                    "source": self.sources.get(int(row), {}).get("name", "Whole collection") if row is not None else "Whole collection",
                    "message": redact(message), "operation": details.get("operation", redact(message)),
                    "updated_utc": self.last_progress_utc,
                    **{key: details[key] for key in ("artifact", "done", "total", "unit", "edition") if key in details},
                }
        self.logger("census_activity", message=message, **details)

    def record_issue(self, kind, message, row=None, next_action="Resume after correcting the recorded failure."):
        with self.record_lock:
            issue = {
                "issue_id": f"census-{len(self.issues) + 1:04d}",
                "kind": kind, "row": row, "message": redact(message),
                "next_action": next_action, "updated_utc": utc_now(),
            }
            self.issues.append(issue)
        self.logger("census_issue", task_id=f"row-{row}" if row else "census", message=message, next_action=next_action)
        self.publish_requested.set()
        return issue

    def counters(self):
        records = list(self.sources.values())
        states = Counter(record.get("state", "pending") for record in records)
        data_sources = [record for record in records if record.get("collection_state") != "Excluded from first version"]
        return {
            "sources_total": len(records),
            "data_sources_total": len(data_sources),
            "sources_assessed": sum(states[key] for key in TERMINAL),
            "sources_inventoried": sum(bool(record.get("inventory_complete")) for record in records),
            "sources_profiled": sum(bool(record.get("profile_complete")) for record in data_sources),
            "excluded_dispositions_assessed": sum(record.get("state") in TERMINAL and record.get("collection_state") == "Excluded from first version" for record in records),
            "artifacts_inventoried": sum(record.get("assets_total", 0) for record in records),
            "artifacts_total": sum(record.get("assets_total", 0) for record in records) if self.inventory_fixed else None,
            "inventory_fixed": self.inventory_fixed,
            "assets_profiled": sum(record.get("assets_profiled", 0) for record in records),
            "assets_required": sum(record.get("assets_required", 0) for record in records),
            "assets_pending": sum(record.get("assets_pending", 0) for record in records),
            "products_assessed": sum(record.get("products_profiled", 0) for record in records),
            "products_total": sum(record.get("products_required", record.get("products_total", 0)) for record in records),
            "products_pending": sum(record.get("products_pending", 0) for record in records),
            "tables_described": sum(record.get("tables_described", 0) for record in records),
            "schemas_described": sum(record.get("schemas_described", 0) for record in records),
            "fields_described": sum(record.get("fields_described", 0) for record in records),
            "pending": sum(states[key] for key in ("pending", "inventoried", "profiled")),
            "running": states["running"], "failed": states["failed"], "blocked": states["blocked"],
            "limited": states["complete_with_limitations"],
        }

    def snapshot(self):
        with self.record_lock:
            repair = (self.repair_supervisor.summary() if self.repair_supervisor is not None else {
                "state": "disabled" if self.args.no_development or self.args.budget_usd == 0 else "preparing",
                "message": "Repair supervision initializes after repository and collection checks.",
                "packets_started": 0, "max_packets": self.args.max_repair_packets,
                "model_calls": 0, "max_model_calls": self.args.max_model_calls,
            })
            return {
                "version": VERSION, "run_id": self.run_id, "snapshot": self.args.snapshot,
                "state": self.state, "stage": self.stage, "stage_name": STAGES.get(self.stage, self.stage),
                "started_utc": self.started_utc, "updated_utc": utc_now(), "last_progress_utc": self.last_progress_utc,
                "input_revision": self.input_revision, "checkpoint_sequence": self.sequence,
                "collection_closed": self.collection.get("collection_closed"),
                "collection_counts": self.collection.get("counts", {}),
                "stages_finished": list(self.stages_finished), "counters": self.counters(),
                "sources": copy.deepcopy([{key: value for key, value in source.items() if key != "last_failure"}
                                           for source in self.sources.values()]),
                "workers": copy.deepcopy([*self.workers.values(), *([self.analysis_work] if self.analysis_work else [])]), "activity": self.activity,
                "stop_reason": copy.deepcopy(self.stop_reason), "previous_checkpoint": self.previous_checkpoint,
                "capacity": copy.deepcopy(self.capacity), "profile_budget": self.profile_budget.snapshot(),
                "probe_allowance": copy.deepcopy(self.probe_allowance),
                "active_issues": copy.deepcopy([issue for issue in self.issues if not issue.get("resolved_utc")]),
                "resolved_issue_count": sum(bool(issue.get("resolved_utc")) for issue in self.issues),
                "source_limitation_count": sum(record.get("issue_count", 0) for record in self.sources.values()),
                "publication": copy.deepcopy(self.publication),
                "authentication": copy.deepcopy(self.authentication),
                "model": read_spending(self.state_directory, self.run_id),
                "census_model_calls": repair.get("model_calls", 0), "routine_model_calls": 0,
                "repair": repair, "configuration": self.configuration,
                "log_path": str(self.logger.path),
            }

    def write_local(self):
        with self.local_lock:
            with self.record_lock:
                self.sequence += 1
            report = self.snapshot()
            atomic_json(self.control / "latest.json", report)
            atomic_json(self.control / (self.run_id + ".json"), report)
            summary = {
                "state": self.state, "counts": report["counters"], "tasks": report["sources"],
                "updated_utc": report["updated_utc"], "census": report,
            }
            atomic_json(self.state_directory / "workflows" / self.plan_id / "status.json", summary)
            atomic_json(self.execution / "latest.json", {
                "version": VERSION, "run_id": self.run_id, "state": self.state, "updated_utc": report["updated_utc"],
                "summary": summary, "census": report, "publication": self.publication, "model": report["model"],
            })
            self.profile_budget.save()
            return report

    def heartbeat_loop(self):
        last = 0.0
        while not self.monitor_done.wait(.5):
            self.cancelled()
            if time.monotonic() - last < self.args.shell_seconds:
                continue
            try:
                report = self.write_local()
                print_census_status(report, self.args.console_format == "json")
            except Exception as error:
                self.logger("census_reporting_failure", message=f"{type(error).__name__}: {error}")
            last = time.monotonic()

    def public_documents(self, report):
        counts = report["counters"]
        repair = report.get("repair", {})
        confirmed = report["publication"].get("last_confirmed", {})
        lines = [
            "# SubstanceNet census progress", "",
            f"Updated (UTC): {report['updated_utc']}",
            f"State: **{report['state']}**. Stage: **{report['stage']} — {report['stage_name']}**.",
            f"Snapshot: {self.args.snapshot}. Run: {self.run_id}.", "",
            f"Sources fully assessed: **{counts['sources_assessed']}/{counts['sources_total']}**. "
            f"Inventoried: {counts['sources_inventoried']}/{counts['sources_total']}. "
            f"Data-bearing sources profiled: {counts['sources_profiled']}/{counts['data_sources_total']}.",
            f"Artifacts inventoried: {counts['artifacts_inventoried']}"
            + (f"/{counts['artifacts_total']}." if self.inventory_fixed else "; total not yet fixed."),
            f"Tables described: {counts['tables_described']}; schemas: {counts['schemas_described']}; "
            f"field definitions: {counts['fields_described']}; finished stages: {len(self.stages_finished)}/6.",
            f"Native evidence: {counts['assets_profiled']}/{counts['assets_required']} applicable artifacts; "
            f"products {counts['products_assessed']}/{counts['products_total']}; "
            f"unfinished artifacts {counts['assets_pending']}; unfinished products {counts['products_pending']}.",
            f"Failed: {counts['failed']}; blocked: {counts['blocked']}; pending: {counts['pending']}; limited: {counts['limited']}.", "",
            "Current activity: " + markdown_value(report["activity"], 1000),
            "Stop reason: " + markdown_value((report.get("stop_reason") or {}).get("message", "none"), 1000),
            f"Repair supervisor: **{markdown_value(repair.get('state', 'preparing'))}**; "
            f"packets {repair.get('packets_started', 0)}/{repair.get('max_packets', 3)}; "
            f"model calls {repair.get('model_calls', 0)}/{repair.get('max_model_calls', 40)}. "
            + markdown_value(repair.get("message", ""), 1500),
            *(["Retained previous checkpoint (awaiting input validation): " + markdown_value(
                report.get("previous_checkpoint", {}).get("counters", {}), 1000)]
              if not counts["sources_total"] and report.get("previous_checkpoint") else []),
            "Last useful progress (UTC): " + str(report["last_progress_utc"]),
            f"Workers: {len(report['workers'])}/{report['capacity'].get('admitted_workers', 0)}. "
            + str(report["capacity"].get("reason", "")), "",
            "## Active workers", "",
            "| Worker | Source | Artifact | Operation | Progress |",
            "|---|---|---|---|---|",
        ]
        for worker in report["workers"]:
            local = f"{worker.get('done', '?')}/{worker.get('total', '?')} {worker.get('unit', '')}"
            lines.append("| " + " | ".join(markdown_value(item) for item in (
                worker.get("worker_id"), f"{worker.get('row', '')} {worker.get('source', '')}",
                worker.get("artifact", ""), worker.get("operation") or worker.get("message", ""), local)) + " |")
        if not report["workers"]:
            lines.append("| — | — | — | " + markdown_value(report["activity"]) + " | — |")
        lines += ["", "## Issues and next actions", ""]
        if report["active_issues"]:
            for issue in report["active_issues"]:
                lines.append(f"- **{issue['issue_id']}**: {markdown_value(issue['message'], 1500)} "
                             f"Next: {markdown_value(issue['next_action'], 800)}")
        else:
            lines.append("No active execution issues. Source limitations are retained in the source table and catalogs.")
        lines += ["", "## Whole-source progress", "",
                  "| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |",
                  "|---:|---|---|---|---|---|---:|---:|---|"]
        for source in sorted(report["sources"], key=lambda record: record["row"]):
            lines.append("| " + " | ".join(markdown_value(item) for item in (
                source["row"], source["name"], source["collection_state"], source["state"],
                "done" if source.get("inventory_complete") else "pending",
                "done" if source.get("profile_complete") else "pending", source.get("assets_total", 0),
                source.get("fields_described", 0), source.get("message") or source.get("limitation", ""))) + " |")
        lines += ["", "## Publication and resources", "",
                  f"Current publication state: {report['publication'].get('state', 'pending')}.",
                  f"Last confirmed remote checkpoint before this report: {confirmed.get('commit', 'none')} "
                  f"at {confirmed.get('time', 'none')}.",
                  "Any local checkpoint newer than that confirmation is pending until a successful push.",
                  f"Publication issue: {markdown_value(report['publication'].get('reason', 'none'), 1200)}.",
                  "Git authentication route: " + markdown_value(report.get("authentication", {}).get("mode", "unknown"))
                  + "; environment source: " + markdown_value(report.get("authentication", {}).get("credential_environment") or "none")
                  + "; push preflight: " + ("passed" if report.get("authentication", {}).get("authentication_verified") else "not verified") + ".",
                  f"Profile allowance: {str(report['profile_budget']['limit_bytes']) + ' bytes this launch' if report['profile_budget']['limit_bytes'] else 'no total cutoff'}. "
                  f"Reported profile reads: {report['profile_budget']['read_bytes']} bytes.",
                  "Representation measurement allowance: " + markdown_value(report.get("probe_allowance", {}), 2000),
                  f"Routine census model calls: 0; repair model calls: {repair.get('model_calls', 0)}. "
                  f"Run estimate: USD {report['model'].get('run_usd', 0):.4f}. "
                  f"Cumulative project estimate: USD {report['model'].get('project_usd', 0):.4f}.", ""]
        write_text(self.output / "PROGRESS.md", "\n".join(lines))
        atomic_json(self.output / "progress.json", report)
        relative = self.output.relative_to(self.repository).as_posix()
        block = "\n".join([
            STATUS_BEGIN, "## Current census", "",
            f"Updated (UTC): {report['updated_utc']}",
            f"State: **{report['state']}**. Stage: **{report['stage']} — {report['stage_name']}**.",
            f"Sources assessed: **{counts['sources_assessed']}/{counts['sources_total']}**; "
            f"inventoried: {counts['sources_inventoried']}/{counts['sources_total']}; "
            f"data-bearing sources profiled: {counts['sources_profiled']}/{counts['data_sources_total']}.",
            f"Failed: {counts['failed']}; blocked: {counts['blocked']}; "
            f"finished stages: {len(self.stages_finished)}/6.",
            f"Native evidence: {counts['assets_profiled']}/{counts['assets_required']} applicable artifacts; "
            f"products {counts['products_assessed']}/{counts['products_total']}; unfinished artifacts {counts['assets_pending']}.",
            "Current work: " + markdown_value(report["activity"], 1000),
            f"Active workers: {len(report['workers'])}/{report['capacity'].get('admitted_workers', 0)}. "
            f"Last useful progress: {report['last_progress_utc']}.",
            f"Repair supervisor: {markdown_value(repair.get('state', 'preparing'))}; "
            f"packets {repair.get('packets_started', 0)}/{repair.get('max_packets', 3)}; "
            f"model calls {repair.get('model_calls', 0)}/{repair.get('max_model_calls', 40)}. "
            + markdown_value(repair.get("message", ""), 700),
            f"GitHub: {report['publication'].get('state', 'pending')}; "
            f"last confirmed checkpoint before this report: {confirmed.get('commit', 'none')} at {confirmed.get('time', 'none')}.",
            f"[Current work, every source and issues]({relative}/PROGRESS.md) · "
            f"[Census report]({relative}/REPORT.md) · [Machine-readable progress]({relative}/progress.json)",
            "Collection remains closed; its recorded dispositions below are unchanged.",
            STATUS_END,
        ])
        status_path = self.repository / "STATUS.md"
        old = status_path.read_text(encoding="utf-8") if status_path.exists() else "# SubstanceNet status\n"
        if STATUS_BEGIN in old and STATUS_END in old:
            start = old.index(STATUS_BEGIN)
            end = old.index(STATUS_END, start) + len(STATUS_END)
            updated = old[:start] + block + old[end:]
        else:
            heading, separator, tail = old.partition("\n")
            updated = heading + "\n\n" + block + "\n\n" + tail if separator else old + "\n\n" + block + "\n"
        write_text(status_path, updated)
        progress_path = self.repository / "collection_records/PROGRESS.md"
        if progress_path.exists():
            text = progress_path.read_text(encoding="utf-8")
            marker = "<!-- census-reference -->"
            link = f"{marker}\nCensus: [current progress](../{relative}/PROGRESS.md) and [report](../{relative}/REPORT.md).\n"
            if marker not in text:
                write_text(progress_path, text.rstrip() + "\n\n" + link)
        with self.record_lock:
            self.public_paths.update({"STATUS.md", f"{relative}/PROGRESS.md", f"{relative}/progress.json"})
            if progress_path.exists():
                self.public_paths.add("collection_records/PROGRESS.md")
        report_path = self.output / "REPORT.md"
        placeholder = "The census is running. This file will be replaced by the completed findings."
        if not report_path.exists() or placeholder in report_path.read_text(encoding="utf-8")[:300]:
            write_text(self.output / "REPORT.md", "# SubstanceNet census\n\n"
                       "Census findings are not complete. Current execution and publication state are recorded in the progress report.\n\n"
                       "[Current work, progress and issues](PROGRESS.md).\n")
            with self.record_lock:
                self.public_paths.add(f"{relative}/REPORT.md")

    def publish(self, final=False):
        with self.publication_lock:
            report = self.write_local()
            if not self.repository_synchronized:
                self.publication.update(state="pending", reason="Repository synchronization is incomplete; public files are preserved until it succeeds.")
                self.write_local()
                return False
            self.public_documents(report)
            if self.args.no_publish:
                self.publication["state"] = "local_only"
                self.write_local()
                return True
            with self.record_lock:
                self.publication["state"] = "publishing"
                paths = sorted(self.public_paths)
            try:
                result = self.publisher.checkpoint(paths, "record " + ("final " if final else "") + "census progress", force=True)
                if result.get("state") == "unchanged":
                    result = self.publisher.push()
            except Exception as error:
                result = {"state": "pending", "reason": redact(f"{type(error).__name__}: {error}"), "time": utc_now()}
                self.logger("census_publication_failure", message=result["reason"], traceback=redact(traceback.format_exc()))
            with self.record_lock:
                confirmed = self.publication.get("last_confirmed", {})
                if result.get("state") == "published":
                    confirmed = {**result, "checkpoint_sequence": report["checkpoint_sequence"]}
                self.publication = {**result, "last_confirmed": confirmed}
            self.write_local()
            return result.get("state") == "published"

    def publication_loop(self):
        last_attempt = 0.0
        while not self.publication_done.is_set():
            self.publish_requested.wait(timeout=1)
            if self.publication_done.is_set():
                break
            now = time.monotonic()
            requested = self.publish_requested.is_set()
            if not requested and now - last_attempt < self.args.github_seconds:
                continue
            if now - last_attempt < 5:
                self.publication_done.wait(min(1, 5 - (now - last_attempt)))
                continue
            if self.publication.get("state") == "pending" and self.publication.get("reason") and now - last_attempt < min(60, self.args.github_seconds):
                self.publication_done.wait(1)
                continue
            self.publish_requested.clear()
            try:
                self.publish()
            except Exception as error:
                self.logger("census_reporting_failure", message=f"GitHub checkpoint: {type(error).__name__}: {error}")
            last_attempt = time.monotonic()

    def select_workers(self):
        capacity = probe_capacity(self.repository, self.state_directory, self.workspace)
        cpu = capacity.get("effective_cpu_count")
        available = capacity.get("memory_available_bytes")
        cpu_limit = max(1, math.floor(cpu)) if cpu is not None else 1
        # Streaming readers retain source catalogs. This is scheduling admission,
        # not a substitute for completing any source's native evidence.
        memory_limit = max(0, int((available - 768 * 1024 ** 2) // (384 * 1024 ** 2))) if available is not None else 1
        requested = self.args.max_workers if self.args.workers == "auto" else self.args.workers
        admitted = min(requested, self.args.max_workers, cpu_limit, memory_limit)
        free = shutil.disk_usage(self.workspace).free
        if free < self.args.reserve_gb * 1_000_000_000:
            admitted = 0
        reason = (
            f"Requested {requested}; CPU limit {cpu_limit}; RAM admission {memory_limit}; "
            f"available RAM {available if available is not None else 'unknown'} bytes; production free {free} bytes."
        )
        self.capacity = {**capacity, "admitted_workers": admitted, "reason": reason}
        if admitted < 1:
            raise RuntimeError("No census worker can be admitted: " + reason)
        return admitted

    def source_signature(self, source, stage):
        manifest = self.repository / "snapshots" / self.args.snapshot / f"row_{source['row']:02d}" / "manifest.json"
        digest = hashlib.sha256(manifest.read_bytes()).hexdigest() if manifest.is_file() else None
        row = source["row"]
        if row not in self.source_tree_ids:
            relative = f"snapshots/{self.args.snapshot}/row_{row:02d}"
            tree = subprocess.run(
                ["git", "-C", str(self.repository), "rev-parse", "--verify", f"{self.input_revision}:{relative}"],
                text=True, capture_output=True, timeout=30,
            )
            self.source_tree_ids[row] = tree.stdout.strip() if tree.returncode == 0 else None
        profile_keys = ("sample_rows", "sample_bytes")
        relevant_configuration = {key: self.configuration[key] for key in profile_keys} if stage == "B" else {}
        if stage == "B":
            relevant_configuration["evidence_version"] = NATIVE_EVIDENCE_VERSION
        identity = {"version": SOURCE_CHECKPOINT_VERSION, "snapshot": self.args.snapshot, "source": source, "stage": stage,
                    "manifest_metadata_sha256": digest, "registered_source_tree": self.source_tree_ids[row],
                    "configuration": relevant_configuration}
        return hashlib.sha256(json.dumps(identity, sort_keys=True, default=str).encode()).hexdigest()

    def source_worker(self, source, stage, worker_id):
        from substancenet_census_inventory import inventory_source, profile_source
        row = source["row"]
        workspace = self.workspace / f"row_{row:02d}"
        receipt_path = workspace / ("inventory.json" if stage == "A" else "profile.json")
        with self.record_lock:
            self.sources[row]["state"] = "running"
            self.workers[worker_id] = {"worker_id": worker_id, "row": row, "source": source["name"], "operation": STAGES[stage]}

        def emit(message, **details):
            if self.cancelled():
                raise InterruptedError("Census stop requested; completed receipts are retained.")
            with self.record_lock:
                active = self.workers.get(worker_id, {})
                active.update({key: value for key, value in details.items()
                               if key in {"artifact", "operation", "done", "total", "unit", "edition"}})
                active["message"] = redact(message)
                active["updated_utc"] = utc_now()
                self.sources[row]["message"] = redact(message)
                if stage == "B" and details.get("unit") == "assets" and str(details.get("operation", "")).startswith("native"):
                    if isinstance(details.get("done"), int) and isinstance(details.get("total"), int):
                        self.sources[row].update(assets_profiled=details["done"], assets_required=details["total"],
                                                 assets_pending=max(0, details["total"] - details["done"]))
                self.last_progress_utc = utc_now()
            # Per-file events are logged, while console traffic is bounded.
            now = time.monotonic()
            if now - active.get("_last_console", 0) >= 10:
                active["_last_console"] = now
                self.logger("census_source_activity", task_id=f"row-{row:02d}", message=message)

        self.logger("census_source_started", task_id=f"row-{row:02d}", message=source["name"] + ": " + STAGES[stage])
        try:
            if self.cancelled():
                raise InterruptedError("Census stopped before this source.")
            workspace.mkdir(parents=True, exist_ok=True)
            signature = self.source_signature(source, stage)
            saved = load_json(receipt_path, {})
            evidence = saved.get("record", {}).get("evidence_completion", {})
            incomplete_inventory = stage == "A" and any(
                item.get("kind") == "representation" and re.search(
                    r"Metadata exceeds|structural-node allowance|decoded read allowance", str(item.get("message", "")))
                for item in saved.get("record", {}).get("issues", []))
            compatible_evidence = ((stage == "A" and not incomplete_inventory)
                                   or (stage == "B" and native_evidence_complete(evidence)))
            if saved.get("signature") == signature and saved.get("completed") and compatible_evidence:
                record = saved["record"]
                emit("Reusing completed " + ("inventory" if stage == "A" else "native profile") + " receipt")
            else:
                if stage == "B" and saved:
                    emit("Resuming native evidence; retaining valid artifact profiles and reopening incomplete evidence.")
                reader = (self.repair_supervisor.reader_for(source, stage) if self.repair_supervisor is not None
                          else inventory_source if stage == "A" else profile_source)
                if stage == "A":
                    record = reader(self.repository, self.args.snapshot, source,
                                    self.args.production_root, workspace, emit, self.cancelled)
                else:
                    options = {
                        "sample_rows": self.args.sample_rows, "sample_bytes": self.args.sample_bytes,
                        "metadata_max_bytes": int(self.args.metadata_max_mib * 1024 ** 2),
                        "probe_budget": self.profile_budget, "parquet_interpreter": self.parquet_python(),
                    }
                    # The inventory is the immutable input to each B attempt.
                    # A partial profile contains last attempt's error entries;
                    # feeding it back would make a repaired error permanent.
                    inventory_receipt = load_json(workspace / "inventory.json", {})
                    inventory_record = inventory_receipt.get("record")
                    if not inventory_receipt.get("completed") or not isinstance(inventory_record, dict):
                        raise RuntimeError("Native profiling requires the completed inventory receipt for this source.")
                    record = reader(self.repository, self.args.snapshot, inventory_record,
                                    workspace, options, emit, self.cancelled)
                evidence = record.get("evidence_completion", {})
                execution_issues = [item for item in record.get("issues", [])
                                    if item.get("kind") == "execution" and item.get("severity", "error") in {"error", "fatal"}]
                completed = not execution_issues and (stage == "A" or native_evidence_complete(evidence))
                # Partial source records retain obtained tables, fields and
                # exact unfinished work. A failed reader must not erase them.
                atomic_json(receipt_path, {"signature": signature, "completed": completed, "updated_utc": utc_now(),
                                           "reader_revision": VERSION, "record": record})
            metrics = record.get("metrics", {})
            evidence = record.get("evidence_completion", {})
            execution_issues = [item for item in record.get("issues", [])
                                if item.get("kind") == "execution" and item.get("severity", "error") in {"error", "fatal"}]
            complete = not execution_issues and (stage == "A" or native_evidence_complete(evidence))
            with self.record_lock:
                self.records[row] = record
                target = self.sources[row]
                target.update(
                    state=("inventoried" if stage == "A" else "profiled") if complete else "pending",
                    inventory_complete=complete if stage == "A" else target.get("inventory_complete", False),
                    assets_total=len(record.get("assets", [])),
                    products_total=len(record.get("products", [])),
                    issue_count=len(record.get("issues", [])),
                    message=("Inventory complete." if stage == "A" else "Native evidence complete; shared analysis pending.")
                            if complete else "Native evidence remains unfinished; obtained results are retained.",
                )
                if stage == "A":
                    product_ids = {asset.get("product_id") for asset in record.get("assets", [])
                                   if asset.get("acquired", True) and asset.get("role") not in {"metadata", "documentation", "transport_part"}}
                    target.update(assets_required=len(record.get("assets", [])), assets_pending=len(record.get("assets", [])),
                                  products_required=len(product_ids), products_pending=len(product_ids))
                if stage == "B":
                    target.update(
                        profile_complete=complete, assets_profiled=evidence.get("assets_complete", 0),
                        assets_required=evidence.get("assets_required", 0), assets_pending=evidence.get("assets_pending", 0),
                        products_profiled=evidence.get("products_complete", 0), products_required=evidence.get("products_required", 0),
                        products_pending=evidence.get("products_pending", 0),
                        tables_described=len(record.get("tables", [])), schemas_described=len(record.get("schemas", [])),
                        fields_described=len(record.get("fields", [])),
                    )
                    if not target["fields_described"]:
                        target["fields_described"] = sum(len(item.get("fields", [])) for item in record.get("schemas", []))
                if complete:
                    target.pop("last_failure", None)
                    for issue in self.issues:
                        if issue.get("row") == row and issue.get("kind") in {"execution", "resource"} and not issue.get("resolved_utc"):
                            issue.update(resolved_utc=utc_now(), resolution="The source operation completed successfully on retry.")
            if execution_issues:
                raise RuntimeError("; ".join(
                    str(item.get("message")) + " | affected evidence: " + ", ".join(map(str, item.get("evidence", [])))
                    for item in execution_issues[:3]))
            if not complete:
                reasons = evidence.get("pending", [])
                resource_only = bool(reasons) and all(item.get("kind") == "resource" for item in reasons)
                message = f"{evidence.get('assets_pending', 0)} applicable artifacts still need native evidence. "
                message += "; ".join(str(item.get("reason", item.get("message", ""))) for item in reasons[:3])
                if not resource_only:
                    raise RuntimeError(message or "Native evidence completion contract is absent.")
                self.record_issue("resource", message, row,
                                  next_action="Resume with the same command for a fresh per-launch allowance, or use --profile-read-gib 0. Completed artifacts are retained.")
                self.logger("census_source_pending", task_id=f"row-{row:02d}", message=message)
                return
            self.logger("census_source_completed", task_id=f"row-{row:02d}", message=source["name"] + ": " + STAGES[stage])
        except InterruptedError:
            with self.record_lock:
                self.sources[row].update(state="pending", message="Stopped; completed artifact receipts are preserved.")
        except Exception as error:
            location = traceback.extract_tb(error.__traceback__)[-1]
            message = f"{type(error).__name__}: {error} at {Path(location.filename).name}:{location.lineno} ({location.name})"
            with self.record_lock:
                self.sources[row].update(state="failed", message=redact(message), last_failure={
                    "stage": stage, "message": redact(message), "traceback": redact(traceback.format_exc())[-12000:],
                    "evidence": [reference for item in self.records.get(row, {}).get("issues", [])
                                 if item.get("kind") == "execution" for reference in item.get("evidence", [])],
                })
            self.record_issue("execution", message, row, next_action=(
                "The repair supervisor will assess this failure after the current source pass; independent work continues."
                if not self.args.no_development and self.args.budget_usd > 0 and not self.args.no_publish
                else "Correct the recorded failure and resume; completed work is retained."))
            self.logger("census_source_failed", task_id=f"row-{row:02d}", message=message, traceback=redact(traceback.format_exc()))
        finally:
            with self.record_lock:
                self.workers.pop(worker_id, None)
            self.write_local()

    def run_stage(self, sources, stage):
        self.stage = stage
        self.state = "running"
        self.mark_progress(f"Starting {STAGES[stage]} for {len(sources)} sources.")
        self.publish_requested.set()
        if not sources:
            return
        worker_count = self.select_workers()
        # Each medium batch contains several sources. Threads persist across batches.
        batch_count = min(max(1, self.args.batches), len(sources))
        batches = [sources[index::batch_count] for index in range(batch_count)]

        def run_batch(index, batch):
            worker_id = f"{stage}-{index + 1:02d}"
            for source in batch:
                if self.cancelled():
                    break
                self.source_worker(source, stage, worker_id)
            self.publish_requested.set()

        with ThreadPoolExecutor(max_workers=worker_count, thread_name_prefix="census") as executor:
            futures = [executor.submit(run_batch, index, batch) for index, batch in enumerate(batches)]
            for future in as_completed(futures):
                future.result()
                self.cancelled()
        completion_field = "inventory_complete" if stage == "A" else "profile_complete"
        stage_complete = bool(self.sources) and all(record.get(completion_field) for record in self.sources.values())
        if not self.cancelled() and stage_complete and stage not in self.stages_finished:
            self.stages_finished.append(stage)
        if stage == "A":
            self.inventory_fixed = stage_complete and not self.cancelled()
        self.write_local()
        self.publish_requested.set()

    def repair_source_stage(self, sources, stage):
        """Repair and retry failed source operations after their worker pool drains."""
        self.run_stage(sources, stage)
        if self.repair_supervisor is None:
            return
        while not self.cancelled():
            retry_sources = self.repair_supervisor.repair_sources(sources, stage)
            if not retry_sources:
                break
            self.state = "running"
            self.mark_progress(f"Retrying {len(retry_sources)} sources with the tested census repair.", stage=stage)
            self.run_stage(retry_sources, stage)
            self.repair_supervisor.after_retry(retry_sources, stage)
        if not self.cancelled():
            self.state = "running"
        unresolved = {source["row"] for source in sources if self.sources[source["row"]].get("state") == "failed"}
        if unresolved:
            message = self.repair_supervisor.summary().get("message", "The recorded repair limit or unresolved cause needs attention.")
            with self.record_lock:
                for issue in self.issues:
                    if issue.get("row") in unresolved and not issue.get("resolved_utc"):
                        issue["next_action"] = message
        self.write_local()
        self.publish_requested.set()

    def parquet_python(self):
        candidate = Path.home() / "substancenet-parquet/bin/python"
        return str(candidate) if candidate.is_file() else sys.executable

    def run_context(self):
        return {
            "version": VERSION, "run_id": self.run_id, "input_revision": self.input_revision,
            "updated_utc": utc_now(), "configuration": self.configuration,
            "selected_sources_total": len(self.sources), "selected_source_rows": sorted(self.sources),
            "source_failures": [{"row": row, "state": source["state"], "message": source.get("message", "")}
                                for row, source in self.sources.items() if source["state"] in {"failed", "blocked", "pending"}],
            "source_completion": {str(row): {key: source.get(key) for key in (
                "inventory_complete", "profile_complete", "state", "assets_required", "assets_profiled",
                "assets_pending", "products_required", "products_profiled", "products_pending")}
                                  for row, source in self.sources.items()},
            "collection_closeout": self.collection,
            "profile_budget": self.profile_budget.snapshot(), "physical_footprint": self.capacity,
            "repair": self.repair_supervisor.summary() if self.repair_supervisor is not None else {},
            "probe_configuration": {
                "max_bytes": int(self.args.probe_read_mib * 1024 ** 2),
                "per_file_bytes": 16 * 1024 ** 2, "max_records": 10000,
                "max_samples": self.args.max_probes, "max_seconds": self.args.probe_minutes * 60,
                "temporary_directory": str(self.workspace / "representation-probes"),
                "python": self.parquet_python(),
                "reserve_bytes": int(self.args.reserve_gb * 1_000_000_000),
            },
        }

    def analysis_operation(self, name, records):
        """Retry technical synthesis/measurement failures with the same repair budget."""
        import substancenet_census_analysis
        while not self.cancelled():
            self.withhold_analysis_outputs()
            operation = (self.repair_supervisor.analysis_for(name) if self.repair_supervisor is not None
                         else getattr(substancenet_census_analysis, name))
            try:
                result = operation(self.repository, self.args.snapshot, records, self.output,
                                   self.run_context(), self.mark_progress, self.cancelled)
                repairable = result.get("repairable_issues", [])
                if not repairable:
                    if self.repair_supervisor is not None:
                        self.repair_supervisor.after_analysis(True)
                    self.analysis_work = None
                    return result
                self.register_outputs(result)
                if self.repair_supervisor is not None:
                    self.repair_supervisor.after_analysis(False)
                error = RuntimeError("; ".join(str(item.get("message", item)) for item in repairable[:3]))
                diagnostic = {"stage": self.stage, "message": str(error), "traceback": "",
                              "evidence": [str(path) for item in repairable for path in item.get("evidence", [])]}
                if self.repair_supervisor is None or not self.repair_supervisor.repair_analysis(diagnostic):
                    self.analysis_work = None
                    return result
            except InterruptedError:
                raise
            except Exception as error:
                if self.repair_supervisor is not None:
                    self.repair_supervisor.after_analysis(False)
                diagnostic = {"stage": self.stage, "message": f"{type(error).__name__}: {error}",
                              "traceback": redact(traceback.format_exc())[-12000:],
                              "evidence": [str(self.output / "MEASUREMENT_ALLOWANCE.json"), str(self.output / "MANIFEST.json")]}
                if self.repair_supervisor is None or not self.repair_supervisor.repair_analysis(diagnostic):
                    raise
            self.state = "running"
            self.mark_progress("Retrying census analysis with the verified correction; completed measurements are retained.", stage=self.stage)
        raise InterruptedError("Census analysis stopped; saved evidence is retained.")

    def register_outputs(self, result):
        paths = result.get("output_paths", [])
        with self.record_lock:
            for path in paths:
                candidate = Path(path)
                if candidate.is_absolute():
                    candidate = candidate.resolve().relative_to(self.repository)
                if ".." in candidate.parts:
                    raise ValueError("Analysis output escapes the census directory: " + str(path))
                absolute = (self.repository / candidate).resolve()
                absolute.relative_to(self.output.resolve())
                if not absolute.is_file():
                    raise ValueError("Analysis declared a missing output: " + str(path))
                self.public_paths.add(candidate.as_posix())

    def withhold_analysis_outputs(self):
        """Publish live status while the analysis writer replaces its catalog set."""
        prefix = self.output.relative_to(self.repository).as_posix() + "/"
        live_paths = {prefix + "PROGRESS.md", prefix + "progress.json"}
        # Wait for an existing commit to finish before the writer changes files.
        with self.publication_lock:
            with self.record_lock:
                self.public_paths.difference_update({path for path in self.public_paths
                                                     if path.startswith(prefix) and path not in live_paths})

    def write_run_report(self):
        report = self.snapshot()
        path = self.repository / "results" / f"{self.run_id}-census.md"
        relative = self.output.relative_to(self.repository).as_posix()
        lines = [
            "# SubstanceNet census run", "", f"- Run: {self.run_id}", f"- State: {self.state}",
            f"- Snapshot: {self.args.snapshot}", f"- Input revision: {self.input_revision}",
            f"- Started: {self.started_utc}", f"- Updated: {report['updated_utc']}",
            f"- Sources assessed: {report['counters']['sources_assessed']}/{report['counters']['sources_total']}",
            f"- Stages completed: {', '.join(self.stages_finished) or 'none'}",
            "- Routine model calls: 0",
            f"- Repair model calls: {report.get('repair', {}).get('model_calls', 0)}",
            f"- Repair supervisor: {report.get('repair', {}).get('state', 'not initialized')}",
            f"- Run model estimate: USD {report['model'].get('run_usd', 0):.4f}",
            f"- Project model estimate: USD {report['model'].get('project_usd', 0):.4f}", "",
            f"[Census findings](../{relative}/REPORT.md) · [Source progress and issues](../{relative}/PROGRESS.md)", "",
            "## Verification performed", "",
            *(["- " + item for item in self.checks_performed] or ["No launch precondition check completed."]),
            "Completed source receipts are reused only when their input/configuration signature matches. "
            "Catalog consistency results, when generated, are recorded in the census manifest. "
            "No source payload redownload, historical-version comparison or broad validation suite was requested.", "",
            "## Issues", "",
        ]
        lines += [f"- {markdown_value(issue['message'], 2000)} Next: {markdown_value(issue['next_action'], 1000)}"
                  for issue in self.issues if not issue.get("resolved_utc")] or ["No active execution issues."]
        if report.get("resolved_issue_count"):
            lines += [f"Resolved during this run: {report['resolved_issue_count']} execution issues; detailed events remain in the run log."]
        lines += ["", "## Resume", "",
                  "Rerun the documented census launch command with the same snapshot and production root. "
                  "Completed source and artifact receipts are retained. Final publication must succeed before a normal completion exit.", ""]
        write_text(path, "\n".join(lines))
        self.public_paths.add(path.relative_to(self.repository).as_posix())

    def execute(self):
        from substancenet_census_inventory import discover_sources

        self.write_local()
        atomic_json(self.execution / "active.json", {
            "run_id": self.run_id, "pid": os.getpid(), "phase": "census",
            "started_epoch": self.started_epoch, "started_utc": self.started_utc,
            "plan_id": self.plan_id, "log_path": str(self.logger.path),
        })
        heartbeat = threading.Thread(target=self.heartbeat_loop, name="census-heartbeat", daemon=True)
        heartbeat.start()
        publication_thread = None
        try:
            if not self.args.no_publish:
                synchronize_census_repository(self.publisher, self.args.snapshot)
                self.repository_synchronized = True
                try:
                    self.publisher.git("push", "--dry-run", "origin", "HEAD:main", timeout=120)
                except Exception as error:
                    raise RuntimeError(
                        "Git publication check failed before census work. Use the existing authenticated Git setup "
                        "or export the existing repository token as SUBSTANCENET_RELEASE_TOKEN, GITHUB_TOKEN, GH_TOKEN or GITHUB_API_TOKEN. "
                        "No credential values need to be printed or pasted. " + str(error)
                    ) from error
                self.authentication["authentication_verified"] = True
                self.authentication["verified_utc"] = utc_now()
                self.logger("census_git_access_verified", message="GitHub dry-run push passed; publication access is available.")
                self.checks_performed.append("Git publication authentication and dry-run push passed before census work.")
            self.input_revision = current_revision(self.repository)
            self.collection = load_json(self.repository / "collection_records/execution/collection-closeout.json", {})
            if not self.collection.get("collection_closed") or self.collection.get("remaining_rows"):
                raise RuntimeError("The saved collection is not closed. See collection_records/execution/collection-closeout.json; no collection was launched.")
            if self.collection.get("snapshot") != self.args.snapshot:
                raise ValueError("The collection closeout belongs to a different snapshot.")
            self.checks_performed.append("Saved collection closure and snapshot identity passed.")
            sources = discover_sources(self.repository, self.args.snapshot)
            expected = self.collection.get("counts", {}).get("selected")
            if not sources or len({source["row"] for source in sources}) != len(sources):
                raise ValueError("The selected-source inventory is empty or contains duplicate rows.")
            if expected is not None and len(sources) != expected:
                raise ValueError(f"Source denominator mismatch: inventory {len(sources)}, collection closeout {expected}.")
            self.checks_performed.append(f"Selected-source denominator and unique row identities passed: {len(sources)} sources.")
            for source in sources:
                source.setdefault("name", source.get("source", f"row {source['row']}"))
                self.sources[source["row"]] = {
                    "row": source["row"], "name": source["name"], "collection_state": source.get("collection_state", "unknown"),
                    "limitation": source.get("limitation", ""), "state": "pending",
                    "inventory_complete": False, "profile_complete": False,
                }
            self.select_workers()
            from substancenet_census_repair import CensusRepairSupervisor
            self.repair_supervisor = CensusRepairSupervisor(self)
            publication_thread = threading.Thread(target=self.publication_loop, name="census-publication", daemon=True)
            publication_thread.start()
            self.publish_requested.set()
            self.repair_source_stage(sources, "A")
            if not self.cancelled():
                available = [source for source in sources if self.sources[source["row"]].get("inventory_complete")]
                self.repair_source_stage(available, "B")
            if not self.cancelled():
                usable = [record for row, record in sorted(self.records.items())]
                profiles_cover_all_sources = bool(self.sources) and all(source.get("profile_complete") for source in self.sources.values())
                self.stage = "C"
                self.mark_progress("Building relationships and publishing the metadata checkpoint.", stage="C")
                self.withhold_analysis_outputs()
                metadata = self.analysis_operation("write_metadata_checkpoint", usable)
                self.register_outputs(metadata)
                if profiles_cover_all_sources and metadata.get("state") in TERMINAL and "C" not in self.stages_finished:
                    self.stages_finished.append("C")
                self.publish()
                if self.cancelled():
                    raise InterruptedError("Census stopped at the metadata checkpoint.")
                self.withhold_analysis_outputs()
                self.final_summary = self.analysis_operation("synthesize", usable)
                # Publish diagnostic partial outputs too; their report/manifest
                # must retain the failure or incomplete-source state.
                self.register_outputs(self.final_summary)
                declared_outputs = {str(Path(path).resolve()) if Path(path).is_absolute()
                                    else str((self.repository / path).resolve())
                                    for path in self.final_summary.get("output_paths", [])}
                for name in ("REPORT.md", "MANIFEST.json"):
                    expected_output = (self.output / name).resolve()
                    if str(expected_output) not in declared_outputs or not expected_output.is_file():
                        raise RuntimeError("Census analysis did not produce the required " + name)
                completed_analysis_stages = self.final_summary.get("stages_complete", [])
                if profiles_cover_all_sources:
                    for stage in completed_analysis_stages:
                        if stage in {"C", "D", "E", "F"} and stage not in self.stages_finished:
                            self.stages_finished.append(stage)
                assessed_rows = set(self.final_summary.get("assessed_source_rows", []))
                for row, record in self.records.items():
                    if not self.sources[row].get("profile_complete"):
                        continue
                    if row not in assessed_rows:
                        self.sources[row].update(state="blocked", message="Source profile retained; analysis assessment is unfinished.")
                        continue
                    limited = bool(record.get("issues") or record.get("limitation")
                                   or record.get("collection_state") == "Complete with limitations")
                    self.sources[row]["state"] = "complete_with_limitations" if limited else "complete"
                    self.sources[row]["message"] = "Census assessment complete" + ("; limitations recorded." if limited else ".")
                unfinished = [source["row"] for source in self.sources.values() if source["state"] not in TERMINAL]
                if unfinished or self.final_summary.get("state") not in TERMINAL or len(self.stages_finished) != 6:
                    if any(source.get("state") == "failed" for source in self.sources.values()) or self.final_summary.get("state") == "failed":
                        self.state = "failed"
                    elif self.profile_budget.exhausted or self.final_summary.get("state") == "paused":
                        self.state = "paused"
                    else:
                        self.state = "blocked"
                    message = ("Census source assessments remain unfinished for rows: " + ", ".join(str(row) for row in sorted(unfinished))
                               if unfinished else "Census measurements or analysis remain unfinished.")
                    self.record_issue("execution" if self.state == "failed" else "unfinished_work", message,
                                      next_action="See the exact pending evidence and measurement operations in REPORT.md and the issue catalog. Resume retains completed work.")
                else:
                    limited = self.final_summary.get("state") == "complete_with_limitations" or bool(self.final_summary.get("issues"))
                    limited |= any(source["state"] == "complete_with_limitations" for source in self.sources.values())
                    self.state = "complete_with_limitations" if limited else "complete"
                self.activity = ("Census findings and catalogs are complete; final publication status is shown below."
                                 if self.state in TERMINAL else
                                 "Partial census findings are retained; unfinished evidence and measurements remain explicit in the report.")
        except InterruptedError as error:
            self.request_stop("interrupted_error", f"Census interrupted: {type(error).__name__}: {error}")
        except Exception as error:
            self.state = "failed"
            self.activity = "Census execution failed; saved findings and checkpoints are retained."
            frames = traceback.extract_tb(error.__traceback__)
            location = frames[-1] if frames else None
            message = f"{type(error).__name__}: {error}" + (
                f" at {Path(location.filename).name}:{location.lineno} ({location.name})" if location else "")
            self.record_issue("execution", message)
            self.logger("census_failed", message=message, traceback=redact(traceback.format_exc()))
        finally:
            self.analysis_work = None
            if self.cancelled():
                self.state = "paused"
                self.activity = "Stopped: " + self.stop_reason["message"] + " Resume with the same census command; completed work is preserved."
            self.publication_done.set()
            self.publish_requested.set()
            if publication_thread:
                while publication_thread.is_alive():
                    publication_thread.join(timeout=1)
            if self.repository_synchronized:
                self.write_run_report()
                published = self.publish(final=True)
            else:
                published = False
                self.publication.update(state="pending", reason="Repository synchronization failed; public files and local edits are preserved.")
            if not published and not self.args.no_publish:
                if self.state in TERMINAL:
                    self.state = "publication_failed"
                    self.activity = "Census analysis is complete locally; resume the same command to retry final publication."
                else:
                    # Preserve the execution outcome. A failed push does not
                    # mean unfinished census work only needs publication.
                    self.activity += " GitHub publication is also pending; resume the same command after correcting its recorded issue."
            elif self.state in TERMINAL and not self.args.no_publish:
                self.activity = "Census complete; the final report and catalog checkpoint are confirmed on GitHub."
            self.write_local()
            self.monitor_done.set()
            heartbeat.join(timeout=5)
            print_census_status(self.snapshot(), self.args.console_format == "json")
            active_path = self.execution / "active.json"
            active = load_json(active_path, {})
            if active.get("run_id") == self.run_id:
                active_path.unlink(missing_ok=True)
        if self.state == "paused":
            return 130
        return 0 if self.state in TERMINAL else 1


def main(argv=None):
    args = parser().parse_args(argv)
    for key in ("minutes", "reserve_gb", "profile_read_gib", "metadata_max_mib", "probe_read_mib", "probe_minutes", "shell_seconds", "github_seconds", "budget_usd", "project_budget_usd", "repair_minutes"):
        value = getattr(args, key)
        if not math.isfinite(value) or value < 0:
            parser().error(f"--{key.replace('_', '-')} must be finite and nonnegative.")
    if not 1 <= args.max_workers <= 16 or not 1 <= args.batches <= 100:
        parser().error("--max-workers must be 1–16 and --batches 1–100.")
    if args.sample_rows < 1 or args.sample_bytes < 1024 or args.max_probes < 0:
        parser().error("Sample limits must be positive and --max-probes nonnegative.")
    if not 0 < args.shell_seconds <= 30 or not 0 < args.github_seconds <= 300:
        parser().error("Heartbeat must be >0 and <=30 seconds; GitHub interval >0 and <=300 seconds.")
    if args.project_budget_usd <= 0 or args.repair_minutes <= 0 or not 0 <= args.max_model_calls <= 200 or not 0 <= args.max_repair_packets <= 200:
        parser().error("Project budget and repair minutes must be positive; model calls and optional repair packets must be 0–200.")
    args.repo = args.repo.expanduser().resolve()
    args.production_root = args.production_root.expanduser().resolve()
    identity = repository_identity(args.repo)
    directory = state_path(identity)
    if args.status:
        print_census_status(read_census_status(directory), args.console_format == "json")
        return 0
    if args.stop:
        directory.mkdir(parents=True, exist_ok=True)
        atomic_json(directory / "census/stop.json", {"requested_utc": utc_now()})
        print("Census stop requested. Completed work and unfinished artifact checkpoints are retained.", flush=True)
        return 0
    directory.mkdir(parents=True, exist_ok=True)
    lock = (directory / "supervisor.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        print("Another SubstanceNet run holds the shared lock. Read --status; start the census after that run exits.", file=sys.stderr)
        return 1
    run = None
    handlers = {}
    try:
        args.production_root.mkdir(parents=True, exist_ok=True)
        (directory / "census/stop.json").unlink(missing_ok=True)
        (directory / "execution/stop.json").unlink(missing_ok=True)
        authentication_context = (nullcontext({"mode": "local_only"}) if args.no_publish
                                  else census_git_authentication(args.repo, directory))
        with authentication_context as authentication:
            run = CensusRun(args, directory, identity)
            run.authentication = dict(authentication)
            run.logger("census_git_authentication", message=(
                "Route: " + str(authentication.get("mode", "unknown"))
                + "; environment source: " + str(authentication.get("credential_environment") or "none")
                + "; push access has not yet been verified. " + str(authentication.get("note", ""))),
                **authentication)
            for signum in (signal.SIGINT, signal.SIGTERM):
                handlers[signum] = signal.signal(signum, lambda received, _frame: run.request_stop(
                    "signal", "Received " + signal.Signals(received).name + ".", signal=signal.Signals(received).name))
            return run.execute()
    except Exception as error:
        print(redact(f"Census launch failed: {type(error).__name__}: {error}"), file=sys.stderr, flush=True)
        return 1
    finally:
        if run is not None and run.repair_supervisor is not None:
            run.repair_supervisor.close()
        for signum, handler in handlers.items():
            signal.signal(signum, handler)
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


if __name__ == "__main__":
    raise SystemExit(main())
