#!/usr/bin/env python3
"""Run the finite SubstanceNet census with shared console/GitHub progress."""
from __future__ import annotations

import argparse
from collections import Counter, deque
from collections.abc import Mapping
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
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

from substancenet_census_publication import CensusPublication
from substancenet_census_controls import CensusControls, install_legacy_override_parser
from substancenet_census_auth import census_git_authentication
from substancenet_census_sync import synchronize_census_repository
from substancenet_execution_state import (
    EventLog, canonical_repository_identity, read_spending, redact,
    state_path, utc_now,
)
from substancenet_worker_capacity import probe_capacity
from substancenet_census_storage import read_source_receipt, stream_json, materialize
from substancenet_census_process import execute_worker, WorkerMemoryPressure, WorkerProcessFailure, process_memory
from substancenet_census_memory import CensusMemoryCoordinator, release_memory
from substancenet_census_cleanup import reclaim_runtime_catalogs

VERSION = "2026-12-census-11"
# Acquisition receipts remain compatible. Census completion covers acquired
# products and required metadata; exhaustive record validation is not required.
SOURCE_CHECKPOINT_VERSION = "2026-12-census-1"
NATIVE_EVIDENCE_VERSION = "census-metadata-1"
STAGES = {
    "A": "acquisition inventory",
    "B": "source metadata, sizes, types and temporal coverage",
    "C": "relationships and metadata checkpoint",
    "D": "source contributions",
    "E": "master and storage estimates",
    "F": "future snapshots and cleanup proposal",
}
TERMINAL = {"complete", "complete_with_limitations"}
STATUS_BEGIN = "<!-- substancenet-census:start -->"
STATUS_END = "<!-- substancenet-census:end -->"


def atomic_json(path, value):
    """Stream durable JSON without duplicating complete catalogs in memory."""
    stream_json(path, value, redact=True)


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
        raise argparse.ArgumentTypeError("--workers must be auto or a positive integer.") from None
    if number < 1:
        raise argparse.ArgumentTypeError("--workers must be auto or a positive integer.")
    return number


def optional_limit(value):
    if str(value).lower() in {"none", "unlimited"}:
        return None
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("Use a nonnegative integer or none.")
    return number


