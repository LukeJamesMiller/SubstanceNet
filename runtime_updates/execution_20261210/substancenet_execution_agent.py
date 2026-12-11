"""Bounded Sol development and worker-count advice on one spending ledger.

Execution, waiting, successful-job handling and reporting remain deterministic.
The API client and existing ledger are loaded only for a new development task
or a bounded worker-capacity review. Both share the call and spending limits.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import tempfile
import time
import uuid

MAX_OUTPUT_TOKENS = 5000
MAX_INPUT_BYTES = 120_000
MAX_COMMAND_OUTPUT_BYTES = 12_000
MAX_FILE_BYTES = 500_000
SECRET_NAME = re.compile(r"(?:token|secret|password|passwd|api[_-]?key|private[_-]?key|credential)", re.I)
PROTECTED_NAMES = {"OVERRIDES.md", "QUESTIONS.md", "standing_rules.md", "dataset_specification.md", "candidate_sources.md", "AGENTS.md"}
PROTECTED_DIRECTORIES = {".git", "protocols", ".substancenet-runtime"}
RUNTIME_MODULES = {"substancenet_supervisor.py", "substancenet_production.py", "substancenet_budget.py",
                   "substancenet_overrides.py", "substancenet_status.py", "substancenet_research.py",
                   "substancenet_context.py", "substancenet_gates.py", "substancenet_reporting.py",
                   "substancenet_run.py", "substancenet_workflows.py", "substancenet_recipes.py",
                   "substancenet_worker_capacity.py", "substancenet_worker_coordination.py"}
ROLE = "development_worker"
COORDINATION_ROLE = "worker_coordinator"
COORDINATION_INPUT_BYTES = 8_000
COORDINATION_OUTPUT_TOKENS = 1_024
COORDINATION_RULES = """Choose the number of concurrent deterministic SubstanceNet commands.
Use only the supplied capacity and workload summary. Aim to keep independent
eligible work running. The safe_worker_limit is a hard upper bound already
computed from live resource checks. Choose an integer from 1 through that bound;
prefer the supplied recommended_workers unless measured load or workload mix
provides a concrete reason to lower it. Existing commands are not stopped when
the target changes. Do not change data scope, budgets, retries, storage reserves,
or publisher cooldowns. You have no tools. Return only the requested JSON with
workers and one short reason based on the supplied measurements.
"""
REQUEST_PROTOCOL_VERSION = "responses-function-call-v2"
# These are the replayable fields of the public Responses input item schemas.
# Keep reasoning state and assistant phase, without copying output-only metadata.
RESPONSE_INPUT_FIELDS = {
    "function_call": {"type", "id", "call_id", "name", "arguments", "async", "caller", "namespace", "status"},
    "reasoning": {"type", "id", "summary", "content", "encrypted_content", "status"},
    "message": {"type", "id", "content", "role", "status", "phase"},
}

WORKER_RULES = """You implement one bounded SubstanceNet task directly. No coordinator or delegation.
The owner instructions below remain authoritative. Existing approvals persist.
Produce executable code and a finite workflow plan where the task needs one.
Write plans to execution/plans/*.json using the supplied workflow schema. Reuse
existing collectors and receipts. Successful batches must proceed without model
calls. Use the actual collector interfaces; read relevant source before using it.
Do not launch production downloads, uploads, full-dataset scans, reconstructions,
remote validation sweeps, or waiting/polling loops. Your shell is for source reads,
implementation and small offline tests only, with a 120-second execution limit.
Do not use git commit, push, reset, clean, checkout, or change branches. Do not
edit owner instructions, OVERRIDES.md, QUESTIONS.md, protocols, credentials,
runtime modules or spending state. Shell commands have local privileges; these
restrictions apply to them as well as write_file. Do not install packages or make
external requests merely to check code. Do not change scientific scope silently.
Read only relevant code excerpts. Use write_file for complete small code files.
Run a focused offline unittest or pytest check of the behavior you changed. A
successful check and observable code/plan artifacts are required for completion.
Return only JSON {"state":"complete|partial|blocked","summary":"what changed and
the actual test result","plan_path":"execution/plans/name.json or empty"}.
If the needed information is missing, record the specific gap and stop. Do not
invent CLI arguments or continue spending on unchanged failures.
"""

TOOLS = [
    {"type": "function", "name": "run_shell", "description": "Read code or run one small offline development check. No production execution or publication.",
     "strict": True, "parameters": {"type": "object", "properties": {
         "command": {"type": "string"}, "description": {"type": "string"}},
         "required": ["command", "description"], "additionalProperties": False}},
    {"type": "function", "name": "write_file", "description": "Write a small UTF-8 source or workflow-plan file inside the repository. Owner and runtime control files are protected.",
     "strict": True, "parameters": {"type": "object", "properties": {
         "path": {"type": "string"}, "content": {"type": "string"}},
         "required": ["path", "content"], "additionalProperties": False}},
]


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _response_item_as_input(item):
    """Use public SDK aliases and omit unset/null output fields on replay."""
    if callable(getattr(item, "to_dict", None)):
        payload = item.to_dict(mode="json", use_api_names=True, exclude_unset=True, exclude_none=True)
    elif callable(getattr(item, "model_dump", None)):
        payload = item.model_dump(mode="json", by_alias=True, exclude_unset=True, exclude_none=True)
    elif getattr(item, "type", None) == "function_call":
        payload = {"type": "function_call", "call_id": item.call_id,
                   "name": item.name, "arguments": item.arguments}
    else:
        raise TypeError("The development response item has no supported JSON serializer.")
    item_type = payload.get("type")
    if item_type not in RESPONSE_INPUT_FIELDS:
        raise ValueError(f"Unsupported development response item type: {item_type!r}.")
    return {name: value for name, value in payload.items()
            if name in RESPONSE_INPUT_FIELDS[item_type] and value is not None}


def is_legacy_async_serialization_failure(record):
    """Allow one upgrade retry only for the confirmed old async_ request bug."""
    if not isinstance(record, dict) or "request_protocol" in record:
        return False
    result = record.get("result", record)
    if not isinstance(result, dict) or result.get("state") not in {"blocked", "failed"}:
        return False
    message = result.get("summary") or result.get("message") or ""
    if not isinstance(message, str):
        return False
    return bool(re.search(r"(?:\A|\bBadRequestError:\s*)Error code:\s*400\b", message)
                and re.search(r"\bUnknown parameter:\s*['\"]?input\[\d+\]\.async_\b", message))


def _atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor, temporary = tempfile.mkstemp(prefix=".development-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


class DevelopmentWorker:
    def __init__(self, repository, state_directory, run_id, repository_identity, logger,
                 deadline, stop_event, budget_usd=10, project_budget_usd=650,
                 max_calls=40, model="gpt-6.2-sol", effort="low"):
        self.repository = Path(repository).resolve()
        self.state_directory = Path(state_directory).resolve()
        self.run_id, self.repository_identity = str(run_id), str(repository_identity)
        self.logger, self.deadline, self.stop_event = logger, deadline, stop_event
        self.budget_usd, self.project_budget_usd = float(budget_usd), float(project_budget_usd)
        self.max_calls, self.model, self.effort = int(max_calls), model, effort
        if not math.isfinite(self.budget_usd) or self.budget_usd < 0:
            raise ValueError("Development budget must be finite and nonnegative.")
        if not math.isfinite(self.project_budget_usd) or self.project_budget_usd <= 0:
            raise ValueError("Project budget must be positive and finite.")
        if self.max_calls < 0 or self.max_calls > 200:
            raise ValueError("Development call limit must be between 0 and 200.")
        if model != "gpt-6.2-sol" or effort not in {"low", "medium", "high"}:
            raise ValueError("The development worker supports Sol with low, medium or high effort.")
        self._client = self._ledger = self._budget_module = None
        self._calls = 0
        self._coordination_calls = 0
        self._coordination_usd = 0.0
        self._coordination_uncertain = set()
        self._closed = False
        self._api_blocked = None
        self._secrets = sorted({value for name, value in os.environ.items()
                                if SECRET_NAME.search(name) and len(value) >= 8}, key=len, reverse=True)

    def redact(self, text):
        text = str(text)
        for secret in self._secrets:
            text = text.replace(secret, "[REDACTED]")
        return text

    def _log(self, event, *, role=ROLE, **details):
        safe = json.loads(self.redact(json.dumps(details, ensure_ascii=False, default=str)))
        self.logger(event, role=role, **safe)

    def totals(self):
        coordination = {"coordination_model_calls": self._coordination_calls,
                        "coordination_usd": self._coordination_usd,
                        "coordination_unresolved_requests": len(self._coordination_uncertain)}
        if self._ledger is not None:
            return {**self._ledger.totals(), "model_calls": self._calls, "api_blocked": self._api_blocked,
                    **coordination}
        project = run = 0.0
        ledger_path = self.state_directory / "spending.sqlite3"
        if ledger_path.exists():
            try:
                with sqlite3.connect(ledger_path.as_uri() + "?mode=ro", uri=True) as connection:
                    project, run = connection.execute(
                        "SELECT COALESCE(SUM(charge_usd),0), COALESCE(SUM(CASE WHEN run_id=? THEN charge_usd ELSE 0 END),0) FROM requests",
                        (self.run_id,),
                    ).fetchone()
            except sqlite3.Error:
                pass
        return {"run_usd": float(run), "project_usd": float(project),
                "remaining_usd": max(0.0, min(self.budget_usd - run, self.project_budget_usd - project)),
                "run_reserved_usd": 0.0, "project_reserved_usd": 0.0, "model_calls": self._calls,
                "api_blocked": self._api_blocked, **coordination}

    def _initialize(self):
        if self._client is not None and self._ledger is not None:
            return
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is missing; deterministic execution can continue.")
        self._budget_module = importlib.import_module("substancenet_budget")
        if self._ledger is None:
            self._ledger = self._budget_module.BudgetLedger(
                self.state_directory / "spending.sqlite3", self.repository_identity,
                self.run_id, self.budget_usd, self.project_budget_usd,
            )
        if self._client is None:
            openai = importlib.import_module("openai")
            self._client = openai.OpenAI(max_retries=0, timeout=120)

    def _request(self, model_input, *, tools=None, max_output_tokens=MAX_OUTPUT_TOKENS,
                 max_input_bytes=MAX_INPUT_BYTES, timeout_seconds=120, role=ROLE,
                 response_format=None):
        if self._closed or self.stop_event.is_set() or time.monotonic() >= self.deadline:
            raise RuntimeError("Development stopped at the run deadline or stop request.")
        if self._api_blocked:
            raise RuntimeError(self._api_blocked)
        if self._calls >= self.max_calls or self.budget_usd <= 0:
            raise RuntimeError("Development allowance exhausted; deterministic execution can continue.")
        self._initialize()
        encoded = json.dumps(model_input, ensure_ascii=False).encode("utf-8")
        if len(encoded) > max_input_bytes:
            raise RuntimeError("Development context exceeds the bounded input limit.")
        request_tools = TOOLS if tools is None else tools
        bound = len(encoded) + len(json.dumps(request_tools).encode()) + 4096
        if response_format is not None:
            bound += len(json.dumps(response_format).encode())
        reserve = self._budget_module.estimate_usage_cost(self.model, {
            "input_tokens": bound, "output_tokens": max_output_tokens,
        })
        request_id = self._ledger.start_request(self.model, role, reservation_usd=max(reserve, 0.000001))
        self._calls += 1
        if role == COORDINATION_ROLE:
            self._coordination_calls += 1
        started = time.monotonic()
        self._log("api_start", request_id=request_id, model=self.model,
                  reservation_usd=reserve, reasoning_effort=self.effort, role=role)
        try:
            request_options = {} if response_format is None else {"text": {"format": response_format}}
            response = self._client.with_options(timeout=min(timeout_seconds, max(0.1, self.deadline - started))).responses.create(
                model=self.model, input=model_input, reasoning={"effort": self.effort},
                max_output_tokens=max_output_tokens, tools=request_tools, parallel_tool_calls=False,
                store=False, service_tier="default", **request_options,
            )
        except BaseException as error:
            if getattr(error, "status_code", None) in {400, 401, 403, 404, 422, 429}:
                self._ledger.reject_request(request_id)
                if getattr(error, "status_code", None) == 400:
                    self._api_blocked = ("The API rejected a request with HTTP 400; further model calls are paused for this run. "
                                         + self.redact(f"{type(error).__name__}: {error}")[:3000])
            else:
                self._ledger.mark_request_uncertain(request_id)
                if role == COORDINATION_ROLE:
                    self._coordination_uncertain.add(request_id)
                self._api_blocked = "An API charge is unresolved; further model calls are paused."
            self._log("api_error", request_id=request_id, reason=self.redact(error), seconds=time.monotonic()-started, role=role)
            raise
        try:
            if response.usage is None:
                raise RuntimeError("The API response has no usage record.")
            usage = response.usage.model_dump(mode="json") if hasattr(response.usage, "model_dump") else dict(response.usage)
            cost = self._ledger.finish_request(request_id, usage, response.id)
            if role == COORDINATION_ROLE:
                self._coordination_usd += cost
        except BaseException:
            self._ledger.mark_request_uncertain(request_id)
            if role == COORDINATION_ROLE:
                self._coordination_uncertain.add(request_id)
            self._api_blocked = "An API charge is unresolved; further model calls are paused."
            raise
        self._log("api_finish", request_id=request_id, response_id=response.id,
                  seconds=time.monotonic()-started, input_tokens=usage.get("input_tokens", 0),
                  output_tokens=usage.get("output_tokens", 0), cost_usd=cost, role=role, **self.totals())
        if response.status != "completed":
            raise RuntimeError(f"Model response is {response.status}; its usage was recorded.")
        return response

    def recommend_workers(self, context):
        """One tool-free advisory request, charged to the shared run ledger."""
        if not isinstance(context, dict):
            raise ValueError("Worker coordination needs a capacity object.")
        upper_bound = context.get("safe_worker_limit")
        if type(upper_bound) is not int or not 1 <= upper_bound <= 16:
            raise ValueError("Worker coordination requires a positive capacity bound of at most 16.")
        response_format = {
            "type": "json_schema", "name": "worker_count_recommendation", "strict": True,
            "schema": {"type": "object", "properties": {
                "workers": {"type": "integer"}, "reason": {"type": "string"}},
                "required": ["workers", "reason"], "additionalProperties": False},
        }
        response = self._request([
            {"role": "system", "content": COORDINATION_RULES},
            {"role": "user", "content": self.redact(json.dumps(context, separators=(",", ":")))},
        ], tools=[], max_output_tokens=COORDINATION_OUTPUT_TOKENS,
            max_input_bytes=COORDINATION_INPUT_BYTES, timeout_seconds=30,
            role=COORDINATION_ROLE, response_format=response_format)
        text = getattr(response, "output_text", "")
        if not isinstance(text, str) or len(text.encode("utf-8")) > 4_096:
            raise ValueError("Worker advice returned no bounded JSON result.")
        decision = json.loads(text)
        if (not isinstance(decision, dict) or set(decision) != {"workers", "reason"}
                or type(decision.get("workers")) is not int
                or not 1 <= decision["workers"] <= upper_bound
                or not isinstance(decision.get("reason"), str)
                or not decision["reason"].strip() or len(decision["reason"]) > 500):
            raise ValueError("Worker advice did not match the allowed count and reason.")
        return {"workers": decision["workers"], "reason": self.redact(" ".join(decision["reason"].split()))}

    def _path(self, name):
        if not isinstance(name, str) or not name or "\\" in name:
            raise ValueError("A repository-relative path is required.")
        path = Path(name)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("The path must remain inside the repository.")
        if any(part in PROTECTED_DIRECTORIES for part in path.parts) or path.name in PROTECTED_NAMES:
            raise ValueError("Owner instructions and runtime state cannot be edited by the development worker.")
        if path.name in RUNTIME_MODULES or path.name.startswith("substancenet_execution_"):
            # Runtime modules are never a development-plan output.
            raise ValueError("The development worker cannot replace runtime modules.")
        if path.name in {".env", ".netrc", ".gitconfig"} or path.name.startswith(".env.") or path.suffix in {".pem", ".key"}:
            raise ValueError("The development worker cannot write credential files.")
        destination = self.repository / path
        if not destination.resolve().is_relative_to(self.repository):
            raise ValueError("The path resolves outside the repository.")
        for candidate in (destination, *destination.parents):
            if candidate == self.repository:
                break
            if candidate.is_symlink():
                raise ValueError("Development output paths must not be symlinks.")
        return destination

    def _write_file(self, name, content):
        destination = self._path(name)
        if not isinstance(content, str) or len(content.encode()) > MAX_FILE_BYTES:
            raise ValueError("Development files must be UTF-8 text of at most 500 KB.")
        if self.redact(content) != content:
            raise ValueError("A credential value appeared in proposed file content.")
        if destination.suffix == ".py":
            compile(content, name, "exec")
        if str(name).startswith("execution/plans/"):
            plan = json.loads(content)
            if not isinstance(plan, dict) or not isinstance(plan.get("tasks"), list) or not plan["tasks"]:
                raise ValueError("A workflow plan must contain a nonempty tasks list.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(prefix=".development-", dir=destination.parent)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                stream.write(content)
            os.replace(temporary, destination)
        finally:
            Path(temporary).unlink(missing_ok=True)
        return {"written": name, "bytes": len(content.encode())}

    def _run_shell(self, command, description, attempt_directory):
        if not isinstance(command, str) or not command.strip() or len(command) > 20_000:
            raise ValueError("Use one bounded development command.")
        if self.redact(command) != command:
            raise ValueError("Do not include credential values in commands.")
        if re.search(r"\bgit\s+(?:[^\n;&|]*?\s)?(?:add|push|commit|reset|clean|checkout|switch)\b", command):
            raise ValueError("Development commands cannot publish or rewrite Git state.")
        environment = os.environ.copy()
        for name in list(environment):
            if SECRET_NAME.search(name) or name in {"GIT_ASKPASS", "SSH_ASKPASS"}:
                environment.pop(name, None)
        environment.update(GIT_TERMINAL_PROMPT="0", PYTHONDONTWRITEBYTECODE="1",
                           SUBSTANCENET_DEVELOPMENT_ONLY="1")
        log_path = attempt_directory / ("shell-" + uuid.uuid4().hex[:12] + ".log")
        started = time.monotonic()
        limit = min(self.deadline, started + 120)
        description = self.redact(description)[:240]
        self._log("development_shell_start", description=description)
        interrupted = False
        with log_path.open("w+b") as output:
            os.chmod(log_path, 0o600)
            process = subprocess.Popen(["bash", "-c", command], cwd=self.repository, env=environment,
                                       stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            heartbeat = started
            try:
                while process.poll() is None:
                    if self.stop_event.is_set() or time.monotonic() >= limit:
                        interrupted = True
                        break
                    try:
                        process.wait(timeout=min(0.25, max(0.01, limit-time.monotonic())))
                    except subprocess.TimeoutExpired:
                        pass
                    if time.monotonic() - heartbeat >= 30:
                        self._log("development_heartbeat", description=description, seconds=round(time.monotonic()-started))
                        heartbeat = time.monotonic()
            finally:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            output.seek(0, os.SEEK_END)
            length = output.tell()
            output.seek(max(0, length-MAX_COMMAND_OUTPUT_BYTES))
            text = self.redact(output.read(MAX_COMMAND_OUTPUT_BYTES).decode("utf-8", errors="replace"))
        # Keep only redacted bounded output on disk; command text is never logged.
        log_path.write_text(text, encoding="utf-8")
        result = {"exit_code": 124 if interrupted else process.returncode, "output": text,
                  "seconds": round(time.monotonic()-started, 3)}
        self._log("development_shell_finish", description=description, exit_code=result["exit_code"], seconds=result["seconds"])
        return result

    def _snapshot_changes(self):
        """Fingerprint only changed source/plan files, never the dataset."""
        result = subprocess.run(["git", "-C", str(self.repository), "status", "--porcelain=v1", "-z", "--untracked-files=all"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
        if result.returncode:
            raise RuntimeError("Cannot inspect local development changes.")
        snapshot = {}
        entries = result.stdout.split(b"\0")
        skip = False
        for entry in entries:
            if skip:
                skip = False
                continue
            if not entry:
                continue
            code, name = entry[:2].decode("ascii", "replace"), os.fsdecode(entry[3:])
            if "R" in code or "C" in code:
                skip = True
            path = self.repository / name
            if path.suffix not in {".py", ".toml", ".yaml", ".yml", ".json", ".md"}:
                continue
            if path.suffix == ".json" and not name.startswith("execution/"):
                continue
            if name.startswith(("snapshots/", "collection_records/", "results/", "access_test/")):
                continue
            if path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_FILE_BYTES:
                snapshot[name] = _digest(path.read_bytes())
            elif not path.exists():
                snapshot[name] = "deleted"
        return snapshot

    @staticmethod
    def _owned_development_path(name):
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or path.name in PROTECTED_NAMES or any(part in PROTECTED_DIRECTORIES for part in path.parts):
            return False
        if path.name in RUNTIME_MODULES or path.name.startswith("substancenet_execution_"):
            return False
        if name.startswith(("snapshots/", "collection_records/", "results/", "access_test/")):
            return False
        if path.suffix == ".json":
            return name.startswith("execution/")
        return path.suffix in {".py", ".toml", ".yaml", ".yml", ".md"} or path.name.startswith("requirements") and path.suffix == ".txt"

    def _capture_development_files(self):
        """Capture source bytes once for rollback; never read data payloads."""
        command = ["git", "-C", str(self.repository), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
                   "*.py", "*.toml", "*.yaml", "*.yml", "*.md", "execution/*.json", "requirements*.txt"]
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
        if result.returncode:
            raise RuntimeError("Cannot preserve source files before development.")
        files = {}
        for name in set(os.fsdecode(item) for item in result.stdout.split(b"\0") if item):
            if not self._owned_development_path(name):
                continue
            path = self.repository / name
            if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(self.repository):
                metadata = path.stat()
                if metadata.st_size <= MAX_FILE_BYTES:
                    files[name] = (path.read_bytes(), metadata.st_mode & 0o777)
        return files

    def _recover_incomplete_edits(self, previous, attempt_directory):
        current = self._capture_development_files()
        changed = sorted(name for name in set(previous) | set(current) if previous.get(name) != current.get(name))
        if not changed:
            return {}
        recovery = attempt_directory / ("recovery-" + uuid.uuid4().hex[:12])
        recovery.mkdir(mode=0o700)
        for name in changed:
            if name in current:
                saved = recovery / name
                saved.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                saved.write_bytes(current[name][0])
                os.chmod(saved, 0o600)
        _atomic_json(recovery / "recovery.json", {"changed_paths": changed,
            "deleted_by_attempt": [name for name in changed if name not in current],
            "new_in_attempt": [name for name in changed if name not in previous]})
        for name in changed:
            destination = self._path(name)
            if name not in previous:
                destination.unlink(missing_ok=True)
                continue
            data, mode = previous[name]
            destination.parent.mkdir(parents=True, exist_ok=True)
            descriptor, temporary = tempfile.mkstemp(prefix=".development-restore-", dir=destination.parent)
            try:
                with os.fdopen(descriptor, "wb") as stream:
                    stream.write(data)
                    os.fchmod(stream.fileno(), mode)
                os.replace(temporary, destination)
            finally:
                Path(temporary).unlink(missing_ok=True)
        return {"recovery_path": str(recovery), "attempted_changed_paths": changed}

    def develop(self, task_id, instructions, context, max_calls=12, force=False):
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("A task identifier is required.")
        if type(max_calls) is not int or not 1 <= max_calls <= 40:
            raise ValueError("Per-task call limit must be between 1 and 40.")
        context_text = context if isinstance(context, str) else json.dumps(context, ensure_ascii=False, sort_keys=True)
        if not isinstance(instructions, str):
            raise ValueError("Owner instructions must be supplied as text.")
        fingerprint = _digest(json.dumps([task_id, instructions, context_text], ensure_ascii=False).encode())
        directory = self.state_directory / "development_attempts" / _digest(task_id.encode())[:20]
        receipt_path = directory / "attempt.json"
        legacy_receipt = None
        if receipt_path.exists() and not force:
            receipt = json.loads(receipt_path.read_text())
            if receipt.get("fingerprint") == fingerprint:
                if is_legacy_async_serialization_failure(receipt):
                    legacy_receipt = receipt
                else:
                    previous = dict(receipt.get("result") or {})
                    previous.setdefault("changed_paths", [])
                    if previous.get("state") != "complete":
                        previous.update(state="blocked", summary="This unchanged development task was already attempted; no new API call was made. Previous result: " + previous.get("summary", "Interrupted before a result was recorded."))
                    previous.update(reused=True, receipt_path=str(receipt_path))
                    return previous
        base = [{"role": "developer", "content": self.redact(WORKER_RULES + "\n\nOWNER INSTRUCTIONS:\n" + instructions)},
                {"role": "user", "content": self.redact("Task ID: " + task_id + "\nRepository: " + str(self.repository) + "\n" + context_text)}]
        if len(json.dumps(base, ensure_ascii=False).encode()) > MAX_INPUT_BYTES - 20_000:
            return {"state": "blocked", "summary": "The task context is too large. Supply relevant source excerpts without removing owner instructions.", "changed_paths": []}
        if self._closed or self.stop_event.is_set() or time.monotonic() >= self.deadline:
            return {"state": "stopped", "summary": "Development was not started because the run is stopping.", "changed_paths": []}
        if self._calls >= self.max_calls or self.budget_usd <= 0:
            return {"state": "blocked", "summary": "Development allowance is exhausted; deterministic jobs can continue.", "changed_paths": []}
        if self._api_blocked:
            return {"state": "blocked", "summary": self._api_blocked, "changed_paths": [], "model_calls": 0}
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        before = self._snapshot_changes()
        previous_files = self._capture_development_files()
        receipt = {"task_id": task_id, "fingerprint": fingerprint, "run_id": self.run_id,
                   "started": time.time(), "state": "running", "request_protocol": REQUEST_PROTOCOL_VERSION}
        if legacy_receipt is not None:
            archived_path = directory / ("attempt-before-protocol-upgrade-" + uuid.uuid4().hex[:12] + ".json")
            _atomic_json(archived_path, legacy_receipt)
            receipt["superseded_receipt_path"] = str(archived_path)
            self._log("development_protocol_retry", task_id=task_id,
                      request_protocol=REQUEST_PROTOCOL_VERSION, previous_receipt_path=str(archived_path))
        _atomic_json(receipt_path, receipt)
        result = {"state": "partial", "summary": "The bounded development call limit was reached.", "changed_paths": []}
        initial_calls = self._calls
        history = []
        verified = False
        self._log("development_start", task_id=task_id, call_limit=min(max_calls, self.max_calls-self._calls))
        try:
            for _ in range(min(max_calls, self.max_calls-self._calls)):
                model_input = base + [item for group in history for item in group]
                while history and len(json.dumps(model_input, ensure_ascii=False).encode()) > MAX_INPUT_BYTES:
                    history.pop(0)
                    model_input = base + [item for group in history for item in group]
                response = self._request(model_input)
                calls = [item for item in response.output if getattr(item, "type", None) == "function_call"]
                if not calls:
                    parsed = json.loads(response.output_text)
                    if parsed.get("state") not in {"complete", "partial", "blocked"} or not isinstance(parsed.get("summary"), str):
                        raise ValueError("The development response did not contain valid completion JSON.")
                    result.update(state=parsed["state"], summary=self.redact(parsed["summary"])[:4000])
                    plan_path = parsed.get("plan_path")
                    if plan_path:
                        path = self._path(plan_path)
                        if not str(plan_path).startswith("execution/plans/") or not path.is_file():
                            raise ValueError("The claimed plan is not an existing execution/plans file.")
                        plan = json.loads(path.read_text())
                        if not isinstance(plan.get("tasks"), list) or not plan["tasks"]:
                            raise ValueError("The claimed plan has no executable tasks.")
                        result["plan_path"] = plan_path
                    break
                group = [_response_item_as_input(item) for item in response.output]
                for call in calls:
                    if self.stop_event.is_set() or time.monotonic() >= self.deadline:
                        raise RuntimeError("Development stopped at the run deadline or stop request.")
                    try:
                        arguments = json.loads(call.arguments)
                        if call.name == "write_file":
                            outcome = self._write_file(arguments["path"], arguments["content"])
                            verified = False
                        elif call.name == "run_shell":
                            before_shell = self._snapshot_changes()
                            outcome = self._run_shell(arguments["command"], arguments["description"], directory)
                            after_shell = self._snapshot_changes()
                            if before_shell != after_shell:
                                verified = False
                            if outcome["exit_code"] == 0 and re.search(r"\b(?:pytest|unittest)\b|(?:tests/|test_|check_)[\w./-]*\.py", arguments["command"]):
                                verified = True
                        else:
                            raise ValueError("Unsupported development tool.")
                    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as error:
                        outcome = {"error": self.redact(error)}
                    group.append({"type": "function_call_output", "call_id": call.call_id,
                                  "output": self.redact(json.dumps(outcome, ensure_ascii=False))})
                history.append(group)
        except (Exception, KeyboardInterrupt) as error:
            state = "stopped" if self.stop_event.is_set() or time.monotonic() >= self.deadline else "blocked"
            result.update(state=state, summary=self.redact(f"{type(error).__name__}: {error}")[:4000])
        finally:
            after = self._snapshot_changes()
            result["changed_paths"] = sorted(name for name, value in after.items() if before.get(name) != value)
            if result["state"] == "complete" and (not verified or (not result["changed_paths"] and not result.get("plan_path"))):
                result.update(state="partial", summary=result["summary"] + " Completion was not accepted: observable code/plan output and a passing focused test are required.")
            if result["state"] != "complete":
                unmanaged = [name for name in result["changed_paths"] if not self._owned_development_path(name)]
                try:
                    result.update(self._recover_incomplete_edits(previous_files, directory))
                    result["changed_paths"] = unmanaged
                    if result.get("recovery_path"):
                        result["summary"] += " Incomplete source edits were saved privately and the pre-attempt source files were restored."
                except Exception as recovery_error:
                    result["summary"] += " Source restoration needs review: " + self.redact(recovery_error)
                if unmanaged:
                    result["unmanaged_changed_paths"] = unmanaged
                    result["summary"] += " Edits outside the source transaction were retained for explicit review."
            result.update(model_calls=self._calls-initial_calls, receipt_path=str(receipt_path), tests_passed=verified)
            receipt.update(state="finished", finished=time.time(), result=result)
            _atomic_json(receipt_path, json.loads(self.redact(json.dumps(receipt, ensure_ascii=False))))
            self._log("development_finish", task_id=task_id, state=result["state"], summary=result["summary"], model_calls=result["model_calls"])
        return result

    def close(self):
        self._closed = True
        if self._ledger is not None:
            self._ledger.close()
            self._ledger = None
        if self._client is not None and hasattr(self._client, "close"):
            self._client.close()
        self._client = None
