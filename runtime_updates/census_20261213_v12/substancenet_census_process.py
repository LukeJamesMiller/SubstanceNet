"""Isolated census operations with bounded control messages and memory recovery.

Only small requests/progress messages cross the process boundary. Complete
evidence is committed to the source catalog before its process is released.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from datetime import datetime, timezone
import gc
import hashlib
import importlib
import json
import os
from pathlib import Path
import resource
import re
import selectors
import signal
import shutil
import subprocess
import sys
import time
import traceback
import uuid

PREFIX = b"CENSUS_WORKER_EVENT "
MIB = 1024 ** 2


class WorkerProcessFailure(RuntimeError):
    def __init__(self, message, details=None):
        super().__init__(message)
        self.details = details or {}


class WorkerMemoryPressure(WorkerProcessFailure):
    pass


def process_memory(pid, descendants=True, include_process_ids=False):
    """Read this operation's process tree, including short-lived format tools."""
    pending, seen = [int(pid)], set()
    resident, virtual, cpu = 0, 0, 0.
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        try:
            values = {}
            for line in Path(f"/proc/{current}/status").read_text().splitlines():
                if line.startswith(("VmRSS:", "VmSize:")):
                    key, amount, *_ = line.split()
                    values[key.rstrip(":")] = int(amount) * 1024
            resident += values.get("VmRSS", 0)
            virtual += values.get("VmSize", 0)
            fields = Path(f"/proc/{current}/stat").read_text().rsplit(")", 1)[1].split()
            cpu += sum(int(fields[index]) for index in (11, 12, 13, 14)) / os.sysconf("SC_CLK_TCK")
            if descendants:
                pending.extend(int(value) for value in Path(f"/proc/{current}/task/{current}/children").read_text().split())
        except (OSError, ValueError, IndexError):
            continue
    result = {"pid": int(pid), "resident_bytes": resident, "virtual_bytes": virtual,
              "cpu_seconds": round(cpu, 4), "processes": len(seen)}
    if include_process_ids:
        result["process_ids"] = sorted(seen)
    return result


def _grow_worker_memory_limit(pid, current_allowance, granted_allowance):
    """Raise only the soft address-space limit within the child's finite guard."""
    soft, hard = resource.prlimit(pid, resource.RLIMIT_AS)
    if soft == resource.RLIM_INFINITY or hard == resource.RLIM_INFINITY:
        raise RuntimeError("Worker memory guard was not initialized before a growth grant")
    raised = min(hard, soft + max(0, int(granted_allowance) - int(current_allowance)))
    if raised > soft:
        resource.prlimit(pid, resource.RLIMIT_AS, (raised, hard))
    return int(current_allowance) + raised - soft, raised, hard


