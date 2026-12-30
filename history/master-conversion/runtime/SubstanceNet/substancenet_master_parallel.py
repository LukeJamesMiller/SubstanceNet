"""Persistent conversion workers with one resource-aware batch coordinator.

The configured worker ceiling is independent of CPU core count. The agent owns
the requested target; current memory, disk and unfinished staging determine how
many jobs can actually be admitted. Workers emit small receipts, never registry
or global progress writes. Process queues contain at most one assigned chunk.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import queue
import signal
import shutil
import sqlite3
import tempfile
import time


MIB = 1024**2
GIB = 1024**3
DEFAULT_WORKER_CEILING = 8
DEFAULT_MEMORY_RESERVE = 768 * MIB
DEFAULT_DISK_RESERVE = 2 * GIB
PRIVATE_OUTPUT_MOUNT = Path('private-staging/home-output')


def private_output_mount(work):
    """A dedicated bind mount keeps receipts and source-map paths inside work."""
    work = Path(work).resolve()
    path = work / PRIVATE_OUTPUT_MOUNT
    if not path.exists() and not path.is_symlink():
        return None
    if (path.resolve() != path or not path.is_dir() or not path.is_mount()
            or path.stat().st_dev == work.stat().st_dev):
        raise ValueError(f'Output volume is configured but not mounted on a separate filesystem: {path}')
    return path

_WORKER_EVENTS = None
_WORKER_STOP = None
_WORKER_CHUNK = None
_WORKER_ACTIVE = False


class WorkerInterrupted(BaseException):
    """An orderly stop leaves completed immutable outputs recoverable."""


def worker_stopping():
    return _WORKER_STOP is not None and _WORKER_STOP.is_set()


def emit_worker_event(event, **details):
    if _WORKER_EVENTS is not None:
        _WORKER_EVENTS.put({"event": event, "pid": os.getpid(), "chunk_id": _WORKER_CHUNK,
                            "monotonic": time.monotonic(), **details})


def _worker_stop(signum, frame):
    if _WORKER_STOP is not None:
        _WORKER_STOP.set()
    if _WORKER_ACTIVE:
        raise WorkerInterrupted()


def _worker_main(commands, events, stopping, initializer, worker, configuration, finalizer):
    global _WORKER_EVENTS, _WORKER_STOP, _WORKER_CHUNK, _WORKER_ACTIVE
    _WORKER_EVENTS, _WORKER_STOP = events, stopping
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                 "NUMEXPR_NUM_THREADS", "ARROW_NUM_THREADS"):
        os.environ[name] = "1"
    signal.signal(signal.SIGINT, _worker_stop)
    signal.signal(signal.SIGTERM, _worker_stop)
    initialized = False
    try:
        try:
            _WORKER_ACTIVE = True
            initializer(configuration)
        finally:
            _WORKER_ACTIVE = False
        initialized = True
        emit_worker_event("worker_ready")
        while not stopping.is_set():
            try:
                chunk = commands.get(timeout=0.25)
            except queue.Empty:
                continue
            if chunk is None:
                break
            _WORKER_CHUNK = chunk["chunk_id"]
            emit_worker_event("chunk_started", tasks=[job["task_id"] for job in chunk["jobs"]])
            state, message = "complete", None
            try:
                _WORKER_ACTIVE = True
                worker(chunk)
            except WorkerInterrupted:
                state = "interrupted"
            except BaseException as error:
                state = "failed"
                message = type(error).__name__ + ": " + str(error)
            finally:
                _WORKER_ACTIVE = False
                emit_worker_event("chunk_finished", state=state, message=message)
                _WORKER_CHUNK = None
    except BaseException as error:
        emit_worker_event("worker_failed", message=type(error).__name__ + ": " + str(error))
    finally:
        if initialized and finalizer is not None:
            try:
                finalizer()
            except BaseException:
                pass
        emit_worker_event("worker_exited")


@contextmanager
def coordinator_lock(work):
    """One family coordinator owns the shared work journal and progress file."""
    path = Path(work) / ".parallel-coordinator.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+", encoding="utf-8")
    try:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            handle.seek(0)
            owner = handle.read(1024).strip()
            raise RuntimeError("Another master batch coordinator owns this workspace: " + owner) from None
        handle.seek(0)
        handle.truncate()
        json.dump({"pid": os.getpid(), "started_unix": time.time()}, handle)
        handle.flush()
        yield
    finally:
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        handle.close()


def _positive_integer(value, name, maximum=None):
    if isinstance(value, bool):
        raise ValueError(name + " must be a positive integer")
    value = int(value)
    if value <= 0 or (maximum is not None and value > maximum):
        raise ValueError(name + " is outside the configured worker ceiling")
    return value


class ParallelControls:
    def __init__(self, work, workers=None, max_workers=None):
        configured = _positive_integer(os.environ.get("SUBSTANCENET_MASTER_MAX_WORKERS", DEFAULT_WORKER_CEILING), "configured max_workers")
        self.ceiling = _positive_integer(max_workers if max_workers is not None else configured, "max_workers", configured)
        self.requested = _positive_integer(workers if workers is not None else
            os.environ.get("SUBSTANCENET_MASTER_REQUESTED_WORKERS", self.ceiling), "workers", self.ceiling)
        self.path = Path(os.environ.get("SUBSTANCENET_MASTER_PARALLEL_CONTROLS", str(Path(work) / "parallel_controls.json")))
        self.initial_identity = self._identity()
        self.cli_override = workers is not None
        self.previous = None

    def _identity(self):
        try:
            info = self.path.stat()
            return info.st_ino, info.st_mtime_ns, info.st_size
        except FileNotFoundError:
            return None

    def read(self):
        identity = self._identity()
        data = {}
        if identity is not None:
            with self.path.open(encoding="utf-8") as stream:
                data = json.load(stream)
            if not isinstance(data, dict):
                raise ValueError("parallel_controls.json must be an object")
        maximum = _positive_integer(data.get("max_workers", self.ceiling), "max_workers", self.ceiling)
        requested = self.requested
        if not self.cli_override or identity != self.initial_identity:
            requested = _positive_integer(data.get("requested_workers", requested), "requested_workers", self.ceiling)
        requested = min(requested, maximum)
        action = data.get("action", "run")
        if action not in {"run", "pause", "stop"}:
            raise ValueError("parallel action must be run, pause, or stop")
        limits = {"requested_workers": requested, "configured_workers": maximum, "action": action}
        supervisor_pid = os.environ.get('SUBSTANCENET_MASTER_SUPERVISOR_PID')
        if supervisor_pid is not None:
            supervisor_start = os.environ.get('SUBSTANCENET_MASTER_SUPERVISOR_START')
            try:
                if not supervisor_pid.isdigit() or int(supervisor_pid) <= 1 or not supervisor_start:
                    raise ValueError('Missing exact supervisor process identity')
                fields = Path('/proc', supervisor_pid, 'stat').read_text().rsplit(')', 1)[1].split()
                alive = fields[0] not in {'Z', 'X'} and fields[19] == supervisor_start
            except (OSError, IndexError, ValueError):
                alive = False
            limits['supervisor_alive'] = alive
            if not alive:
                limits.update(action='stop', supervisor_stop_reason='Owning supervisor process ended or was replaced')
        for key, default in (("memory_reserve_bytes", DEFAULT_MEMORY_RESERVE),
                             ("disk_reserve_bytes", DEFAULT_DISK_RESERVE)):
            value = data.get(key, default)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(key + " must be a nonnegative integer")
            limits[key] = value
        self.previous = limits
        return limits


def process_tree_rss(pid):
    pending, visited, total = [pid], set(), 0
    while pending:
        current = pending.pop()
        if current in visited:
            continue
        visited.add(current)
        try:
            status = Path(f"/proc/{current}/status").read_text()
            total += next(int(line.split()[1]) * 1024 for line in status.splitlines() if line.startswith("VmRSS:"))
            children = Path(f"/proc/{current}/task/{current}/children").read_text().split()
            pending.extend(map(int, children))
        except (OSError, StopIteration, ValueError):
            continue
    return total


def _cgroup_root():
    try:
        record = next(line for line in Path("/proc/self/cgroup").read_text().splitlines() if line.startswith("0::"))
        relative = record.split(":", 2)[2].lstrip("/")
        candidate = Path("/sys/fs/cgroup") / relative
        if (candidate / "memory.current").exists():
            return candidate
    except (OSError, StopIteration):
        pass
    return Path("/sys/fs/cgroup")


def sample_resources(work, pids=()):
    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        name, value, *_ = line.split()
        memory[name.rstrip(":")] = int(value) * 1024
    available = memory["MemAvailable"]
    group = _cgroup_root()
    cgroup_limit = cgroup_current = None
    try:
        limit = (group / "memory.max").read_text().strip()
        cgroup_current = int((group / "memory.current").read_text().strip())
        if limit != "max":
            cgroup_limit = int(limit)
            available = min(available, max(0, cgroup_limit - cgroup_current))
    except (OSError, ValueError):
        pass
    effective_cpu = float(len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 1))
    quota = None
    try:
        maximum, period = (group / "cpu.max").read_text().split()
        quota = maximum + " " + period
        if maximum != "max":
            effective_cpu = min(effective_cpu, int(maximum) / int(period))
    except (OSError, ValueError):
        pass
    return {"available_bytes": available, "host_available_bytes": memory["MemAvailable"],
            "cgroup_memory_limit_bytes": cgroup_limit, "cgroup_memory_current_bytes": cgroup_current,
            "effective_cpu_cores": effective_cpu, "cgroup_cpu_max": quota,
            "disk_free_bytes": shutil.disk_usage(work).free,
            "worker_rss_bytes": {pid: process_tree_rss(pid) for pid in pids},
            "process_tree_rss_bytes": process_tree_rss(os.getpid())}


class DiskAdmission:
    """Reserve actual storage by device; a shared input/output disk is counted once.

    The work volume still holds the coordinator's journal and metadata even
    when both restored objects and Parquet are on the primary filesystem.
    """
    def __init__(self, work, output, cache, reserve, work_free, output_reserved, input_reserved):
        self.paths = {"work": Path(work), "output": Path(output or work), "cache": Path(cache or work)}
        self.devices = {name: path.stat().st_dev for name, path in self.paths.items()}
        self.free = {self.devices["work"]: work_free}
        for name, path in self.paths.items():
            device = self.devices[name]
            if device not in self.free:
                self.free[device] = shutil.disk_usage(path).free
        self.headroom = {device: free - reserve for device, free in self.free.items()}
        self.headroom[self.devices["output"]] -= output_reserved
        self.headroom[self.devices["cache"]] -= input_reserved

    def cost(self, output_bytes, input_bytes):
        result = {self.devices["output"]: output_bytes}
        device = self.devices["cache"]
        result[device] = result.get(device, 0) + input_bytes
        return result

    def fits(self, output_bytes, input_bytes):
        # Do not exhaust the journal filesystem even if neither payload is on it.
        return self.headroom[self.devices["work"]] >= 0 and all(
            cost <= self.headroom[device] for device, cost in self.cost(output_bytes, input_bytes).items())

    def admit(self, output_bytes, input_bytes):
        for device, cost in self.cost(output_bytes, input_bytes).items():
            self.headroom[device] -= cost

    def report(self):
        return {"output_disk_free_bytes": self.free[self.devices["output"]],
                "output_disk_path": str(self.paths["output"]),
                "cache_disk_free_bytes": self.free[self.devices["cache"]],
                "cache_disk_path": str(self.paths["cache"]),
                "work_disk_headroom_bytes": self.headroom[self.devices["work"]],
                "output_disk_headroom_bytes": self.headroom[self.devices["output"]],
                "alternate_cache_headroom_bytes": self.headroom[self.devices["cache"]]}


def run_process_pool(groups, *, work, initializer, worker, configuration, on_event,
                     on_progress, finalizer=None, workers=None, max_workers=None,
                     idle_callback=None, resource_sampler=None, output_disk_path=None, heartbeat_seconds=1.0,
                     stop_grace_seconds=10.0):
    """Run bounded coherent chunks in persistent processes; callbacks own writes.

    A group has chunk_id, jobs (each with task_id), memory_bytes and disk_bytes.
    The group iterator is consumed only into a bounded queue. A completed worker
    receives its next chunk without restarting Python or reopening its catalogs.
    """
    controls = ParallelControls(work, workers, max_workers)
    context = multiprocessing.get_context("spawn")
    events = context.Queue(maxsize=max(128, controls.ceiling * 64))
    stopping = context.Event()
    sample = resource_sampler or sample_resources
    cache_disk_path = os.environ.get("SUBSTANCENET_CACHE_OBJECTS")
    iterator, buffered, exhausted = iter(groups), [], False
    pool, next_slot, next_chunk = {}, 0, 0
    ready_inputs = set()
    stats = {"workers_spawned": 0, "peak_active_workers": 0, "submitted_groups": 0,
             "completed_groups": 0, "interrupted_groups": 0, "stopped": False,
             "resource_deferred": 0, "deferred_reason": None}
    stop_started = None
    last_heartbeat = 0.0
    old_signals = {}
    error_to_raise = None

    def request_stop(signum=None, frame=None):
        nonlocal stop_started
        if stop_started is None:
            stop_started = time.monotonic()
        stopping.set()
        stats["stopped"] = True

    for name in (signal.SIGTERM, signal.SIGINT):
        old_signals[name] = signal.signal(name, request_stop)

    def spawn_worker():
        nonlocal next_slot
        next_slot += 1
        commands = context.Queue(maxsize=1)
        process = context.Process(target=_worker_main,
            args=(commands, events, stopping, initializer, worker, configuration, finalizer),
            name=f"substancenet-master-{next_slot}")
        process.start()
        entry = {"slot": next_slot, "process": process, "commands": commands,
                 "chunk": None, "state": "starting", "task_id": None, "activity": "Starting worker", "done": set()}
        pool[process.pid] = entry
        stats["workers_spawned"] += 1
        return entry

    def dispatch_event(event):
        entry = pool.get(event.get("pid"))
        kind = event.get("event")
        if kind == 'input_ready':
            ready_inputs.update(value for value in (event.get('input_identity'), event.get('asset_id')) if value)
        if entry is not None:
            if kind == "worker_ready" and entry["chunk"] is None:
                entry.update(state="idle", activity="Waiting for admitted work")
            elif kind == "task_started":
                entry.update(state="running", task_id=event["task_id"], activity=event.get("activity", "Restore and convert"))
            elif kind == "activity":
                entry["activity"] = event.get("activity", event.get("operation", "Working"))
            elif kind == "task_result":
                entry["done"].add(event["task_id"])
            elif kind == "chunk_started":
                entry["state"] = "running"
            elif kind == "chunk_finished":
                chunk = entry["chunk"]
                if chunk is not None:
                    for job in chunk["jobs"]:
                        if job["task_id"] not in entry["done"]:
                            on_event({"event": "task_result", "pid": event["pid"], "chunk_id": chunk["chunk_id"],
                                      "task_id": job["task_id"], "state": "interrupted" if event["state"] == "interrupted" else "failed",
                                      "message": event.get("message") or "Worker ended before producing this table receipt"})
                    stats["completed_groups"] += int(event["state"] == "complete")
                    stats["interrupted_groups"] += int(event["state"] == "interrupted")
                entry.update(chunk=None, state="idle", task_id=None, activity="Waiting for admitted work", done=set())
            elif kind == "worker_failed":
                request_stop()
        on_event(event)

    def drain_events():
        deadline = time.monotonic() + 0.25
        for _ in range(256):
            try:
                dispatch_event(events.get_nowait())
            except queue.Empty:
                return
            if time.monotonic() >= deadline:
                return

    try:
        while True:
            drain_events()
            if stopping.is_set() and stop_started is None:
                request_stop()
            for pid, entry in list(pool.items()):
                if entry["process"].is_alive():
                    continue
                entry["process"].join()
                if entry["chunk"] is not None:
                    dispatch_event({"event": "chunk_finished", "pid": pid, "state": "interrupted" if stopping.is_set() else "failed",
                                    "message": f"Worker exited with code {entry['process'].exitcode}; completed ready receipts remain recoverable"})
                entry["commands"].close()
                entry["commands"].join_thread()
                del pool[pid]
            limits = controls.read()
            if limits["action"] == "stop":
                request_stop()
            while not exhausted and not stopping.is_set() and len(buffered) < controls.ceiling * 2:
                try:
                    chunk = next(iterator)
                except StopIteration:
                    exhausted = True
                    break
                if not chunk["jobs"]:
                    continue
                next_chunk += 1
                chunk = {"memory_bytes": 384 * MIB, "disk_bytes": 512 * MIB,
                         "chunk_id": f"chunk-{next_chunk:08d}", **chunk}
                buffered.append(chunk)

            # Preserve archive coherence while splitting a short queue across
            # available processes. Eight remaining members of one archive must
            # not become one serial eight-table job merely because of chunking.
            target_chunks = max(0, limits['requested_workers'] - sum(entry['chunk'] is not None for entry in pool.values()))
            while len(buffered) < target_chunks:
                splittable = [index for index, chunk in enumerate(buffered) if len(chunk['jobs']) > 1]
                if not splittable:
                    break
                index = max(splittable, key=lambda position: len(buffered[position]['jobs']))
                original = buffered.pop(index)
                middle = len(original['jobs']) // 2
                for jobs in (original['jobs'][:middle], original['jobs'][middle:]):
                    next_chunk += 1
                    buffered.insert(index, {**original, 'jobs': jobs, 'chunk_id': f'chunk-{next_chunk:08d}',
                        'disk_bytes': (original['disk_bytes'] * len(jobs) + len(original['jobs']) - 1) // len(original['jobs'])})

            measured = sample(work, list(pool))
            worker_memory = measured.get("worker_rss_bytes", {})
            active = [entry for entry in pool.values() if entry["chunk"] is not None]
            active_memory_reservation = sum(max(0, entry["chunk"]["memory_bytes"] - worker_memory.get(entry["process"].pid, 0)) for entry in active)
            shared_inputs = {entry["chunk"].get("input_identity"): entry["chunk"].get("input_bytes", 0)
                             for entry in active if entry["chunk"].get("input_identity") not in ready_inputs
                             and entry["chunk"].get("input_identity")}
            output_reserved = sum(entry["chunk"]["disk_bytes"] for entry in active)
            input_reserved = sum(shared_inputs.values())
            free_memory = max(0, measured["available_bytes"] - limits["memory_reserve_bytes"] - active_memory_reservation)
            disks = DiskAdmission(work, output_disk_path, cache_disk_path,
                limits["disk_reserve_bytes"], measured["disk_free_bytes"], output_reserved, input_reserved)
            requested = limits["requested_workers"]
            throttling = None
            if limits["action"] == "pause":
                throttling = "Agent/owner paused admission; active chunks are draining"
            elif stopping.is_set():
                throttling = "Stopping admission and draining recoverable worker results"
            elif len(active) > requested:
                throttling = "Lower worker target selected; existing chunks are draining"

            def extra_input(chunk):
                return (0 if chunk.get("input_identity") in shared_inputs or
                        chunk.get("input_identity") in ready_inputs else chunk.get("input_bytes", 0))

            def fits_disk(chunk):
                return disks.fits(chunk["disk_bytes"], extra_input(chunk))

            while buffered and len(active) < requested and limits["action"] == "run" and not stopping.is_set():
                idle = next((entry for entry in pool.values() if entry["chunk"] is None and entry["state"] != "retiring"), None)
                idle_rss = worker_memory.get(idle["process"].pid, 0) if idle is not None else 0
                chosen = next((index for index, chunk in enumerate(buffered)
                    if max(0, chunk["memory_bytes"] - idle_rss) <= free_memory and fits_disk(chunk)), None)
                if chosen is None:
                    smallest_memory = min(max(0, chunk["memory_bytes"] - idle_rss) for chunk in buffered)
                    smallest_disk = min(chunk["disk_bytes"] for chunk in buffered)
                    smallest_input = min(extra_input(chunk) for chunk in buffered)
                    headroom = disks.report()
                    throttling = (f"Resource admission: memory headroom {free_memory} bytes, next minimum {smallest_memory}; "
                                  f"output headroom {headroom['output_disk_headroom_bytes']} bytes, next minimum {smallest_disk}; "
                                  f"cache headroom {headroom['alternate_cache_headroom_bytes']} bytes, next minimum {smallest_input}; "
                                  f"journal filesystem headroom {headroom['work_disk_headroom_bytes']} bytes")
                    break
                chunk = buffered.pop(chosen)
                if idle is None:
                    idle = spawn_worker()
                idle.update(chunk=chunk, state="starting", task_id=chunk["jobs"][0]["task_id"],
                            activity="Admitted coherent table chunk", done=set())
                idle["commands"].put(chunk)
                active.append(idle)
                free_memory -= max(0, chunk["memory_bytes"] - idle_rss)
                disks.admit(chunk["disk_bytes"], extra_input(chunk))
                if chunk.get("input_identity") and chunk['input_identity'] not in ready_inputs:
                    shared_inputs[chunk["input_identity"]] = chunk.get("input_bytes", 0)
                stats["submitted_groups"] += 1
                on_event({"event": "chunk_admitted", "pid": idle["process"].pid, "chunk_id": chunk["chunk_id"],
                          "tasks": [job["task_id"] for job in chunk["jobs"]]})

            # A live lower target retires idle processes; active jobs finish their
            # current chunk. Worker count is never clamped to the CPU quota.
            idle_entries = [entry for entry in pool.values() if entry["chunk"] is None and entry["state"] != "retiring"]
            for entry in sorted(idle_entries, key=lambda item: item["slot"], reverse=True)[:max(0, len(pool) - requested)]:
                entry["state"] = "retiring"
                entry["commands"].put(None)

            # Nonadmission is pending resource work, not a failed reader attempt.
            if buffered and not active and limits["action"] == "run" and not stopping.is_set() and throttling:
                deferred = buffered.pop(0)
                stats["resource_deferred"] += len(deferred["jobs"])
                stats["deferred_reason"] = throttling

            minimum_memory = min((chunk["memory_bytes"] for chunk in buffered), default=384 * MIB)
            eligible_disks = sum(fits_disk(chunk) for chunk in buffered)
            additional = min(max(0, requested - len(active)), free_memory // max(1, minimum_memory), eligible_disks)
            admitted = min(requested, len(active) + additional)
            runnable = sum(len(chunk["jobs"]) for chunk in buffered)
            eligible = min(additional, len(buffered)) if limits["action"] == "run" and not stopping.is_set() else 0
            stats["peak_active_workers"] = max(stats["peak_active_workers"], len(active))
            report_resources = {**measured, **limits, **disks.report(), "admitted_workers": admitted,
                "active_workers": len(active), "runnable_tasks": runnable,
                "idle_eligible_workers": eligible, "parallel_capable": True,
                "queued_chunks": len(buffered), "input_queue_exhausted": exhausted,
                "memory_reserved_bytes": sum(max(0, entry['chunk']['memory_bytes'] - worker_memory.get(entry['process'].pid, 0)) for entry in active),
                "disk_reserved_bytes": sum(entry['chunk']['disk_bytes'] for entry in active) + sum(shared_inputs.values()),
                "throttling_reason": throttling, "resource_deferred": stats["resource_deferred"],
                "process_pool_workers": len(pool),
                "workers_spawned": stats["workers_spawned"], "peak_active_workers": stats["peak_active_workers"]}
            visible_workers = [{"pid": entry["process"].pid, "task_id": entry["task_id"],
                "source_row": (entry["chunk"].get("source_row", configuration.get("source_row"))
                               if entry["chunk"] else None),
                "family": entry["chunk"].get("family") if entry["chunk"] else None,
                "state": "running" if entry["chunk"] is not None else entry["state"],
                "activity": entry["activity"], "chunk_id": entry["chunk"]["chunk_id"] if entry["chunk"] else None,
                "chunk_tables": len(entry["chunk"]["jobs"]) if entry["chunk"] else 0,
                "rss_bytes": worker_memory.get(entry["process"].pid, 0)} for entry in pool.values()]
            now = time.monotonic()
            if now - last_heartbeat >= heartbeat_seconds:
                on_progress(report_resources, visible_workers)
                if idle_callback is not None:
                    idle_callback()
                last_heartbeat = now
            if stopping.is_set():
                if not active:
                    break
                if now - stop_started >= stop_grace_seconds:
                    for entry in active:
                        if entry["process"].is_alive():
                            entry["process"].terminate()
                    if now - stop_started >= stop_grace_seconds + 5:
                        for entry in active:
                            if entry["process"].is_alive():
                                entry["process"].kill()
            elif exhausted and not buffered and not active:
                break
            time.sleep(0.05)
    except BaseException as error:
        error_to_raise = error
        request_stop()
    finally:
        # Stop every persistent process before returning; a shell timeout must
        # never leave conversion workers running behind the supervisor.
        stopping.set()
        for entry in pool.values():
            if entry["chunk"] is None:
                try:
                    entry["commands"].put_nowait(None)
                except queue.Full:
                    pass
        deadline = time.monotonic() + max(1.0, min(stop_grace_seconds, 10.0))
        while any(entry["process"].is_alive() for entry in pool.values()) and time.monotonic() < deadline:
            try:
                drain_events()
            except BaseException as error:
                error_to_raise = error_to_raise or error
            time.sleep(0.05)
        for entry in pool.values():
            process = entry["process"]
            if process.is_alive():
                process.terminate()
            process.join(timeout=2)
            if process.is_alive():
                process.kill()
                process.join()
        try:
            drain_events()
        except BaseException as error:
            error_to_raise = error_to_raise or error
        for entry in pool.values():
            entry["commands"].close()
            entry["commands"].cancel_join_thread()
        events.close()
        events.cancel_join_thread()
        for name, previous in old_signals.items():
            signal.signal(name, previous)
    if error_to_raise is not None:
        raise error_to_raise
    return stats


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class BatchJournal:
    """Coordinator-owned resume state; import old JSONL receipts incrementally."""

    def __init__(self, work):
        self.work = Path(work)
        self.path = self.work / "parallel_batches.sqlite3"
        self.connection = sqlite3.connect(self.path, timeout=60)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript("""
            PRAGMA journal_mode=WAL;
            PRAGMA synchronous=NORMAL;
            CREATE TABLE IF NOT EXISTS jobs (
              family TEXT NOT NULL, task_id TEXT NOT NULL, state TEXT NOT NULL,
              payload TEXT NOT NULL, rows INTEGER NOT NULL DEFAULT 0,
              bytes INTEGER, disposition TEXT NOT NULL DEFAULT 'converted',
              updated_utc TEXT NOT NULL, PRIMARY KEY(family,task_id));
            CREATE INDEX IF NOT EXISTS jobs_state ON jobs(state,updated_utc);
            CREATE INDEX IF NOT EXISTS jobs_task_state ON jobs(task_id,state);
            CREATE TABLE IF NOT EXISTS imports (
              path TEXT PRIMARY KEY, device INTEGER, inode INTEGER, offset INTEGER);
        """)
        self._totals = None
        self._logs = {}

    def close(self):
        for handle in self._logs.values():
            handle.close()
        self.connection.close()

    def _preserve_incomplete_tail(self, path, offset, tail):
        """Persist exact private evidence before removing an incomplete suffix."""
        directory = self.work / '_journal_recovery'
        directory.mkdir(mode=0o700, exist_ok=True)
        checksum = hashlib.sha256(tail).hexdigest()
        evidence = directory / f'{path.name}.offset-{offset}.{checksum}.partial'
        if evidence.exists():
            if evidence.read_bytes() != tail:
                raise RuntimeError('Journal recovery evidence differs from its content identity')
        else:
            descriptor, temporary = tempfile.mkstemp(prefix='.tail-', dir=directory)
            try:
                with os.fdopen(descriptor, 'wb') as stream:
                    os.fchmod(stream.fileno(), 0o600)
                    stream.write(tail)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, evidence)
            finally:
                Path(temporary).unlink(missing_ok=True)
        # Persist both the evidence entry and its newly created parent before
        # the journal is truncated. Failure leaves the original suffix intact.
        for parent in (directory, self.work):
            descriptor = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)

    def _merge(self, family, event, *, importing=False):
        task = event["task_id"]
        previous = self.connection.execute("SELECT * FROM jobs WHERE family=? AND task_id=?", (family, task)).fetchone()
        old = json.loads(previous["payload"]) if previous else {}
        merged = {**old, **event}
        if importing and previous and previous['state'] == 'validated' and event.get('state') in {'planned', 'running'}:
            # The former serial launcher replayed validated tasks on each run.
            # A killed replay does not erase the preceding completed receipt.
            merged['state'] = 'validated'
        message = event.get("message") or ""
        hints = {**old.get("repair_hints", {}), **event.get("repair_hints", {})}
        if "'utf-8' codec can't decode byte 0xf1" in message:
            hints["latin1"] = True
        if "has 0 fields; expected" in message or merged.get("preserve_empty_records"):
            hints["preserve_empty_records"] = True
        merged["repair_hints"] = hints
        state = merged.get("state", "planned")
        # Older journals omitted size/disposition. Read each immutable TABLE
        # manifest once during migration, never hash its original or data files.
        if state == "validated" and merged.get("manifest") and merged.get("bytes_written") is None:
            root = (self.work / merged.get('output_root', family + "-batch")).resolve()
            if not root.is_relative_to(self.work.resolve()):
                raise ValueError('Batch receipt output root escapes its workspace')
            manifest = (root / merged["manifest"]).resolve()
            if not manifest.is_relative_to(root):
                raise ValueError("Batch receipt manifest escapes its family output")
            if manifest.is_file():
                metadata = json.loads(manifest.read_text(encoding="utf-8"))
                complete = True
                for item in metadata['data_files']:
                    target = ((root / item['relative_path']).resolve() if item.get('relative_path')
                              else Path(item['external_path']))
                    if item.get('relative_path') and not target.is_relative_to(root):
                        raise ValueError('Batch receipt data path escapes its family output')
                    try:
                        complete = complete and target.is_file() and target.stat().st_size == item['size']
                    except OSError:
                        complete = False
                merged["bytes_written"] = sum(item["size"] for item in metadata["data_files"])
                merged.setdefault("rows", metadata["row_count"])
                merged.setdefault("disposition", metadata["disposition"])
                merged.setdefault("implementation", metadata.get("implementation", {}))
                merged.setdefault("reader_format", metadata.get("descriptor", {}).get("reader", {}).get("format"))
                if not complete:
                    state = merged['state'] = 'held'
                    merged['message'] = 'Validated receipt has missing or truncated immutable data; restore/reconcile that output'
                    merged['hold_kind'] = 'output_reconciliation'
            else:
                state = merged["state"] = "held"
                merged["message"] = "Validated receipt references a missing immutable TABLE manifest; restore/reconcile that output"
                merged['hold_kind'] = 'output_reconciliation'
        merged["updated_utc"] = event.get("updated_utc", utc_now())
        rows = int(merged.get("rows") or 0)
        size = merged.get("bytes_written")
        disposition = merged.get("disposition", "converted")
        self.connection.execute("INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?)",
            (family, task, state, json.dumps(merged, ensure_ascii=False, separators=(",", ":")),
             rows, size, disposition, merged["updated_utc"]))
        if self._totals is not None:
            self._adjust_totals(previous, -1)
            self._adjust_totals(dict(state=state, rows=rows, bytes=size, disposition=disposition), 1)
        return merged

    def import_existing(self, callback=None):
        """One lightweight journal scan per changed file, not per source table."""
        for path in sorted(self.work.glob("*-jobs.jsonl")):
            info = path.stat()
            previous = self.connection.execute("SELECT * FROM imports WHERE path=?", (str(path),)).fetchone()
            offset = previous["offset"] if previous and (previous["device"], previous["inode"]) == (info.st_dev, info.st_ino) and previous["offset"] <= info.st_size else 0
            if offset == info.st_size:
                continue
            family = path.name.removesuffix("-jobs.jsonl")
            count = 0
            last_report = time.monotonic()
            with path.open("r+b") as stream:
                stream.seek(offset)
                with self.connection:
                    while True:
                        start = stream.tell()
                        line = stream.readline()
                        if not line:
                            break
                        if not line.endswith(b"\n"):
                            # The caller holds the exclusive coordinator lock.
                            # Complete JSON can survive a kill before its final
                            # newline; import that event normally. Preserve an
                            # incomplete suffix exactly before making append safe.
                            try:
                                final_event = json.loads(line)
                            except (json.JSONDecodeError, UnicodeDecodeError):
                                final_event = None
                            if isinstance(final_event, dict) and final_event.get('task_id'):
                                stream.write(b'\n')
                                stream.flush()
                                os.fsync(stream.fileno())
                            else:
                                self._preserve_incomplete_tail(path, start, line)
                                stream.seek(start)
                                stream.truncate()
                                stream.flush()
                                os.fsync(stream.fileno())
                                break
                        event = json.loads(line)
                        if not isinstance(event, dict) or not event.get("task_id"):
                            continue
                        self._merge(family, event, importing=True)
                        count += 1
                        if callback and (count % 1000 == 0 or time.monotonic() - last_report >= 1):
                            callback(family, count)
                            last_report = time.monotonic()
                    self.connection.execute("INSERT OR REPLACE INTO imports VALUES (?,?,?,?)", (str(path), info.st_dev, info.st_ino, stream.tell()))
            if callback:
                callback(family, count)
        # The exclusive coordinator lock guarantees these old running states
        # no longer belong to a live conversion coordinator. Ready receipts
        # are reconciled before these interrupted tasks are submitted again.
        with self.connection:
            for row in self.connection.execute("SELECT family,task_id,payload FROM jobs WHERE state IN ('planned','running','output_written')").fetchall():
                event = json.loads(row["payload"])
                event.update(state="interrupted", message="Previous coordinator stopped; completed ready output is recovered before retry")
                self._merge(row["family"], event, importing=True)
        self._load_totals()

    def _load_totals(self):
        self._totals = {"known_batch_tables": 0, "converted_tables": 0, "reused_parquet_tables": 0,
            "records_written": 0, "bytes_written": 0, "unknown_size_receipts": 0,
            "failed_tables": 0, "held_tables": 0, "pending_batch_tables": 0,
            "running_tables": 0, "output_written_tables": 0}
        for row in self.connection.execute("SELECT state,disposition,COUNT(*) AS amount,SUM(rows) AS rows,SUM(COALESCE(bytes,0)) AS bytes,SUM(bytes IS NULL) AS unknown FROM jobs GROUP BY state,disposition"):
            self._totals["known_batch_tables"] += row["amount"]
            if row["state"] == "validated":
                key = "reused_parquet_tables" if row["disposition"] == "reused_parquet" else "converted_tables"
                self._totals[key] += row["amount"]
                self._totals["records_written"] += row["rows"] or 0
                self._totals["bytes_written"] += row["bytes"] or 0
                self._totals["unknown_size_receipts"] += row["unknown"] or 0
            else:
                key = {"failed": "failed_tables", "held": "held_tables", "running": "running_tables", "output_written": "output_written_tables"}.get(row["state"], "pending_batch_tables")
                self._totals[key] += row["amount"]

    def _adjust_totals(self, row, sign):
        if row is None:
            return
        self._totals["known_batch_tables"] += sign
        if row["state"] == "validated":
            key = "reused_parquet_tables" if row["disposition"] == "reused_parquet" else "converted_tables"
            self._totals[key] += sign
            self._totals["records_written"] += sign * (row["rows"] or 0)
            self._totals["bytes_written"] += sign * (row["bytes"] or 0)
            self._totals["unknown_size_receipts"] += sign * int(row["bytes"] is None)
        else:
            key = {"failed": "failed_tables", "held": "held_tables", "running": "running_tables", "output_written": "output_written_tables"}.get(row["state"], "pending_batch_tables")
            self._totals[key] += sign

    def get(self, family, task_id):
        row = self.connection.execute("SELECT payload FROM jobs WHERE family=? AND task_id=?", (family, task_id)).fetchone()
        return json.loads(row[0]) if row else None

    def record(self, family, task_id, state, **details):
        event = {"task_id": task_id, "state": state, "updated_utc": utc_now(), **details}
        with self.connection:
            merged = self._merge(family, event)
        if state in {"validated", "failed", "held", "interrupted"}:
            path = self.work / (family + "-jobs.jsonl")
            handle = self._logs.get(family)
            if handle is None:
                handle = path.open("a", encoding="utf-8")
                self._logs[family] = handle
            handle.write(json.dumps(merged, ensure_ascii=False, separators=(",", ":")) + "\n")
            handle.flush()
            info = path.stat()
            with self.connection:
                self.connection.execute("INSERT OR REPLACE INTO imports VALUES (?,?,?,?)", (str(path), info.st_dev, info.st_ino, info.st_size))
        return merged

    def totals(self):
        if self._totals is None:
            self._load_totals()
        return dict(self._totals)

    def issues(self, limit=30):
        result = []
        for row in self.connection.execute("SELECT family,task_id,state,payload FROM jobs WHERE state IN ('failed','held') ORDER BY updated_utc DESC LIMIT ?", (limit,)):
            event = json.loads(row["payload"])
            result.append({"task_id": row["task_id"], "family": row["family"], "state": row["state"],
                           "message": event.get("message", ""), "hold_kind": event.get("hold_kind"),
                           "disposition": "resource_deferred" if event.get("hold_kind") == "resource" else "repair_pending" if row["state"] == "failed" else "held"})
        return result
