"""Focused workflow admission, repair-overlap and resume regressions."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from substancenet_census_process import WorkerMemoryPressure
from substancenet_census_workflow import CensusWorkflowCoordinator


MIB = 1024 ** 2


class FakeMemory:
    def __init__(self, root):
        self.path = root / "memory.json"
        self.reservations, self.learned = {}, {}

    def maximum(self):
        return 4096 * MIB

    def desired_task(self, key, requested=None):
        return max(requested or 512 * MIB, self.learned.get(key, 0))

    def reserve_task(self, key, requested=None):
        self.reservations[key] = self.desired_task(key, requested)
        return self.reservations[key]

    def allowance(self, key):
        return self.reservations[key]

    def release(self, key, memory_failure=False, completed=False):
        allowance = self.reservations.pop(key)
        if memory_failure:
            self.learned[key] = 2 * allowance

    def observe(self, key, value):
        pass

    def pressure(self, key, value):
        return None

    def snapshot(self):
        return {"active_reservations": dict(self.reservations), "unreserved_bytes": self.maximum()}


class FakeSupervisor:
    def __init__(self):
        self.revision = "original"
        self.repairs, self.dispatched, self.finished = [], [], []
        self.on_repair = None

    def task_binding(self, module, function):
        return {"revision": self.revision, "module": module, "function": function, "directory": ".", "files": {}}

    def scheduling_decision(self, context):
        return {"max_parallel_tasks": context["settings"]["max_workers"], "policy_revision": self.revision,
                "preferred_order": [task["work_id"] for task in context["ready"]]}

    def work_dispatched(self, work):
        self.dispatched.append(dict(work))

    def after_work(self, event):
        self.finished.append(dict(event))

    def knows_revision(self, revision):
        return revision == self.revision

    def repair_work(self, events):
        self.repairs.append(events)
        if self.on_repair:
            return self.on_repair(events)
        return {"state": "blocked", "message": "Test dependency", "owner_action_required": False}


class FakeRun:
    def __init__(self, root, supervisor=None):
        self.workspace = self.repository = root
        self.args = SimpleNamespace(workers="auto", max_workers=2, worker_stall_seconds=300)
        self.owner_control_snapshot = {"revision": "owner-1", "settings": {"max_workers": 2, "workers": "auto"}}
        self.current_instructions = ""
        self.owner_paused = False
        self.memory = FakeMemory(root)
        self.repair_supervisor = supervisor
        if supervisor:
            supervisor.run = self
        self.record_lock = threading.RLock()
        self.workflow_work = {}
        self.profile_budget = None
        self.issues, self.questions, self.logs, self.instruction_reviews = [], [], [], []
        self.publish_requested, self.control_changed, self.stop_event = threading.Event(), threading.Event(), threading.Event()
        self.stage = "E"
        self.controls = SimpleNamespace(summary=lambda: {}, acknowledge_instruction_review=lambda *args: self.instruction_reviews.append(args))
        self.probe_configuration = {"max_bytes": 100, "max_samples": 2, "max_seconds": 5, "reserve_bytes": 0}

    def cancelled(self):
        return self.stop_event.is_set()

    def runtime_import_paths(self):
        return []

    def run_context(self):
        return {"probe_configuration": dict(self.probe_configuration), "source_receipt_revisions": []}

    def logger(self, event, **details):
        self.logs.append((event, details))

    def record_issue(self, kind, message, **details):
        self.issues.append({"kind": kind, "message": message, **details})

    def ask_for_dependency(self, *args):
        self.questions.append(args)

    def base_binding(self, module, function):
        return {"revision": "base", "module": module, "function": function, "directory": ".", "files": {}}


def descriptor(work_id, **extra):
    return {"work_id": work_id, "input_signature": work_id + "-inputs", "stage": "E", "operation": work_id,
            "module": "fixture_worker", "function": "run", "task_argument": work_id, "state": "pending", **extra}


def wait_until(predicate, seconds=5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(.01)
    return False


class WorkflowTests(unittest.TestCase):
    def test_repair_starts_during_independent_work_and_activation_race_retries_only_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            supervisor = FakeSupervisor()
            run = FakeRun(Path(directory), supervisor)
            coordinator = CensusWorkflowCoordinator(run)
            slow_started, release_slow, review_started, release_review = (threading.Event() for _ in range(4))
            calls = Counter()
            def repair(events):
                review_started.set()
                self.assertTrue(release_review.wait(5))
                supervisor.revision = "checked"
                return {"state": "activated", "revision": "checked", "message": "Checked fixture correction"}
            supervisor.on_repair = repair
            def execute(request, budget, emit, cancelled, *args, event_callback=None, **kwargs):
                work_id = request["task"]["work_id"]
                calls[work_id] += 1
                if work_id == "slow":
                    slow_started.set()
                    self.assertTrue(release_slow.wait(5))
                    return {"task_result": {"state": "completed"}}
                if request["binding"]["revision"] == "original":
                    self.assertTrue(slow_started.wait(5))
                    event_callback({"kind": "failure", "message": "Reader fixture needs correction", "evidence": []})
                    self.assertTrue(wait_until(lambda: coordinator.tasks[work_id].get("restart_requested")))
                    # The worker already committed its failure before activation;
                    # cancellation cannot retroactively change that return value.
                    return {"task_result": {"state": "failed", "reason": "Reader fixture needs correction"}}
                return {"task_result": {"state": "completed"}}
            jobs = [descriptor("failed"), descriptor("slow")]
            try:
                with patch("substancenet_census_workflow.execute_worker", side_effect=execute), ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(coordinator.run_tasks, jobs)
                    self.assertTrue(review_started.wait(5))
                    self.assertEqual(coordinator.tasks["slow"]["state"], "running")
                    self.assertFalse(future.done())
                    release_review.set()
                    self.assertTrue(wait_until(lambda: calls["failed"] >= 2))
                    release_slow.set()
                    results = future.result(5)
                    self.assertEqual({result["state"] for result in results.values()}, {"completed"})
                    self.assertEqual(calls, {"failed": 2, "slow": 1})
                    # A fresh planner confirms both receipts; neither runs again.
                    coordinator.run_tasks([{**job, "state": "completed"} for job in jobs])
                    self.assertEqual(calls, {"failed": 2, "slow": 1})
                self.assertEqual(len(supervisor.repairs), 1)
            finally:
                release_review.set()
                release_slow.set()
                run.stop_event.set()
                coordinator.close()

    def test_memory_retries_use_learned_grant_without_software_repair(self):
        with tempfile.TemporaryDirectory() as directory:
            supervisor = FakeSupervisor()
            run = FakeRun(Path(directory), supervisor)
            coordinator = CensusWorkflowCoordinator(run)
            allowances = []
            def execute(request, *args, **kwargs):
                allowances.append(request["memory_allowance_bytes"])
                if len(allowances) == 1:
                    raise WorkerMemoryPressure("fixture requires a larger grant")
                return {"task_result": {"state": "completed"}}
            try:
                with patch("substancenet_census_workflow.execute_worker", side_effect=execute):
                    result = coordinator.run_tasks([descriptor("memory")])
                self.assertEqual(result["memory"]["state"], "completed")
                self.assertEqual(allowances, [512 * MIB, 1024 * MIB])
                self.assertFalse(supervisor.repairs)
                self.assertFalse(run.memory.reservations)
            finally:
                coordinator.close()

    def test_transient_lease_wait_retries_once_without_agent_calls(self):
        with tempfile.TemporaryDirectory() as directory:
            supervisor = FakeSupervisor()
            run = FakeRun(Path(directory), supervisor)
            coordinator = CensusWorkflowCoordinator(run)
            lease_active, release_lease, blocked_seen = (threading.Event() for _ in range(3))
            calls = Counter()
            def execute(request, budget, emit, cancelled, *args, event_callback=None, **kwargs):
                work_id = request["task"]["work_id"]
                calls[work_id] += 1
                if work_id == "lease-holder":
                    lease_active.set()
                    self.assertTrue(release_lease.wait(5))
                    lease_active.clear()
                    return {"task_result": {"state": "completed"}}
                if calls[work_id] == 1:
                    self.assertTrue(lease_active.wait(5))
                    blocked = {"state": "blocked", "reason": "Temporary disk lease is active",
                               "reason_class": "temporary_disk", "retry_after_active_work": True}
                    event_callback({"kind": "blocked", **blocked})
                    blocked_seen.set()
                    return {"task_result": blocked}
                self.assertFalse(lease_active.is_set())
                return {"task_result": {"state": "completed"}}
            try:
                with patch("substancenet_census_workflow.execute_worker", side_effect=execute), ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(coordinator.run_tasks, [descriptor("lease-holder"), descriptor("lease-waiter")])
                    self.assertTrue(blocked_seen.wait(5))
                    self.assertFalse(supervisor.repairs)
                    release_lease.set()
                    results = future.result(5)
                self.assertEqual({result["state"] for result in results.values()}, {"completed"})
                self.assertEqual(calls, {"lease-holder": 1, "lease-waiter": 2})
                self.assertFalse(supervisor.repairs)
                self.assertFalse(run.issues)
            finally:
                release_lease.set()
                run.stop_event.set()
                coordinator.close()

    def test_planner_invalidates_missing_output_with_same_input_signature(self):
        with tempfile.TemporaryDirectory() as directory:
            run = FakeRun(Path(directory))
            coordinator = CensusWorkflowCoordinator(run)
            try:
                job = descriptor("catalog")
                coordinator.add_tasks([job])
                coordinator.tasks["catalog"]["state"] = "completed"
                coordinator.results["catalog"] = {"state": "completed", "old_output": True}
                coordinator.add_tasks([{**job, "state": "pending", "reason": "Durable output validation failed"}])
                self.assertEqual(coordinator.tasks["catalog"]["state"], "pending")
                self.assertNotIn("catalog", coordinator.results)
            finally:
                coordinator.close()

    def test_numeric_controls_reconfigure_budget_and_prose_is_queued_once(self):
        with tempfile.TemporaryDirectory() as directory:
            run = FakeRun(Path(directory))
            coordinator = CensusWorkflowCoordinator(run)
            events = []
            coordinator.pump = SimpleNamespace(submit=lambda event: events.append(event), close=lambda wait=True: None)
            coordinator.measurement_manifest = str(Path(directory) / "measurements.json")
            coordinator.add_tasks([descriptor("failed"), descriptor("completed")])
            coordinator.tasks["failed"]["state"] = "failed"
            coordinator.tasks["completed"]["state"] = "completed"
            controls = {"revision": "owner-2", "planning_revision": "prose-1", "planning_instructions": "Prioritize unfinished native coverage."}
            try:
                with patch("substancenet_census_measurements.reconfigure_measurement_budget") as reconfigure:
                    coordinator.apply_controls(controls)
                    coordinator.apply_controls(controls)
                    coordinator.apply_controls({**controls, "revision": "owner-3"})
                self.assertEqual(reconfigure.call_args.args, (coordinator.measurement_manifest, run.probe_configuration))
                self.assertEqual(coordinator.tasks["failed"]["state"], "pending")
                self.assertEqual(coordinator.tasks["completed"]["state"], "completed")
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0]["kind"], "owner_instruction")
                self.assertEqual(events[0]["instructions_revision"], "prose-1")
            finally:
                coordinator.close()

    def test_existing_policy_is_not_claimed_to_apply_unreviewed_owner_prose(self):
        with tempfile.TemporaryDirectory() as directory:
            supervisor = FakeSupervisor()
            run = FakeRun(Path(directory), supervisor)
            coordinator = CensusWorkflowCoordinator(run)
            entered, release = threading.Event(), threading.Event()
            def repair(events):
                entered.set()
                self.assertTrue(release.wait(5))
                return {"state": "reviewed", "instructions_revision": "new-prose", "message": "No code change required"}
            supervisor.on_repair = repair
            try:
                coordinator.apply_controls({"revision": "owner-2", "planning_revision": "new-prose",
                                            "planning_instructions": "Prioritize the unresolved schema groups."})
                self.assertTrue(entered.wait(5))
                coordinator._policy([], [])
                request = coordinator.agent_snapshot()["owner_requests"]["new-prose"]
                self.assertIn(request["state"], {"requested", "under_review"})
                self.assertNotIn("in_effect_utc", request)
            finally:
                release.set()
                coordinator.close()


if __name__ == "__main__":
    unittest.main()
