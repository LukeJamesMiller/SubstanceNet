"""Occasional worker-count advice over a compact deterministic capacity report.

The scheduler owns admission and all resource checks. This module only selects
a target within that envelope. It cannot run tools, change tasks, or waive a
resource hold; unavailable or invalid advice leaves local scheduling in charge.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import math
import os
import re
import time


CAPACITY_NUMBERS = {
    "effective_cpu_count", "cpu_worker_limit", "memory_available_bytes",
    "memory_total_bytes", "memory_reserve_bytes", "production_reserve_bytes",
    "repository_reserve_bytes", "cpu_load_1m", "load_average_1m",
}
SAFE_FAMILY = re.compile(r"^[A-Za-z0-9_.:/ -]{1,64}$")


def _number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def _short_text(value, limit=200):
    return " ".join(str(value).split())[:limit]


def compact_capacity_context(snapshot, maximum_workers):
    """Copy resource quantities and family counts, never commands or file paths."""
    upper_bound = snapshot.get("safe_worker_limit")
    if type(upper_bound) is not int or not 0 <= upper_bound <= maximum_workers:
        raise ValueError("Capacity report has an invalid worker bound.")
    recommended = snapshot.get("recommended_workers", upper_bound)
    if type(recommended) is not int or not 0 <= recommended <= upper_bound:
        raise ValueError("Capacity report has an invalid local recommendation.")
    result = {"safe_worker_limit": upper_bound, "recommended_workers": recommended,
              "maximum_workers": maximum_workers}
    for field in ("running_count", "ready_count"):
        value = snapshot.get(field, 0)
        if type(value) is not int or value < 0:
            raise ValueError("Capacity report has an invalid workload count.")
        result[field] = value
    capacity = snapshot.get("capacity", snapshot)
    result["capacity"] = {}
    if isinstance(capacity, dict):
        result["capacity"] = {key: capacity[key] for key in sorted(CAPACITY_NUMBERS)
                              if _number(capacity.get(key))}
        result["capacity"]["filesystems"] = []
        for filesystem in capacity.get("filesystems", [])[:4]:
            if not isinstance(filesystem, dict):
                continue
            roles = filesystem.get("roles", [])
            record = {"roles": sorted({role for role in roles
                                       if role in {"production", "repository", "state"}})}
            for field in ("free_bytes", "total_bytes"):
                if _number(filesystem.get(field)):
                    record[field] = filesystem[field]
            result["capacity"]["filesystems"].append(record)
    families = snapshot.get("workload", {}).get("families", {})
    if isinstance(families, dict):
        result["task_families"] = {name: count for name, count in sorted(families.items())[:16]
                                   if isinstance(name, str) and SAFE_FAMILY.fullmatch(name)
                                   and type(count) is int and count >= 0}
    for field in ("recent_failures", "transport_holds"):
        value = snapshot.get(field)
        if type(value) is int and value >= 0:
            result[field] = value
    reasons = snapshot.get("reasons", [])
    if isinstance(reasons, list):
        result["capacity_reasons"] = [_short_text(reason) for reason in reasons[:6]
                                       if isinstance(reason, str)]
    return result


def _decision_signature(context):
    """Ignore per-page activity and small resource fluctuations between reviews."""
    capacity = context["capacity"]
    processors = capacity.get("effective_cpu_count")
    memory = capacity.get("memory_available_bytes")
    load = capacity.get("cpu_load_1m", capacity.get("load_average_1m"))
    return json.dumps({
        "safe_worker_limit": context["safe_worker_limit"],
        "recommended_workers": context["recommended_workers"],
        "available_tasks": min(context["maximum_workers"],
                               context["running_count"] + context["ready_count"]),
        "processors": round(processors, 2) if _number(processors) else None,
        "memory_gib_bucket": int(memory // (1024 ** 3)) if _number(memory) else None,
        "load_per_cpu_half_bucket": int((load / max(processors, 0.25)) * 2)
            if _number(load) and _number(processors) else None,
        "disk_five_gb_buckets": [
            [filesystem["roles"], int(filesystem["free_bytes"] // 5_000_000_000)
             if _number(filesystem.get("free_bytes")) else None]
            for filesystem in capacity.get("filesystems", [])],
        "task_families": {name: min(context["maximum_workers"], count)
                          for name, count in context.get("task_families", {}).items() if count},
        "has_recent_failures": bool(context.get("recent_failures")),
        "has_transport_holds": bool(context.get("transport_holds")),
    }, sort_keys=True, separators=(",", ":"))


class WorkerCoordinator:
    def __init__(self, worker, logger=None, maximum_workers=8,
                 interval_seconds=300, max_reviews=12):
        if type(maximum_workers) is not int or not 1 <= maximum_workers <= 16:
            raise ValueError("Worker ceiling must be between one and sixteen.")
        if (not _number(interval_seconds) or interval_seconds < 300
                or type(max_reviews) is not int or not 0 <= max_reviews <= 40):
            raise ValueError("Coordinator reviews need a five-minute interval and a bounded count.")
        self.worker = worker
        self.logger = logger or (lambda event, **details: None)
        self.maximum_workers = maximum_workers
        self.interval_seconds = interval_seconds
        self.max_reviews = max_reviews
        self.reviews = 0
        self.model_calls = 0
        self.cost_usd = 0.0
        self.unresolved_requests = 0
        self.last_review_utc = None
        self._last_review_at = float("-inf")
        self._last_signature = None
        self._decision = None
        self._state = "ready" if worker is not None else "disabled"
        self._source = "deterministic"
        self._recommendation = None
        self._message = "Awaiting a capacity report."

    def summary(self):
        return {"state": self._state, "source": self._source,
                "recommended_workers": self._recommendation,
                "reviews": self.reviews, "max_reviews": self.max_reviews,
                "model_calls": self.model_calls, "last_review_utc": self.last_review_utc,
                "cost_usd": self.cost_usd, "unresolved_requests": self.unresolved_requests,
                "message": self._message}

    def _status(self, state, source, recommendation, message):
        message = _short_text(message, 600)
        changed = (self._state, self._source, self._recommendation, self._message) != (
            state, source, recommendation, message)
        self._state, self._source = state, source
        self._recommendation, self._message = recommendation, message
        if changed:
            self.logger("worker_coordination", **self.summary())
        return recommendation

    def _cached(self, upper_bound, prefix="Using the previous coordinator recommendation."):
        if self._decision is None:
            return None
        recommendation = min(upper_bound, self._decision["workers"])
        return self._status("cached", "model", recommendation,
                            prefix + " " + self._decision["reason"])

    def recommend(self, snapshot):
        """Return a bounded model target, or None for deterministic selection."""
        try:
            context = compact_capacity_context(snapshot, self.maximum_workers)
        except (ValueError, TypeError, AttributeError) as error:
            return self._status("fallback", "deterministic", None,
                                "Invalid advisor summary; local capacity checks remain in control: " + str(error))
        upper_bound = context["safe_worker_limit"]
        if self.worker is None or self.max_reviews == 0:
            return self._status("disabled", "deterministic", None,
                                "Model coordination disabled; using measured local capacity.")
        if context["ready_count"] == 0:
            return self._status("idle", "deterministic", None,
                                "No ready task needs a worker decision.")
        if upper_bound <= 1:
            return self._status("capacity", "deterministic", None,
                                "The capacity checks leave no worker-count choice; no model review needed.")
        now = time.monotonic()
        signature = _decision_signature(context)
        if signature == self._last_signature or now - self._last_review_at < self.interval_seconds:
            cached = self._cached(upper_bound)
            if cached is not None:
                return cached
            return self._status("fallback", "deterministic", None,
                                "Waiting for a meaningful capacity change or the review interval; local scheduling continues.")
        if self.reviews >= self.max_reviews:
            return self._status("exhausted", "deterministic", None,
                                "Coordinator review allowance reached and capacity or workload changed; using fresh local capacity.")
        if (getattr(self.worker, "_closed", False) or self.worker.stop_event.is_set()
                or now >= self.worker.deadline):
            return self._status("stopped", "deterministic", None,
                                "No coordinator request after the stop signal or deadline.")
        if not os.environ.get("OPENAI_API_KEY") and getattr(self.worker, "_client", None) is None:
            return self._status("unavailable", "deterministic", None,
                                "OPENAI_API_KEY is unavailable; using measured local capacity.")
        totals = self.worker.totals()
        if (totals.get("api_blocked") or self.worker.budget_usd <= 0
                or totals.get("remaining_usd", 0) <= 0
                or totals.get("model_calls", 0) >= self.worker.max_calls):
            return self._status("unavailable", "deterministic", None,
                                "Shared model allowance or API availability prevents review; local scheduling continues.")
        self._last_signature = signature
        self._last_review_at = now
        self.last_review_utc = datetime.now(timezone.utc).isoformat()
        self.reviews += 1
        calls_before = totals.get("model_calls", 0)
        cost_before = totals.get("run_usd", 0.0)
        self._status("reviewing", "model", None, "Choosing workers from the measured capacity and ready workload.")
        failure_message = None
        try:
            decision = self.worker.recommend_workers(context)
            if (not isinstance(decision, dict) or type(decision.get("workers")) is not int
                    or not 1 <= decision["workers"] <= upper_bound
                    or not isinstance(decision.get("reason"), str)):
                raise ValueError("Coordinator returned an invalid recommendation.")
        except Exception as error:
            self._decision = None
            failure_message = ("Coordinator advice unavailable; local scheduling continues: "
                               + self.worker.redact(f"{type(error).__name__}: {error}")[:300])
        finally:
            after = self.worker.totals()
            self.model_calls += max(0, after.get("model_calls", calls_before) - calls_before)
            self.cost_usd += max(0.0, after.get("run_usd", cost_before) - cost_before)
            self.unresolved_requests = after.get("coordination_unresolved_requests", 0)
        if failure_message is not None:
            return self._status("fallback", "deterministic", None, failure_message)
        self._decision = decision
        return self._status("applied", "model", decision["workers"], decision["reason"])
