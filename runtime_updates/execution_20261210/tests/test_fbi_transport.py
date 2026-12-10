from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "adapters"))
import source_pipeline as pipeline


class FBITransportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary.name)
        self.workspace = self.base / "tasks" / "fbi-tn-2023"
        self.acquisition = self.workspace / "acquisition"
        self.acquisition.mkdir(parents=True)
        self.args = SimpleNamespace(workspace=self.workspace, repo=self.base / "repo")
        self.key = "nibrs/incident/2023/TN-2023.zip"
        self.clock = [1000.0]
        self.clock_patch = patch.object(pipeline.time, "time", side_effect=lambda: self.clock[0])
        self.sleep_patch = patch.object(pipeline.time, "sleep", side_effect=lambda value: self.clock.__setitem__(0, self.clock[0] + value))
        self.clock_patch.start()
        self.sleep_patch.start()

    def tearDown(self):
        self.clock_patch.stop()
        self.sleep_patch.stop()
        self.temporary.cleanup()

    def broker_event(self, key, status=200):
        return dict(http_status=status,
            unsigned_broker_request="https://cde.ucr.cjis.gov/LATEST/s3/signedurl?" + urlencode({"key": key}),
            destination_host="cde-prd-data.s3.us-gov-east-1.amazonaws.com", destination_path="/" + key)

    def stage_failure(self, root, key, *, broker_status=200, storage_status=None, robots_status=None):
        pipeline.save(root / "batch.json", {"staged_not_published": [],
            "failures": [{"object_key": key, "error": "storage_download_non_200" if storage_status else "broker_non_200"}]})
        receipt_root = root / "receipts" / Path(key).with_suffix("")
        pipeline.save(receipt_root / "broker.json", self.broker_event(key, broker_status))
        if storage_status is not None:
            pipeline.save(receipt_root / "transfer.json", dict(http_status=storage_status,
                destination_host="cde-prd-data.s3.us-gov-east-1.amazonaws.com", destination_path="/" + key))
        if robots_status is not None:
            pipeline.save(root / "receipts/cde.ucr.cjis.gov-robots.json", dict(http_status=robots_status,
                public_address="https://cde.ucr.cjis.gov/robots.txt", result="no_robots_rule_for_checked_paths"))

    def stage_success(self, root, key):
        entry = dict(object_key=key, path="originals/" + key, size_bytes=2)
        pipeline.save(root / "batch.json", {"staged_not_published": [entry], "failures": []})
        return entry

    def another_task(self):
        workspace = self.workspace.with_name("fbi-tx-2023")
        acquisition = workspace / "acquisition"
        acquisition.mkdir(parents=True)
        return SimpleNamespace(workspace=workspace, repo=self.args.repo), acquisition, "nibrs/incident/2023/TX-2023.zip"

    def test_accepted_robots_403_does_not_turn_503_into_global_access_hold(self):
        calls = []
        def attempt(argv, cwd):
            calls.append(argv)
            if len(calls) == 1:
                self.stage_failure(cwd, self.key, broker_status=503, robots_status=403)
            else:
                self.stage_success(cwd, self.key)
        with patch.object(pipeline.subprocess, "run", side_effect=attempt):
            _, result = pipeline.collect_fbi_original(self.args, self.key, self.acquisition)
        self.assertEqual(result["object_key"], self.key)
        self.assertEqual(len(calls), 2)
        self.assertFalse((self.workspace.parent / "fbi-access-hold.json").exists())
        self.assertTrue((self.workspace / "acquisition-failed-1/batch.json").exists())

    def test_legacy_robots_only_hold_is_reclassified_from_saved_receipts(self):
        self.stage_failure(self.acquisition, self.key, broker_status=503, robots_status=403)
        hold_path = self.workspace.parent / "fbi-access-hold.json"
        old_hold = dict(status=403, object_key=self.key, receipt_directory=str(self.acquisition / "receipts"))
        pipeline.save(hold_path, old_hold)
        args, acquisition, key = self.another_task()
        with patch.object(pipeline.subprocess, "run", side_effect=lambda argv, cwd: self.stage_success(cwd, key)) as request:
            pipeline.collect_fbi_original(args, key, acquisition)
        self.assertEqual(request.call_count, 1)
        migrated = pipeline.read(hold_path)
        self.assertIsNone(migrated["status"])
        self.assertEqual(migrated["prior_hold"], old_hold)
        self.assertEqual(migrated["scope_evidence"]["accepted_robots_denials"], 1)

    def test_legacy_object_hold_does_not_block_another_object(self):
        self.stage_failure(self.acquisition, self.key, storage_status=403)
        hold_path = self.workspace.parent / "fbi-access-hold.json"
        pipeline.save(hold_path, dict(status=403, object_key=self.key, receipt_directory=str(self.acquisition / "receipts")))
        args, acquisition, key = self.another_task()
        with patch.object(pipeline.subprocess, "run", side_effect=lambda argv, cwd: self.stage_success(cwd, key)):
            pipeline.collect_fbi_original(args, key, acquisition)
        self.assertEqual(pipeline.read(hold_path)["scope"], "object")

    def test_object_403_refreshes_official_broker_once_then_succeeds(self):
        self.stage_failure(self.acquisition, self.key, storage_status=403)
        with patch.object(pipeline.subprocess, "run", side_effect=lambda argv, cwd: self.stage_success(cwd, self.key)) as request:
            pipeline.collect_fbi_original(self.args, self.key, self.acquisition)
        self.assertEqual(request.call_count, 1)
        retry = pipeline.read(self.workspace / "fbi-retry.json")
        self.assertEqual(retry["signed_link_refreshes"], 1)
        self.assertEqual(retry["retries"], 1)
        self.assertTrue((self.workspace / "acquisition-failed-1/receipts").exists())

    def test_persistent_object_denial_retains_bounded_hold_across_restart(self):
        self.stage_failure(self.acquisition, self.key, storage_status=403)
        with patch.object(pipeline.subprocess, "run", side_effect=lambda argv, cwd: self.stage_failure(cwd, self.key, storage_status=403)) as request:
            for _ in range(2):
                with self.assertRaisesRegex(RuntimeError, "FBI object access denied"):
                    pipeline.collect_fbi_original(self.args, self.key, self.acquisition)
        self.assertEqual(request.call_count, 1)
        self.assertTrue((self.workspace / "fbi-object-access-hold.json").exists())
        self.assertFalse((self.workspace.parent / "fbi-access-hold.json").exists())
        args, acquisition, key = self.another_task()
        with patch.object(pipeline.subprocess, "run", side_effect=lambda argv, cwd: self.stage_success(cwd, key)):
            pipeline.collect_fbi_original(args, key, acquisition)

    def test_shared_broker_403_still_holds_other_jobs(self):
        self.stage_failure(self.acquisition, self.key, broker_status=403)
        args, acquisition, key = self.another_task()
        with patch.object(pipeline.subprocess, "run", side_effect=AssertionError("no denied route replay")):
            with self.assertRaisesRegex(RuntimeError, "shared broker"):
                pipeline.collect_fbi_original(self.args, self.key, self.acquisition)
            with self.assertRaisesRegex(RuntimeError, "shared broker"):
                pipeline.collect_fbi_original(args, key, acquisition)
        self.assertEqual(pipeline.read(self.workspace.parent / "fbi-access-hold.json")["scope"], "broker")

    def test_unidentified_403_cannot_be_reclassified_without_receipts(self):
        pipeline.save(self.workspace.parent / "fbi-access-hold.json", dict(status=403, object_key=self.key,
            receipt_directory=str(self.workspace / "missing-receipts")))
        with patch.object(pipeline.subprocess, "run", side_effect=AssertionError("no request")):
            with self.assertRaisesRegex(RuntimeError, "shared broker"):
                pipeline.collect_fbi_original(self.args, self.key, self.acquisition)
        self.assertEqual(pipeline.read(self.workspace.parent / "fbi-access-hold.json")["scope"], "unknown")

    def test_saved_complete_original_does_not_need_network_access(self):
        original = self.acquisition / "originals" / self.key
        original.parent.mkdir(parents=True)
        original.write_bytes(b"PK")
        pipeline.save(original.with_suffix(".json"), dict(object_key=self.key, size_bytes=2))
        pipeline.save(self.workspace.parent / "fbi-access-hold.json", dict(status=403, scope="broker"))
        with patch.object(pipeline.subprocess, "run", side_effect=AssertionError("no source request")):
            _, entry = pipeline.collect_fbi_original(self.args, self.key, self.acquisition)
        self.assertEqual(entry["size_bytes"], 2)

    def test_object_401_or_unverified_broker_does_not_refresh(self):
        for status in (401, 403):
            with self.subTest(status=status):
                self.stage_failure(self.acquisition, self.key, broker_status=502, storage_status=status)
                with patch.object(pipeline.subprocess, "run", side_effect=AssertionError("no refresh")):
                    with self.assertRaisesRegex(RuntimeError, "FBI object access denied"):
                        pipeline.collect_fbi_original(self.args, self.key, self.acquisition)


if __name__ == "__main__":
    unittest.main()
