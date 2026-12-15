"""Focused regressions for the live ACS memory/retry failures."""
import json
import hashlib
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from substancenet_census_memory import CensusMemoryCoordinator, MIB
from substancenet_census_process import _grow_worker_memory_limit, execute_worker
from substancenet_census_repair import CensusRepairSupervisor, REPAIR_MODULES, _bundle_digest
from substancenet_execution_census import CensusRun


GIB = 1024 * MIB


class InstalledHelperBindingTests(unittest.TestCase):
    def test_installed_acs_archive_helper_is_bound_editable_and_changes_revision(self):
        helper = "substancenet_census_worker_acs_archives.py"
        self.assertIn(helper, REPAIR_MODULES)
        runtime = Path(__file__).resolve().parent.parent
        supervisor = CensusRepairSupervisor.__new__(CensusRepairSupervisor)
        supervisor.base_path = runtime / "substancenet_census_inventory.py"
        supervisor.base_bundle = {name: (runtime / name).read_bytes() for name in REPAIR_MODULES}
        supervisor.base_sha256 = _bundle_digest(supervisor.base_bundle)
        supervisor.repository = runtime
        supervisor.snapshot = "fixture"
        supervisor.run = SimpleNamespace(workspace=runtime, configuration={})
        supervisor._migration_candidates = []
        descriptor = supervisor._descriptor(None, "substancenet_census_inventory", "profile_source")
        direct = CensusRun.base_binding(CensusRun.__new__(CensusRun), "substancenet_census_inventory", "profile_source")
        expected_hash = hashlib.sha256(supervisor.base_bundle[helper]).hexdigest()
        self.assertEqual(descriptor["files"][helper], expected_hash)
        self.assertEqual(direct["files"][helper], expected_hash)
        self.assertEqual(direct["revision"], descriptor["revision"])
        context = supervisor._context([], {"cause_keys": []}, "B", supervisor.base_sha256, runtime)
        self.assertIn(helper, context["editable_files"])
        self.assertIn(str(runtime / helper), context["current_runtime_module_paths"])
        changed = {**supervisor.base_bundle, helper: supervisor.base_bundle[helper] + b"\n# revised archive reader\n"}
        self.assertNotEqual(_bundle_digest(changed), descriptor["revision"])


