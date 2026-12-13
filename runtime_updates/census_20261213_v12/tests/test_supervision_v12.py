"""Workflow event, checked-policy and shared-memory regression tests."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest

from substancenet_census_memory import CensusMemoryCoordinator, MIB
from substancenet_census_process import execute_worker
from substancenet_census_repair import (CensusRepairSupervisor, REPAIR_MODULES, POLICY_NAME,
    _bundle_digest, _guarded_argv, _policy_function, _source_contract, _validated_policy_decision)
from substancenet_census_supervision import CensusRepairPump


def await_condition(condition, seconds=3):
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        time.sleep(.01)
    if not condition():
        raise AssertionError("Expected asynchronous condition did not occur")


class RepairFixture:
    def __init__(self):
        self.calls, self.completions, self.dispatched = [], [], []
        self.entered, self.release, self.finished = threading.Event(), threading.Event(), threading.Event()
        self.run = SimpleNamespace(args=SimpleNamespace(worker_stall_seconds=300))
        self.result_revision = "checked"

    def repair_work(self, events):
        self.calls.append(events)
        self.entered.set()
        if not self.release.wait(3):
            raise AssertionError("Test repair did not receive release")
        self.finished.set()
        return {"state": "activated", "work_ids": [event["work_id"] for event in events],
                "revision": self.result_revision, "message": "Checked correction ready", "owner_action_required": False,
                "instructions_revision": events[0].get("instructions_revision"), "continuation_pending": False}

    def knows_revision(self, revision):
        return revision == self.result_revision

    def after_work(self, work):
        self.completions.append(work)

    def work_dispatched(self, work):
        self.dispatched.append(work)


class AsynchronousWorkflowTests(unittest.TestCase):
    def failure(self, identity="group-1", invocation="old"):
        return {"kind": "failure", "work_id": identity, "input_signature": "inputs", "stage": "E",
                "message": "ValueError: unsupported native cell encoding", "binding_revision": "base", "invocation_id": invocation}

    def test_failures_are_repaired_while_an_independent_real_worker_progresses(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            helper = root / "fixture_worker.py"
            helper.write_text("""import time
def execute_task(task, emit, cancelled):
    if task['fail']:
        emit('ValueError: unsupported native cell encoding', event={'kind':'failure'})
        return {'state':'failed', 'reason':'unsupported native cell encoding'}
    for count in range(10):
        emit('writing independent catalog', done=count+1, total=10, unit='records')
        time.sleep(.06)
    return {'state':'complete', 'records':10}
