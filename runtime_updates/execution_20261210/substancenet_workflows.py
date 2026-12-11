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
    "resumable", "outputs", "reserve_bytes", "revision", "yield_exit_code",
    "dispatch_priority",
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
        # Optional fields stay absent on legacy tasks: their complete normalized
        # definitions are fingerprinted in saved workflow receipts.
        if "yield_exit_code" in task:
            code = task["yield_exit_code"]
            if type(code) is not int or not 1 <= code <= 255 or code == 124:
                raise ValueError(f"{identifier}: yield_exit_code must be 1–255, excluding timeout code 124.")
            if not task["resumable"] or code in task["retryable_exit_codes"]:
                raise ValueError(f"{identifier}: a yielding task must be resumable and its yield code must not be retryable.")
        if "dispatch_priority" in task and (type(task["dispatch_priority"]) is not int or
                                              not 0 <= task["dispatch_priority"] <= 100):
            raise ValueError(f"{identifier}: dispatch_priority must be an integer from 0 to 100.")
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
                 on_failure=None, capacity_checks=False, automatic_workers=False,
                 worker_coordinator=None, retry_failed_exclude=(), held_task_ids=()):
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
        self.retry_failed_exclude = frozenset(retry_failed_exclude)
        if any(not isinstance(identifier, str) or not IDENTIFIER.fullmatch(identifier)
               for identifier in self.retry_failed_exclude):
            raise ValueError("retry_failed_exclude must contain valid task ids.")
        self.held_task_ids = frozenset(held_task_ids)
        if any(not isinstance(identifier, str) or not IDENTIFIER.fullmatch(identifier)
               for identifier in self.held_task_ids):
            raise ValueError("held_task_ids must contain valid task ids.")
        self.on_success = on_success
        self.on_failure = on_failure
        self.capacity_checks = bool(capacity_checks or automatic_workers)
        self.automatic_workers = bool(automatic_workers)
        self.worker_coordinator = worker_coordinator
        self.worker_target = workers
        self.capacity = {}
        self.coordination = {}
        self._allocation_signature = None
        self.process_ids = {}
        self.lock = threading.RLock()
        self.checkout_lock = threading.RLock()
        self.secrets = sorted({value for name, value in os.environ.items()
                               if len(value) >= 8 and any(word in name.upper() for word in ("TOKEN", "SECRET", "PASSWORD", "API_KEY"))}, key=len, reverse=True)
        self.records = {}
        self.scheduler = {}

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

    @staticmethod
    def _scheduler_message(scheduler):
        target = scheduler.get("worker_target", scheduler["workers"])
        parts = [f"{scheduler['running']}/{target} running"]
        if scheduler.get("automatic_workers"):
            parts[0] += f" (auto; ceiling {scheduler['workers']})"
        for key, label in (("waiting_dependencies", "waiting dependencies"),
                           ("waiting_workers", "ready waiting workers"),
                           ("waiting_resources", "ready waiting resources"),
                           ("waiting_disk", "ready waiting disk"),
                           ("waiting_memory", "ready waiting RAM"),
                           ("waiting_measurement", "waiting resource readings"),
                           ("waiting_volume", "ready waiting volume"),
                           ("blocked_disk", "blocked by disk"),
                           ("blocked_memory", "blocked by RAM"),
                           ("blocked_measurement", "blocked by unavailable resource readings"),
                           ("blocked_volume", "blocked by changed volume")):
            if scheduler.get(key):
                parts.append(f"{scheduler[key]} {label}")
        if scheduler.get("conflicting_resources"):
            resources = ", ".join(value if len(value) <= 64 else value[:61] + "..."
                                  for value in scheduler["conflicting_resources"][:3])
            parts.append("resource conflicts: " + resources)
        if scheduler.get("capacity_hold"):
            parts.append(scheduler["capacity_hold"])
        elif "disk_required_bytes" in scheduler:
            parts.append(f"disk: {scheduler['disk_required_bytes'] / 1e9:.2f} GB required, "
                         f"{scheduler['disk_free_bytes'] / 1e9:.2f} GB free "
                         f"({scheduler['reserved_bytes'] / 1e9:.2f} GB active reservations + "
                         f"{scheduler['safety_reserve_bytes'] / 1e9:.2f} GB safety reserve)")
        return "; ".join(parts)

    def _allocate_workers(self, tasks, active_ids):
        """Change admission only; active commands and task fingerprints stay intact."""
        if not self.capacity_checks:
            self.worker_target = self.workers
            return None
        from substancenet_worker_capacity import evaluate_worker_capacity, probe_capacity, process_tree_memory_bytes
        active = [task for task in tasks if task["id"] in active_ids]
        ready = [task for task in tasks if task["id"] not in active_ids
                 and self.records[task["id"]]["state"] == "pending"
                 and all(self.records[parent]["state"] == "succeeded" for parent in task["dependencies"])]
        def measured_capacity():
            snapshot = probe_capacity(self.repository, self.state_directory, self.work_root)
            with self.lock:
                identifiers = dict(self.process_ids)
            snapshot["active_memory_bytes"] = {identifier: process_tree_memory_bytes(identifiers[identifier])
                                               for identifier in active_ids if identifier in identifiers}
            return snapshot

        snapshot = measured_capacity()
        capacity = evaluate_worker_capacity(snapshot, ready, active, self.workers, self.reserve_bytes)
        recommendation = None
        if self.automatic_workers and self.worker_coordinator is not None and not self.stop_event.is_set():
            families = {}
            for task in ready:
                family = next((Path(argument).name for argument in task["argv"] if argument.endswith(".py")), "command")
                families[family] = families.get(family, 0) + 1
            recommendation = self.worker_coordinator.recommend({
                **capacity, "running_count": len(active), "ready_count": len(ready),
                "capacity": snapshot, "workload": {"families": families},
            })
            self.coordination = self.worker_coordinator.summary()
            # A model response can take seconds. Re-read capacity before admitting
            # commands; the earlier model recommendation cannot override it.
            snapshot = measured_capacity()
            capacity = evaluate_worker_capacity(snapshot, ready, active, self.workers, self.reserve_bytes)
        target = capacity["recommended_workers"] if self.automatic_workers else self.workers
        if type(recommendation) is int:
            target = recommendation
        self.worker_target = max(0, min(target, capacity["safe_worker_limit"], self.workers))
        self.capacity = capacity
        signature = (self.worker_target, capacity.get("cpu_worker_limit"),
                     tuple(sorted({item.get("reason_code", "") for item in capacity.get("held_tasks", [])})),
                     self.coordination.get("state"), recommendation)
        if signature != self._allocation_signature:
            reason = "; ".join(capacity.get("reasons", [])) or "Ready work fits current capacity."
            if self.coordination.get("source") == "model" and self.coordination.get("message"):
                reason += " Coordinator: " + self.coordination["message"]
            self._log("worker_allocation", workers=self.worker_target, maximum_workers=self.workers,
                      automatic=self.automatic_workers, capacity=capacity, coordination=self.coordination,
                      message=f"Target {self.worker_target}/{self.workers} workers; {reason}")
            self._allocation_signature = signature
        return snapshot

    def _dispatch_order(self, tasks):
        """Offer ready work fairly after a cooperative slice releases its slot.

        This changes admission order, never task definitions or dependency
        fingerprints. Explicit priorities permit short finalization/registration
        work to start before another slice once its dependencies are satisfied.
        """
        if not any("yield_exit_code" in task or "dispatch_priority" in task for task in tasks):
            return tasks
        return sorted(tasks, key=lambda task: (
            -task.get("dispatch_priority", 0),
            self.records[task["id"]].get("dispatch_sequence", 0)))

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
                       "updated_utc": _utc(), "model_calls": self.coordination.get("model_calls", 0),
                       "collection_model_calls": 0, "counts": counts,
                       "publication_pending": sum(bool(record.get("publication_pending")) for record in self.records.values()),
                       "tasks": [dict(record) for record in self.records.values()]}
            if self.scheduler:
                summary["scheduler"] = dict(self.scheduler)
            if self.coordination:
                summary["coordination"] = dict(self.coordination)
            _write_json(self.control / "status.json", summary)
            lines = ["# Deterministic workflow status", "", f"Plan: `{self.plan_id}`", f"State: **{state}**",
                     f"Updated (UTC): {summary['updated_utc']}", "Collection-command model calls: **0**", "",
                     f"Tasks: {counts['succeeded']}/{len(self.records)} succeeded; {counts['running']} running; "
                     f"{counts['failed']} failed; {counts['blocked']} blocked; {counts['interrupted']} interrupted.", ""]
            if self.scheduler:
                lines.extend([self._scheduler_message(self.scheduler) + ".", ""])
            if self.coordination:
                lines.extend(["Worker coordination: " + self.redact(json.dumps(self.coordination, ensure_ascii=False)) + ".", ""])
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
                with self.lock:
                    self.process_ids[task["id"]] = process.pid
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
                with self.lock:
                    self.process_ids.pop(task["id"], None)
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
                if (result["interrupted"] or result["exit_code"] == 0 or
                        result["exit_code"] == task.get("yield_exit_code")):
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
            elif result and result["exit_code"] == task.get("yield_exit_code"):
                stopped = self.stop_event.is_set() or time.monotonic() >= self.deadline
                record["state"] = "interrupted" if stopped else "pending"
                record["slices_completed"] = record.get("slices_completed", 0) + 1
                record["last_checkpoint_utc"] = _utc()
                detail = record.get("message", "").strip()
                record["message"] = ("Checkpoint saved; run stopped before the next slice." if stopped else
                                     "Checkpoint saved; remaining work queued.") + (" " + detail if detail else "")
                self._log("workflow_yielded", task_id=identifier,
                          slices_completed=record["slices_completed"], state=record["state"],
                          message=record["message"][-500:])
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
            if record["state"] == "pending":
                record.pop("finished_utc", None)
            else:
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
        self.scheduler = {}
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
                    if not (state == "interrupted" and identifier in self.held_task_ids):
                        may_resume = task["resumable"] or not record.get("attempts")
                        record.update(state="pending" if may_resume else "interrupted", message="Previous run interrupted; " + ("resuming declared resumable or unstarted task." if may_resume else "inspect side effects before explicitly retrying."))
                elif state == "failed":
                    if (self.retry_failed and identifier not in self.retry_failed_exclude
                            and identifier not in self.held_task_ids):
                        record.update(state="pending", message="Explicit retry requested.")
                elif state in {"blocked", "pending"}:
                    record.update(state="pending", message="")
                else:
                    record.update(state="failed", message="Unknown receipt state; inspect before retrying.")
            if record["state"] == "succeeded" and any(self.records[parent]["state"] != "succeeded" for parent in task["dependencies"]):
                record.update(state="pending", message="A prerequisite must run again.")
            if identifier in self.held_task_ids and record["state"] == "pending":
                record.update(state="blocked", message="Planning did not complete in the earlier phase; resume to plan its jobs.")
            self.records[identifier] = record
            self._save(identifier)
        dispatch_sequence = max((record.get("dispatch_sequence", 0) for record in self.records.values()), default=0)
        futures = {}
        by_id = {task["id"]: task for task in tasks}
        notified_failures = set()
        self._report()
        executor = ThreadPoolExecutor(max_workers=self.workers, thread_name_prefix="sn-workflow")
        last_heartbeat = time.monotonic()
        last_scheduler_event = 0.0
        last_scheduler_signature = None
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
                dispatch_tasks = self._dispatch_order(tasks)
                capacity_snapshot = self._allocate_workers(dispatch_tasks, active_ids)
                active_tasks = [by_id[identifier] for identifier in active_ids]
                newly_admitted_tasks = []
                resources = {resource for identifier in active_ids for resource in by_id[identifier]["resources"]}
                reserved = sum(by_id[identifier]["reserve_bytes"] for identifier in active_ids)
                waiting = dict(waiting_dependencies=0, waiting_workers=0, waiting_resources=0,
                               waiting_disk=0, waiting_volume=0, waiting_memory=0, waiting_measurement=0,
                               blocked_disk=0, blocked_volume=0, blocked_memory=0, blocked_measurement=0)
                conflicts = set()
                admission_holds = {}
                disk_requests = []
                free_bytes = None
                capacity_hold = None
                for task in dispatch_tasks:
                    identifier = task["id"]
                    record = self.records[identifier]
                    # A yielding command can save pending before its Future has
                    # returned. Its slot remains occupied until that return.
                    if identifier in active_ids or record["state"] != "pending" or self.stop_event.is_set():
                        continue
                    parents = [self.records[parent]["state"] for parent in task["dependencies"]]
                    if any(state in {"failed", "blocked", "interrupted"} for state in parents):
                        record.update(state="blocked", message="A prerequisite did not succeed.")
                        self._save(identifier)
                        continue
                    if any(state != "succeeded" for state in parents):
                        waiting["waiting_dependencies"] += 1
                        continue
                    task_conflicts = resources.intersection(task["resources"])
                    if task_conflicts:
                        waiting["waiting_resources"] += 1
                        conflicts.update(task_conflicts)
                        continue
                    if self.work_root.stat().st_dev != self.device:
                        waiting["waiting_volume"] += 1
                        admission_holds[identifier] = "Production volume changed; no command was started."
                        continue
                    if self.capacity_checks:
                        from substancenet_worker_capacity import assess_task_admission
                        assessment = assess_task_admission(capacity_snapshot, task, active_tasks,
                                                           newly_admitted_tasks, self.reserve_bytes)
                        if not assessment["allowed"]:
                            reason = assessment["reason_code"]
                            waiting["waiting_" + reason] += 1
                            if reason != "resources":
                                admission_holds[identifier] = assessment["message"]
                                capacity_hold = capacity_hold or assessment["message"]
                            continue
                    else:
                        free_bytes = shutil.disk_usage(self.work_root).free
                        required_bytes = self.reserve_bytes + reserved + task["reserve_bytes"]
                        if free_bytes < required_bytes:
                            waiting["waiting_disk"] += 1
                            disk_requests.append(task["reserve_bytes"])
                            admission_holds[identifier] = (
                                f"Insufficient free disk space: {required_bytes / 1e9:.2f} GB required, "
                                f"including the configured {self.reserve_bytes / 1e9:.2f} GB safety reserve; "
                                f"{free_bytes / 1e9:.2f} GB free. No command was started.")
                            continue
                    if len(futures) >= self.worker_target:
                        waiting["waiting_workers"] += 1
                        continue
                    # Mark running before submitting; a fast scheduler must never submit twice.
                    dispatch_sequence += 1
                    record.update(state="running", message="Starting command.", dispatch_sequence=dispatch_sequence)
                    self._save(identifier)
                    future = executor.submit(self._execute, task)
                    futures[future] = identifier
                    resources.update(task["resources"])
                    reserved += task["reserve_bytes"]
                    newly_admitted_tasks.append(task)
                # A later small task may free storage. Keep earlier admission
                # holds pending until a complete scan finds no active work.
                if not futures:
                    for identifier, message in admission_holds.items():
                        self.records[identifier].update(state="blocked", message=message)
                        self._save(identifier)
                    for reason in ("disk", "volume", "memory", "measurement"):
                        waiting["blocked_" + reason] = waiting["waiting_" + reason]
                        waiting["waiting_" + reason] = 0
                    if admission_holds:
                        for task in tasks:
                            record = self.records[task["id"]]
                            if record["state"] == "pending" and any(self.records[parent]["state"] in {"failed", "blocked", "interrupted"}
                                                                    for parent in task["dependencies"]):
                                record.update(state="blocked", message="A prerequisite did not succeed.")
                                self._save(task["id"])
                        waiting["waiting_dependencies"] = sum(record["state"] == "pending" for record in self.records.values())
                self.scheduler = dict(workers=self.workers, running=len(futures), **waiting,
                                      reserved_bytes=reserved, safety_reserve_bytes=self.reserve_bytes)
                if self.capacity_checks:
                    self.scheduler.update(worker_target=self.worker_target, automatic_workers=self.automatic_workers,
                                          capacity=dict(self.capacity))
                if capacity_hold:
                    self.scheduler["capacity_hold"] = capacity_hold
                if conflicts:
                    self.scheduler["conflicting_resources"] = sorted(conflicts)[:8]
                if disk_requests:
                    self.scheduler.update(disk_required_bytes=self.reserve_bytes + reserved + min(disk_requests),
                                          disk_free_bytes=free_bytes)
                # Byte-level free-space changes are not a new waiting reason.
                # Emit one aggregate event rather than a heartbeat per task.
                signature = _digest({key: value for key, value in self.scheduler.items()
                                     if key not in {"disk_free_bytes", "capacity", "capacity_hold"}})
                now = time.monotonic()
                if (futures or any(waiting.values())) and (signature != last_scheduler_signature or now - last_scheduler_event >= 30):
                    counts = {state: sum(record["state"] == state for record in self.records.values())
                              for state in ("pending", "running", "succeeded", "failed", "blocked", "interrupted")}
                    self._log("workflow_heartbeat", plan_id=self.plan_id, counts=counts,
                              active_tasks=list(futures.values()), scheduler=dict(self.scheduler),
                              message=self._scheduler_message(self.scheduler))
                    last_scheduler_signature, last_scheduler_event = signature, now
                if not futures:
                    if remaining_failures:
                        continue
                    break
                completed, _ = wait(futures, timeout=1, return_when=FIRST_COMPLETED)
                for future in completed:
                    futures.pop(future)
                    future.result()
                if completed or time.monotonic() - last_heartbeat >= 30:
                    self._report()
                    last_heartbeat = time.monotonic()
        except KeyboardInterrupt:
            self.stop_event.set()
            for record in self.records.values():
                if record["state"] == "pending":
                    record.update(state="interrupted", message="Stopped by user before launch.")
                    self._save(record["id"])
        finally:
            executor.shutdown(wait=True, cancel_futures=True)
        self.scheduler.update(running=0, reserved_bytes=0)
        for key in list(self.scheduler):
            if key.startswith("waiting_"):
                self.scheduler[key] = 0
        self.scheduler.pop("conflicting_resources", None)
        if not self.scheduler.get("blocked_disk"):
            self.scheduler.pop("disk_required_bytes", None)
            self.scheduler.pop("disk_free_bytes", None)
        summary = self._report()
        self._log("workflow_complete", plan_id=self.plan_id, state=summary["state"], counts=summary["counts"],
                  collection_model_calls=0, coordination=self.coordination)
        return summary