def limit_label(value):
    return "unlimited" if value is None else str(value)


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--repo", type=Path, required=True)
    result.add_argument("--production-root", type=Path, default=Path("/mnt/substancenet_data"))
    result.add_argument("--snapshot", type=safe_component, default="first-2025-12")
    result.add_argument("--workers", type=worker_argument, default="auto")
    result.add_argument("--max-workers", type=int, default=8)
    result.add_argument("--batches", type=int, default=None, help="Deprecated compatibility option; scheduling now uses an event-driven source queue without batch gates.")
    result.add_argument("--worker-stall-seconds", type=float, default=300,
                        help="No-progress interval that requests one agent diagnosis; 0 disables this trigger. This is not a task runtime cutoff.")
    result.add_argument("--minutes", type=float, default=0, help="0 finishes the finite queue; positive limits preserve resumable work.")
    result.add_argument("--reserve-gb", type=float, default=5)
    result.add_argument("--profile-read-gib", type=float, default=0,
                        help="0 imposes no total profiling read cutoff. A positive per-launch allowance leaves unfinished evidence pending.")
    result.add_argument("--sample-rows", type=int, default=1000,
                        help="Rows for targeted type/value inspection where recorded metadata is insufficient; never a total census cutoff.")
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
    result.add_argument("--max-model-calls", type=optional_limit, default=None,
                        help="Optional total call limit; none (default) has no count cutoff, 0 disables model calls.")
    result.add_argument("--max-repair-packets", type=optional_limit, default=None,
                        help="Optional repair-assignment limit; none (default) has no count cutoff.")
    result.add_argument("--repair-minutes", type=optional_limit, default=None,
                        help="Optional time per repair assignment; none (default) continues useful work.")
    result.add_argument("--controls-seconds", type=float, default=15,
                        help="Interval for fetching owner edits from GitHub; local controls are checked every second.")
    result.add_argument("--exit-when-blocked", action="store_true",
                        help="Explicit batch mode: exit incomplete instead of waiting for owner direction or recovery.")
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
        f"Source metadata complete: {counts.get('sources_profiled', 0)}/{counts.get('data_sources_total', 'not fixed')}; "
        f"inventoried: {counts.get('sources_inventoried', 0)}/{total}; final analysis assessed: {counts.get('sources_assessed', 0)}/{total}",
        f"Artifacts inventoried: {counts.get('artifacts_inventoried', 0)}"
        + (f"/{counts.get('artifacts_total')}" if counts.get("inventory_fixed") else " (total not yet fixed)")
        + f"; tables described: {counts.get('tables_described', 0)}; fields: {counts.get('fields_described', 0)}; stages finished: {len(report.get('stages_finished', []))}/6",
        f"Artifact evidence: {counts.get('assets_profiled', 0)}/{counts.get('assets_required', 'not fixed')} applicable artifacts; "
        f"products {counts.get('products_assessed', 0)}/{counts.get('products_total', 'not fixed')}; "
        f"unfinished artifacts {counts.get('assets_pending', 0)}.",
        f"Workers: {len(report.get('workers', []))}/{capacity.get('admitted_workers', 0)}; metadata unfinished: {counts.get('sources_profile_pending', 0)}; "
        f"metadata complete awaiting final analysis: {counts.get('sources_awaiting_final_analysis', 0)}; "
        f"failed: {counts.get('failed', 0)}; blocked: {counts.get('blocked', 0)}; limited: {counts.get('limited', 0)}",
    ]
    owner = report.get("owner_controls", {})
    if owner:
        lines.append("Owner controls: requested " + str(owner.get("revision", "none"))[:12]
                     + "; applied " + str(owner.get("applied_revision", "none"))[:12]
                     + "; questions: " + (", ".join(owner.get("pending_questions", [])) or "none") + ".")
        for problem in owner.get("errors", []):
            lines.append("Control issue: " + str(problem))
    for worker in report.get("workers", []):
        local = ""
        if worker.get("done") is not None:
            total = worker.get("total")
            local = f" | {worker['done']}/{total if total is not None else '?'} {worker.get('unit', '')}"
        if worker.get("progress_age_seconds") is not None:
            local += f" | progress {worker['progress_age_seconds']:g}s ago"
        if worker.get("resident_bytes") is not None:
            local += f" | RAM {worker['resident_bytes']}/{worker.get('memory_allowance_bytes', '?')} bytes"
        lines.append(
            f"Worker {worker.get('worker_id')}: row {worker.get('row', '-')} {worker.get('source', '')} | "
            f"{worker.get('artifact', '')} | {worker.get('operation') or worker.get('message', '')}{local}"
        )
    if report.get("activity"):
        lines.append("Activity: " + str(report["activity"]))
    if report.get("incremental_report"):
        overview = report["incremental_report"]
        lines.append("Census report: " + str(overview.get("state", "pending")) + "; " + str(overview.get("message", "")))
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
    observed = report.get("resource_observation", {})
    if observed.get("process_cpu_equivalents") is not None:
        lines.append(f"Measured census CPU use: {observed['process_cpu_equivalents']:.2f} CPU equivalents; "
                     f"resident memory: {observed.get('process_resident_bytes', 'unknown')} bytes.")
    memory = observed.get("memory", {})
    if memory:
        lines.append(f"Memory: supervisor {observed.get('parent_resident_bytes', 0)} bytes; "
                     f"workers {observed.get('workers_resident_bytes', 0)} bytes; "
                     f"reserved {memory.get('reserved_bytes', 0)} bytes; "
                     f"pressure recoveries {memory.get('memory_yields', 0)}; committed catalogs remain on disk.")
    scheduling = report.get("scheduling", {})
    if scheduling:
        lines.append(f"Queue: {scheduling.get('queued_sources', 0)} source operations; "
                     f"repair review {'running' if scheduling.get('repair_running') else 'waiting for a new issue'}; "
                     f"review targets: {', '.join(map(str, scheduling.get('repair_targets', []))) or 'none'}; "
                     f"checked retry targets: {', '.join(map(str, repair.get('pending_retry_sources', []))) or 'none'}.")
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
            f"{limit_label(repair.get('max_packets'))}; model calls: {repair.get('model_calls', 0)}/"
            f"{limit_label(repair.get('max_model_calls'))} | {repair.get('message', '')}"
        )
    if repair.get("covered_orphan_requests"):
        lines.append(f"Interrupted model requests: {repair['covered_orphan_requests']} covered by "
                     f"USD {repair.get('covered_orphan_reserved_usd', 0):.6f} retained reservations; "
                     f"{repair.get('blocking_pending_requests', 0)} block repair. Actual charges remain unresolved.")
    cleanup = report.get("runtime_cleanup", {})
    if cleanup and cleanup.get("state") != "deferred":
        lines.append(f"Runtime catalog cleanup: {cleanup.get('state')}; "
                     f"removed {cleanup.get('deleted_catalogs', 0)} unreferenced catalogs; "
                     f"reclaimed {cleanup.get('reclaimed_bytes', 0)} bytes. "
                     + str(cleanup.get("reason") or "; ".join(cleanup.get("blocked_reasons", []))))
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
    if not census_active and report.get("state") in {"running", "preparing", "repairing", "finalizing", "publishing", "waiting_for_owner", "waiting_for_resources", "waiting_for_publication", "paused_by_owner"}:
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
        install_legacy_override_parser()
        self.controls = CensusControls(self.repository, state_directory, {
            "action": "run", "workers": args.workers, "max_workers": args.max_workers,
            "budget_usd": args.budget_usd, "project_budget_usd": args.project_budget_usd,
            "max_model_calls": args.max_model_calls, "max_repair_packets": args.max_repair_packets,
            "repair_minutes": args.repair_minutes, "worker_stall_seconds": args.worker_stall_seconds,
            "reasoning_effort": args.reasoning_effort,
            **{key: getattr(args, key) for key in ("controls_seconds", "reserve_gb", "profile_read_gib",
                "metadata_max_mib", "sample_rows", "sample_bytes", "probe_read_mib", "probe_minutes", "max_probes",
                "shell_seconds", "github_seconds")},
        }, self.logger)
        self.owner_control_snapshot = {}
        self.current_instructions = ""
        self.control_changed = threading.Event()
        self.controls_lock = threading.RLock()
        self.last_control_poll = 0.0
        self.control_thread = None
        self.owner_paused = False
        self._question_details = {}
        self._credential_fingerprint = None
        self.publisher = CensusPublication(self.repository, state_directory, self.logger,
                                           snapshot=args.snapshot, enabled=not args.no_publish, publish_every=1)
        self.publisher.owner_controls = self.controls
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
        self.source_receipts = {}
        self.source_allocations = {}
        self.workers = {}
        self.source_restart_events = {}
        self.scheduling = {"mode": "event-driven", "queued_sources": 0, "repair_targets": [], "repair_running": False}
        self._resource_observation = None
        self.analysis_work = None
        self.overview_work = None
        self.overview_requested = threading.Event()
        self.overview_done = threading.Event()
        self.overview_writer_lock = threading.RLock()
        self.overview_state = {"state": "pending", "message": "The first inventory publishes a provisional census immediately."}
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
        requested_workers = min(args.max_workers, args.max_workers if args.workers == "auto" else args.workers)
        self.memory = CensusMemoryCoordinator(
            lambda: probe_capacity(self.repository, self.state_directory, self.workspace),
            self.workspace / "memory-admission.json", requested_workers)
        self.profile_budget = ByteBudget(int(args.profile_read_gib * 1024 ** 3), self.workspace / "profile-budget.json",
                                         load_json(self.workspace / "profile-budget.json", {}))
        self.final_summary = None
        self.runtime_cleanup = {"state": "deferred", "reason": "Runtime catalog cleanup follows completed work and confirmed publication."}
        self.checks_performed = []
        self.plan_id = "census-" + args.snapshot
        self.configuration = {
            "version": VERSION, "snapshot": args.snapshot, "sample_rows": args.sample_rows,
            "sample_bytes": args.sample_bytes, "metadata_max_bytes": int(args.metadata_max_mib * 1024 ** 2),
            "profile_read_limit_bytes": self.profile_budget.limit,
            "probe_read_limit_bytes": int(args.probe_read_mib * 1024 ** 2),
            "probe_seconds": args.probe_minutes * 60, "maximum_probes": args.max_probes,
            "maximum_workers": args.max_workers, "scheduling": "event-driven source queue", "minutes": args.minutes,
            "worker_stall_seconds": args.worker_stall_seconds,
            "repair_budget_usd": args.budget_usd, "project_budget_usd": args.project_budget_usd,
            "max_model_calls": args.max_model_calls, "max_repair_packets": args.max_repair_packets,
            "repair_minutes": args.repair_minutes, "reasoning_effort": args.reasoning_effort,
            "memory_operating_reserve_bytes": self.memory.headroom,
            "memory_repair_reserve_bytes": self.memory.repair_reserve,
            "memory_worker_initial_minimum_bytes": 512 * 1024 ** 2,
            "memory_pressure_retry_policy": "Borrow safely unreserved RAM before checkpointing; retain source memory learning across code revisions. After two automatic memory retries, request agent repair; evidence remains pending.",
            "worker_checkpoint_grace_seconds": 15,
            "evidence_contract": NATIVE_EVIDENCE_VERSION,
            "profiling_strategy": "recorded metadata first; targeted gap inspection",
            "incremental_overview_seconds": args.shell_seconds,
            "throughput_diagnosis_seconds": args.worker_stall_seconds,
        }
        self.refresh_owner_controls(force=True)

    def refresh_owner_controls(self, force=False, fetch=False):
        if not force and not fetch and time.monotonic() - self.last_control_poll < 1:
            return False
        with self.controls_lock:
            result = self.controls.poll(fetch=fetch)
            self.last_control_poll = time.monotonic()
            credential_fingerprint = hashlib.sha256(os.environ.get("OPENAI_API_KEY", "").encode()).hexdigest()
            credentials_changed = credential_fingerprint != self._credential_fingerprint
            if (not result.get("changed") and not result.get("credentials_changed") and not credentials_changed
                    and result.get("revision") == self.owner_control_snapshot.get("revision") and not force):
                return False
            settings = result["settings"]
            self.owner_control_snapshot = result
            self.current_instructions = result.get("instructions", "")
            for key in ("workers", "max_workers", "budget_usd", "project_budget_usd", "max_model_calls",
                        "max_repair_packets", "repair_minutes", "worker_stall_seconds", "reasoning_effort",
                        "controls_seconds", "reserve_gb", "profile_read_gib", "metadata_max_mib", "sample_rows",
                        "sample_bytes", "probe_read_mib", "probe_minutes", "max_probes", "shell_seconds", "github_seconds"):
                if key in settings:
                    setattr(self.args, key, settings[key])
            self.owner_paused = settings.get("action", "run") == "pause"
            if settings.get("action") == "stop":
                self.request_stop("owner_control", "The owner requested stop through the live control interface.")
            requested = min(self.args.max_workers, self.args.max_workers if self.args.workers == "auto" else self.args.workers)
            with self.memory.lock:
                self.memory.workers = requested
            with self.profile_budget.lock:
                self.profile_budget.limit = int(self.args.profile_read_gib * 1024 ** 3)
                self.profile_budget.exhausted = bool(self.profile_budget.limit and self.profile_budget.reserved >= self.profile_budget.limit)
            self.configuration.update(maximum_workers=self.args.max_workers, repair_budget_usd=self.args.budget_usd,
                project_budget_usd=self.args.project_budget_usd, max_model_calls=self.args.max_model_calls,
                max_repair_packets=self.args.max_repair_packets, repair_minutes=self.args.repair_minutes,
                worker_stall_seconds=self.args.worker_stall_seconds, reasoning_effort=self.args.reasoning_effort)
            self.configuration.update(sample_rows=self.args.sample_rows, sample_bytes=self.args.sample_bytes,
                profile_read_limit_bytes=self.profile_budget.limit, metadata_max_bytes=int(self.args.metadata_max_mib * 1024 ** 2),
                probe_read_limit_bytes=int(self.args.probe_read_mib * 1024 ** 2), probe_seconds=self.args.probe_minutes * 60,
                maximum_probes=self.args.max_probes, owner_controls_revision=result["revision"])
            if self.repair_supervisor is not None:
                self.repair_supervisor.reconfigure(settings, result["revision"],
                                                  credentials_changed=credentials_changed or bool(result.get("credentials_changed")))
            self._credential_fingerprint = credential_fingerprint
            self.controls.acknowledge_applied(result["revision"])
            self.control_changed.set()
            self.publish_requested.set()
            return True

    def control_loop(self):
        last_remote = 0.0
        while not self.monitor_done.wait(1):
            try:
                remote = not self.args.no_publish and time.monotonic() - last_remote >= self.args.controls_seconds
                self.refresh_owner_controls(fetch=remote)
                if remote:
                    last_remote = time.monotonic()
            except Exception as error:
                self.logger("census_control_refresh_failed", message=redact(str(error)))

    def needs_live_supervision(self):
        return not self.args.exit_when_blocked

    def ask_for_dependency(self, key, title, detail):
        if self._question_details.get(key) == (title, detail):
            return None
        identifier = self.controls.question(key, title, redact(detail))
        self._question_details[key] = (title, detail)
        self.publish_requested.set()
        return identifier

    def resolve_dependency_questions(self, prefix, resolution, predicate=None):
        """Resolve saved questions by stable cause, including prior-run duplicates."""
        with self.controls._mutex:
            keys = [key for key, question in self.controls._questions.items()
                    if key.startswith(prefix) and not question.get("resolution")
                    and (predicate is None or predicate(question))]
        for key in keys:
            self.controls.resolve_question(key, resolution)
            self._question_details.pop(key, None)
        if keys:
            self.publish_requested.set()

    def report_repair_dependencies(self, stage):
        if self.repair_supervisor is None:
            return
        repair = self.repair_supervisor.summary()
        state, message = repair.get("state", ""), repair.get("message", "")
        if self.profile_budget.exhausted:
            self.ask_for_dependency("census-read-allowance",
                "The configured profiling read allowance is exhausted",
                "Completed artifact evidence is retained. Set profile_read_gib=0 for no total read cutoff, or explicitly increase the allowance, in OVERRIDES.md or this question's Answer field.")
        else:
            self.resolve_dependency_questions("census-read-allowance", "The current profiling read allowance permits further work.")
        # v9 treated technical retry outcomes as owner questions. The issue and
        # repair catalogs retain those diagnostics; no owner ruling was needed.
        self.resolve_dependency_questions("census-repair-", "This was a technical repair outcome. The agent owns its diagnosis and retry; no owner decision is required.",
            lambda question: bool(re.search(r"(?i)stage [A-F] correction targets:|actually retried|technical retry outcome", str(question.get("detail", "")))))
        if state != "waiting_credentials" and repair.get("model_calls", 0) > 0:
            self.resolve_dependency_questions("census-credentials-", "Model requests succeeded with the current credential; the earlier authentication question is resolved.")
        if state not in {"waiting_budget", "waiting_limit", "disabled"} and repair.get("remaining_usd", 0) > 0:
            self.resolve_dependency_questions("census-budget-", "The effective owner-configured allowance permits further model work.")
        dependencies = [item for item in repair.get("external_dependencies", []) if item.get("owner_action_required")]
        rows = sorted({row for row, source in self.sources.items() if source.get("state") == "failed"}
                      | {item.get("row", 0) for item in dependencies})
        category = None
        if state == "waiting_credentials":
            category = "credentials"
        elif state in {"waiting_budget", "waiting_limit", "disabled"}:
            category = "budget"
        elif dependencies:
            category = "decision"
            message = "\n".join(dict.fromkeys(str(item.get("message", "")) for item in dependencies))
        if category is None or not rows:
            return
        # Stable keys preserve answers across instruction revisions. A question
        # describes the actual external dependency, never a 0/1 retry result.
        self.ask_for_dependency("census-" + category + "-" + stage,
            "Census " + category + " needs attention",
            message + "\nAffected targets: " + ", ".join("analysis" if row == 0 else str(row) for row in rows)
            + "\nAnswer here or change OVERRIDES.md / the local census control command. Independent work continues.")

    def wait_for_owner_change(self, message):
        self.state = "waiting_for_owner"
        self.activity = message
        self.publish_requested.set()
        while not self.cancelled():
            self.refresh_owner_controls()
            if self.control_changed.wait(.5):
                self.control_changed.clear()
                self.state = "running"
                return True
            repair = self.repair_supervisor.summary() if self.repair_supervisor is not None else {}
            retry_at = repair.get("retry_after_epoch")
            if repair.get("retry_due") or (retry_at is not None and time.time() >= retry_at):
                self.state = "running"
                return True
        return False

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
            "sources_profile_pending": sum(not record.get("profile_complete", False) for record in data_sources),
            "sources_awaiting_final_analysis": sum(bool(record.get("profile_complete")) and record.get("state") not in TERMINAL for record in records),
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
                "state": "not_started" if self.state == "failed" else "disabled" if self.args.no_development or self.args.budget_usd == 0 else "preparing",
                "message": ("Execution failed before repair supervision initialized; see the launch issue."
                            if self.state == "failed" else "Repair supervision initializes after repository and collection checks."),
                "packets_started": 0, "max_packets": self.args.max_repair_packets,
                "model_calls": 0, "max_model_calls": self.args.max_model_calls,
            })
            workers = copy.deepcopy([*self.workers.values(), *([self.analysis_work] if self.analysis_work else []),
                                     *([self.overview_work] if self.overview_work else [])])
            for worker in workers:
                worker["progress_age_seconds"] = age_seconds(worker.get("progress_utc", worker.get("updated_utc")))
                for key in list(worker):
                    if key.startswith("_"):
                        worker.pop(key)
            observations = self.resource_observation()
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
                "workers": workers, "activity": self.activity, "scheduling": copy.deepcopy(self.scheduling),
                "resource_observation": observations,
                "stop_reason": copy.deepcopy(self.stop_reason), "previous_checkpoint": self.previous_checkpoint,
                "capacity": copy.deepcopy(self.capacity), "profile_budget": self.profile_budget.snapshot(),
                "probe_allowance": copy.deepcopy(self.probe_allowance),
                "active_issues": copy.deepcopy([issue for issue in self.issues if not issue.get("resolved_utc")]),
                "resolved_issue_count": sum(bool(issue.get("resolved_utc")) for issue in self.issues),
                "source_limitation_count": sum(record.get("issue_count", 0) for record in self.sources.values()),
                "publication": copy.deepcopy(self.publication),
                "authentication": copy.deepcopy(self.authentication),
                "model": {**read_spending(self.state_directory, self.run_id),
                          **{key: repair[key] for key in ("project_reserved_usd", "run_reserved_usd", "covered_orphan_requests",
                             "blocking_pending_requests", "covered_orphan_reserved_usd", "remaining_usd") if key in repair}},
                "census_model_calls": repair.get("model_calls", 0), "routine_model_calls": 0,
                "repair": repair, "configuration": self.configuration,
                "owner_controls": self.controls.summary(),
                "incremental_report": copy.deepcopy(self.overview_state),
                "runtime_cleanup": copy.deepcopy(self.runtime_cleanup),
                "log_path": str(self.logger.path),
            }

    def resource_observation(self):
        """Measure parent and disposable workers separately; CPU count is descriptive."""
        now, usage = time.monotonic(), os.times()
        memory = self.memory.snapshot()
        parent_cpu = usage.user + usage.system
        cpu_seconds = parent_cpu + memory["workers_cpu_seconds"]
        previous = self._resource_observation
        cpu_equivalents = None
        if previous and now - previous["monotonic"] >= 1:
            cpu_equivalents = max(0., (cpu_seconds - previous["cpu_seconds"]) / (now - previous["monotonic"]))
        elif previous:
            cpu_equivalents = previous.get("cpu_equivalents")
        parent = process_memory(os.getpid(), False)
        if previous is None or now - previous["monotonic"] >= 1:
            self._resource_observation = {"monotonic": now, "cpu_seconds": cpu_seconds,
                                          "cpu_equivalents": cpu_equivalents}
        return {"process_cpu_seconds": round(cpu_seconds, 3),
                "parent_cpu_seconds": round(parent_cpu, 3),
                "process_cpu_equivalents": round(cpu_equivalents, 3) if cpu_equivalents is not None else None,
                "process_resident_bytes": parent["resident_bytes"] + memory["workers_resident_bytes"],
                "parent_resident_bytes": parent["resident_bytes"],
                "workers_resident_bytes": memory["workers_resident_bytes"],
                "effective_cpu_count": self.capacity.get("effective_cpu_count"),
                "scope": "supervisor and observed owned process trees; repair tools share reserved memory admission",
                "memory": memory}

    def memory_repair_allowance(self):
        return self.memory.repair_allowance()

    def release_memory_repair(self, allowance):
        self.memory.release_repair(allowance)

    def runtime_import_paths(self):
        """Pass only runtime module directories, including separate dependency installs."""
        import substancenet_execution_state
        import substancenet_run
        from substancenet_census_worker import dependency_paths
        directories = [str(Path(module.__file__).resolve().parent)
                       for module in (sys.modules[__name__], substancenet_execution_state, substancenet_run)]
        return list(dict.fromkeys([*directories, *map(str, dependency_paths(self.state_directory))]))

    def base_binding(self, module, function):
        from substancenet_census_repair import REPAIR_MODULES
        directory = Path(__file__).resolve().parent
        files = {name: hashlib.sha256((directory / name).read_bytes()).hexdigest() for name in REPAIR_MODULES}
        revision = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        return {"directory": str(directory), "files": files, "revision": revision,
                "bundle_sha256": revision, "module": module, "function": function,
                "activation_manifest": None}

    def source_allocation(self, source, stage, concurrency=None):
        binding = (self.repair_supervisor.source_binding(source, stage) if self.repair_supervisor is not None
                   else self.base_binding("substancenet_census_inventory", "inventory_source" if stage == "A" else "profile_source"))
        key = f"{stage}:row-{source['row']}"
        desired = self.memory.desired(key, concurrency=concurrency)
        allowance = self.memory.reserve(key, desired)
        return {"key": key, "binding": binding, "allowance": allowance, "desired": desired,
                "invocation_id": uuid.uuid4().hex}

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
            f"Data-bearing source metadata complete: **{counts['sources_profiled']}/{counts['data_sources_total']}**. "
            f"Inventoried: {counts['sources_inventoried']}/{counts['sources_total']}. "
            f"Final analysis assessed: {counts['sources_assessed']}/{counts['sources_total']}.",
            f"Artifacts inventoried: {counts['artifacts_inventoried']}"
            + (f"/{counts['artifacts_total']}." if self.inventory_fixed else "; total not yet fixed."),
            f"Tables described: {counts['tables_described']}; schemas: {counts['schemas_described']}; "
            f"field definitions: {counts['fields_described']}; finished stages: {len(self.stages_finished)}/6.",
            f"Artifact evidence: {counts['assets_profiled']}/{counts['assets_required']} applicable artifacts; "
            f"products {counts['products_assessed']}/{counts['products_total']}; "
            f"unfinished artifacts {counts['assets_pending']}; unfinished products {counts['products_pending']}.",
            f"Metadata unfinished: {counts['sources_profile_pending']}; completed metadata awaiting final analysis: {counts['sources_awaiting_final_analysis']}. "
            f"Failed: {counts['failed']}; blocked: {counts['blocked']}; limited: {counts['limited']}.", "",
            "Current activity: " + markdown_value(report["activity"], 1000),
            "Stop reason: " + markdown_value((report.get("stop_reason") or {}).get("message", "none"), 1000),
            f"Repair supervisor: **{markdown_value(repair.get('state', 'preparing'))}**; "
            f"packets {repair.get('packets_started', 0)}/{limit_label(repair.get('max_packets'))}; "
            f"model calls {repair.get('model_calls', 0)}/{limit_label(repair.get('max_model_calls'))}. "
            + markdown_value(repair.get("message", ""), 1500),
            *(["Retained previous checkpoint (awaiting input validation): " + markdown_value(
                report.get("previous_checkpoint", {}).get("counters", {}), 1000)]
              if not counts["sources_total"] and report.get("previous_checkpoint") else []),
            "Last useful progress (UTC): " + str(report["last_progress_utc"]),
            f"Workers: {len(report['workers'])}/{report['capacity'].get('admitted_workers', 0)}. "
            + str(report["capacity"].get("reason", "")), "",
            "Worker queue: " + markdown_value(report.get("scheduling", {}), 1500),
            "Measured process resources: " + markdown_value({key: value for key, value in report.get("resource_observation", {}).items() if key != "memory"}, 1500), "",
            "Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. "
            + markdown_value({key: value for key, value in report.get("resource_observation", {}).get("memory", {}).items() if key != "operations"}, 2000), "",
            "Runtime catalog cleanup: " + markdown_value(report.get("runtime_cleanup", {}), 1500), "",
            "## Active workers", "",
            "| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |",
            "|---|---|---|---|---|---|---|",
        ]
        for worker in report["workers"]:
            total = worker.get("total")
            local = f"{worker.get('done', '?')}/{total if total is not None else '?'} {worker.get('unit', '')}"
            lines.append("| " + " | ".join(markdown_value(item) for item in (
                worker.get("worker_id"), f"{worker.get('row', '')} {worker.get('source', '')}",
                worker.get("artifact", ""), worker.get("operation") or worker.get("message", ""), local,
                f"{worker['progress_age_seconds']:g}s ago" if worker.get("progress_age_seconds") is not None else "unknown",
                f"{worker.get('resident_bytes', '?')} / {worker.get('memory_allowance_bytes', '?')} bytes")) + " |")
        if not report["workers"]:
            lines.append("| — | — | — | " + markdown_value(report["activity"]) + " | — | — | — |")
        lines += ["", "## Issues and next actions", ""]
        if report["active_issues"]:
            for issue in report["active_issues"]:
                lines.append(f"- **{issue['issue_id']}**: {markdown_value(issue['message'], 1500)} "
                             f"Next: {markdown_value(issue['next_action'], 800)}")
        else:
            lines.append("No active execution issues. Source limitations are retained in the source table and catalogs.")
        owner = report.get("owner_controls", {})
        lines += ["", "## Live owner controls", "",
                  "Requested revision: " + str(owner.get("revision", "none")) + ".",
                  "Applied revision: " + str(owner.get("applied_revision", "none")) + ".",
                  "Open questions: " + (", ".join(owner.get("pending_questions", [])) or "none") + ".",
                  "Edit [OVERRIDES.md](../../OVERRIDES.md) or answer [QUESTIONS.md](../../QUESTIONS.md). "
                  "The running agent acknowledges applied changes. Local controls take precedence until cleared.", "",
                  "| Effective setting | Value |", "|---|---|"]
        lines += ["| " + markdown_value(key) + " | " + markdown_value(limit_label(value)) + " |"
                  for key, value in sorted(owner.get("settings", {}).items())]
        lines += ["", "Control errors: " + markdown_value("; ".join(owner.get("errors", [])) or "none"), ""]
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
            f"Data-bearing source metadata complete: **{counts['sources_profiled']}/{counts['data_sources_total']}**; "
            f"inventoried: {counts['sources_inventoried']}/{counts['sources_total']}; "
            f"final analysis assessed: {counts['sources_assessed']}/{counts['sources_total']}.",
            f"Metadata unfinished: {counts['sources_profile_pending']}; completed metadata awaiting final analysis: {counts['sources_awaiting_final_analysis']}.",
            f"Failed: {counts['failed']}; blocked: {counts['blocked']}; "
            f"finished stages: {len(self.stages_finished)}/6.",
            f"Artifact evidence: {counts['assets_profiled']}/{counts['assets_required']} applicable artifacts; "
            f"products {counts['products_assessed']}/{counts['products_total']}; unfinished artifacts {counts['assets_pending']}.",
            "Current work: " + markdown_value(report["activity"], 1000),
            f"Active workers: {len(report['workers'])}/{report['capacity'].get('admitted_workers', 0)}. "
            f"Last useful progress: {report['last_progress_utc']}.",
            f"Repair supervisor: {markdown_value(repair.get('state', 'preparing'))}; "
            f"packets {repair.get('packets_started', 0)}/{limit_label(repair.get('max_packets'))}; "
            f"model calls {repair.get('model_calls', 0)}/{limit_label(repair.get('max_model_calls'))}. "
            + markdown_value(repair.get("message", ""), 700),
            "Owner controls: applied " + str(owner.get("applied_revision", "none"))[:12]
            + "; open questions: " + (", ".join(owner.get("pending_questions", [])) or "none") + ".",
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
        question_path = self.repository / "QUESTIONS.md"
        old_questions = question_path.read_text(encoding="utf-8") if question_path.exists() else "# Questions and rulings\n"
        new_questions = self.controls.render_questions(old_questions)
        write_text(question_path, new_questions)
        self.publisher.authorize_generated_document("QUESTIONS.md", question_path.read_bytes())
        guide = Path(__file__).with_name("census_update") / "CENSUS.md"
        publish_guide = False
        if guide.is_file():
            guide_path = self.repository / "CENSUS.md"
            previous_guide = guide_path.read_text(encoding="utf-8") if guide_path.is_file() else ""
            publish_guide = not previous_guide or VERSION not in previous_guide or guide_path.read_bytes() == guide.read_bytes()
            if publish_guide and guide_path.is_file() and guide_path.read_bytes() != guide.read_bytes():
                previous = self.control / "previous-launch-guide.md"
                if not previous.exists():
                    previous.write_bytes(guide_path.read_bytes())
            if publish_guide:
                write_text(guide_path, guide.read_text(encoding="utf-8"))
                self.publisher.authorize_generated_document("CENSUS.md", guide_path.read_bytes())
            else:
                self.publisher.authorized_documents.pop("CENSUS.md", None)
        for name in ("LIVE_CONTROLS.md", "RUNTIME_TRAP_AUDIT.md", "VERIFICATION.md"):
            supporting = Path(__file__).with_name("census_update") / name
            if supporting.is_file():
                write_text(self.output / name, supporting.read_text(encoding="utf-8"))
                with self.record_lock:
                    self.public_paths.add(f"{relative}/{name}")
        progress_path = self.repository / "collection_records/PROGRESS.md"
        if progress_path.exists():
            text = progress_path.read_text(encoding="utf-8")
            marker = "<!-- census-reference -->"
            link = f"{marker}\nCensus: [current progress](../{relative}/PROGRESS.md) and [report](../{relative}/REPORT.md).\n"
            if marker not in text:
                write_text(progress_path, text.rstrip() + "\n\n" + link)
        with self.record_lock:
            self.public_paths.update({"STATUS.md", f"{relative}/PROGRESS.md", f"{relative}/progress.json"})
            self.public_paths.add("QUESTIONS.md")
            if publish_guide:
                self.public_paths.add("CENSUS.md")
            else:
                self.public_paths.discard("CENSUS.md")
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
                try:
                    self.publisher.synchronize()
                    self.repository_synchronized = True
                except Exception as error:
                    self.publication.update(state="pending", reason=redact(str(error)))
                    self.repository_synchronized = self.publisher.local_ready()
                    if not self.repository_synchronized:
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
                if self.publisher.authentication:
                    self.authentication = dict(self.publisher.authentication)
            if result.get("state") == "published":
                self.controls.resolve_question("census-publication", "GitHub publication is confirmed.")
                self._question_details.pop("census-publication", None)
            elif result.get("reason"):
                self.ask_for_dependency("census-publication", "GitHub publication needs attention",
                    str(result["reason"]) + "\nCensus work and local checkpoints continue. Publication is retried automatically.")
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
        cpu, available = capacity.get("effective_cpu_count"), capacity.get("memory_available_bytes")
        requested = min(self.args.max_workers, self.args.max_workers if self.args.workers == "auto" else self.args.workers)
        memory = self.memory.snapshot()
        free = shutil.disk_usage(self.workspace).free
        admitted = requested if free >= self.args.reserve_gb * 1_000_000_000 else 0
        reason = (f"Requested {requested}; effective CPUs {cpu if cpu is not None else 'unknown'} (no worker cap); "
                  f"available RAM {available if available is not None else 'unknown'} bytes; "
                  f"unreserved working RAM {memory['unreserved_bytes']} bytes; production free {free} bytes.")
        self.capacity = {**capacity, "admitted_workers": admitted, "requested_workers": requested,
                         "memory_admission": memory, "reason": reason}
        if admitted:
            self.controls.resolve_question("census-capacity", "Machine capacity again admits source work.")
            self._question_details.pop("census-capacity", None)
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
        row = source["row"]
        workspace = self.workspace / f"row_{row:02d}"
        receipt_path = workspace / ("inventory.json" if stage == "A" else "profile.json")
        restart_event = self.source_restart_events.get(row)
        allocation = self.source_allocations.get(row) or self.source_allocation(source, stage)
        key, reader_revision = allocation["key"], allocation["binding"]["revision"]
        invocation_id = allocation["invocation_id"]
        memory_failure, memory_details, retry_memory = False, {}, False
        operation_complete, interrupted, superseded = False, False, False

        def worker_cancelled():
            return self.cancelled() or bool(restart_event is not None and restart_event.is_set())

        with self.record_lock:
            self.sources[row]["state"] = "running"
            self.workers[worker_id] = {"worker_id": worker_id, "row": row, "source": source["name"], "operation": STAGES[stage],
                "started_utc": utc_now(), "progress_utc": utc_now(), "updated_utc": utc_now(),
                "reader_revision": reader_revision, "memory_allowance_bytes": allocation["allowance"],
                "invocation_id": invocation_id,
                "_thread_ident": threading.get_ident()}

        def emit(message, **details):
            with self.record_lock:
                active = self.workers.get(worker_id, {})
                before = tuple(active.get(name) for name in ("artifact", "operation", "done", "total", "unit", "edition", "message"))
                active.update({name: value for name, value in details.items()
                               if name in {"artifact", "operation", "done", "total", "unit", "edition"}})
                active["message"], active["updated_utc"] = redact(message), utc_now()
                after = tuple(active.get(name) for name in ("artifact", "operation", "done", "total", "unit", "edition", "message"))
                if before != after:
                    active["progress_utc"] = active["updated_utc"]
                    self.last_progress_utc = active["updated_utc"]
                    for issue in self.issues:
                        if issue.get("kind") == "worker_progress" and issue.get("row") == row and not issue.get("resolved_utc"):
                            issue.update(resolved_utc=utc_now(), resolution="The worker reported new measurable progress.")
                self.sources[row]["message"] = redact(message)
                if stage == "B" and details.get("unit") == "assets" and str(details.get("operation", "")).startswith(("native", "metadata", "census")):
                    if isinstance(details.get("done"), int) and isinstance(details.get("total"), int):
                        self.sources[row].update(assets_profiled=details["done"], assets_required=details["total"],
                                                 assets_pending=max(0, details["total"] - details["done"]))
                now = time.monotonic()
                log_activity = now - active.get("_last_console", 0) >= 10
                if log_activity:
                    active["_last_console"] = now
            if log_activity:
                self.logger("census_source_activity", task_id=f"row-{row:02d}", message=message)

        def observe(value):
            self.memory.observe(key, value)
            with self.record_lock:
                active = self.workers.get(worker_id, {})
                prior_allowance = active.get("memory_allowance_bytes", 0)
                active.update({name: value[name] for name in
                    ("pid", "resident_bytes", "peak_resident_bytes", "cpu_seconds", "memory_allowance_bytes") if name in value})
            if value.get("memory_allowance_bytes", 0) > prior_allowance:
                self.logger("census_worker_memory_grant", task_id=f"row-{row:02d}",
                            invocation_id=invocation_id, previous_allowance_bytes=prior_allowance,
                            memory_allowance_bytes=value["memory_allowance_bytes"],
                            message="Granted currently unreserved RAM to the active worker; other reservations and host headroom remain protected.")

        def failed(error, kind="execution", details=None):
            frames = traceback.extract_tb(error.__traceback__) if error.__traceback__ else []
            location = frames[-1] if frames else None
            message = f"{type(error).__name__}: {error}" + (f" at {Path(location.filename).name}:{location.lineno} ({location.name})" if location else "")
            details = details or getattr(error, "details", {})
            with self.record_lock:
                self.sources[row].update(state="failed", message=redact(message), last_failure={
                    "stage": stage, "kind": kind, "message": redact(message),
                    "traceback": redact(details.get("traceback") or traceback.format_exc())[-12000:],
                    "reader_revision": reader_revision, "evidence": [str(receipt_path)],
                    "memory": details,
                })
            self.record_issue(kind, message, row, next_action=(
                "Queued for agent diagnosis during execution; independent work continues."
                if not self.args.no_development and self.args.budget_usd > 0
                else "Correct the recorded failure and resume; completed work is retained."))
            self.logger("census_source_failed", task_id=f"row-{row:02d}", message=message, diagnostics=details)

        self.logger("census_source_started", task_id=f"row-{row:02d}", message=source["name"] + ": " + STAGES[stage])
        try:
            if worker_cancelled():
                raise InterruptedError("Census stopped before this source.")
            if allocation["allowance"] is None:
                raise RuntimeError("Source operation was dispatched without its memory reservation")
            workspace.mkdir(parents=True, exist_ok=True)
            request = {
                "kind": "source", "repository": str(self.repository), "snapshot": self.args.snapshot,
                "source": source, "stage": stage, "signature": self.source_signature(source, stage),
                "workspace": str(workspace), "production_root": str(self.args.production_root),
                "production_index_cache": str(self.workspace / ("production-index-" + self.run_id + "-"
                    + self.owner_control_snapshot.get("revision", "initial")[:16] + ".json")),
                "receipt_path": str(receipt_path), "inventory_receipt_path": str(workspace / "inventory.json"),
                "inventory_signature": self.source_signature(source, "A"),
                "binding": allocation["binding"], "memory_allowance_bytes": allocation["allowance"],
                "memory_maximum_bytes": self.memory.maximum(), "invocation_id": invocation_id,
                "profile_limit_bytes": self.profile_budget.limit, "runtime_version": VERSION,
                "control_directory": str(workspace / "process-control" / f"{self.run_id}-{stage}-{uuid.uuid4().hex[:8]}"),
                "runtime_import_paths": self.runtime_import_paths(), "started_monotonic": time.monotonic(),
                "options": {"sample_rows": self.args.sample_rows, "sample_bytes": self.args.sample_bytes,
                            "metadata_max_bytes": int(self.args.metadata_max_mib * 1024 ** 2),
                            "parquet_interpreter": self.parquet_python()},
            }
            execute_worker(request, self.profile_budget, emit, worker_cancelled, observe,
                           lambda value: self.memory.pressure(key, value), lambda: self.memory.allowance(key))
            saved = read_source_receipt(receipt_path)
            record = saved["record"]
            evidence = record.get("evidence_completion", {})
            execution_issues = []
            for item in record.get("issues", []):
                if item.get("kind") == "execution" and item.get("severity", "error") in {"error", "fatal"}:
                    execution_issues.append(item)
                    if len(execution_issues) == 3:
                        break
            complete = bool(saved.get("completed")) and not execution_issues and (stage == "A" or native_evidence_complete(evidence))
            with self.record_lock:
                old_record = self.records.get(row)
                self.records[row], self.source_receipts[row] = record, str(receipt_path)
                target = self.sources[row]
                target.update(receipt_signature=saved.get("signature"), receipt_updated_utc=saved.get("updated_utc"),
                              evidence_reused=bool(saved.get("migration")))
                target.update(
                    state=("inventoried" if stage == "A" else "profiled") if complete else "pending",
                    inventory_complete=complete if stage == "A" else target.get("inventory_complete", False),
                    assets_total=len(record.get("assets", [])), products_total=len(record.get("products", [])),
                    issue_count=len(record.get("issues", [])),
                    message=("Inventory complete." if stage == "A" else "Source census metadata complete; shared analysis pending.")
                            if complete else "Source census metadata remains unfinished; obtained results are retained.")
                if stage == "A":
                    product_ids = {asset.get("product_id") for asset in record.get("assets", [])
                                   if asset.get("acquired", True) and asset.get("role") not in {"metadata", "documentation", "transport_part"}}
                    target.update(assets_required=len(record.get("assets", [])), assets_pending=len(record.get("assets", [])),
                                  products_required=len(product_ids), products_pending=len(product_ids))
                    del product_ids
                else:
                    target.update(profile_complete=complete, assets_profiled=evidence.get("assets_complete", 0),
                        assets_required=evidence.get("assets_required", 0), assets_pending=evidence.get("assets_pending", 0),
                        products_profiled=evidence.get("products_complete", 0), products_required=evidence.get("products_required", 0),
                        products_pending=evidence.get("products_pending", 0), tables_described=len(record.get("tables", [])),
                        schemas_described=len(record.get("schemas", [])), fields_described=len(record.get("fields", [])))
                    if not target["fields_described"]:
                        target["fields_described"] = sum(len(item.get("fields", [])) for item in record.get("schemas", []))
                if stage == "B" and record.get("census_summary"):
                    target["metadata_summary"] = materialize(record["census_summary"])
                if complete:
                    target.pop("last_failure", None)
                    for issue in self.issues:
                        if issue.get("row") == row and issue.get("kind") in {"execution", "resource", "memory", "worker_progress", "worker_throughput"} and not issue.get("resolved_utc"):
                            issue.update(resolved_utc=utc_now(), resolution="The source operation completed successfully on retry.")
            if old_record is not None and hasattr(old_record, "close"):
                old_record.close()
            if execution_issues:
                raise RuntimeError("; ".join(str(item.get("message")) + " | affected evidence: " +
                    ", ".join(str(value) for value in item.get("evidence", [])) for item in execution_issues))
            if not complete:
                reasons = evidence.get("pending", [])
                resource_only = bool(reasons) and all(item.get("kind") == "resource" for item in reasons)
                message = f"{evidence.get('assets_pending', 0)} applicable artifacts still need native evidence. "
                message += "; ".join(str(item.get("reason", item.get("message", ""))) for item in reasons[:3])
                if not resource_only:
                    raise RuntimeError(message or "Native evidence completion contract is absent.")
                self.record_issue("resource", message, row,
                    next_action="Increase profile_read_gib through live controls, or set it to 0 for no total read cutoff. Completed artifacts are retained.")
                self.logger("census_source_pending", task_id=f"row-{row:02d}", message=message)
            else:
                self.logger("census_source_completed", task_id=f"row-{row:02d}", message=source["name"] + ": " + STAGES[stage])
                operation_complete = True
        except WorkerMemoryPressure as error:
            memory_failure, memory_details = True, error.details
            with self.record_lock:
                self.sources[row].update(state="pending", message="Worker checkpointed for memory pressure; reevaluating its working allowance.")
        except InterruptedError:
            interrupted = True
            with self.record_lock:
                restarting = restart_event is not None and restart_event.is_set() and not self.stop_event.is_set()
                superseded = restarting
                self.sources[row].update(state="pending", message=(
                    "Switching this source to its checked correction; completed artifact receipts are preserved."
                    if restarting else "Stopped; completed artifact receipts are preserved."))
        except Exception as error:
            failed(error)
        finally:
            if allocation["allowance"] is not None:
                history = self.memory.release(key, memory_failure=memory_failure, completed=operation_complete)
                if memory_failure:
                    next_allowance = self.memory.desired(key)
                    retry_memory = history["consecutive_memory_yields"] <= 2 and next_allowance <= self.memory.maximum() and not worker_cancelled()
                    memory_details.update(history=history, next_allowance_bytes=next_allowance,
                                          maximum_working_allowance_bytes=self.memory.maximum())
                    if retry_memory:
                        self.logger("census_worker_memory_retry", task_id=f"row-{row:02d}",
                            message="Durable checkpoints retained; retry queued with a larger working allowance and fewer simultaneous allocations.",
                            **memory_details)
                        with self.record_lock:
                            self.sources[row]["message"] = f"Memory-pressure retry queued with {next_allowance} working bytes; independent work continues."
                    elif not worker_cancelled():
                        failed(WorkerMemoryPressure("Worker needs a smaller working set; automatic memory retries were insufficient. The repair agent can revise this worker.", memory_details), "memory", memory_details)
                    else:
                        interrupted = True
                        superseded = bool(restart_event is not None and restart_event.is_set() and not self.stop_event.is_set())
            with self.record_lock:
                self.workers.pop(worker_id, None)
                self.source_allocations.pop(row, None)
            # Complete evidence lives on disk. Close page caches and return any
            # freed parent arenas; the disposable worker has already exited.
            current_record = self.records.get(row)
            if current_record is not None and hasattr(current_record, "close"):
                current_record.close()
            release_memory()
            self.overview_requested.set()
            self.write_local()
        return {"retry_memory": retry_memory, "invocation_id": invocation_id, "reader_revision": reader_revision,
                "completed": operation_complete, "interrupted": interrupted, "superseded": superseded,
                "terminal": operation_complete or self.sources[row].get("state") == "failed"}

    def worker_diagnostics(self, stage, recorded_stalls):
        """Review a stalled or CPU-expensive metadata operation without killing it."""
        interval = self.args.worker_stall_seconds
        if not interval:
            return {}
        with self.record_lock:
            active = copy.deepcopy(list(self.workers.values()))
            sources = copy.deepcopy(self.sources)
        diagnostics, frames = {}, None
        cache = getattr(self, "_worker_diagnostic_cache", {})
        self._worker_diagnostic_cache = cache
        for worker in active:
            age = age_seconds(worker.get("progress_utc", worker.get("started_utc")))
            elapsed = age_seconds(worker.get("started_utc")) or 0
            cpu = float(worker.get("cpu_seconds") or 0)
            row = worker["row"]
            artifact, operation = worker.get("artifact", ""), worker.get("operation", "metadata inspection")
            done, total = worker.get("done"), worker.get("total")
            expected_remaining = None
            if isinstance(done, (int, float)) and isinstance(total, (int, float)) and 0 < done <= total:
                expected_remaining = elapsed * (total - done) / done
            stalled = age is not None and age >= interval
            expensive = (stage == "B" and elapsed >= interval and cpu >= interval * .75
                         and (expected_remaining is None or expected_remaining >= interval))
            if not stalled and not expensive:
                continue
            kind = "worker_progress" if stalled else "worker_throughput"
            # An unchanged code revision gets one sustained-throughput review,
            # even when the operation moves between many small artifacts.
            key = ((row, worker.get("started_utc"), artifact, operation, kind) if stalled else
                   (row, worker.get("reader_revision"), kind))
            if key in recorded_stalls:
                if key in cache:
                    diagnostics[row] = cache[key]
                continue
            recorded_stalls.add(key)
            message = ((f"No measurable worker progress during {operation}" + (f" for {artifact}" if artifact else ""))
                       if stalled else f"Sustained metadata processing cost for row {row}: {elapsed:g}s elapsed, {cpu:g}s CPU; assess metadata reuse, batching and partitioning")
            self.record_issue(kind, message, row,
                next_action="Agent throughput diagnosis requested; current work and durable checkpoints remain available.")
            self.logger("census_worker_diagnosis_requested", task_id=f"row-{row:02d}",
                stage=stage, no_progress_seconds=age, elapsed_seconds=elapsed, cpu_seconds=cpu,
                expected_remaining_seconds=expected_remaining, message=message)
            if frames is None:
                frames = sys._current_frames()
            frame = frames.get(worker.get("_thread_ident"))
            stack = "".join(traceback.format_stack(frame, limit=16))[-8000:] if frame is not None else ""
            diagnostics[row] = {"stage": stage, "kind": kind, "message": message,
                "traceback": redact(stack), "evidence": [artifact] if artifact else [],
                "last_progress_utc": worker.get("progress_utc"), "no_progress_seconds": age,
                "elapsed_seconds": elapsed, "cpu_seconds": cpu, "expected_remaining_seconds": expected_remaining,
                "current_progress": {"done": done, "total": total, "unit": worker.get("unit")},
                "source_progress": {key: sources.get(row, {}).get(key) for key in
                    ("assets_profiled", "assets_required", "assets_pending", "products_profiled", "products_required")},
                "reader_revision": worker.get("reader_revision"),
                "worker_process": {key: worker.get(key) for key in ("pid", "resident_bytes", "peak_resident_bytes", "cpu_seconds", "memory_allowance_bytes")},
                "resource_observation": self.resource_observation()}
            cache[key] = diagnostics[row]
        return diagnostics

    def run_stage(self, sources, stage, supervise=False):
        self.stage = stage
        self.state = "running"
        self.mark_progress(f"Starting {STAGES[stage]} for {len(sources)} sources.")
        self.publish_requested.set()
        if not sources:
            return
        admitted = self.select_workers()
        # Threads are created lazily. The finite source count is the pool's
        # capacity; live owner settings and measured memory govern admission.
        ceiling = max(1, len(sources))
        # Lightweight control threads manage disposable reader processes.
        # Every source gets a turn; a larger memory reservation may wait while
        # smaller independent operations continue.
        completion_field = "inventory_complete" if stage == "A" else "profile_complete"
        queue = deque((source, False) for source in sources
                      if not self.sources[source["row"]].get(completion_field)
                      and self.sources[source["row"]].get("state") != "failed")
        queued_rows = {source["row"] for source, _ in queue}
        waiting_restarts = {}
        attempted_control_revisions = {}
        free_slots = deque(range(1, ceiling + 1))
        running = {}
        repair_future = None
        repair_packets_before = 0
        repair_targets = []
        recorded_stalls = set()
        diagnostic_keys = set()
        generation, reviewed_generation = 0, -1
        last_retry_signal = None
        last_capacity_check = time.monotonic()
        resource_issue = None
        completion_field = "inventory_complete" if stage == "A" else "profile_complete"
        supervisor = self.repair_supervisor if supervise else None

        def enqueue_retry(source, checked=True):
            row = source["row"]
            if row not in queued_rows:
                queue.append((source, checked))
                queued_rows.add(row)

        with ThreadPoolExecutor(max_workers=ceiling, thread_name_prefix="census") as executor, \
                ThreadPoolExecutor(max_workers=1, thread_name_prefix="census-agent") as repair_executor:
            while True:
                if self.control_changed.is_set():
                    self.control_changed.clear()
                    generation += 1
                    admitted = self.select_workers()
                    last_retry_signal = None
                    active_rows = {source["row"] for source, _, _ in running.values()}
                    revision = self.owner_control_snapshot.get("revision")
                    for source in sources:
                        row = source["row"]
                        if (row in attempted_control_revisions and attempted_control_revisions[row] != revision
                                and row not in active_rows and row not in queued_rows
                                and not self.sources[row].get(completion_field)
                                and self.sources[row].get("state") != "failed"):
                            enqueue_retry(source, checked=False)
                for future in [future for future in running if future.done()]:
                    source, slot, retried = running.pop(future)
                    row = source["row"]
                    outcome = future.result() or {}
                    free_slots.append(slot)
                    self.source_restart_events.pop(row, None)
                    generation += 1
                    if supervisor is not None:
                        # A source's old invocation may exit while a correction
                        # is being activated. Only the registered checked
                        # invocation can fail that retry; cancellation and an
                        # intermediate RAM retry leave its target pending.
                        supervisor.after_retry([source], stage, outcomes={row: outcome})
                    self.report_repair_dependencies(stage)
                    if outcome.get("retry_memory"):
                        enqueue_retry(source, checked=False)
                    if (attempted_control_revisions.get(row) != self.owner_control_snapshot.get("revision")
                            and not self.sources[row].get(completion_field)
                            and self.sources[row].get("state") != "failed" and not self.cancelled()):
                        # A live allowance/instruction change may arrive while
                        # this source finishes its old operation. Reconsider
                        # the retained incomplete evidence under that change.
                        enqueue_retry(source, checked=False)
                    if row in waiting_restarts:
                        waiting_restarts.pop(row)
                        if not self.sources[row].get(completion_field):
                            enqueue_retry(source)
                    self.publish_requested.set()

                if repair_future is not None and repair_future.done():
                    try:
                        corrected_sources = repair_future.result()
                    except Exception as error:
                        corrected_sources = []
                        self.record_issue("supervision", redact(f"{type(error).__name__}: {error}"),
                                          next_action="Independent work continues; the supervisor failure is retained for review.")
                    repair_future = None
                    repair_targets = []
                    self.report_repair_dependencies(stage)
                    packets_after = supervisor.summary().get("packets_started", 0) if supervisor is not None else 0
                    # A call may handle only one revision group or packet. Drain
                    # further unseen causes even when that packet was blocked.
                    # An unchanged/no-action review creates no further event.
                    if corrected_sources or packets_after > repair_packets_before:
                        generation += 1
                    active_rows = {source["row"] for source, _, _ in running.values()}
                    for source in corrected_sources:
                        row = source["row"]
                        if self.sources[row].get(completion_field):
                            continue
                        if row in active_rows:
                            waiting_restarts[row] = source
                            restart = self.source_restart_events.get(row)
                            if restart is not None:
                                restart.set()
                                self.logger("census_source_restart_requested", task_id=f"row-{row:02d}",
                                            message="A checked correction is ready; only this source will checkpoint and retry.")
                        else:
                            enqueue_retry(source)
                    self.publish_requested.set()

                if supervisor is not None:
                    discard = getattr(supervisor, "discard_completed_retries", None)
                    if discard is not None:
                        discard(stage)
                    pending_retry_rows = getattr(supervisor, "pending_retry_rows", lambda current_stage: [])(stage)
                    active_rows = {source["row"] for source, _, _ in running.values()}
                    for source in sources:
                        row = source["row"]
                        if (row in pending_retry_rows and row not in active_rows and row not in queued_rows
                                and not self.sources[row].get(completion_field)):
                            enqueue_retry(source)
                    if repair_future is None:
                        repair_status = supervisor.summary()
                        retry_at = repair_status.get("retry_after_epoch")
                        due = repair_status.get("retry_due") or (retry_at is not None and time.time() >= retry_at)
                        retry_signal = (retry_at, repair_status.get("packets_started"), repair_status.get("model_calls"),
                                        repair_status.get("control_revision"))
                        if due and retry_signal != last_retry_signal:
                            generation += 1
                            last_retry_signal = retry_signal
                stopped = self.cancelled()
                diagnostics = self.worker_diagnostics(stage, recorded_stalls) if supervisor is not None and not stopped else {}
                current_diagnostic_keys = {(row, diagnostic["message"]) for row, diagnostic in diagnostics.items()}
                if current_diagnostic_keys - diagnostic_keys:
                    generation += 1
                diagnostic_keys = current_diagnostic_keys

                if supervisor is not None and repair_future is None and not stopped and not self.owner_paused and generation != reviewed_generation:
                    active_rows = {source["row"] for source, _, _ in running.values()}
                    candidates = [source for source in sources if
                                  (self.sources[source["row"]].get("state") == "failed"
                                   and source["row"] not in active_rows and source["row"] not in queued_rows)
                                  or source["row"] in diagnostics]
                    reviewed_generation = generation
                    if candidates:
                        repair_targets = [source["row"] for source in candidates]
                        repair_packets_before = supervisor.summary().get("packets_started", 0)
                        self.logger("census_repair_review_started", stage=stage, rows=repair_targets,
                                    message="Agent reviewing current issues while independent source workers continue.")
                        repair_future = repair_executor.submit(supervisor.repair_sources, candidates, stage, diagnostics=diagnostics)
                        self.publish_requested.set()

                if not stopped and time.monotonic() - last_capacity_check >= 5:
                    try:
                        admitted = self.select_workers()
                        if admitted and not self.owner_paused:
                            self.state = "running"
                        if resource_issue is not None:
                            resource_issue.update(resolved_utc=utc_now(), resolution="Resources admit new source work.")
                            resource_issue = None
                    except RuntimeError as error:
                        admitted = 0
                        if resource_issue is None:
                            resource_issue = self.record_issue("resource", str(error), next_action="New workers wait for memory or disk capacity; active work retains its checkpoints.")
                    last_capacity_check = time.monotonic()

                attempts = len(queue)
                while not stopped and not self.owner_paused and free_slots and len(running) < admitted and queue and attempts:
                    attempts -= 1
                    source, retried = queue.popleft()
                    row = source["row"]
                    allocation = self.source_allocation(source, stage,
                        min(admitted, len(running) + len(queue) + 1))
                    if allocation["allowance"] is None:
                        if allocation["desired"] > self.memory.maximum():
                            queued_rows.discard(row)
                            message = "This worker's measured working set exceeds available machine capacity; a streaming worker correction is required."
                            details = {"required_bytes": allocation["desired"], "maximum_bytes": self.memory.maximum(),
                                       "memory": self.memory.snapshot()}
                            with self.record_lock:
                                self.sources[row].update(state="failed", message=message, last_failure={
                                    "stage": stage, "kind": "memory", "message": message,
                                    "reader_revision": allocation["binding"]["revision"], "memory": details,
                                    "evidence": [str(self.workspace / f"row_{row:02d}")], "traceback": ""})
                            self.record_issue("memory", message, row, next_action="Agent review will revise the worker; independent sources continue.")
                            generation += 1
                        else:
                            queue.append((source, retried))
                            with self.record_lock:
                                self.sources[row]["message"] = f"Waiting for {allocation['desired']} working bytes; completed evidence stays on disk."
                        continue
                    queued_rows.discard(row)
                    self.source_allocations[row] = allocation
                    attempted_control_revisions[row] = self.owner_control_snapshot.get("revision")
                    slot = free_slots.popleft()
                    self.source_restart_events[row] = threading.Event()
                    if supervisor is not None:
                        supervisor.retry_dispatched(source, stage, allocation["invocation_id"], allocation["binding"]["revision"])
                    future = executor.submit(self.source_worker, source, stage, f"{stage}-{slot:02d}")
                    running[future] = (source, slot, retried)

                with self.record_lock:
                    failed_rows = [row for row, source in self.sources.items() if source.get("state") == "failed"]
                    self.scheduling = {"mode": "event-driven", "queued_sources": len(queued_rows),
                                       "repair_targets": repair_targets, "repair_running": repair_future is not None,
                                       "failed_sources": failed_rows, "restarting_sources": sorted(waiting_restarts),
                                       "stall_diagnosis_seconds": self.args.worker_stall_seconds,
                                       "memory_waiting_sources": [source["row"] for source, _ in queue],
                                       "memory": self.memory.snapshot()}
                    self.activity = (f"{STAGES[stage]}: {len(running)} sources active; {len(queued_rows)} queued; "
                                     f"{len(failed_rows)} unresolved failures. " +
                                     ("Queued work is waiting for memory reservations. " if queue and not running else "") +
                                     ("Agent reviewing rows " + ", ".join(map(str, repair_targets)) + "." if repair_future is not None
                                      else "Agent review waits for a new actionable issue." if supervisor is not None
                                      else "Source pass in progress."))
                if not running and repair_future is None:
                    if self.owner_paused and not stopped:
                        self.state = "paused_by_owner"
                        self.activity = "Owner pause is active. Set action to run in OVERRIDES.md or the census control command to resume."
                        self.stop_event.wait(.5)
                        continue
                    if admitted < 1 and queued_rows and not stopped:
                        self.state = "waiting_for_resources"
                        self.activity = "Queued source work is waiting for capacity. Capacity is rechecked automatically; live controls remain active."
                        self.ask_for_dependency("census-capacity", "Census is waiting for machine capacity", self.capacity["reason"])
                        if not self.needs_live_supervision():
                            break
                    if stopped or not queued_rows:
                        if not stopped and supervisor is not None and generation != reviewed_generation and admitted >= 1:
                            continue
                        break
                active_futures = [*running, *([repair_future] if repair_future is not None else [])]
                if active_futures:
                    wait(active_futures, timeout=.5, return_when=FIRST_COMPLETED)
                else:
                    self.stop_event.wait(.5)

        completion_field = "inventory_complete" if stage == "A" else "profile_complete"
        stage_complete = bool(self.sources) and all(record.get(completion_field) for record in self.sources.values())
        if not self.cancelled() and stage_complete and stage not in self.stages_finished:
            self.stages_finished.append(stage)
        if stage_complete:
            for key in tuple(self._question_details):
                if any(key.startswith("census-" + category + "-" + stage)
                       for category in ("repair", "budget", "credentials")):
                    self.controls.resolve_question(key, "Every source in this stage completed; the recorded dependency is resolved.")
                    self._question_details.pop(key, None)
        if stage == "A":
            self.inventory_fixed = stage_complete and not self.cancelled()
        self.write_local()
        self.publish_requested.set()

    def repair_source_stage(self, sources, stage):
        """Diagnose, prepare corrections, and retry alongside independent source work."""
        self.run_stage(sources, stage, supervise=True)
        if self.repair_supervisor is None:
            return
        if not self.cancelled():
            self.state = "running"
        unresolved = {source["row"] for source in sources if self.sources[source["row"]].get("state") == "failed"}
        if unresolved:
            message = self.repair_supervisor.summary().get("message", "The recorded repair limit or unresolved cause needs attention.")
            with self.record_lock:
                for issue in self.issues:
                    if issue.get("row") in unresolved and not issue.get("resolved_utc"):
                        issue["next_action"] = self.sources[issue["row"]].get("repair", {}).get("message") or message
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
            "stage": self.stage, "state": self.state, "incremental": False,
            "counters": self.counters(),
            "source_receipt_revisions": {str(row): {"signature": source.get("receipt_signature"),
                "updated_utc": source.get("receipt_updated_utc")} for row, source in self.sources.items()},
            "source_completion": {str(row): {key: source.get(key) for key in (
                "inventory_complete", "profile_complete", "state", "assets_required", "assets_profiled",
                "assets_pending", "products_required", "products_profiled", "products_pending")}
                                  for row, source in self.sources.items()},
            "collection_closeout": self.collection,
            "owner_instructions": self.current_instructions,
            "owner_settings": self.owner_control_snapshot.get("settings", {}),
            "owner_answered_questions": [{"key": key, "title": question.get("title", ""),
                "answer": self.controls._answers.get(question["id"], "")}
                for key, question in self.controls._questions.items() if self.controls._answers.get(question["id"])],
            "profile_budget": self.profile_budget.snapshot(), "physical_footprint": self.capacity,
            "repair": self.repair_supervisor.summary() if self.repair_supervisor is not None else {},
            "probe_configuration": {
                "max_bytes": int(self.args.probe_read_mib * 1024 ** 2),
                "per_file_bytes": 2 * 1024 ** 2, "max_records": 1000,
                "max_samples": self.args.max_probes, "max_seconds": self.args.probe_minutes * 60,
                "temporary_directory": str(self.workspace / "representation-probes"),
                "python": self.parquet_python(),
                "reserve_bytes": int(self.args.reserve_gb * 1_000_000_000),
            },
        }

    def overview_loop(self):
        """Publish useful census findings while independent metadata work continues.

        The existing console cadence coalesces completed-source notifications.
        This operation writes only the small overview, never the full catalogs
        or conversion probes. It shares memory admission and immutable code
        binding with ordinary workers.
        """
        last_written = 0.0
        while not self.overview_done.is_set() and not self.cancelled():
            if not self.overview_requested.wait(.5):
                continue
            if self.overview_done.is_set() or self.cancelled():
                break
            if last_written and time.monotonic() - last_written < self.args.shell_seconds:
                self.overview_done.wait(.5)
                continue
            self.overview_requested.clear()
            binding = (self.repair_supervisor.analysis_descriptor("write_incremental_overview")
                       if self.repair_supervisor is not None else
                       self.base_binding("substancenet_census_analysis", "write_incremental_overview"))
            key = "overview:" + binding["revision"]
            allowance = self.memory.reserve(key, maintenance=True)
            if allowance is None:
                self.overview_state = {"state": "waiting_for_resources", "message": "Provisional report waits for a free worker memory reservation; census work continues."}
                self.overview_requested.set()
                self.overview_done.wait(.5)
                continue
            memory_failure = False
            result = None
            with self.record_lock:
                receipts = [self.source_receipts[row] for row in sorted(self.source_receipts)]
                context = self.run_context()
                context.update(incremental=True, provisional=True)
                self.overview_work = {"worker_id": "overview", "row": 0, "source": "Current census report",
                    "operation": "write provisional source summary", "started_utc": utc_now(),
                    "updated_utc": utc_now(), "memory_allowance_bytes": allowance}
            receipt_path = self.workspace / "write_incremental_overview.result.json"
            request = {"kind": "analysis", "repository": str(self.repository), "snapshot": self.args.snapshot,
                "binding": binding, "memory_allowance_bytes": allowance,
                "memory_maximum_bytes": self.memory.maximum(),
                "control_directory": str(self.workspace / "overview-process-control" / (self.run_id + "-" + uuid.uuid4().hex[:8])),
                "runtime_import_paths": self.runtime_import_paths(), "started_monotonic": time.monotonic(),
                "source_receipts": receipts, "output_directory": str(self.output), "run_context": context,
                "analysis_receipt_path": str(receipt_path)}

            def emit(message, **details):
                with self.record_lock:
                    if self.overview_work is not None:
                        self.overview_work.update(message=redact(message), updated_utc=utc_now())

            def observe(value):
                self.memory.observe(key, value)
                with self.record_lock:
                    if self.overview_work is not None:
                        self.overview_work.update({field: value[field] for field in
                            ("pid", "resident_bytes", "peak_resident_bytes", "cpu_seconds", "memory_allowance_bytes") if field in value})

            try:
                with self.overview_writer_lock, self.publication_lock:
                    execute_worker(request, self.profile_budget, emit,
                        lambda: self.cancelled() or self.overview_done.is_set(),
                        observe, lambda value: self.memory.pressure(key, value), lambda: self.memory.allowance(key))
                    result = read_source_receipt(receipt_path)["record"]
                    self.register_outputs(result)
                self.overview_state = {"state": "published_locally", "updated_utc": utc_now(),
                    "sources_available": len(receipts), "source_profiles_complete": context["counters"]["sources_profiled"],
                    "message": "Provisional census report is current; unfinished source metadata remains explicit."}
                last_written = time.monotonic()
                self.publish_requested.set()
            except WorkerMemoryPressure:
                memory_failure = True
                self.overview_state = {"state": "waiting_for_resources", "message": "Provisional report retained; retrying with an adjusted working reservation."}
                self.overview_requested.set()
            except InterruptedError:
                if not self.overview_done.is_set() and not self.cancelled():
                    self.overview_requested.set()
            except Exception as error:
                message = redact(f"{type(error).__name__}: {error}")
                self.overview_state = {"state": "repair_pending", "message": message, "updated_utc": utc_now()}
                self.record_issue("reporting", message, next_action="Agent diagnosis will repair the provisional report; independent source work continues.")
                if self.repair_supervisor is not None and not self.cancelled():
                    diagnostic = {"stage": "C", "kind": "execution", "message": message,
                        "traceback": redact(traceback.format_exc())[-12000:],
                        "evidence": [str(receipt_path)], "reader_revision": binding["revision"],
                        "operation": "write_incremental_overview"}
                    if self.repair_supervisor.repair_analysis(diagnostic):
                        self.overview_requested.set()
                    self.report_repair_dependencies("C")
            finally:
                if result is not None and hasattr(result, "close"):
                    result.close()
                self.memory.release(key, memory_failure=memory_failure, completed=result is not None)
                self.overview_work = None
                release_memory()

    def analysis_operation(self, name, records):
        """Run synthesis after the provisional writer finishes its current atomic update."""
        with self.overview_writer_lock:
            return self._analysis_operation(name, records)

    def _analysis_operation(self, name, records):
        """Run synthesis in a disposable process, preserving checked repairs and disk evidence."""
        while not self.cancelled():
            while self.owner_paused and not self.cancelled():
                self.state = "paused_by_owner"
                self.activity = "Owner pause is active; analysis will resume when action is run."
                self.stop_event.wait(.5)
            if self.cancelled():
                break
            self.withhold_analysis_outputs()
            binding = (self.repair_supervisor.analysis_descriptor(name) if self.repair_supervisor is not None
                       else self.base_binding("substancenet_census_analysis", name))
            key = "analysis:" + name + ":" + binding["revision"]
            available = min(self.memory.maximum(), self.memory.snapshot()["unreserved_bytes"])
            allowance = self.memory.reserve(key, available) if available >= 128 * 1024 ** 2 else None
            if allowance is None:
                self.state = "waiting_for_resources"
                self.activity = "Analysis is waiting for working memory; capacity is rechecked automatically and catalogs remain on disk."
                if not self.needs_live_supervision():
                    raise RuntimeError(self.activity)
                self.ask_for_dependency("census-analysis-memory", "Analysis is waiting for working memory", self.activity)
                self.stop_event.wait(1)
                continue
            self.controls.resolve_question("census-analysis-memory", "Working memory is available; analysis resumed.")
            memory_failure, result = False, None
            receipt_path = self.workspace / (name + ".result.json")
            request = {
                "kind": "analysis", "repository": str(self.repository), "snapshot": self.args.snapshot,
                "binding": binding, "memory_allowance_bytes": allowance,
                "memory_maximum_bytes": self.memory.maximum(),
                "control_directory": str(self.workspace / "analysis-process-control" / (self.run_id + "-" + uuid.uuid4().hex[:8])),
                "runtime_import_paths": self.runtime_import_paths(), "started_monotonic": time.monotonic(),
                "source_receipts": [self.source_receipts[row] for row in sorted(self.source_receipts)],
                "output_directory": str(self.output), "run_context": self.run_context(),
                "analysis_receipt_path": str(receipt_path),
            }

            def observe(value):
                self.memory.observe(key, value)
                with self.record_lock:
                    if self.analysis_work is not None:
                        self.analysis_work.update({field: value[field] for field in
                            ("pid", "resident_bytes", "peak_resident_bytes", "cpu_seconds", "memory_allowance_bytes") if field in value})

            try:
                try:
                    execute_worker(request, self.profile_budget, self.mark_progress, self.cancelled,
                                   observe, lambda value: self.memory.pressure(key, value), lambda: self.memory.allowance(key))
                    result = read_source_receipt(receipt_path)["record"]
                except WorkerMemoryPressure:
                    memory_failure = True
                    raise
                finally:
                    self.memory.release(key, memory_failure=memory_failure, completed=result is not None)
                    release_memory()
                repairable = result.get("repairable_issues", [])
                if not repairable:
                    if self.repair_supervisor is not None:
                        self.repair_supervisor.after_analysis(True)
                    self.analysis_work = None
                    result.close()
                    return result
                self.register_outputs(result)
                if self.repair_supervisor is not None:
                    self.repair_supervisor.after_analysis(False)
                diagnostic = {"stage": self.stage,
                    "message": "; ".join(str(item.get("message", item)) for item in repairable[:3]),
                    "traceback": "", "evidence": [str(receipt_path)], "reader_revision": binding["revision"]}
                if self.repair_supervisor is None or not self.repair_supervisor.repair_analysis(diagnostic):
                    self.analysis_work = None
                    if self.needs_live_supervision():
                        self.ask_for_dependency("census-analysis-" + self.stage + "-" + self.owner_control_snapshot.get("revision", "initial")[:12],
                            "Census analysis needs attention", diagnostic["message"])
                        result.close()
                        result = None
                        if self.wait_for_owner_change("Analysis evidence is retained. Waiting for owner direction or a recoverable dependency; live controls remain active."):
                            continue
                        raise InterruptedError("Census stopped while awaiting analysis recovery.")
                    result.close()
                    return result
            except InterruptedError:
                raise
            except Exception as error:
                if self.repair_supervisor is not None:
                    self.repair_supervisor.after_analysis(False)
                details = getattr(error, "details", {})
                diagnostic = {"stage": self.stage, "kind": "memory" if memory_failure else "execution",
                    "message": f"{type(error).__name__}: {error}",
                    "traceback": redact(details.get("traceback") or traceback.format_exc())[-12000:],
                    "evidence": [str(self.output / "MEASUREMENT_ALLOWANCE.json"), str(self.output / "MANIFEST.json")],
                    "memory": details, "reader_revision": binding["revision"]}
                if self.repair_supervisor is None or not self.repair_supervisor.repair_analysis(diagnostic):
                    if self.needs_live_supervision():
                        self.ask_for_dependency("census-analysis-" + self.stage + "-" + self.owner_control_snapshot.get("revision", "initial")[:12],
                            "Census analysis needs attention", diagnostic["message"])
                        if self.wait_for_owner_change("Analysis evidence is retained. Waiting for owner direction or a recoverable dependency; live controls remain active."):
                            continue
                    raise
            if result is not None:
                result.close()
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
            "- Runtime catalog cleanup: " + markdown_value(report.get("runtime_cleanup", {}), 1500), "",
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
        self.control_thread = threading.Thread(target=self.control_loop, name="census-owner-controls", daemon=True)
        self.control_thread.start()
        publication_thread = None
        overview_thread = None
        try:
            if not self.args.no_publish:
                try:
                    with self.publisher.authenticated() as authentication:
                        synchronize_census_repository(self.publisher, self.args.snapshot)
                        self.repository_synchronized = True
                        self.publisher.git("push", "--dry-run", "origin", "HEAD:main", timeout=120)
                        self.authentication = dict(authentication)
                    self.authentication.update(authentication_verified=True, verified_utc=utc_now())
                    self.logger("census_git_access_verified", message="GitHub dry-run push passed; publication access is available.")
                    self.checks_performed.append("Git publication authentication and dry-run push passed.")
                except Exception as error:
                    self.repository_synchronized = self.publisher.local_ready()
                    self.publication.update(state="pending", reason=redact(str(error)))
                    self.logger("census_publication_pending", message="Publication is pending; local census work continues. " + redact(str(error)))
                    self.ask_for_dependency("census-publication", "GitHub publication needs attention",
                        redact(str(error)) + "\nLocal census work continues. Supply the existing Git credential privately with the census control command if needed.")
            self.refresh_owner_controls(force=True)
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
            self.refresh_owner_controls(force=True)
            publication_thread = threading.Thread(target=self.publication_loop, name="census-publication", daemon=True)
            publication_thread.start()
            overview_thread = threading.Thread(target=self.overview_loop, name="census-provisional-report", daemon=True)
            overview_thread.start()
            self.overview_requested.set()
            self.publish_requested.set()
            first_pass = True
            while not self.cancelled():
                inventory_sources = sources if first_pass else [source for source in sources
                    if not self.sources[source["row"]].get("inventory_complete")]
                self.repair_source_stage(inventory_sources, "A")
                if not self.cancelled():
                    available = [source for source in sources if self.sources[source["row"]].get("inventory_complete")
                                 and (first_pass or not self.sources[source["row"]].get("profile_complete"))]
                    self.repair_source_stage(available, "B")
                first_pass = False
                self.report_repair_dependencies("B")
                # Publish all supported relationships, contributions and storage
                # findings even when one source needs a real external dependency.
                # Later owner/recovery events retry only unfinished source work.
                break
            self.overview_done.set()
            self.overview_requested.set()
            if overview_thread is not None:
                while overview_thread.is_alive():
                    overview_thread.join(timeout=1)
            while not self.cancelled():
                usable = [record for row, record in sorted(self.records.items())]
                profiles_cover_all_sources = bool(self.sources) and all(source.get("profile_complete") for source in self.sources.values())
                self.stage = "C"
                self.mark_progress("Building relationships and publishing the metadata checkpoint.", stage="C")
                self.withhold_analysis_outputs()
                metadata = self.analysis_operation("write_metadata_checkpoint", usable)
                self.register_outputs(metadata)
                if profiles_cover_all_sources and metadata.get("state") in TERMINAL and "C" not in self.stages_finished:
                    self.stages_finished.append("C")
                metadata.close()
                self.publish()
                if self.cancelled():
                    raise InterruptedError("Census stopped at the metadata checkpoint.")
                self.withhold_analysis_outputs()
                self.final_summary = self.analysis_operation("synthesize", usable)
                # Publish diagnostic partial outputs too; their report/manifest
                # must retain the failure or incomplete-source state.
                self.register_outputs(self.final_summary)
                for question in self.final_summary.get("owner_questions", []):
                    if isinstance(question, Mapping) and all(question.get(key) for key in ("key", "title", "detail")):
                        self.ask_for_dependency("census-decision-" + str(question["key"]), str(question["title"]), str(question["detail"]))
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
                if self.state in TERMINAL and not self.args.no_publish:
                    while not self.cancelled() and not self.publish(final=True):
                        self.state = "waiting_for_publication"
                        self.activity = "Census work is complete locally. Final publication is retried automatically; live owner controls remain active."
                        if not self.needs_live_supervision():
                            break
                        self.control_changed.wait(5)
                        self.control_changed.clear()
                    if not self.cancelled() and self.publication.get("state") == "published":
                        self.state = "complete_with_limitations" if limited else "complete"
                if self.state in TERMINAL or self.cancelled() or not self.needs_live_supervision():
                    break
                self.report_repair_dependencies("B")
                if not self.wait_for_owner_change("Partial census findings are published. Waiting only for the recorded external dependency or an owner change; completed source work remains reusable."):
                    break
                remaining_inventory = [source for source in sources if not self.sources[source["row"]].get("inventory_complete")]
                remaining_profiles = [source for source in sources if not self.sources[source["row"]].get("profile_complete")]
                if remaining_inventory or remaining_profiles:
                    self.overview_done.clear()
                    self.overview_requested.set()
                    overview_thread = threading.Thread(target=self.overview_loop, name="census-provisional-report", daemon=True)
                    overview_thread.start()
                    self.repair_source_stage(remaining_inventory, "A")
                    available = [source for source in remaining_profiles if self.sources[source["row"]].get("inventory_complete")]
                    self.repair_source_stage(available, "B")
                    self.overview_done.set()
                    self.overview_requested.set()
                    while overview_thread.is_alive():
                        overview_thread.join(timeout=1)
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
            self.overview_done.set()
            self.overview_requested.set()
            if overview_thread is not None:
                while overview_thread.is_alive():
                    overview_thread.join(timeout=1)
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
            completed_state = self.state if self.state in TERMINAL else None
            if completed_state and not self.args.no_publish:
                # A final reporting push can fail after the findings push
                # succeeded. Keep the live recovery path open for that push
                # too; the shutdown path must not create a new failure exit.
                while not published and not self.cancelled() and self.needs_live_supervision():
                    self.state = "waiting_for_publication"
                    self.activity = "Census work is complete locally. Final reporting publication is pending; live controls remain active."
                    self.write_local()
                    self.control_changed.wait(5)
                    self.control_changed.clear()
                    self.state = completed_state
                    published = self.publish(final=True)
                if published and not self.cancelled():
                    protected = [str(record.store.path) for record in [*self.records.values(), self.final_summary]
                                 if record is not None and getattr(record, "store", None) is not None]
                    cleanup_result = reclaim_runtime_catalogs(
                        self.workspace, protected, completed=True, published=True,
                        active_workers=len(self.workers), analysis_active=self.analysis_work is not None)
                    self.runtime_cleanup = {key: value for key, value in cleanup_result.items()
                        if key in {"state", "deleted_catalogs", "reclaimed_bytes", "protected_catalogs", "audit_path",
                                   "errors", "reason", "blocked_reasons", "unreferenced_catalogs", "reclaimable_bytes"}}
                    self.logger("census_runtime_catalog_cleanup", **self.runtime_cleanup)
                    self.write_run_report()
                    published = self.publish(final=True)
                    while not published and not self.cancelled() and self.needs_live_supervision():
                        self.state = "waiting_for_publication"
                        self.activity = "Census and runtime catalog cleanup are complete locally; final reporting publication is being retried."
                        self.write_local()
                        self.control_changed.wait(5)
                        self.control_changed.clear()
                        self.state = completed_state
                        published = self.publish(final=True)
                if not self.cancelled():
                    self.state = completed_state
            if self.cancelled():
                self.state = "paused"
                self.activity = "Stopped: " + self.stop_reason["message"] + " Resume with the same census command; completed work is preserved."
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
            if self.control_thread is not None:
                self.control_thread.join(timeout=2)
            print_census_status(self.snapshot(), self.args.console_format == "json")
            for retained_record in [*self.records.values(), self.final_summary]:
                if retained_record is not None and hasattr(retained_record, "close"):
                    retained_record.close()
            release_memory()
            active_path = self.execution / "active.json"
            active = load_json(active_path, {})
            if active.get("run_id") == self.run_id:
                active_path.unlink(missing_ok=True)
        if self.state == "paused":
            return 130
        return 0 if self.state in TERMINAL else 1


