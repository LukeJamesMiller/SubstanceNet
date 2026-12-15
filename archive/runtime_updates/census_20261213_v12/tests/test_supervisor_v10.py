"""Regression checks for the costly v9 lifecycle and migration failures."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest

from substancenet_execution_census import CensusRun, native_evidence_complete
from substancenet_census_repair import CensusRepairSupervisor
from substancenet_census_storage import (
    ReceiptOverlay, read_source_receipt, write_source_receipt,
    write_migrated_source_receipt,
)


def evidence(version="native-evidence-2"):
    return {"version": version, "complete": True, "assets_required": 1,
            "assets_complete": 1, "assets_pending": 0, "products_required": 1,
            "products_complete": 1, "products_pending": 0,
            "pending": [], "metadata_pending": []}


class ImmutableMigrationTests(unittest.TestCase):
    def test_completed_catalog_is_reused_without_database_rewrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profile.json"
            record = {"row": 18, "assets": [{"asset_id": "one", "size_bytes": 42}],
                      "tables": [{"table_id": "table", "row_count": 123}],
                      "fields": [{"name": "period", "data_type": "integer"}],
                      "issues": [{"kind": "documentation", "severity": "limitation", "message": "A unit is undocumented"}],
                      "evidence_completion": evidence()}
            saved = write_source_receipt(path, {"completed": True, "signature": "v9"}, record)
            saved.close()
            previous = read_source_receipt(path)
            original = previous["record"]
            catalog = original.store.path
            before = (catalog.stat().st_ino, catalog.stat().st_mtime_ns,
                      hashlib.sha256(catalog.read_bytes()).hexdigest())
            migrated = dict(original)
            migrated["evidence_completion"] = evidence("census-metadata-1")
            migrated["census_evidence_reuse"] = {"method": "Validated completed v9 evidence"}
            overlay = write_migrated_source_receipt(path, {"completed": True, "signature": "v10"}, original, migrated)
            overlay.close()
            after = (catalog.stat().st_ino, catalog.stat().st_mtime_ns,
                     hashlib.sha256(catalog.read_bytes()).hexdigest())
            self.assertEqual(before, after)
            self.assertEqual(len(list(Path(directory).glob("*.sqlite"))), 1)
            reused = read_source_receipt(path)
            self.assertIsInstance(reused["record"], ReceiptOverlay)
            self.assertTrue(native_evidence_complete(reused["record"]["evidence_completion"]))
            self.assertEqual(reused["record"]["tables"][0]["row_count"], 123)
            self.assertEqual(reused["record"]["issues"][0]["message"], "A unit is undocumented")
            reused["record"].close()

    def test_migration_cannot_hide_pending_work_or_execution_failure(self):
        for problem in ("pending", "execution"):
            with self.subTest(problem=problem), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "profile.json"
                old = {"evidence_completion": evidence(), "issues": []}
                if problem == "pending":
                    old["evidence_completion"].update(assets_complete=0, assets_pending=1, complete=False)
                else:
                    old["issues"].append({"kind": "execution", "severity": "error", "message": "reader failed"})
                record = write_source_receipt(path, {"completed": False}, old)
                record.close()
                previous = read_source_receipt(path)["record"]
                with self.assertRaises(ValueError):
                    write_migrated_source_receipt(path, {"completed": True}, previous,
                                                  {"evidence_completion": evidence("census-metadata-1")})
                previous.close()

    def test_legacy_code_bundle_is_not_activated(self):
        with tempfile.TemporaryDirectory() as directory:
            supervisor = CensusRepairSupervisor.__new__(CensusRepairSupervisor)
            supervisor.repository = Path(directory)
            supervisor.state_directory = Path(directory) / "private"
            supervisor.snapshot = "first-2025-12"
            supervisor._activation_holds, supervisor._migration_candidates = [], []
            old = supervisor.repository / "execution/census_repairs/old/activation.json"
            old.parent.mkdir(parents=True)
            old.write_text(json.dumps({"version": 2, "snapshot": supervisor.snapshot,
                                       "targets": [{"row": 18, "stage": "B"}]}))
            supervisor._activation_bytes = lambda relative: (supervisor.repository / relative).read_bytes()
            supervisor._activate = lambda relative: self.fail("Old exhaustive-profile code was activated")
            supervisor._activate_binding = supervisor._activate
            supervisor._load_activations()
            self.assertFalse(supervisor._activation_holds)
            self.assertEqual(supervisor._migration_candidates[0]["state"], "historical_reader_reference")


class RepairLifecycleTests(unittest.TestCase):
    def test_failed_target_is_not_hidden_by_other_pending_retries(self):
        supervisor = CensusRepairSupervisor.__new__(CensusRepairSupervisor)
        supervisor._lock = threading.RLock()
        supervisor._development_lock = threading.RLock()
        supervisor._pending_retries = {"packet": {"stage": "B", "rows": [47, 59], "finished_rows": [], "packet": None,
            "expected_revisions": {47: "a" * 64, 59: "a" * 64}, "invocations": {59: "checked-59"}}}
        supervisor._active, supervisor._activation_manifests = {}, {}
        supervisor.base_sha256 = "a" * 64
        supervisor.run = SimpleNamespace(record_lock=threading.RLock(), sources={
            47: {"state": "running", "profile_complete": False},
            59: {"state": "failed", "profile_complete": False,
                 "last_failure": {"stage": "B", "message": "unsupported response metadata",
                                  "reader_revision": supervisor.base_sha256}}})
        supervisor._finish_packet = lambda *args: None
        supervisor._clear_disposition = lambda *args: None
        supervisor._status = lambda *args: None
        supervisor.after_retry([{"row": 59}], "B", outcomes={59: {
            "invocation_id": "checked-59", "reader_revision": supervisor.base_sha256, "terminal": True}})
        self.assertEqual(supervisor.pending_retry_rows("B"), [47])
        reviewed = []
        supervisor._repair = lambda entries, stage: reviewed.extend(entries) or []
        supervisor.repair_sources([{"row": 59, "name": "FHWA"}], "B")
        self.assertEqual(reviewed[0][0]["row"], 59)

    def test_initial_queue_completion_settles_an_overlapping_checked_retry(self):
        settled = []
        pending = {59}
        supervisor = SimpleNamespace(
            after_retry=lambda sources, stage, **kwargs: (settled.extend(source["row"] for source in sources), pending.clear()),
            retry_dispatched=lambda *args: None,
            discard_completed_retries=lambda stage: None,
            pending_retry_rows=lambda stage: list(pending),
            summary=lambda: {"packets_started": 0},
            repair_sources=lambda *args: [],
        )
        run = CensusRun.__new__(CensusRun)
        run.sources = {59: {"state": "pending", "profile_complete": False}}
        run.mark_progress = lambda *args, **kwargs: None
        run.select_workers = lambda: 1
        run.publish_requested = threading.Event()
        run.control_changed = threading.Event()
        run.stop_event = threading.Event()
        run.record_lock = threading.RLock()
        run.owner_control_snapshot = {"revision": "same"}
        run.owner_paused = False
        run.source_allocations, run.source_restart_events = {}, {}
        run.repair_supervisor = supervisor
        run.workflow = None
        run.args = SimpleNamespace(worker_stall_seconds=300)
        run.memory = SimpleNamespace(snapshot=lambda: {}, maximum=lambda: 1024**3)
        run.report_repair_dependencies = lambda stage: None
        run.worker_diagnostics = lambda *args: {}
        run.cancelled = lambda: False
        run.source_allocation = lambda *args: {"allowance": 1, "binding": {"revision": "same"}, "invocation_id": "fixture"}
        run.write_local = lambda: None
        run.stages_finished = []
        run._question_details = {}
        run.logger = lambda *args, **kwargs: None
        def finish(source, stage, worker_id):
            run.sources[source["row"]].update(state="profiled", profile_complete=True)
            return {}
        run.source_worker = finish
        run.run_stage([{"row": 59, "name": "FHWA"}], "B", supervise=True)
        self.assertEqual(settled, [59])
        self.assertFalse(pending)


class DiagnosticAndQuestionTests(unittest.TestCase):
    def test_busy_progressing_worker_gets_one_persistent_throughput_diagnostic(self):
        run = CensusRun.__new__(CensusRun)
        now = datetime.now(timezone.utc)
        run.args = SimpleNamespace(worker_stall_seconds=300)
        run.record_lock = threading.RLock()
        run.sources = {18: {"assets_profiled": 5, "assets_required": 150}}
        run.workers = {"B-18": {"row": 18, "started_utc": (now - timedelta(seconds=600)).isoformat(),
                                   "progress_utc": now.isoformat(), "cpu_seconds": 590,
                                   "reader_revision": "same", "artifact": "part-001.jsonl.gz",
                                   "operation": "metadata inspection", "done": 5, "total": 150, "unit": "assets"}}
        logged = []
        run.record_issue = lambda *args, **kwargs: logged.append(args)
        run.logger = lambda *args, **kwargs: None
        run.resource_observation = lambda: {}
        recorded = set()
        first = run.worker_diagnostics("B", recorded)
        second = run.worker_diagnostics("B", recorded)
        self.assertEqual(first[18]["kind"], "worker_throughput")
        self.assertEqual(second[18]["kind"], "worker_throughput")
        self.assertEqual(len(logged), 1)
        self.assertEqual(run.sources[18].get("state"), None)

    def test_obsolete_questions_resolve_without_erasing_real_decisions(self):
        run = CensusRun.__new__(CensusRun)
        run.repair_supervisor = SimpleNamespace(summary=lambda: {"state": "resolved", "message": "done", "model_calls": 5, "remaining_usd": 10})
        run.profile_budget = SimpleNamespace(exhausted=False)
        run.sources = {59: {"state": "failed"}}
        run.publish_requested = threading.Event()
        run._question_details = {}
        questions = {
            "census-credentials-B-old": {"id": "Q-046", "detail": "Missing API key", "resolution": ""},
            "census-repair-B-old": {"id": "Q-050", "detail": "Stage B correction targets: 0/1 sources complete; 1 actually retried", "resolution": ""},
            "census-repair-B-real": {"id": "Q-051", "detail": "Choose the scientific geographic alignment", "resolution": ""},
            "census-decision-baseline": {"id": "Q-052", "detail": "Which four sources define the baseline?", "resolution": ""},
        }
        run.controls = SimpleNamespace(_mutex=threading.RLock(), _questions=questions,
            resolve_question=lambda key, resolution: questions[key].update(resolution=resolution))
        run.ask_for_dependency = lambda *args: self.fail("No current owner dependency was established")
        run.report_repair_dependencies("B")
        self.assertTrue(questions["census-credentials-B-old"]["resolution"])
        self.assertTrue(questions["census-repair-B-old"]["resolution"])
        self.assertFalse(questions["census-repair-B-real"]["resolution"])
        self.assertFalse(questions["census-decision-baseline"]["resolution"])

    def test_retry_failure_is_not_an_owner_question(self):
        run = CensusRun.__new__(CensusRun)
        run.repair_supervisor = SimpleNamespace(summary=lambda: {"state": "retry_failed", "message": "0/1 retried", "model_calls": 5, "remaining_usd": 10})
        run.profile_budget = SimpleNamespace(exhausted=False)
        run.sources = {59: {"state": "failed"}}
        run.resolve_dependency_questions = lambda *args: None
        asked = []
        run.ask_for_dependency = lambda *args: asked.append(args)
        run.report_repair_dependencies("B")
        self.assertFalse(asked)


if __name__ == "__main__":
    unittest.main()
