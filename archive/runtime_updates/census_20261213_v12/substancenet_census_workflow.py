"""Parent-owned census work queue with independent, durable repair dispatch.

The parent owns money, pause/stop, memory admission and process lifetimes.
Checked worker code produces jobs and an editable policy orders ready work.
Successful output receipts belong to workers and survive queue/process restarts.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import copy
import hashlib
import json
from pathlib import Path
import queue
import threading
import time
import traceback
import uuid

from substancenet_census_process import execute_worker, WorkerMemoryPressure
from substancenet_census_storage import read_source_receipt, stream_json
from substancenet_execution_state import redact, utc_now


SUCCESS = {"complete", "completed", "complete_with_limitations", "cached", "reused"}
WAITING = {"blocked", "waiting", "waiting_for_owner", "waiting_for_resources"}


class CensusWorkflowCoordinator:
    """Run independent analysis jobs under the same owner/resource authority."""

    def __init__(self, run):
        from substancenet_census_supervision import CensusRepairPump
        self.run = run
        self.directory = run.workspace / "workflow-v12"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.tasks = {}
        self.results = {}
        self.cancel_events = {}
        self.events = queue.SimpleQueue()
        self.seed_path = None
        self.measurement_manifest = None
        self.last_saved = 0.
        self.policy = {}
        self.idle_reasons = []
        self.pump = (CensusRepairPump(run.repair_supervisor, self.directory / "agent-state.json")
                     if run.repair_supervisor is not None else None)
        self.closed = False
        self.control_revision = None
        self.planning_revision = None
        self._last_policy_applied = None
        self.pending_instruction_application = {}
        self.analysis_iteration = 0
        self.last_measurement_status = 0.

    def apply_controls(self, controls):
        """Apply numeric controls now; queue prose for an explicit agent outcome."""
        revision = controls.get("revision")
        changed = revision != self.control_revision
        self.control_revision = revision
        planning = controls.get("planning_revision")
        if planning and planning != self.planning_revision:
            self.planning_revision = planning
            review = self.run.controls.summary()
            if review.get("instructions_applied_revision") != planning:
                self.submit_owner_instructions(planning, controls.get("planning_instructions", ""))
        if self.measurement_manifest:
            from substancenet_census_measurements import reconfigure_measurement_budget
            reconfigure_measurement_budget(self.measurement_manifest, self.run.run_context()["probe_configuration"])
        if changed:
            with self.lock:
                for task in self.tasks.values():
                    if task.get("state") in WAITING | {"failed"}:
                        task.update(state="pending", owner_control_revision=revision,
                                    message="Reconsidering the retained task after an owner-control change.")

    def _settings(self):
        return dict(self.run.owner_control_snapshot.get("settings", {}))

    def _binding(self, task):
        if self.run.repair_supervisor is not None:
            return self.run.repair_supervisor.task_binding(task["module"], task["function"])
        return self.run.base_binding(task["module"], task["function"])

    def submit_owner_instructions(self, revision, instructions):
        if self.pump is not None and instructions.strip():
            self.pump.submit({"kind": "owner_instruction", "work_id": "workflow-policy", "stage": "workflow",
                              "message": instructions, "instructions_revision": revision,
                              "owner_control_revision": self.run.owner_control_snapshot.get("revision"),
                              "evidence": [str(self.directory / "state.json")]})

    def snapshot(self):
        with self.lock:
            tasks = [{key: value for key, value in task.items() if key not in
                      {"task_argument", "run_context", "binding", "_started_monotonic"}}
                     for task in self.tasks.values()]
            counts = Counter(task.get("state", "pending") for task in tasks)
            by_stage = {}
            for stage in "ABCDEF":
                selected = [task for task in tasks if task.get("stage") == stage]
                if selected:
                    by_stage[stage] = {"total": len(selected), "completed": sum(task.get("state") in SUCCESS for task in selected),
                        "running": sum(task.get("state") == "running" for task in selected),
                        "failed": sum(task.get("state") == "failed" for task in selected),
                        "blocked": sum(task.get("state") in WAITING for task in selected),
                        "pending": sum(task.get("state") == "pending" for task in selected)}
            return {"tasks": tasks, "counts": dict(counts), "by_stage": by_stage,
                    "total": len(tasks), "completed": sum(counts[state] for state in SUCCESS),
                    "running": counts["running"], "failed": counts["failed"],
                    "pending": counts["pending"], "policy": dict(self.policy),
                    "capacity_idle_reasons": list(self.idle_reasons)}

    def agent_snapshot(self):
        if self.pump is None:
            return {"state": "disabled", "message": "Development disabled by the effective owner settings."}
        result = self.pump.snapshot()
        supervisor = self.run.repair_supervisor
        shared = supervisor.summary() if hasattr(supervisor, "summary") else {}
        if result.get("state") != "reviewing" and (shared.get("active_packet") or shared.get("state") in
                {"repairing", "checking", "retrying", "continuation_pending", "waiting_credentials", "waiting_budget", "waiting_limit"}):
            result.update(state=shared["state"], message=shared.get("message"), active_packet=shared.get("active_packet"))
        return result

    def _save(self, force=False):
        if not force and time.monotonic() - self.last_saved < 1:
            return
        stream_json(self.directory / "state.json", self.snapshot(), redact=True)
        self.last_saved = time.monotonic()

    def _policy(self, ready, running):
        settings = self._settings()
        context = {"settings": settings, "ready": ready, "running": running,
                   "capacity": self.run.memory.snapshot(), "owner_instructions": self.run.current_instructions,
                   "workflow": self.snapshot(), "stage": self.run.stage}
        supervisor = self.run.repair_supervisor
        try:
            if supervisor is not None:
                decision = supervisor.scheduling_decision(context)
            else:
                from substancenet_census_policy import decide
                decision = decide(context)
        except Exception as error:
            from substancenet_census_policy import decide
            decision = decide(context)
            if self.pump is not None:
                self.pump.submit({"kind": "failure", "work_id": "workflow-policy", "stage": "workflow",
                    "message": "Checked scheduling policy failed: " + redact(str(error)),
                    "evidence": [str(self.directory / "state.json")]})
        self.policy = dict(decision)
        if decision.get("policy_issue") and self.pump is not None:
            self.pump.submit({"kind": "policy_failure", "work_id": "workflow-policy", "stage": "workflow",
                "binding_revision": decision.get("rejected_policy_revision"),
                "message": decision["policy_issue"], "evidence": [str(self.directory / "state.json")]})
        policy_revision = decision.get("policy_revision")
        if self.pump is not None and policy_revision and policy_revision != self._last_policy_applied:
            self.mark_instruction_application(policy_revision)
            self._last_policy_applied = policy_revision
        return decision

    def mark_instruction_application(self, revision):
        """A checked method must actually be selected before prose is in effect."""
        with self.lock:
            instruction_revision = self.pending_instruction_application.get(revision)
            if not instruction_revision or instruction_revision != self.planning_revision:
                return False
            self.pending_instruction_application.pop(revision, None)
        self.pump.mark_applied(instruction_revision, revision, in_effect=True)
        self.run.controls.acknowledge_instruction_review(instruction_revision, "in_effect",
            "The checked method is now selected by the running census.", revision)
        return True

    def _progress(self, work_id, message, details):
        now = utc_now()
        with self.lock:
            task = self.tasks[work_id]
            task.update(message=redact(message), last_progress_utc=now)
            task.update({key: details[key] for key in ("done", "total", "unit", "artifact", "operation") if key in details})
            # An event belongs to this invocation, not whichever worker most
            # recently emitted a progress line.
            display = {"worker_id": work_id, "work_id": work_id, "row": task.get("row"),
                       "source": task.get("source", "Whole collection"), "stage": task["stage"],
                       "operation": task.get("operation"), "message": redact(message),
                       "updated_utc": now, "progress_utc": now,
                       **{key: task[key] for key in ("done", "total", "unit", "artifact", "pid", "resident_bytes",
                           "peak_resident_bytes", "cpu_seconds", "memory_allowance_bytes") if key in task}}
        with self.run.record_lock:
            self.run.workflow_work[work_id] = display
            if task["stage"] in "ABCDEF":
                self.run.stage = task["stage"]
            self.run.last_progress_utc = now
            self.run.activity = f"{task.get('operation', work_id)}: {redact(message)}"
            if isinstance(details.get("probe_allowance"), dict):
                self.run.probe_allowance = dict(details["probe_allowance"])
        self.run.logger("census_work_progress", task_id=work_id, message=message, **details)

    def _event(self, work_id, event):
        event = dict(event)
        event.setdefault("work_id", work_id)
        event.setdefault("owner_control_revision", self.run.owner_control_snapshot.get("revision"))
        task = self.tasks.get(work_id, {})
        for key in ("stage", "operation", "input_signature", "binding_revision", "invocation_id"):
            event.setdefault(key, task.get(key))
        if event.get("kind") == "blocked" and event.get("retry_after_active_work"):
            return
        if event.get("kind") in {"failure", "failed", "task_failed", "measurement_group_failed", "catalog_failed"}:
            with self.lock:
                if task and event.get("invocation_id") == task.get("invocation_id"):
                    task["last_failure_message"] = event.get("message") or event.get("reason")
        self.events.put(event)
        if self.pump is not None:
            self.pump.submit(event)

    def _run_one(self, task, allowance, binding, key):
        work_id = task["work_id"]
        cancel_event = self.cancel_events[work_id]
        invocation = task["invocation_id"]
        task_directory = self.directory / "processes" / invocation
        receipt_path = task_directory / "analysis.result.json"
        argument = task.get("task_argument", {"job_path": task.get("job_path")})
        request = {"kind": task.get("kind", "task"), "binding": binding,
                   "task": {name: task.get(name) for name in ("work_id", "input_signature", "stage", "operation", "invocation_id")},
                   "task_argument": argument, "task_result_path": str(task_directory / "task.result.json"),
                   "memory_allowance_bytes": allowance, "memory_maximum_bytes": self.run.memory.maximum(),
                   "control_directory": str(task_directory), "runtime_import_paths": self.run.runtime_import_paths(),
                   "started_monotonic": time.monotonic()}
        if request["kind"] == "analysis":
            context = {**self.run.run_context(), **task.get("run_context", {}),
                       "_source_receipts": [self.run.source_receipts[row] for row in sorted(self.run.source_receipts)],
                       "_analysis_workspace": str(self.run.workspace / "analysis-v12")}
            if self.seed_path:
                context["_analysis_seed_path"] = self.seed_path
            request.update(repository=str(self.run.repository), snapshot=self.run.args.snapshot,
                source_receipts=context["_source_receipts"], output_directory=str(self.run.output),
                run_context=context, analysis_receipt_path=str(receipt_path))

        def cancelled():
            return self.run.cancelled() or cancel_event.is_set()

        def emit(message, **details):
            self._progress(work_id, message, details)

        def observe(value):
            self.run.memory.observe(key, value)
            with self.lock:
                self.tasks[work_id].update({name: value[name] for name in
                    ("pid", "resident_bytes", "peak_resident_bytes", "cpu_seconds", "memory_allowance_bytes", "elapsed_seconds") if name in value})
                descriptor = dict(self.tasks[work_id])
            with self.run.record_lock:
                if work_id in self.run.workflow_work:
                    self.run.workflow_work[work_id].update({name: value[name] for name in
                        ("pid", "resident_bytes", "peak_resident_bytes", "cpu_seconds", "memory_allowance_bytes") if name in value})
            if self.pump is not None:
                self.pump.observe(descriptor, value)

        memory_failure, completed = False, False
        try:
            handoff = execute_worker(request, self.run.profile_budget, emit, cancelled,
                observe, lambda value: self.run.memory.pressure(key, value), lambda: self.run.memory.allowance(key),
                event_callback=lambda event: self._event(work_id, event))
            result = (read_source_receipt(receipt_path)["record"] if request["kind"] == "analysis"
                      else handoff.get("task_result", handoff))
            completed = result.get("state") in SUCCESS | {"prepared", "ready"}
            return result
        except WorkerMemoryPressure:
            memory_failure = True
            raise
        finally:
            self.run.memory.release(key, memory_failure=memory_failure, completed=completed)
            with self.run.record_lock:
                self.run.workflow_work.pop(work_id, None)

    def _drain_events(self):
        while True:
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            kind = event.get("kind")
            if kind in {"failure", "failed", "blocked"}:
                work_id = event.get("work_id")
                message = str(event.get("message") or event.get("reason") or "Work needs diagnosis")
                identity = (work_id, message)
                with self.run.record_lock:
                    exists = any(issue.get("work_id") == work_id and issue.get("message") == message
                                 and not issue.get("resolved_utc") for issue in self.run.issues)
                if not exists:
                    self.run.record_issue("workflow", message,
                        next_action=("Waiting for the recorded external dependency; independent work continues."
                                     if event.get("owner_action_required") else
                                     "The agent is diagnosing this job while independent work continues."))
                    with self.run.record_lock:
                        self.run.issues[-1]["work_id"] = work_id
                        self.run.issues[-1]["evidence"] = event.get("evidence", [])
                if event.get("owner_action_required"):
                    self.run.ask_for_dependency("census-workflow-" + str(work_id),
                        "Census work needs an external input", message)
                self.run.publish_requested.set()

    def _repair_outcomes(self):
        if self.pump is None:
            return
        for outcome in self.pump.poll():
            targets = outcome.get("work_ids", [])
            if outcome.get("state") == "activated":
                with self.lock:
                    for work_id in targets:
                        task = self.tasks.get(work_id)
                        if not task or task.get("state") in SUCCESS:
                            continue
                        if task.get("state") == "running":
                            task["restart_requested"] = True
                            self.cancel_events[work_id].set()
                        else:
                            task.update(state="pending", message="Checked correction ready; only this unfinished job will retry.")
                        task["retry_revision"] = outcome.get("revision")
                        task["checked_retry"] = True
                self.run.control_changed.set()
            instruction_revision = outcome.get("instructions_revision")
            if instruction_revision:
                self.run.controls.acknowledge_instruction_review(instruction_revision,
                    outcome.get("state", "reviewed"), outcome.get("message", ""), outcome.get("revision"))
                if outcome.get("state") == "activated" and outcome.get("revision"):
                    with self.lock:
                        self.pending_instruction_application[outcome["revision"]] = instruction_revision
            if outcome.get("owner_action_required"):
                self.run.ask_for_dependency("census-workflow-" + str(outcome.get("revision") or "dependency"),
                    "Census workflow needs an external input", str(outcome.get("message", "")))
            self.run.publish_requested.set()

    def add_tasks(self, tasks):
        with self.lock:
            for descriptor in tasks:
                task = dict(descriptor)
                work_id = str(task["work_id"])
                old = self.tasks.get(work_id)
                if old and old.get("input_signature") == task.get("input_signature"):
                    if old.get("state") not in SUCCESS or task.get("state") in SUCCESS:
                        continue
                    # A fresh planner has invalidated a missing/corrupt receipt
                    # even though the input identity itself did not change.
                    self.results.pop(work_id, None)
                if old and old.get("state") == "running":
                    raise RuntimeError("A planner changed inputs of an active immutable task: " + work_id)
                state = task.get("state", "pending")
                if state in SUCCESS:
                    task.update(state="pending", cache_expected=True)
                else:
                    task["previous_state"] = state
                    task["state"] = "pending"
                task.setdefault("stage", "F")
                task.setdefault("operation", work_id)
                task.setdefault("depends_on", [])
                task["work_id"] = work_id
                self.results.pop(work_id, None)
                self.tasks[work_id] = task

    def _phase_task(self, function, stage, context=None):
        inputs = {"sources": self.run.run_context()["source_receipt_revisions"],
                  "iteration": self.analysis_iteration, "context": context or {}}
        source_signature = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
        identity = "phase:" + function
        return {"work_id": identity, "input_signature": source_signature,
                "kind": "analysis", "module": "substancenet_census_analysis", "function": function,
                "stage": stage, "operation": function.replace("_", " "), "run_context": context or {}, "state": "pending"}

    def run_tasks(self, descriptors, on_complete=None):
        self.add_tasks(descriptors)
        selected = {task["work_id"] for task in descriptors}
        # Threads only manage child processes; owner settings and memory govern
        # admission. The finite job set is the executor capacity, not a CPU cap.
        with ThreadPoolExecutor(max_workers=max(1, len(selected))) as executor:
            running = {}
            while not self.run.cancelled():
                self._drain_events()
                self._repair_outcomes()
                self._measurement_status()
                for future, work_id in list(running.items()):
                    if not future.done():
                        continue
                    running.pop(future)
                    task = self.tasks[work_id]
                    try:
                        result = future.result()
                    except WorkerMemoryPressure as error:
                        key = "task:" + work_id
                        next_allowance = self.run.memory.desired_task(key)
                        previous_allowance = task.get("memory_allowance_bytes", 0)
                        if next_allowance > previous_allowance and not self.run.cancelled():
                            with self.lock:
                                task.update(state="pending", checked_retry=True,
                                    message="Retained checkpoint; retrying with a larger safe memory grant.",
                                    memory_estimate_bytes=next_allowance)
                            self.run.logger("census_work_memory_retry", task_id=work_id,
                                message=task["message"], previous_allowance_bytes=previous_allowance,
                                next_allowance_bytes=next_allowance)
                            continue
                        result = {"state": "failed", "message": "WorkerMemoryPressure: " + str(error) +
                            "; the job needs a smaller working set at the host's safe memory capacity.",
                            "evidence": [str(self.directory / "processes" / task["invocation_id"])]}
                    except InterruptedError:
                        if self.run.cancelled():
                            raise
                        with self.lock:
                            task.update(state="pending", message="Resuming the checkpoint under the checked correction.")
                        continue
                    except Exception as error:
                        result = {"state": "failed", "message": f"{type(error).__name__}: {error}",
                                  "evidence": [str(self.directory / "processes" / task["invocation_id"])],
                                  "traceback": redact(traceback.format_exc())[-12000:]}
                    state = result.get("state", "failed")
                    if state in WAITING and result.get("retry_after_active_work"):
                        with self.lock:
                            task.update(state="pending", available_after_epoch=time.time() + 1,
                                message=result.get("reason") or "Waiting for a temporary active lease to release.")
                        continue
                    success = (state in SUCCESS | {"prepared", "ready"}
                               or task.get("accept_partial_result") and bool(result.get("stage_results")
                                   or task.get("function") == "finalize_metadata_checkpoint" and result.get("output_paths")))
                    with self.lock:
                        restart = task.pop("restart_requested", False)
                        if restart and not success:
                            task.update(state="pending", checked_retry=True,
                                message="Checked correction arrived before the old invocation ended; resuming retained work.")
                            continue
                        task["result_state"] = state
                        task["state"] = "completed" if success else "blocked" if state in WAITING else "failed"
                        task["finished_utc"] = utc_now()
                        task["message"] = (result.get("message") or result.get("reason") or
                            (task.get("last_failure_message") if not success else None) or
                            ("Completed and checkpointed." if success else "Work remains unresolved."))
                    self.results[work_id] = result
                    self._measurement_status(force=True)
                    event = {"kind": "completed" if success else "blocked" if task["state"] == "blocked" else "failure",
                             "state": "complete" if success else task["state"],
                             "work_id": work_id, "stage": task["stage"], "message": task["message"],
                             "binding_revision": task.get("binding_revision"), "invocation_id": task.get("invocation_id"),
                             "input_signature": task.get("input_signature"), "evidence": result.get("evidence", [task.get("result_path", "")]),
                             "traceback": result.get("traceback", ""), "owner_action_required": result.get("owner_action_required", False),
                             **{key: result[key] for key in ("reason_class", "limit", "retry_after_active_work", "external_dependency") if key in result}}
                    self._event(work_id, event)
                    if success:
                        with self.run.record_lock:
                            for issue in self.run.issues:
                                if issue.get("work_id") == work_id and not issue.get("resolved_utc"):
                                    issue.update(resolved_utc=utc_now(), resolution="Checked task completed; durable receipt retained.")
                            self.run.last_progress_utc = utc_now()
                        if on_complete is not None:
                            extra = on_complete(task, result) or []
                            if extra:
                                self.add_tasks(extra)
                                selected.update(item["work_id"] for item in extra)
                    self.run.publish_requested.set()
                self._drain_events()
                self._repair_outcomes()
                completed = {work_id for work_id, task in self.tasks.items() if task.get("state") in SUCCESS}
                remaining_memory = self.run.memory.snapshot().get("unreserved_bytes", 0)
                with self.lock:
                    for task in self.tasks.values():
                        if task.get("capacity_wait") and self.run.memory.desired_task("task:" + task["work_id"],
                                task.get("memory_estimate_bytes")) <= remaining_memory:
                            task.update(state="pending", capacity_wait=False)
                waiting = [self.tasks[work_id] for work_id in selected if self.tasks[work_id].get("state") == "pending"]
                ready = [task for task in waiting if set(task.get("depends_on", [])) <= completed
                         and task.get("available_after_epoch", 0) <= time.time()]
                active = [self.tasks[work_id] for work_id in running.values()]
                decision = self._policy(ready, active)
                requested = self.run.args.max_workers if self.run.args.workers == "auto" else self.run.args.workers
                maximum = min(self.run.args.max_workers, requested, int(decision.get("max_parallel_tasks", requested)))
                preferred = {work_id: index for index, work_id in enumerate(decision.get("preferred_order", []))}
                ready.sort(key=lambda task: (preferred.get(task["work_id"], len(preferred)), task["work_id"]))
                self.idle_reasons = []
                if self.run.owner_paused:
                    self.idle_reasons.append("Owner pause: current work may checkpoint; new admissions are paused.")
                else:
                    for task in ready:
                        if len(running) >= maximum:
                            break
                        work_id = task["work_id"]
                        key = "task:" + work_id
                        memory_decision = decision.get("initial_memory_bytes")
                        if isinstance(memory_decision, dict):
                            memory_decision = memory_decision.get(work_id)
                        requested_memory = task.get("memory_estimate_bytes") or memory_decision
                        allowance = self.run.memory.reserve_task(key, requested=requested_memory)
                        if allowance is None:
                            self.idle_reasons.append("Working-memory admission is waiting for " + work_id)
                            if not running and not self.run.memory.snapshot().get("active_reservations"):
                                self._event(work_id, {"kind": "failure", "state": "failed",
                                    "message": "No ready job fits the currently available working memory; assess smaller batches or release avoidable memory.",
                                    "evidence": [str(self.run.memory.path)],
                                    "input_signature": task.get("input_signature"),
                                    "binding_revision": task.get("retry_revision", task.get("binding_revision"))})
                                with self.lock:
                                    task.update(state="blocked", message="Waiting for a smaller working set or available host memory.",
                                                capacity_wait=True)
                            continue
                        binding = self._binding(task)
                        self.mark_instruction_application(binding["revision"])
                        with self.lock:
                            task.pop("restart_requested", None)
                            task.pop("last_failure_message", None)
                            task.update(state="running", binding_revision=binding["revision"], invocation_id=uuid.uuid4().hex,
                                        started_utc=utc_now(), last_progress_utc=utc_now(), memory_allowance_bytes=allowance,
                                        diagnostic_seconds=decision.get("diagnostic_seconds", self.run.args.worker_stall_seconds),
                                        _started_monotonic=time.monotonic())
                        if self.run.repair_supervisor is not None:
                            self.run.repair_supervisor.work_dispatched(task)
                        self.cancel_events[work_id] = threading.Event()
                        self._progress(work_id, "Starting " + task["operation"], {})
                        running[executor.submit(self._run_one, dict(task), allowance, binding, key)] = work_id
                if not ready and not running:
                    self.idle_reasons.append("No independent ready jobs remain; unresolved work is with the agent or its recorded dependency.")
                if running and len(running) < maximum and not ready:
                    self.idle_reasons.append("All currently ready independent jobs are running.")
                self._save()
                unfinished = [self.tasks[work_id] for work_id in selected if self.tasks[work_id].get("state") not in SUCCESS]
                if not unfinished:
                    self._save(force=True)
                    return {work_id: self.results.get(work_id) for work_id in selected}
                if not running and not ready:
                    agent = self.agent_snapshot()
                    active_agent = bool(agent.get("running") or agent.get("queued") or agent.get("pending") or agent.get("queued_events")
                                        or agent.get("state") in {"running", "repairing", "queued", "reviewing", "continuing"})
                    deferred_ready = any(set(task.get("depends_on", [])) <= completed
                                         and task.get("available_after_epoch", 0) > time.time() for task in waiting)
                    if not active_agent and not deferred_ready:
                        self._save(force=True)
                        return {work_id: self.results.get(work_id) for work_id in selected}
                self.run.stop_event.wait(.1)
            for work_id in running.values():
                self.cancel_events[work_id].set()
            raise InterruptedError("Census workflow stopped; successful task receipts are retained.")

    def phase(self, function, stage, context=None):
        task = self._phase_task(function, stage, context)
        task["accept_partial_result"] = function == "finalize_analysis"
        results = self.run_tasks([task])
        result = results.get(task["work_id"])
        if result is None or (result.get("state") not in SUCCESS | {"prepared", "ready"}
                              and not (task["accept_partial_result"] and result.get("stage_results"))):
            raise RuntimeError((result or {}).get("message", "Analysis phase needs its recorded repair: " + function))
        return result

    def run_analysis(self):
        self.analysis_iteration += 1
        prepared = self.phase("prepare_analysis", "C")
        self.seed_path = str(prepared["seed_path"])
        self.measurement_manifest = prepared.get("measurement_manifest_path")
        self.run.register_outputs({"output_paths": prepared.get("early_overview_output_paths", prepared.get("output_paths", []))})
        self.run.publish_requested.set()
        self._measurement_status(force=True, recover=True)
        tasks = [*prepared.get("measurement_tasks", []), *prepared.get("catalog_tasks", [])]
        metadata_ids = {task["work_id"] for task in tasks if task.get("stage") == "C"}
        metadata_finalize = self._phase_task("finalize_metadata_checkpoint", "C")
        metadata_finalize["accept_partial_result"] = True
        metadata_finalize["depends_on"] = sorted(metadata_ids)
        tasks.append(metadata_finalize)

        def completed(task, result):
            if task["work_id"] == metadata_finalize["work_id"]:
                self.run.register_outputs(result)
                if all(source.get("profile_complete") for source in self.run.sources.values()):
                    if "C" not in self.run.stages_finished:
                        self.run.stages_finished.append("C")
                self.run.publish_requested.set()
            return []

        self.run_tasks(tasks, on_complete=completed)
        catalogs = self.phase("prepare_catalog_jobs", "F")
        self.run_tasks(catalogs.get("catalog_tasks", []))
        result = self.phase("finalize_analysis", "F")
        return result

    def _measurement_status(self, force=False, recover=False):
        if not self.measurement_manifest or (not force and time.monotonic() - self.last_measurement_status < 5):
            return
        from substancenet_census_measurements import measurement_snapshot, recover_measurement_jobs
        value = recover_measurement_jobs(self.measurement_manifest) if recover else measurement_snapshot(self.measurement_manifest)
        with self.run.record_lock:
            self.run.probe_allowance = {**value.get("configuration", {}), **{key: item for key, item in value.items() if key != "pending"}}
        self.last_measurement_status = time.monotonic()

    def close(self):
        if self.closed:
            return
        for event in self.cancel_events.values():
            event.set()
        if self.pump is not None:
            self.pump.close(wait=True)
        self._save(force=True)
        self.closed = True
