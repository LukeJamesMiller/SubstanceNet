#!/usr/bin/env python3
"""Run the authorized native Parquet master stage using the installed runtime.

The completed census and cleanup retain their own state. Master conversion uses
one durable task journal and a separately authorized spending epoch. Successful
deterministic batches do not require a model call between files.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime
import fcntl
import hashlib
import importlib
import inspect
import io
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import sqlite3
import stat
import subprocess
import sys
import threading
import time
import uuid

import substancenet_census_closeout as existing_runner
from substancenet_master_reporting import (
    merge_question_sections, merge_status_block, render_markdown, render_status_block, render_terminal,
)
from substancenet_master_controls import CONTROL_FIELDS, parse_markdown_controls, resolve_controls


VERSION = "2026-12-15-parquet-master-8"
INPUT_REVISION = "6dd302787fbf6995ac15d32c2b5fc8e37192d8e3"
BUDGET_EPOCH = "parquet-master-v1"
DEFAULT_WORKER_CEILING = 8
DEFAULT_SUPERVISOR_MODEL = "gpt-6.2-astra"
DEFAULT_REPAIR_MODEL = "gpt-6.2-sol"
MASTER_RUN_ID = re.compile(r"\d{8}T\d{6}Z-parquet-master-[0-9a-f]{8}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
STAGES = {
    1: "Freeze input and release contracts",
    2: "Map readers and repair concrete gaps",
    3: "Convert native data in bounded batches",
    4: "Reconcile coverage and provenance",
    5: "Assemble linked snapshot/master/code packages",
    6: "Validate the upload-ready release",
}
CHECKS = (
    "inventory", "parsing", "values", "counts", "identity", "references",
    "direct_lineage", "aggregate_lineage", "time_geography", "reuse",
    "restart", "package", "access",
)
atomic_json = existing_runner.atomic_json
read_json = existing_runner.read_json
now = existing_runner.now


RULES = """Complete the SubstanceNet objective in the supplied AGENTS.md contract.
Choose and revise the plan using current evidence. MASTER.md is an operation and
component reference; protocols/parquet_master_handoff.md holds the scientific
requirements. Retrieve details when relevant. Historical repair narratives and
completed-workflow instructions are reference material, not additional policy.

Collection and census are finished. Reuse their file identities, source paths,
schemas and source relationships. A missing metadata projection or tool-size
limit is an implementation defect: repair the shared tool or grant more working
space. Do not repeat collection, census or per-file provenance investigations
when existing source documents already identify the retained input.

Use start_conversion with empty filters for the retained census worklist. It
runs one resource-managed coordinator across source families in the background;
keep it fed while independently reviewing repairs, assembling the source map,
handling escalations and publishing code. Aim for at least four active workers
when that many independent jobs and measured resources exist, up to the owner's
requested ceiling. Do not make one-table commands the normal production path.
Use wait_for_work while deterministic work runs if no engineering decision is
needed; avoid repeated paid status requests. Sol agents handle ordinary repairs;
the supervisor handles shared defects, resource grants and harder escalation.
Engineering children may edit and execute in private code workspaces; integrate
their patches and original-task outcomes centrally.
Acknowledge findings separately from closing the original failed/held tasks.
A pilot is reusable output, not an additional scientific observation.

The immediate deliverable is usable source-native Parquet and one sibling source
document map. Preserve native row ordinals and recorded source paths/identities.
Unknown upstream transformation details remain explicit metadata and do not
prevent literal conversion of identified retained bytes. Public release
eligibility remains separate. Build the source map from existing output receipts
with assemble_source_map; no row-by-row model reasoning or new corpus scan.

The runtime preserves the supervisor lock, frozen input identities, spending
ledger, unsettled reservations and interruption receipts. Preserve these when
changing implementation. Use publish_files for reviewed explicit-path Git writes
and restart_runtime for same-run activation. Never start another run to evade a
cap or publish private data as part of ordinary code/report publication.

