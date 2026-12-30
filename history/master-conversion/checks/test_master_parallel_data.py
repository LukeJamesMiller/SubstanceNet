"""Focused synthetic checks for deferred workers and coordinator finalization.

The legacy fixture uses the reviewed old implementation dictionary with the
unchanged converter definitions, then removes new scheduling-only state. It
represents the old metadata/cache contract, not an additional production build.
"""

import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock

import substancenet_master_data as master


class MasterParallelDataTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="synthetic-master-parallel-")
        self.directory = Path(self.temporary.name)
        self.root = self.directory / "master"

    def tearDown(self):
        self.temporary.cleanup()

    def descriptor(self, name):
        source = self.directory / f"{name}.csv"
        source.write_text("code,value\n001,2\n", encoding="utf-8")
        descriptor = master.example_descriptor()
        descriptor["table_id"] = name
        descriptor["source_occurrence_id"] = f"synthetic-occurrence-{name}"
        descriptor["artifact"].update(artifact_id=f"synthetic-artifact-{name}", path=str(source),
                                      sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        return descriptor

    def no_payload_hash(self, path):
        path = Path(path)
        if path.suffix in {".csv", ".parquet"}:
            self.fail(f"Resume/finalization rehashed a data payload: {path}")
        return self.original_file_digest(path)

    def forbid_payload_work(self):
        self.original_file_digest = master._file_digest
        return mock.patch.object(master, "_file_digest", side_effect=self.no_payload_hash)

    def legacy_fixture(self, name):
        descriptor = self.descriptor(name)
        self.assertEqual(master._reader_ast_signature("csv"), master._KNOWN_LEGACY_READER_SIGNATURES["csv"])
        implementation = master._reader_implementation("csv")
        implementation.pop("reader_fingerprint_schema")
        implementation["reader_code_sha256"] = master._KNOWN_LEGACY_MODULE_SHA256
        with mock.patch.object(master, "_reader_implementation", return_value=implementation):
            result = master.build_table(descriptor, self.root)
        shutil.rmtree(self.root / "_ready")
        (self.root / result["manifest_path"]).with_name("READY.json").unlink()
        with sqlite3.connect(self.root / master.REGISTRY_FILENAME) as connection:
            connection.execute("DROP TABLE active_table_builds")
            connection.execute("DROP TABLE coordinator_state")
        return descriptor, result

    def test_worker_defers_shared_writes_and_coordinator_checkpoints_in_batches(self):
        with mock.patch.object(master, "_connect_registry", side_effect=AssertionError("Worker wrote shared SQLite")):
            ready = [master.build_table(self.descriptor(f"table-{index}"), self.root, commit=False)
                     for index in range(3)]
        self.assertFalse((self.root / master.REGISTRY_FILENAME).exists())
        self.assertFalse((self.root / "MANIFEST.json").exists())
        self.assertTrue(all((self.root / item["ready_receipt"]).is_file() for item in ready))

        writes = []
        write_json = master._write_json

        def track_index(path, value):
            if Path(path) == self.root / "MANIFEST.json":
                writes.append(value["committed_table_count"])
            return write_json(path, value)

        with mock.patch.object(master, "_write_json", side_effect=track_index), self.forbid_payload_work():
            with master.MasterCommitCoordinator(self.root, checkpoint_tables=2, checkpoint_seconds=3600) as coordinator:
                first = coordinator.commit(ready[0]["ready_receipt"])
                self.assertFalse(first["manifest_checkpointed"])
                self.assertFalse((self.root / "MANIFEST.json").exists())
                self.assertEqual(coordinator._connection.execute("SELECT COUNT(*) FROM active_table_builds").fetchone()[0], 1)
                coordinator.commit(ready[1]["ready_receipt"])
                self.assertEqual(len(master.MasterInterface(self.root).list_tables()), 2)
                coordinator.commit(ready[2]["ready_receipt"])
                self.assertEqual(len(master.MasterInterface(self.root).list_tables()), 2)
                self.assertEqual(writes, [2])
            self.assertEqual(writes, [2, 3])
        self.assertEqual(len(master.MasterInterface(self.root).list_tables()), 3)

    def test_output_before_registry_failure_recovers_without_reconversion_or_hashing(self):
        descriptor = self.descriptor("before-registry")
        with mock.patch.object(master, "_commit_manifest", side_effect=RuntimeError("synthetic coordinator interruption")):
            with self.assertRaisesRegex(RuntimeError, "interruption"):
                master.build_table(descriptor, self.root)
        self.assertFalse((self.root / master.REGISTRY_FILENAME).exists())
        events = []
        with self.forbid_payload_work(), mock.patch.object(master, "_convert_text_table", side_effect=AssertionError("Reconverted completed output")):
            resumed = master.build_table(descriptor, self.root, commit=False)
            self.assertTrue(resumed["resumed"])
            with master.MasterCommitCoordinator(self.root, checkpoint_tables=100) as coordinator:
                recovered = coordinator.recover_ready(progress=events.append)
                self.assertEqual(coordinator.recovery_errors, [])
                self.assertEqual(len(recovered), 1)
                self.assertEqual(recovered[0]["table_id"], "before-registry")
                self.assertGreater(recovered[0]["bytes_written"], 0)
                self.assertIn("request_fingerprint", recovered[0])
        self.assertEqual(len(events), 1)
        self.assertEqual(master.MasterInterface(self.root).list_tables()[0]["row_count"], 1)

    def test_ready_staging_promotes_after_interruption_and_sqlite_survives_uncheckpointed_exit(self):
        descriptor = self.descriptor("before-promotion")
        replace = os.replace

        def interrupt_promotion(source, destination):
            if Path(source).is_dir() and Path(source).parent.name == "_staging":
                raise KeyboardInterrupt("synthetic worker stop before promotion")
            return replace(source, destination)

        with mock.patch.object(master.os, "replace", side_effect=interrupt_promotion):
            with self.assertRaises(KeyboardInterrupt):
                master.build_table(descriptor, self.root, commit=False)
        self.assertEqual(len(list((self.root / "_staging").glob("*/READY.json"))), 1)
        with self.forbid_payload_work():
            coordinator = master.MasterCommitCoordinator(self.root, checkpoint_tables=100, checkpoint_seconds=3600)
            recovered = coordinator.recover_ready()
            self.assertEqual(len(recovered), 1)
            self.assertFalse((self.root / "MANIFEST.json").exists())
            # Simulate process death after SQLite committed, before a checkpoint.
            coordinator._connection.close()
            coordinator._fcntl.flock(coordinator._lock.fileno(), coordinator._fcntl.LOCK_UN)
            coordinator._lock.close()
            coordinator._closed = True
            with master.MasterCommitCoordinator(self.root, checkpoint_tables=100, checkpoint_seconds=1) as restarted:
                with mock.patch.object(master.time, "monotonic", return_value=restarted._last_checkpoint + 2):
                    self.assertTrue(restarted.checkpoint())
                self.assertEqual(len(master.MasterInterface(self.root).list_tables()), 1)
        self.assertEqual(list((self.root / "_staging").glob("*/READY.json")), [])

    def test_prepatch_materialization_migrates_without_changing_existing_output_identity(self):
        descriptor, previous = self.legacy_fixture("legacy-registered")
        table_path = self.root / previous["manifest_path"]
        original_manifest = table_path.read_bytes()
        data_path = self.root / previous["data_files"][0]["relative_path"]
        original_stat = master._stat_identity(data_path)
        with self.forbid_payload_work(), mock.patch.object(master, "_convert_text_table", side_effect=AssertionError("Rebuilt a compatible legacy table")):
            resumed = master.build_table(descriptor, self.root)
        self.assertTrue(resumed["resumed"])
        self.assertEqual(resumed["build_fingerprint"], previous["build_fingerprint"])
        self.assertEqual(resumed["record_identity"], previous["record_identity"])
        self.assertEqual(table_path.read_bytes(), original_manifest)
        self.assertEqual(master._stat_identity(data_path), original_stat)
        self.assertTrue(master.implementation_compatible(previous))
        unknown = copy.deepcopy(previous)
        unknown["implementation"]["reader_code_sha256"] = "0" * 64
        self.assertFalse(master.implementation_compatible(unknown))
        changed_dependencies = copy.deepcopy(previous)
        changed_dependencies["implementation"]["pyarrow_version"] = "unreviewed-version"
        self.assertFalse(master.implementation_compatible(changed_dependencies))
        with mock.patch.object(master, "_reader_ast_signature", return_value="f" * 64):
            self.assertFalse(master.implementation_compatible(previous))

    def test_prepatch_promoted_orphan_uses_frozen_identity_without_payload_hash(self):
        descriptor, previous = self.legacy_fixture("legacy-promoted-orphan")
        (self.root / master.REGISTRY_FILENAME).unlink()
        (self.root / "MANIFEST.json").unlink()
        with self.forbid_payload_work(), mock.patch.object(master, "_convert_text_table", side_effect=AssertionError("Rebuilt promoted legacy output")):
            recovered = master.build_table(descriptor, self.root)
        self.assertTrue(recovered["resumed"])
        self.assertEqual(recovered["manifest_path"], previous["manifest_path"])
        self.assertEqual(recovered["record_identity"], previous["record_identity"])


if __name__ == "__main__":
    unittest.main()