class MemoryAdmissionTests(unittest.TestCase):
    def coordinator(self, directory, available=7 * GIB):
        capacity = {"memory_total_bytes": 8 * GIB, "memory_available_bytes": available}
        memory = CensusMemoryCoordinator(lambda: capacity, Path(directory) / "memory.json", 8)
        return memory, capacity

    def test_single_remaining_source_uses_idle_ram_with_host_reserves(self):
        with tempfile.TemporaryDirectory() as directory:
            memory, capacity = self.coordinator(directory)
            parallel = memory.desired("B:row-47", concurrency=8)
            singleton = memory.desired("B:row-47", concurrency=1)
            self.assertLess(parallel, GIB)
            self.assertGreater(singleton, 5 * GIB)
            self.assertLessEqual(singleton, capacity["memory_available_bytes"] - memory.headroom - memory.repair_reserve)
            self.assertEqual(memory.reserve("B:row-47", singleton), singleton)
            observed = {"resident_bytes": 1400 * MIB}
            memory.observe("B:row-47", observed)
            self.assertIsNone(memory.pressure("B:row-47", observed))

    def test_active_worker_borrows_only_unreserved_memory(self):
        with tempfile.TemporaryDirectory() as directory:
            memory, capacity = self.coordinator(directory, 6 * GIB)
            memory.reserve("B:row-47", GIB)
            memory.reserve("B:row-18", 2 * GIB)
            memory.observe("B:row-18", {"resident_bytes": 100 * MIB})
            observation = {"resident_bytes": 800 * MIB, "memory_maximum_bytes": 6 * GIB}
            memory.observe("B:row-47", observation)
            unreserved = memory.snapshot()["unreserved_bytes"]
            self.assertIsNone(memory.pressure("B:row-47", observation))
            self.assertGreater(memory.allowance("B:row-47"), GIB)
            self.assertLessEqual(memory.allowance("B:row-47") - GIB, unreserved)
            self.assertEqual(memory.allowance("B:row-18"), 2 * GIB)

    def test_other_reservations_cannot_be_borrowed(self):
        with tempfile.TemporaryDirectory() as directory:
            memory, capacity = self.coordinator(directory, 7 * GIB)
            memory.reserve("B:row-47", GIB)
            memory.reserve("B:row-18", 2 * GIB)
            memory.observe("B:row-18", {"resident_bytes": 100 * MIB})
            observation = {"resident_bytes": 950 * MIB}
            memory.observe("B:row-47", observation)
            capacity["memory_available_bytes"] = 2500 * MIB
            self.assertEqual(memory.snapshot()["unreserved_bytes"], 0)
            self.assertIn("no safe unreserved RAM", memory.pressure("B:row-47", observation))
            self.assertEqual(memory.allowance("B:row-47"), GIB)

    def test_actual_host_pressure_still_checkpoints_largest_worker(self):
        with tempfile.TemporaryDirectory() as directory:
            memory, capacity = self.coordinator(directory)
            memory.reserve("large", 2 * GIB)
            memory.reserve("small", GIB)
            memory.observe("large", {"resident_bytes": GIB})
            memory.observe("small", {"resident_bytes": 400 * MIB})
            capacity["memory_available_bytes"] = 500 * MIB
            self.assertIn("host memory fell below", memory.pressure("large", {"resident_bytes": GIB}))
            self.assertIsNone(memory.pressure("small", {"resident_bytes": 400 * MIB}))
            self.assertEqual(memory.allowance("large"), 2 * GIB)

    def test_provisional_report_can_use_existing_auxiliary_reserve(self):
        with tempfile.TemporaryDirectory() as directory:
            memory, capacity = self.coordinator(directory)
            source_allowance = memory.desired("B:row-47", concurrency=1)
            memory.reserve("B:row-47", source_allowance)
            self.assertEqual(memory.snapshot()["unreserved_bytes"], 0)
            overview_allowance = memory.reserve("overview:fixture", maintenance=True)
            self.assertEqual(overview_allowance, memory.repair_reserve)
            self.assertEqual(memory.allowance("B:row-47"), source_allowance)
            self.assertLessEqual(source_allowance + overview_allowance, capacity["memory_available_bytes"] - memory.headroom)
            memory.release("overview:fixture", memory_failure=True)
            self.assertIsNone(memory.reserve("overview:fixture", maintenance=True))

    def test_revision_history_survives_migration_and_cancellation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.json"
            first, second = "B:row-47:" + "a" * 64, "B:row-47:" + "b" * 64
            path.write_text(json.dumps({"version": 1, "operations": {
                first: {"next_allowance_bytes": 2 * GIB, "memory_yields": 2, "peak_resident_bytes": GIB},
                second: {"next_allowance_bytes": 4 * GIB, "memory_yields": 3, "peak_resident_bytes": 2 * GIB},
            }}))
            memory, _ = self.coordinator(directory)
            self.assertEqual(memory.desired("B:row-47", concurrency=8), 4 * GIB)
            self.assertEqual(memory.snapshot()["memory_yields"], 5)
            memory.reserve("B:row-47", 4 * GIB)
            memory.observe("B:row-47", {"resident_bytes": 128 * MIB})
            memory.release("B:row-47", completed=False)
            self.assertEqual(memory.desired("B:row-47", concurrency=8), 4 * GIB)
            saved = json.loads(path.read_text())
            self.assertEqual(set(saved["legacy_operations"]), {first, second})
            resumed, _ = self.coordinator(directory)
            self.assertEqual(resumed.snapshot()["memory_yields"], 5)
            self.assertEqual(resumed.history["B:row-47"]["consecutive_memory_yields"], 3)

    def test_source_memory_key_is_stable_across_checked_revisions(self):
        run = CensusRun.__new__(CensusRun)
        revisions = iter(("a" * 64, "b" * 64))
        run.repair_supervisor = SimpleNamespace(source_binding=lambda source, stage: {"revision": next(revisions)})
        run.memory = SimpleNamespace(desired=lambda key, **kwargs: GIB, reserve=lambda key, desired: desired)
        one = run.source_allocation({"row": 47}, "B", 1)
        two = run.source_allocation({"row": 47}, "B", 1)
        self.assertEqual(one["key"], two["key"])
        self.assertNotEqual(one["invocation_id"], two["invocation_id"])
        self.assertNotEqual(one["binding"], two["binding"])


