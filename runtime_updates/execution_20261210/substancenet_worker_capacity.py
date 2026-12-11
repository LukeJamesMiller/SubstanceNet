"""Cheap local capacity measurements and deterministic worker admission.

No directory inventory or source payload is read. Memory estimates are launch
budgets, not measured peak RSS or a guarantee against OOM. MemAvailable already
accounts for running processes: their observed RSS is credited against each
task's estimate, and only its expected unallocated growth is reserved again.
Active disk reservations remain conservative estimates of
possible additional growth, matching the existing workflow scheduler.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
import shutil


GIB = 1024 ** 3
MIB = 1024 ** 2
PROC_ROOT = Path("/proc")
CGROUP_ROOT = Path("/sys/fs/cgroup")
REPOSITORY_RESERVE_BYTES = 1_000_000_000
DEFAULT_TASK_MEMORY_BYTES = 512 * MIB
MAX_MEMORY_PROCESS_TREE = 64


def _read_text(path):
    try:
        return Path(path).read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return None


def _positive_integer(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def _cgroup_directories(proc_root, cgroup_root):
    """Return only the current cgroup and ancestors within the mounted root."""
    directories = [cgroup_root]
    text = _read_text(proc_root / "self/cgroup")
    if text:
        for line in text.splitlines():
            pieces = line.split(":", 2)
            if len(pieces) != 3 or pieces[1]:
                continue
            relative = Path(pieces[2].lstrip("/"))
            if ".." in relative.parts:
                continue
            current = cgroup_root / relative
            while current != cgroup_root:
                directories.append(current)
                current = current.parent
    return list(dict.fromkeys(directories))


def _cgroup_limits(proc_root, cgroup_root):
    cpu_limits, memory_limits, memory_available = [], [], []
    for directory in _cgroup_directories(proc_root, cgroup_root):
        cpu_text = _read_text(directory / "cpu.max")
        if cpu_text:
            pieces = cpu_text.split()
            if len(pieces) == 2 and pieces[0] != "max":
                quota, period = map(_positive_integer, pieces)
                if quota and period:
                    cpu_limits.append(quota / period)
        maximum = _positive_integer(_read_text(directory / "memory.max"))
        current = _positive_integer(_read_text(directory / "memory.current"))
        if maximum is not None:
            memory_limits.append(maximum)
            if current is not None:
                memory_available.append(max(0, maximum - current))
    # Older Droplets may expose the v1 controllers at their conventional mounts.
    # Ignore the kernel's huge sentinel value for an unlimited v1 memory limit.
    for name in ("cpu", "cpu,cpuacct"):
        quota = _positive_integer(_read_text(cgroup_root / name / "cpu.cfs_quota_us"))
        period = _positive_integer(_read_text(cgroup_root / name / "cpu.cfs_period_us"))
        if quota and period:
            cpu_limits.append(quota / period)
    maximum = _positive_integer(_read_text(cgroup_root / "memory/memory.limit_in_bytes"))
    current = _positive_integer(_read_text(cgroup_root / "memory/memory.usage_in_bytes"))
    if maximum is not None and maximum < 1 << 60:
        memory_limits.append(maximum)
        if current is not None:
            memory_available.append(max(0, maximum - current))
    return {
        "cpu": min(cpu_limits) if cpu_limits else None,
        "memory_total": min(memory_limits) if memory_limits else None,
        "memory_available": min(memory_available) if memory_available else None,
    }


def _memory_info(proc_root):
    text = _read_text(proc_root / "meminfo")
    fields = {}
    if text:
        for line in text.splitlines():
            key, separator, value = line.partition(":")
            pieces = value.split()
            if separator and pieces and (number := _positive_integer(pieces[0])) is not None:
                fields[key] = number * (1024 if len(pieces) > 1 and pieces[1] == "kB" else 1)
    available = fields.get("MemAvailable")
    if available is None and "MemFree" in fields:
        available = max(0, fields["MemFree"] + fields.get("Buffers", 0) + fields.get("Cached", 0)
                        + fields.get("SReclaimable", 0) - fields.get("Shmem", 0))
    return fields.get("MemTotal"), available


def _existing_parent(path):
    path = Path(path).resolve()
    while not path.exists() and path.parent != path:
        path = path.parent
    return path


def process_tree_memory_bytes(pid):
    """Read RSS for a known command and its descendants without a /proc scan.

    Missing, changing or oversized trees return None so admission retains the
    full unmeasured task estimate. RSS is an estimate of resident allocation;
    shared pages may be counted by more than one process.
    """
    if type(pid) is not int or pid <= 0:
        return None
    pending, seen, resident = [pid], set(), 0
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        if len(seen) >= MAX_MEMORY_PROCESS_TREE:
            return None
        seen.add(current)
        directory = PROC_ROOT / str(current)
        status = _read_text(directory / "status")
        children = _read_text(directory / "task" / str(current) / "children")
        if status is None or children is None:
            return None
        rss = None
        for line in status.splitlines():
            if line.startswith("VmRSS:"):
                pieces = line.split()
                if len(pieces) == 3 and pieces[2] == "kB":
                    value = _positive_integer(pieces[1])
                    rss = value * 1024 if value is not None else None
                break
        if rss is None:
            return None
        child_ids = [_positive_integer(value) for value in children.split()]
        if any(value is None or value == 0 for value in child_ids):
            return None
        resident += rss
        pending.extend(child_ids)
    return resident


def probe_capacity(repository, state_directory, work_root):
    """Return JSON-safe CPU, live RAM and distinct filesystem measurements."""
    warnings = []
    cpu_values = []
    try:
        affinity = len(os.sched_getaffinity(0))
        if affinity:
            cpu_values.append(float(affinity))
    except (AttributeError, OSError):
        pass
    cpu_count = os.cpu_count()
    if cpu_count:
        cpu_values.append(float(cpu_count))
    limits = _cgroup_limits(PROC_ROOT, CGROUP_ROOT)
    if limits["cpu"] is not None:
        cpu_values.append(limits["cpu"])
    effective_cpu_count = min(cpu_values) if cpu_values else None
    if effective_cpu_count is None:
        warnings.append("CPU availability is unknown; launch concurrency is limited to one.")
    memory_total, memory_available = _memory_info(PROC_ROOT)
    if limits["memory_total"] is not None:
        memory_total = min(memory_total, limits["memory_total"]) if memory_total is not None else limits["memory_total"]
    if limits["memory_available"] is not None:
        memory_available = min(memory_available, limits["memory_available"]) if memory_available is not None else limits["memory_available"]
    if memory_available is None:
        warnings.append("Available RAM is unknown; launch concurrency is limited to one.")
    try:
        load_average = float(os.getloadavg()[0])
    except (AttributeError, OSError):
        load_average = None
    filesystems = []
    by_device = {}
    for role, location in (("production", work_root), ("repository", repository), ("state", state_directory)):
        try:
            path = _existing_parent(location)
            device = path.stat().st_dev
            usage = shutil.disk_usage(path)
            if device in by_device:
                record = by_device[device]
                record["roles"].append(role)
                # Probe time can differ slightly; use the lower free reading.
                record["free_bytes"] = min(record["free_bytes"], int(usage.free))
                continue
            record = dict(device=device, roles=[role], path=str(path),
                          free_bytes=int(usage.free), total_bytes=int(usage.total))
            by_device[device] = record
        except OSError as error:
            record = dict(device=None, roles=[role], path=str(location), free_bytes=None, total_bytes=None)
            warnings.append(f"{role.capitalize()} free space is unavailable ({type(error).__name__}); launch concurrency is limited to one.")
        filesystems.append(record)
    return dict(version=1, effective_cpu_count=effective_cpu_count,
                memory_total_bytes=memory_total, memory_available_bytes=memory_available,
                load_average_1m=load_average, filesystems=filesystems, warnings=warnings)


def task_memory_bytes(task):
    """Conservative per-launch estimates; never alter task fingerprints."""
    if task.get("writes_checkout"):
        return 256 * MIB
    command = " ".join(str(value).lower() for value in task.get("argv", []))
    identity = str(task.get("id", "")).lower()
    if "lehd" in command or "lehd" in identity:
        return 2 * GIB
    if any(marker in command or marker in identity for marker in ("fcc", "acs", "fbi")):
        return GIB
    return DEFAULT_TASK_MEMORY_BYTES


def _memory_reserve(snapshot):
    total = snapshot.get("memory_total_bytes")
    return min(GIB, max(256 * MIB, int(total * .1))) if isinstance(total, int) and total >= 0 else 512 * MIB


def _resources(task):
    return set(task.get("resources", [])) | ({"repository-checkout"} if task.get("writes_checkout") else set())


def _disk_reservation(task):
    value = task.get("reserve_bytes", 0)
    if type(value) is not int or value < 0:
        raise ValueError("Task disk reservation must be a nonnegative integer.")
    return value


def _unknown_capacity(snapshot):
    roles = {role for item in snapshot.get("filesystems", []) for role in item.get("roles", [])}
    return (snapshot.get("effective_cpu_count") is None or snapshot.get("memory_available_bytes") is None
            or not {"production", "repository", "state"}.issubset(roles)
            or any(item.get("free_bytes") is None for item in snapshot.get("filesystems", [])))


def check_storage_capacity(snapshot, reserve_bytes=5_000_000_000):
    """Disk-only startup preflight; a missing reading is an explicit fallback."""
    if type(reserve_bytes) is not int or reserve_bytes < 0:
        raise ValueError("Disk reserve must be a nonnegative integer.")
    unknown = []
    for filesystem in snapshot.get("filesystems", []):
        roles = filesystem.get("roles", [])
        floor = max(reserve_bytes if "production" in roles else 0,
                    REPOSITORY_RESERVE_BYTES if {"repository", "state"}.intersection(roles) else 0)
        free = filesystem.get("free_bytes")
        label = "/".join(roles)
        if free is None:
            unknown.append(label)
        elif free < floor:
            return dict(allowed=False, reason_code="disk", filesystem_roles=list(roles),
                        disk_required_bytes=floor, disk_free_bytes=free,
                        message=f"{label} disk: {floor / 1e9:.2f} GB required, {free / 1e9:.2f} GB free.")
    roles = {role for item in snapshot.get("filesystems", []) for role in item.get("roles", [])}
    unknown.extend(sorted({"production", "repository", "state"} - roles))
    if unknown:
        return dict(allowed=True, reason_code="measurement",
                    message="Free-space measurement is unavailable for " + ", ".join(unknown) + "; execution will use the conservative fallback.")
    return dict(allowed=True, reason_code="ready", message="Production and repository/state free-space reserves are available.")


def assess_task_admission(snapshot, task, active_tasks, newly_admitted_tasks=(), reserve_bytes=5_000_000_000):
    """Check one prospective task against a single capacity snapshot.

    ``active_tasks`` were already running when the snapshot was measured.
    ``newly_admitted_tasks`` started after it, so their estimated RAM must be
    reserved here. ``snapshot['active_memory_bytes']`` may map active task IDs
    to measured process-tree RSS; missing readings retain the full estimate.
    Both groups reserve possible future production disk growth.
    The caller separately enforces the selected worker count and dependencies.
    """
    active_tasks, newly_admitted_tasks = list(active_tasks), list(newly_admitted_tasks)
    resources = set().union(*(_resources(item) for item in [*active_tasks, *newly_admitted_tasks]))
    conflicts = sorted(resources & _resources(task))
    memory_available = snapshot.get("memory_available_bytes")
    memory_total = snapshot.get("memory_total_bytes")
    memory_reserve = _memory_reserve(snapshot)
    observed_memory = snapshot.get("active_memory_bytes", {})
    active_growth = 0
    active_peak = 0
    for item in active_tasks:
        estimate = task_memory_bytes(item)
        observed = observed_memory.get(item.get("id")) if isinstance(observed_memory, dict) else None
        observed = observed if type(observed) is int and observed >= 0 else 0
        active_growth += max(0, estimate - observed)
        active_peak += max(estimate, observed)
    new_memory = task_memory_bytes(task) + sum(task_memory_bytes(item) for item in newly_admitted_tasks)
    required_memory = new_memory + active_growth
    total_peak = memory_reserve + active_peak + new_memory
    result = dict(allowed=False, reason_code="ready", message="",
                  required_memory_bytes=required_memory, available_memory_bytes=memory_available,
                  memory_reserve_bytes=memory_reserve, active_unallocated_memory_bytes=active_growth,
                  required_total_memory_bytes=total_peak, memory_total_bytes=memory_total)
    if conflicts:
        return dict(result, reason_code="resources", message="Shared resource is active: " + ", ".join(conflicts[:3]))
    reserved = sum(_disk_reservation(item) for item in [*active_tasks, *newly_admitted_tasks, task])
    for filesystem in snapshot.get("filesystems", []):
        roles = filesystem.get("roles", [])
        floor = max(reserve_bytes + reserved if "production" in roles else 0,
                    REPOSITORY_RESERVE_BYTES if {"repository", "state"}.intersection(roles) else 0)
        free = filesystem.get("free_bytes")
        if free is not None and free < floor:
            label = "/".join(roles)
            return dict(result, reason_code="disk", disk_required_bytes=floor, disk_free_bytes=free,
                        filesystem_roles=list(roles),
                        message=f"{label} disk: {floor / 1e9:.2f} GB required, {free / 1e9:.2f} GB free.")
    if memory_available is not None and memory_available < memory_reserve + required_memory:
        return dict(result, reason_code="memory",
                    message=f"RAM: {(memory_reserve + required_memory) / GIB:.2f} GiB required including headroom and unallocated task estimates, {memory_available / GIB:.2f} GiB available.")
    if memory_total is not None and total_peak > memory_total:
        return dict(result, reason_code="memory",
                    message=f"RAM estimates: {total_peak / GIB:.2f} GiB including active tasks and headroom exceed {memory_total / GIB:.2f} GiB effective total RAM.")
    if _unknown_capacity(snapshot) and active_tasks + newly_admitted_tasks:
        return dict(result, reason_code="measurement", message="Capacity measurement is incomplete; only one task may run at a time.")
    return dict(result, allowed=True, message="Measured resources permit this task to start.")


def evaluate_worker_capacity(snapshot, pending_ready_tasks, active_tasks, maximum_workers, reserve_bytes=5_000_000_000):
    """Compute a safe target by simulating independent, resource-fitting starts."""
    if type(maximum_workers) is not int or not 1 <= maximum_workers <= 16:
        raise ValueError("Maximum workers must be 1–16.")
    if type(reserve_bytes) is not int or reserve_bytes < 0:
        raise ValueError("Disk reserve must be a nonnegative integer.")
    active_tasks = list(active_tasks)
    effective_cpus = snapshot.get("effective_cpu_count")
    cpu_worker_limit = max(1, math.floor(2 * effective_cpus)) if isinstance(effective_cpus, (int, float)) and math.isfinite(effective_cpus) and effective_cpus > 0 else 1
    ceiling = min(maximum_workers, cpu_worker_limit, 1 if _unknown_capacity(snapshot) else 16)
    admitted, held = [], []
    active_ids = {task.get("id") for task in active_tasks}
    for task in pending_ready_tasks:
        if task.get("id") in active_ids:
            continue
        if len(active_tasks) + len(admitted) >= ceiling:
            held.append(dict(id=task.get("id", ""), allowed=False, reason_code="workers",
                             message=f"Worker ceiling is {ceiling}."))
            continue
        assessment = assess_task_admission(snapshot, task, active_tasks, admitted, reserve_bytes)
        if assessment["allowed"]:
            admitted.append(task)
        else:
            held.append(dict(id=task.get("id", ""), **assessment))
    safe = min(ceiling, len(active_tasks) + len(admitted))
    reasons = []
    if cpu_worker_limit < maximum_workers:
        reasons.append(f"CPU admission permits {cpu_worker_limit} workers ({effective_cpus or 'unknown'} effective CPUs; up to two I/O workers per CPU).")
    reasons.extend(str(message) for message in snapshot.get("warnings", []))
    reasons.extend(dict.fromkeys(item["message"] for item in held if item["reason_code"] != "workers"))
    if len(active_tasks) > safe:
        reasons.append("The target decreased; existing tasks finish without interruption before new starts.")
    if not reasons:
        reasons.append(f"{safe} independent tasks fit the current resources and configured ceiling.")
    return dict(safe_worker_limit=safe, recommended_workers=safe, cpu_worker_limit=cpu_worker_limit,
                maximum_workers=maximum_workers, active_workers=len(active_tasks),
                admitted_task_ids=[task.get("id", "") for task in admitted], held_tasks=held,
                reasons=reasons, effective_cpu_count=effective_cpus,
                memory_available_bytes=snapshot.get("memory_available_bytes"),
                memory_total_bytes=snapshot.get("memory_total_bytes"),
                memory_reserve_bytes=_memory_reserve(snapshot),
                filesystems=snapshot.get("filesystems", []), warnings=snapshot.get("warnings", []),
                production_reserve_bytes=reserve_bytes, repository_reserve_bytes=REPOSITORY_RESERVE_BYTES)
