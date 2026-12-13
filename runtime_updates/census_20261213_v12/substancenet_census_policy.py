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
    # Checked retries first, followed by known long jobs so they overlap the
    # smaller independent jobs. Unknown durations retain their queue order.
    ranked = sorted(enumerate(ready), key=lambda item: (
        not bool(item[1].get("checked_retry", False)),
        -float(item[1].get("priority", 0)),
        -float(item[1].get("estimated_seconds", 0)), item[0]))
    return {"max_parallel_tasks": maximum,
            "preferred_order": [job["work_id"] for _, job in ranked],
            "initial_memory_bytes": {job["work_id"]: int(job.get("initial_memory_bytes") or 512 * 1024**2)
                                     for job in ready},
            "diagnostic_seconds": float(settings.get("worker_stall_seconds", 300))}
