"""Offline admission checks for live RAM and distinct storage filesystems."""
import copy
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_worker_capacity as capacity


class WorkerCapacityChecks(unittest.TestCase):
    def snapshot(self, *, production_free=100_000_000_000, root_free=20_000_000_000,
                 memory_available=12 * capacity.GIB, cpus=4, same_filesystem=False):
        filesystems = [dict(device=2, roles=["production"], path="/data", free_bytes=production_free, total_bytes=200_000_000_000),
                       dict(device=1, roles=["repository", "state"], path="/repo", free_bytes=root_free, total_bytes=100_000_000_000)]
        if same_filesystem:
            filesystems = [dict(device=1, roles=["production", "repository", "state"], path="/all",
                                free_bytes=production_free, total_bytes=200_000_000_000)]
        return dict(effective_cpu_count=cpus, memory_total_bytes=16 * capacity.GIB,
                    memory_available_bytes=memory_available, filesystems=filesystems, warnings=[])

    @staticmethod
    def task(identifier, **values):
        return dict(id=identifier, argv=["python", "collector.py"], **values)

    def test_cpu_affinity_and_parent_cgroup_limits_are_observed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            proc, cgroup = root / "proc", root / "cgroup"
            (proc / "self").mkdir(parents=True)
            (cgroup / "parent/child").mkdir(parents=True)
            (proc / "self/cgroup").write_text("0::/parent/child\n")
            (proc / "meminfo").write_text("MemTotal: 16777216 kB\nMemAvailable: 12582912 kB\n")
            (cgroup / "cpu.max").write_text("max 100000\n")
            (cgroup / "parent/cpu.max").write_text("150000 100000\n")
            (cgroup / "parent/child/cpu.max").write_text("300000 100000\n")
            (cgroup / "parent/memory.max").write_text(str(4 * capacity.GIB))
            (cgroup / "parent/memory.current").write_text(str(3 * capacity.GIB))
            with patch.object(capacity, "PROC_ROOT", proc), patch.object(capacity, "CGROUP_ROOT", cgroup), \
                    patch.object(capacity.os, "sched_getaffinity", return_value=set(range(8))), \
                    patch.object(capacity.os, "cpu_count", return_value=16):
                observed = capacity.probe_capacity(root, root, root)
            self.assertEqual(observed["effective_cpu_count"], 1.5)
            self.assertEqual(observed["memory_total_bytes"], 4 * capacity.GIB)
            self.assertEqual(observed["memory_available_bytes"], capacity.GIB)
            self.assertEqual(len(observed["filesystems"]), 1)
            self.assertEqual(observed["filesystems"][0]["roles"], ["production", "repository", "state"])
            with patch.object(capacity, "task_memory_bytes", return_value=0):
                result = capacity.evaluate_worker_capacity(observed, [self.task(str(i)) for i in range(8)], [], 8, reserve_bytes=0)
            self.assertEqual(result["cpu_worker_limit"], 3)

    def test_four_fcc_workers_need_fifty_three_decimal_gb(self):
        tasks = [self.task(f"fcc-{i}", reserve_bytes=12_000_000_000) for i in range(4)]
        result = capacity.evaluate_worker_capacity(self.snapshot(production_free=41_000_000_000), tasks, [], 8)
        self.assertEqual(result["safe_worker_limit"], 3)
        held = result["held_tasks"][0]
        self.assertEqual(held["reason_code"], "disk")
        self.assertEqual(held["disk_required_bytes"], 53_000_000_000)
        self.assertEqual(held["disk_free_bytes"], 41_000_000_000)
        self.assertEqual(result["admitted_task_ids"], ["fcc-0", "fcc-1", "fcc-2"])

    def test_full_root_blocks_work_even_when_production_has_space(self):
        snapshot = self.snapshot(root_free=2_000_000)
        result = capacity.evaluate_worker_capacity(snapshot, [self.task("fcc-a", reserve_bytes=12_000_000_000)], [], 8)
        self.assertEqual(result["safe_worker_limit"], 0)
        self.assertEqual(result["held_tasks"][0]["filesystem_roles"], ["repository", "state"])
        self.assertIn("repository/state disk", result["reasons"][0])
        self.assertFalse(capacity.check_storage_capacity(snapshot)["allowed"])

    def test_shared_filesystem_does_not_add_root_floor_to_production_floor(self):
        snapshot = self.snapshot(production_free=41_000_000_000, same_filesystem=True)
        tasks = [self.task(f"fcc-{i}", reserve_bytes=12_000_000_000) for i in range(3)]
        self.assertEqual(capacity.evaluate_worker_capacity(snapshot, tasks, [], 8)["safe_worker_limit"], 3)
        snapshot["filesystems"][0]["free_bytes"] = 5_000_000_000
        self.assertTrue(capacity.check_storage_capacity(snapshot)["allowed"])

    def test_tiny_live_ram_holds_new_commands(self):
        result = capacity.evaluate_worker_capacity(self.snapshot(memory_available=200 * capacity.MIB),
                                                   [self.task("small")], [], 8)
        self.assertEqual(result["safe_worker_limit"], 0)
        self.assertEqual(result["held_tasks"][0]["reason_code"], "memory")
        self.assertIn("RAM:", result["held_tasks"][0]["message"])

    def test_active_memory_is_not_subtracted_from_memavailable_again(self):
        snapshot = self.snapshot(memory_available=3 * capacity.GIB)
        active = [self.task("fcc-a"), self.task("fcc-b")]
        snapshot["active_memory_bytes"] = {"fcc-a": capacity.GIB, "fcc-b": capacity.GIB}
        pending = [self.task("fcc-c"), self.task("fcc-d")]
        result = capacity.evaluate_worker_capacity(snapshot, pending, active, 8)
        self.assertEqual(result["safe_worker_limit"], 4)
        self.assertEqual(result["admitted_task_ids"], ["fcc-c", "fcc-d"])

    def test_active_unallocated_growth_is_reserved_until_process_memory_is_observed(self):
        snapshot = self.snapshot(memory_available=3 * capacity.GIB)
        active = [self.task("fcc-a"), self.task("fcc-b")]
        tasks = [self.task("fcc-c")]
        self.assertEqual(capacity.evaluate_worker_capacity(snapshot, tasks, active, 8)["admitted_task_ids"], [])
        snapshot["active_memory_bytes"] = {"fcc-a": capacity.GIB // 2, "fcc-b": capacity.GIB // 2}
        assessment = capacity.assess_task_admission(snapshot, tasks[0], active)
        self.assertTrue(assessment["allowed"])
        self.assertEqual(assessment["active_unallocated_memory_bytes"], capacity.GIB)

    def test_total_ram_envelope_catches_tasks_before_live_allocation(self):
        snapshot = self.snapshot(memory_available=int(1.8 * capacity.GIB))
        snapshot["memory_total_bytes"] = 2 * capacity.GIB
        snapshot["active_memory_bytes"] = {"fcc-a": capacity.GIB}
        assessment = capacity.assess_task_admission(snapshot, self.task("fcc-b"), [self.task("fcc-a")])
        self.assertFalse(assessment["allowed"])
        self.assertEqual(assessment["reason_code"], "memory")
        self.assertIn("effective total RAM", assessment["message"])

    def test_process_tree_memory_reads_only_known_descendants_and_is_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for pid, rss, children in ((100, 200, "101"), (101, 300, "")):
                (root / str(pid) / "task" / str(pid)).mkdir(parents=True)
                (root / str(pid) / "status").write_text(f"Name:\ttest\nVmRSS:\t{rss} kB\n")
                (root / str(pid) / "task" / str(pid) / "children").write_text(children)
            with patch.object(capacity, "PROC_ROOT", root):
                self.assertEqual(capacity.process_tree_memory_bytes(100), 500 * 1024)
                self.assertIsNone(capacity.process_tree_memory_bytes(999))
                with patch.object(capacity, "MAX_MEMORY_PROCESS_TREE", 1):
                    self.assertIsNone(capacity.process_tree_memory_bytes(100))
                (root / "101/status").unlink()
                self.assertIsNone(capacity.process_tree_memory_bytes(100))

    def test_new_tasks_reserve_ram_within_same_snapshot(self):
        snapshot = self.snapshot(memory_available=3 * capacity.GIB)
        tasks = [self.task(f"fcc-{i}") for i in range(4)]
        result = capacity.evaluate_worker_capacity(snapshot, tasks, [], 8)
        self.assertEqual(result["safe_worker_limit"], 2)
        self.assertEqual([item["reason_code"] for item in result["held_tasks"]], ["memory", "memory"])

    def test_later_small_task_can_fit_after_large_task_is_held(self):
        snapshot = self.snapshot(memory_available=2 * capacity.GIB, production_free=10_000_000_000)
        tasks = [self.task("lehd-large", reserve_bytes=20_000_000_000),
                 self.task("small", reserve_bytes=100_000_000)]
        result = capacity.evaluate_worker_capacity(snapshot, tasks, [], 8)
        self.assertEqual(result["safe_worker_limit"], 1)
        self.assertEqual(result["admitted_task_ids"], ["small"])

    def test_active_disk_growth_reservations_are_retained(self):
        snapshot = self.snapshot(production_free=29_000_000_000)
        active = [self.task("fcc-a", reserve_bytes=12_000_000_000)]
        tasks = [self.task("fcc-b", reserve_bytes=12_000_000_000), self.task("fcc-c", reserve_bytes=12_000_000_000)]
        result = capacity.evaluate_worker_capacity(snapshot, tasks, active, 8)
        self.assertEqual(result["safe_worker_limit"], 2)
        self.assertEqual(result["held_tasks"][0]["disk_required_bytes"], 41_000_000_000)

    def test_same_release_and_checkout_conflicts_are_respected(self):
        active = [self.task("first", resources=["fcc-release:abcd-1234"]), self.task("git-a", writes_checkout=True)]
        pending = [self.task("repeat", resources=["fcc-release:abcd-1234"]),
                   self.task("git-b", writes_checkout=True), self.task("independent")]
        result = capacity.evaluate_worker_capacity(self.snapshot(), pending, active, 8)
        self.assertEqual(result["safe_worker_limit"], 3)
        self.assertEqual(result["admitted_task_ids"], ["independent"])
        self.assertEqual([item["reason_code"] for item in result["held_tasks"]], ["resources", "resources"])

    def test_reduced_cpu_target_does_not_claim_running_tasks_were_stopped(self):
        active = [self.task(str(i)) for i in range(4)]
        result = capacity.evaluate_worker_capacity(self.snapshot(cpus=.5), [self.task("next")], active, 8)
        self.assertEqual(result["safe_worker_limit"], 1)
        self.assertEqual(result["active_workers"], 4)
        self.assertEqual(result["admitted_task_ids"], [])
        self.assertIn("finish without interruption", " ".join(result["reasons"]))

    def test_unknown_measurements_fall_back_to_one_instead_of_invented_capacity(self):
        for field in ("memory_available_bytes", "effective_cpu_count"):
            with self.subTest(field=field):
                snapshot = self.snapshot()
                snapshot[field] = None
                tasks = [self.task(str(i)) for i in range(4)]
                result = capacity.evaluate_worker_capacity(snapshot, tasks, [], 8)
                self.assertEqual(result["safe_worker_limit"], 1)
                self.assertEqual(result["admitted_task_ids"], ["0"])
                assessment = capacity.assess_task_admission(snapshot, tasks[1], [tasks[0]])
                self.assertFalse(assessment["allowed"])
                self.assertEqual(assessment["reason_code"], "measurement")

    def test_storage_preflight_ignores_ram_but_reports_missing_disk_reading(self):
        snapshot = self.snapshot(memory_available=0)
        self.assertTrue(capacity.check_storage_capacity(snapshot)["allowed"])
        snapshot["filesystems"][0]["free_bytes"] = None
        result = capacity.check_storage_capacity(snapshot)
        self.assertTrue(result["allowed"])
        self.assertEqual(result["reason_code"], "measurement")
        self.assertIn("production", result["message"])

    def test_estimates_and_evaluation_do_not_mutate_task_fingerprints(self):
        tasks = [self.task("fcc-a", reserve_bytes=12_000_000_000), self.task("lehd-a"),
                 self.task("register", writes_checkout=True)]
        original = copy.deepcopy(tasks)
        capacity.evaluate_worker_capacity(self.snapshot(), tasks, [], 8)
        self.assertEqual(tasks, original)
        self.assertEqual(capacity.task_memory_bytes(tasks[0]), capacity.GIB)
        self.assertEqual(capacity.task_memory_bytes(tasks[1]), 2 * capacity.GIB)
        self.assertEqual(capacity.task_memory_bytes(tasks[2]), 256 * capacity.MIB)

    def test_probes_deduplicate_device_and_use_lowest_free_reading(self):
        with tempfile.TemporaryDirectory() as directory:
            usage = [types.SimpleNamespace(total=100, free=90), types.SimpleNamespace(total=100, free=80),
                     types.SimpleNamespace(total=100, free=85)]
            with patch.object(capacity.shutil, "disk_usage", side_effect=usage):
                result = capacity.probe_capacity(directory, directory, directory)
            self.assertEqual(len(result["filesystems"]), 1)
            self.assertEqual(result["filesystems"][0]["free_bytes"], 80)


if __name__ == "__main__":
    unittest.main()
