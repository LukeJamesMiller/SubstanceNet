"""Memory reservations and recovery for isolated, resumable census operations."""
from __future__ import annotations

import gc
import json
import os
from pathlib import Path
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
        self.history = {}
        self.pressure_target = None
        self.last_sample, self.sample = 0., {}
        self.completed_cpu_seconds = 0.
        if self.path.is_file():
            value = json.loads(self.path.read_text())
            if value.get("version") == 1:
                self.history = value.get("operations", {})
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
        unused_repair_reserve = 0 if self.repair_pid_paths else self.repair_reserve
        return max(0, int(available) - self.headroom - unused_repair_reserve - unconsumed)

    def desired(self, key):
        with self.lock:
            capacity = self._capacity()
            # Other applications may already occupy RAM. Base the first share
            # on measured usable capacity, adding back our own live workers so
            # later admissions do not shrink merely because earlier ones ran.
            usable = int(capacity.get("memory_available_bytes") or 0) + sum(
                value.get("resident_bytes", 0) for key, value in self.observations.items() if key not in self.repair_pid_paths)
            initial = max(512*MIB, (usable - self.headroom - self.repair_reserve) // max(1, self.workers))
            return max(initial, int(self.history.get(key, {}).get("next_allowance_bytes", 0)))

    def maximum(self):
        with self.lock:
            capacity = self._capacity()
            total = int(capacity.get("memory_total_bytes") or capacity.get("memory_available_bytes") or 0)
            return max(0, total - self.headroom - self.repair_reserve - process_memory(os.getpid(), False)["resident_bytes"])

    def reserve(self, key, desired=None):
        with self.lock:
            if key in self.reservations:
                return self.reservations[key]
            requested = int(desired or self.desired(key))
            remaining = self._remaining()
            if remaining < requested:
                return None
            self.reservations[key] = requested
            self.observations[key] = {"resident_bytes": 0, "peak_resident_bytes": 0, "cpu_seconds": 0}
            return requested

    def observe(self, key, observation):
        with self.lock:
            previous = self.observations.get(key, {})
            self.observations[key] = {**previous, **observation,
                "peak_resident_bytes": max(previous.get("peak_resident_bytes", 0), observation.get("peak_resident_bytes", 0), observation.get("resident_bytes", 0))}

    def pressure(self, key, observation):
        with self.lock:
            allowance = self.reservations.get(key, 0)
            resident = observation.get("resident_bytes", 0)
            if allowance and resident >= .92 * allowance:
                return "resident working set approached its assigned memory reservation"
            available = self._capacity().get("memory_available_bytes")
            if available is not None and available < self.headroom:
                if self.pressure_target not in self.reservations:
                    self.pressure_target = max((item for item in self.reservations if item not in self.repair_pid_paths),
                        key=lambda item:self.observations.get(item, {}).get("resident_bytes", 0), default=None)
                if self.pressure_target == key:
                    return "host memory fell below the operating reserve; checkpointing the largest source operation"
            elif self.pressure_target is None or self.pressure_target not in self.reservations:
                self.pressure_target = None
            return None

    def release(self, key, memory_failure=False):
        with self.lock:
            allowance = self.reservations.pop(key, 0)
            observed = self.observations.pop(key, {})
            peak = observed.get("peak_resident_bytes", 0)
            prior = self.history.get(key, {})
            failures = int(prior.get("memory_yields", 0)) + bool(memory_failure)
            next_allowance = max(int(allowance * 1.7), int(peak * 1.5)) if memory_failure else max(512*MIB, int(peak * 1.3))
            self.history[key] = {"peak_resident_bytes": max(peak, prior.get("peak_resident_bytes", 0)),
                                 "last_allowance_bytes": allowance, "next_allowance_bytes": next_allowance,
                                 "memory_yields": failures, "exit_code": observed.get("exit_code")}
            self.completed_cpu_seconds += observed.get("cpu_seconds", 0)
            if self.pressure_target == key:
                self.pressure_target = None
            stream_json(self.path, {"version": 1, "operations": self.history}, redact=True)
            return dict(self.history[key])

    def repair_allowance(self):
        with self.lock:
            capacity = self._capacity(force=True)
            unconsumed = sum(max(0, allowance - self.observations.get(key, {}).get("resident_bytes", 0))
                             for key, allowance in self.reservations.items())
            budget = max(0, int(capacity.get("memory_available_bytes") or 0) - self.headroom - unconsumed)
            if budget < 128*MIB:
                raise RuntimeError("Repair tool is waiting for memory capacity; native checkpoints and pending work are retained")
            key = "repair:" + uuid.uuid4().hex
            directory = self.path.parent / "repair-memory"
            directory.mkdir(parents=True, exist_ok=True)
            pid_path = directory / (key.split(":", 1)[1] + ".pid")
            self.reservations[key] = budget
            self.observations[key] = {"resident_bytes": 0, "peak_resident_bytes": 0, "cpu_seconds": 0}
            self.repair_pid_paths[key] = pid_path
            return {"address_space_bytes": budget, "resident_budget_bytes": budget,
                    "reservation_key": key, "pid_path": str(pid_path),
                    "policy": "available host RAM minus operating reserve and unconsumed source reservations"}

    def release_repair(self, allowance):
        """Return a tool's reservation even when launch or verification failed."""
        if not allowance or not allowance.get("reservation_key"):
            return
        key = allowance["reservation_key"]
        with self.lock:
            self._capacity(force=True)
            observation = self.observations.pop(key, {})
            self.completed_cpu_seconds += observation.get("cpu_seconds", 0)
            self.reservations.pop(key, None)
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
