"""Partition scheduling gates and reuse of completed FCC acquisition work."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import threading
import unittest
from unittest.mock import patch

from test_fcc_paged_pipeline import FccPageFixture, pipeline


class FccPartitionPipelineChecks(FccPageFixture):
    def test_distinct_partitions_of_one_edition_can_overlap(self):
        overlap = threading.Barrier(2)

        def hold(partition):
            with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"], partition):
                overlap.wait(timeout=5)
                return partition

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = [executor.submit(hold, name) for name in ("p0001", "p0002")]
            self.assertEqual([result.result(timeout=10) for result in results], ["p0001", "p0002"])

    def test_partition_lock_excludes_duplicate_finalizer_and_maintenance(self):
        with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"], "p0001"):
            with self.assertRaisesRegex(RuntimeError, "partition.*already active"):
                with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"], "p0001"):
                    self.fail("duplicate partition acquired its lock")
            with self.assertRaisesRegex(RuntimeError, "aaaa-1111 is already active"):
                with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"]):
                    self.fail("edition finalization overlapped an active partition")
            with self.assertRaisesRegex(RuntimeError, "FCC worker is active"):
                with pipeline.worker_lock(self.work_root, self.snapshot):
                    self.fail("maintenance overlapped an active partition")
        with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"]):
            with self.assertRaisesRegex(RuntimeError, "aaaa-1111 is already active"):
                with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"], "p0001"):
                    self.fail("partition overlapped the legacy edition worker")

    def test_seed_does_not_mutate_an_active_partition_plan(self):
        with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"], "p0001"), \
             patch.object(pipeline, "seed_partition_plan") as seed, \
             self.assertRaisesRegex(RuntimeError, "already active"):
            pipeline.seed(self.args)
        seed.assert_not_called()
        self.assertFalse((self.workspace / "api-pages-v1/partition-seed.json").exists())

    def test_seed_publishes_only_a_small_marker_after_success(self):
        plan = dict(dataset_id=self.release["id"], status="partitioned", plan_sha256="a" * 64,
                    prefix_rows=100000, expected_rows=900000,
                    partitions=[dict(id="p0001"), dict(id="p0002")])
        with patch.object(pipeline, "seed_partition_plan", return_value=plan) as seed, \
             patch.object(pipeline, "package_pages", side_effect=AssertionError("seed packaged unfinished pages")), \
             redirect_stdout(io.StringIO()):
            self.assertEqual(pipeline.seed(self.args), plan)
        seed.assert_called_once_with(self.args, self.release)
        marker = pipeline.common.read(self.workspace / "api-pages-v1/partition-seed.json")
        self.assertEqual(marker, dict(status="complete", dataset_id=self.release["id"],
            partition_count=2, plan_status="partitioned", plan_sha256="a" * 64))
        self.assertFalse((self.workspace / "complete.json").exists())

    def test_failed_seed_has_no_success_marker(self):
        with patch.object(pipeline, "seed_partition_plan", side_effect=RuntimeError("metadata unavailable")), \
             self.assertRaisesRegex(RuntimeError, "metadata unavailable"):
            pipeline.seed(self.args)
        self.assertFalse((self.workspace / "api-pages-v1/partition-seed.json").exists())

    def test_seed_and_finalize_reuse_registered_sources_after_payload_cleanup(self):
        directory, manifest, _ = self.pages()
        with patch.object(pipeline.common, "publish_originals", side_effect=self.publish):
            pipeline.package_pages(self.args, self.release, self.inventory_path, directory, manifest)
        self.integrate()
        pipeline.common.reclaim_package(self.repo, self.workspace / "package", self.work_root)
        with patch.object(pipeline, "seed_partition_plan", side_effect=AssertionError("registered source reseeded")), \
             patch.object(pipeline, "finalize_partition_manifest", side_effect=AssertionError("registered pages reread")), \
             patch.object(pipeline.common, "publish_originals", side_effect=AssertionError("registered source republished")), \
             redirect_stdout(io.StringIO()):
            plan = pipeline.seed(self.args)
            pipeline.finalize(self.args)
        self.assertEqual(plan["status"], "registered")
        self.assertEqual(pipeline.common.read(self.workspace / "api-pages-v1/partition-seed.json")["partition_count"], 0)
        self.assertTrue(all(not (directory / page["file"]).exists() for page in manifest["pages"]))

    def test_completed_prepared_package_is_reused_without_source_requests(self):
        directory, manifest, _ = self.pages()
        with patch.object(pipeline.common, "publish_originals", side_effect=self.publish):
            pipeline.package_pages(self.args, self.release, self.inventory_path, directory, manifest)
        with patch.object(pipeline, "seed_partition_plan", side_effect=AssertionError("prepared source reseeded")), \
             patch.object(pipeline, "finalize_partition_manifest", side_effect=AssertionError("prepared pages reread")), \
             redirect_stdout(io.StringIO()):
            self.assertEqual(pipeline.seed(self.args)["status"], "prepared")
            pipeline.finalize(self.args)

    def test_completed_bulk_skips_partitioning_but_finalizer_packages_it(self):
        original, receipt = self.workspace / "original.csv.gz", dict(status="downloaded_unverified")
        with patch.object(pipeline, "completed_bulk_original", return_value=(original, receipt)), \
             patch.object(pipeline, "seed_partition_plan", side_effect=AssertionError("completed bulk reseeded")), \
             patch.object(pipeline, "package_bulk_original") as package, redirect_stdout(io.StringIO()):
            self.assertEqual(pipeline.seed(self.args)["status"], "completed_bulk")
            package.assert_not_called()
            pipeline.finalize(self.args)
        package.assert_called_once_with(self.args, self.release, self.inventory_path, original, receipt)

    def test_finalizer_packages_only_after_complete_partition_manifest(self):
        with patch.object(pipeline, "finalize_partition_manifest", side_effect=RuntimeError("unfinished partitions")), \
             patch.object(pipeline, "package_pages") as package, \
             self.assertRaisesRegex(RuntimeError, "unfinished partitions"):
            pipeline.finalize(self.args)
        package.assert_not_called()
        directory, manifest, _ = self.pages()
        with patch.object(pipeline, "finalize_partition_manifest", return_value=(directory, manifest)), \
             patch.object(pipeline, "package_pages") as package:
            pipeline.finalize(self.args)
        package.assert_called_once_with(self.args, self.release, self.inventory_path, directory, manifest)

    def test_partition_yield_does_not_package_or_claim_edition_completion(self):
        self.args.partition, self.args.page_budget = "p0001", 5
        with patch.object(pipeline, "download_partition", return_value=False) as download, \
             patch.object(pipeline, "package_pages", side_effect=AssertionError("partial edition published")):
            self.assertFalse(pipeline.partition(self.args))
        download.assert_called_once_with(self.args, self.release, "p0001", page_budget=5)
        self.assertFalse((self.workspace / "complete.json").exists())

    def test_partition_uses_seeded_plan_without_catalog_or_registered_descriptor_checks(self):
        self.args.partition, self.args.page_budget = "p0001", 5
        with patch.object(pipeline.native, "fcc_inventory", side_effect=AssertionError("whole catalog rescanned")), \
             patch.object(pipeline, "saved_completion", side_effect=AssertionError("completion descriptors reread")), \
             patch.object(pipeline, "registered_api_complete", side_effect=AssertionError("registered descriptor rehashed")), \
             patch.object(pipeline, "download_partition", return_value=True) as download:
            self.assertTrue(pipeline.partition(self.args))
        download.assert_called_once_with(self.args, self.release, "p0001", page_budget=5)

    def test_partition_still_rejects_changed_inventory_source_identity(self):
        self.args.partition, self.args.page_budget = "p0001", 5
        changed = dict(self.release, bulk_csv="https://example.invalid/replaced.csv")
        pipeline.common.save(self.inventory_path, dict(releases=[changed], terms=[]))
        with patch.object(pipeline, "download_partition") as download, \
             self.assertRaisesRegex(ValueError, "reviewed historical"):
            pipeline.partition(self.args)
        download.assert_not_called()

    def test_partition_cli_uses_exit_75_for_cooperative_yield(self):
        arguments = ["partition", "--repo", str(self.repo), "--workspace", str(self.workspace),
                     "--work-root", str(self.work_root), "--item", self.release["id"], "--partition", "p0002"]
        with patch.object(pipeline, "partition", return_value=False) as run:
            self.assertEqual(pipeline.main(arguments), 75)
        self.assertEqual(run.call_args.args[0].page_budget, 5)
        with patch.object(pipeline, "partition", return_value=True):
            self.assertEqual(pipeline.main(arguments), 0)

    def test_legacy_run_cannot_extend_a_frozen_sequential_prefix(self):
        pipeline.common.save(self.workspace / "api-pages-v1/partition-plan.json", dict(status="partitioned"))
        with patch.object(pipeline, "download_pages", side_effect=AssertionError("frozen prefix was extended")), \
             patch.object(pipeline, "finalize_partition_manifest", side_effect=RuntimeError("unfinished partitions")), \
             patch.object(pipeline, "package_pages") as package, \
             self.assertRaisesRegex(RuntimeError, "unfinished partitions"):
            pipeline.run(self.args)
        package.assert_not_called()


if __name__ == "__main__":
    unittest.main()
