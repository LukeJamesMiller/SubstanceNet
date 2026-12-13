#!/usr/bin/env python3
"""Execute census closeout or authorized storage cleanup without the census queue."""
from __future__ import annotations

import argparse
import concurrent.futures
import fcntl
import hashlib
import importlib
import inspect
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import uuid

VERSION = "2026-12-13-closeout-2"
MODEL = "gpt-6.2-sol"
ROLE = "census_closeout"
EMBEDDED_MODULES = {}  # Filled in the self-contained distribution.


class RepeatedUnchangedFailure(RuntimeError):
    """An identical failing operation was requested without changed evidence."""


def load_helpers():
    for name, encoded in EMBEDDED_MODULES.items():
        if name not in sys.modules:
            import base64
            import types
            import zlib
            module = types.ModuleType(name)
            module.__file__ = str(Path(__file__).resolve()) + ":" + name
            sys.modules[name] = module
            exec(compile(zlib.decompress(base64.b64decode(encoded)), module.__file__, "exec"), module.__dict__)
    return importlib.import_module("substancenet_closeout_verification"), importlib.import_module("substancenet_closeout_accounting")


def load_runtime(directory):
    directory = Path(directory).expanduser().resolve()
    sys.path.insert(0, str(directory))
    controls = importlib.import_module("substancenet_census_controls")
    controls.install_legacy_override_parser()
    state = importlib.import_module("substancenet_execution_state")
    publication = importlib.import_module("substancenet_census_publication")
    auth = importlib.import_module("substancenet_census_auth")
    budget = importlib.import_module("substancenet_budget")
    execution = importlib.import_module("substancenet_execution_agent")
    reporting = importlib.import_module("substancenet_census_status")
    return SimpleNamespace(controls=controls, state=state, publication=publication, auth=auth,
                           budget=budget, reporting=reporting, response_item=execution._response_item_as_input)


def now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


def read_json(path, default=None):
    path = Path(path)
    return json.loads(path.read_text()) if path.is_file() else ({} if default is None else default)


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".closeout-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w") as stream:
            os.fchmod(stream.fileno(), 0o600)
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--repo", type=Path, default=Path.home() / "SubstanceNet")
    result.add_argument("--runtime", type=Path, default=Path.home() / "substancenet-runtime")
    result.add_argument("--task-mode", choices=("census-closeout", "storage-cleanup"), default="census-closeout")
    result.add_argument("--production-root", type=Path, default=Path("/mnt/substancenet_data"))
    result.add_argument("--instructions", type=Path, help="Optional task file; otherwise use the instructions already saved with census_control instruct.")
    result.add_argument("--snapshot", default="first-2025-12")
    result.add_argument("--budget-usd", type=float, help="Closeout model allowance. Omission inherits the last saved census allowance.")
    result.add_argument("--project-budget-usd", type=float, help="Existing cumulative project cap; its ledger is retained.")
    result.add_argument("--max-model-calls", type=int, help="Optional explicit call limit; omission inherits owner controls, normally unlimited.")
    result.add_argument("--minutes", type=float, default=0, help="Optional elapsed-time limit; 0 means no elapsed-time cutoff.")
    result.add_argument("--status", action="store_true")
    result.add_argument("--json", action="store_true", help="Use machine-readable JSON with --status.")
    result.add_argument("--stop", action="store_true")
    result.add_argument("--check", action="store_true", help="Validate imports, saved task, credentials and controls without model calls or publication.")
    return result


RULES = """You are executing exactly one authorized SubstanceNet census closeout.
The original census loop is stopped. This process owns the same supervisor lock.
The instruction to stop the census refers to the OLD process, not this task runner.
Do the task through the tools now. Read relevant actual files before changing them.
The owner has already authorized correction and publication. Do not ask again for
routine code repairs, generated report changes, or this explicitly requested closeout.
Use the completed local census artifacts and receipts. Do not start collection,
native profiling, measurements, the census supervisor, or a general workflow queue.
Do not invoke checked repair activation: work directly on the actual output files.
Repair prose saying a candidate was fixed is not evidence that live files changed.

First inspect current final output sizes, receipts and Git state. The known blocker
duplicates allowance details in MANIFEST.json and MEASUREMENT_ALLOWANCE.json;
representation_estimates already stores predictions. Preserve all unique details,
prefer existing catalog references, stream large transforms, and preserve originals
and receipts. Back up changed final documents under the supplied private work path.
No four-source baseline is required. Record it as not_applicable and resolve Q-052.
Reconcile Q-051 with actual completed measurement evidence; preserve real unknowns.

Use publish_files for guarded commits/pushes. Never force-push, disable the Git file
size/content scanner, blanket-reset/clean the checkout, erase spending, or print
credentials. run_shell may inspect Git and resolve an ordinary merge preserving
both histories; do not run git push directly. Do not overwrite OVERRIDES.md: the
saved owner task already supplies its scope correction. Record it in census output.
Use resolve_question to update the existing question interface when appropriate.
Code helpers may be written and executed for this task. The installed runtime is
on PYTHONPATH, so its publication module is available to focused checks.

Keep terminal/GitHub progress concise through update_progress: step 1..5, what you
are doing, remaining work, and any issue. New code or transformed files must actually
be applied and checked before claiming a fix. Do not repeat the same failed command
on unchanged inputs. Diagnose and change the cause. Long shell work needs no model
polling; the tool waits and emits heartbeats. Tool output tails are bounded, full
command logs remain at returned paths and can be read in selected ranges.

Do not stop after describing what should be done. Finish the work, then call finish.
finish independently verifies completed metadata, explicit baseline disposition,
consistent published artifacts and the commit on origin/main. If verification
fails, fix the named inconsistency and retry finish. A narrative saying complete
does not complete this task. Existing monetary and explicit owner limits apply;
there is no implicit packet, lifetime call, source read, or elapsed-time cutoff.
"""


STORAGE_RULES = """Execute the owner's authorized SubstanceNet storage cleanup now.
The current owner task supersedes earlier proposal-only/no-deletion census scope.
The data on the Droplet must be durably saved elsewhere or removed locally only
after its preservation is verified. The owner has authorized that work. No second
approval is needed for verified copies. Do not restart collection, the census,
profiling, representation measurements, or the old workflow queue.

Inspect the actual filesystem and reuse the completed census location, object,
disposition and unassigned-production catalogs as a starting map. Inventory also
includes files created after that census. Distinguish logical bytes, allocated
bytes and hard-linked copies. Do not call the catalog's aggregate retained bytes
the Droplet's disk usage. Do not silently skip unregistered working material.

Use the supplied substancenet_storage_cleanup helper and its durable config/ledger
for inventory, preservation evidence, published restoration receipts and individual
file retirement. Read its --help and API before invoking operations. Use existing
remote copies where possible, and the existing approved GitHub Release route for
public source data that has no durable copy. New source payloads belong in Releases,
not Git commits. Verify current remote identity/content, including every ordered
part of a split original. Old success receipts, filenames and sizes alone do not
authorize removing the last local copy. Preserve restoration mappings and publish
them before retirement. Check identity again immediately before unlinking.

Never delete source/work files with rm, find -delete, shutil.rmtree, or a new custom
unlink helper. Use the storage helper's verified retirement operation. Do not
remove whole directories without checking each member. Preserve credentials,
runtime state, spending, active work, Git internals and unrelated host files. Never
publish credentials or sensitive/private logs to a public Release. A private file
without an approved private destination remains explicitly blocked/retained while
independent verified cleanup continues. Do not label source data operational just
to bypass preservation. Keep tracked checkout files consistent with Git; never
blindly remove tracked paths or rewrite history. Normal operational files may
remain with an explicit reason. Resolve technical failures or write a worker when
needed; do not repeatedly retry unchanged failures.

The existing repository token is available only to shell transfer helpers as
SUBSTANCENET_RELEASE_TOKEN. Its value and all other secrets must never be printed,
written into source/audit files, included in URLs, or returned to the model.
Use publish_files for ordinary guarded Git publication; do not push directly or
disable the publisher's size/content checks. Preserve existing census results;
new storage progress, inventories and restoration receipts use their own paths.

Use update_progress for five stages: 1 inventory, 2 verify existing preservation,
3 save local-only material, 4 retire verified local copies, 5 reconcile and publish.
Stages may overlap. Report actual files/bytes inventoried, already verified, newly
saved, deleted, remaining and blocked, plus the current operation and destination.
Long deterministic transfers/hashing should run without model polling; tools emit
heartbeats. Existing owner questions/overrides and spending controls remain active.
There is no additional implicit total runtime, model-call or source-read cutoff.

Finish only after the helper verifies all in-scope files have a valid final
disposition and the storage audit is published and confirmed on GitHub. finish
checks storage receipts, not census completion. Report a specific unresolved
preservation destination/access problem as a question only after independent work
has continued. When inventory is complete and every remaining file is held for a
specific unanswered owner destination/access/ownership decision, use wait_for_owner
to publish that state and exit without further model calls. Technical failures
remain the agent's responsibility. Do not claim deletion or preservation that did
not occur.
"""