""")
            fixture = RepairFixture()
            pump = CensusRepairPump(fixture, root / "agent.json")
            binding = {"directory": str(root), "module": "fixture_worker", "function": "execute_task", "revision": "base",
                       "files": {helper.name: hashlib.sha256(helper.read_bytes()).hexdigest()}}
            progress_after_repair = []
            def run(identity, fail):
                request = {"kind": "task", "binding": binding, "task": {"work_id": identity, "input_signature": "inputs",
                    "stage": "E" if fail else "F", "operation": "fixture task", "invocation_id": identity},
                    "task_argument": {"fail": fail}, "task_result_path": str(root / (identity + ".json")),
                    "control_directory": str(root / identity), "memory_allowance_bytes": 512*MIB,
                    "memory_maximum_bytes": 1024*MIB, "started_monotonic": time.monotonic()}
                def progress(message, **details):
                    if not fail and details.get("done", 0) >= 2 and fixture.entered.is_set():
                        fixture.release.set()
                    if not fail and fixture.finished.is_set():
                        progress_after_repair.append(details.get("done"))
                return execute_worker(request, None, progress, lambda: False, event_callback=pump.submit)
            try:
                with ThreadPoolExecutor(max_workers=2) as executor:
                    failed = executor.submit(run, "failed-group", True)
                    healthy = executor.submit(run, "healthy-catalog", False)
                    self.assertEqual(failed.result(timeout=5)["task_result"]["state"], "failed")
                    self.assertEqual(healthy.result(timeout=5)["task_result"]["records"], 10)
                await_condition(lambda: bool(pump.snapshot()["active_work_ids"]) is False)
                self.assertTrue(progress_after_repair)
                self.assertEqual(len(fixture.calls), 1)
                self.assertEqual(pump.poll()[0]["work_ids"], ["failed-group"])
                self.assertEqual(json.loads((root / "healthy-catalog.json").read_text())["records"], 10)
            finally:
                fixture.release.set()
                pump.close()

    def test_shared_cause_arriving_during_repair_reuses_one_checked_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = RepairFixture()
            pump = CensusRepairPump(fixture, Path(directory) / "agent.json")
            try:
                self.assertTrue(pump.submit(self.failure()))
                await_condition(fixture.entered.is_set)
                self.assertFalse(pump.submit(self.failure()))
                self.assertTrue(pump.submit(self.failure("group-2")))
                fixture.release.set()
                await_condition(lambda: not pump.snapshot()["active_work_ids"] and fixture.finished.is_set())
                self.assertEqual(pump.poll()[0]["work_ids"], ["group-1", "group-2"])
                self.assertEqual(len(fixture.calls), 1)
                pump.submit(self.failure("group-3"))
                self.assertEqual(pump.poll()[0]["work_ids"], ["group-3"])
                self.assertEqual(len(fixture.calls), 1)
            finally:
                fixture.release.set()
                pump.close()

    def test_owner_review_does_not_claim_in_effect_before_application(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = RepairFixture()
            pump = CensusRepairPump(fixture, Path(directory) / "agent.json")
            try:
                pump.submit({"kind": "owner_instruction", "work_id": "workflow-policy", "stage": "workflow",
                             "instructions_revision": "owner-2", "message": "Prioritize the remaining storage estimates."})
                await_condition(fixture.entered.is_set)
                self.assertEqual(pump.snapshot()["owner_requests"]["owner-2"]["state"], "under_review")
                fixture.release.set()
                await_condition(lambda: pump.snapshot()["owner_requests"]["owner-2"]["state"] == "ready_for_application")
                outcome = pump.poll()[0]
                self.assertEqual(outcome["instructions_revision"], "owner-2")
                pump.mark_applied("owner-2", "checked")
                self.assertEqual(pump.snapshot()["owner_requests"]["owner-2"]["state"], "applied")
                pump.mark_applied("owner-2", "checked", in_effect=True)
                self.assertEqual(pump.snapshot()["owner_requests"]["owner-2"]["state"], "in_effect")
            finally:
                fixture.release.set()
                pump.close()

    def test_analysis_throughput_is_actionable_and_unchanged_evidence_is_deduplicated(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = RepairFixture()
            pump = CensusRepairPump(fixture, Path(directory) / "agent.json")
            old = (datetime.now(timezone.utc) - timedelta(seconds=650)).isoformat()
            work = {"work_id": "catalog-fields", "stage": "F", "operation": "write catalog", "state": "running",
                    "started_utc": old, "last_progress_utc": datetime.now(timezone.utc).isoformat(),
                    "binding_revision": "base", "invocation_id": "one", "done": 5, "total": 100, "unit": "records",
                    "cpu_seconds": 600, "input_signature": "inputs"}
            try:
                pump.observe(work)
                await_condition(fixture.entered.is_set)
                pump.observe(work)
                self.assertEqual(len(fixture.calls), 1)
                self.assertEqual(fixture.calls[0][0]["kind"], "throughput")
                fixture.release.set()
            finally:
                fixture.release.set()
                pump.close()

    def test_superseded_invocation_cannot_restart_current_checked_work(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = RepairFixture()
            pump = CensusRepairPump(fixture, Path(directory) / "agent.json")
            try:
                pump.observe({"work_id": "group-1", "state": "running", "binding_revision": "checked", "invocation_id": "new"})
                self.assertFalse(pump.submit(self.failure(invocation="old")))
                self.assertFalse(fixture.calls)
            finally:
                fixture.release.set()
                pump.close()

    def test_resource_constraints_are_reviewed_without_retrying_transient_or_owner_waits(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = RepairFixture()
            fixture.release.set()
            pump = CensusRepairPump(fixture, Path(directory) / "agent.json")
            blocked = {"kind": "blocked", "work_id": "sample", "stage": "E", "input_signature": "inputs",
                       "reason": "Temporary space unavailable", "reason_class": "temporary_disk"}
            try:
                self.assertFalse(pump.submit({**blocked, "retry_after_active_work": True}))
                self.assertFalse(pump.submit({**blocked, "owner_action_required": True}))
                self.assertTrue(pump.submit(blocked))
                await_condition(lambda: bool(fixture.calls))
                self.assertEqual(fixture.calls[0][0]["kind"], "constraint")
                self.assertEqual(fixture.calls[0][0]["message"], blocked["reason"])
                self.assertIn("do not raise limits", fixture.calls[0][0]["allowed_response"])
                self.assertFalse(pump.submit(blocked))
            finally:
                pump.close()

    def test_owner_numeric_revision_reopens_a_previously_reviewed_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = RepairFixture()
            def reviewed(events):
                fixture.calls.append(events)
                return {"state": "reviewed", "work_ids": [event["work_id"] for event in events],
                        "message": "Development disabled by owner setting"}
            fixture.repair_work = reviewed
            pump = CensusRepairPump(fixture, Path(directory) / "agent.json")
            try:
                first = {**self.failure(), "owner_control_revision": "one"}
                pump.submit(first)
                await_condition(lambda: len(fixture.calls) == 1 and not pump.snapshot()["active_work_ids"])
                self.assertFalse(pump.submit(first))
                self.assertTrue(pump.submit({**first, "owner_control_revision": "two"}))
                await_condition(lambda: len(fixture.calls) == 2)
            finally:
                pump.close()


class PolicyAndAdmissionTests(unittest.TestCase):
    def test_policy_cannot_expand_owner_parallelism_or_drop_ready_work(self):
        context = {"settings": {"max_workers": 3, "workers": "auto", "worker_stall_seconds": 300},
                   "ready": [{"work_id": "one"}, {"work_id": "two"}]}
        value = _validated_policy_decision({"max_parallel_tasks": 100, "preferred_order": ["two"]}, context)
        self.assertEqual(value["max_parallel_tasks"], 3)
        self.assertEqual(value["preferred_order"], ["two", "one"])
        with self.assertRaises(ValueError):
            _validated_policy_decision({"budget_usd": 100000}, context)
        with self.assertRaises(ValueError):
            _policy_function(b"import os\ndef decide(context):\n return {}\n")

    def test_invalid_checked_policy_falls_back_without_stopping_work(self):
        runtime = Path(__file__).resolve().parent.parent
        supervisor = CensusRepairSupervisor.__new__(CensusRepairSupervisor)
        supervisor._lock = threading.RLock()
        supervisor.base_bundle = {POLICY_NAME: (runtime / POLICY_NAME).read_bytes()}
        supervisor.base_sha256 = "base"
        supervisor._policy_active = {"sha256": "bad", "bundle": {POLICY_NAME: b"def decide(context):\n return {'max_parallel_tasks': 0}\n"}}
        supervisor._policy_cache, supervisor._policy_issue = {}, None
        supervisor.run = SimpleNamespace(logger=lambda *args, **kwargs: None)
        result = supervisor.scheduling_decision({"settings": {"max_workers": 2}, "ready": [{"work_id": "one"}]})
        self.assertEqual(result["max_parallel_tasks"], 2)
        self.assertEqual(result["preferred_order"], ["one"])
        self.assertEqual(result["rejected_policy_revision"], "bad")

    def test_task_reservation_uses_learned_need_without_claiming_all_host_ram(self):
        with tempfile.TemporaryDirectory() as directory:
            capacity = {"memory_total_bytes": 8 * 1024*MIB, "memory_available_bytes": 7 * 1024*MIB}
            memory = CensusMemoryCoordinator(lambda: capacity, Path(directory) / "memory.json", 8)
            initial = memory.reserve_task("E:group-one")
            self.assertEqual(initial, 512*MIB)
            self.assertGreater(memory.snapshot()["unreserved_bytes"], 5 * 1024*MIB)
            memory.observe("E:group-one", {"resident_bytes": 500*MIB})
            memory.release("E:group-one", completed=True)
            learned = memory.reserve_task("E:group-one")
            self.assertEqual(learned, 650*MIB)
            self.assertIsNotNone(memory.reserve_task("F:catalog-two"))

    def test_repair_shell_keeps_ready_capacity_and_grows_inside_its_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            capacity = {"memory_total_bytes": 8 * 1024*MIB, "memory_available_bytes": 7 * 1024*MIB}
            memory = CensusMemoryCoordinator(lambda: capacity, Path(directory) / "memory.json", 8)
            allowance = memory.repair_allowance()
            try:
                self.assertEqual(allowance["resident_budget_bytes"], 512*MIB)
                self.assertIsNotNone(memory.reserve_task("F:independent-catalog"))
                command = [sys.executable, "-c", "import time\nblocks=[]\nfor i in range(12):\n blocks.append(bytearray(48*1024*1024)); time.sleep(.075)\nprint(len(blocks))"]
                result = subprocess.run(_guarded_argv(command, allowance), capture_output=True, text=True, timeout=8)
                allowance["completed"] = result.returncode == 0
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "12")
                self.assertGreater(allowance["resident_budget_bytes"], 512*MIB)
                self.assertGreater(memory.snapshot()["unreserved_bytes"], 4 * 1024*MIB)
            finally:
                memory.release_repair(allowance)
                memory.release("F:independent-catalog", completed=True)
            self.assertIn("repair:shell", memory.history)
            self.assertFalse(any(key.startswith("repair:") and key != "repair:shell" for key in memory.history))

    def test_repair_shell_remains_subject_to_real_host_pressure(self):
        with tempfile.TemporaryDirectory() as directory:
            capacity = {"memory_total_bytes": 8 * 1024*MIB, "memory_available_bytes": 7 * 1024*MIB}
            memory = CensusMemoryCoordinator(lambda: capacity, Path(directory) / "memory.json", 8)
            allowance = memory.repair_allowance()
            key = allowance["reservation_key"]
            try:
                observation = {"resident_bytes": 450*MIB, "peak_resident_bytes": 450*MIB}
                memory.observe(key, observation)
                capacity["memory_available_bytes"] = memory.headroom - 1
                memory._capacity(force=True)
                self.assertIn("host memory", memory.pressure(key, observation))
                allowance["memory_failure"] = True
            finally:
                memory.release_repair(allowance)
            self.assertEqual(memory.history["repair:shell"]["memory_yields"], 1)
            self.assertGreater(memory.history["repair:shell"]["next_allowance_bytes"], 512*MIB)

    def test_publication_is_checked_editable_and_retains_constructor_controls(self):
        runtime = Path(__file__).resolve().parent.parent
        supervisor = CensusRepairSupervisor.__new__(CensusRepairSupervisor)
        supervisor._lock, supervisor._modules = threading.RLock(), {}
        supervisor._analysis_active = None
        supervisor.repository = runtime
        supervisor.base_path = runtime / "substancenet_census_inventory.py"
        supervisor.base_bundle = {name: (runtime / name).read_bytes() for name in REPAIR_MODULES}
        supervisor.base_sha256 = _bundle_digest(supervisor.base_bundle)
        self.assertIn("substancenet_census_publication.py", REPAIR_MODULES)
        self.assertIn("substancenet_census_sync.py", REPAIR_MODULES)
        _source_contract(supervisor.base_bundle["substancenet_census_publication.py"], "substancenet_census_publication.py")
        publication = supervisor.load_checked_class("substancenet_census_publication", "CensusPublication")
        with tempfile.TemporaryDirectory() as directory:
            stop = threading.Event()
            instance = publication(directory, directory, lambda *args, **kwargs: None, "fixture", enabled=False,
                                   publish_every=1, deadline=123, stop_event=stop)
            self.assertFalse(instance.enabled)
            self.assertIs(instance.stop_event, stop)
            self.assertEqual(instance.deadline, 123)
            self.assertEqual(instance.snapshot_name, "fixture")
            self.assertEqual(instance.authorized_documents, {})


if __name__ == "__main__":
    unittest.main()
