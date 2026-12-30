"""Editable census scheduling method; runtime enforces owner and resource limits."""


def decide(context):
    """Order available jobs and suggest grants without dropping any work."""
    settings = context.get("settings", {})
    ready = context.get("ready", context.get("ready_jobs", []))
    if isinstance(ready, dict):
        ready = list(ready.values())
    workers = settings.get("workers", "auto")
    maximum = int(settings.get("max_workers", 8))
    if workers != "auto":
        maximum = min(maximum, int(workers))
    grants = {job["work_id"]: int(job.get("memory_estimate_bytes")
                                 or job.get("initial_memory_bytes") or 512 * 1024**2)
              for job in ready}
    available = context.get("capacity", {}).get("unreserved_bytes")
    # Prefer immediately admissible work, but retain every job for runtime
    # admission and diagnostics. A set-derived ready order is not stable.
    ranked = sorted(ready, key=lambda job: (
        available is not None and grants[job["work_id"]] > available,
        not bool(job.get("checked_retry", False)),
        -float(job.get("priority", 0)),
        -float(job.get("estimated_seconds", 0)), job["work_id"]))
    return {"max_parallel_tasks": maximum,
            "preferred_order": [job["work_id"] for job in ranked],
            "initial_memory_bytes": grants,
            "diagnostic_seconds": float(settings.get("worker_stall_seconds", 300))}