class AddressSpaceGrowthTests(unittest.TestCase):
    @unittest.skipUnless(hasattr(resource, "prlimit"), "Linux process limit API required")
    def test_worker_protocol_applies_guarded_growth_without_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            helper = root / "fixture_worker.py"
            helper.write_text("""import time
def inspect(repository, snapshot, records, output, context, emit, cancelled):
    chunks = []
    for index in range(16):
        if cancelled():
            raise InterruptedError('fixture checkpoint')
        chunks.append(bytearray(8 * 1024**2))
        emit('fixture memory growth', done=index + 1, total=16, unit='blocks')
        time.sleep(.12)
    return {'retained_bytes': sum(map(len, chunks))}
""")
            memory = CensusMemoryCoordinator(lambda: {"memory_total_bytes": GIB, "memory_available_bytes": 800 * MIB},
                root / "memory.json", 8, headroom_bytes=64 * MIB, repair_reserve_bytes=32 * MIB)
            allowance = memory.reserve("fixture", 96 * MIB)
            request = {"kind": "analysis", "repository": str(root), "snapshot": "fixture",
                "control_directory": str(root / "control"), "output_directory": str(root / "output"),
                "analysis_receipt_path": str(root / "analysis.json"), "source_receipts": [], "run_context": {},
                "started_monotonic": time.monotonic(), "memory_allowance_bytes": allowance,
                "memory_maximum_bytes": 256 * MIB,
                "binding": {"directory": str(root), "module": "fixture_worker", "function": "inspect", "revision": "fixture",
                    "files": {helper.name: hashlib.sha256(helper.read_bytes()).hexdigest()}}}
            result = execute_worker(request, None, lambda *args, **kwargs: None, lambda: False,
                lambda value: memory.observe("fixture", value), lambda value: memory.pressure("fixture", value),
                lambda: memory.allowance("fixture"))
            self.assertEqual(result["state"], "complete")
            self.assertGreater(result["process"]["memory_allowance_bytes"], allowance)
            self.assertGreater(memory.observations["fixture"]["memory_grants"], 0)
            self.assertFalse(result["process"]["cancel_reason"])

    @unittest.skipUnless(hasattr(resource, "prlimit"), "Linux process limit API required")
    def test_admitted_grant_can_grow_live_child_with_finite_hard_limit(self):
        program = """import resource, sys
resource.setrlimit(resource.RLIMIT_AS, (64 * 1024**2, 128 * 1024**2))
print('ready', flush=True)
sys.stdin.readline()
value = bytearray(80 * 1024**2)
print(len(value), flush=True)
"""
        child = subprocess.Popen([sys.executable, "-u", "-c", program], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertEqual(child.stdout.readline().strip(), "ready")
            allowance, soft, hard = _grow_worker_memory_limit(child.pid, 64 * MIB, 128 * MIB)
            self.assertEqual((allowance, soft, hard), (128 * MIB,) * 3)
            output, error = child.communicate("\n", timeout=5)
            self.assertEqual(child.returncode, 0, error)
            self.assertEqual(output.strip(), str(80 * MIB))
        finally:
            if child.poll() is None:
                child.kill()
                child.communicate()

    def test_growth_cannot_raise_finite_hard_limit(self):
        with patch("substancenet_census_process.resource.prlimit", return_value=(64 * MIB, 96 * MIB)) as limit:
            result = _grow_worker_memory_limit(12, 64 * MIB, 128 * MIB)
            self.assertEqual(result, (96 * MIB,) * 3)
            limit.assert_called_with(12, resource.RLIMIT_AS, (96 * MIB, 96 * MIB))


class CheckedRetryIdentityTests(unittest.TestCase):
    def supervisor(self):
        supervisor = CensusRepairSupervisor.__new__(CensusRepairSupervisor)
        supervisor._lock = threading.RLock()
        supervisor._pending_retries, supervisor._external_dependencies = {}, {}
        supervisor._active = {(47, "B"): {"sha256": "new"}}
        supervisor._analysis_active = None
        supervisor.base_sha256 = "base"
        supervisor.run = SimpleNamespace(record_lock=threading.RLock(), sources={47: {
            "state": "running", "profile_complete": False}})
        supervisor.finished = []
        supervisor._finish_packet = lambda packet, state, message: supervisor.finished.append(state)
        supervisor._clear_disposition = lambda rows, stage: None
        supervisor._status = lambda *args, **kwargs: None
        supervisor._register_retry("packet", [47], "B", packet={"id": "packet"})
        return supervisor

    def test_superseded_old_invocation_does_not_fail_checked_target(self):
        supervisor = self.supervisor()
        supervisor.after_retry([{"row": 47}], "B", outcomes={47: {
            "invocation_id": "old-worker", "reader_revision": "base", "interrupted": True,
            "superseded": True, "terminal": False}})
        self.assertEqual(supervisor.pending_retry_rows("B"), [47])
        self.assertFalse(supervisor.finished)

    def test_same_revision_wrong_invocation_cannot_consume_dependency_retry(self):
        supervisor = self.supervisor()
        supervisor.retry_dispatched({"row": 47}, "B", "checked-worker", "new")
        supervisor.run.sources[47]["state"] = "failed"
        supervisor.after_retry([{"row": 47}], "B", outcomes={47: {
            "invocation_id": "old-worker", "reader_revision": "new", "terminal": True}})
        self.assertEqual(supervisor.pending_retry_rows("B"), [47])
        self.assertFalse(supervisor.finished)

    def test_intermediate_ram_retry_remains_pending_until_checked_completion(self):
        supervisor = self.supervisor()
        supervisor.retry_dispatched({"row": 47}, "B", "checked-1", "new")
        supervisor.run.sources[47]["state"] = "pending"
        supervisor.after_retry([{"row": 47}], "B", outcomes={47: {
            "invocation_id": "checked-1", "reader_revision": "new", "retry_memory": True, "terminal": False}})
        self.assertEqual(supervisor.pending_retry_rows("B"), [47])
        self.assertFalse(supervisor.finished)
        supervisor.retry_dispatched({"row": 47}, "B", "checked-2", "new")
        supervisor.run.sources[47].update(state="profiled", profile_complete=True)
        supervisor.after_retry([{"row": 47}], "B", outcomes={47: {
            "invocation_id": "checked-2", "reader_revision": "new", "completed": True, "terminal": True}})
        self.assertEqual(supervisor.pending_retry_rows("B"), [])
        self.assertEqual(supervisor.finished, ["resolved"])

    def test_actual_checked_failure_settles_target(self):
        supervisor = self.supervisor()
        supervisor.retry_dispatched({"row": 47}, "B", "checked", "new")
        supervisor.run.sources[47]["state"] = "failed"
        supervisor.after_retry([{"row": 47}], "B", outcomes={47: {
            "invocation_id": "checked", "reader_revision": "new", "terminal": True}})
        self.assertFalse(supervisor.pending_retry_rows("B"))
        self.assertEqual(supervisor.finished, ["retry_failed"])

    def test_active_checked_retry_still_receives_fresh_throughput_diagnosis(self):
        supervisor = self.supervisor()
        supervisor._development_lock = threading.RLock()
        supervisor._activation_manifests = {"manifest": {"sha256": "new"}}
        supervisor.retry_dispatched({"row": 47}, "B", "checked", "new")
        reviewed = []
        supervisor._repair = lambda entries, stage: reviewed.extend(entries) or []
        supervisor.repair_sources([{"row": 47, "name": "ACS"}], "B", diagnostics={47: {
            "stage": "B", "reader_revision": "new", "kind": "worker_throughput", "message": "New measured throughput failure"}})
        self.assertEqual(reviewed[0][0]["row"], 47)
        self.assertEqual(supervisor.pending_retry_rows("B"), [47])
        self.assertFalse(supervisor.finished)

    def test_newer_correction_carries_predecessor_target_to_new_invocation(self):
        supervisor = self.supervisor()
        supervisor.retry_dispatched({"row": 47}, "B", "checked-1", "new")
        supervisor._active[(47, "B")] = {"sha256": "newer"}
        supervisor._register_retry("packet-2", [47], "B", packet={"id": "packet-2"})
        supervisor.after_retry([{"row": 47}], "B", outcomes={47: {
            "invocation_id": "checked-1", "reader_revision": "new", "superseded": True, "interrupted": True}})
        self.assertEqual(supervisor.pending_retry_rows("B"), [47])
        supervisor.retry_dispatched({"row": 47}, "B", "checked-2", "newer")
        supervisor.run.sources[47]["state"] = "failed"
        supervisor.after_retry([{"row": 47}], "B", outcomes={47: {
            "invocation_id": "checked-2", "reader_revision": "newer", "terminal": True}})
        self.assertFalse(supervisor.pending_retry_rows("B"))
        self.assertEqual(supervisor.finished, ["retry_failed", "retry_failed"])


class ProgressCountTests(unittest.TestCase):
    def test_completed_profiles_are_not_reported_as_unfinished_metadata(self):
        run = CensusRun.__new__(CensusRun)
        run.inventory_fixed = True
        run.sources = {row: {"state": "profiled", "profile_complete": True, "inventory_complete": True}
                       for row in range(1, 54)}
        run.sources[54] = {"state": "running", "profile_complete": False, "inventory_complete": True}
        counts = run.counters()
        self.assertEqual(counts["sources_profiled"], 53)
        self.assertEqual(counts["sources_profile_pending"], 1)
        self.assertEqual(counts["sources_awaiting_final_analysis"], 53)
        self.assertEqual(counts["sources_assessed"], 0)


if __name__ == "__main__":
    unittest.main()