def main(argv=None):
    args = parser().parse_args(argv)
    for key in ("minutes", "reserve_gb", "profile_read_gib", "metadata_max_mib", "probe_read_mib", "probe_minutes", "shell_seconds", "github_seconds", "budget_usd", "project_budget_usd", "worker_stall_seconds", "controls_seconds"):
        value = getattr(args, key)
        if not math.isfinite(value) or value < 0:
            parser().error(f"--{key.replace('_', '-')} must be finite and nonnegative.")
    if args.max_workers < 1 or (args.batches is not None and args.batches < 1):
        parser().error("--max-workers and a legacy --batches value must be positive.")
    if args.sample_rows < 1 or args.sample_bytes < 1024 or args.max_probes < 0:
        parser().error("Sample limits must be positive and --max-probes nonnegative.")
    if args.shell_seconds <= 0 or args.github_seconds <= 0:
        parser().error("Heartbeat and GitHub reporting intervals must be positive.")
    if args.project_budget_usd <= 0 or args.controls_seconds <= 0 or (args.repair_minutes is not None and args.repair_minutes <= 0):
        parser().error("Project budget, control interval and an explicit repair duration must be positive.")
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
        run = CensusRun(args, directory, identity)
        run.supervisor_lock = lock
        if args.batches is not None:
            run.logger("census_legacy_option", message="--batches is deprecated and has no scheduling effect; source admission follows live workers and memory settings.")
        try:
            authentication_context = (nullcontext({"mode": "local_only"}) if args.no_publish
                                      else census_git_authentication(args.repo, directory))
            with authentication_context as authentication:
                run.authentication = dict(authentication)
        except Exception as error:
            run.authentication = {"mode": "configuration_pending", "authentication_verified": False,
                                  "note": redact(str(error))}
        run.logger("census_git_authentication", message=(
            "Route: " + str(run.authentication.get("mode", "unknown"))
            + "; environment source: " + str(run.authentication.get("credential_environment") or "none")
            + "; push access has not yet been verified. " + str(run.authentication.get("note", ""))),
            **run.authentication)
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
