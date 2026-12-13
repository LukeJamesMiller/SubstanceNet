"""Memory reservations and recovery for isolated, resumable census operations."""
from __future__ import annotations

import gc
import json
import os
from pathlib import Path
import re
import resource
import signal
import threading
import time
import uuid

from substancenet_census_process import process_memory
from substancenet_census_storage import stream_json

MIB = 1024 ** 2


def release_memory():
    """Release unreachable state; optionally return freed glibc arenas to Linux."""
    gc.collect()
    try:
        import ctypes
        trim = getattr(ctypes.CDLL(None), "malloc_trim", None)
        if trim is not None:
            trim(0)
    except (OSError, AttributeError):
        pass


class CensusMemoryCoordinator:
    def __init__(self, probe, path, workers, headroom_bytes=768*MIB, repair_reserve_bytes=512*MIB):
        self.probe, self.path = probe, Path(path)
        self.workers, self.headroom, self.repair_reserve = int(workers), int(headroom_bytes), int(repair_reserve_bytes)
        self.lock = threading.RLock()
        self.reservations, self.observations = {}, {}
        self.repair_pid_paths = {}
        self.repair_watchers = {}
        self.maintenance_reservations = set()
        self.history, self.legacy_history = {}, {}
        self.pressure_target = None
        self.last_sample, self.sample = 0., {}
        self.completed_cpu_seconds = 0.
        if self.path.is_file():
            value = json.loads(self.path.read_text())
            if value.get("version") == 1:
                self.legacy_history = value.get("legacy_operations", {})
                for key, record in value.get("operations", {}).items():
                    # Reader corrections do not make an observed source working
                    # set disappear. Retain the original revision records as
                    # audit evidence and carry their learning to the source.
                    stable = re.sub(r"^([AB]:row-\d+):[0-9a-f]{64}$", r"\1", key)
                    if stable != key:
                        self.legacy_history[key] = record
                    previous = self.history.get(stable)
                    if previous is None:
                        self.history[stable] = dict(record)
                    else:
                        merged = {**previous, **record}
                        for field in ("peak_resident_bytes", "last_allowance_bytes", "next_allowance_bytes"):
                            merged[field] = max(int(previous.get(field, 0)), int(record.get(field, 0)))
                        merged["memory_yields"] = int(previous.get("memory_yields", 0)) + int(record.get("memory_yields", 0))
                        merged["consecutive_memory_yields"] = max(int(previous.get("consecutive_memory_yields", previous.get("memory_yields", 0))),
                                                                  int(record.get("consecutive_memory_yields", record.get("memory_yields", 0))))
                        self.history[stable] = merged
        self._capacity(force=True)

    def _capacity(self, force=False):
        now = time.monotonic()
        if force or now - self.last_sample >= .25:
            for key, path in tuple(self.repair_pid_paths.items()):
                try:
                    observation = process_memory(int(path.read_text().strip()))
                except (OSError, ValueError):
                    continue
                if observation["resident_bytes"] or observation["cpu_seconds"]:
                    self.observe(key, observation)
            self.sample = self.probe()
            self.last_sample = now
        return self.sample

    def _remaining(self):
        capacity = self._capacity()
        available = capacity.get("memory_available_bytes")
        if available is None:
            return 0
        unconsumed = sum(max(0, allowance - self.observations.get(key, {}).get("resident_bytes", 0))
                         for key, allowance in self.reservations.items())
        unused_repair_reserve = self._unused_repair_reserve()
        return max(0, int(available) - self.headroom - unused_repair_reserve - unconsumed)

    def _unused_repair_reserve(self):
        # The provisional writer may use the existing auxiliary reserve. It
        # must not wait behind a singleton's otherwise unused source grant.
        return 0 if self.repair_pid_paths else max(0, self.repair_reserve -
            sum(self.reservations.get(key, 0) for key in self.maintenance_reservations))

    def desired(self, key, concurrency=None):
        with self.lock:
            capacity = self._capacity()
            # Other applications may already occupy RAM. Base the first share
            # on measured usable capacity, adding back our own live workers so
            # later admissions do not shrink merely because earlier ones ran.
            usable = int(capacity.get("memory_available_bytes") or 0) + sum(
                value.get("resident_bytes", 0) for key, value in self.observations.items() if key not in self.repair_pid_paths)
            participants = self.workers if concurrency is None else min(self.workers, max(1, int(concurrency)))
            initial = max(512*MIB, (usable - self.headroom - self.repair_reserve) // max(1, participants))
            # An older attempt may have requested more than this host can
            # supply. A checked streaming correction must still be launchable
            # with the largest safe allowance, without deleting that history.
            return min(self.maximum(), max(initial, int(self.history.get(key, {}).get("next_allowance_bytes", 0))))

    def maximum(self):
        with self.lock:
            capacity = self._capacity()
            total = int(capacity.get("memory_total_bytes") or capacity.get("memory_available_bytes") or 0)
            return max(0, total - self.headroom - self.repair_reserve - process_memory(os.getpid(), False)["resident_bytes"])

    def desired_task(self, work_id, requested=None):
        """A stable work identity learns its own need instead of reserving the host."""
        with self.lock:
            if requested is not None and (type(requested) is not int or requested <= 0):
                raise ValueError("Task memory request must be a positive byte count")
            initial = 512*MIB if requested is None else requested
            learned = int(self.history.get(str(work_id), {}).get("next_allowance_bytes", 0))
            return min(self.maximum(), max(initial, learned))

    def reserve_task(self, work_id, requested=None):
        """Admit a task under the same host/peer accounting and growable guard."""
        if not isinstance(work_id, str) or not work_id:
            raise ValueError("Task memory admission requires a stable work_id")
        return self.reserve(work_id, self.desired_task(work_id, requested))

    def reserve(self, key, desired=None, maintenance=False):
        with self.lock:
            if key in self.reservations:
                return self.reservations[key]
            requested = int(self.desired(key) if desired is None else desired)
            remaining = self._remaining()
            if maintenance:
                remaining += self._unused_repair_reserve()
                if remaining < int(self.history.get(key, {}).get("next_allowance_bytes", 0)):
                    return None
                requested = min(requested, remaining)
            if requested <= 0 or remaining < requested:
                return None
            self.reservations[key] = requested
            if maintenance:
                self.maintenance_reservations.add(key)
            self.observations[key] = {"resident_bytes": 0, "peak_resident_bytes": 0, "cpu_seconds": 0}
            return requested

    def allowance(self, key):
        with self.lock:
            return self.reservations.get(key, 0)

    def observe(self, key, observation):
        with self.lock:
            previous = self.observations.get(key, {})
            self.observations[key] = {**previous, **observation,
                "peak_resident_bytes": max(previous.get("peak_resident_bytes", 0), observation.get("peak_resident_bytes", 0), observation.get("resident_bytes", 0))}

    def pressure(self, key, observation):
        with self.lock:
            allowance = self.reservations.get(key, 0)
            resident = observation.get("resident_bytes", 0)
            available = self._capacity().get("memory_available_bytes")
            if available is not None and available < self.headroom:
                if self.pressure_target not in self.reservations:
                    self.pressure_target = max(self.reservations,
                        key=lambda item:self.observations.get(item, {}).get("resident_bytes", 0), default=None)
                if self.pressure_target == key:
                    return "host memory fell below the operating reserve; checkpointing the largest census operation"
            elif self.pressure_target is None or self.pressure_target not in self.reservations:
                self.pressure_target = None
            address_remaining = observation.get("address_space_remaining_bytes")
            approaching = allowance and (resident >= .75 * allowance or
                address_remaining is not None and address_remaining < max(32*MIB, .15 * allowance))
            if approaching:
                # Initial shares admit parallel work; they are not permanent
                # per-worker ceilings. Borrow only RAM that is neither needed
                # for host headroom nor promised to another live operation.
                maximum = min(self.maximum(), int(observation.get("memory_maximum_bytes") or self.maximum()))
                target = min(maximum, max(int(allowance * 1.5), resident + 256*MIB))
                extra = min(max(0, target - allowance), self._remaining())
                if extra:
                    allowance += extra
                    self.reservations[key] = allowance
                    self.observations.setdefault(key, {})["memory_grants"] = self.observations.get(key, {}).get("memory_grants", 0) + 1
            if allowance and resident >= .92 * allowance:
                return "resident working set approached the available reservation and no safe unreserved RAM could be granted"
            return None

    def release(self, key, memory_failure=False, completed=False, history_key=None):
        with self.lock:
            history_key = history_key or key
            allowance = self.reservations.pop(key, 0)
            self.maintenance_reservations.discard(key)
            observed = self.observations.pop(key, {})
            peak = observed.get("peak_resident_bytes", 0)
            prior = self.history.get(history_key, {})
            failures = int(prior.get("memory_yields", 0)) + bool(memory_failure)
            next_allowance = max(int(allowance * 1.7), int(peak * 1.5)) if memory_failure else max(512*MIB, int(peak * 1.3))
            if not completed:
                next_allowance = max(next_allowance, int(prior.get("next_allowance_bytes", 0)))
            consecutive = (0 if completed else int(prior.get("consecutive_memory_yields", prior.get("memory_yields", 0)))) + bool(memory_failure)
            self.history[history_key] = {"peak_resident_bytes": max(peak, prior.get("peak_resident_bytes", 0)),
                                 "last_allowance_bytes": allowance, "next_allowance_bytes": next_allowance,
                                 "memory_yields": failures, "consecutive_memory_yields": consecutive,
                                 "exit_code": observed.get("exit_code")}
            self.completed_cpu_seconds += observed.get("cpu_seconds", 0)
            if self.pressure_target == key:
                self.pressure_target = None
            stream_json(self.path, {"version": 1, "operations": self.history,
                                    "legacy_operations": self.legacy_history}, redact=True)
            return dict(self.history[history_key])

    def repair_allowance(self):
        with self.lock:
            capacity = self._capacity(force=True)
            unconsumed = sum(max(0, allowance - self.observations.get(key, {}).get("resident_bytes", 0))
                             for key, allowance in self.reservations.items())
            available = max(0, int(capacity.get("memory_available_bytes") or 0) - self.headroom - unconsumed)
            desired = max(512*MIB, int(self.history.get("repair:shell", {}).get("next_allowance_bytes", 0)))
            budget = min(available, desired)
            if budget < 128*MIB:
                raise RuntimeError("Repair tool is waiting for memory capacity; native checkpoints and pending work are retained")
            key = "repair:" + uuid.uuid4().hex
            directory = self.path.parent / "repair-memory"
            directory.mkdir(parents=True, exist_ok=True)
            pid_path = directory / (key.split(":", 1)[1] + ".pid")
            self.reservations[key] = budget
            self.observations[key] = {"resident_bytes": 0, "peak_resident_bytes": 0, "cpu_seconds": 0}
            self.repair_pid_paths[key] = pid_path
            allowance = {"address_space_bytes": budget, "resident_budget_bytes": budget,
                    "maximum_address_space_bytes": self.maximum(),
                    "reservation_key": key, "pid_path": str(pid_path),
                    "policy": "learned initial repair working set; guarded growth uses only unreserved host RAM"}
            stop = threading.Event()
            watcher = threading.Thread(target=self._watch_repair, args=(key, allowance, stop),
                                       name="census-repair-memory", daemon=True)
            self.repair_watchers[key] = (stop, watcher)
            watcher.start()
            return allowance

    def _watch_repair(self, key, allowance, stop):
        while not stop.wait(.1):
            with self.lock:
                path = self.repair_pid_paths.get(key)
                if path is None:
                    return
                try:
                    pid = int(path.read_text().strip())
                    observation = process_memory(pid, include_process_ids=True)
                    limits = {}
                    for child in observation.pop("process_ids"):
                        try:
                            soft, hard = resource.prlimit(child, resource.RLIMIT_AS)
                            if soft != resource.RLIM_INFINITY and hard != resource.RLIM_INFINITY:
                                virtual = process_memory(child, False)["virtual_bytes"]
                                limits[child] = (soft, hard, soft - virtual)
                        except (ProcessLookupError, PermissionError, OSError):
                            continue
                    if not limits:
                        continue
                except (OSError, ValueError):
                    continue
                observation["address_space_remaining_bytes"] = min(value[2] for value in limits.values())
                observation["memory_maximum_bytes"] = allowance["maximum_address_space_bytes"]
                self.observe(key, observation)
                reason = self.pressure(key, observation)
                granted = self.reservations.get(key, 0)
                for child, (soft, hard, _) in limits.items():
                    target = min(hard, max(soft, hard - max(0, allowance["maximum_address_space_bytes"] - granted)))
                    try:
                        if target > soft:
                            resource.prlimit(child, resource.RLIMIT_AS, (target, hard))
                        if reason:
                            allowance.update(memory_failure=True, memory_pressure=reason)
                            os.kill(child, signal.SIGKILL)
                    except (ProcessLookupError, PermissionError, OSError):
                        continue
                allowance["resident_budget_bytes"] = granted

    def release_repair(self, allowance):
        """Return a tool's reservation even when launch or verification failed."""
        if not allowance or not allowance.get("reservation_key"):
            return
        key = allowance["reservation_key"]
        with self.lock:
            watcher = self.repair_watchers.pop(key, None)
        if watcher is not None:
            watcher[0].set()
            watcher[1].join()
        with self.lock:
            self._capacity(force=True)
            self.release(key, memory_failure=bool(allowance.get("memory_failure")),
                         completed=bool(allowance.get("completed")), history_key="repair:shell")
            path = self.repair_pid_paths.pop(key, None)
            if path is not None:
                path.unlink(missing_ok=True)

    def snapshot(self):
        with self.lock:
            capacity = self._capacity()
            return {"mode": "isolated processes with disk-backed evidence", "headroom_bytes": self.headroom,
                    "repair_reserve_bytes": self.repair_reserve, "available_bytes": capacity.get("memory_available_bytes"),
                    "unreserved_bytes": self._remaining(), "reserved_bytes": sum(self.reservations.values()),
                    "active_reservations": len(self.reservations),
                    "workers_resident_bytes": sum(item.get("resident_bytes", 0) for item in self.observations.values()),
                    "workers_cpu_seconds": self.completed_cpu_seconds + sum(item.get("cpu_seconds", 0) for item in self.observations.values()),
                    "memory_yields": sum(item.get("memory_yields", 0) for item in self.history.values()),
                    "operations": {key: {"allowance_bytes": allowance, **self.observations.get(key, {})}
                                   for key, allowance in self.reservations.items()}}
