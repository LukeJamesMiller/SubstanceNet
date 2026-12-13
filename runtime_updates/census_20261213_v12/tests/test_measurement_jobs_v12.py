import concurrent.futures
import json
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import substancenet_census_analysis as analysis
import substancenet_census_measurements as measurements
import substancenet_census_worker_measurement as worker
from test_reports_v10 import source
import test_reports_v10 as legacy_testdata


class MeasurementJobTests(unittest.TestCase):
    def prepare(self, root, count=2, **settings):
        records = []
        for index in range(count):
            path = root / f"source-{index}.csv"
            path.write_text("county,value\na,1\nb,2\n")
            record = source(index + 1, local=path)
            record["tables"][0]["row_count"] = 2
            record["assets"][0]["size_bytes"] = path.stat().st_size
            records.append(record)
        plan = measurements.build_plan(records, {"temporary_directory": str(root / "probes"), "reserve_bytes": 0, **settings})
        return plan, measurements.prepare_group_jobs(plan, run_id="test-launch")

    @staticmethod
    def probe(command, cancelled, deadline):
        request = json.loads(Path(command[-1]).read_text())
        return {"sample_rows": 2, "sample_input_bytes": min(10, request["max_bytes"]), "sample_encoded_bytes": 100,
                "empty_schema_bytes": 50, "column_count": len(request["field_names"]), "source_field_names": request["field_names"],
                "payload_bytes_per_record": 25, "chunk_statistics": [{"payload_bytes_per_record": 25}, {"payload_bytes_per_record": 25}],
                "complete_input": False, "codec": "zstd"}

    def test_failure_is_durable_and_reported_while_another_group_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, manifest = self.prepare(root)
            started, release, failed = threading.Event(), threading.Event(), threading.Event()
            events, active, peak = [], [0], [0]
            gate = threading.Lock()
            def probe(command, cancelled, deadline):
                request = json.loads(Path(command[-1]).read_text())
                with gate:
                    active[0] += 1
                    peak[0] = max(peak[0], active[0])
                try:
                    if Path(request["path"]).name == "source-0.csv":
                        self.assertTrue(started.wait(5))
                        raise RuntimeError("reader needs a checked correction")
                    started.set()
                    self.assertTrue(release.wait(5))
                    return self.probe(command, cancelled, deadline)
                finally:
                    with gate:
                        active[0] -= 1
            def emit(message, **details):
                event = details.get("event", {})
                events.append(event)
                if event.get("kind") == "failure":
                    receipt = json.loads(Path(event["evidence"][0]).read_text())
                    self.assertEqual(receipt["state"], "failed")
                    failed.set()
            with patch.object(worker, "_task_context", return_value={"binding_revision": "reader-1"}), concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                futures = [executor.submit(worker.run_group_job, item["job_path"], emit, lambda: False, run_probe=probe) for item in manifest["groups"]]
                self.assertTrue(failed.wait(5))
                snapshot = measurements.measurement_snapshot(manifest["manifest_path"])
                self.assertEqual(snapshot["groups_failed"], 1)
                self.assertEqual(snapshot["groups_running"], 1)
                self.assertFalse(all(future.done() for future in futures))
                release.set()
                results = [future.result(5) for future in futures]
            self.assertEqual({result["state"] for result in results}, {"failed", "completed"})
            self.assertEqual(peak[0], 2)
            measured, allowance, issues = measurements.collect_group_results(plan, manifest["manifest_path"])
            self.assertEqual(allowance["groups_completed"], 1)
            self.assertEqual(allowance["groups_failed"], 1)
            self.assertEqual(len(issues), 1)
            self.assertEqual(measurements.measurement_snapshot(manifest["manifest_path"])["temporary_bytes_reserved"], 0)

    def test_completed_group_is_not_repeated_after_repair_or_relaunch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, manifest = self.prepare(root)
            calls = []
            def first_probe(command, cancelled, deadline):
                name = Path(json.loads(Path(command[-1]).read_text())["path"]).name
                calls.append(name)
                if name == "source-0.csv":
                    raise RuntimeError("needs repair")
                return self.probe(command, cancelled, deadline)
            with patch.object(worker, "_task_context", return_value={"binding_revision": "reader-1"}):
                initial = [worker.run_group_job(job["job_path"], run_probe=first_probe) for job in manifest["groups"]]
                for job in manifest["groups"]:
                    worker.run_group_job(job["job_path"], run_probe=lambda *args: self.fail("Same failure or completed job must not be retried"))
            repaired = []
            with patch.object(worker, "_task_context", return_value={"binding_revision": "reader-2"}):
                for job in manifest["groups"]:
                    worker.run_group_job(job["job_path"], run_probe=lambda *args: (repaired.append(1), self.probe(*args))[1])
            self.assertEqual(len(repaired), 1)
            again = measurements.prepare_group_jobs(plan, run_id="next-launch")
            for job in again["groups"]:
                result = worker.run_group_job(job["job_path"], run_probe=lambda *args: self.fail("Completed group must survive relaunch"))
                self.assertEqual(result["state"], "completed")
            self.assertEqual(measurements.measurement_snapshot(again["manifest_path"])["samples_attempted"], 0)

    def test_explicit_sample_limit_is_atomic_and_live_change_preserves_charges(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, manifest = self.prepare(root, max_samples=1)
            events, results = [], []
            for job in manifest["groups"]:
                results.append(worker.run_group_job(job["job_path"], lambda message, **details: events.append(details.get("event", {})), run_probe=self.probe))
            blocked = next(event for event in events if event.get("kind") == "blocked")
            blocked_result = next(result for result in results if result["state"] == "blocked")
            for value in (blocked, blocked_result):
                self.assertEqual(value["reason_class"], "measurement_allowance")
                self.assertEqual(value["limit"], "max_samples")
                self.assertFalse(value["retry_after_active_work"])
                self.assertEqual(value["pending"]["budget"]["configuration"]["limit_modes"]["max_samples"], "explicit")
            snapshot = measurements.measurement_snapshot(manifest["manifest_path"])
            self.assertEqual(snapshot["samples_attempted"], 1)
            self.assertEqual(snapshot["groups_completed"], 1)
            self.assertEqual(snapshot["groups_blocked"], 1)
            self.assertEqual(snapshot["groups_unattempted"], 1)
            measurements.reconfigure_measurement_budget(manifest["manifest_path"], {"max_samples": 2})
            for job in manifest["groups"]:
                worker.run_group_job(job["job_path"], run_probe=self.probe)
            snapshot = measurements.measurement_snapshot(manifest["manifest_path"])
            self.assertEqual(snapshot["samples_attempted"], 2)
            self.assertEqual(snapshot["groups_completed"], 2)
            self.assertEqual(snapshot["automatic_extensions"], 0)

    def test_temporary_space_is_reserved_across_concurrent_groups(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, manifest = self.prepare(root)
            started, release = threading.Event(), threading.Event()
            def held_probe(*args):
                started.set()
                self.assertTrue(release.wait(5))
                return self.probe(*args)
            free = manifest["configuration"]["temporary_peak_bytes"]
            with patch.object(measurements.shutil, "disk_usage", return_value=types.SimpleNamespace(free=free)), concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                first = executor.submit(worker.run_group_job, manifest["groups"][0]["job_path"], run_probe=held_probe)
                self.assertTrue(started.wait(5))
                events = []
                second = worker.run_group_job(manifest["groups"][1]["job_path"], lambda message, **details: events.append(details.get("event", {})), run_probe=lambda *args: self.fail("Second disk reservation must wait"))
                self.assertEqual(second["state"], "blocked")
                self.assertTrue(second["retry_after_active_work"])
                blocked = next(event for event in events if event.get("kind") == "blocked")
                self.assertEqual(blocked["reason_class"], "temporary_disk")
                self.assertTrue(blocked["retry_after_active_work"])
                self.assertEqual(second["reason_class"], "temporary_disk")
                self.assertEqual(blocked["pending"], second["pending"])
                release.set()
                self.assertEqual(first.result(5)["state"], "completed")
                second = worker.run_group_job(manifest["groups"][1]["job_path"], run_probe=self.probe)
                self.assertEqual(second["state"], "completed")

    def test_refinement_failure_keeps_primary_and_checked_retry_extends_only_automatic_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, manifest = self.prepare(root, count=1)
            calls = []
            def probe(command, cancelled, deadline):
                request = json.loads(Path(command[-1]).read_text())
                calls.append(request["max_records"])
                if request["max_records"] > 1000:
                    raise RuntimeError("refinement requires correction")
                result = self.probe(command, cancelled, deadline)
                result["chunk_statistics"] = [{"payload_bytes_per_record": 1}, {"payload_bytes_per_record": 2}]
                return result
            job = manifest["groups"][0]
            with patch.object(worker, "_task_context", return_value={"binding_revision": "first"}):
                self.assertEqual(worker.run_group_job(job["job_path"], run_probe=probe)["state"], "failed")
            receipt = json.loads(Path(job["receipt_path"]).read_text())
            self.assertEqual(len(receipt["measurements"]), 1)
            retried = []
            def repaired(command, cancelled, deadline):
                retried.append(json.loads(Path(command[-1]).read_text())["max_records"])
                return self.probe(command, cancelled, deadline)
            with patch.object(worker, "_task_context", return_value={"binding_revision": "checked-repair"}):
                self.assertEqual(worker.run_group_job(job["job_path"], run_probe=repaired)["state"], "completed")
            self.assertEqual(retried, [4000])
            snapshot = measurements.measurement_snapshot(manifest["manifest_path"])
            self.assertEqual(snapshot["samples_attempted"], 3)
            self.assertGreater(snapshot["automatic_extensions"], 0)

    def test_completed_v11_group_and_samples_are_imported_without_new_probe(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan = legacy_testdata.MeasurementTests().make_plan(root)
            with patch.object(measurements.subprocess, "run", return_value=types.SimpleNamespace(returncode=0, stderr="")):
                measurements.execute_plan(plan, self.probe, analysis._atomic_json, analysis._issue, analysis._now)
            manifest = measurements.prepare_group_jobs(plan, run_id="v12-launch")
            self.assertEqual(manifest["groups"][0]["state"], "completed")
            result = worker.run_group_job(manifest["groups"][0]["job_path"], run_probe=lambda *args: self.fail("Completed v11 input must not be read again"))
            self.assertEqual(result["state"], "completed")
            _, allowance, issues = measurements.collect_group_results(plan, manifest["manifest_path"])
            self.assertEqual(allowance["samples_attempted"], 0)
            self.assertEqual(len(allowance["predictions"]), 2)
            self.assertEqual(len(issues), 0)

    def test_missing_predictions_rebuild_from_saved_sample_without_reprobe(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, manifest = self.prepare(root, count=1)
            job = manifest["groups"][0]
            self.assertEqual(worker.run_group_job(job["job_path"], run_probe=self.probe)["state"], "completed")
            receipt = json.loads(Path(job["receipt_path"]).read_text())
            Path(receipt["predictions_file"]).unlink()
            result = worker.run_group_job(job["job_path"], run_probe=lambda *args: self.fail("Saved sample should rebuild predictions"))
            self.assertEqual(result["state"], "completed")
            _, allowance, issues = measurements.collect_group_results(plan, manifest["manifest_path"])
            self.assertEqual(allowance["samples_attempted"], 1)
            self.assertEqual(len(allowance["predictions"]), 1)
            self.assertEqual(len(issues), 0)

    def test_stale_sample_reservation_is_charged_and_resumable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, manifest = self.prepare(root, count=1)
            ledger = measurements.MeasurementLedger(manifest["ledger_path"], manifest["budget_epoch"])
            try:
                self.assertTrue(ledger.claim_disk("dead", "job", root, 10)["granted"])
                self.assertTrue(ledger.reserve_sample("dead", 10, 1)["granted"])
                ledger.connection.execute("UPDATE leases SET pid=99999999,process_identity='gone' WHERE lease_id='dead'")
                ledger.connection.commit()
            finally:
                ledger.close()
            job = manifest["groups"][0]
            receipt = json.loads(Path(job["receipt_path"]).read_text())
            receipt.update(state="running", pid=99999999, process_identity="gone", attempted=True)
            measurements._write_group_receipt(job["receipt_path"], receipt)
            snapshot = measurements.recover_measurement_jobs(manifest["manifest_path"])
            self.assertEqual(snapshot["input_bytes_used"], 10)
            self.assertEqual(snapshot["samples_attempted"], 1)
            self.assertEqual(snapshot["temporary_bytes_reserved"], 0)
            self.assertEqual(snapshot["groups_resumable_pending"], 1)

    def test_memory_recovery_retains_primary_and_does_not_request_code_repair(self):
        for failure in (MemoryError("measurement memory pressure"),
                        RuntimeError("ImportError: pyarrow/_fs.so: failed to map segment from shared object")):
            with self.subTest(failure=type(failure).__name__), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                _, manifest = self.prepare(root, count=1)
                job, events = manifest["groups"][0], []
                def probe(command, cancelled, deadline):
                    request = json.loads(Path(command[-1]).read_text())
                    if request["max_records"] > 1000:
                        raise failure
                    result = self.probe(command, cancelled, deadline)
                    result["chunk_statistics"] = [{"payload_bytes_per_record": 1}, {"payload_bytes_per_record": 2}]
                    return result
                with patch.object(worker, "_task_context", return_value={"binding_revision": "unchanged-reader"}):
                    with self.assertRaises(MemoryError):
                        worker.run_group_job(job["job_path"], lambda message, **details: events.append(details.get("event", {})), run_probe=probe)
                    receipt = json.loads(Path(job["receipt_path"]).read_text())
                    self.assertEqual(receipt["state"], "pending")
                    self.assertEqual(len(receipt["measurements"]), 1)
                    self.assertNotIn("failure", {event.get("kind") for event in events})
                    snapshot = measurements.measurement_snapshot(manifest["manifest_path"])
                    self.assertEqual(snapshot["samples_attempted"], 2)
                    self.assertEqual(snapshot["input_bytes_reserved"], 0)
                    self.assertEqual(snapshot["temporary_bytes_reserved"], 0)
                    self.assertGreater(snapshot["input_bytes_used"], 10)
                    retried = []
                    def recovered(command, cancelled, deadline):
                        retried.append(json.loads(Path(command[-1]).read_text())["max_records"])
                        return self.probe(command, cancelled, deadline)
                    self.assertEqual(worker.run_group_job(job["job_path"], run_probe=recovered)["state"], "completed")
                self.assertEqual(retried, [4000])
                snapshot = measurements.measurement_snapshot(manifest["manifest_path"])
                self.assertEqual(snapshot["samples_attempted"], 3)
                self.assertEqual(snapshot["groups_completed"], 1)
                self.assertGreater(snapshot["automatic_extensions"], 0)


if __name__ == "__main__":
    unittest.main()
