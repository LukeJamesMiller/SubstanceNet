"""Small deterministic workflow runner. No model client or API dependency.

The caller supplies reviewed executable tasks. Successful tasks advance the DAG
locally; only a caller can request assistance for a failed task. Commands are
privileged processes, and declared checkout/resource locks are cooperative.
"""
from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path
import codecs
import copy
import hashlib
import json
import math
import os
import re
import selectors
import shutil
import signal
import subprocess
import sys
import threading
import time


SCHEMA_VERSION = 1
IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,119}$")
RESOURCE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,159}$")
TASK_FIELDS = {
    "id", "description", "argv", "cwd", "dependencies", "resources",
    "writes_checkout", "timeout_seconds", "retry_limit", "retryable_exit_codes",
    "resumable", "outputs", "reserve_bytes", "revision",
}
TERMINAL = {"succeeded", "failed", "blocked", "interrupted"}
STATUS_STATE_PRIORITY = {"failed": 0, "blocked": 1, "interrupted": 2, "running": 3, "pending": 4}


def _utc():
    return datetime.now(timezone.utc).isoformat()


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        os.chmod(temporary, 0o600)
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def task_status_detail(record, redact_text=str, message_limit=400):
    """Summarize receipt text without hiding a terminal diagnostic or log path."""
    message = redact_text(record.get("message") or "")
    if record.get("state") not in {"failed", "interrupted"}:
        return " ".join(message.split())[:message_limit]
    diagnostic_lines = [line.strip() for line in message.splitlines() if line.strip()]
    message = diagnostic_lines[-1] if diagnostic_lines else "No diagnostic recorded."
    if len(message) > message_limit:
        # Keep the exception type and the final detail even for a long line.
        leading_length = message_limit // 2
        message = message[:leading_length] + " ... " + message[-(message_limit - leading_length - 5):]
    details = [message]
    if record.get("exit_code") is not None:
        details.append("exit code: " + redact_text(record["exit_code"]))
    if record.get("log_file"):
        details.append("log: " + redact_text(record["log_file"]))
    return "; ".join(details)


def validate_plan(plan):
    """Return normalized tasks in dependency order; reject ambiguous plans."""
    if not isinstance(plan, dict) or plan.get("version", plan.get("schema_version", 1)) != 1:
        raise ValueError("Workflow plan must use schema version 1.")
    if not isinstance(plan.get("id"), str) or not IDENTIFIER.fullmatch(plan["id"]):
        raise ValueError("Workflow plan needs a simple id.")
    tasks = plan.get("tasks")
    if not isinstance(tasks, list) or not tasks or len(tasks) > 10000:
        raise ValueError("Workflow plan needs 1–10000 tasks.")
    normalized = {}
    for raw in tasks:
        if not isinstance(raw, dict) or set(raw) - TASK_FIELDS:
            raise ValueError("Unknown or invalid workflow task fields.")
        task = dict(raw)
        identifier = task.get("id")
        if not isinstance(identifier, str) or not IDENTIFIER.fullmatch(identifier) or identifier in normalized:
            raise ValueError("Task ids must be unique simple names.")
        argv = task.get("argv")
        if not isinstance(argv, list) or not argv or len(argv) > 256 or any(not isinstance(x, str) or "\0" in x for x in argv):
            raise ValueError(f"{identifier}: argv must be a nonempty list of strings.")
        if sum(map(len, argv)) > 100000:
            raise ValueError(f"{identifier}: command exceeds the size limit.")
        task.setdefault("description", identifier)
        if not isinstance(task["description"], str) or len(task["description"]) > 2000:
            raise ValueError(f"{identifier}: invalid description.")
        task.setdefault("cwd", "workspace")
        if not isinstance(task["cwd"], str):
            raise ValueError(f"{identifier}: cwd must be a string.")
        for field in ("writes_checkout", "resumable"):
            task.setdefault(field, False)
            if type(task[field]) is not bool:
                raise ValueError(f"{identifier}: {field} must be boolean.")
        task.setdefault("timeout_seconds", 7200)
        seconds = task["timeout_seconds"]
        if not isinstance(seconds, (float, int)) or isinstance(seconds, bool) or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError(f"{identifier}: timeout_seconds must be positive.")
        task.setdefault("retry_limit", 0)
        if type(task["retry_limit"]) is not int or not 0 <= task["retry_limit"] <= 5:
            raise ValueError(f"{identifier}: retry_limit must be 0–5.")
        task.setdefault("retryable_exit_codes", [])
        if not isinstance(task["retryable_exit_codes"], list) or any(type(code) is not int or code == 0 for code in task["retryable_exit_codes"]):
            raise ValueError(f"{identifier}: invalid retryable_exit_codes.")
        for field in ("dependencies", "resources", "outputs"):
            task.setdefault(field, [])
            if not isinstance(task[field], list) or any(not isinstance(item, str) or not item for item in task[field]):
                raise ValueError(f"{identifier}: {field} must be a list of strings.")
        if any(not RESOURCE.fullmatch(key) for key in task["resources"]):
            raise ValueError(f"{identifier}: invalid resource name.")
        task["dependencies"] = sorted(set(task["dependencies"]))
        task["resources"] = sorted(set(task["resources"]) | ({"repository-checkout"} if task["writes_checkout"] else set()))
        task.setdefault("reserve_bytes", 0)
        if type(task["reserve_bytes"]) is not int or not 0 <= task["reserve_bytes"] <= 10**13:
            raise ValueError(f"{identifier}: invalid reserve_bytes.")
        task.setdefault("revision", "1")
        if not isinstance(task["revision"], str) or len(task["revision"]) > 200:
            raise ValueError(f"{identifier}: revision must be a short string.")
        normalized[identifier] = task
    for task in normalized.values():
        if any(parent not in normalized for parent in task["dependencies"]):
            raise ValueError(f"{task['id']}: missing dependency.")
    ordered, visiting, visited = [], set(), set()

    def visit(identifier):
        if identifier in visiting:
            raise ValueError("Workflow dependencies contain a cycle.")
        if identifier in visited:
            return
        visiting.add(identifier)
        for parent in normalized[identifier]["dependencies"]:
            visit(parent)
        visiting.remove(identifier)
        visited.add(identifier)
        ordered.append(normalized[identifier])

    for identifier in normalized:
        visit(identifier)
    return ordered