Retain decisions and next actions with record_plan. Search saved results before
repeating an investigation. Escalate a concrete engineering obstacle through
better local tools or an independent repair assignment within the same allowance.
Keep STATUS.md useful: original-task advancement, actual worker activity,
remaining deliverables, blockers, spending and absolute observation times.
Record a supported delivery assessment and owner-instruction application when
those facts change. Continue independent work around a source-specific hold.
Use finish_master_product when the usable Parquet and sibling source-document
map pass their completion check. Full upload-ready packaging has its separate
finish/release verifier and must not make the supervisor repeat collection work.
"""


def argument_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.home() / "SubstanceNet")
    parser.add_argument("--runtime", type=Path, default=Path.home() / "substancenet-runtime")
    parser.add_argument("--production-root", type=Path, default=Path("/mnt/substancenet_data"))
    parser.add_argument("--snapshot", default="first-2025-12")
    parser.add_argument("--input-revision", default=INPUT_REVISION)
    parser.add_argument("--budget-usd", type=float, help="Optional lower total run cap. Change the owner limit with `substancenet budget --run USD` or OVERRIDES.md.")
    parser.add_argument("--project-budget-usd", type=float, help="Optional lower cumulative cap. Change the owner limit with `substancenet budget --project USD`. Never resets spending.")
    parser.add_argument("--max-model-calls", type=int, help="Optional explicit call limit; otherwise retain existing controls.")
    parser.add_argument("--workers", type=int, help="Requested concurrent conversion workers, up to the current owner ceiling. Default: saved agent target or the ceiling; CPU count does not cap it.")
    parser.add_argument("--minutes", type=float, default=0, help="Optional elapsed-time cutoff; 0 means no cutoff.")
    parser.add_argument("--new-run", action="store_true", help="Intentionally start a new run allowance while retaining all work and cumulative master spending. Ordinary relaunch resumes the same run.")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--json", action="store_true", help="Machine-readable status or check output.")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--check", action="store_true", help="Check imports, contracts, controls and credential availability without model calls or publication.")
    parser.set_defaults(task_mode="parquet-master", expected_task_id=None,
                        additional_model_budget_usd=None, instructions=None)
    return parser


def master_task_key(snapshot, input_revision):
    document = {"snapshot": snapshot, "input_revision": input_revision, "stage_contract": 1}
    return hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()[:20]


class ParallelBatchError(RuntimeError):
    """A declared bulk job has no working parallel coordinator/admission loop."""


def worker_count(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(name + " must be a positive integer.")
    return value


def launches_supervisor(command, names):
    """Recognize executable invocations, not filenames in cat/rg/source text.

    This is an accidental duplicate-launch check. Process/coordinator locks
    remain the enforcement boundary, including for shell wrappers.
    """
    for statement in re.split(r"[\n;&|]+", command):
        try:
            words = shlex.split(statement, comments=True)
        except ValueError:
            continue
        while words and (words[0] in {"exec", "env"} or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", words[0])):
            words.pop(0)
        if not words:
            continue
        executable = Path(words[0]).name
        if executable in names:
            return True
        if not re.fullmatch(r"python(?:[0-9]+(?:\.[0-9]+)*)?", executable):
            continue
        for index, argument in enumerate(words[1:], 1):
            if argument in {"-", "-c"}:
                break
            if argument == "-m":
                if index + 1 < len(words) and words[index + 1] + ".py" in names:
                    return True
                break
            if argument.startswith("-"):
                continue
            if Path(argument).name in names:
                return True
            break
    return False


class ParallelBatchGuard:
    """Detect a missing pool without interpreting CPU count as a worker limit."""

    def __init__(self, operation_id, started, *, startup_seconds=120, stalled_seconds=30):
        self.operation_id = operation_id
        self.started = started
        self.startup_seconds = startup_seconds
        self.stalled_seconds = stalled_seconds
        self.shortfall_started = None
        self.shortfall_reports = set()
        self.last_report_identity = None
        self.last_report_at = started

    def observe(self, progress, observed_at, *, report_identity=None):
        if not isinstance(progress, dict) or progress.get("operation_id") != self.operation_id:
            if observed_at - self.started >= self.startup_seconds:
                raise ParallelBatchError("Bulk conversion supplied no current parallel-coordinator progress within " + str(self.startup_seconds) + " seconds; completed outputs are retained. Use the parallel batch engine and its operation/control environment.")
            return
        resources = progress.get("resources", {})
        required = ("requested_workers", "configured_workers", "admitted_workers", "active_workers",
                    "runnable_tasks", "idle_eligible_workers")
        protocol_ready = (isinstance(resources, dict) and resources.get("parallel_capable") is True and all(
            type(resources.get(name)) is int and resources[name] >= 0 for name in required))
        if not protocol_ready:
            if observed_at - self.started >= self.startup_seconds:
                raise ParallelBatchError("Bulk conversion lacks the parallel admission protocol/counters; a serial loop is not an admitted one-worker pool. Repair the coordinator and resume matching completed work.")
            return
        identity = report_identity if report_identity is not None else observed_at
        if identity != self.last_report_identity:
            self.last_report_identity, self.last_report_at = identity, observed_at
        elif observed_at - self.last_report_at >= self.startup_seconds:
            raise ParallelBatchError("Bulk conversion stopped updating its coordinator progress; reconcile active workers and repair the heartbeat before resuming. Completed outputs and spending are retained.")
        shortfall = (resources["requested_workers"] > 1 and resources["configured_workers"] > 1
                     and resources["admitted_workers"] >= 2 and resources["active_workers"] <= 1
                     and resources["runnable_tasks"] >= 2 and resources["idle_eligible_workers"] > 0
                     and not resources.get("throttling_reason"))
        if not shortfall:
            self.shortfall_started = None
            self.shortfall_reports.clear()
            return
        if self.shortfall_started is None:
            self.shortfall_started = observed_at
        self.shortfall_reports.add(identity)
        if observed_at - self.shortfall_started >= self.stalled_seconds and len(self.shortfall_reports) >= 3:
            raise ParallelBatchError(
                "Bulk conversion remained at " + str(resources["active_workers"]) + " active worker(s) despite " +
                str(resources["admitted_workers"]) + " admitted slots and " + str(resources["runnable_tasks"]) +
                " independent runnable tasks. No resource throttle was reported. Repair dispatch; completed work and spending remain intact.")


def verify_master_lock(state_directory, run_id, supervisor_lock):
    """Verify a real master process and its owning shared lock descriptor."""
    if not isinstance(run_id, str) or not MASTER_RUN_ID.fullmatch(run_id):
        raise ValueError("Master accounting requires an identified parquet-master run.")
    directory = Path(state_directory).resolve()
    path = directory / "supervisor.lock"
    descriptor = supervisor_lock.fileno()
    opened, current = os.fstat(descriptor), path.stat()
    if (path.is_symlink() or not stat.S_ISREG(opened.st_mode)
            or (opened.st_dev, opened.st_ino) != (current.st_dev, current.st_ino)):
        raise ValueError("The supplied descriptor is not the shared supervisor lock.")
    with path.open("rb") as independent:
        try:
            fcntl.flock(independent, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            pass
        else:
            fcntl.flock(independent, fcntl.LOCK_UN)
            raise ValueError("The shared supervisor lock is not held.")
    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    active_path = directory / "execution" / "active.json"
    if active_path.is_symlink() or not active_path.is_file():
        raise ValueError("The master active record is missing or unsafe.")
    active = read_json(active_path)
    if (active.get("run_id") != run_id or active.get("pid") != os.getpid()
            or active.get("phase") != "parquet_master"):
        raise ValueError("The active master identity does not match this process.")
    started = datetime.fromisoformat(str(active.get("started_utc", "")).replace("Z", "+00:00"))
    if started.tzinfo is None:
        raise ValueError("The active master timestamp must include its timezone.")
    return active


def open_master_ledger(budget_module, state_directory, repository_identity, run_id,
                       run_budget_usd, project_budget_usd, *, supervisor_lock):
    """Open the authorized new epoch without touching the historical ledger."""
    verify_master_lock(state_directory, run_id, supervisor_lock)
    path = Path(state_directory) / "parquet-master" / "accounting" / BUDGET_EPOCH / "spending.sqlite3"
    if any(item.is_symlink() for item in (path, path.parent, path.parent.parent, path.parent.parent.parent)):
        raise ValueError("The master spending ledger must be an ordinary private file.")
    if "reservation_usd" not in inspect.signature(budget_module.BudgetLedger.start_request).parameters:
        raise RuntimeError("The installed budget ledger lacks request reservations; restore the already published reservation-capable runtime before paid work.")
    return budget_module.BudgetLedger(path, repository_identity, run_id, run_budget_usd, project_budget_usd)


def release_file(release_directory, relative):
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError("Release references must be nonempty relative paths.")
    root = Path(release_directory).resolve()
    candidate = root / relative
    if ".." in Path(relative).parts or not candidate.resolve().is_relative_to(root):
        raise ValueError("A release reference escapes the release directory: " + relative)
    current = candidate
    while current != root:
        if current.is_symlink():
            raise ValueError("Release files must be portable ordinary files: " + relative)
        current = current.parent
    if not candidate.is_file():
        raise ValueError("A required release file is missing: " + relative)
    return candidate


def _nonnegative_count(mapping, name):
    value = mapping.get(name)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("A verified nonnegative count is required for " + name)
    return value


def _parquet_envelope(path):
    """Reject absent/truncated/non-Parquet placeholders with bounded reads."""
    size = path.stat().st_size
    if size < 12:
        raise ValueError("A declared Parquet file is truncated: " + str(path))
    with path.open("rb") as stream:
        initial = stream.read(4)
        stream.seek(-8, os.SEEK_END)
        footer = stream.read(8)
    footer_size = int.from_bytes(footer[:4], "little")
    if initial != b"PAR1" or footer[-4:] != b"PAR1" or footer_size <= 0 or footer_size > size - 12:
        raise ValueError("A declared Parquet file has no valid file envelope: " + str(path))


def verify_release(release_directory, *, snapshot, input_revision, census_counts):
    """Check completion metadata and physical membership without rehashing payloads."""
    root = Path(release_directory).resolve()
    parent_path = release_file(root, "release_manifest.json")
    parent = read_json(parent_path)
    if parent.get("state") not in {"complete", "complete_with_limitations"}:
        raise ValueError("The release is not committed as complete or complete_with_limitations.")
    for name in ("release_collection_id", "snapshot_id", "master_build_id", "provenance_schema_version"):
        if not isinstance(parent.get(name), str) or not parent[name].strip():
            raise ValueError("The release identity is missing: " + name)
    if parent["snapshot_id"] != snapshot or parent.get("input_revision") != input_revision:
        raise ValueError("The release does not identify this exact pinned collection input.")
    components = parent.get("components")
    if not isinstance(components, dict):
        raise ValueError("The release needs an explicit component manifest mapping.")
    checked_files, component_hashes = {}, {}
    for name in ("snapshot", "master", "provenance", "code"):
        descriptor = components.get(name)
        if not isinstance(descriptor, dict) or not SHA256.fullmatch(str(descriptor.get("sha256", ""))):
            raise ValueError("A pinned component manifest is missing: " + name)
        path = release_file(root, descriptor.get("path"))
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != descriptor["sha256"]:
            raise ValueError("The component manifest hash differs: " + name)
        component = json.loads(data)
        if component.get("snapshot_id") != snapshot:
            raise ValueError("The component snapshot identity differs: " + name)
        if name in {"master", "provenance"} and component.get("master_build_id") != parent["master_build_id"]:
            raise ValueError("The component master build identity differs: " + name)
        if name == "provenance" and component.get("provenance_schema_version") != parent["provenance_schema_version"]:
            raise ValueError("The provenance schema identity differs.")
        members = component.get("files")
        if not isinstance(members, list) or not members:
            raise ValueError("The component has no explicit committed file list: " + name)
        if name == "master" and not any(isinstance(member, dict) and str(member.get("path", "")).endswith(".parquet") for member in members):
            raise ValueError("The master component has no committed Parquet data files.")
        for member in members:
            if not isinstance(member, dict) or not SHA256.fullmatch(str(member.get("sha256", ""))):
                raise ValueError("A component member lacks its recorded output hash: " + name)
            member_path = release_file(root, member.get("path"))
            size = _nonnegative_count(member, "size_bytes")
            if member_path.stat().st_size != size:
                raise ValueError("A release member size differs: " + member["path"])
            if member_path.suffix == ".parquet" and member["path"] not in checked_files:
                _parquet_envelope(member_path)
            identity = (size, member["sha256"])
            if member["path"] in checked_files and checked_files[member["path"]] != identity:
                raise ValueError("Conflicting component membership: " + member["path"])
            checked_files[member["path"]] = identity
        component_hashes[name] = {"path": descriptor["path"], "sha256": digest}
    coverage = read_json(release_file(root, "reports/coverage.json"))
    counts = coverage.get("counts", coverage)
    if not isinstance(counts, dict):
        raise ValueError("The coverage summary is malformed.")
    expected_counts = {
        "selected_sources": census_counts["selected_sources_total"],
        "catalog_assets_expected": census_counts["asset_records"],
        "catalog_tables_expected": census_counts["tables"],
        "catalog_fields_expected": census_counts["schema_field_entries"],
    }
    for name, expected in expected_counts.items():
        if _nonnegative_count(counts, name) != expected:
            raise ValueError("Coverage differs from the pinned active census at " + name)
    for kind in ("assets", "tables", "fields"):
        if _nonnegative_count(counts, "catalog_" + kind + "_accounted") != counts["catalog_" + kind + "_expected"]:
            raise ValueError("Active catalog dispositions remain incomplete for " + kind)
    for name in ("reader_work_remaining", "unaccounted_artifacts", "unaccounted_tables",
                 "unaccounted_fields", "unresolved_references"):
        if _nonnegative_count(counts, name) != 0:
            raise ValueError("Master work remains: " + name)
    converted = _nonnegative_count(counts, "converted_tables")
    reused = _nonnegative_count(counts, "reused_parquet_tables")
    exceptions = _nonnegative_count(counts, "concrete_conversion_exceptions")
    if converted + reused <= 0 or _nonnegative_count(counts, "usable_structured_tables") != converted + reused + exceptions:
        raise ValueError("Usable structured table coverage does not reconcile.")
    validation = read_json(release_file(root, "reports/validation.json"))
    if validation.get("state") not in {"passed", "passed_with_limitations"} or validation.get("master_build_id") != parent["master_build_id"]:
        raise ValueError("Validation does not identify a passing result for this master build.")
    checks = validation.get("checks", {})
    for name in CHECKS:
        check = checks.get(name, {})
        if check.get("state") not in {"passed", "passed_with_limitations"}:
            raise ValueError("Required validation is not complete: " + name)
        evidence = check.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            raise ValueError("Validation needs actual evidence files: " + name)
        for relative in evidence:
            if release_file(root, relative).stat().st_size == 0:
                raise ValueError("Validation evidence is empty: " + relative)
    concrete = validation.get("exceptions", [])
    if not isinstance(concrete, list) or exceptions and (not concrete or any(
            not isinstance(item, dict) or not str(item.get("reason", "")).strip() for item in concrete)):
        raise ValueError("Conversion exceptions need concrete scope/reason records.")
    limited = exceptions > 0 or validation["state"] == "passed_with_limitations" or any(
        value.get("state") == "passed_with_limitations" for value in checks.values() if isinstance(value, dict))
    if limited and parent["state"] != "complete_with_limitations":
        raise ValueError("The release must report its concrete limitations.")
    for relative in ("reports/coverage.parquet", "reports/VALIDATION.md"):
        report = release_file(root, relative)
        if report.stat().st_size == 0:
            raise ValueError("A required report is empty: " + relative)
        if report.suffix == ".parquet":
            _parquet_envelope(report)
    return {"state": parent["state"], "release_collection_id": parent["release_collection_id"],
            "snapshot_id": snapshot, "master_build_id": parent["master_build_id"],
            "provenance_schema_version": parent["provenance_schema_version"],
            "release_manifest_sha256": hashlib.sha256(parent_path.read_bytes()).hexdigest(),
            "components": component_hashes, "counts": counts,
            "physical_files": len(checked_files), "physical_bytes": sum(value[0] for value in checked_files.values()),
            "checks_performed": ["component manifest hashes", "explicit member existence, sizes and Parquet file envelopes",
                                 "pinned census coverage reconciliation", "validation receipt references"],
            "payload_hash_policy": "Recorded conversion/packaging hashes retained; payloads were not rehashed by this gate.",
            "deposit_state": "upload_ready_not_published", "verified_utc": now()}


class MasterTaskRunner(existing_runner.TaskRunner):
    def __init__(self, args, runtime_namespace):
        super().__init__(args, runtime_namespace)
        self.phase = self.role = "parquet_master"
        self.label = "MASTER"
        self.task_key = master_task_key(args.snapshot, args.input_revision)
        self.task_directory = self.directory / self.task_key
        self.receipt_path = self.task_directory / "task.json"
        self.work_directory = args.production_root.expanduser().resolve() / "parquet-master" / self.task_key
        self.release_directory = self.work_directory / "release"
        self.engine_progress_path = self.work_directory / "progress.json"
        self.parallel_controls_path = self.work_directory / "parallel_controls.json"
        self.epoch_directory = self.directory / "accounting" / BUDGET_EPOCH
        self.stage_budget_controls = {}
        self.master_owner_controls = {}
        self._prior_master_owner_controls = {}
        self._launch_cli_settings = dict(self.cli_settings)
        self._owner_controls_loaded = False
        self.worker_preference = None
        self._worker_cli_pending = getattr(args, "workers", None) is not None
        self.last_parallel_probe = 0.0
        self.last_remote_control_fetch = 0.0
        self.last_publication = 0.0
        self._publishing = False
        self.repair_pool = None
        self.action_history = None
        self._servicing_repairs = False
        self._last_repair_discovery = 0.0
        self.runtime_restart_requested = False
        self.runtime_correction_publication = None
        self._background_conversion = None
        self._last_conversion_notice = None
        self.tools = [dict(tool) for tool in existing_runner.TOOLS]
        for tool in self.tools:
            tool["description"] = tool["description"].replace("closeout", "master-stage")
            if tool["name"] == "update_progress":
                tool["parameters"] = json.loads(json.dumps(tool["parameters"]))
                tool["parameters"]["properties"]["step"]["maximum"] = 6
            elif tool["name"] == "run_shell":
                tool["parameters"] = json.loads(json.dumps(tool["parameters"]))
                tool["parameters"]["properties"]["bulk_conversion"] = {
                    "type": "boolean", "description": "True for a bulk conversion job. Requires the parallel coordinator progress protocol; ordinary inspection/reader development uses false."}
                tool["parameters"]["required"].append("bulk_conversion")
            elif tool["name"] == "finish":
                tool["description"] = "Verify the actual upload-ready release, full coverage and evidence files, publish its completion report, and exit. A scaffold cannot pass."
        self.tools += [
            existing_runner.function_tool("start_conversion", "Start the census-wide deterministic pool in the background. Empty filters select all eligible remaining inputs and reuse existing outputs. The supervisor remains available for repairs and GitHub publication.",
                {"source_rows": {"type": "array", "items": {"type": "integer", "minimum": 1}},
                 "table_ids": {"type": "array", "items": {"type": "string"}}}),
            existing_runner.function_tool("conversion_status", "Read the existing deterministic conversion receipt without starting another process or making a model request.", {}),
            existing_runner.function_tool("wait_for_work", "Wait locally for conversion or repair advancement while maintaining heartbeats and owner controls. Use when no engineering action is needed.",
                {"seconds": {"type": "integer", "minimum": 1, "maximum": 60}}),
            existing_runner.function_tool("assemble_source_map", "Build the sibling source-document map from retained Parquet manifests and native row-ordinal namespaces. Reuses metadata without scanning or rehashing data payloads.", {}),
            existing_runner.function_tool("finish_master_product", "Verify all required census files have usable Parquet with native row/source locators, publish the completed master/source-map report and stop this task. Full originals/upload packaging is reported separately.",
                {"summary": {"type": "string"}}),
            existing_runner.function_tool("set_supervisor_model", "Choose a priced supervisor model and reasoning effort for a concrete escalation within the existing ledger and owner budget. Does not change the cheaper repair-agent default.",
                {"model": {"type": "string"}, "reasoning_effort": {"type": "string", "enum": ["low", "medium", "high", "xhigh"]},
                 "reason": {"type": "string"}}),
            existing_runner.function_tool("configure_repair", "Grant a settled repair task more evidence/context/command capacity or a stronger model. Use followup_repair afterward for a returned task. Existing charges and owner budgets remain binding.",
                {"task_id": {"type": "string"}, "model": {"type": ["string", "null"]},
                 "reasoning_effort": {"type": ["string", "null"]},
                 "resource_limits": {"type": "array", "items": {"type": "object", "properties": {
                     "name": {"type": "string"}, "value": {"type": "number", "exclusiveMinimum": 0}},
                     "required": ["name", "value"], "additionalProperties": False}},
                 "reason": {"type": "string"}}),
            existing_runner.function_tool("search_work_history", "Recall saved tool findings and check results before repeating source inspection. Returns execution evidence, not a claim of scientific completion.",
                {"query": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 6}}),
            existing_runner.function_tool("read_work_result", "Read a bounded part of an existing tool receipt by call_id, or a saved context-exchange archive by its reference. Reuse the evidence without rerunning the command.",
                {"reference": {"type": "string"}, "start_byte": {"type": "integer", "minimum": 0},
                 "max_bytes": {"type": "integer", "minimum": 1, "maximum": 12000}}),
            existing_runner.function_tool("restart_runtime", "Activate a published supervisor/tool repair through an orderly same-run restart. Settles billed requests, preserves journals and budgets, then uses the existing update helper.",
                {"reason": {"type": "string"}}),
            existing_runner.function_tool("record_plan", "Persist established findings and the next executable actions across context compaction. Record concise exact interfaces and evidence; do not repeat settled inspection.",
                {"objective": {"type": "string"},
                 "decisions": {"type": "array", "items": {"type": "string"}},
                 "next_actions": {"type": "array", "items": {"type": "string"}},
                 "evidence_paths": {"type": "array", "items": {"type": "string"}}}),
            existing_runner.function_tool("record_delivery_assessment", "Record an evidence-based estimate toward the whole final product, its remaining milestones and next deliverable. Use null bounds when the retained evidence cannot yet support an estimate.",
                {"milestones": {"type": "array", "items": {"type": "object", "properties": {
                    "id": {"type": "string", "enum": ["native_outputs", "coverage_provenance", "access_interface", "linked_package"]},
                    "state": {"type": "string", "enum": ["pending", "in_progress", "blocked", "complete"]},
                    "detail": {"type": "string"}, "evidence_paths": {"type": "array", "items": {"type": "string"}}},
                    "required": ["id", "state", "detail", "evidence_paths"], "additionalProperties": False}},
                 "lower_percent": {"type": ["number", "null"]}, "upper_percent": {"type": ["number", "null"]},
                 "basis": {"type": "string"}, "assumptions": {"type": "array", "items": {"type": "string"}},
                 "evidence_paths": {"type": "array", "items": {"type": "string"}}, "next_milestone": {"type": "string"}}),
            existing_runner.function_tool("acknowledge_owner_instructions", "Record review or actual application of the current owner directions. Reading and applying are different states; identify the instruction IDs and retained implementation evidence.",
                {"revision": {"type": "string"}, "instruction_ids": {"type": "array", "items": {"type": "string"}},
                 "state": {"type": "string", "enum": ["reviewed", "applied", "blocked"]},
                 "note": {"type": "string"}, "evidence_paths": {"type": "array", "items": {"type": "string"}}}),
            existing_runner.function_tool("delegate_repairs", "Start independent bounded repair agents without waiting for them. They share the current run budget and return proposed patches; the coordinator integrates results.",
                {"tasks": {"type": "array", "minItems": 1, "maxItems": 3,
                    "items": {"type": "object", "properties": {
                        "task_id": {"type": "string"}, "activity": {"type": "string"},
                        "instructions": {"type": "string"}, "evidence": {"type": "string"},
                        "max_calls": {"type": ["integer", "null"], "minimum": 1},
                        "original_jobs": {"type": ["array", "null"], "items": {"type": "object",
                            "properties": {"family": {"type": "string"}, "task_id": {"type": "string"}},
                            "required": ["family", "task_id"], "additionalProperties": False}}},
                        "required": ["task_id", "activity", "instructions", "evidence", "max_calls", "original_jobs"], "additionalProperties": False}}}),
            existing_runner.function_tool("repair_results", "Retrieve repair findings, including reviewed/blocked results. An optional task ID selects its full result; otherwise return a compact index of all retained findings.",
                {"task_id": {"type": ["string", "null"]}}),
            existing_runner.function_tool("followup_repair", "Continue a retained repair after a concrete change in evidence, code or capability, preserving the earlier result and charges.",
                {"task_id": {"type": "string"}, "instructions": {"type": "string"}, "change": {"type": "string"},
                 "max_calls": {"type": ["integer", "null"], "minimum": 1},
                 "original_jobs": {"type": ["array", "null"], "items": {"type": "object",
                     "properties": {"family": {"type": "string"}, "task_id": {"type": "string"}},
                     "required": ["family", "task_id"], "additionalProperties": False}}}),
            existing_runner.function_tool("adopt_retained_output", "Associate an existing validated output with its canonical original job using exact retained identity and READY evidence. Retains private/release limitations and immutable output identities; does not reconvert or hash payloads.",
                {"family": {"type": "string"}, "task_id": {"type": "string"},
                 "output_root": {"type": "string"}, "manifest": {"type": "string"}}),
            existing_runner.function_tool("resolve_repair", "Record a proposal review. For accepted, blocked or dismissed, pass original_outcomes=null. Use resolved with verified original-job identities only after those jobs are complete. Code acceptance alone does not resolve production tasks.",
                {"task_id": {"type": "string"},
                 "disposition": {"type": "string", "enum": ["accepted", "resolved", "blocked", "dismissed"]},
                 "note": {"type": "string"}, "original_outcomes": {"type": ["array", "null"], "items": {
                     "type": "object", "properties": {"family": {"type": "string"}, "task_id": {"type": "string"}},
                     "required": ["family", "task_id"], "additionalProperties": False}}}),
            existing_runner.function_tool("set_workers", "Select the desired parallel conversion worker count within the owner ceiling. The coordinator still applies measured memory/disk admission; CPU count is not a cap.",
                {"workers": {"type": "integer", "minimum": 1}, "reason": {"type": "string"}}),
            existing_runner.function_tool("ask_question", "Record only a concrete missing scientific decision, missing access, or release metadata question; continue independent work.",
                {"key": {"type": "string"}, "title": {"type": "string"}, "detail": {"type": "string"},
                 "decision_kind": {"type": "string", "enum": ["scientific_choice", "missing_access", "release_metadata"]},
                 "options": {"type": "array", "items": {"type": "string"}}}),
            existing_runner.function_tool("wait_for_owner", "Pause only after deterministic progress proves no independently runnable tasks remain and a concrete owner question is open.",
                {"question_id": {"type": "string"}, "reason": {"type": "string"}}),
        ]

    now_for_workflow = staticmethod(now)

    def _verify_model_pricing(self, model):
        cost = self.runtime.budget.estimate_usage_cost(model, {"input_tokens": 1, "output_tokens": 1})
        if type(cost) not in {int, float} or not math.isfinite(cost) or cost < 0:
            raise ValueError("Installed accounting did not return a finite nonnegative model price.")

    def _initialize_model_routing(self):
        policy = self.data.get("model_policy") or {}
        desired = policy.get("supervisor_model", DEFAULT_SUPERVISOR_MODEL) if policy.get("supervisor_explicit") else DEFAULT_SUPERVISOR_MODEL
        note = None
        try:
            self._verify_model_pricing(desired)
        except (ValueError, KeyError, RuntimeError) as error:
            # Accounting must know a model before any paid request. An older
            # installed price table can continue with the already priced Sol
            # route; the fallback is visible, never a guessed pricing rate.
            if policy.get("supervisor_explicit"):
                raise
            desired = DEFAULT_REPAIR_MODEL
            self._verify_model_pricing(desired)
            note = "Installed accounting cannot price the preferred supervisor model; using Sol until that accounting capability is updated: " + str(error)
        self.model = desired
        self.model_reasoning_effort = policy.get("supervisor_reasoning_effort", "medium")
        self.data["model_policy"] = {**policy, "supervisor_model": desired,
            "supervisor_reasoning_effort": self.model_reasoning_effort,
            "repair_model": DEFAULT_REPAIR_MODEL, "repair_reasoning_effort": "low",
            "supervisor_explicit": bool(policy.get("supervisor_explicit")),
            "preferred_supervisor_model": DEFAULT_SUPERVISOR_MODEL, "accounting_note": note}

    def set_supervisor_model(self, model, reasoning_effort, reason):
        if not isinstance(model, str) or not model.strip() or reasoning_effort not in {"low", "medium", "high", "xhigh"}:
            raise ValueError("Select a model and a supported reasoning effort.")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Record the concrete reason for changing the supervisor route.")
        self._verify_model_pricing(model)
        self.model, self.model_reasoning_effort = model, reasoning_effort
        self.data["model_policy"] = {**self.data.get("model_policy", {}),
            "supervisor_model": model, "supervisor_reasoning_effort": reasoning_effort,
            "supervisor_explicit": True,
            "repair_model": DEFAULT_REPAIR_MODEL, "reason": self.runtime.controls.safe_text(reason),
            "accounting_note": None}
        self.save()
        return dict(self.data["model_policy"])

    def configure_repair(self, task_id, model, reasoning_effort, resource_limits, reason):
        if self.repair_pool is None:
            raise ValueError("The repair pool is unavailable.")
        if not isinstance(resource_limits, list):
            raise ValueError("Provide named resource limits.")
        limits = {}
        for item in resource_limits:
            if not isinstance(item, dict) or set(item) != {"name", "value"} or item["name"] in limits:
                raise ValueError("Each resource limit needs one distinct name and value.")
            value = item["value"]
            if isinstance(value, float) and value.is_integer():
                value = int(value)
            limits[item["name"]] = value
        result = self.repair_pool.configure_task(task_id, model=model, reasoning_effort=reasoning_effort,
                                                 limits=limits or None, reason=reason)
        self.data["repair_agents"] = self.repair_pool.snapshot()
        self.save()
        return result

    def start_conversion(self, source_rows, table_ids):
        from substancenet_master_workflow import start_conversion
        return start_conversion(self, source_rows, table_ids, guard_factory=ParallelBatchGuard)

    def conversion_status(self):
        from substancenet_master_workflow import poll_conversion
        result = poll_conversion(self)
        return {"conversion": result, "resources": self._worker_capacity(self._read_engine_progress())}

    def wait_for_work(self, seconds):
        if type(seconds) is not int or not 1 <= seconds <= 60:
            raise ValueError("Wait between 1 and 60 seconds per local observation.")
        previous = (self.data.get("last_advancement_utc"),
                    json.dumps(self.data.get("repair_agents", {}), sort_keys=True),
                    self.data.get("conversion_job", {}).get("state"))
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            self.tick(allow_pause=True)
            current = (self.data.get("last_advancement_utc"),
                       json.dumps(self.data.get("repair_agents", {}), sort_keys=True),
                       self.data.get("conversion_job", {}).get("state"))
            if current != previous:
                break
            time.sleep(min(.25, max(0, until - time.monotonic())))
        return {"conversion": self.data.get("conversion_job", {}),
                "repairs": self.data.get("repair_agents", {}),
                "file_coverage": self.data.get("file_coverage", {})}

    def assemble_source_map(self):
        from substancenet_master_sources import build_source_document_map
        result = build_source_document_map(self.work_directory)
        self.data["source_document_map"] = result
        self.save()
        return result

    def _git_json(self, revision, path):
        result = subprocess.run(["git", "-C", str(self.repository), "show", revision + ":" + path],
                                capture_output=True, check=True, timeout=30)
        return json.loads(result.stdout)

    def _git_text(self, revision, path):
        result = subprocess.run(["git", "-C", str(self.repository), "show", revision + ":" + path],
                                capture_output=True, check=True, timeout=30, text=True)
        return result.stdout

    def _acquire_lock(self):
        self.state_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.lock = (self.state_directory / "supervisor.lock").open("a")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.lock.close()
            self.lock = None
            raise RuntimeError("Another SubstanceNet process holds the shared supervisor lock; no master work was started.")

    def _load_controls(self, fetch):
        applied = read_json(self.state_directory / "census" / "controls-applied.json")
        self.controls = self.runtime.controls.CensusControls(self.repository, self.state_directory,
            defaults=applied.get("settings", {}), logger=self.log)
        return self.refresh_controls(fetch=fetch)

    def refresh_controls(self, fetch=False):
        result = self.controls.poll(fetch=fetch)
        if fetch:
            self.last_remote_control_fetch = time.monotonic()
        settings = dict(result["settings"])
        # The JSON remains a compatibility default. Current Markdown and the
        # owner's stage-specific command requests are the human interfaces.
        # Legacy census/cleanup monetary controls never enter this merge.
        compatibility = self._git_json("origin/main", "master_controls.json")
        remote_settings = parse_markdown_controls(self._git_text("origin/main", "OVERRIDES.md"))
        owner_request = resolve_controls(compatibility, remote_settings, self.state_directory)
        controls = owner_request["controls"]
        previous_request = (getattr(self, "master_owner_controls", {}) or
                            getattr(self, "_prior_master_owner_controls", {}))
        request_changed = owner_request["revision"] != previous_request.get("revision")
        previous_tokens = previous_request.get("field_revisions", {})
        next_tokens = owner_request.get("field_revisions", {})
        initial_load = not getattr(self, "_owner_controls_loaded", False)

        def owner_field_changed(name):
            if name in previous_tokens:
                return previous_tokens[name] != next_tokens.get(name)
            # On the first upgrade, a newly supplied master command or a
            # Markdown value differing from the compatibility setting is an
            # explicit direction. Unchanged defaults preserve old lower caps.
            source = owner_request["sources"].get(name)
            return (source == "local" or source == "github" and
                    controls.get(name) != compatibility.get(name))
        if controls.get("version") != 1 or controls.get("budget_epoch") != BUDGET_EPOCH:
            raise ValueError("The fetched master controls do not identify the authorized spending epoch.")
        if controls.get("action") not in {"run", "pause", "stop"}:
            raise ValueError("The fetched master action must be run, pause or stop.")
        for name in CONTROL_FIELDS:
            if name in controls:
                settings[name] = controls[name]
        for name in ("budget_usd", "project_budget_usd"):
            value = controls.get(name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError("The master budget control must be positive and finite: " + name)
            settings[name] = float(value)
        for name in list(self.cli_settings):
            if name in CONTROL_FIELDS:
                fresh_launch_flag = initial_load and name in getattr(self, "_launch_cli_settings", {})
                if owner_field_changed(name) and not fresh_launch_flag:
                    self.cli_settings.pop(name)
            elif self.previous_control_settings and settings.get(name) != self.previous_control_settings.get(name):
                self.cli_settings.pop(name)
        self.previous_control_settings = dict(settings)
        self.stage_budget_controls = dict(controls)
        for name in ("budget_usd", "project_budget_usd"):
            if name in self.cli_settings and self.cli_settings[name] > controls[name]:
                raise ValueError("The requested " + name + " exceeds the current owner limit; use substancenet budget to change that limit.")
        settings.update(self.cli_settings)
        ceiling = worker_count(controls.get("max_workers", settings.get("max_workers", DEFAULT_WORKER_CEILING)), "max_workers")
        owner_requested = controls.get("requested_workers")
        if owner_requested is not None:
            worker_count(owner_requested, "requested_workers")
            if owner_requested > ceiling:
                raise ValueError("The owner's requested_workers exceeds max_workers.")
        preference = getattr(self, "worker_preference", None)
        if getattr(self, "_worker_cli_pending", False):
            requested = worker_count(self.args.workers, "--workers")
            if requested > ceiling:
                raise ValueError("--workers exceeds the current owner ceiling of " + str(ceiling))
            preference = {"workers": requested, "reason": "Explicit launch worker target", "source": "launch",
                          "owner_requested_workers": owner_requested}
            self._worker_cli_pending = False
        elif (owner_requested is not None and (preference is None or
                preference.get("owner_requested_workers") != owner_requested or
                owner_field_changed("requested_workers"))):
            preference = {"workers": owner_requested, "reason": "Current owner worker target", "source": "owner",
                          "owner_requested_workers": owner_requested}
        elif preference is not None:
            preference = {**preference, "owner_requested_workers": owner_requested}
        requested = worker_count(preference["workers"], "Saved worker target") if preference else ceiling
        settings["max_workers"] = ceiling
        settings["requested_workers"] = min(requested, ceiling)
        self.worker_preference = preference
        self.data["worker_preference"] = preference
        self.data["worker_reason"] = (preference["reason"] if preference else "Use the authorized ceiling; measured admission governs active workers")
        if requested > ceiling:
            self.data["worker_reason"] += "; current owner ceiling limits the saved target"
        self.settings = settings
        self.master_owner_controls = dict(owner_request)
        self._owner_controls_loaded = True
        if self.ledger is not None:
            self.ledger.run_budget_usd = float(settings["budget_usd"])
            self.ledger.project_budget_usd = float(settings["project_budget_usd"])
        self.data["settings"] = {name: settings.get(name) for name in (
            "action", "budget_usd", "project_budget_usd", "max_model_calls", "reasoning_effort",
            "repair_request_seconds", "repair_max_output_tokens", "repair_max_input_bytes",
            "max_workers", "requested_workers", "shell_seconds", "github_seconds")}
        self.data["budget_epoch"] = BUDGET_EPOCH
        self.data["owner_control_interface_version"] = 1
        self.data["master_owner_controls"] = {
            **owner_request,
            "applied_utc": now() if request_changed else self.data.get("master_owner_controls", {}).get("applied_utc", now()),
            "effective_settings": {name: settings.get(name) for name in CONTROL_FIELDS},
        }
        self.data["owner_controls_revision"] = hashlib.sha256(json.dumps(
            [result["revision"], owner_request["revision"]], separators=(",", ":")).encode()).hexdigest()
        self.data["owner_controls_errors"] = result.get("errors", [])
        planning_revision = result.get("planning_revision", result["revision"])
        received = self.data.get("owner_inputs", {})
        if received.get("revision") != planning_revision:
            self.data["owner_inputs"] = {
                "revision": planning_revision, "received_utc": now(),
                "settings_state": "applied", "instructions_state": "received",
                "note": "Runtime settings applied; prose directions await a scoped application receipt.",
                "evidence_paths": ["OVERRIDES.md", "QUESTIONS.md"]}
        if ((result["changed"] or request_changed)
                and hasattr(self.controls, "acknowledge_applied")):
            self.controls.acknowledge_applied(result["revision"], settings=dict(settings))
        self.last_controls = time.monotonic()
        if (getattr(self, "parallel_controls_path", None) is not None and self.work_directory.is_dir()
                and not getattr(self.args, "check", False)):
            self._write_parallel_controls()
        if (result["changed"] or request_changed) and hasattr(self, "messages"):
            self.pending_owner_update = (result["planning_instructions"] +
                "\nCurrent master-stage budget controls supersede historical budget text:\n" + json.dumps(controls))
        return result

    def _write_parallel_controls(self):
        previous = read_json(self.parallel_controls_path)
        document = {"version": 1, "requested_workers": self.settings["requested_workers"],
                    "max_workers": self.settings["max_workers"], "action": self.settings["action"],
                    "reason": self.data.get("worker_reason", ""),
                    "owner_controls_revision": self.data.get("owner_controls_revision")}
        for name in ("memory_reserve_bytes", "disk_reserve_bytes"):
            if type(previous.get(name)) is int and previous[name] >= 0:
                document[name] = previous[name]
        if {key: value for key, value in previous.items() if key != "updated_utc"} != document:
            atomic_json(self.parallel_controls_path, {**document, "updated_utc": now()})
        return document

    def set_workers(self, workers, reason):
        worker_count(workers, "workers")
        if workers > self.settings["max_workers"]:
            raise ValueError("Requested workers exceed the owner ceiling of " + str(self.settings["max_workers"]))
        if not reason.strip():
            raise ValueError("State the operational reason for the requested worker target.")
        self.worker_preference = {"workers": workers, "reason": reason, "source": "agent",
                                  "owner_requested_workers": self.stage_budget_controls.get("requested_workers")}
        self.data.update(worker_preference=self.worker_preference, worker_reason=reason)
        self.settings["requested_workers"] = workers
        self.data.setdefault("settings", {})["requested_workers"] = workers
        document = self._write_parallel_controls()
        self.save()
        return {"state": "applied", **document,
                "admission": "The coordinator admits workers using measured memory and disk; it is not capped by CPU count."}

    def parallel_environment(self, operation_id):
        self._write_parallel_controls()
        return {"SUBSTANCENET_MASTER_PARALLEL_CONTROLS": str(self.parallel_controls_path),
                "SUBSTANCENET_MASTER_MAX_WORKERS": str(self.settings["max_workers"]),
                "SUBSTANCENET_MASTER_REQUESTED_WORKERS": str(self.settings["requested_workers"]),
                "SUBSTANCENET_MASTER_OPERATION_ID": operation_id}

    def _load_contracts(self):
        task_path = self.repository / "AGENTS.md"
        handoff_path = self.repository / "protocols" / "parquet_master_handoff.md"
        text = task_path.read_text()
        handoff = handoff_path.read_bytes()
        if self.runtime.controls.safe_text(text) != text or self.runtime.controls.safe_text(handoff.decode()) != handoff.decode():
            raise ValueError("The master task documents contain a credential value.")
        self.handoff_sha256 = hashlib.sha256(handoff).hexdigest()
        text += ("\n\nOperation/component reference: " + str(self.repository / "MASTER.md") +
                 ". Scientific reference: " + str(handoff_path) +
                 ". Retrieve relevant sections and retain decisions in the stage journal. " +
                 "Handoff SHA-256: " + self.handoff_sha256 + ".\n")
        census = self._git_json(self.args.input_revision, "census/" + self.args.snapshot + "/MANIFEST.json")
        if census.get("snapshot") != self.args.snapshot or not census.get("executable_work_complete"):
            raise ValueError("The pinned census does not identify the completed requested collection.")
        self.original_snapshot = census
        self.source_run_id = census["run_id"]
        self.expected_counts = census["counts"]
        source_summary = subprocess.run(["git", "-C", str(self.repository), "show",
            self.args.input_revision + ":census/" + self.args.snapshot + "/SOURCE_SUMMARY.csv"],
            capture_output=True, text=True, check=True, timeout=30).stdout
        self.source_names = {str(int(row["row"])): row["source"]
                             for row in csv.DictReader(io.StringIO(source_summary))}
        return text

    def check(self):
        self._acquire_lock()
        self._load_controls(fetch=False)
        self._load_contracts()
        self._initialize_model_routing()
        for name in ("substancenet_master_catalog", "substancenet_master_data"):
            importlib.import_module(name)
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is unavailable; supply it through the existing private runtime credential interface.")
        with self.runtime.auth.census_git_authentication(self.repository, self.state_directory) as authentication:
            authentication_route = {key: value for key, value in authentication.items()
                                    if key in {"method", "source", "credential_source", "authentication_verified"}}
        result = {"state": "checked", "budget_epoch": BUDGET_EPOCH,
                  "run_limit_usd": self.settings["budget_usd"], "project_limit_usd": self.settings["project_budget_usd"],
                  "model": self.model, "model_policy": self.data["model_policy"], "snapshot": self.args.snapshot,
                  "input_revision": self.args.input_revision, "authentication_route": authentication_route,
                  "model_calls": 0, "publication_performed": False,
                  "message": "Imports, task contracts, pinned census and credential availability checked; network access was not asserted."}
        print(json.dumps(result, indent=2) if self.args.json else result["message"] +
              f" Master epoch: $0 new usage in check; limits ${self.settings['budget_usd']:g}/run and ${self.settings['project_budget_usd']:g}/project.", flush=True)
        return 0

    def initialize(self):
        self._acquire_lock()
        prior = read_json(self.receipt_path)
        self._prior_master_owner_controls = prior.get("master_owner_controls", {})
        self.worker_preference = prior.get("worker_preference")
        if self.worker_preference is not None and not isinstance(self.worker_preference, dict):
            raise ValueError("The saved worker preference is malformed; no conversion was started.")
        if prior.get("cli_settings") and not self.args.new_run:
            self.cli_settings = {**prior["cli_settings"], **self.cli_settings}
        controls = self._load_controls(fetch=True)
        task = self._load_contracts()
        self.task_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.work_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.epoch_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        epoch_path = self.epoch_directory / "EPOCH.json"
        epoch = read_json(epoch_path)
        if epoch and (epoch.get("budget_epoch") != BUDGET_EPOCH or epoch.get("repository_identity") != self.identity):
            raise ValueError("Existing master spending epoch identity differs; it was not replaced.")
        if not epoch:
            atomic_json(epoch_path, {"version": 1, "budget_epoch": BUDGET_EPOCH,
                "repository_identity": self.identity, "created_utc": now(),
                "authority": "Owner authorized new master-stage spending: $200 project, $30 per run.",
                "initial_run_budget_usd": self.stage_budget_controls["budget_usd"],
                "initial_project_budget_usd": self.stage_budget_controls["project_budget_usd"],
                "historical_ledger": str(self.state_directory / "spending.sqlite3"),
                "historical_ledger_action": "preserved unchanged; not charged to this new epoch"})
        old_run = prior.get("run_id")
        self.run_id = old_run if old_run and not self.args.new_run else (
            time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-parquet-master-" + uuid.uuid4().hex[:8])
        previous_limits = prior.get("settings", {})
        self.retained_budget_stop = (prior.get("state") == "blocked_budget" and self.run_id == old_run
            and all(float(self.settings[name]) <= float(previous_limits.get(name, self.settings[name]))
                    for name in ("budget_usd", "project_budget_usd")))
        launch_state = ("blocked_budget" if self.retained_budget_stop else
                        "paused_by_owner" if self.settings.get("action") == "pause" else
                        "stopped" if self.settings.get("action") == "stop" else "running")
        launch_activity = ("The existing run remains at its recorded budget stop" if self.retained_budget_stop else
                           "Waiting for the current owner run control" if launch_state == "paused_by_owner" else
                           "Stopped by the current owner run control" if launch_state == "stopped" else
                           "Loading retained work and the current objective")
        owner_inputs = self.data.get("owner_inputs", {})
        applied_owner_controls = self.data.get("master_owner_controls", {})
        applied_owner_revision = self.data.get("owner_controls_revision")
        if prior.get("owner_inputs", {}).get("revision") == owner_inputs.get("revision"):
            owner_inputs = prior["owner_inputs"]
        self.event_path = self.task_directory / "events.jsonl"
        self.journal_path = self.task_directory / "conversation.json"
        self.data = {**prior, "version": VERSION, "run_id": self.run_id, "task_key": self.task_key,
            "task_mode": "parquet-master", "source_run_id": self.source_run_id,
            "snapshot": self.args.snapshot, "input_revision": self.args.input_revision,
            "task_directory": str(self.task_directory), "work_directory": str(self.work_directory),
            "release_directory": str(self.release_directory), "budget_epoch": BUDGET_EPOCH,
            "started_utc": prior.get("started_utc", now()), "launch_utc": now(),
            "state": launch_state, "step": prior.get("step", 1),
            "activity": launch_activity,
            "remaining": prior.get("remaining", "Readers, native conversion, provenance and upload-ready packages"),
            "model_calls": prior.get("model_calls", 0) if self.run_id == old_run else 0,
            "cli_settings": dict(self.cli_settings), "issue": prior.get("issue", "") if self.retained_budget_stop else "",
            "owner_inputs": owner_inputs,
            "owner_control_interface_version": 1,
            "master_owner_controls": applied_owner_controls,
            "owner_controls_revision": applied_owner_revision,
            "expected_census_counts": self.expected_counts, "source_names": self.source_names}
        if self.data["issue"]:
            self.data["issue_since_utc"] = prior.get("issue_since_utc", prior.get("updated_utc", now()))
        else:
            self.data.pop("issue_since_utc", None)
            self.data.pop("active_tool_error", None)
        self.stop_path.unlink(missing_ok=True)
        atomic_json(self.state_directory / "execution" / "active.json", {
            "run_id": self.run_id, "pid": os.getpid(), "phase": self.phase,
            "source_run_id": self.source_run_id, "started_utc": now(), "budget_epoch": BUDGET_EPOCH})
        self.ledger = open_master_ledger(self.runtime.budget, self.state_directory, self.identity,
            self.run_id, self.settings["budget_usd"], self.settings["project_budget_usd"], supervisor_lock=self.lock)
        self._initialize_model_routing()
        self.publisher = self.runtime.publication.CensusPublication(self.repository, self.state_directory,
            self.log, self.args.snapshot, enabled=True, publish_every=1, stop_event=self.stop_event)
        self.publisher.owner_controls = self.controls
        context = {"repository": str(self.repository), "runtime": str(self.runtime_directory),
            "python": sys.executable, "parquet_python": str(Path.home() / "substancenet-parquet/bin/python"),
            "private_work": str(self.work_directory), "state_directory": str(self.state_directory),
            "progress_file": str(self.engine_progress_path), "release_directory": str(self.release_directory),
            "parallel_controls": str(self.parallel_controls_path),
            "worker_target": self.settings["requested_workers"], "worker_ceiling": self.settings["max_workers"],
            "model_policy": self.data["model_policy"],
            "conversion_tool": "start_conversion(source_rows=[], table_ids=[])",
            "retained_update_repairs": self._retained_update_repairs(),
            "task_key": self.task_key, "run_id": self.run_id, "source_run_id": self.source_run_id,
            "input_revision": self.args.input_revision, "expected_census_counts": self.expected_counts,
            "handoff_path": str(self.repository / "protocols/parquet_master_handoff.md"),
            "handoff_sha256": self.handoff_sha256,
            "budget_epoch": BUDGET_EPOCH, "budget_ledger": str(self.ledger.path),
            "budget_limits": {"run": self.settings["budget_usd"], "project": self.settings["project_budget_usd"]},
            "stages": STAGES,
            "catalog_module": "substancenet_master_catalog.py",
            "data_module": "substancenet_master_data.py",
            "completion_verifier": "substancenet_master.verify_release",
            "retained_progress": {key: prior.get(key) for key in ("step", "activity", "remaining", "issue")}}
        self.base_messages = [{"role": "developer", "content": RULES},
            {"role": "user", "content": "CURRENT MASTER TASK:\n" + task +
             "\n\nRetained owner controls/rulings (earlier task prose is historical):\n" + controls["planning_instructions"] +
             "\n\nCurrent explicit master budget controls:\n" + json.dumps(self.stage_budget_controls) +
             "\n\nExecution context:\n" + json.dumps(context)}]
        journal = read_json(self.journal_path)
        previous_messages = journal.get("messages", [])
        # The refreshed base includes the complete current owner-control
        # snapshot. Historical injected copies are superseded at this restart.
        history = previous_messages[journal.get("base_message_count", 2):]
        history = [message for message in history if not (
            message.get("role") == "user" and isinstance(message.get("content"), str)
            and message["content"].startswith("Updated owner instructions:\n"))]
        self.messages = list(self.base_messages) + history
        self.pending_tools = journal.get("pending_tools", [])
        self.pending_owner_update = None
        self.previously_completed = prior.get("state") in {"complete", "complete_with_limitations"} and bool(prior.get("verification"))
        from substancenet_master_history import ActionHistory
        self.action_history = ActionHistory(self.task_directory)
        self.action_history.import_recent_receipts(self.task_directory, limit=150)
        if not self.previously_completed:
            from substancenet_master_repairs import RepairAgentPool
            self.repair_pool = RepairAgentPool(self, model=DEFAULT_REPAIR_MODEL)
        self.refresh_controls(fetch=False)
        self.save_journal()
        self.save()
        self.heartbeat(force=True)
        self.publish_progress(required=False)

    def save(self):
        if not hasattr(self, "receipt_path") or not self.data.get("run_id"):
            return
        self.data["cli_settings"] = dict(self.cli_settings)
        issue = self.data.get("issue", "")
        if issue and self.data.get("observed_issue") != issue:
            if self.data.get("observed_issue"):
                self.data["issue_since_utc"] = now()
            else:
                self.data.setdefault("issue_since_utc", now())
        elif not issue:
            self.data.pop("issue_since_utc", None)
        self.data["observed_issue"] = issue
        super().save()
        atomic_json(self.task_directory / "runs" / (self.data["run_id"] + ".json"), self.data)

    def save_journal(self):
        atomic_json(self.journal_path, {"messages": self.messages, "pending_tools": self.pending_tools,
                                       "base_message_count": len(self.base_messages), "version": VERSION})

    def record_plan(self, objective, decisions, next_actions, evidence_paths):
        memory = {"objective": objective, "decisions": decisions,
                  "next_actions": next_actions, "evidence_paths": evidence_paths}
        if not isinstance(objective, str) or not objective.strip() or any(
                not isinstance(values, list) or not all(isinstance(item, str) for item in values)
                for values in (decisions, next_actions, evidence_paths)):
            raise ValueError("Record an objective and lists of concise findings, next actions and evidence paths.")
        encoded = json.dumps(memory, ensure_ascii=False)
        if len(encoded.encode()) > 12000 or self.runtime.controls.safe_text(encoded) != encoded:
            raise ValueError("The durable plan must fit in 12 KB and contain no credentials.")
        self.data["work_memory"] = {**memory, "updated_utc": now()}
        self.save()
        return {"state": "recorded", "next_actions": next_actions}

    def _public_evidence_paths(self, paths):
        if not isinstance(paths, list) or not all(isinstance(value, str) and value for value in paths):
            raise ValueError("Evidence paths must be repository-relative file references.")
        for value in paths:
            relative = Path(value)
            target = (self.repository / relative).resolve()
            if (relative.is_absolute() or not target.is_relative_to(self.repository.resolve())
                    or not target.is_file() or self.runtime.controls.safe_text(value) != value):
                raise ValueError("Evidence must name an existing repository file without credentials: " + value)
        return list(dict.fromkeys(paths))

    def record_delivery_assessment(self, milestones, lower_percent, upper_percent,
                                   basis, assumptions, evidence_paths, next_milestone):
        expected = {"native_outputs", "coverage_provenance", "access_interface", "linked_package"}
        if (not isinstance(milestones, list) or len(milestones) != 4
                or any(not isinstance(item, dict) for item in milestones)
                or {item.get("id") for item in milestones} != expected):
            raise ValueError("Assess native outputs, coverage/provenance, access and the linked package separately.")
        for item in milestones:
            if item.get("state") not in {"pending", "in_progress", "blocked", "complete"} or not str(item.get("detail", "")).strip():
                raise ValueError("Each milestone needs its actual state and a concrete explanation.")
            item["evidence_paths"] = self._public_evidence_paths(item.get("evidence_paths", []))
            if item["state"] == "complete" and not item["evidence_paths"]:
                raise ValueError("A completed milestone needs recorded evidence.")
        evidence = self._public_evidence_paths(evidence_paths)
        if not isinstance(basis, str) or not basis.strip() or not isinstance(next_milestone, str) or not next_milestone.strip():
            raise ValueError("Explain the estimate or missing evidence and name the next deliverable.")
        if not isinstance(assumptions, list) or not all(isinstance(item, str) for item in assumptions):
            raise ValueError("List the estimate's assumptions and uncertainty.")
        if lower_percent is not None or upper_percent is not None:
            if (any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
                    for value in (lower_percent, upper_percent))
                    or not 0 <= lower_percent <= upper_percent <= 100 or not evidence):
                raise ValueError("A whole-product range needs valid bounds, a basis and retained evidence.")
            if lower_percent == 100 and not self.data.get("verification"):
                raise ValueError("Only the verified release can be reported as fully complete.")
        assessment = {"scope": "final_product", "lower_percent": lower_percent,
                      "upper_percent": upper_percent, "basis": basis, "assumptions": assumptions,
                      "evidence_paths": evidence, "updated_utc": now()}
        if lower_percent is None:
            assessment["unavailable_reason"] = basis
        safe = json.dumps({"milestones": milestones, "assessment": assessment, "next": next_milestone})
        if len(safe.encode()) > 16000 or self.runtime.controls.safe_text(safe) != safe:
            raise ValueError("Keep the assessment concise and free of credentials.")
        self.data.update(milestones=milestones, progress_estimate=assessment, next_milestone=next_milestone)
        self.log("delivery_assessment", assessment=assessment, milestones=milestones)
        self.save()
        return {"state": "recorded", "progress_estimate": assessment, "next_milestone": next_milestone}

    def acknowledge_owner_instructions(self, revision, instruction_ids, state, note, evidence_paths):
        current = getattr(self.controls, "planning_revision", None)
        if revision != current:
            raise ValueError("Owner directions changed; review the current revision before acknowledging it.")
        if (state not in {"reviewed", "applied", "blocked"} or not isinstance(instruction_ids, list)
                or not instruction_ids or not all(isinstance(item, str) and item.strip() for item in instruction_ids)
                or not isinstance(note, str) or not note.strip()):
            raise ValueError("Name the reviewed instruction IDs, outcome and concrete explanation.")
        evidence = self._public_evidence_paths(evidence_paths)
        if state == "applied" and not evidence:
            raise ValueError("Application needs an implementation or outcome reference; reading alone is review.")
        receipt = {**self.data.get("owner_inputs", {}), "revision": revision,
                   "instructions_state": state, "instruction_ids": instruction_ids,
                   "note": note, "evidence_paths": evidence, "reviewed_utc": now()}
        encoded = json.dumps(receipt)
        if self.runtime.controls.safe_text(encoded) != encoded:
            raise ValueError("Instruction receipts must not contain credentials.")
        self.controls.acknowledge_instruction_review(revision, state,
            ", ".join(instruction_ids) + ": " + note, worker_revision=VERSION)
        self.data["owner_inputs"] = receipt
        self.log("owner_instruction_outcome", receipt=receipt)
        self.save()
        return receipt

    def search_work_history(self, query, limit):
        if self.action_history is None:
            raise ValueError("The saved action index is unavailable.")
        return {"evidence_kind": "saved_tool_results", "results": self.action_history.search(query, limit)}

    def read_work_result(self, reference, start_byte, max_bytes):
        if self.action_history is None:
            raise ValueError("The saved action index is unavailable.")
        return self.action_history.read(reference, start_byte, max_bytes)

    def execute_pending(self):
        identifiers = [call["call_id"] for call in self.pending_tools]
        try:
            return super().execute_pending()
        finally:
            if self.action_history is not None:
                for identifier in identifiers:
                    receipt = self.task_directory / ("tool-" + hashlib.sha256(identifier.encode()).hexdigest()[:24] + ".json")
                    if receipt.is_file():
                        try:
                            self.action_history.record(receipt)
                        except (OSError, ValueError, sqlite3.Error) as error:
                            # The tool's canonical receipt already governs
                            # replay. A recall-index error cannot undo it.
                            self.data["history_index_issue"] = self.runtime.controls.safe_text(str(error))

    def restart_runtime(self, reason):
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Identify the concrete runtime defect and the published correction.")
        if not self.runtime_correction_publication:
            raise ValueError("Publish the concrete runtime correction through publish_files before requesting its activation.")
        from substancenet_master_workflow import active_conversion
        if self.current_command is not None or active_conversion(self) is not None:
            raise ValueError("Let the current deterministic command finish before restarting its supervisor.")
        self.runtime_restart_requested = True
        self.exit_requested = True
        self.data.update(state="restarting", activity="Activating published runtime repair",
                         restart_reason=self.runtime.controls.safe_text(reason),
                         restart_publication=self.runtime_correction_publication)
        self.save()
        return {"state": "restart_requested", "run_id": self.run_id,
                "spending_action": "Preserve this run, its remaining allowance and the existing project ledger"}

    def _persist_context_exchange(self, exchange):
        """Keep an exact completed exchange before replacing its API context."""
        document = {"version": 1, "kind": "completed_context_exchange", "messages": exchange}
        payload = (json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
        digest = hashlib.sha256(payload).hexdigest()
        path = self.task_directory / ("context-exchange-" + digest + ".json")
        if path.is_symlink() or path.exists() and not path.is_file():
            raise ValueError("The context archive must be an ordinary private file.")
        if path.exists():
            if path.read_bytes() != payload:
                raise ValueError("The existing context archive differs from its content identity; it was preserved.")
        else:
            atomic_json(path, document)
        reference = {"reference": str(path), "sha256": digest, "size_bytes": len(payload)}
        self.data["context_archive"] = {**reference, "archived_utc": now(),
                                        "reason": "Newest completed exchange exceeded the context allowance"}
        self.log("context_exchange_archived", **reference)
        return reference

    def compact_messages(self):
        from substancenet_master_memory import compact_master_messages
        context = {key: self.data.get(key) for key in (
            "step", "activity", "remaining", "issue", "work_memory", "repair_agents")}
        context["full_operation_history"] = str(self.event_path)
        context["repair_results_directory"] = str(self.task_directory / "repair-agents")
        if self.action_history is not None:
            context["recent_execution_evidence"] = self.action_history.recent_summary(limit=4)
            context["recall"] = "Use search_work_history and read_work_result to recover prior findings without rerunning inspection or verification."
        before = len(self.messages)
        original = self.messages
        self.messages = compact_master_messages(self.base_messages, self.messages, context,
            int(self.settings.get("repair_max_input_bytes", 120000)),
            persist_exchange=self._persist_context_exchange)
        if self.messages != original and hasattr(self, "journal_path"):
            # Persist recovery before the next reservation/API request. A
            # restart must not reconstruct the same oversized input again.
            self.save_journal()
            self.save()
        if self.messages != original:
            self.log("context_compacted", retained_items=len(self.messages), previous_items=before,
                     work_memory_retained=bool(self.data.get("work_memory")),
                     action_recall_available=self.action_history is not None)

    def delegate_repairs(self, tasks):
        if self.repair_pool is None or not isinstance(tasks, list) or not 1 <= len(tasks) <= 3:
            raise ValueError("Assign one through three concrete repairs to the active pool.")
        result = [self.repair_pool.start_task(**task) for task in tasks]
        self._service_repair_agents(discover=False)
        self.save()
        return {"assignments": result, "repair_agents": self.data["repair_agents"]}

    def repair_results(self, task_id=None):
        self._service_repair_agents(discover=False)
        results = self.repair_pool.results(consume=False, include_reviewed=True) if self.repair_pool else []
        if task_id is not None:
            results = [item for item in results if item.get("task_id") == task_id]
            if not results:
                raise ValueError("No saved result exists for this repair task.")
        else:
            results = [{key: item.get(key) for key in ("task_id", "summary", "next_action", "result_path",
                        "patch_path", "supervisor_disposition", "supervisor_note", "original_outcomes")}
                       for item in results]
        return {"repair_agents": self.data.get("repair_agents", {}), "results": results}

    def followup_repair(self, task_id, instructions, change, max_calls=None, original_jobs=None):
        if self.repair_pool is None:
            raise ValueError("The repair pool is unavailable.")
        result = self.repair_pool.followup(task_id, instructions, change, max_calls=max_calls, original_jobs=original_jobs)
        self._service_repair_agents(discover=False)
        self.save()
        return result

    def adopt_retained_output(self, family, task_id, output_root, manifest):
        from substancenet_master_reconcile import associate_existing_output
        result = associate_existing_output(self.work_directory, family=family, task_id=task_id,
                                           output_root=output_root, manifest=manifest)
        self._capture_original_advancement()
        self.save()
        return result

    def resolve_repair(self, task_id, disposition, note, original_outcomes=None):
        if self.repair_pool is None:
            raise ValueError("The repair pool is unavailable.")
        result = self.repair_pool.acknowledge(task_id, disposition, note, original_outcomes=original_outcomes)
        self.data["repair_agents"] = self.repair_pool.snapshot()
        if disposition == "resolved":
            self._capture_original_advancement()
        self.save()
        return result

    @staticmethod
    def _failure_signature(message):
        message = str(message or "Unclassified failure")
        # Different byte offsets are one reader defect; preserve source paths,
        # selectors and error classes so unrelated defects remain separate.
        return re.sub(r"\bposition \d+", "position <offset>", message)

    def _retained_update_repairs(self):
        from substancenet_master_resume_parallel import pending_update_repair_candidates
        if getattr(self, "state_directory", None) is None:
            return []
        try:
            return pending_update_repair_candidates(self.state_directory, self.work_directory)
        except (OSError, ValueError) as error:
            self.data["repair_discovery_issue"] = self.runtime.controls.safe_text(str(error))
            return []

    def _repair_candidates(self):
        """Group retained journal and census gaps without inspecting payloads."""
        groups = {}
        path = self.work_directory / "parallel_batches.sqlite3"
        if path.is_file():
            database = None
            try:
                database = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=.2)
                deadline = time.monotonic() + 5
                database.set_progress_handler(lambda: int(time.monotonic() >= deadline), 1000)
                rows = database.execute("""SELECT family,state,task_id,json_extract(payload,'$.message')
                    FROM jobs WHERE state IN ('failed','held')
                    AND family NOT LIKE '%-private-pilot' ORDER BY family,state,task_id""")
                for family, state, task_id, message in rows:
                    signature = self._failure_signature(message)
                    key = (family, state, signature)
                    group = groups.setdefault(key, {"family": family, "state": state, "tables": 0,
                        "sample_task_id": task_id, "message": message or "", "failure_signature": signature,
                        "original_jobs": []})
                    group["tables"] += 1
                    if len(group["original_jobs"]) < 5:
                        group["original_jobs"].append({"family": family, "task_id": task_id})
            except (OSError, ValueError, sqlite3.Error) as error:
                self.data["repair_discovery_issue"] = self.runtime.controls.safe_text(str(error))
                for group in groups.values():
                    group["count_scope"] = "partial journal read; group size is a lower bound"
            finally:
                if database is not None:
                    database.close()
        if not groups:
            for issue in self.data.get("engine", {}).get("issues", []):
                if issue.get("state") not in {"failed", "held"}:
                    continue
                family = issue.get("family", "unclassified")
                signature = self._failure_signature(issue.get("message"))
                key = (family, issue["state"], signature)
                groups.setdefault(key, {"family": family, "state": issue["state"],
                    "sample_task_id": issue.get("task_id"), "message": issue.get("message", ""),
                    "failure_signature": signature, "count_scope": "published sample"})
        from substancenet_master_coverage import census_repair_candidates
        from substancenet_master_workflow import active_conversion
        broad = self.data.get("last_census_dispatch", self.data.get("conversion_job", {}))
        drained = (broad.get("state") == "completed" and not broad.get("source_rows")
                   and not broad.get("table_ids") and active_conversion(self) is None
                   and not (getattr(self, "current_command", None) is not None
                            and self.data.get("current_operation_bulk")))
        self._capture_file_coverage(force=drained)
        if self.data.get("file_coverage", {}).get("state") == "measured":
            try:
                for candidate in census_repair_candidates(self.work_directory, include_unadmitted=drained):
                    groups[(candidate["family"], candidate["state"], candidate["failure_signature"])] = candidate
            except (OSError, ValueError, sqlite3.Error) as error:
                self.data["repair_discovery_issue"] = self.runtime.controls.safe_text(str(error))
        for candidate in self._retained_update_repairs():
            groups[(candidate["family"], candidate["state"], candidate["failure_signature"])] = candidate
        # Eligibility is checked by the dispatcher BEFORE its admission limit.
        # Large previously attempted groups cannot hide a smaller new defect.
        return sorted(groups.values(), key=lambda item: (item.get("priority", 1), -item.get("tables", 0),
            item["family"], item["state"], item["failure_signature"]))

    def _previous_repair_attempt(self, pool, candidate, identifier):
        matches = []
        for task in pool.tasks.values():
            assignment = task.get("assignment", {})
            if not assignment and len(task.get("messages", [])) > 1:
                try:
                    assignment = json.loads(task["messages"][1]["content"])
                except (KeyError, TypeError, ValueError):
                    assignment = {}
            evidence = assignment.get("evidence")
            while isinstance(evidence, dict) and isinstance(evidence.get("original_evidence"), dict):
                evidence = evidence["original_evidence"]
            same = (isinstance(evidence, dict) and evidence.get("family") == candidate["family"]
                    and evidence.get("state") == candidate["state"]
                    and self._failure_signature(evidence.get("message")) == candidate["failure_signature"])
            if same or task.get("task_id", "").startswith(identifier):
                matches.append(task)
        return max(matches, key=lambda item: item.get("created_utc", "")) if matches else None

    def _source_label(self, family):
        match = re.search(r"row-(\d+)", family)
        source = str(int(match.group(1))) if match else {"geography": "1", "population": "2", "lehd": "56"}.get(family)
        name = getattr(self, "source_names", {}).get(source)
        return name + " (" + family + ")" if name else family

    def _service_repair_agents(self, discover=True):
        pool = self.repair_pool
        if pool is None or self._servicing_repairs:
            return
        self._servicing_repairs = True
        try:
            admit = (not self.stop_event.is_set() and not self.stop_path.exists()
                     and self.settings.get("action") == "run"
                     and self.data.get("state") not in {"blocked_budget", "stopped", "waiting_for_owner", "paused_by_owner"}
                     and not self.completed and not self.exit_requested)
            pool.tick(admit=admit)
            snapshot = pool.snapshot()
            # Returned findings need integration, but occupy no API/process
            # execution slot. Continue independent repairs during conversion.
            unresolved = snapshot["active"] + snapshot["queued"]
            if (admit and discover and unresolved < snapshot["ceiling"]
                    and time.monotonic() - self._last_repair_discovery >= 30):
                self._last_repair_discovery = time.monotonic()
                for candidate in self._repair_candidates():
                    from substancenet_master_workflow import active_conversion
                    if active_conversion(self) and any(text in candidate.get("message", "") for text in (
                            "Requires source role or derivation reconciliation",
                            "CSV selector is not the whole asset", "Source selector is not a scoped source artifact path")):
                        # The shared census dispatcher is already retrying
                        # these corrected implementation gates deterministically.
                        continue
                    key = json.dumps([candidate["family"], candidate["state"], candidate["failure_signature"]])
                    identifier = "auto-" + hashlib.sha256(key.encode()).hexdigest()[:20]
                    previous = self._previous_repair_attempt(pool, candidate, identifier)
                    if previous is not None:
                        if (previous.get("state") != "blocked" or not previous.get("result")
                                or previous.get("request_id") or previous.get("capabilities_version", 1) >= 4):
                            continue
                        identifier += "-capability-4"
                        if identifier in pool.tasks:
                            continue
                        candidate = {**candidate, "previous_task_id": previous["task_id"],
                            "previous_result": str(self.task_directory / "repair-agents" / previous["task_id"] / "result.json"),
                            "previous_findings": {field: str(previous["result"].get(field, ""))[:2500]
                                for field in ("summary", "diagnosis", "next_action")}}
                    pool.start_task(identifier,
                        "Integrate preserved local code repairs" if candidate.get("repair_receipt") else
                        "Resolve " + self._source_label(candidate["family"]) + " " + candidate["state"] + " jobs",
                        "Resolve the assigned engineering defect using retained code, the completed census and prior findings. "
                        "Its recorded input file/source links are established evidence, not a request for a new census. "
                        "Fix shared scripts for matching failures instead of adding one-file exceptions. "
                        "Request a concrete supervisor resource/tool escalation when your tools cannot read the evidence. "
                        "Use the private engineering workspace to implement and run a focused check when code is needed. "
                        "Return the patch, check evidence and a scoped original-job retry/adoption action. "
                        "The supervisor owns production writes and integration. Preserve identities, source meaning, "
                        "private dispositions and existing receipts. Retrieve prior findings before further investigation. "
                        "Census-only gaps may have no journal job yet; resolve their recorded IDs into a reusable "
                        "reader or table mapping and let the supervisor admit that work. Do not redo collection or census. "
                        "Journal: work/parallel_batches.sqlite3; catalog: work/inputs/catalog.sqlite3; "
                        "file worklist: work/file-coverage.sqlite3.",
                        evidence=candidate)
                    unresolved += 1
                    if unresolved >= snapshot["ceiling"]:
                        break
                pool.tick(admit=admit)
            self.data["repair_agents"] = pool.snapshot()
        finally:
            self._servicing_repairs = False

    def request(self):
        from substancenet_master_workflow import poll_conversion
        conversion = poll_conversion(self)
        if conversion.get("state") in {"completed", "failed", "stopped"} and conversion.get("operation_id") != getattr(self, "_last_conversion_notice", None):
            self._last_conversion_notice = conversion.get("operation_id")
            self.messages.append({"role": "user", "content": "Deterministic conversion returned. Reuse its output map and source references; integrate shared repairs before a scoped retry.\n" + json.dumps(conversion)})
        self._service_repair_agents()
        if self.repair_pool is not None:
            results = self.repair_pool.results(consume=True)
            if results:
                self.messages.append({"role": "user", "content":
                    "Completed repair-agent findings. Integrate useful proposals, run only the scoped check/retry, "
                    "and record each disposition with resolve_repair. Full patches remain at the supplied private paths.\n" +
                    json.dumps([{**result, "patch": (result.get("patch") or "")[:6000]} for result in results], ensure_ascii=False)})
                self.save_journal()
        return super().request()

    def close(self):
        from substancenet_master_workflow import poll_conversion
        poll_conversion(self, stop=True)
        if self.repair_pool is not None:
            self.stop_event.set()
            settling = self.repair_pool.snapshot()["active"]
            self.repair_pool.close()
            self.data["repair_agents"] = self.repair_pool.snapshot()
            self.save()
            if settling and self.publisher is not None:
                self.publish_progress(required=False)
        if self.action_history is not None:
            self.action_history.close()
            self.action_history = None
        super().close()

    def _read_engine_progress(self):
        try:
            if self.engine_progress_path.is_file():
                if self.engine_progress_path.stat().st_size > 2 * 1024 * 1024:
                    raise ValueError("The engine progress summary exceeds 2 MiB; keep detailed tables in the job journal.")
                value = read_json(self.engine_progress_path)
                if not isinstance(value, dict):
                    raise ValueError("The engine progress summary must be an object.")
                safe = self.runtime.controls.safe_text(json.dumps(value, ensure_ascii=False))
                self.data["engine"] = json.loads(safe)
                self.data.pop("progress_read_issue", None)
        except (OSError, ValueError) as error:
            self.data["progress_read_issue"] = self.runtime.controls.safe_text(str(error))
        return self.data.get("engine", {})

    def _sample_resources(self):
        from substancenet_storage_finish import memory_limits, process_tree_rss
        sample = memory_limits()
        sample["process_tree_rss_bytes"] = process_tree_rss(os.getpid())
        sample["disk_free_bytes"] = shutil.disk_usage(self.work_directory).free
        return sample

    def _capture_original_advancement(self):
        """Compare original task identities in the retained metadata journal.

        The private checkpoint retains sets, so a pilot, repeated retry or
        idempotent adoption cannot create an additional completion event.
        """
        from substancenet_master_outcomes import original_task_counts
        database = self.work_directory / "parallel_batches.sqlite3"
        if not database.is_file():
            return
        try:
            metadata = []
            for path in (database, database.with_name(database.name + "-wal")):
                if path.exists():
                    info = path.stat()
                    metadata.append((path.name, info.st_size, info.st_mtime_ns))
            current = getattr(self, "_current_original_outcomes", None)
            if current is None or metadata != getattr(self, "_original_journal_metadata", None):
                current = original_task_counts(self.work_directory, include_identities=True)
                self._current_original_outcomes = current
                self._original_journal_metadata = metadata
            if current.get("known_original_tables") is None:
                return
            checkpoint_path = self.task_directory / "original-outcomes-checkpoint.json"
            if not hasattr(self, "_original_outcome_checkpoint"):
                baseline = read_json(checkpoint_path)
                if not baseline:
                    baseline = {**current, "observed_utc": now(), "milestones_complete": []}
                    atomic_json(checkpoint_path, baseline)
                self._original_outcome_checkpoint = baseline
            baseline = self._original_outcome_checkpoint
            completed = set(current["completed_original_task_ids"])
            adopted = set(current["adopted_original_task_ids"])
            newly_complete = completed - set(baseline.get("completed_original_task_ids", []))
            newly_adopted = adopted - set(baseline.get("adopted_original_task_ids", []))
            withdrawn = set(baseline.get("completed_original_task_ids", [])) - completed
            milestone_ids = [item["id"] for item in self.data.get("milestones", [])
                             if isinstance(item, dict) and item.get("state") == "complete"]
            new_milestones = sorted(set(milestone_ids) - set(baseline.get("milestones_complete", [])))
            observed = now()
            details = []
            if withdrawn:
                details.append(f"{len(withdrawn)} previously complete original tasks now require attention.")
            prior_observed = getattr(self, "_last_observed_original_progress", (
                set(baseline.get("completed_original_task_ids", [])),
                set(baseline.get("adopted_original_task_ids", [])),
                set(baseline.get("milestones_complete", []))))
            if (completed - prior_observed[0] or adopted - prior_observed[1]
                    or set(milestone_ids) - prior_observed[2]):
                self.data["last_advancement_utc"] = observed
            self._last_observed_original_progress = (completed, adopted, set(milestone_ids))
            self.data["original_task_counts"] = {key: value for key, value in current.items()
                                                 if not key.endswith("_task_ids")}
            self.data["advancement"] = {
                "since_utc": baseline["observed_utc"], "until_utc": observed,
                "original_tasks_resolved": len(newly_complete), "outputs_adopted": len(newly_adopted),
                "milestones_completed": new_milestones, "intermediate_progress": details,
                "evidence_paths": ["master/" + self.args.snapshot + "/progress.json"],
                "basis": "Set differences of canonical original task IDs in retained job metadata; private pilot families excluded.",
                "last_advancement_utc": self.data.get("last_advancement_utc")}
            self.data.pop("original_outcome_tracking_issue", None)
        except (OSError, ValueError, KeyError, sqlite3.Error) as error:
            # A reporting failure cannot invalidate conversion or manufacture a
            # fresh measurement. Keep the last successful interval and explain.
            self.data["original_outcome_tracking_issue"] = self.runtime.controls.safe_text(str(error))

    def _checkpoint_original_advancement(self):
        current = getattr(self, "_current_original_outcomes", None)
        interval = self.data.get("advancement", {})
        if current is None or not interval.get("until_utc") or self.data.get("original_outcome_tracking_issue"):
            return
        checkpoint = {**current, "observed_utc": interval["until_utc"],
                      "milestones_complete": [item["id"] for item in self.data.get("milestones", [])
                          if isinstance(item, dict) and item.get("state") == "complete"]}
        atomic_json(self.task_directory / "original-outcomes-checkpoint.json", checkpoint)
        self._original_outcome_checkpoint = checkpoint

    def _worker_capacity(self, progress):
        from substancenet_master_workflow import conversion_operation_id
        resources = progress.get("resources", {})
        current_id = conversion_operation_id(self)
        current = (not current_id or progress.get("operation_id") == current_id)
        workers = progress.get("workers", [])
        active = resources.get("active_workers")
        if type(active) is not int:
            active = sum(isinstance(item, dict) and item.get("state") == "running" for item in workers)
        admitted = resources.get("admitted_workers")
        if type(admitted) is not int:
            admitted = None
        reason = resources.get("throttling_reason")
        if current_id is None:
            active, admitted = 0, None
            reason = "No conversion coordinator is running"
        elif not current:
            active, admitted = 0, None
            reason = "Awaiting current parallel coordinator metrics"
        current_metrics = {} if current_id is not None and current else {
            "worker_rss_bytes": {}, "process_pool_workers": 0}
        return {**current_metrics, "requested_workers": self.settings.get("requested_workers"),
                "configured_workers": self.settings.get("max_workers"),
                "admitted_workers": admitted, "active_workers": active,
                "throttling_reason": reason}

    def heartbeat(self, force=False):
        if not hasattr(self, "settings") or not self.data.get("run_id"):
            return
        # The parent's API wait loop calls heartbeat frequently. Service child
        # requests before the display throttle so independent work progresses.
        from substancenet_master_workflow import conversion_operation_id, poll_conversion
        if ((getattr(self, "stop_path", None) is not None and self.stop_path.exists())
                or self.settings.get("action") == "stop"):
            self.stop_event.set()
        poll_conversion(self)
        self._service_repair_agents()
        if not force and time.monotonic() - self.last_heartbeat < float(self.settings.get("shell_seconds", 30)):
            return
        self.last_heartbeat = time.monotonic()
        progress = self._read_engine_progress()
        current_bulk = conversion_operation_id(self) is not None and progress.get("operation_id") == conversion_operation_id(self)
        engine_stage = progress.get("stage")
        if current_bulk and type(engine_stage) is int and engine_stage in STAGES:
            self.data["step"] = engine_stage
        self.data["resources"] = {**progress.get("resources", {}), **self._sample_resources(), **self._worker_capacity(progress)}
        self._capture_original_advancement()
        self._capture_file_coverage()
        self.save()
        print(render_terminal(self.data, self.expected_counts), flush=True)
        if (self.publisher is not None and not self._publishing
                and time.monotonic() - self.last_publication >= float(self.settings.get("github_seconds", 300))):
            self.publish_progress(required=False)

    def tick(self, allow_pause=False):
        if time.monotonic() - self.last_controls >= float(self.settings.get("controls_seconds", 15)):
            # Fetched owner targets must reach a long foreground batch without
            # waiting for its completion or a model decision between files.
            fetch = time.monotonic() - self.last_remote_control_fetch >= 60
            self.refresh_controls(fetch=fetch)
        if self.stop_path.exists() or self.settings.get("action") == "stop":
            self.stop_event.set()
        if self.args.minutes and time.monotonic() - self.started >= self.args.minutes * 60:
            self.stop_event.set()
        if self.settings.get("action") == "pause" and self.data.get("state") != "blocked_budget":
            if self.data.get("state") != "paused_by_owner":
                self.data["activity_before_pause"] = self.data.get("activity")
            self.data.update(state="paused_by_owner", activity="Waiting for the current owner run control")
        elif self.data.get("state") == "paused_by_owner" and self.settings.get("action") == "run":
            self.data.update(state="running", activity=self.data.pop("activity_before_pause", None) or "Resuming retained work")
        self.heartbeat()
        if self.stop_event.is_set():
            raise InterruptedError("Master stop received; completed conversion work, journal and spending are retained.")
        while allow_pause and self.settings.get("action") == "pause":
            self.data.update(state="paused_by_owner", activity="Waiting for the current owner run control")
            time.sleep(.5)
            self.tick(allow_pause=False)

    def _capture_file_coverage(self, *, force=False):
        from substancenet_master_coverage import collect_file_coverage
        try:
            self.data["file_coverage"] = collect_file_coverage(self.work_directory, force=force)
            self.data.pop("file_coverage_issue", None)
        except (OSError, ValueError, sqlite3.Error) as error:
            self.data["file_coverage_issue"] = self.runtime.controls.safe_text(str(error))

    def _write_progress(self):
        from substancenet_master_workflow import conversion_operation_id
        progress = self._read_engine_progress()
        self._capture_original_advancement()
        self._capture_file_coverage()
        record = {name: self.data.get(name) for name in (
            "version", "run_id", "task_key", "snapshot", "input_revision", "state", "step", "activity", "remaining",
            "issue", "updated_utc", "model_calls", "spending", "settings", "budget_epoch", "resources", "publication",
            "repair_agents", "expected_census_counts", "source_names", "current_operation_id", "current_operation_bulk",
            "current_operation_finished_utc", "progress_estimate", "milestones", "advancement",
            "owner_action", "owner_inputs", "next_milestone", "issue_since_utc", "family_outcomes",
            "original_task_counts", "original_outcome_tracking_issue", "last_advancement_utc",
            "master_owner_controls", "owner_control_interface_version", "owner_controls_revision",
            "file_coverage", "file_coverage_issue", "model_policy", "conversion_job", "source_document_map",
            "master_product_verification")}
        record["resources"] = {**(record.get("resources") or {}), **self._worker_capacity(progress)}
        if isinstance(record.get("repair_agents"), dict):
            repairs = record["repair_agents"]
            projected = {key: repairs.get(key) for key in (
                "active", "reasoning", "executing_checks", "requested", "ceiling", "queued", "ready", "blocked")}
            projected["reason"] = ("Independent repairs are executing" if repairs.get("active") else
                "Repair results await supervisor integration" if repairs.get("ready") else
                "Retained task receipts describe remaining engineering work")
            projected["tasks"] = []
            for task in repairs.get("tasks", []):
                item = {key: task.get(key) for key in ("task_id", "activity", "state", "model_calls", "follows_task_id")}
                configuration = task.get("configuration") or {}
                item["model"] = configuration.get("model")
                item["reasoning_effort"] = configuration.get("reasoning_effort")
                item["granted_limits"] = {key: value for key, value in (configuration.get("limits") or {}).items()
                                          if type(value) in {int, float}}
                escalation = task.get("escalation") or {}
                code = escalation.get("reason_code") or task.get("reason_code")
                item["reason_code"] = code if isinstance(code, str) and re.fullmatch(r"[a-z0-9_]{1,80}", code) else None
                item["reason"] = ("Supervisor capability decision required" if escalation else
                    "Repair result awaits supervisor integration" if task.get("state") == "ready" else
                    "Retained engineering blocker; private task receipt contains details" if task.get("state") == "blocked" else
                    "Independent repair work")
                projected["tasks"].append(item)
            # Free-form child evidence and escalation text stay in the private
            # repair journal; the public report contains execution metadata.
            record["repair_agents"] = projected
        if isinstance(record.get("model_policy"), dict):
            record["model_policy"] = {key: record["model_policy"].get(key) for key in (
                "supervisor_model", "supervisor_reasoning_effort", "repair_model", "repair_reasoning_effort",
                "preferred_supervisor_model", "accounting_note")}
        if isinstance(record.get("master_product_verification"), dict):
            record["master_product_verification"] = {key: record["master_product_verification"].get(key) for key in (
                "state", "scope", "input_revision", "manifest", "counts", "file_coverage", "verified_utc",
                "missing_table_locators", "unavailable_members", "public_release_ready", "originals_package_assembled")}
        if isinstance(record.get("conversion_job"), dict):
            record["conversion_job"] = {key: record["conversion_job"].get(key) for key in (
                "state", "operation_id", "pid", "started_utc", "finished_utc", "exit_code", "source_rows")}
        current_bulk = conversion_operation_id(self) is not None and progress.get("operation_id") == conversion_operation_id(self)
        if current_bulk:
            record["activity"] = progress.get("activity") or record["activity"]
        record.update(counts=progress.get("counts", {}),
                      workers=progress.get("workers", []) if current_bulk else [],
                      issues=progress.get("issues", []),
                      engine_last_activity=progress.get("activity"),
                      publication_preparation=progress.get("publication_preparation", "not yet assembled"))
        if isinstance(progress.get("coverage"), dict):
            record["coverage"] = progress["coverage"]
        prefix = "master/" + self.args.snapshot
        output = self.repository / prefix
        output.mkdir(parents=True, exist_ok=True)
        atomic_json(output / "progress.json", record)
        (self.repository / "MASTER_PROGRESS.md").write_text(render_markdown(record, self.expected_counts))
        block = render_status_block(record, self.expected_counts)
        status_path = self.repository / "STATUS.md"
        original = status_path.read_text() if status_path.exists() else "# SubstanceNet status\n"
        status_path.write_text(merge_status_block(original, block))
        return [prefix + "/progress.json", "MASTER_PROGRESS.md", "STATUS.md"]

    def publish_progress(self, required=False):
        if self._publishing:
            return {"state": "in_progress"}
        self._publishing = True
        self.last_publication = time.monotonic()
        try:
            result = self.publish_files(self._write_progress(), "Report Parquet master progress")
            if result.get("state") == "published":
                self._checkpoint_original_advancement()
            if required and result.get("state") != "published":
                raise RuntimeError("Master progress publication is pending: " + str(result.get("reason", result)))
            return result
        except Exception as error:
            self.data["reporting_issue"] = self.runtime.controls.safe_text(str(error))
            self.log("master_publication_pending", reason=self.data["reporting_issue"])
            if required:
                raise
            return {"state": "local_only", "reason": self.data["reporting_issue"]}
        finally:
            self._publishing = False

    def update_progress(self, step, activity, remaining, issue):
        if type(step) is not int or step not in STAGES:
            raise ValueError("Master stage must be an integer from 1 through 6.")
        self.data.update(step=step, activity=activity, remaining=remaining, issue=issue, state="running")
        self.heartbeat(force=True)
        return self.publish_progress(required=False)

    def publish_files(self, paths, message):
        protected = {self.repository / name for name in (
            "master_controls.json", "MASTER.md", "AGENTS.md", "OVERRIDES.md",
            "protocols/parquet_master_handoff.md", "protocols/standing_rules.md",
            "protocols/dataset_specification.md")}
        runtime_paths = []
        for name in paths:
            candidate = Path(name)
            candidate = candidate.resolve() if candidate.is_absolute() else (self.repository / candidate).resolve()
            if candidate in protected:
                raise ValueError("Owner controls and binding task documents are not model-generated publication paths; preserve the fetched owner version: " + str(name))
            if (candidate.parent == self.repository and candidate.suffix == ".py"
                    and (candidate.name.startswith("substancenet_master")
                         or candidate.name == "substancenet_census_closeout.py")):
                runtime_paths.append(candidate.name)
        publication = super().publish_files(paths, message)
        if runtime_paths and publication.get("state") == "published":
            # Progress publication cannot authorize a runtime activation. This
            # record is deliberately process-local: resuming an old journal
            # must not turn an earlier code publication into a restart loop.
            self.runtime_correction_publication = {
                "state": "published", "commit": publication.get("commit"),
                "paths": sorted(set(runtime_paths)), "time": now()}
            self.data["runtime_correction_publication"] = self.runtime_correction_publication
            self.save()
        return publication

    def run_shell(self, command, description, timeout_seconds=None, bulk_conversion=None):
        from substancenet_master_workflow import active_conversion, command_environment
        if not command.strip() or self.runtime.controls.safe_text(command) != command:
            raise ValueError("Use a nonempty command without credential values.")
        known_batch = launches_supervisor(command, {"substancenet_master_batch.py", "substancenet_master_dispatch.py"})
        if known_batch:
            bulk_conversion = True
        elif type(bulk_conversion) is not bool:
            raise ValueError("A saved pre-parallel shell request was not executed. Reconcile its outputs and reissue it with explicit bulk_conversion=true for bulk conversion or false for inspection/reader development.")
        if re.search(r"\bgit\s+(?:-C\s+\S+\s+)?push\b", command):
            raise ValueError("Use publish_files so existing publication guards run.")
        if launches_supervisor(command, {"substancenet_execution_census.py", "substancenet_supervisor.py", "substancenet_run.py", "substancenet_storage_finish.py", "substancenet_census_closeout.py"}) and not re.search(r"--(?:status|help)\b", command):
            raise ValueError("Master work must not restart a completed collection, census or cleanup supervisor.")
        if launches_supervisor(command, {"substancenet_master.py"}) and not re.search(r"--(?:status|help|check)\b", command):
            raise ValueError("Use deterministic conversion workers; do not launch a competing master supervisor.")
        if timeout_seconds is not None and (not math.isfinite(timeout_seconds) or timeout_seconds <= 0):
            raise ValueError("A command timeout must be positive or null.")
        if bulk_conversion and active_conversion(self) is not None:
            return {"state": "running", "conversion": self.data["conversion_job"],
                    "command_started": False, "message": "The census-wide pool already owns production conversion. Review repairs or wait_for_work while it drains; no second coordinator was started."}
        operation_id = uuid.uuid4().hex
        self.data.update(activity=description, state="running", current_operation_id=operation_id,
                         current_operation_bulk=bulk_conversion)
        self.log("operation_started", message=description, operation_id=operation_id)
        self.heartbeat()
        path = self.task_directory / ("shell-" + uuid.uuid4().hex[:12] + ".log")
        environment = command_environment(self, operation_id)
        started = time.monotonic()
        parallel_guard = ParallelBatchGuard(operation_id, started) if bulk_conversion else None
        self.last_parallel_probe = 0.0
        with path.open("w+b") as stream:
            os.chmod(path, 0o600)
            process = subprocess.Popen(["bash", "-c", command], cwd=self.repository, env=environment,
                stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            self.current_command = process
            try:
                while process.poll() is None:
                    self.tick()
                    if parallel_guard is not None and time.monotonic() - self.last_parallel_probe >= 1:
                        self.last_parallel_probe = time.monotonic()
                        progress = self._read_engine_progress()
                        report_identity = self.engine_progress_path.stat().st_mtime_ns if self.engine_progress_path.is_file() else None
                        try:
                            parallel_guard.observe(progress, self.last_parallel_probe, report_identity=report_identity)
                        except ParallelBatchError as error:
                            self.data["parallel_violation"] = {"operation_id": operation_id, "reason": str(error), "time": now()}
                            self.data["issue"] = str(error)
                            self.log("parallel_dispatch_failure", reason=str(error))
                            raise
                    if timeout_seconds is not None and time.monotonic() - started > timeout_seconds:
                        raise TimeoutError("The selected command timeout elapsed; existing outputs and journal are retained.")
                    time.sleep(.25)
            finally:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGTERM)
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait()
                self.current_command = None
                self.data["current_operation_finished_utc"] = now()
                self.data["resources"] = {**self.data.get("resources", {}), **self._worker_capacity(self._read_engine_progress())}
            stream.seek(0, os.SEEK_END)
            total = stream.tell()
            stream.seek(max(0, total - 16000))
            output = self.runtime.controls.safe_text(stream.read().decode("utf-8", "replace"))
        self._read_engine_progress()
        if process.returncode == 0:
            self.data["operation_generation"] = int(self.data.get("operation_generation", 0)) + 1
        return {"exit_code": process.returncode, "output": output, "log": str(path), "output_bytes": total,
                "operation_id": operation_id, "bulk_conversion": bulk_conversion,
                "seconds": round(time.monotonic() - started, 3), "tail_only": total > 16000}

    def write_file(self, path, content):
        candidate = Path(path).expanduser()
        candidate = (self.repository / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
        if candidate in {self.repository / "MASTER.md", self.repository / "master_controls.json",
                         self.repository / "protocols" / "parquet_master_handoff.md"}:
            raise ValueError("Preserve the current owner task and budget controls; implement code and record evidence separately.")
        changed = not candidate.is_file() or candidate.read_text() != content
        result = super().write_file(path, content)
        if changed:
            self.data["operation_generation"] = int(self.data.get("operation_generation", 0)) + 1
        return result

    def operation_evidence(self):
        files = [self.repository / name for name in (
            "substancenet_master.py", "substancenet_master_catalog.py", "substancenet_master_data.py", "substancenet_master_batch.py",
            "MASTER.md", "master_controls.json")]
        files += [self.engine_progress_path, self.parallel_controls_path, self.release_directory / "release_manifest.json"]
        # Failed-command retries compare cheap task/code metadata, never a
        # recursive source scan or historical dataset versions.
        state = []
        for path in files:
            if path.is_file():
                item = path.stat()
                state.append((str(path), item.st_size, item.st_mtime_ns))
        return hashlib.sha256(json.dumps([state, self.data.get("settings", {}),
            self.data.get("operation_generation", 0), getattr(self.controls, "revision", None)], sort_keys=True).encode()).hexdigest()

    def ask_question(self, key, title, detail, options, decision_kind):
        if decision_kind not in {"scientific_choice", "missing_access", "release_metadata"}:
            raise ValueError("Routine implementation failures are technical work, not owner decisions.")
        identifier = self.controls.question("parquet-master:" + decision_kind + ":" + key, title, detail, options=options)
        path = self.repository / "QUESTIONS.md"
        original = path.read_text() if path.exists() else "# Questions\n"
        path.write_text(merge_question_sections(original, self.controls.render_questions(original)))
        return {"question_id": identifier, **self.publish_files(["QUESTIONS.md"], "Report concrete Parquet master question")}

    def resolve_question(self, identifier, resolution):
        self.controls.poll(fetch=False)
        questions = read_json(self.state_directory / "census/questions.json").get("questions", {})
        key = next((key for key, item in questions.items() if item.get("id") == identifier), None)
        if key is None:
            raise ValueError("The requested question is absent from the current local question catalog.")
        self.controls.resolve_question(key, resolution)
        path = self.repository / "QUESTIONS.md"
        original = path.read_text()
        path.write_text(merge_question_sections(original, self.controls.render_questions(original), identifier, resolution))
        return {"resolved": identifier, "publication_required": "QUESTIONS.md"}

    def wait_for_owner(self, question_id, reason):
        progress = self._read_engine_progress()
        counts = progress.get("counts", {})
        held = progress.get("held_tasks", [])
        if type(counts.get("runnable_tasks")) is not int or counts["runnable_tasks"] != 0 or not held:
            raise ValueError("Waiting requires deterministic evidence that independent runnable work is exhausted and concrete held tasks remain.")
        questions = read_json(self.state_directory / "census" / "questions.json").get("questions", {})
        question = next((item for item in questions.values() if item.get("id") == question_id), None)
        if not question or question.get("resolution") or not str(question.get("key", "")).startswith("parquet-master:"):
            raise ValueError("The requested master question is not open.")
        if not reason.strip():
            raise ValueError("Describe the concrete missing decision or access.")
        self.data.update(state="waiting_for_owner", activity="Awaiting " + question_id, issue=reason,
                         waiting_question=question_id, remaining=f"{len(held)} held tasks")
        self.publish_progress(required=True)
        self.exit_requested = True
        self.save()
        return {"state": "waiting_for_owner", "question_id": question_id, "reason": reason}

    def finish(self, summary):
        self.tick()
        evidence = verify_release(self.release_directory, snapshot=self.args.snapshot,
                                  input_revision=self.args.input_revision, census_counts=self.expected_counts)
        self.data.update(state=evidence["state"], step=6, activity=summary, remaining="Public deposit is separate; implementation package is upload-ready.",
                         issue="", verification=evidence, deposit_state="upload_ready_not_published")
        relative = "master/" + self.args.snapshot + "/COMPLETION.json"
        atomic_json(self.repository / relative, {**evidence, "run_id": self.run_id,
            "budget_epoch": BUDGET_EPOCH, "spending": self.ledger.totals(),
            "release_directory": str(self.release_directory)})
        result_relative = "results/" + self.run_id + ".md"
        result_path = self.repository / result_relative
        result_path.parent.mkdir(parents=True, exist_ok=True)
        result_path.write_text("# Parquet master build\n\n" + summary + "\n\n" +
            f"State: `{evidence['state']}`. Master: `{evidence['master_build_id']}`. Release: `{evidence['release_collection_id']}`.\n\n" +
            f"Packaged files: {evidence['physical_files']}; bytes: {evidence['physical_bytes']}.\n\n" +
            "The linked package is upload-ready. No public data deposit was performed by this runner.\n\n" +
            f"[Completion evidence](../{relative})\n")
        publication = self.publish_files(self._write_progress() + [relative, result_relative], "Complete native Parquet master implementation")
        if publication.get("state") != "published":
            self.data["state"] = "awaiting_publication"
            self.save()
            raise RuntimeError("The master package is ready, but completion report publication remains pending.")
        self.data["publication"] = publication
        self.completed = True
        self.controls.acknowledge_instruction_review(self.controls.planning_revision, "in_effect",
            "Native Parquet master package passed the completion gate; implementation report published. Public data deposit remains separate.",
            worker_revision=VERSION)
        self.save()
        self.heartbeat(force=True)
        return evidence

    def finish_master_product(self, summary):
        from substancenet_master_sources import verify_master_product
        from substancenet_master_workflow import active_conversion
        self.tick()
        if active_conversion(self) is not None or self.current_command is not None:
            raise ValueError("Let the active deterministic work settle before recording the completed master.")
        evidence = verify_master_product(self.work_directory)
        if evidence.get("state") != "master_ready":
            self.data["master_product_verification"] = evidence
            self.save()
            raise ValueError("Master/source-map work remains: " + json.dumps(evidence.get("issues", []))[:4000])
        if evidence.get("input_revision") != self.args.input_revision:
            raise ValueError("The master/source map does not identify the current frozen census revision.")
        evidence = {**evidence, "snapshot_id": self.args.snapshot,
                    "state": "complete", "public_release_ready": False}
        self.data.update(state="complete", step=6, activity=summary, issue="", verification=evidence,
            master_product_verification=evidence, deposit_state="private_master_ready",
            remaining="The native Parquet master and source-document map are ready. Originals/upload packaging remains separate.")
        relative = "master/" + self.args.snapshot + "/MASTER_COMPLETION.json"
        # The public result contains counts and private-work-relative entry
        # points, never source document contents or signed access locations.
        public = {key: evidence.get(key) for key in ("state", "scope", "snapshot_id", "input_revision",
            "manifest", "counts", "file_coverage", "verified_utc", "public_release_ready")}
        atomic_json(self.repository / relative, {**public, "run_id": self.run_id,
                    "budget_epoch": BUDGET_EPOCH, "spending": self.ledger.totals()})
        result_relative = "results/" + self.run_id + ".md"
        result_path = self.repository / result_relative
        result_path.parent.mkdir(parents=True, exist_ok=True)
        result_path.write_text("# Native Parquet master and source documents\n\n" + summary + "\n\n" +
            "The retained Parquet tables and sibling source-document map passed the master product check. "
            "The private entry point is `master-entrypoint.json` in the recorded master work directory. "
            "Native record namespaces and ordinals resolve to the exact retained input file/table. "
            "Upstream metadata limitations remain explicit.\n\n"
            "Public release/originals packaging has not been declared complete.\n\n" +
            f"[Completion evidence](../{relative})\n")
        publication = self.publish_files(self._write_progress() + [relative, result_relative],
                                         "Complete native Parquet master and source-document map")
        if publication.get("state") != "published":
            self.data["state"] = "awaiting_publication"
            self.save()
            raise RuntimeError("The master/source map is ready; its completion report remains unpublished.")
        self.data["publication"] = publication
        self.completed = True
        self.controls.acknowledge_instruction_review(self.controls.planning_revision, "in_effect",
            "The native Parquet master and sibling source-document map passed their completion check. Upload packaging remains separate.",
            worker_revision=VERSION)
        self.save()
        self.heartbeat(force=True)
        return evidence

    def run(self):
        if self.args.check:
            return self.check()
        self.initialize()
        if self.retained_budget_stop:
            return 2
        if self.previously_completed:
            if self.data.get("verification", {}).get("scope") == "private_master_parquet_and_source_documents":
                from substancenet_master_sources import verify_master_product
                evidence = verify_master_product(self.work_directory)
                if evidence.get("state") != "master_ready" or evidence.get("input_revision") != self.args.input_revision:
                    raise ValueError("The saved master/source-map completion no longer matches the retained inputs.")
                evidence = {**evidence, "state": "complete"}
            else:
                evidence = verify_release(self.release_directory, snapshot=self.args.snapshot,
                                          input_revision=self.args.input_revision, census_counts=self.expected_counts)
            self.data.update(state=evidence["state"], verification=evidence,
                             activity="This master task is already complete; the existing release is retained.")
            self.completed = True
            self.save()
            self.heartbeat(force=True)
            return 0
        if self.settings.get("action") == "run" and (self.work_directory / "inputs/catalog.sqlite3").is_file():
            # A new implementation capability can resume existing eligible
            # work immediately; no model round trip is needed per family.
            self.start_conversion([], [])
        while not self.completed and not self.exit_requested:
            if self.pending_tools:
                self.execute_pending()
            if not self.completed and not self.exit_requested:
                self.request()
        return 3 if self.exit_requested else 0


def read_epoch_totals(path, run_id, run_limit, project_limit):
    """Read current spending without creating a database or changing requests."""
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        return None
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as connection:
        row = connection.execute("""SELECT
            COALESCE(SUM(charge_usd), 0),
            COALESCE(SUM(CASE WHEN run_id=? THEN charge_usd ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN state='pending' THEN reservation_usd ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN run_id=? AND state='pending' THEN reservation_usd ELSE 0 END), 0)
            FROM requests""", (run_id, run_id)).fetchone()
    project, run, project_reserved, run_reserved = map(float, row)
    return {"project_usd": project, "run_usd": run, "project_reserved_usd": project_reserved,
            "run_reserved_usd": run_reserved,
            "remaining_usd": min(run_limit - run - run_reserved, project_limit - project - project_reserved)}


def print_status(runner, as_json=False):
    saved = read_json(runner.receipt_path)
    if not saved:
        print(json.dumps({"state": "not_started", "budget_epoch": BUDGET_EPOCH}) if as_json else
              "MASTER not started | No execution is recorded for this snapshot/input revision.")
        return
    spending, settings = saved.get("spending", {}), saved.get("settings", {})
    try:
        current = read_epoch_totals(runner.epoch_directory / "spending.sqlite3", saved["run_id"],
                                   settings.get("budget_usd", 30), settings.get("project_budget_usd", 200))
        if current is not None:
            spending = saved["spending"] = current
    except (OSError, ValueError, sqlite3.Error) as error:
        saved["spending_read_issue"] = type(error).__name__ + ": " + str(error)
    if as_json:
        print(json.dumps(saved, indent=2))
        return
    print(render_terminal(saved, saved.get("expected_census_counts")))


def main(argv=None):
    parser = argument_parser()
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.snapshot):
        parser.error("--snapshot must be a single safe collection identifier.")
    if not re.fullmatch(r"[0-9a-f]{40}", args.input_revision):
        parser.error("--input-revision must be an exact 40-character commit SHA.")
    for name in ("budget_usd", "project_budget_usd", "max_model_calls", "minutes"):
        value = getattr(args, name)
        if value is not None and (not math.isfinite(value) or value < 0 or name in {"budget_usd", "project_budget_usd"} and value == 0):
            parser.error(name.replace("_", "-") + " must be finite and nonnegative; monetary caps must be positive.")
    if args.workers is not None and args.workers < 1:
        parser.error("--workers must be a positive integer.")
    if sum(bool(value) for value in (args.status, args.stop, args.check)) > 1 or args.new_run and (args.status or args.stop or args.check):
        parser.error("Use one of --status, --stop, --check or a run invocation.")
    runtime = existing_runner.load_runtime(args.runtime)
    runner = MasterTaskRunner(args, runtime)
    if args.status:
        print_status(runner, args.json)
        return 0
    if args.stop:
        atomic_json(runner.stop_path, {"requested_utc": now()})
        print("MASTER stop requested; completed outputs, journal and spending are retained.")
        return 0
    prior_signals = {}
    def stop(signum, frame):
        runner.stop_event.set()
    for signum in (signal.SIGINT, signal.SIGTERM):
        prior_signals[signum] = signal.signal(signum, stop)
    try:
        result = runner.run()
    except (KeyboardInterrupt, InterruptedError) as error:
        runner.data.update(state="stopped", issue=runtime.controls.safe_text(str(error)))
        runner.save()
        if runner.publisher is not None:
            runner.publish_progress(required=False)
        print("MASTER stopped | " + runner.data["issue"], flush=True)
        return 130
    except Exception as error:
        budget = isinstance(error, runtime.budget.BudgetExceeded)
        runner.data.update(state="blocked_budget" if budget else "failed",
                           issue=runtime.controls.safe_text(type(error).__name__ + ": " + str(error)))
        runner.save()
        if runner.publisher is not None:
            runner.publish_progress(required=False)
        print("MASTER " + runner.data["state"] + " | " + runner.data["issue"], flush=True)
        return 2
    finally:
        runner.close()
        for signum, handler in prior_signals.items():
            signal.signal(signum, handler)
    if runner.runtime_restart_requested:
        # The tool receipt and conversation have been saved, in-flight bills
        # settled, and the shared lock closed before replacing this process.
        # The helper resumes the saved task; never propagate --new-run or a
        # command-line budget override into this activation.
        command = [sys.executable, str(runner.repository / "substancenet_master_resume_parallel.py"),
                   "--repo", str(runner.repository), "--runtime", str(runner.runtime_directory)]
        os.execv(sys.executable, command)
    return result


if __name__ == "__main__":
    raise SystemExit(main())