def execute_worker(request, budget, emit, cancelled, observe=None, pressure=None, memory_allowance=None, event_callback=None):
    """Launch one disposable operation; return its small handoff descriptor."""
    from substancenet_census_storage import stream_json
    request = dict(request)
    request.setdefault("invocation_id", request.get("task", {}).get("invocation_id") or uuid.uuid4().hex)
    directory = Path(request["control_directory"])
    directory.mkdir(parents=True, exist_ok=True)
    request_path, result_path, cancel_path = directory / "request.json", directory / "result.json", directory / "cancel.json"
    result_path.unlink(missing_ok=True)
    cancel_path.unlink(missing_ok=True)
    request.update(result_path=str(result_path), cancel_path=str(cancel_path))
    stream_json(request_path, request, redact=True)
    environment = dict(os.environ)
    # Native libraries must not multiply the supervisor's explicit worker pool.
    for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        environment[name] = "1"
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    operation = subprocess.Popen([sys.executable, "-u", str(Path(__file__).resolve()), "--request", str(request_path)],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 env=environment, start_new_session=True, bufsize=0)
    os.set_blocking(operation.stdout.fileno(), False)
    selector = selectors.DefaultSelector()
    selector.register(operation.stdout, selectors.EVENT_READ)
    buffer, diagnostic_tail = b"", deque(maxlen=16)
    started_cancel, cancel_reason, peak, last_observed = None, None, 0, 0.
    final_observation = {"pid": operation.pid, "resident_bytes": 0, "cpu_seconds": 0}
    memory_limits = {}
    event_delivery_errors = deque(maxlen=16)
    stop_grace = float(request.get("stop_grace_seconds", 15))
    leader_exited = None

    def consume(line):
        if not line.startswith(PREFIX):
            if line:
                diagnostic_tail.append(line[-2048:].decode("utf-8", "replace"))
            return
        event = json.loads(line[len(PREFIX):])
        kind = event.get("event")
        if kind == "progress":
            if not cancelled():
                emit(event.get("message", ""), **event.get("details", {}))
        elif kind == "evidence":
            if event_callback is not None:
                detail = dict(event.get("detail") or {})
                detail.update({key: value for key, value in request.get("task", {}).items()
                               if key in {"work_id", "input_signature", "stage", "operation"}})
                detail.update(reader_revision=request["binding"]["revision"],
                              invocation_id=request.get("invocation_id"))
                try:
                    event_callback(detail)
                except Exception as error:
                    message = f"Evidence event delivery failed: {type(error).__name__}: {error}"
                    event_delivery_errors.append(message[-2048:])
                    emit(message, operation="supervision event delivery")
        elif kind == "memory_limit":
            memory_limits.update(event)
        elif kind == "budget":
            action, amount = event.get("action"), int(event.get("amount", 0))
            if action == "reserve":
                answer = budget.reserve(amount)
            elif action == "refund":
                answer = budget.refund(amount)
            elif action == "record":
                answer = budget.record(amount)
            elif action == "available":
                answer = budget.available()
            else:
                raise ValueError("Unknown worker budget operation")
            if event.get("reply"):
                try:
                    operation.stdin.write((json.dumps({"id": event["id"], "value": answer}) + "\n").encode())
                    operation.stdin.flush()
                except BrokenPipeError:
                    pass

    try:
        while True:
            ready_events = selector.select(timeout=.1)
            # The process can exit between any two poll() calls. Use one exit
            # snapshot throughout this iteration so a newly observed exit
            # always establishes its drain timestamp before it is measured.
            iteration_returncode = operation.poll()
            for key, _ in ready_events:
                try:
                    chunk = os.read(key.fd, 65536)
                except BlockingIOError:
                    chunk = b""
                if chunk:
                    buffer += chunk
                    while b"\n" in buffer:
                        line, buffer = buffer.split(b"\n", 1)
                        consume(line)
                    if len(buffer) > 128 * 1024:
                        diagnostic_tail.append("Oversized worker console message omitted; evidence remains in its catalog.")
                        buffer = buffer[-2048:]
                elif iteration_returncode is not None:
                    try:
                        selector.unregister(key.fileobj)
                    except KeyError:
                        pass
            now = time.monotonic()
            if now - last_observed >= .25:
                observed = process_memory(operation.pid)
                peak = max(peak, observed["resident_bytes"])
                if memory_limits:
                    own_virtual = (observed["virtual_bytes"] if observed["processes"] == 1 else
                                   process_memory(operation.pid, False)["virtual_bytes"])
                    observed.update(address_space_remaining_bytes=max(0, memory_limits["soft_bytes"] - own_virtual),
                                    memory_maximum_bytes=memory_limits["maximum_allowance_bytes"])
                observed.update(peak_resident_bytes=peak, memory_allowance_bytes=request.get("memory_allowance_bytes"),
                                elapsed_seconds=round(now - request.get("started_monotonic", now), 3),
                                invocation_id=request["invocation_id"], reader_revision=request["binding"]["revision"])
                if observe is not None:
                    observe(observed)
                last_observed = now
                if cancel_reason is None and pressure is not None:
                    cancel_reason = pressure(observed)
                if (cancel_reason is None and memory_limits and memory_allowance is not None
                        and iteration_returncode is None):
                    granted = int(memory_allowance() or 0)
                    current = int(request.get("memory_allowance_bytes") or 0)
                    if granted > current:
                        try:
                            actual, soft, hard = _grow_worker_memory_limit(operation.pid, current, granted)
                        except ProcessLookupError:
                            pass
                        except (OSError, ValueError, RuntimeError) as error:
                            cancel_reason = "worker memory grant could not be applied safely: " + str(error)
                        else:
                            request["memory_allowance_bytes"] = actual
                            memory_limits.update(soft_bytes=soft, hard_bytes=hard)
                            observed["memory_allowance_bytes"] = actual
                            if observe is not None:
                                observe(observed)
                if observed["resident_bytes"] or observed["cpu_seconds"]:
                    final_observation = observed
            if cancelled() and cancel_reason is None:
                cancel_reason = "stop_or_checked_correction"
            if cancel_reason is not None and started_cancel is None:
                stream_json(cancel_path, {"reason": cancel_reason})
                started_cancel = now
            if started_cancel is not None and iteration_returncode is None and now - started_cancel > stop_grace:
                # This process group belongs exclusively to this checkpointed
                # operation. In-flight SQLite transactions recover on resume.
                try:
                    os.killpg(operation.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if iteration_returncode is not None and leader_exited is None:
                leader_exited = now
                # A failed reader may leave a format helper holding stdout.
                # Its dedicated group remains ours after the leader exits.
                try:
                    os.killpg(operation.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if iteration_returncode is not None and (not selector.get_map() or
                                                     (leader_exited is not None and now - leader_exited >= 1)):
                if buffer:
                    consume(buffer)
                break
        operation.wait()
    finally:
        selector.close()
        try:
            os.killpg(operation.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        if operation.poll() is None:
            operation.wait()
        operation.stdout.close()
        operation.stdin.close()
        if observe is not None:
            observe({**final_observation, "finished": True, "peak_resident_bytes": peak,
                     "exit_code": operation.returncode})
    details = {**final_observation, "peak_resident_bytes": peak, "exit_code": operation.returncode,
               "memory_allowance_bytes": request.get("memory_allowance_bytes"), "cancel_reason": cancel_reason,
               "event_delivery_errors": list(event_delivery_errors)}
    result = None
    if result_path.is_file():
        # This is an intentionally small descriptor, never a source catalog.
        if result_path.stat().st_size > MIB:
            raise WorkerProcessFailure("Worker handoff descriptor exceeds its protocol bound", details)
        result = json.loads(result_path.read_text())
        usage = result.get("worker_usage", {})
        details["cpu_seconds"] = max(details.get("cpu_seconds", 0), usage.get("cpu_seconds", 0))
        details["peak_resident_bytes"] = max(details["peak_resident_bytes"], usage.get("peak_resident_bytes", 0))
        if observe is not None:
            observe({**details, "finished": True})
    if result and result.get("state") == "complete" and operation.returncode == 0:
        return {**result, "process": details}
    if cancel_reason and cancel_reason != "stop_or_checked_correction":
        raise WorkerMemoryPressure("Worker checkpointed for memory pressure: " + str(cancel_reason), details)
    if (result or {}).get("kind") == "memory" or operation.returncode == 75:
        raise WorkerMemoryPressure((result or {}).get("message", "Worker exhausted its assigned address-space allowance"), details)
    if cancelled() or (result or {}).get("state") == "interrupted":
        raise InterruptedError("The isolated census operation stopped; durable evidence remains available.")
    message = (result or {}).get("message") or f"Worker exited with code {operation.returncode}; " + "\n".join(diagnostic_tail)[-6000:]
    raise WorkerProcessFailure(message, {**details, "traceback": (result or {}).get("traceback", "")})


def _event(kind, **values):
    payload = json.dumps({"event": kind, **values}, ensure_ascii=True, separators=(",", ":"))
    sys.stdout.write(PREFIX.decode() + payload + "\n")
    sys.stdout.flush()


def _worker_usage():
    own = resource.getrusage(resource.RUSAGE_SELF)
    children = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"cpu_seconds": own.ru_utime + own.ru_stime + children.ru_utime + children.ru_stime,
            "peak_resident_bytes": int(own.ru_maxrss) * 1024}


def task_context():
    """Small immutable invocation identity, also available to imported helpers."""
    raw = os.environ.get("SUBSTANCENET_CENSUS_TASK_CONTEXT")
    return json.loads(raw) if raw else {}


class WorkerBudget:
    def __init__(self, limit):
        self.limit, self.sequence, self.exhausted = int(limit), 0, False

    def _call(self, action, amount=0, reply=False):
        self.sequence += 1
        _event("budget", action=action, amount=int(amount), reply=reply, id=self.sequence)
        if not reply:
            return None
        result = json.loads(sys.stdin.readline())
        if result.get("id") != self.sequence:
            raise RuntimeError("Worker budget response does not match its request")
        return result.get("value")

    def reserve(self, amount):
        if not self.limit:
            self._call("reserve", amount)
            return True
        admitted = bool(self._call("reserve", amount, True))
        self.exhausted |= not admitted
        return admitted

    def record(self, amount):
        self._call("record", amount)

    def refund(self, amount):
        self._call("refund", amount)

    def available(self):
        return self._call("available", reply=True) if self.limit else None


def _child(request):
    result_path = Path(request["result_path"])
    cancel_path = Path(request["cancel_path"])
    checked, cancellation = 0., False
    failure_event_emitted = False
    context = {key: value for key, value in request.get("task", {}).items()
               if key in {"work_id", "input_signature", "stage", "operation"}}
    context.update(reader_revision=request["binding"]["revision"], invocation_id=request.get("invocation_id"))
    context.update(binding_revision=request["binding"]["revision"], revision=request["binding"]["revision"])
    os.environ["SUBSTANCENET_CENSUS_TASK_CONTEXT"] = json.dumps(context, separators=(",", ":"))

    def cancelled():
        nonlocal checked, cancellation
        now = time.monotonic()
        if not cancellation and now - checked >= .1:
            cancellation = cancel_path.exists()
            checked = now
        return cancellation

    def emit(message, **details):
        nonlocal failure_event_emitted
        if cancelled():
            raise InterruptedError("Worker checkpoint requested")
        evidence = details.pop("event", None)
        if isinstance(evidence, dict):
            evidence = {"message": str(message)[:4000], **evidence, **context}
            failure_event_emitted |= evidence.get("kind") in {"failure", "measurement_group_failed", "catalog_failed"}
            _event("evidence", detail=evidence)
        # Workers report measurements, never full catalog records, over IPC.
        _event("progress", message=str(message)[:4000], details={key: value for key, value in details.items()
               if key in {"artifact", "operation", "done", "total", "unit", "edition", "stage", "probe_allowance",
                          "work_id", "group_id", "row", "records", "bytes", "receipt_path"}})

    emergency = bytearray(2 * MIB)
    try:
        if request.get("production_index_cache"):
            os.environ["SUBSTANCENET_CENSUS_PRODUCTION_INDEX"] = request["production_index_cache"]
        allowance = int(request.get("memory_allowance_bytes") or 0)
        if allowance:
            before = process_memory(os.getpid(), False)
            maximum = max(allowance, int(request.get("memory_maximum_bytes") or allowance))
            ceiling = before["virtual_bytes"] + max(32 * MIB, allowance - before["resident_bytes"])
            hard = before["virtual_bytes"] + max(32 * MIB, maximum - before["resident_bytes"])
            _, inherited_hard = resource.getrlimit(resource.RLIMIT_AS)
            if inherited_hard != resource.RLIM_INFINITY:
                ceiling = min(ceiling, inherited_hard)
                hard = min(hard, inherited_hard)
            resource.setrlimit(resource.RLIMIT_AS, (ceiling, hard))
            _event("memory_limit", soft_bytes=ceiling, hard_bytes=hard,
                   maximum_allowance_bytes=allowance + hard - ceiling)
        for runtime_path in reversed(request.get("runtime_import_paths", [])):
            sys.path.insert(0, runtime_path)
        binding = request["binding"]
        directory = Path(binding["directory"]).resolve()
        for filename, expected in binding["files"].items():
            path = directory / filename
            if path.is_symlink() or path.parent != directory or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError("Worker code does not match its selected immutable binding: " + filename)
        sys.path.insert(0, str(directory))
        module = importlib.import_module(binding["module"])
        from substancenet_census_storage import read_source_receipt, write_source_receipt, write_migrated_source_receipt, stream_json
        from substancenet_execution_census import native_evidence_complete
        operation = getattr(module, binding["function"])
        repository, snapshot = Path(request.get("repository", binding["directory"])), request.get("snapshot", "")
        if request["kind"] == "task":
            # A task loads only its own immutable inputs. The parent owns the
            # common queue and memory admission; no nested synthesis pool.
            result = operation(request.get("task_argument", request.get("task", {})), emit, cancelled)
            if not isinstance(result, dict):
                raise TypeError("A census task must return a compact result dictionary with its durable receipt reference")
            state = result.get("state", "complete")
            if state == "failed" and not failure_event_emitted:
                _event("evidence", detail={**context, "kind": "failure", "message": result.get("reason", "Census task failed"),
                    "evidence": [result["receipt_path"]] if result.get("receipt_path") else [], "task_result": result})
            elif state in {"complete", "completed", "complete_with_limitations", "cached", "reused"}:
                _event("evidence", detail={**context, "kind": "completed", "task_result": result})
            if request.get("task_result_path"):
                stream_json(Path(request["task_result_path"]), result, redact=True)
            stream_json(result_path, {"state": "complete", "task_result": result,
                                     "task_result_path": request.get("task_result_path"),
                                     "worker_usage": _worker_usage()}, redact=True)
        elif request["kind"] == "source":
            stage, source = request["stage"], request["source"]
            receipt_path = Path(request["receipt_path"])
            saved = read_source_receipt(receipt_path) if receipt_path.is_file() else {}
            prior = saved.get("record", {})
            incomplete_inventory = stage == "A" and any(
                item.get("kind") == "representation" and re.search(
                    r"Metadata exceeds|structural-node allowance|decoded read allowance", str(item.get("message", "")))
                for item in prior.get("issues", []))
            compatible = ((stage == "A" and not incomplete_inventory)
                          or (stage == "B" and native_evidence_complete(prior.get("evidence_completion", {}))))
            # Inventory disposition and receipt validity belong to the
            # installed runtime. A retained checked reader may predate those
            # rules while remaining valid for its exact native targets.
            specification = importlib.util.spec_from_file_location("substancenet_census_current_inventory",
                Path(__file__).with_name("substancenet_census_inventory.py"))
            metadata_rules = importlib.util.module_from_spec(specification)
            specification.loader.exec_module(metadata_rules)
            reader_specification = importlib.util.spec_from_file_location("substancenet_census_current_readers",
                Path(__file__).with_name("substancenet_census_readers.py"))
            current_readers = importlib.util.module_from_spec(reader_specification)
            reader_specification.loader.exec_module(current_readers)
            metadata_rules.native_readers = current_readers
            metadata_rules.ReadAllowanceExhausted = current_readers.ReadAllowanceExhausted
            metadata_rules.ReaderUnavailable = current_readers.ReaderUnavailable
            retained_profile_path, prior_inputs_current = None, False
            if stage == "B" and prior:
                # Preserve the exact prior envelope/catalog before replacement.
                # The catalog itself remains immutable and is not copied.
                retained_profile_path = receipt_path.with_name("profile.pre-metadata-v10.json")
                if not retained_profile_path.exists():
                    temporary = retained_profile_path.with_suffix(".json.tmp")
                    shutil.copy2(receipt_path, temporary)
                    temporary.replace(retained_profile_path)
                prior_inputs_current = (not metadata_rules.requires_disposition_refresh(prior)
                    and metadata_rules.receipt_inputs_current(prior, Path(request["production_root"]), source, emit, cancelled))
                legacy = prior.get("evidence_completion", {}).get("version") == "native-evidence-2"
                if not legacy:
                    retained_profile_path = receipt_path
                if legacy and saved.get("completed") and prior_inputs_current:
                    migrated = metadata_rules.migrate_profile_evidence(prior, emit)
                    if native_evidence_complete(migrated.get("evidence_completion", {})):
                        envelope = {key: value for key, value in saved.items() if key != "record"}
                        envelope.update(signature=request["signature"], runtime_version=request["runtime_version"],
                            updated_utc=datetime.now(timezone.utc).isoformat(),
                            reader_revision=binding["revision"], migrated_from_runtime=saved.get("runtime_version"),
                            retained_prior_receipt=str(retained_profile_path), completed=True,
                            migration="Validated completed evidence reused; no payload scan or catalog rewrite")
                        overlay = write_migrated_source_receipt(receipt_path, envelope, prior, migrated)
                        overlay.close()
                        saved = read_source_receipt(receipt_path)
                        prior = saved["record"]
                        compatible = True
                        emit("Reusing validated completed v9 evidence without rescanning payloads or rewriting its catalog", operation="checkpoint migration")
            if compatible and saved.get("completed"):
                compatible = (prior_inputs_current if stage == "B" and retained_profile_path is not None else
                    (not metadata_rules.requires_disposition_refresh(prior)
                     and metadata_rules.receipt_inputs_current(prior, Path(request["production_root"]), source, emit, cancelled)))
            if saved.get("signature") == request["signature"] and saved.get("completed") and compatible:
                emit("Reusing completed inventory/native evidence receipt", operation="checkpoint reuse")
                reused = True
            else:
                close = getattr(prior, "close", None)
                if close is not None:
                    close()
                del prior, saved
                options = dict(request.get("options", {}))
                if retained_profile_path is not None:
                    options["retained_profile_path"] = str(retained_profile_path)
                    options["retained_profile_inputs_current"] = prior_inputs_current
                options["probe_budget"] = WorkerBudget(request.get("profile_limit_bytes", 0))
                workspace = Path(request["workspace"])
                if stage == "A":
                    record = operation(repository, snapshot, source, Path(request["production_root"]), workspace, emit, cancelled)
                else:
                    inventory = read_source_receipt(Path(request["inventory_receipt_path"]))
                    if not inventory.get("completed"):
                        raise RuntimeError("Native profiling requires its completed inventory receipt")
                    if (metadata_rules.requires_disposition_refresh(inventory["record"])
                            or not metadata_rules.receipt_inputs_current(inventory["record"], Path(request["production_root"]), source, emit, cancelled)):
                        emit("Retained input locations changed; refreshing only this source inventory before profiling", operation="inventory refresh")
                        refreshed = metadata_rules.inventory_source(repository, snapshot, source, Path(request["production_root"]), workspace, emit, cancelled)
                        complete_inventory = not any(issue.get("kind") == "execution" and issue.get("severity", "error") in {"error", "fatal"}
                                                     for issue in refreshed.get("issues", []))
                        handle = write_source_receipt(Path(request["inventory_receipt_path"]),
                            {"signature": request.get("inventory_signature"), "completed": complete_inventory,
                             "updated_utc": datetime.now(timezone.utc).isoformat(), "runtime_version": request["runtime_version"]}, refreshed)
                        handle.close()
                        inventory["record"].close() if hasattr(inventory["record"], "close") else None
                        inventory = read_source_receipt(Path(request["inventory_receipt_path"]))
                        if not complete_inventory:
                            raise RuntimeError("Changed source inventory remains incomplete; its exact issues are retained.")
                    record = operation(repository, snapshot, inventory["record"], workspace, options, emit, cancelled)
                execution_failure = any(issue.get("kind") == "execution" and issue.get("severity", "error") in {"error", "fatal"}
                                        for issue in record.get("issues", []))
                complete = not execution_failure and (stage == "A" or native_evidence_complete(record.get("evidence_completion", {})))
                receipt_record = write_source_receipt(receipt_path,
                    {"signature": request["signature"], "completed": complete,
                     "updated_utc": datetime.now(timezone.utc).isoformat(),
                     "reader_revision": binding["revision"], "runtime_version": request["runtime_version"]}, record)
                receipt_record.close()
                close = getattr(record, "close", None)
                if close is not None:
                    close()
                del record
                gc.collect()
                emit("Durable source catalog written; releasing this worker process", operation="catalog committed")
                reused = False
            stream_json(result_path, {"state": "complete", "receipt_path": str(receipt_path), "reused": reused,
                                     "worker_usage": _worker_usage()}, redact=True)
        else:
            source_envelopes = [read_source_receipt(path) for path in request["source_receipts"]]
            records = [value["record"] for value in source_envelopes]
            result = operation(repository, snapshot, records, Path(request["output_directory"]),
                               request["run_context"], emit, cancelled)
            receipt_path = Path(request["analysis_receipt_path"])
            handle = write_source_receipt(receipt_path, {"operation": binding["function"], "completed": True}, result)
            handle.close()
            for record in records:
                close = getattr(record, "close", None)
                if close is not None:
                    close()
            stream_json(result_path, {"state": "complete", "receipt_path": str(receipt_path),
                                     "worker_usage": _worker_usage()}, redact=True)
        return 0
    except BaseException as error:
        del emergency
        gc.collect()
        memory = isinstance(error, MemoryError)
        interrupted = isinstance(error, (InterruptedError, KeyboardInterrupt))
        response = {"state": "interrupted" if interrupted else "failed", "kind": "memory" if memory else "execution",
                    "message": "Worker reached its assigned address-space allowance; retained checkpoints remain available" if memory else f"{type(error).__name__}: {error}",
                    "traceback": "" if memory else "".join(traceback.format_exception(type(error), error, error.__traceback__))[-12000:],
                    "worker_usage": _worker_usage()}
        # Use a tiny independent emergency writer even when reader/storage import failed.
        temporary = result_path.with_suffix(".error-tmp")
        temporary.write_text(json.dumps(response))
        os.replace(temporary, result_path)
        return 75 if memory else 130 if interrupted else 1


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--request":
        raise SystemExit("Use --request with a supervisor-owned operation request.")
    raise SystemExit(_child(json.loads(Path(sys.argv[2]).read_text())))