class WorkflowExecutor:
    """Run reviewed tasks, optionally offering failure events to a repair callback.

    ``on_failure(failures, plan)`` may return a revised full plan or ``None``.
    The plan includes an ``execution_states`` snapshot. Repairs are synchronous
    in the coordinator; private commands continue while checkout writes pause.
    Returned plans may acknowledge selected failures with a top-level
    ``repair_handled_task_ids`` list; other failure events remain eligible.
    The caller owns repair/model budgets and repeated-cause policy.
    """

    def __init__(self, repository, state_directory, work_root, logger=None,
                 deadline=None, stop_event=None, workers=3,
                 reserve_bytes=5_000_000_000, retry_failed=False, on_success=None,
                 on_failure=None):
        if type(workers) is not int or not 1 <= workers <= 16:
            raise ValueError("workers must be 1–16.")
        self.repository = Path(repository).resolve()
        if not self.repository.is_dir():
            raise ValueError("Repository directory is unavailable.")
        self.state_directory = Path(state_directory).resolve()
        self.work_root = Path(work_root).resolve()
        for path in (self.state_directory, self.work_root):
            path.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.device = self.work_root.stat().st_dev
        self.logger = logger or (lambda event, **details: None)
        self.deadline = float("inf") if deadline is None else deadline
        self.stop_event = stop_event or threading.Event()
        self.workers, self.reserve_bytes, self.retry_failed = workers, reserve_bytes, retry_failed
        self.on_success = on_success
        self.on_failure = on_failure
        self.lock = threading.RLock()
        self.checkout_lock = threading.RLock()
        self.secrets = sorted({value for name, value in os.environ.items()
                               if len(value) >= 8 and any(word in name.upper() for word in ("TOKEN", "SECRET", "PASSWORD", "API_KEY"))}, key=len, reverse=True)
        self.records = {}

    def redact(self, value):
        value = str(value)
        for secret in self.secrets:
            value = value.replace(secret, "[REDACTED]")
        return value

    def _log(self, event, **details):
        safe = {key: self.redact(value) if isinstance(value, str) else value for key, value in details.items()}
        with self.lock:
            self.logger(event, **safe)

    def _save(self, identifier):
        with self.lock:
            _write_json(self.control / "tasks" / (identifier + ".json"), self.records[identifier])

    def record_publication(self, identifier, publication):
        """Persist a later publication retry without repeating successful data work."""
        with self.lock:
            record = self.records[identifier]
            record["publication"] = json.loads(self.redact(json.dumps(publication)))
            record["publication_pending"] = bool(isinstance(publication, dict) and
                                                  (publication.get("pending") or publication.get("state") == "pending"))
            if not record["publication_pending"]:
                record.pop("publication_error", None)
            self._save(identifier)
            return dict(record)

    def _expand(self, value, task):
        replacements = {"repo": str(self.repository), "work": str(self.plan_work / task["id"]),
                        "plan_work": str(self.plan_work), "state": str(self.state_directory),
                        "home": str(Path.home()), "python": sys.executable}
        # Replace only documented tokens. Literal braces in Python or JSON stay literal.
        for key, replacement in replacements.items():
            value = value.replace("{" + key + "}", replacement)
        return value

    def _cwd(self, task):
        value = task["cwd"]
        path = self.repository if value == "repo" else self.plan_work / task["id"] if value == "workspace" else Path(self._expand(value, task))
        path = path.resolve()
        if not any(path == root or root in path.parents for root in (self.repository, self.work_root)):
            raise ValueError(f"{task['id']}: cwd escapes repository and work root.")
        return path

    def _outputs(self, task):
        cwd = self._cwd(task)
        paths = []
        for value in task["outputs"]:
            path = Path(self._expand(value, task))
            path = (path if path.is_absolute() else cwd / path).resolve()
            if not any(path == root or root in path.parents for root in (self.repository, self.work_root, self.state_directory)):
                raise ValueError(f"{task['id']}: output escapes approved directories.")
            paths.append(path)
        return paths

    def _report(self):
        with self.lock:
            counts = {state: sum(record["state"] == state for record in self.records.values())
                      for state in ("pending", "running", "succeeded", "failed", "blocked", "interrupted")}
            if counts["running"] or counts["pending"]:
                state = "running"
            elif counts["interrupted"]:
                state = "stopped"
            elif counts["failed"] or counts["blocked"]:
                state = "partial"
            else:
                state = "complete"
            summary = {"schema_version": 1, "plan_id": self.plan_id, "state": state,
                       "updated_utc": _utc(), "model_calls": 0, "counts": counts,
                       "publication_pending": sum(bool(record.get("publication_pending")) for record in self.records.values()),
                       "tasks": [dict(record) for record in self.records.values()]}
            _write_json(self.control / "status.json", summary)
            lines = ["# Deterministic workflow status", "", f"Plan: `{self.plan_id}`", f"State: **{state}**",
                     f"Updated (UTC): {summary['updated_utc']}", "Model calls: **0**", "",
                     f"Tasks: {counts['succeeded']}/{len(self.records)} succeeded; {counts['running']} running; "
                     f"{counts['failed']} failed; {counts['blocked']} blocked; {counts['interrupted']} interrupted.", ""]
            if summary["publication_pending"]:
                lines.extend([f"Git publication remains pending for **{summary['publication_pending']}** successful task(s). Data work will not repeat for this reason.", ""])
            interesting = [record for record in self.records.values() if record["state"] != "succeeded"]
            interesting.sort(key=lambda record: STATUS_STATE_PRIORITY.get(record.get("state"), 5))
            for record in interesting[:40]:
                message = task_status_detail(record, self.redact, message_limit=300)
                lines.append(f"- **{record['state']}** `{record['id']}`: {self.redact(record['description'])}. {message}")
            if len(interesting) > 40:
                lines.append(f"- {len(interesting) - 40} additional tasks in status.json.")
            temporary = self.control / "status.md.tmp"
            temporary.write_text("\n".join(lines) + "\n", encoding="utf-8")
            os.chmod(temporary, 0o600)
            os.replace(temporary, self.control / "status.md")
            summary["status_json"] = str(self.control / "status.json")
            summary["status_markdown"] = str(self.control / "status.md")
            return summary

    @staticmethod
    def _terminate(process):
        if process.poll() is not None:
            return
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            return
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=3)

    def _command(self, task, attempt):
        workspace = self.plan_work / task["id"]
        workspace.mkdir(parents=True, exist_ok=True, mode=0o700)
        cwd = self._cwd(task)
        cwd.mkdir(parents=True, exist_ok=True, mode=0o700)
        argv = [self._expand(value, task) for value in task["argv"]]
        if any(self.redact(value) != value for value in argv):
            raise ValueError("A credential appears in argv; use the process environment instead.")
        environment = os.environ.copy()
        for name in ("SUBSTANCENET_RELEASE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN", "GITHUB_API_TOKEN"):
            if environment.get(name):
                environment["SUBSTANCENET_RELEASE_TOKEN"] = environment[name]
                break
        environment.pop("OPENAI_API_KEY", None)
        environment.update(SUBSTANCENET_REPO=str(self.repository), SUBSTANCENET_JOB_DIR=str(workspace),
                           TMPDIR=str(workspace), PYTHONUNBUFFERED="1", GIT_TERMINAL_PROMPT="0")
        log_path = self.control / "logs" / f"{task['id']}-attempt-{attempt}.log"
        log_path.parent.mkdir(mode=0o700, exist_ok=True)
        started = time.monotonic()
        timeout = min(self.deadline, started + task["timeout_seconds"])
        lines_printed, last_print = 0, 0.0
        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        pending = ""
        tail = ""
        interrupted = False
        timed_out = False
        process = None
        parent_finished = None
        with log_path.open("w", encoding="utf-8") as log:
            os.chmod(log_path, 0o600)

            def emit(value):
                nonlocal tail, lines_printed, last_print
                safe = self.redact(value)
                log.write(safe)
                log.flush()
                tail = (tail + safe)[-4000:]
                now = time.monotonic()
                if safe.strip() and (lines_printed < 5 or now - last_print >= 5):
                    self._log("workflow_output", task_id=task["id"], message=safe.strip()[-500:])
                    lines_printed += 1
                    last_print = now

            try:
                process = subprocess.Popen(argv, cwd=cwd, env=environment, stdin=subprocess.DEVNULL,
                                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
                assert process.stdout is not None
                with selectors.DefaultSelector() as selector:
                    selector.register(process.stdout, selectors.EVENT_READ)
                    while selector.get_map():
                        now = time.monotonic()
                        if self.stop_event.is_set() or now >= self.deadline:
                            interrupted = True
                            self._terminate(process)
                        elif now >= timeout:
                            timed_out = True
                            self._terminate(process)
                        ready = selector.select(timeout=0.25)
                        for key, _ in ready:
                            chunk = os.read(key.fd, 16384)
                            if not chunk:
                                selector.unregister(key.fileobj)
                                continue
                            pending += decoder.decode(chunk)
                            while "\n" in pending:
                                line, pending = pending.split("\n", 1)
                                emit(line + "\n")
                            # Preserve enough trailing bytes to redact a secret crossing chunks.
                            hold = max([len(secret) for secret in self.secrets] + [1024])
                            if len(pending) > 65536 + hold:
                                pending = self.redact(pending)
                                emit(pending[:-hold])
                                pending = pending[-hold:]
                        if process.poll() is not None:
                            # A detached descendant must not keep a closed job alive.
                            parent_finished = parent_finished or time.monotonic()
                            try:
                                os.killpg(process.pid, signal.SIGKILL if time.monotonic() - parent_finished >= 1 else signal.SIGTERM)
                            except ProcessLookupError:
                                pass
                    pending += decoder.decode(b"", final=True)
                    if pending:
                        emit(pending)
                code = process.wait()
            finally:
                if process is not None:
                    self._terminate(process)
                    if process.stdout is not None:
                        process.stdout.close()
        return {"exit_code": 124 if timed_out else code, "seconds": round(time.monotonic() - started, 3),
                "message": "Run stopped; partial output preserved." if interrupted else "Command time limit reached." if timed_out else tail.strip()[-2000:],
                "interrupted": interrupted, "log_file": str(log_path)}

    def _execute(self, task):
        if "repository-checkout" in task["resources"]:
            with self.checkout_lock:
                return self._execute_task(task)
        return self._execute_task(task)

    def _execute_task(self, task):
        identifier = task["id"]
        record = self.records[identifier]
        record.update(state="running", started_utc=_utc(), message="")
        self._save(identifier)
        self._log("workflow_started", task_id=identifier, description=task["description"])
        result = None
        try:
            for local_attempt in range(task["retry_limit"] + 1):
                record["attempts"] = record.get("attempts", 0) + 1
                self._save(identifier)
                result = self._command(task, record["attempts"])
                if result["interrupted"] or result["exit_code"] == 0:
                    break
                if local_attempt >= task["retry_limit"] or result["exit_code"] not in task["retryable_exit_codes"]:
                    break
                delay = min(60, 5 * 2**local_attempt)
                self._log("workflow_retry", task_id=identifier, seconds=delay, exit_code=result["exit_code"])
                if self.stop_event.wait(min(delay, max(0, self.deadline - time.monotonic()))):
                    result["interrupted"] = True
                    break
                if time.monotonic() >= self.deadline:
                    result["interrupted"] = True
                    break
            record.update(result or {})
            if result and result["interrupted"]:
                record["state"] = "interrupted"
            elif result and result["exit_code"] == 0:
                missing = [str(path) for path in self._outputs(task) if not path.exists()]
                record["state"] = "failed" if missing else "succeeded"
                if missing:
                    record["message"] = "Expected output is missing: " + ", ".join(missing)
                elif self.on_success is not None:
                    # Record completed data work before publication. A network
                    # failure must not cause a parser/download to run again.
                    record["publication_pending"] = True
                    self._save(identifier)
                    try:
                        with self.checkout_lock:
                            publication = self.on_success(task, dict(record))
                            self.record_publication(identifier, publication)
                    except Exception as error:
                        record["publication_error"] = self.redact(f"{type(error).__name__}: {error}")
                        self._log("workflow_publication_pending", task_id=identifier, message=record["publication_error"])
            else:
                record["state"] = "failed"
        except Exception as error:
            record.update(state="failed", message=self.redact(f"{type(error).__name__}: {error}"))
        finally:
            record["finished_utc"] = _utc()
            self._save(identifier)
            self._log("workflow_finished", task_id=identifier, state=record["state"], message=record.get("message", "")[-500:])
        return record

    def _adopt_repair(self, tasks, revised_plan, active_ids):
        """Revise queued/failed commands without disturbing active or finished work."""
        revised_tasks = validate_plan(copy.deepcopy(revised_plan))
        previous = {task["id"]: task for task in tasks}
        revised = {task["id"]: task for task in revised_tasks}
        if revised_plan["id"] != self.plan_id or revised.keys() != previous.keys():
            raise ValueError("Repair must preserve the plan and all task ids.")
        allowed = {"argv", "revision", "timeout_seconds"}
        changed = set()
        for identifier, task in previous.items():
            candidate = revised[identifier]
            differences = {key for key in task if task[key] != candidate[key]}
            if differences and (identifier in active_ids or self.records[identifier]["state"] not in {"failed", "pending", "blocked"} or differences - allowed):
                raise ValueError(f"{identifier}: repair may change only argv, revision and timeout_seconds of failed or queued tasks.")
            if differences:
                changed.add(identifier)
        if not changed:
            return tasks, []
        # Preserve dispatch order and keep active workers' task objects intact.
        updated = [revised[task["id"]] if task["id"] in changed else task for task in tasks]
        fingerprints = {}
        for task in updated:
            identifier = task["id"]
            fingerprint = _digest({"task": task, "dependencies": {key: fingerprints[key] for key in task["dependencies"]}})
            fingerprints[identifier] = fingerprint
            record = self.records[identifier]
            if identifier in changed:
                record["fingerprint"] = fingerprint
                if record["state"] != "blocked" or all(self.records[parent]["state"] not in {"failed", "blocked", "interrupted"}
                                                      for parent in task["dependencies"]):
                    record.update(state="pending", message="Repaired task definition changed; retry scheduled.")
                record.pop("repair_error", None)
                self._save(identifier)
            elif record["fingerprint"] != fingerprint:
                record["fingerprint"] = fingerprint
                if record["state"] == "blocked" and all(self.records[parent]["state"] not in {"failed", "blocked", "interrupted"}
                                                       for parent in task["dependencies"]):
                    record.update(state="pending", message="Repaired prerequisite queued; waiting for completion.")
                self._save(identifier)
        return updated, sorted(changed)

    def _repair_failures(self, tasks, plan, active_ids, notified_failures):
        """Notify once per failure event while private commands continue running."""
        if self.on_failure is None or self.stop_event.is_set() or time.monotonic() >= self.deadline:
            return tasks, plan, False
        by_id = {task["id"]: task for task in tasks}
        if any("repository-checkout" in by_id[identifier]["resources"] for identifier in active_ids):
            return tasks, plan, False
        # A worker may already have saved a failure before its future completes.
        # Wait for that event before replacing its task/receipt.
        failures = [dict(record) for identifier, record in self.records.items()
                    if record["state"] == "failed" and identifier not in active_ids]
        signatures = {record["id"]: _digest({key: record.get(key) for key in ("id", "attempts", "exit_code", "message")})
                      for record in failures}
        new_signatures = {identifier: signature for identifier, signature in signatures.items() if signature not in notified_failures}
        if not new_signatures:
            return tasks, plan, False
        remaining_failures = False
        # Publications can originate from private workers, so the scheduler's
        # checkout resource alone is insufficient to exclude repository edits.
        with self.checkout_lock:
            if self.stop_event.is_set() or time.monotonic() >= self.deadline:
                return tasks, plan, False
            notified_failures.update(signatures.values())
            self._report()
            self._log("workflow_repair_started", task_ids=[record["id"] for record in failures])
            try:
                callback_plan = copy.deepcopy(plan)
                callback_plan["execution_states"] = {identifier: "running" if identifier in active_ids else record["state"]
                                                     for identifier, record in self.records.items()}
                revised_plan = self.on_failure(copy.deepcopy(failures), callback_plan)
                changed = []
                if revised_plan is not None:
                    if not isinstance(revised_plan, dict):
                        raise ValueError("Repair callback must return a full plan or None.")
                    revised_plan = dict(revised_plan)
                    handled = revised_plan.pop("repair_handled_task_ids", list(signatures))
                    if not isinstance(handled, list) or any(not isinstance(identifier, str) or identifier not in signatures for identifier in handled):
                        raise ValueError("repair_handled_task_ids must list current failed task ids.")
                    tasks, changed = self._adopt_repair(tasks, revised_plan, active_ids)
                    if not handled and not changed:
                        raise ValueError("An empty repair acknowledgement requires a changed task definition.")
                    if not changed and not any(identifier in new_signatures for identifier in handled):
                        raise ValueError("Repair acknowledgement did not handle a new failure event.")
                    plan = dict(plan, tasks=tasks)
                    unhandled = {signature for identifier, signature in new_signatures.items()
                                 if identifier not in handled and self.records[identifier]["state"] == "failed"}
                    notified_failures.difference_update(unhandled)
                    remaining_failures = bool(unhandled)
                self._log("workflow_repair_finished", task_ids=changed)
            except Exception as error:
                notified_failures.update(signatures.values())
                remaining_failures = False
                message = self.redact(f"{type(error).__name__}: {error}")
                for failure in failures:
                    record = self.records[failure["id"]]
                    record["repair_error"] = message
                    self._save(record["id"])
                self._log("workflow_repair_error", message=message)
            self._report()
        return tasks, plan, remaining_failures

    def run(self, plan):
        tasks = validate_plan(copy.deepcopy(plan))
        plan = dict(plan, tasks=tasks)
        self.plan_id = plan["id"]
        self.control = self.state_directory / "workflows" / self.plan_id
        self.plan_work = self.work_root / "workflows" / self.plan_id
        self.control.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.plan_work.mkdir(mode=0o700, parents=True, exist_ok=True)
        fingerprints = {}
        self.records = {}
        for task in tasks:
            identifier = task["id"]
            self._cwd(task)
            self._outputs(task)
            fingerprint = _digest({"task": task, "dependencies": {key: fingerprints[key] for key in task["dependencies"]}})
            fingerprints[identifier] = fingerprint
            prior = None
            try:
                prior = json.loads((self.control / "tasks" / (identifier + ".json")).read_text())
            except (OSError, ValueError):
                pass
            record = {"id": identifier, "description": self.redact(task["description"]), "fingerprint": fingerprint,
                      "state": "pending", "attempts": 0, "created_utc": _utc(), "message": ""}
            if isinstance(prior, dict) and prior.get("fingerprint") == fingerprint:
                record = prior
                state = prior.get("state")
                if state == "succeeded" and all(path.exists() for path in self._outputs(task)):
                    pass
                elif state == "succeeded":
                    record.update(state="pending", message="Expected output missing; scheduling regeneration.")
                elif state in {"running", "interrupted"}:
                    may_resume = task["resumable"] or not record.get("attempts")
                    record.update(state="pending" if may_resume else "interrupted", message="Previous run interrupted; " + ("resuming declared resumable or unstarted task." if may_resume else "inspect side effects before explicitly retrying."))
                elif state == "failed":
                    if self.retry_failed:
                        record.update(state="pending", message="Explicit retry requested.")
                elif state in {"blocked", "pending"}:
                    record.update(state="pending", message="")
                else:
                    record.update(state="failed", message="Unknown receipt state; inspect before retrying.")
            if record["state"] == "succeeded" and any(self.records[parent]["state"] != "succeeded" for parent in task["dependencies"]):
                record.update(state="pending", message="A prerequisite must run again.")
            self.records[identifier] = record
            self._save(identifier)
        futures = {}
        by_id = {task["id"]: task for task in tasks}
        notified_failures = set()
        self._report()
        executor = ThreadPoolExecutor(max_workers=self.workers, thread_name_prefix="sn-workflow")
        last_heartbeat = time.monotonic()
        try:
            while True:
                if self.stop_event.is_set() or time.monotonic() >= self.deadline:
                    self.stop_event.set()
                    for record in self.records.values():
                        if record["state"] == "pending":
                            record.update(state="interrupted", message="Run ended before launch.")
                            self._save(record["id"])
                active_ids = set(futures.values())
                tasks, plan, remaining_failures = self._repair_failures(tasks, plan, active_ids, notified_failures)
                by_id = {task["id"]: task for task in tasks}
                resources = {resource for identifier in active_ids for resource in by_id[identifier]["resources"]}
                reserved = sum(by_id[identifier]["reserve_bytes"] for identifier in active_ids)
                for task in tasks:
                    identifier = task["id"]
                    record = self.records[identifier]
                    if record["state"] != "pending" or self.stop_event.is_set():
                        continue
                    parents = [self.records[parent]["state"] for parent in task["dependencies"]]
                    if any(state in {"failed", "blocked", "interrupted"} for state in parents):
                        record.update(state="blocked", message="A prerequisite did not succeed.")
                        self._save(identifier)
                        continue
                    if any(state != "succeeded" for state in parents) or len(futures) >= self.workers or resources.intersection(task["resources"]):
                        continue
                    if self.work_root.stat().st_dev != self.device or shutil.disk_usage(self.work_root).free < self.reserve_bytes + reserved + task["reserve_bytes"]:
                        if not futures:
                            record.update(state="blocked", message="Production volume changed or free space is below the configured reserve.")
                            self._save(identifier)
                        continue
                    # Mark running before submitting; a fast scheduler must never submit twice.
                    record.update(state="running", message="Starting command.")
                    self._save(identifier)
                    future = executor.submit(self._execute, task)
                    futures[future] = identifier
                    resources.update(task["resources"])
                    reserved += task["reserve_bytes"]
                if not futures:
                    if remaining_failures:
                        continue
                    break
                completed, _ = wait(futures, timeout=1, return_when=FIRST_COMPLETED)
                for future in completed:
                    futures.pop(future)
                    future.result()
                if completed or time.monotonic() - last_heartbeat >= 30:
                    summary = self._report()
                    if not completed:
                        self._log("workflow_heartbeat", plan_id=self.plan_id, counts=summary["counts"], active_tasks=list(futures.values()))
                    last_heartbeat = time.monotonic()
        except KeyboardInterrupt:
            self.stop_event.set()
            for record in self.records.values():
                if record["state"] == "pending":
                    record.update(state="interrupted", message="Stopped by user before launch.")
                    self._save(record["id"])
        finally:
            executor.shutdown(wait=True, cancel_futures=True)
        summary = self._report()
        self._log("workflow_complete", plan_id=self.plan_id, state=summary["state"], counts=summary["counts"], model_calls=0)
        return summary
