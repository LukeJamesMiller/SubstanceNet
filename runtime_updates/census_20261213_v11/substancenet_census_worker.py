"""Persistent census development with live controls and resumable private work.

Request, context and output buffers are bounded independently of the lifetime
of a repair. There is no implicit model-call or elapsed-time completion limit.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import time
from types import SimpleNamespace
import uuid

from substancenet_execution_agent import (
    DevelopmentWorker, REQUEST_PROTOCOL_VERSION, TOOLS, WORKER_RULES,
    _atomic_json, _response_item_as_input,
)


class RepairWaiting(RuntimeError):
    def __init__(self, state, message):
        super().__init__(message)
        self.state = state


EDIT_TOOLS = [
    {"type": "function", "name": "read_file", "description": "Read a selected line range from an isolated source file. Page through large files without placing the whole module in context.",
     "strict": True, "parameters": {"type": "object", "properties": {
         "path": {"type": "string"}, "start_line": {"type": "integer"}, "line_count": {"type": "integer"}},
         "required": ["path", "start_line", "line_count"], "additionalProperties": False}},
    {"type": "function", "name": "replace_text", "description": "Replace one exact, unique text occurrence in an isolated code file. Use for small edits to large modules; no full-file model output is needed.",
     "strict": True, "parameters": {"type": "object", "properties": {
         "path": {"type": "string"}, "old_text": {"type": "string"}, "new_text": {"type": "string"}},
         "required": ["path", "old_text", "new_text"], "additionalProperties": False}},
    {"type": "function", "name": "install_dependency", "description": "Install a required census reader library into a private immutable dependency directory. Prefer binary wheels. The environment and installed versions are recorded; the system environment is unchanged.",
     "strict": True, "parameters": {"type": "object", "properties": {
         "package_specification": {"type": "string"}, "purpose": {"type": "string"}},
         "required": ["package_specification", "purpose"], "additionalProperties": False}},
]

CONTINUATION_RULES = """Continue this census repair until a verified correction or a specific external dependency is established.
The owner may change instructions and controls while you work; CURRENT OWNER
INSTRUCTIONS in each request supersede prior routine workflow instructions.
Use read_file and replace_text for precise edits instead of rewriting large
modules. Work, test results and conversation checkpoints survive interruptions.
Return repaired_source_rows for a complete or independently useful partial fix.
When blocked, state the actual missing credential, owner decision, library,
evidence or access requirement. Do not declare a technical problem an owner
dependency merely because the current approach failed: inspect that result and
try a different justified approach. Avoid repeating an unchanged operation.
Use install_dependency when a native reader needs a missing Python library.
This explicit private dependency tool is authorized; arbitrary system package
changes or package installation through shell commands remain outside its scope.
"""


def dependency_paths(state_directory):
    root = Path(state_directory).resolve() / "census/dependencies"
    manifest = root / "manifest.json"
    if not manifest.is_file():
        return []
    document = json.loads(manifest.read_text())
    if document.get("version") != 1 or not isinstance(document.get("bundles"), list):
        raise ValueError("Unrecognized private dependency manifest.")
    result = []
    for entry in reversed(document["bundles"]):
        path = Path(entry["path"])
        if path.is_symlink() or not path.is_dir() or not path.resolve().is_relative_to(root):
            raise ValueError("Private dependency path does not identify a retained ordinary bundle.")
        result.append(str(path))
    return result


def _limit(value, name):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(name + " must be a nonnegative integer or unlimited.")
    return value


class CensusDevelopmentWorker(DevelopmentWorker):
    def __init__(self, *args, max_calls=None, instructions_callback=None, **kwargs):
        # The parent supplies API accounting, safe file paths and shell tooling;
        # its finite loop is replaced below, not used as a lifetime allowance.
        super().__init__(*args, max_calls=0, **kwargs)
        self.max_calls = math.inf if max_calls is None else _limit(max_calls, "Model calls")
        self.instructions_callback = instructions_callback
        self.request_seconds = 120.0
        self.shell_seconds = 120.0
        self.max_input_bytes = 120_000
        self.max_output_tokens = 5000
        self.control_revision = ""
        self.paused = False
        self.hold_state = None
        self.hold_message = None
        self.retry_after_epoch = None
        self._client_reset_requested = False
        self._transport_failures = 0
        self._last_request_id = None

    def redact(self, text):
        text = super().redact(str(text))
        return re.sub(r"(?i)(https?://)[^/\s:@]+:[^/\s@]+@", r"\1[REDACTED]@", text)

    def reconfigure(self, settings, revision, credentials_changed=False):
        if "max_model_calls" in settings:
            value = _limit(settings["max_model_calls"], "Model calls")
            self.max_calls = math.inf if value is None else value
        for name, attribute in (("budget_usd", "budget_usd"), ("project_budget_usd", "project_budget_usd"),
                                ("repair_request_seconds", "request_seconds"), ("repair_shell_seconds", "shell_seconds")):
            if name in settings:
                value = float(settings[name])
                if not math.isfinite(value) or value < 0 or (name != "budget_usd" and value == 0):
                    raise ValueError(name + " must be finite and positive.")
                setattr(self, attribute, value)
        for name, attribute in (("repair_max_input_bytes", "max_input_bytes"), ("repair_max_output_tokens", "max_output_tokens")):
            if name in settings:
                value = settings[name]
                if type(value) is not int or value <= 0:
                    raise ValueError(name + " must be a positive integer.")
                setattr(self, attribute, value)
        if "reasoning_effort" in settings:
            if settings["reasoning_effort"] not in {"low", "medium", "high"}:
                raise ValueError("Unknown reasoning effort.")
            self.effort = settings["reasoning_effort"]
        self.paused = settings.get("action", settings.get("state", "run")) == "pause"
        changed = revision != self.control_revision
        self.control_revision = str(revision)
        if credentials_changed:
            self._client_reset_requested = True
        if credentials_changed or changed:
            self.hold_state = self.hold_message = self.retry_after_epoch = None
            self._api_blocked = None
        if self._ledger is not None:
            with self._ledger._lock:
                self._ledger.run_budget_usd = self.budget_usd
                self._ledger.project_budget_usd = self.project_budget_usd

    def _log(self, event, *, role="development_worker", **details):
        if event == "api_start":
            self._last_request_id = details.get("request_id")
        return super()._log(event, role=role, **details)

    def _request(self, model_input, **kwargs):
        if self.paused:
            raise RepairWaiting("waiting_owner", "Owner paused new repair calls; private work is retained.")
        if self._client_reset_requested:
            if self._client is not None and hasattr(self._client, "close"):
                self._client.close()
            self._client = None
            self._client_reset_requested = False
            self._api_blocked = self.hold_state = self.hold_message = None
            self._secrets = sorted({value for name, value in os.environ.items()
                                    if re.search(r"TOKEN|SECRET|PASSWORD|API_KEY|CREDENTIAL", name, re.I) and len(value) >= 8}, key=len, reverse=True)
        if self.retry_after_epoch is not None:
            if time.time() < self.retry_after_epoch:
                raise RepairWaiting("retry_wait", self.hold_message or "Waiting before retrying the model service.")
            self.retry_after_epoch = None
            self.hold_state = self.hold_message = self._api_blocked = None
        if self.hold_state:
            raise RepairWaiting(self.hold_state, self.hold_message or "Repair is waiting for a changed dependency.")
        if self._calls >= self.max_calls:
            raise RepairWaiting("waiting_limit", "The owner-configured model-call limit is reached; change it in OVERRIDES.md to continue.")
        if not os.environ.get("OPENAI_API_KEY", "").strip() or os.environ["OPENAI_API_KEY"].startswith(("ghp_", "github_pat_")):
            self.hold_state = "waiting_credentials"
            self.hold_message = "OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry."
            raise RepairWaiting(self.hold_state, self.hold_message)
        kwargs.setdefault("tools", [*TOOLS, *EDIT_TOOLS])
        kwargs.setdefault("max_output_tokens", self.max_output_tokens)
        kwargs.setdefault("max_input_bytes", self.max_input_bytes)
        kwargs.setdefault("timeout_seconds", self.request_seconds)
        try:
            response = super()._request(model_input, **kwargs)
            self._transport_failures = 0
            return response
        except RepairWaiting:
            raise
        except Exception as error:
            code = getattr(error, "status_code", None)
            message = self.redact(f"{type(error).__name__}: {error}")[:4000]
            if code in {401, 403}:
                self.hold_state = "waiting_credentials"
                self.hold_message = "OpenAI authentication/access failed. Correct OPENAI_API_KEY in the private credential file; all repair requests are held meanwhile. " + message
            elif type(error).__name__ == "BudgetExceeded":
                self.hold_state = "waiting_budget"
                self.hold_message = message + " Update the explicit dollar allowance in OVERRIDES.md to continue."
            elif code == 429 and "insufficient_quota" in str(error):
                self.hold_state = "waiting_provider_budget"
                self.hold_message = "OpenAI rejected the account quota; correct provider billing or its project allowance. " + message
            elif code == 429 or code is not None and code >= 500 or type(error).__name__ in {"APITimeoutError", "APIConnectionError", "TimeoutError", "ConnectionError"}:
                if self._api_blocked and self._ledger is not None and self._last_request_id:
                    cover = getattr(self._ledger, "retain_interrupted_request", None)
                    if cover is not None:
                        cover(self._last_request_id, message)
                totals = self._ledger.totals() if self._ledger is not None else {}
                if totals.get("blocking_pending_requests", 0):
                    self.hold_state, self.hold_message = "waiting_reconciliation", message
                else:
                    self._transport_failures += 1
                    delay = min(300., 15. * 2 ** min(self._transport_failures - 1, 5))
                    try:
                        delay = max(delay, float(error.response.headers.get("retry-after", 0)))
                    except (AttributeError, TypeError, ValueError):
                        pass
                    self.retry_after_epoch = time.time() + delay
                    self.hold_state, self.hold_message = "retry_wait", f"Model service temporarily unavailable; retry in {delay:g} seconds. " + message
                    self._api_blocked = None
            elif self._api_blocked:
                self.hold_state, self.hold_message = "needs_attention", message
            if self.hold_state:
                self._log("development_waiting", state=self.hold_state, message=self.hold_message,
                          retry_after_epoch=self.retry_after_epoch)
                raise RepairWaiting(self.hold_state, self.hold_message) from error
            raise

    def _read_file(self, name, start_line, line_count):
        if type(start_line) is not int or start_line < 1 or type(line_count) is not int or line_count < 1:
            raise ValueError("Use positive start_line and line_count.")
        lines = self._path(name).read_text().splitlines()
        output = []
        length = 0
        for index in range(start_line - 1, min(len(lines), start_line - 1 + line_count)):
            line = f"{index + 1}: {lines[index]}\n"
            if output and length + len(line.encode()) > 24_000:
                break
            output.append(line)
            length += len(line.encode())
        return {"path": name, "text": self.redact("".join(output)), "next_line": start_line + len(output), "total_lines": len(lines)}

    def _replace_text(self, name, old_text, new_text):
        path = self._path(name)
        before = path.read_text()
        if not old_text or before.count(old_text) != 1:
            raise ValueError("old_text must identify exactly one occurrence; read the current file first.")
        return self._write_file(name, before.replace(old_text, new_text, 1))

    def _install_dependency(self, specification, purpose, attempt_directory):
        package = r"[A-Za-z0-9][A-Za-z0-9._-]*(?:\[[A-Za-z0-9_,.-]+\])?"
        version = r"(?:==|!=|~=|>=|<=|>|<)[A-Za-z0-9.*+!_-]+(?:\.[A-Za-z0-9.*+!_-]+)*"
        if not isinstance(specification, str) or not re.fullmatch(package + "(?:" + version + "(?:," + version + ")*)?", specification):
            raise ValueError("Use one Python package name, optional extras, and ordinary version constraints; no URLs, paths or pip options.")
        root = self.state_directory / "census/dependencies"
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        manifest = root / "manifest.json"
        document = json.loads(manifest.read_text()) if manifest.is_file() else {"version": 1, "bundles": []}
        for entry in reversed(document["bundles"]):
            if entry["package_specification"] == specification and Path(entry["path"]).is_dir():
                return {"state": "available", **entry, "cached": True}
        target = root / ("bundle-" + uuid.uuid4().hex)
        target.mkdir(mode=0o700)
        command = [os.sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-input",
                   "--prefer-binary", "--target", str(target), specification]
        outcome = self._run_shell(shlex.join(command), "Install reader dependency: " + str(purpose), attempt_directory)
        if outcome.get("exit_code") != 0:
            return {"state": "failed", "package_specification": specification, "retained_path": str(target), **outcome}
        packages = sorted({(distribution.metadata.get("Name", "unknown"), distribution.version)
                           for distribution in importlib.metadata.distributions(path=[str(target)])})
        expected = re.split(r"[\[<>=!~]", specification, 1)[0]
        normalize = lambda name: re.sub(r"[-_.]+", "-", name).lower()
        if not any(normalize(name) == normalize(expected) for name, _ in packages):
            raise ValueError("pip finished without installed metadata for the requested package; the bundle was not activated.")
        entry = {"package_specification": specification, "purpose": self.redact(str(purpose)), "path": str(target),
                 "installed_utc_epoch": time.time(), "packages": [{"name": name, "version": version} for name, version in packages]}
        document["bundles"].append(entry)
        _atomic_json(manifest, document)
        self._log("development_dependency_installed", specification=specification, packages=entry["packages"], path=str(target))
        return {"state": "installed", **entry}

    def _run_shell(self, command, description, attempt_directory):
        if not isinstance(command, str) or not command.strip() or len(command) > 20_000:
            raise ValueError("Use one focused development command.")
        if self.redact(command) != command:
            raise ValueError("Do not include credential values in commands.")
        if re.search(r"\bgit\s+(?:[^\n;&|]*?\s)?(?:add|push|commit|reset|clean|checkout|switch)\b", command):
            raise ValueError("Development commands cannot publish or rewrite Git state.")
        environment = {name: value for name, value in os.environ.items()
                       if not re.search(r"TOKEN|SECRET|PASSWORD|PASSWD|API.?KEY|PRIVATE.?KEY|CREDENTIAL", name, re.I)
                       and name not in {"GIT_ASKPASS", "SSH_ASKPASS"}}
        environment.update(GIT_TERMINAL_PROMPT="0", PYTHONDONTWRITEBYTECODE="1", SUBSTANCENET_DEVELOPMENT_ONLY="1")
        dependency_directories = dependency_paths(self.state_directory)
        if dependency_directories:
            environment["PYTHONPATH"] = os.pathsep.join([*dependency_directories, environment.get("PYTHONPATH", "")])
        log_path = Path(attempt_directory) / ("shell-" + uuid.uuid4().hex[:12] + ".log")
        started = time.monotonic()
        limit = min(self.deadline, started + self.shell_seconds)
        description = self.redact(description)[:240]
        self._log("development_shell_start", description=description, timeout_seconds=self.shell_seconds)
        interrupted = False
        with log_path.open("w+b") as output:
            os.chmod(log_path, 0o600)
            process = subprocess.Popen(["bash", "-c", command], cwd=self.repository, env=environment,
                                       stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
            heartbeat = started
            try:
                while process.poll() is None:
                    if self.stop_event.is_set() or time.monotonic() >= limit:
                        interrupted = True
                        break
                    try:
                        process.wait(timeout=min(.25, max(.01, limit-time.monotonic())))
                    except subprocess.TimeoutExpired:
                        pass
                    if time.monotonic()-heartbeat >= 30:
                        self._log("development_heartbeat", description=description, seconds=round(time.monotonic()-started))
                        heartbeat = time.monotonic()
            finally:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            output.seek(0, os.SEEK_END)
            output.seek(max(0, output.tell()-12_000))
            text = self.redact(output.read(12_000).decode("utf-8", errors="replace"))
        log_path.write_text(text)
        result = {"exit_code": 124 if interrupted else process.returncode, "output": text,
                  "seconds": round(time.monotonic()-started, 3), "timeout_seconds": self.shell_seconds}
        self._log("development_shell_finish", description=description, exit_code=result["exit_code"], seconds=result["seconds"])
        return result

    def develop(self, task_id, instructions, context, max_calls=None, force=False):
        if not isinstance(task_id, str) or not task_id.strip() or not isinstance(instructions, str):
            raise ValueError("Task ID and owner instructions are required.")
        local_limit = _limit(max_calls, "Per-attempt calls")
        context_text = context if isinstance(context, str) else json.dumps(context, ensure_ascii=False, sort_keys=True)
        directory = self.state_directory / "development_attempts" / hashlib.sha256(task_id.encode()).hexdigest()[:20]
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        receipt_path = directory / "attempt.json"
        checkpoint_path = directory / "continuation.json"
        before = self._snapshot_changes()
        previous_dependencies = dependency_paths(self.state_directory)
        identity_context = ({key: context.get(key) for key in ("selected_cause_keys", "diagnostic_reader_revision")}
                            if isinstance(context, dict) else context_text)
        fingerprint = hashlib.sha256(json.dumps([str(self.repository), identity_context], sort_keys=True).encode()).hexdigest()
        checkpoint = {}
        if checkpoint_path.exists():
            saved = json.loads(checkpoint_path.read_text())
            if saved.get("fingerprint") == fingerprint:
                checkpoint = saved
        previous_dependencies = checkpoint.get("dependencies_before", previous_dependencies)
        history = checkpoint.get("history", [])
        verified = bool(checkpoint.get("verified", False))
        tested_files = checkpoint.get("tested_files", {})
        last_operations = checkpoint.get("last_operations", {})
        pending_response = checkpoint.get("pending_response")
        protocol_issue = checkpoint.get("protocol_issue")
        initial_calls = self._calls
        result = {"state": "partial", "summary": "Repair remains in progress.", "changed_paths": [], "continuation_path": str(checkpoint_path), "workspace": str(self.repository)}
        receipt = {"task_id": task_id, "run_id": self.run_id, "fingerprint": fingerprint, "state": "running",
                   "started": time.time(), "request_protocol": REQUEST_PROTOCOL_VERSION, "workspace": str(self.repository)}
        _atomic_json(receipt_path, receipt)
        def save_checkpoint():
            _atomic_json(checkpoint_path, {"fingerprint": fingerprint, "history": history, "verified": verified,
                "tested_files": tested_files, "last_operations": last_operations,
                "pending_response": pending_response, "protocol_issue": protocol_issue, "dependencies_before": previous_dependencies,
                "updated": time.time(), "workspace": str(self.repository)})
        self._log("development_start", task_id=task_id, call_limit=local_limit, continuation=bool(checkpoint))
        try:
            while True:
                if self.paused:
                    raise RepairWaiting("waiting_owner", "Owner paused repair work; the current step is checkpointed.")
                if self.stop_event.is_set() or time.monotonic() >= self.deadline:
                    raise RepairWaiting("stopped" if self.stop_event.is_set() else "waiting_limit", "Repair checkpoint retained at the requested stop or time boundary.")
                if local_limit is not None and self._calls - initial_calls >= local_limit:
                    raise RepairWaiting("waiting_limit", "The explicit per-attempt call allowance was reached; work is retained.")
                live_instructions = self.instructions_callback() if self.instructions_callback else instructions
                base = [{"role": "developer", "content": self.redact(WORKER_RULES + "\n\n" + CONTINUATION_RULES + "\n\nCURRENT OWNER INSTRUCTIONS:\n" + live_instructions)},
                        {"role": "user", "content": self.redact("Task ID: " + task_id + "\nRepository: " + str(self.repository) + "\n" + context_text)}]
                model_input = base + [item for group in history for item in group]
                while history and len(json.dumps(model_input, ensure_ascii=False).encode()) > self.max_input_bytes:
                    history.pop(0)
                    model_input = base + [item for group in history for item in group]
                if len(json.dumps(model_input, ensure_ascii=False).encode()) > self.max_input_bytes:
                    raise RepairWaiting("needs_attention", "Owner instructions and repair context exceed the configured request buffer; increase repair_max_input_bytes or narrow this assignment.")
                if pending_response:
                    completed = {item.get("call_id") for item in pending_response if item.get("type") == "function_call_output"}
                    calls = [SimpleNamespace(**item) for item in pending_response
                             if item.get("type") == "function_call" and item.get("call_id") not in completed]
                    if not calls:
                        history.append(pending_response)
                        pending_response = None
                        save_checkpoint()
                        continue
                    response = None
                else:
                    try:
                        response = self._request(model_input)
                    except RuntimeError as error:
                        if "Model response is incomplete; its usage was recorded." not in str(error):
                            raise
                        issue = "The model response exceeded its output buffer. Use smaller replace_text edits and a concise completion object."
                        protocol_issue = issue
                        history.append([{"role": "user", "content": issue}])
                        self._log("development_protocol_feedback", issue=issue)
                        save_checkpoint()
                        continue
                    calls = [item for item in response.output if getattr(item, "type", None) == "function_call"]
                if not calls:
                    try:
                        parsed = json.loads(response.output_text)
                        if (not isinstance(parsed, dict) or parsed.get("state") not in {"complete", "partial", "blocked"}
                                or not isinstance(parsed.get("summary"), str)):
                            raise ValueError("Invalid completion fields")
                    except (ValueError, TypeError) as error:
                        issue = self.redact(str(response.output_text))[:4000]
                        protocol_issue = issue
                        history.append([{"role": "assistant", "content": issue}, {"role": "user", "content": 'Return valid JSON with state complete, partial or blocked, a summary, and repaired_source_rows for verified corrections. Continue using tools if work remains.'}])
                        self._log("development_protocol_feedback", issue="Invalid completion JSON; retained work continues with format feedback.")
                        save_checkpoint()
                        continue
                    protocol_issue = None
                    result.update({name: parsed[name] for name in ("state", "summary", "repaired_source_rows", "plan_path", "dependency", "next_strategy") if name in parsed})
                    result["summary"] = self.redact(result["summary"])[:4000]
                    break
                group = pending_response or [_response_item_as_input(item) for item in response.output]
                protocol_issue = None
                pending_response = group
                save_checkpoint()
                operations = {}
                for call in calls:
                    if self.stop_event.is_set():
                        raise RepairWaiting("stopped", "Repair stopped by the owner; private work is retained.")
                    try:
                        arguments = json.loads(call.arguments)
                        if not isinstance(arguments, dict):
                            raise ValueError("Tool arguments must be a JSON object.")
                    except (ValueError, TypeError) as error:
                        group.append({"type": "function_call_output", "call_id": call.call_id,
                                      "output": json.dumps({"error": self.redact(error), "instruction": "Correct the tool arguments and continue the retained repair."})})
                        save_checkpoint()
                        continue
                    read_identity = None
                    if call.name == "read_file":
                        try:
                            stat = self._path(arguments["path"]).stat()
                            read_identity = [stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]
                        except (OSError, ValueError, KeyError, TypeError):
                            pass
                    action = hashlib.sha256(json.dumps([call.name, arguments, self._snapshot_changes(),
                                                       self.control_revision, dependency_paths(self.state_directory), read_identity], sort_keys=True).encode()).hexdigest()
                    previous_outcome = last_operations.get(action)
                    cached = (call.name == "read_file" and read_identity is not None
                              and isinstance(previous_outcome, dict) and "error" not in previous_outcome)
                    try:
                        if cached:
                            outcome = dict(previous_outcome)
                        elif call.name == "write_file":
                            outcome = self._write_file(arguments["path"], arguments["content"])
                            verified = False
                        elif call.name == "replace_text":
                            outcome = self._replace_text(arguments["path"], arguments["old_text"], arguments["new_text"])
                            verified = False
                        elif call.name == "read_file":
                            outcome = self._read_file(arguments["path"], arguments["start_line"], arguments["line_count"])
                        elif call.name == "install_dependency":
                            outcome = self._install_dependency(arguments["package_specification"], arguments["purpose"], directory)
                            verified = False
                        elif call.name == "run_shell":
                            before_shell = self._snapshot_changes()
                            outcome = self._run_shell(arguments["command"], arguments["description"], directory)
                            if before_shell != self._snapshot_changes():
                                verified = False
                            if outcome["exit_code"] == 0 and re.search(r"\b(?:pytest|unittest)\b|(?:tests/|test_|check_)[\w./-]*\.py", arguments["command"]):
                                verified = True
                                tested_files = self._snapshot_changes()
                        else:
                            raise ValueError("Unsupported development tool.")
                    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as error:
                        outcome = {"error": self.redact(error)}
                    except RuntimeError as error:
                        if "Repair memory admission" not in str(error):
                            raise
                        self.hold_state = "waiting_resources"
                        self.hold_message = "Repair subprocess is waiting for RAM admission; its requested step is retained and will run without another model call."
                        self.retry_after_epoch = time.time() + 5
                        raise RepairWaiting(self.hold_state, self.hold_message) from error
                    stable_outcome = {key: value for key, value in outcome.items() if key not in {"seconds", "memory_guard", "timeout_seconds"}}
                    if last_operations.get(action) == stable_outcome:
                        outcome = {"repeated_unchanged_action": True, "cached": cached, "previous_result": stable_outcome,
                                   "instruction": "This exact operation produced the same result with unchanged inputs. Use the retained result. Change the diagnosis, test or implementation before another attempt; report a dependency only when evidence establishes one."}
                        self._log("development_repeated_operation", tool=call.name, cached=cached,
                                  message="Unchanged result retained; agent directed to change strategy.")
                    operations[action] = stable_outcome
                    group.append({"type": "function_call_output", "call_id": call.call_id, "output": self.redact(json.dumps(outcome, ensure_ascii=False))})
                    save_checkpoint()
                history.append(group)
                pending_response = None
                last_operations = operations
                save_checkpoint()
        except (Exception, KeyboardInterrupt) as error:
            state = getattr(error, "state", None) or ("stopped" if self.stop_event.is_set() else "blocked")
            result.update(state=state, summary=self.redact(f"{type(error).__name__}: {error}")[:4000])
        finally:
            after = self._snapshot_changes()
            result["changed_paths"] = sorted(after)
            verified = verified and after == tested_files
            if result["state"] == "complete" and (not verified or not result["changed_paths"]):
                result.update(state="partial", summary=result["summary"] + " A passing focused check and changed code are still required.")
            result.update(model_calls=self._calls-initial_calls, receipt_path=str(receipt_path), tests_passed=verified,
                          retry_after_epoch=self.retry_after_epoch, private_work_retained=True,
                          made_progress=after != before, dependency_paths=dependency_paths(self.state_directory),
                          dependencies_changed=dependency_paths(self.state_directory) != previous_dependencies)
            save_checkpoint()
            receipt.update(state="finished", finished=time.time(), result=result)
            _atomic_json(receipt_path, json.loads(self.redact(json.dumps(receipt, ensure_ascii=False))))
            self._log("development_finish", task_id=task_id, state=result["state"], summary=result["summary"], model_calls=result["model_calls"])
        return result
