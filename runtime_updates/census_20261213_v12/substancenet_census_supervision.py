"""Durable event-driven agent review while independent census work continues."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import threading
import time

from substancenet_execution_repairs import _stable_diagnostic
from substancenet_execution_state import atomic_json, redact, utc_now


def _identity(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def _epoch(value, default):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return default


class CensusRepairPump:
    """One shared model lane, with no lifetime call, work-count or time cutoff.

    submit/observe never wait for a model call. poll returns checked revisions
    that the parent can bind to future work. Runtime budgets and owner controls
    are enforced by CensusRepairSupervisor, outside this event journal.
    """

    def __init__(self, supervisor, state_path):
        self.supervisor, self.path = supervisor, Path(state_path)
        self._condition = threading.Condition(threading.RLock())
        self._events, self._corrections, self._owners, self._work = {}, {}, {}, {}
        self._outcomes, self._active = [], []
        self._closed, self._message = False, "Watching workflow evidence and owner instructions."
        if self.path.is_file():
            saved = json.loads(self.path.read_text())
            if saved.get("version") != 1:
                raise ValueError("Workflow supervision journal has an unsupported version")
            self._events = saved.get("events", {})
            self._corrections = saved.get("corrections", {})
            self._owners = saved.get("owner_requests", {})
            self._outcomes = saved.get("outcomes", [])
            for value in self._events.values():
                if value.get("state") == "reviewing":
                    value["state"] = "queued"
        self._thread = threading.Thread(target=self._loop, name="census-workflow-agent", daemon=True)
        self._thread.start()

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        atomic_json(self.path, {"version": 1, "updated_utc": utc_now(), "events": self._events,
            "corrections": self._corrections, "owner_requests": self._owners, "outcomes": self._outcomes})

    def _scope(self, event):
        diagnostic = _stable_diagnostic({"message": event.get("message", "")})
        diagnostic = re.sub(r"\b[0-9a-f]{16,64}\b", "<identity>", diagnostic)
        return _identity([event.get("stage"), event.get("kind"),
            event.get("reader_revision", event.get("binding_revision")), diagnostic,
            event.get("instructions_revision") if event.get("kind") == "owner_instruction" else None,
            event.get("owner_control_revision")])

    def submit(self, event):
        event = copy.deepcopy(dict(event))
        aliases = {"measurement_group_failed": "failure", "catalog_failed": "failure",
                   "task_failed": "failure", "task_completed": "completed", "owner_instructions": "owner_instruction"}
        event["kind"] = aliases.get(event.get("kind"), event.get("kind", "failure"))
        if not isinstance(event.get("work_id"), str) or not event["work_id"]:
            raise ValueError("Workflow events require a durable work_id")
        event["reader_revision"] = event.get("reader_revision", event.get("binding_revision"))
        event["message"] = redact(str(event.get("message") or event.get("reason") or "Workflow evidence changed"))
        event.setdefault("stage", "C")
        if event["kind"] == "blocked":
            pending = event.get("pending") if isinstance(event.get("pending"), dict) else {}
            if event.get("owner_action_required") or event.get("external_dependency"):
                return False
            if event.get("retry_after_active_work", pending.get("retry_after_active_work", False)):
                return False
            # Owner allowances remain fixed; the agent may use retained facts
            # or a smaller working set within them. An unchanged constraint
            # receives one review, not a repeated failing retry loop.
            event["kind"] = "constraint"
            event["constraint_kind"] = event.get("reason_class", pending.get("reason_class", "unclassified"))
            event["allowed_response"] = "Adapt the method within current owner limits; do not raise limits or delete retained evidence."
        if event["kind"] == "owner_instruction":
            event.setdefault("input_signature", event.get("instructions_revision"))
        event.setdefault("evidence", [])
        event["evidence"] = sorted(set(map(str, event["evidence"])) | {str(self.path)})
        event.setdefault("time", utc_now())
        if event["kind"] == "completed":
            self.supervisor.after_work({**event, "state": "complete"})
            with self._condition:
                self._work.setdefault(event["work_id"], {}).update(event, state="complete")
            return True
        if event["kind"] not in {"failure", "throughput", "stall", "constraint", "owner_instruction", "policy_failure"}:
            return False
        if event["kind"] == "failure":
            self.supervisor.after_work({**event, "state": "failed"})
        scope = self._scope(event)
        identifier = _identity([event["work_id"], event.get("input_signature"), scope])
        with self._condition:
            active = self._work.get(event["work_id"], {})
            if (event.get("invocation_id") and active.get("invocation_id")
                    and event["invocation_id"] != active["invocation_id"]
                    and active.get("state") in {"running", "complete"}):
                return False
            previous = self._events.get(identifier)
            if (previous and previous.get("state") == "activated" and event.get("invocation_id")
                    and event["invocation_id"] != previous.get("event", {}).get("invocation_id")
                    and event["reader_revision"] == previous.get("outcome", {}).get("revision")):
                previous["state"] = "retry_failed"
                self._corrections.pop(scope, None)
            if previous and previous.get("state") not in {"retry_failed", "blocked"}:
                return False
            if previous and previous.get("event", {}).get("invocation_id") == event.get("invocation_id"):
                return False
            self._events[identifier] = {"event": event, "scope": scope, "state": "queued", "updated_utc": utc_now()}
            if event["kind"] == "owner_instruction":
                revision = str(event.get("instructions_revision", event.get("input_signature", identifier)))
                self._owners[revision] = {"state": "requested", "requested_utc": utc_now(), "work_id": event["work_id"],
                                         "input_signature": event.get("input_signature"), "message": event["message"]}
            correction = self._corrections.get(scope)
            knows = getattr(self.supervisor, "knows_revision", lambda revision: False)
            if correction and knows(correction["revision"]):
                outcome = {**correction, "work_ids": [event["work_id"]], "message": "Reusing the checked correction for this shared work cause."}
                self._outcomes.append(outcome)
                self._events[identifier].update(state="activated", outcome=outcome)
            self._save()
            self._condition.notify_all()
            return True

    def observe(self, work, observation=None):
        work = {**dict(work), **dict(observation or {})}
        identity = work.get("work_id")
        if not identity:
            return
        now = time.time()
        with self._condition:
            previous = self._work.get(identity, {})
            is_new = bool(work.get("invocation_id") and work.get("invocation_id") != previous.get("invocation_id"))
            if is_new:
                previous = {}
            signature = tuple(work.get(field, previous.get(field)) for field in ("done", "total", "unit", "artifact", "operation", "receipt_path"))
            old_signature = tuple(previous.get(field) for field in ("done", "total", "unit", "artifact", "operation", "receipt_path"))
            started = _epoch(work.get("started_utc"), previous.get("started_epoch", now))
            progress = _epoch(work.get("last_progress_utc", work.get("progress_utc")), previous.get("progress_epoch", now))
            if signature != old_signature:
                progress = now
            current = {**previous, **work, "started_epoch": started, "progress_epoch": progress,
                       "state": work.get("state", "running"), "reader_revision": work.get("reader_revision", work.get("binding_revision"))}
            self._work[identity] = current
        if current.get("invocation_id"):
            self.supervisor.work_dispatched(current)
        if current.get("state") != "running" or current.get("finished"):
            return
        arguments = getattr(getattr(self.supervisor, "run", None), "args", None)
        interval = float(current.get("diagnostic_seconds", getattr(arguments, "worker_stall_seconds", 300)))
        if not interval:
            return
        elapsed, idle = now - started, now - progress
        cpu = float(current.get("cpu_seconds") or 0)
        done, total = current.get("done"), current.get("total")
        remaining = elapsed * (total - done) / done if isinstance(done, (int, float)) and isinstance(total, (int, float)) and 0 < done <= total else None
        stalled = idle >= interval
        expensive = elapsed >= interval and cpu >= interval * .75 and (remaining is None or remaining >= interval)
        if stalled or expensive:
            kind = "stall" if stalled else "throughput"
            self.submit({**current, "kind": kind,
                "message": ("No measurable workflow progress" if stalled else "Sustained workflow processing cost") +
                           " during " + str(current.get("operation", "census work")),
                "elapsed_seconds": elapsed, "cpu_seconds": cpu, "no_progress_seconds": idle,
                "expected_remaining_seconds": remaining,
                "current_progress": {"done": done, "total": total, "unit": current.get("unit")}})

    def work_dispatched(self, work):
        self.observe({**work, "state": "running"})

    def mark_applied(self, instructions_revision, revision, in_effect=False):
        with self._condition:
            owner = self._owners.get(str(instructions_revision))
            if owner is None:
                return False
            owner.update(state="in_effect" if in_effect else "applied", revision=revision,
                         applied_utc=owner.get("applied_utc", utc_now()))
            if in_effect:
                owner["in_effect_utc"] = utc_now()
                self.supervisor.after_work({"work_id": owner["work_id"], "input_signature": owner.get("input_signature"),
                    "reader_revision": revision, "kind": "completed", "state": "complete"})
            self._save()
            return True

    def poll(self):
        with self._condition:
            values, self._outcomes = self._outcomes, []
            if values:
                self._save()
            return values

    def snapshot(self):
        with self._condition:
            return {"state": "reviewing" if self._active else "watching", "message": self._message,
                    "active_work_ids": [self._events[key]["event"]["work_id"] for key in self._active],
                    "queued_events": sum(item["state"] in {"queued", "continuation_pending"} for item in self._events.values()),
                    "owner_requests": copy.deepcopy(self._owners),
                    "running_work": [{key: value for key, value in item.items() if key not in {"traceback", "evidence"}}
                                     for item in self._work.values() if item.get("state") == "running" and not item.get("finished")],
                    "journal": str(self.path), "agent_intervention": "all workflow phases and owner planning instructions"}

    def _loop(self):
        while True:
            with self._condition:
                if self._closed:
                    return
                now = time.time()
                candidates = [(key, value) for key, value in self._events.items()
                              if value["state"] in {"queued", "continuation_pending"} and value.get("retry_after_epoch", 0) <= now]
                if not candidates:
                    self._condition.wait(.5)
                    continue
                scope = candidates[0][1]["scope"]
                identifiers = [key for key, value in candidates if value["scope"] == scope]
                self._active = identifiers
                events = [copy.deepcopy(self._events[key]["event"]) for key in identifiers]
                for key in identifiers:
                    self._events[key].update(state="reviewing", updated_utc=utc_now())
                self._message = "Agent reviewing " + ", ".join(event["work_id"] for event in events)
                for event in events:
                    if event.get("kind") == "owner_instruction":
                        owner = self._owners.get(str(event.get("instructions_revision", event.get("input_signature"))))
                        if owner:
                            owner.update(state="under_review", reviewed_utc=utc_now())
                self._save()
            try:
                outcome = self.supervisor.repair_work(events)
            except Exception as error:
                outcome = {"state": "failed", "work_ids": [event["work_id"] for event in events],
                    "message": f"Workflow supervision failed: {type(error).__name__}: {error}", "owner_action_required": False,
                    "continuation_pending": False}
            with self._condition:
                outcome.setdefault("work_ids", [event["work_id"] for event in events])
                outcome["message"] = redact(str(outcome.get("message", "Workflow review finished")))
                if outcome.get("state") == "activated":
                    # Failures observed during this repair with the same cause
                    # use its checked correction without buying another packet.
                    identifiers += [key for key, value in self._events.items()
                        if key not in identifiers and value["scope"] == scope and value["state"] == "queued"]
                    outcome["work_ids"] = sorted({self._events[key]["event"]["work_id"] for key in identifiers})
                    self._corrections[scope] = dict(outcome)
                state = "continuation_pending" if outcome.get("continuation_pending") else outcome.get("state", "reviewed")
                for key in identifiers:
                    self._events[key].update(state=state, outcome=outcome, updated_utc=utc_now(),
                        retry_after_epoch=float(outcome.get("retry_after_epoch") or (time.time() + .5)))
                self._outcomes.append(outcome)
                for event in events:
                    if event.get("kind") == "owner_instruction":
                        owner = self._owners.get(str(event.get("instructions_revision", event.get("input_signature"))))
                        if owner:
                            owner.update(state="ready_for_application" if outcome.get("state") == "activated" else outcome.get("state", "reviewed"),
                                         review_completed_utc=utc_now(), revision=outcome.get("revision"), message=outcome["message"])
                self._message = outcome["message"]
                self._active = []
                self._save()
                self._condition.notify_all()

    def close(self, wait=True):
        with self._condition:
            self._closed = True
            self._condition.notify_all()
            self._save()
        if wait:
            self._thread.join()
