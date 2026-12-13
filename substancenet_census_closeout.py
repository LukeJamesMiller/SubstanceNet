#!/usr/bin/env python3
"""Execute the saved census closeout task, independently of the census queue."""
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

VERSION = "2026-12-13-closeout-1"
MODEL = "gpt-6.2-sol"
ROLE = "census_closeout"
EMBEDDED_MODULES = {'substancenet_closeout_verification': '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', 'substancenet_closeout_accounting': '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'}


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


class TaskRunner:
    def __init__(self, args, runtime_namespace):
        self.args, self.runtime = args, runtime_namespace
        self.repository = args.repo.expanduser().resolve()
        self.runtime_directory = args.runtime.expanduser().resolve()
        result = subprocess.run(["git", "-C", str(self.repository), "remote", "get-url", "origin"],
                                capture_output=True, text=True, timeout=30, check=True)
        self.identity = self.runtime.state.canonical_repository_identity(result.stdout.strip())
        self.state_directory = Path(self.runtime.state.state_path(self.identity))
        self.directory = self.state_directory / "census-closeout"
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.stop_path, self.latest_path = self.directory / "stop.json", self.directory / "latest.json"
        self.stop_event = threading.Event()
        self.lock = self.ledger = self.client = self.publisher = None
        self.started = self.last_heartbeat = self.last_controls = time.monotonic()
        self.controls = None
        self.current_command = None
        self.completed = False
        self.data = {}
        self.cli_settings = {key: getattr(args, key) for key in ("budget_usd", "project_budget_usd", "max_model_calls") if getattr(args, key) is not None}
        self.previous_control_settings = {}
        self.verification, self.accounting = load_helpers()

    def log(self, event, **details):
        record = {"time": now(), "event": event, **details}
        safe = self.runtime.controls.safe_text(json.dumps(record, ensure_ascii=False, default=str))
        if getattr(self, "event_path", None):
            with self.event_path.open("a") as stream:
                stream.write(safe + "\n")
        message = details.get("message") or details.get("reason")
        if message:
            print(now() + " CLOSEOUT " + event + " | " + self.runtime.controls.safe_text(message), flush=True)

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
        self.save()
        spending = self.data.get("spending", {})
        print(f"CLOSEOUT {self.data.get('state', 'preparing')} | step {self.data.get('step', 1)}/5 | "
              f"{self.data.get('activity', '')}\n"
              f"Remaining: {self.data.get('remaining', '')}\n"
              f"Issue: {self.data.get('issue') or 'none'}\n"
              f"Model calls: {self.data.get('model_calls', 0)} / {self.settings.get('max_model_calls') if self.settings.get('max_model_calls') is not None else 'unlimited'}; "
              f"run ${spending.get('run_usd', 0):.4f}; project ${spending.get('project_usd', 0):.4f}\n"
              f"GitHub: {self.data.get('publication', {}).get('state', 'not yet confirmed')}", flush=True)

    def tick(self, allow_pause=False):
        if time.monotonic() - self.last_controls >= float(self.settings.get("controls_seconds", 15)):
            self.refresh_controls(fetch=False)
        if self.stop_path.exists() or (self.state_directory / "census/stop.json").exists():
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
        task = self.args.instructions.expanduser().read_text() if self.args.instructions else local.get("instructions", "")
        if not task.strip():
            raise RuntimeError("No saved task instructions found. Supply --instructions PATH or use census_control.py instruct --file PATH.")
        if self.runtime.controls.safe_text(task) != task:
            raise ValueError("Task instructions contain a credential value; use its environment variable name.")
        self.original_snapshot = read_json(self.state_directory / "census/latest.json")
        self.source_run_id = self.original_snapshot.get("run_id")
        if not self.source_run_id:
            raise RuntimeError("The saved census run identity is missing; preserve the local result before starting closeout.")
        task_key = hashlib.sha256((self.args.snapshot + "\0" + self.source_run_id + "\0" + task).encode()).hexdigest()[:20]
        self.task_directory = self.directory / task_key
        self.task_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.receipt_path = self.task_directory / "task.json"
        prior = read_json(self.receipt_path)
        self.run_id = prior.get("run_id") or (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-census-closeout-" + uuid.uuid4().hex[:8])
        self.event_path = self.task_directory / "events.jsonl"
        self.journal_path = self.task_directory / "conversation.json"
        self.work_directory = Path("/mnt/substancenet_data") / "census-closeout" / task_key
        self.work_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not (self.task_directory / "original-census-status.json").exists():
            atomic_json(self.task_directory / "original-census-status.json", self.original_snapshot)
        original = read_json(self.task_directory / "original-census-status.json")
        self.expected_counts = self.verification.expected_counts_from_checkpoint(original)
        self.data = {**prior, "version": VERSION, "run_id": self.run_id, "source_run_id": self.source_run_id,
                     "task_key": task_key, "task_directory": str(self.task_directory), "work_directory": str(self.work_directory),
                     "snapshot": self.args.snapshot, "started_utc": prior.get("started_utc", now()),
                     "state": "running", "step": prior.get("step", 1), "activity": "Executing the saved census closeout instructions",
                     "remaining": prior.get("remaining", "Repackage final documents, reconcile reports, verify and publish"),
                     "model_calls": prior.get("model_calls", 0), "issue": ""}
        self.stop_path.unlink(missing_ok=True)
        # The previous one-shot census stop has already completed, proven by
        # this process holding the same lock. Persistent owner action is retained.
        (self.state_directory / "census/stop.json").unlink(missing_ok=True)
        atomic_json(self.state_directory / "execution/active.json", {
            "run_id": self.run_id, "pid": os.getpid(), "phase": "census_closeout",
            "source_run_id": self.source_run_id, "started_utc": now()})
        self.ledger = self.accounting.create_ledger(self.state_directory, self.identity, self.run_id,
            float(self.settings["budget_usd"]), float(self.settings["project_budget_usd"]), supervisor_lock=self.lock)
        self.publisher = self.runtime.publication.CensusPublication(self.repository, self.state_directory, self.log,
            self.args.snapshot, enabled=True, publish_every=1, stop_event=self.stop_event)
        self.publisher.owner_controls = self.controls
        context = {"repository": str(self.repository), "runtime": str(self.runtime_directory),
                   "python": sys.executable, "private_work": str(self.work_directory),
                   "state_directory": str(self.state_directory), "source_run_id": self.source_run_id,
                   "expected_completed_counts": self.expected_counts,
                   "retained_task_progress": {key: self.data.get(key) for key in ("step", "activity", "remaining", "issue")}}
        self.base_messages = [{"role": "developer", "content": RULES},
                              {"role": "user", "content": "CURRENT OWNER TASK:\n" + task + "\n\nExisting owner controls:\n" + settings["planning_instructions"] + "\n\nExecution context:\n" + json.dumps(context)}]
        journal = read_json(self.journal_path)
        self.messages = journal.get("messages") or list(self.base_messages)
        self.pending_tools = journal.get("pending_tools", [])
        self.pending_owner_update = None
        self.previously_completed = prior.get("state") in {"complete", "complete_with_limitations"} and bool(prior.get("verification"))
        self.refresh_controls(fetch=False)
        self.save()
        self.log("started", message="Saved instructions loaded. Running only census closeout; the original queue is not started.")
        self.heartbeat(force=True)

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
        encoded_bound = len(json.dumps(self.messages).encode()) + len(json.dumps(TOOLS).encode()) + 4096
        reservation = self.runtime.budget.estimate_usage_cost(MODEL, {"input_tokens": encoded_bound, "output_tokens": output_tokens})
        supports_reservations = "reservation_usd" in inspect.signature(self.runtime.budget.BudgetLedger.start_request).parameters
        kwargs = {"reservation_usd": max(reservation, .000001)} if supports_reservations else {}
        identifier = self.ledger.start_request(MODEL, ROLE, **kwargs)
        self.data["model_calls"] += 1
        self.log("api_start", request_id=identifier, model=MODEL, role=ROLE, reservation_usd=reservation)
        self.save()
        timeout = float(self.settings.get("repair_request_seconds", 120))
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(self.client.with_options(timeout=timeout).responses.create,
                    model=MODEL, input=self.messages, reasoning={"effort": self.settings.get("reasoning_effort", "low")},
                    max_output_tokens=output_tokens, tools=TOOLS, parallel_tool_calls=False, store=False, service_tier="default")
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
                           PYTHONPATH=str(self.runtime_directory) + os.pathsep + environment.get("PYTHONPATH", ""))
        # Only the guarded publisher needs Git credentials; source checks and
        # transformation helpers do not need direct model or credential access.
        for name in list(environment):
            if re.search(r"KEY|TOKEN|PASSWORD|SECRET|CREDENTIAL", name, re.I) or name in {"GIT_ASKPASS", "SSH_ASKPASS"}:
                environment.pop(name, None)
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
        self.save()
        return {"commit": commit, **publication}

    def update_progress(self, step, activity, remaining, issue):
        if not 1 <= int(step) <= 5:
            raise ValueError("Closeout step must be between 1 and 5.")
        self.data.update(step=int(step), activity=activity, remaining=remaining, issue=issue, state="running")
        self.heartbeat(force=True)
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

    def finish(self, summary):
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
        while self.pending_tools and not self.completed:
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
                    if call["name"] not in {tool["name"] for tool in TOOLS}:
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
        files = [self.repository / "census" / self.args.snapshot / name for name in (
            "MANIFEST.json", "MEASUREMENT_ALLOWANCE.json", "BASELINE.json", "REPORT.md", "progress.json")]
        files += [self.repository / "QUESTIONS.md", self.repository / "STATUS.md"]
        files += list(self.runtime_directory.glob("*.py"))
        files += [path for path in self.work_directory.rglob("*") if path.is_file()]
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
            with self.publisher.authenticated():
                self.publisher.git("fetch", "origin", "main")
            evidence = self.verification.verify_closeout(self.repository, self.args.snapshot,
                source_run_id=self.source_run_id, expected_counts=self.expected_counts)
            self.data.update(state=evidence["state"], activity="This saved closeout is already published and verified.", verification=evidence)
            self.completed = True
            self.save()
            self.heartbeat(force=True)
            return 0
        while not self.completed:
            if self.pending_tools:
                self.execute_pending()
            if not self.completed:
                self.request()
        return 0

    def close(self):
        if self.ledger is not None:
            self.ledger.close()
            self.ledger = None
        active_path = self.state_directory / "execution/active.json"
        active = read_json(active_path)
        if active.get("pid") == os.getpid() and active.get("phase") == "census_closeout":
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
            print("CLOSEOUT not started | No closeout execution has been recorded.")
        else:
            spending, settings = saved.get("spending", {}), saved.get("settings", {})
            publication = saved.get("publication", {})
            print(f"CLOSEOUT {saved.get('state', 'unknown')} | step {saved.get('step', 1)}/5\n"
                  f"Updated UTC: {saved.get('updated_utc', 'unknown')}\n"
                  f"Current: {saved.get('activity', '')}\n"
                  f"Remaining: {saved.get('remaining', '')}\n"
                  f"Issue: {saved.get('issue') or 'none'}\n"
                  f"Model calls: {saved.get('model_calls', 0)} / {settings.get('max_model_calls') if settings.get('max_model_calls') is not None else 'unlimited'}; "
                  f"run ${spending.get('run_usd', 0):.4f}; project ${spending.get('project_usd', 0):.4f}\n"
                  f"GitHub: {publication.get('state', 'not yet confirmed')}; commit {publication.get('commit', 'none')}")
        return 0
    if args.stop:
        atomic_json(runner.stop_path, {"requested_utc": now()})
        print("Closeout stop requested; completed files and task receipts are retained.")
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
            runner.save()
        print("CLOSEOUT " + ("paused" if interrupted else "blocked") + " | " + message, file=sys.stderr, flush=True)
        return 130 if interrupted else 1
    finally:
        runner.close()
        for signum, handler in previous.items():
            signal.signal(signum, handler)


if __name__ == "__main__":
    raise SystemExit(main())