def function_tool(name, description, properties):
    return {"type": "function", "name": name, "description": description, "strict": True,
            "parameters": {"type": "object", "properties": properties,
                           "required": list(properties), "additionalProperties": False}}


TOOLS = [
    function_tool("run_shell", "Execute one concrete closeout operation in the actual checkout. Long operations report heartbeats.",
                  {"command": {"type": "string"}, "description": {"type": "string"},
                   "timeout_seconds": {"type": ["number", "null"], "description": "A task-specific timeout, or null for no command cutoff."}}),
    function_tool("write_file", "Write a UTF-8 task helper or generated output. Preserve existing output before replacement.",
                  {"path": {"type": "string"}, "content": {"type": "string"}}),
    function_tool("update_progress", "Record and publish useful closeout progress without staging the oversized census outputs.",
                  {"step": {"type": "integer", "minimum": 1, "maximum": 5}, "activity": {"type": "string"},
                   "remaining": {"type": "string"}, "issue": {"type": "string"}}),
    function_tool("publish_files", "Commit only explicit paths through the installed size/credential guard and publish to main.",
                  {"paths": {"type": "array", "items": {"type": "string"}}, "message": {"type": "string"}}),
    function_tool("resolve_question", "Resolve an existing question using the owner clarification or verified result; preserve its history.",
                  {"identifier": {"type": "string"}, "resolution": {"type": "string"}}),
    function_tool("finish", "Verify final artifacts against completed receipts and remote main, record completion and exit this task.",
                  {"summary": {"type": "string"}}),
]

STORAGE_QUESTION_TOOL = function_tool("ask_question", "Record a specific unresolved owner decision, preserve evidence, and continue independent authorized work.",
    {"key": {"type": "string"}, "title": {"type": "string"}, "detail": {"type": "string"},
     "decision_kind": {"type": "string", "enum": ["private_destination", "storage_access", "ambiguous_ownership"]},
     "options": {"type": "array", "items": {"type": "string"}}})
STORAGE_WAIT_TOOL = function_tool("wait_for_owner", "Pause only when a concrete storage question is open and every remaining file is held for that owner decision. Independent work must be exhausted.",
    {"question_id": {"type": "string"}, "reason": {"type": "string"}})


class TaskRunner:
    def __init__(self, args, runtime_namespace):
        self.args, self.runtime = args, runtime_namespace
        self.repository = args.repo.expanduser().resolve()
        self.runtime_directory = args.runtime.expanduser().resolve()
        self.task_mode = getattr(args, "task_mode", "census-closeout")
        self.storage_mode = self.task_mode == "storage-cleanup"
        self.phase = "storage_cleanup" if self.storage_mode else "census_closeout"
        self.role = self.phase
        self.label = "STORAGE" if self.storage_mode else "CLOSEOUT"
        self.tools = ([{**tool, "description": tool["description"].replace("closeout", "storage cleanup")} for tool in TOOLS]
                      + [STORAGE_QUESTION_TOOL, STORAGE_WAIT_TOOL]) if self.storage_mode else TOOLS
        if self.storage_mode:
            for tool in self.tools:
                if tool["name"] == "finish":
                    tool["description"] = "Independently verify all storage dispositions and published restoration/audit receipts, then complete this storage task."
        result = subprocess.run(["git", "-C", str(self.repository), "remote", "get-url", "origin"],
                                capture_output=True, text=True, timeout=30, check=True)
        self.identity = self.runtime.state.canonical_repository_identity(result.stdout.strip())
        self.state_directory = Path(self.runtime.state.state_path(self.identity))
        self.directory = self.state_directory / self.task_mode
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.stop_path, self.latest_path = self.directory / "stop.json", self.directory / "latest.json"
        self.stop_event = threading.Event()
        self.lock = self.ledger = self.client = self.publisher = None
        self.started = self.last_heartbeat = self.last_controls = time.monotonic()
        self.last_storage_publication = time.monotonic()
        self.controls = None
        self.current_command = None
        self.completed = False
        self.exit_requested = False
        self.data = {}
        self.cli_settings = {key: getattr(args, key) for key in ("budget_usd", "project_budget_usd", "max_model_calls") if getattr(args, key) is not None}
        self.previous_control_settings = {}
        self.verification, self.accounting = load_helpers()
        self.storage_helper = importlib.import_module("substancenet_storage_cleanup") if self.storage_mode else None

    def log(self, event, **details):
        record = {"time": now(), "event": event, **details}
        safe = self.runtime.controls.safe_text(json.dumps(record, ensure_ascii=False, default=str))
        if getattr(self, "event_path", None):
            with self.event_path.open("a") as stream:
                stream.write(safe + "\n")
        message = details.get("message") or details.get("reason")
        if message:
            print(now() + " " + self.label + " " + event + " | " + self.runtime.controls.safe_text(message), flush=True)

    def save(self):
        self.data["updated_utc"] = now()
        self.data["pid"] = os.getpid()
        if self.ledger is not None:
            totals = self.ledger.totals()
            self.data["spending"] = {key: value for key, value in totals.items() if not isinstance(value, (list, dict))}
        atomic_json(self.receipt_path, self.data)
        atomic_json(self.latest_path, self.data)

    def refresh_controls(self, fetch=False):
        result = self.controls.poll(fetch=fetch)
        settings = dict(result["settings"])
        # Explicit arguments apply at launch; a subsequent owner setting change
        # can still steer the running task rather than being silently ignored.
        for name in list(self.cli_settings):
            if self.previous_control_settings and settings.get(name) != self.previous_control_settings.get(name):
                self.cli_settings.pop(name)
        self.previous_control_settings = dict(settings)
        settings.update(self.cli_settings)
        self.settings = settings
        if self.ledger is not None:
            self.ledger.run_budget_usd = float(settings["budget_usd"])
            self.ledger.project_budget_usd = float(settings["project_budget_usd"])
        self.data["settings"] = {key: settings.get(key) for key in (
            "action", "budget_usd", "project_budget_usd", "max_model_calls", "reasoning_effort",
            "repair_request_seconds", "repair_max_output_tokens", "repair_max_input_bytes")}
        self.data["owner_controls_revision"] = result["revision"]
        self.data["owner_controls_errors"] = result.get("errors", [])
        self.last_controls = time.monotonic()
        if result["changed"] and hasattr(self, "messages"):
            self.pending_owner_update = result["planning_instructions"]
        return result

    def heartbeat(self, force=False):
        if not force and time.monotonic() - self.last_heartbeat < float(self.settings.get("shell_seconds", 30)):
            return
        self.last_heartbeat = time.monotonic()
        if self.storage_mode and hasattr(self, "storage_config_path") and not self.args.check:
            self.data["storage"] = self.storage_helper.summarize(self.storage_config_path)
        self.save()
        spending = self.data.get("spending", {})
        print(f"{self.label} {self.data.get('state', 'preparing')} | step {self.data.get('step', 1)}/5 | "
              f"{self.data.get('activity', '')}\n"
              f"Remaining: {self.data.get('remaining', '')}\n"
              f"Issue: {self.data.get('issue') or 'none'}\n"
              f"Model calls: {self.data.get('model_calls', 0)} / {self.settings.get('max_model_calls') if self.settings.get('max_model_calls') is not None else 'unlimited'}; "
              f"run ${spending.get('run_usd', 0):.4f}; project ${spending.get('project_usd', 0):.4f}\n"
              f"GitHub: {self.data.get('publication', {}).get('state', 'not yet confirmed')}", flush=True)
        if self.storage_mode:
            print(self.storage_totals_text(self.data.get("storage", {})), flush=True)
            if (self.current_command is not None and self.publisher is not None
                    and time.monotonic() - self.last_storage_publication >= float(self.settings.get("github_seconds", 300))):
                self.last_storage_publication = time.monotonic()
                try:
                    paths = self.write_storage_progress()
                    self.publish_files(paths, "Report ongoing storage operation")
                except Exception as error:
                    self.data["reporting_issue"] = self.runtime.controls.safe_text(str(error))
                    self.log("storage_heartbeat_publication_pending", reason=self.data["reporting_issue"])

    @staticmethod
    def storage_totals_text(summary):
        counts = summary.get("counts", summary)
        names = (("Inventoried", "files_total", "bytes_total"),
                 ("Remote verified", "remote_verified_files", "remote_verified_bytes"),
                 ("Newly saved", "newly_saved_files", "newly_saved_bytes"),
                 ("Deleted", "deleted_files", "deleted_bytes"),
                 ("Remaining", "remaining_files", "remaining_bytes"),
                 ("Blocked", "blocked_files", "blocked_bytes"))
        return "\n".join(f"{label}: {counts.get(files, 'unknown')} files; {counts.get(size, 'unknown')} bytes"
                         for label, files, size in names)

    def tick(self, allow_pause=False):
        if time.monotonic() - self.last_controls >= float(self.settings.get("controls_seconds", 15)):
            self.refresh_controls(fetch=False)
        if self.stop_path.exists() or (not self.storage_mode and (self.state_directory / "census/stop.json").exists()):
            self.stop_event.set()
        if self.settings.get("action") == "stop":
            self.stop_event.set()
        if self.args.minutes and time.monotonic() - self.started >= self.args.minutes * 60:
            self.stop_event.set()
        self.heartbeat()
        if self.stop_event.is_set():
            raise InterruptedError("Owner stop received; completed files and the task journal are retained.")
        while allow_pause and self.settings.get("action") == "pause":
            self.data.update(state="paused_by_owner", activity="Waiting for the owner's run control")
            time.sleep(.5)
            self.tick(allow_pause=False)

    def initialize(self):
        lock_path = self.state_directory / "supervisor.lock"
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = lock_path.open("a")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            active = read_json(self.state_directory / "execution/active.json")
            checkpoint = read_json(self.state_directory / "census/latest.json")
            if self.args.check or active.get("phase") != "census" or set(checkpoint.get("stages_finished", [])) != set("ABCDEF"):
                self.lock.close()
                self.lock = None
                raise RuntimeError("Another agent still holds the shared lock. No task files were changed. Read its status before starting another operation.")
            atomic_json(self.state_directory / "census/stop.json", {"requested_utc": now(), "reason": "Owner requested task-only closeout of the completed census."})
            print("CLOSEOUT waiting | Requested an orderly stop of the completed census repair loop; its results are retained.", flush=True)
            last_notice = time.monotonic()
            while True:
                if self.stop_event.is_set():
                    raise InterruptedError("Closeout cancelled while waiting for the existing census to stop.")
                try:
                    fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() - last_notice >= 15:
                        print("CLOSEOUT waiting | The old process is settling its active request before releasing the lock; no new model call has started.", flush=True)
                        last_notice = time.monotonic()
                    time.sleep(.5)
        applied = read_json(self.state_directory / "census/controls-applied.json")
        defaults = {"budget_usd": 20.0, "project_budget_usd": 650.0, **applied.get("settings", {})}
        self.controls = self.runtime.controls.CensusControls(self.repository, self.state_directory, defaults=defaults, logger=self.log)
        settings = self.refresh_controls(fetch=True)
        local = read_json(self.state_directory / "census/owner-controls.json")
        if self.storage_mode:
            task_path = self.args.instructions.expanduser() if self.args.instructions else self.repository / "STORAGE_CLEANUP.md"
            if not task_path.is_file():
                raise RuntimeError("Storage cleanup needs its explicit owner task: supply --instructions PATH or retain STORAGE_CLEANUP.md in the repository.")
            task = task_path.read_text()
        else:
            task = self.args.instructions.expanduser().read_text() if self.args.instructions else local.get("instructions", "")
        if not task.strip():
            raise RuntimeError("No saved task instructions found. Supply --instructions PATH or use census_control.py instruct --file PATH.")
        if self.runtime.controls.safe_text(task) != task:
            raise ValueError("Task instructions contain a credential value; use its environment variable name.")
        self.original_snapshot = read_json(self.state_directory / "census/latest.json")
        self.source_run_id = self.original_snapshot.get("run_id") or ("storage-only" if self.storage_mode else None)
        if not self.source_run_id:
            raise RuntimeError("The saved census run identity is missing; preserve the local result before starting closeout.")
        task_key = hashlib.sha256((self.args.snapshot + "\0" + self.source_run_id + "\0" + task).encode()).hexdigest()[:20]
        self.task_directory = self.directory / task_key
        self.task_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.receipt_path = self.task_directory / "task.json"
        prior = read_json(self.receipt_path)
        self.run_id = prior.get("run_id") or (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + self.task_mode + "-" + uuid.uuid4().hex[:8])
        self.event_path = self.task_directory / "events.jsonl"
        self.journal_path = self.task_directory / "conversation.json"
        self.work_directory = (self.args.production_root if self.storage_mode else Path("/mnt/substancenet_data")) / self.task_mode / task_key
        self.work_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not (self.task_directory / "original-census-status.json").exists():
            atomic_json(self.task_directory / "original-census-status.json", self.original_snapshot)
        original = read_json(self.task_directory / "original-census-status.json")
        self.expected_counts = {} if self.storage_mode else self.verification.expected_counts_from_checkpoint(original)
        self.data = {**prior, "version": VERSION, "run_id": self.run_id, "source_run_id": self.source_run_id,
                     "task_key": task_key, "task_directory": str(self.task_directory), "work_directory": str(self.work_directory),
                     "snapshot": self.args.snapshot, "started_utc": prior.get("started_utc", now()),
                     "task_mode": self.task_mode,
                     "state": "running", "step": prior.get("step", 1),
                     "activity": "Executing the authorized storage preservation and cleanup task" if self.storage_mode else "Executing the saved census closeout instructions",
                     "remaining": prior.get("remaining", "Inventory, preserve, verify and retire local copies" if self.storage_mode else "Repackage final documents, reconcile reports, verify and publish"),
                     "model_calls": prior.get("model_calls", 0), "issue": ""}
        self.stop_path.unlink(missing_ok=True)
        # The previous one-shot census stop has already completed, proven by
        # this process holding the same lock. Persistent owner action is retained.
        if not self.storage_mode:
            (self.state_directory / "census/stop.json").unlink(missing_ok=True)
        atomic_json(self.state_directory / "execution/active.json", {
            "run_id": self.run_id, "pid": os.getpid(), "phase": self.phase,
            "source_run_id": self.source_run_id, "started_utc": now()})
        self.ledger = self.accounting.create_ledger(self.state_directory, self.identity, self.run_id,
            float(self.settings["budget_usd"]), float(self.settings["project_budget_usd"]), supervisor_lock=self.lock)
        self.publisher = self.runtime.publication.CensusPublication(self.repository, self.state_directory, self.log,
            self.args.snapshot, enabled=True, publish_every=1, stop_event=self.stop_event)
        self.publisher.owner_controls = self.controls
        if self.storage_mode:
            self.prepare_storage_context()
        context = {"repository": str(self.repository), "runtime": str(self.runtime_directory),
                   "python": sys.executable, "private_work": str(self.work_directory),
                   "state_directory": str(self.state_directory), "source_run_id": self.source_run_id,
                   "expected_completed_counts": self.expected_counts,
                   "retained_task_progress": {key: self.data.get(key) for key in ("step", "activity", "remaining", "issue")}}
        if self.storage_mode:
            context.update(task_mode=self.task_mode, storage_config=str(self.storage_config_path),
                           storage_helper=str(self.work_directory / "substancenet_storage_cleanup.py"),
                           storage_output_directory=str(self.repository / "storage" / "cleanup" / self.data["task_key"]),
                           storage_helper_usage=getattr(self.storage_helper, "USAGE", "Run python -m substancenet_storage_cleanup --help, then inspect helper API if needed."),
                           storage=self.data.get("storage", {}))
        self.base_messages = [{"role": "developer", "content": STORAGE_RULES if self.storage_mode else RULES},
                              {"role": "user", "content": "CURRENT OWNER TASK:\n" + task + "\n\nExisting owner controls:\n" + settings["planning_instructions"] + "\n\nExecution context:\n" + json.dumps(context)}]
        journal = read_json(self.journal_path)
        self.messages = journal.get("messages") or list(self.base_messages)
        if self.storage_mode and journal.get("messages"):
            self.messages.append({"role": "user", "content": "Resumed the same storage task. Current owner instructions and answers:\n" + settings["planning_instructions"]})
        self.pending_tools = journal.get("pending_tools", [])
        self.pending_owner_update = None
        self.previously_completed = prior.get("state") in {"complete", "complete_with_limitations"} and bool(prior.get("verification"))
        self.refresh_controls(fetch=False)
        self.save()
        self.log("started", message="Storage preservation task loaded; the completed census remains unchanged." if self.storage_mode else "Saved instructions loaded. Running only census closeout; the original queue is not started.")
        self.heartbeat(force=True)

    def prepare_storage_context(self):
        """Expose the deterministic helper and its private ledger configuration."""
        name = "substancenet_storage_cleanup"
        if name in EMBEDDED_MODULES:
            import base64
            import zlib
            source = zlib.decompress(base64.b64decode(EMBEDDED_MODULES[name]))
        else:
            source = Path(self.storage_helper.__file__).read_bytes()
        helper_path = self.work_directory / (name + ".py")
        helper_path.write_bytes(source)
        helper_path.chmod(0o600)
        self.storage_config_path = self.task_directory / "storage-config.json"
        config = {"repository": str(self.repository),
                  "roots": [str(self.args.production_root.expanduser().resolve()), str(self.repository),
                            str(Path.home() / "substancenet-release-staging")],
                  "protected_paths": [str(self.state_directory), str(self.runtime_directory),
                                      str(self.work_directory), str(self.repository / ".git"),
                                      str(self.repository / "storage" / "cleanup" / self.data["task_key"]),
                                      str(self.repository / "STORAGE_CLEANUP_PROGRESS.md"),
                                      str(self.repository / "STATUS.md"), str(self.repository / "QUESTIONS.md")],
                  "session_directory": str(self.task_directory / "storage"),
                  "repository_output_directory": str(self.repository / "storage" / "cleanup" / self.data["task_key"]),
                  "task_key": self.data["task_key"], "source_run_id": self.source_run_id}
        atomic_json(self.storage_config_path, config)
        self.data["storage_config"] = str(self.storage_config_path)
        if not self.args.check:
            self.data["storage"] = self.storage_helper.initialize(self.storage_config_path)

    def save_journal(self):
        atomic_json(self.journal_path, {"messages": self.messages, "pending_tools": self.pending_tools})

    def compact_messages(self):
        limit = int(self.settings.get("repair_max_input_bytes", 120000))
        if len(json.dumps(self.messages).encode()) <= limit:
            return
        # Retain complete request/result exchanges, never orphan tool results.
        cut = None
        for index in range(len(self.messages) - 1, len(self.base_messages) - 1, -1):
            if self.messages[index].get("type") == "function_call":
                cut = index
                break
        retained = self.messages[cut:] if cut is not None else []
        self.messages = list(self.base_messages) + [{"role": "user", "content":
            "Earlier tool history remains in " + str(self.event_path) + ". Durable current task progress:\n" +
            json.dumps({key: self.data.get(key) for key in ("step", "activity", "remaining", "issue", "publication")})}] + retained
        self.log("context_compacted", message="Retained the task, current progress and latest complete tool exchange; full operation logs remain on disk.")

    def request(self):
        self.tick(allow_pause=True)
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is unavailable in the shell and saved private census credentials.")
        maximum = self.settings.get("max_model_calls")
        if maximum is not None and self.data["model_calls"] >= int(maximum):
            raise RuntimeError("The owner's configured model-call limit has been reached; change max_model_calls to continue.")
        if self.pending_owner_update:
            self.messages.append({"role": "user", "content": "Updated owner instructions:\n" + self.pending_owner_update})
            self.pending_owner_update = None
        self.compact_messages()
        self.ledger.check_available()
        if self.client is None:
            self.client = importlib.import_module("openai").OpenAI(max_retries=0)
        output_tokens = int(self.settings.get("repair_max_output_tokens", 5000))
        encoded_bound = len(json.dumps(self.messages).encode()) + len(json.dumps(self.tools).encode()) + 4096
        reservation = self.runtime.budget.estimate_usage_cost(MODEL, {"input_tokens": encoded_bound, "output_tokens": output_tokens})
        supports_reservations = "reservation_usd" in inspect.signature(self.runtime.budget.BudgetLedger.start_request).parameters
        kwargs = {"reservation_usd": max(reservation, .000001)} if supports_reservations else {}
        identifier = self.ledger.start_request(MODEL, self.role, **kwargs)
        self.data["model_calls"] += 1
        self.log("api_start", request_id=identifier, model=MODEL, role=self.role, reservation_usd=reservation)
        self.save()
        timeout = float(self.settings.get("repair_request_seconds", 120))
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(self.client.with_options(timeout=timeout).responses.create,
                    model=MODEL, input=self.messages, reasoning={"effort": self.settings.get("reasoning_effort", "low")},
                    max_output_tokens=output_tokens, tools=self.tools, parallel_tool_calls=False, store=False, service_tier="default")
                while not future.done():
                    time.sleep(.25)
                    # Let a billed in-flight request settle before honoring stop.
                    if time.monotonic() - self.last_controls >= float(self.settings.get("controls_seconds", 15)):
                        self.refresh_controls(fetch=False)
                    self.heartbeat()
                response = future.result()
        except BaseException as error:
            if getattr(error, "status_code", None) in {400, 401, 403, 404, 422, 429}:
                self.ledger.reject_request(identifier)
            elif hasattr(self.ledger, "mark_request_uncertain"):
                self.ledger.mark_request_uncertain(identifier)
            self.log("api_error", request_id=identifier, reason=self.runtime.controls.safe_text(error))
            raise
        if response.usage is None:
            if hasattr(self.ledger, "mark_request_uncertain"):
                self.ledger.mark_request_uncertain(identifier)
            raise RuntimeError("The API returned no usage; its request remains unresolved in the existing ledger.")
        usage = response.usage.model_dump(mode="json") if hasattr(response.usage, "model_dump") else dict(response.usage)
        cost = self.ledger.finish_request(identifier, usage, response.id)
        self.log("api_finish", request_id=identifier, response_id=response.id, cost_usd=cost)
        items = [self.runtime.response_item(item) for item in response.output]
        self.messages.extend(items)
        self.pending_tools = [item for item in items if item.get("type") == "function_call"]
        if not self.pending_tools:
            self.messages.append({"role": "user", "content":
                "Execute the remaining task with the tools. Call finish only after verified publication. "
                "If response length was insufficient, write a smaller helper in parts; do not claim completion without execution."})
        self.save_journal()
        self.save()

    def run_shell(self, command, description, timeout_seconds=None):
        if not command.strip() or self.runtime.controls.safe_text(command) != command:
            raise ValueError("Use a nonempty command containing no credential values.")
        if re.search(r"\bgit\s+(?:-C\s+\S+\s+)?push\b", command):
            raise ValueError("Use publish_files so the existing publication checks run.")
        if re.search(r"\b(?:substancenet_execution_census|substancenet_supervisor|substancenet_run)\.py\b", command) and not re.search(r"--(?:status|help)\b", command):
            raise ValueError("This task does not restart the census or ordinary workflow queue.")
        if timeout_seconds is not None and (not math.isfinite(timeout_seconds) or timeout_seconds <= 0):
            raise ValueError("A command timeout must be positive, or null for no cutoff.")
        self.data.update(activity=description, state="running")
        self.heartbeat(force=True)
        path = self.task_directory / ("shell-" + uuid.uuid4().hex[:12] + ".log")
        environment = dict(os.environ)
        environment.update(PYTHONDONTWRITEBYTECODE="1", GIT_TERMINAL_PROMPT="0",
                           PYTHONPATH=os.pathsep.join([str(self.work_directory), str(self.runtime_directory), environment.get("PYTHONPATH", "")]))
        # Census transforms receive no credentials. The separately authorized
        # storage task forwards only the existing repository transfer token.
        release_credential = next((environment.get(name) for name in (
            "SUBSTANCENET_RELEASE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN", "GITHUB_API_TOKEN") if environment.get(name)), None)
        for name in list(environment):
            if re.search(r"KEY|TOKEN|PASSWORD|SECRET|CREDENTIAL", name, re.I) or name in {"GIT_ASKPASS", "SSH_ASKPASS"}:
                environment.pop(name, None)
        if self.storage_mode:
            if release_credential:
                environment["SUBSTANCENET_RELEASE_TOKEN"] = release_credential
            environment["SUBSTANCENET_STORAGE_CLEANUP_CONFIG"] = str(self.storage_config_path)
        started = time.monotonic()
        with path.open("w+b") as stream:
            os.chmod(path, 0o600)
            process = subprocess.Popen(["bash", "-c", command], cwd=self.repository, env=environment,
                stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            self.current_command = process
            try:
                while process.poll() is None:
                    self.tick()
                    if timeout_seconds is not None and time.monotonic() - started > timeout_seconds:
                        raise TimeoutError("The selected command timeout elapsed; its working files remain available.")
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
            stream.seek(0, os.SEEK_END)
            total = stream.tell()
            stream.seek(max(0, total - 12000))
            output = self.runtime.controls.safe_text(stream.read().decode("utf-8", "replace"))
        return {"exit_code": process.returncode, "output": output, "log": str(path), "output_bytes": total,
                "seconds": round(time.monotonic() - started, 3), "tail_only": total > 12000}

    def write_file(self, path, content):
        candidate = Path(path).expanduser()
        candidate = (self.repository / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
        if not any(candidate.is_relative_to(root) for root in (self.repository, self.work_directory)):
            raise ValueError("Write task helpers/generated outputs inside the checkout or private closeout work directory.")
        if candidate.name in {"OVERRIDES.md", "AGENTS.md"} or ".git" in candidate.parts or candidate.name.startswith(".env"):
            raise ValueError("The saved owner brief supplies authority; preserve existing owner controls and Git internals.")
        if self.runtime.controls.safe_text(content) != content:
            raise ValueError("A credential value appeared in proposed file content.")
        if candidate.suffix == ".py":
            compile(content, str(candidate), "exec")
        candidate.parent.mkdir(parents=True, exist_ok=True)
        candidate.write_text(content, encoding="utf-8")
        return {"written": str(candidate), "bytes": candidate.stat().st_size}

    def publish_files(self, paths, message):
        if "QUESTIONS.md" in paths:
            self.publisher.authorize_generated_document("QUESTIONS.md", (self.repository / "QUESTIONS.md").read_bytes())
        with self.publisher.authenticated():
            self.publisher.refresh_controls()
            commit = self.publisher.commit_paths(paths, message)
            publication = self.publisher.push()
        self.data["publication"] = publication
        if self.storage_mode:
            self.last_storage_publication = time.monotonic()
        self.save()
        return {"commit": commit, **publication}

    def update_progress(self, step, activity, remaining, issue):
        if not 1 <= int(step) <= 5:
            raise ValueError("Closeout step must be between 1 and 5.")
        self.data.update(step=int(step), activity=activity, remaining=remaining, issue=issue, state="running")
        self.heartbeat(force=True)
        if self.storage_mode:
            return self.publish_storage_progress()
        relative = f"census/{self.args.snapshot}/CLOSEOUT_PROGRESS.md"
        destination = self.repository / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text("# Census closeout\n\n" +
            f"Updated UTC: {now()}\n\nOriginal census: `{self.source_run_id}`. Closeout: `{self.run_id}`.\n\n" +
            f"**Step {step}/5.** {activity}\n\n**Remaining:** {remaining}\n\n**Issue:** {issue or 'None'}\n\n" +
            "The completed census is being packaged and published; source profiling is not being restarted.\n")
        try:
            return self.publish_files([relative], "Report census closeout progress")
        except Exception as error:
            self.log("progress_publication_pending", reason=self.runtime.controls.safe_text(error))
            return {"state": "local_only", "reason": self.runtime.controls.safe_text(error), "path": relative}

    def resolve_question(self, identifier, resolution):
        self.controls.poll(fetch=False)
        questions = read_json(self.state_directory / "census/questions.json").get("questions", {})
        key = next((key for key, item in questions.items() if item.get("id") == identifier), None)
        if key is None:
            raise ValueError("The requested question is absent from the current local question catalog.")
        self.controls.resolve_question(key, resolution)
        path = self.repository / "QUESTIONS.md"
        path.write_text(self.controls.render_questions(path.read_text()))
        return {"resolved": identifier, "publication_required": "QUESTIONS.md"}

    def ask_question(self, key, title, detail, options, decision_kind):
        if not self.storage_mode:
            raise ValueError("This tool is available to the storage task only.")
        if decision_kind not in {"private_destination", "storage_access", "ambiguous_ownership"}:
            raise ValueError("Routine technical failures are agent work, not a new owner decision.")
        identifier = self.controls.question("storage-cleanup:" + decision_kind + ":" + key, title, detail, options=options)
        path = self.repository / "QUESTIONS.md"
        path.write_text(self.controls.render_questions(path.read_text() if path.exists() else "# Questions\n"))
        result = self.publish_files(["QUESTIONS.md"], "Report storage preservation question")
        return {"question_id": identifier, "question": self.controls.summary(), **result}

    def wait_for_owner(self, question_id, reason):
        self.refresh_controls(fetch=False)
        summary = self.storage_helper.summarize(self.storage_config_path)
        counts = summary.get("counts", {})
        remaining, blocked = counts.get("remaining_files", 0), counts.get("blocked_files", 0)
        if not summary.get("inventory_complete") or remaining <= 0 or blocked != remaining:
            raise RuntimeError("Independent storage work remains: inventory and all unprocessed, preserved or authorized files must be handled before waiting for the owner.")
        questions = read_json(self.state_directory / "census/questions.json").get("questions", {})
        question = next((item for item in questions.values() if item.get("id") == question_id), None)
        if (question_id not in self.controls.summary().get("pending_questions", [])
                or not question or question.get("resolution") or not question.get("title", "").strip()
                or not question.get("detail", "").strip() or not re.match(
                    r"storage-cleanup:(?:private_destination|storage_access|ambiguous_ownership):", str(question.get("key", "")))):
            raise ValueError("Waiting requires an open, concrete storage destination/access/ownership question.")
        if not reason.strip():
            raise ValueError("Explain the actual owner action needed before waiting.")
        self.data.update(state="waiting_for_owner", activity="Awaiting " + question_id + ": " + reason,
                         remaining=f"{remaining} held files require the recorded owner decision.",
                         issue=reason, storage=summary, waiting_question=question_id)
        published = self.publish_storage_progress()
        if published.get("state") != "published":
            raise RuntimeError("Owner question/status publication is still pending; resolve publication before waiting.")
        self.exit_requested = True
        self.save()
        self.heartbeat(force=True)
        return {"state": "waiting_for_owner", "question_id": question_id, "counts": counts,
                "reason": reason, "resume": "Answer through the existing questions/controls interface, then resume this same command."}

    def storage_output_paths(self, result):
        paths = result.get("publication_paths", result.get("receipt_paths", result.get("paths", [])))
        if not isinstance(paths, list) or not paths:
            raise RuntimeError("The storage helper exported no explicit audit paths for publication.")
        output = self.repository / "storage" / "cleanup" / self.data["task_key"]
        normalized = []
        for item in paths:
            name = item.get("path") if isinstance(item, dict) else item
            if not isinstance(name, str):
                raise ValueError("Storage audit paths must name regular exported files.")
            candidate = Path(name)
            candidate = candidate if candidate.is_absolute() else self.repository / candidate
            if candidate.is_symlink() or not candidate.is_file() or not candidate.resolve().is_relative_to(output.resolve()):
                raise ValueError("The storage helper exported a path outside this task's audit directory.")
            normalized.append(candidate.relative_to(self.repository).as_posix())
        return sorted(set(normalized))

    def publish_storage_progress(self, complete=False):
        output = self.repository / "storage" / "cleanup" / self.data["task_key"]
        exported = self.storage_helper.export_report(self.storage_config_path, output)
        paths = self.storage_output_paths(exported)
        self.data["storage"] = self.storage_helper.summarize(self.storage_config_path)
        paths += self.write_storage_progress(complete=complete)
        self.data["storage_publication_paths"] = sorted(set(paths))
        result = self.publish_files(paths, "Complete verified storage cleanup" if complete else "Report storage preservation and cleanup progress")
        return {**result, "storage": self.data["storage"], "publication_paths": paths}

    def write_storage_progress(self, complete=False):
        """Write only small progress documents, including during a long transfer."""
        paths = []
        relative = "STORAGE_CLEANUP_PROGRESS.md"
        state = "complete" if complete else self.data.get("state", "running")
        text = ("# SubstanceNet storage cleanup\n\n" +
                f"Updated UTC: {now()}\n\nState: **{state}**. Step **{self.data.get('step', 1)}/5**.\n\n" +
                f"Current operation: {self.data.get('activity', '')}\n\n" +
                f"Remaining: {self.data.get('remaining', '')}\n\nIssue: {self.data.get('issue') or 'None'}\n\n" +
                self.storage_totals_text(self.data["storage"]).replace("\n", "  \n") + "\n\n" +
                f"[Storage audit](storage/cleanup/{self.data['task_key']}/)\n\n" +
                "The completed census is retained. Storage actions are recorded separately.\n")
        (self.repository / relative).write_text(text)
        paths.append(relative)
        start_marker, end_marker = "<!-- substancenet-storage:start -->", "<!-- substancenet-storage:end -->"
        block = (start_marker + "\n## Storage cleanup\n\n" + f"State: **{state}**. " +
                 self.data.get("activity", "") + "\n\n" +
                 "[Current operation, byte totals and storage audit](STORAGE_CLEANUP_PROGRESS.md)\n" + end_marker)
        status_path = self.repository / "STATUS.md"
        current = status_path.read_text() if status_path.exists() else "# SubstanceNet status\n"
        if start_marker in current and end_marker in current:
            start, end = current.index(start_marker), current.index(end_marker) + len(end_marker)
            current = current[:start] + block + current[end:]
        else:
            current += "\n\n" + block + "\n"
        status_path.write_text(current)
        paths.append("STATUS.md")
        return paths

    def verify_storage_publication(self, paths=None):
        """Confirm the actual audited file bytes are in remote main's history."""
        with self.publisher.authenticated():
            self.publisher.git("fetch", "origin", "main")
            commit = self.publisher.git("rev-parse", "HEAD")
            if self.publisher.git("merge-base", "--is-ancestor", commit, "origin/main", check=False)[0]:
                raise RuntimeError("The storage audit commit is not confirmed on origin/main.")
            selected = paths or self.data.get("storage_publication_paths", [])
            if not selected:
                raise RuntimeError("No published storage audit paths were recorded.")
            receipts = []
            for relative in selected:
                path = self.repository / relative
                if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(self.repository):
                    raise RuntimeError("A storage audit path is missing or unsafe: " + relative)
                digest = self.publisher.git("hash-object", "--", relative)
                if digest != self.publisher.git("rev-parse", commit + ":" + relative):
                    raise RuntimeError("A storage audit file differs from its published version: " + relative)
                receipts.append({"path": relative, "git_blob": digest, "bytes": path.stat().st_size})
        return {"state": "published", "commit": commit, "time": now(), "verified_paths": receipts}

    def finish_storage(self, summary):
        self.tick()
        evidence = self.storage_helper.verify_completion(self.storage_config_path, require_complete=True)
        if not (evidence.get("complete") is True or evidence.get("state") == "complete"):
            raise RuntimeError("Storage cleanup still has unresolved files: " + self.runtime.controls.safe_text(json.dumps(evidence)))
        self.data.update(step=5, activity=summary, remaining="None", issue="")
        result = self.publish_storage_progress(complete=True)
        if result.get("state") != "published":
            raise RuntimeError("Storage audit publication remains pending: " + str(result.get("reason", result)))
        publication = self.verify_storage_publication(result["publication_paths"])
        evidence = self.storage_helper.verify_completion(self.storage_config_path, require_complete=True)
        if not (evidence.get("complete") is True or evidence.get("state") == "complete"):
            raise RuntimeError("Storage dispositions changed during final publication; recheck the remaining files.")
        self.data.update(state="complete", verification={**evidence, "publication": publication}, publication=publication)
        self.controls.acknowledge_instruction_review(self.controls.planning_revision, "in_effect",
            "Storage preservation and cleanup verified; audit publication confirmed on GitHub.", worker_revision=VERSION)
        self.completed = True
        self.save()
        self.heartbeat(force=True)
        return self.data["verification"]

    def finish(self, summary):
        if self.storage_mode:
            return self.finish_storage(summary)
        self.tick()
        with self.publisher.authenticated():
            self.publisher.git("fetch", "origin", "main")
        evidence = self.verification.verify_closeout(self.repository, self.args.snapshot,
            source_run_id=self.source_run_id, expected_counts=self.expected_counts)
        self.finalize_reporting(evidence, summary)
        with self.publisher.authenticated():
            self.publisher.git("fetch", "origin", "main")
        evidence = self.verification.verify_closeout(self.repository, self.args.snapshot,
            source_run_id=self.source_run_id, expected_counts=self.expected_counts)
        self.data.update(state=evidence.get("state", "complete_with_limitations"), step=5,
                         activity=summary, remaining="None", issue="", verification=evidence,
                         publication={"state": "published", "commit": evidence["result_commit"], "time": now(),
                                      "last_confirmed": {"commit": evidence["result_commit"], "time": now()}})
        self.save()
        # Write the current local census view only after independent publication
        # verification. Preserve every unrelated checkpoint/counter/history.
        current = read_json(self.repository / "census" / self.args.snapshot / "progress.json")
        current.update(publication=self.data["publication"], closeout=dict(self.data), updated_utc=now())
        atomic_json(self.state_directory / "census/latest.json", current)
        atomic_json(self.state_directory / "census" / (self.source_run_id + ".json"), current)
        local_summary = {"state": current["state"], "counts": current["counters"], "tasks": current.get("sources", []),
                         "updated_utc": current["updated_utc"], "census": current}
        atomic_json(self.state_directory / "workflows" / ("census-" + self.args.snapshot) / "status.json", local_summary)
        atomic_json(self.state_directory / "execution/latest.json", {"version": VERSION,
                    "run_id": self.source_run_id, "state": current["state"], "updated_utc": current["updated_utc"],
                    "summary": local_summary, "census": current, "publication": current["publication"],
                    "model": current.get("model", {})})
        self.controls.acknowledge_instruction_review(self.controls.planning_revision, "in_effect",
            "Census closeout completed and its result commit verified on GitHub.", worker_revision=VERSION)
        self.completed = True
        self.heartbeat(force=True)
        return evidence

    def finalize_reporting(self, evidence, summary):
        """Publish one terminal reporting checkpoint anchored to a real result."""
        prefix = "census/" + self.args.snapshot + "/"
        output = self.repository / prefix
        report = read_json(output / "progress.json")
        stamp = now()
        confirmed = {"state": "published", "commit": evidence["result_commit"], "time": stamp}
        report.update(state=evidence["state"], updated_utc=stamp, activity=summary,
            workers=[], stage="F", stage_title="future snapshots and cleanup proposal",
            agent_action={"state": "complete", "message": "Census closeout result verified on GitHub; exiting."},
            capacity_idle_reasons=["All census and closeout work is complete."],
            publication={**confirmed, "last_confirmed": confirmed},
            closeout={"run_id": self.run_id, "state": "complete", "result_commit": evidence["result_commit"],
                      "completed_utc": stamp, "spending": self.ledger.totals()})
        old_repair = report.get("repair", {})
        report["repair"] = {**old_repair, "state": "resolved", "message": "Historical repair failures superseded by the verified closeout result; no repair worker remains active.",
                            "active_packet": None, "pending_retry_sources": [], "pending_retry_work": []}
        for issue in report.get("active_issues", []):
            if issue.get("kind") in {"repair", "publication", "resource", "memory", "supervision", "workflow", "execution", "reporting", "unfinished_work"} and not issue.get("resolved_utc"):
                issue.update(resolved_utc=stamp, resolution="Completed census and publication verified in " + evidence["result_commit"] + "; historical event retained.")
        controls = self.controls.summary()
        report["owner_controls"] = controls
        report["questions"] = controls.get("pending_questions", [])
        baseline_questions = [item for item in read_json(self.state_directory / "census/questions.json").get("questions", {}).values()
                              if item.get("id") == "Q-052" or "original_baseline_identity" in str(item.get("key", ""))]
        if any(not item.get("resolution") for item in baseline_questions):
            raise RuntimeError("Resolve the baseline question with the owner's out-of-scope decision before finishing.")
        question_path = self.repository / "QUESTIONS.md"
        if question_path.is_file():
            question_path.write_text(self.controls.render_questions(question_path.read_text()))
        atomic_json(output / "progress.json", report)
        (output / "PROGRESS.md").write_text(self.runtime.reporting.render_markdown(report))
        (output / "CLOSEOUT_PROGRESS.md").write_text("# Census closeout complete\n\n" +
            f"Completed UTC: {stamp}\n\n**Step 5/5 complete.** {summary}\n\n" +
            f"Verified census result: `{evidence['result_commit']}`.\n\n" +
            f"Sources: {evidence['counts']['sources']}; data-bearing sources: {evidence['counts']['data_bearing_sources']}; " +
            f"measurement groups: {evidence['counts']['measurement_groups_complete']}/{evidence['counts']['measurement_groups_total']}.\n\n" +
            "No active workers or queued repair attempts. Genuine data limitations remain in [REPORT.md](REPORT.md).\n")
        start_marker, end_marker = "<!-- substancenet-census:start -->", "<!-- substancenet-census:end -->"
        block = (start_marker + "\n" + self.runtime.reporting.render_summary_markdown(report) + "\n\n" +
            f"[Census findings]({prefix}REPORT.md) · [Evidence manifest]({prefix}MANIFEST.json) · [Progress]({prefix}PROGRESS.md)\n" + end_marker)
        status_path = self.repository / "STATUS.md"
        old = status_path.read_text() if status_path.exists() else "# SubstanceNet status\n"
        if start_marker in old and end_marker in old:
            start, end = old.index(start_marker), old.index(end_marker) + len(end_marker)
            old = old[:start] + block + old[end:]
        else:
            old += "\n\n" + block + "\n"
        status_path.write_text(old)
        paths = [prefix + name for name in ("progress.json", "PROGRESS.md", "CLOSEOUT_PROGRESS.md")] + ["STATUS.md"]
        if question_path.exists():
            paths.append("QUESTIONS.md")
        manifest_path = output / "MANIFEST.json"
        manifest = read_json(manifest_path)
        manifest_changed = False
        for item in manifest.get("output_files", []):
            if item.get("path") in paths:
                content = (self.repository / item["path"]).read_bytes()
                item.update(size_bytes=len(content), sha256=hashlib.sha256(content).hexdigest())
                manifest_changed = True
        if manifest_changed:
            atomic_json(manifest_path, manifest)
            paths.append(prefix + "MANIFEST.json")
        result = self.publish_files(paths, "Complete census closeout reporting")
        if result.get("state") != "published":
            raise RuntimeError("Final reporting publication remains pending: " + str(result.get("reason", result)))

    def execute_pending(self):
        while self.pending_tools and not self.completed and not self.exit_requested:
            self.tick(allow_pause=True)
            call = self.pending_tools[0]
            identifier = call["call_id"]
            receipt_path = self.task_directory / ("tool-" + hashlib.sha256(identifier.encode()).hexdigest()[:24] + ".json")
            prior = read_json(receipt_path)
            if prior.get("state") == "completed":
                result = prior["result"]
            elif prior.get("state") == "started":
                # A crash may have occurred after a command changed files. Give
                # the agent the operation and require reconciliation, not replay.
                result = {"state": "interrupted", "message": "This operation may have partially completed. Inspect its actual files/Git state before a new call; it was not replayed.",
                          "tool": call["name"], "arguments": json.loads(call["arguments"])}
            else:
                operation_key = hashlib.sha256((call["name"] + "\0" + call["arguments"]).encode()).hexdigest()
                failed = self.data.get("failed_operations", {}).get(operation_key)
                if failed and failed.get("evidence") == self.operation_evidence():
                    raise RepeatedUnchangedFailure(
                        "The same failing " + call["name"] + " operation was requested with unchanged files and controls. "
                        "It was not executed again, and further model calls have stopped. Last result: " + failed.get("message", "unknown") +
                        ". The task journal is retained; correct the recorded cause before resuming.")
                atomic_json(receipt_path, {"state": "started", "call": call, "time": now()})
                try:
                    arguments = json.loads(call["arguments"])
                    if call["name"] not in {tool["name"] for tool in self.tools}:
                        raise ValueError("Unknown closeout tool")
                    result = getattr(self, call["name"])(**arguments)
                except (InterruptedError, KeyboardInterrupt):
                    raise
                except Exception as error:
                    result = {"state": "error", "error": self.runtime.controls.safe_text(f"{type(error).__name__}: {error}")}
                    self.data["issue"] = result["error"]
                    self.log("tool_failed", message=result["error"], tool=call["name"])
                atomic_json(receipt_path, {"state": "completed", "call": call, "result": result, "time": now()})
                unsuccessful = (result.get("state") in {"error", "pending", "blocked"}
                                or isinstance(result.get("exit_code"), int) and result["exit_code"] != 0)
                if unsuccessful:
                    self.data.setdefault("failed_operations", {})[operation_key] = {
                        "evidence": self.operation_evidence(),
                        "message": str(result.get("error") or result.get("reason") or result.get("output") or result)[-3000:]}
                else:
                    self.data.setdefault("failed_operations", {}).pop(operation_key, None)
            self.messages.append({"type": "function_call_output", "call_id": identifier,
                                  "output": self.runtime.controls.safe_text(json.dumps(result, ensure_ascii=False))})
            self.pending_tools.pop(0)
            self.save_journal()
            self.save()

    def operation_evidence(self):
        """Cheap change identity for this closeout, without scanning source data."""
        if self.storage_mode:
            files = [self.storage_config_path, self.repository / "STORAGE_CLEANUP.md",
                     self.repository / "STORAGE_CLEANUP_PROGRESS.md"]
            storage = self.task_directory / "storage"
            files += [p for p in storage.iterdir() if p.is_file()] if storage.exists() else []
            files += list(self.work_directory.glob("*.py"))
        else:
            files = [self.repository / "census" / self.args.snapshot / name for name in (
                "MANIFEST.json", "MEASUREMENT_ALLOWANCE.json", "BASELINE.json", "REPORT.md", "progress.json")]
            files += [path for path in self.work_directory.rglob("*") if path.is_file()]
        files += [self.repository / "QUESTIONS.md", self.repository / "STATUS.md"]
        files += list(self.runtime_directory.glob("*.py"))
        git = subprocess.run(["git", "-C", str(self.repository), "status", "--porcelain", "--untracked-files=normal"],
                             capture_output=True, timeout=30)
        head = subprocess.run(["git", "-C", str(self.repository), "rev-parse", "HEAD", "origin/main"],
                              capture_output=True, timeout=30)
        for row in git.stdout.decode("utf-8", "replace").splitlines():
            candidate = self.repository / row[3:]
            if candidate.is_file():
                files.append(candidate)
        state = []
        for path in sorted(set(files)):
            if path.exists():
                information = path.stat()
                state.append((str(path), information.st_size, information.st_mtime_ns))
        return hashlib.sha256(json.dumps([state, git.stdout.decode("utf-8", "replace"), head.stdout.decode(),
            self.controls.revision], sort_keys=True).encode()).hexdigest()

    def run(self):
        self.initialize()
        if self.args.check:
            self.data.update(state="checked", activity="Imports, saved instructions, controls and credential availability checked; no model call or publication performed.")
            self.save()
            print(self.data["activity"], flush=True)
            return 0
        if self.previously_completed:
            if self.storage_mode:
                evidence = self.storage_helper.verify_completion(self.storage_config_path, require_complete=True)
                if not (evidence.get("complete") is True or evidence.get("state") == "complete"):
                    raise RuntimeError("The saved storage cleanup no longer verifies as complete.")
                publication = self.verify_storage_publication()
                evidence = {**evidence, "state": "complete", "publication": publication}
                self.data["publication"] = publication
            else:
                with self.publisher.authenticated():
                    self.publisher.git("fetch", "origin", "main")
                evidence = self.verification.verify_closeout(self.repository, self.args.snapshot,
                    source_run_id=self.source_run_id, expected_counts=self.expected_counts)
            self.data.update(state=evidence["state"], activity="This saved task is already published and verified.", verification=evidence)
            self.completed = True
            self.save()
            self.heartbeat(force=True)
            return 0
        while not self.completed and not self.exit_requested:
            if self.pending_tools:
                self.execute_pending()
            if not self.completed and not self.exit_requested:
                self.request()
        return 3 if self.exit_requested else 0

    def close(self):
        if self.ledger is not None:
            self.ledger.close()
            self.ledger = None
        active_path = self.state_directory / "execution/active.json"
        active = read_json(active_path)
        if active.get("pid") == os.getpid() and active.get("phase") == self.phase:
            active_path.unlink(missing_ok=True)
        if self.lock is not None:
            self.lock.close()
            self.lock = None


def main(argv=None):
    args = parser().parse_args(argv)
    for name in ("budget_usd", "project_budget_usd", "minutes", "max_model_calls"):
        value = getattr(args, name)
        if value is not None and (not math.isfinite(value) or value < 0 or name == "project_budget_usd" and value == 0):
            parser().error(name.replace("_", "-") + " must be finite and nonnegative; project budget must be positive.")
    runtime = load_runtime(args.runtime)
    runner = TaskRunner(args, runtime)
    if args.status:
        saved = read_json(runner.latest_path)
        if args.json:
            print(json.dumps(saved, indent=2))
        elif not saved:
            print(runner.label + " not started | No task execution has been recorded.")
        else:
            spending, settings = saved.get("spending", {}), saved.get("settings", {})
            publication = saved.get("publication", {})
            print(f"{runner.label} {saved.get('state', 'unknown')} | step {saved.get('step', 1)}/5\n"
                  f"Updated UTC: {saved.get('updated_utc', 'unknown')}\n"
                  f"Current: {saved.get('activity', '')}\n"
                  f"Remaining: {saved.get('remaining', '')}\n"
                  f"Issue: {saved.get('issue') or 'none'}\n"
                  f"Model calls: {saved.get('model_calls', 0)} / {settings.get('max_model_calls') if settings.get('max_model_calls') is not None else 'unlimited'}; "
                  f"run ${spending.get('run_usd', 0):.4f}; project ${spending.get('project_usd', 0):.4f}\n"
                  f"GitHub: {publication.get('state', 'not yet confirmed')}; commit {publication.get('commit', 'none')}")
            if runner.storage_mode:
                print(runner.storage_totals_text(saved.get("storage", {})))
        return 0
    if args.stop:
        atomic_json(runner.stop_path, {"requested_utc": now()})
        print(runner.label + " stop requested; completed files and task receipts are retained.")
        return 0
    previous = {}
    def stop(signum, frame):
        runner.stop_event.set()
    for signum in (signal.SIGINT, signal.SIGTERM):
        previous[signum] = signal.signal(signum, stop)
    try:
        return runner.run()
    except BaseException as error:
        interrupted = isinstance(error, (InterruptedError, KeyboardInterrupt))
        message = runtime.controls.safe_text(f"{type(error).__name__}: {error}")
        if hasattr(runner, "receipt_path"):
            runner.data.update(state="paused" if interrupted else "blocked", activity=message, issue=message)
            if runner.storage_mode and hasattr(runner, "storage_config_path") and not args.check:
                try:
                    runner.data["storage"] = runner.storage_helper.summarize(runner.storage_config_path)
                    runner.publish_storage_progress()
                except Exception as reporting_error:
                    runner.data["reporting_issue"] = runtime.controls.safe_text(str(reporting_error))
            runner.save()
        print(runner.label + " " + ("paused" if interrupted else "blocked") + " | " + message, file=sys.stderr, flush=True)
        return 130 if interrupted else 1
    finally:
        runner.close()
        for signum, handler in previous.items():
            signal.signal(signum, handler)


if __name__ == "__main__":
    raise SystemExit(main())
