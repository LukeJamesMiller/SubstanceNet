from collections import Counter
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "adapters"))
import wonder_timeout_recovery as recovery


def timeout_receipt(engine, job, attempt, terms):
    """Match the real collector's saved controls without opening a browser."""
    database, year = job["database"], job["start"][:4]
    monthly = job["frequency"] == "monthly"
    underlying = database + (".V4" if job["outcome"] == "suicide" else ".V25")
    controls = {
        "B_1": database + ".V9-level2", "B_2": database + (".V1-level2" if monthly else ".V1-level1"),
        "B_3": database + ".V25-level1" if job["group_induced_parent"] else "*None*",
        "F_" + database + ".V1": ([year + f"{month:02}" for month in
            range(int(job["start"][-2:]), int(job["end"][-2:]) + 1)] if monthly else year),
        "O_ucd": underlying, "O_export-format": "tsv", "O_show_zeros": True,
        "O_show_suppressed": True, "O_show_totals": False, "O_change_action-Send-Export Results": True,
    }
    if job["outcome"] == "suicide":
        controls["V_" + underlying] = "GR113-124"
    else:
        controls["F_" + underlying] = job["underlying"].split(",")
    if job["multiple_cause"]:
        controls.update({"O_mcd": database + ".V13", "V_" + database + ".V13": "\n".join(job["multiple_cause"])})
    if not monthly:
        controls.update(M_31=True, M_32=True)
    return dict(attempt_id=attempt.name, job=engine.query(job), collector_commit="a" * 40,
                address=engine.ENTRY[database], agreement_sha256=hashlib.sha256(terms).hexdigest(),
                clicked_utc="2026-12-10T00:00:00+00:00", http_status=200, agreement_reply_status=200,
                stage="submit query and download TSV", failure_type="TimeoutError", controls=controls)


class WonderTimeoutRecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        modules = patch.dict(sys.modules)
        modules.start()
        self.addCleanup(modules.stop)
        playwright = ModuleType("playwright.sync_api")
        playwright.TimeoutError = TimeoutError
        playwright.sync_playwright = Mock(side_effect=AssertionError("Offline recovery must not open a browser"))
        sys.modules["playwright.sync_api"] = playwright
        fixtures = ROOT / "tests/fixtures/wonder_reference/collectors"
        for name in ("wonder_browser", "wonder_batch"):
            specification = importlib.util.spec_from_file_location(name, fixtures / (name + ".py"))
            module = importlib.util.module_from_spec(specification)
            sys.modules[name] = module
            specification.loader.exec_module(module)
        self.engine = sys.modules["wonder_batch"]
        self.engine.WORKSPACES = self.base / "production-jobs"
        self.engine.WORKSPACES.mkdir(mode=0o700)
        self.engine.CONTROL = self.base / "wonder-control"
        self.engine.CONTROL.mkdir(mode=0o700)
        self.manifest = self.engine.plan()
        self.job = self.manifest["jobs"][1]
        self.terms = b"Exact approved D77 agreement\n"
        self.deadline = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        self.engine.atomic_json(self.engine.CONTROL / "state.json", dict(
            schema=1, active=None, successes={"unrelated-success": {"retained": True}},
            resolved=[], next_start_utc=self.deadline, legacy_cooldown_sha256="unchanged-legacy-hold"))
        self.start_attempt("first")

    def start_attempt(self, suffix, job=None):
        job = job or self.job
        self.attempt = self.engine.WORKSPACES / ("workspace-" + suffix) / "attempts" / (job["job_id"] + "-" + suffix)
        self.attempt.mkdir(parents=True, mode=0o700)
        self.record = timeout_receipt(self.engine, job, self.attempt, self.terms)
        self.engine.atomic_json(self.attempt / "receipt.json", self.record)
        (self.attempt / "error.txt").write_bytes(b"Private browser timeout details remain unchanged\n")
        (self.attempt / "submit-page.txt").write_bytes(b"Private response and session text\n")
        control = self.engine.Control(self.engine.CONTROL)
        control.data["active"] = dict(attempt=str(self.attempt), job=self.engine.query(job),
                                      started_utc="2026-12-10T00:00:00+00:00")
        control.save()
        self.active = copy.deepcopy(control.data["active"])

    def save_receipt(self):
        self.engine.atomic_json(self.attempt / "receipt.json", self.record)

    def resolve(self, **options):
        with self.engine.control_lock(self.engine.CONTROL):
            control = self.engine.Control(self.engine.CONTROL)
            result = recovery.resolve_terminal_timeout(self.engine, control, self.manifest, self.terms, **options)
        return result, control.data

    def retained_files(self):
        return {path.relative_to(self.attempt).as_posix(): path.read_bytes()
                for path in self.attempt.rglob("*") if path.is_file()}

    def test_empty_timeout_resolution_preserves_evidence_successes_and_pacing(self):
        before = self.retained_files()
        result, state = self.resolve()
        self.assertIsNone(state["active"])
        self.assertEqual(self.retained_files(), before)
        self.assertEqual(state["next_start_utc"], self.deadline)
        self.assertEqual(state["successes"], {"unrelated-success": {"retained": True}})
        self.assertEqual(state["legacy_cooldown_sha256"], "unchanged-legacy-hold")
        self.assertEqual(len(state["resolved"]), 1)
        self.assertTrue(result["retry_allowed"])
        self.assertFalse(result["publisher_request_made"])
        self.assertEqual(result["attempt_count"], 1)
        self.assertEqual(result["classification"], "submit-timeout")
        self.assertEqual(result["evidence"]["receipt"]["sha256"], hashlib.sha256(before["receipt.json"]).hexdigest())
        self.assertNotIn("Private response", json.dumps(result))
        self.assertIsNone(self.resolve()[0])

    def test_partial_responses_are_preserved_without_hashing_or_promotion(self):
        downloads = self.attempt / "browser-downloads"
        downloads.mkdir(mode=0o700)
        (downloads / "unfinished-download").write_bytes(b"\x00\xffretained partial response")
        (self.attempt / (self.job["job_id"] + ".tsv.incoming")).write_bytes(b"unfinished TSV")
        before = self.retained_files()
        result, state = self.resolve()
        self.assertEqual(self.retained_files(), before)
        self.assertIsNone(state["active"])
        self.assertTrue(result["partial_response_preserved"])
        self.assertEqual(len(result["retained_partial_artifacts"]), 2)
        self.assertTrue(all("sha256" not in item for item in result["retained_partial_artifacts"]))
        self.assertNotIn(self.job["job_id"], state["successes"])

    def test_two_attempts_remain_exhausted_in_another_control_instance(self):
        self.resolve()
        self.start_attempt("second")
        result, state = self.resolve()
        self.assertEqual(result["attempt_count"], 2)
        self.assertFalse(result["retry_allowed"])
        self.assertIsNone(state["active"])
        reloaded = self.engine.Control(self.engine.CONTROL)
        self.assertEqual(recovery.query_attempt_count(self.engine, reloaded, self.job), 2)
        self.assertFalse(recovery.query_retry_allowed(self.engine, reloaded, self.job))
        child = dict(self.job, end="2017-01")
        self.assertNotEqual(recovery.query_fingerprint(self.engine, child), recovery.query_fingerprint(self.engine, self.job))
        self.assertEqual(recovery.query_attempt_count(self.engine, reloaded, child), 0)
        self.assertTrue(recovery.query_retry_allowed(self.engine, reloaded, child))

    def test_attempt_count_deduplicates_the_same_durable_attempt(self):
        control = self.engine.Control(self.engine.CONTROL)
        control.data["resolved"].extend([copy.deepcopy(self.active), copy.deepcopy(self.active)])
        self.assertEqual(recovery.query_attempt_count(self.engine, control, self.job), 1)

    def test_fingerprint_ignores_execution_state_but_tracks_exact_query(self):
        expected = hashlib.sha256(json.dumps(self.engine.query(self.job), sort_keys=True,
                                             separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(recovery.query_fingerprint(self.engine, self.job), expected)
        self.assertEqual(recovery.query_fingerprint(self.engine, dict(self.job, state="failed", receipt="old.json")), expected)

    def test_http400_retires_only_its_claim_and_requires_no_retry_after_restart(self):
        self.record["query_http_status"] = 400
        self.save_receipt()
        result, state = self.resolve()
        self.assertEqual(result["classification"], "query-rejected")
        self.assertFalse(result["retry_allowed"])
        self.assertFalse(result["requires_window_split"])
        self.assertIsNone(state["active"])
        reloaded = self.engine.Control(self.engine.CONTROL)
        self.assertEqual(recovery.query_attempt_count(self.engine, reloaded, self.job), 1)
        self.assertFalse(recovery.query_retry_allowed(self.engine, reloaded, self.job))
        another_job = self.manifest["jobs"][3]
        self.assertTrue(recovery.query_retry_allowed(self.engine, reloaded, another_job))

    def test_http400_split_path_requires_a_wider_approved_monthly_window(self):
        self.record["query_http_status"] = 400
        self.save_receipt()
        result, _ = self.resolve(allow_window_split=True)
        self.assertTrue(result["requires_window_split"])
        self.assertFalse(result["retry_allowed"])
        self.job["end"] = "2017-01"
        self.start_attempt("small", self.job)
        self.record["query_http_status"] = 400
        self.save_receipt()
        result, state = self.resolve(allow_window_split=True)
        self.assertFalse(result["requires_window_split"])
        self.assertFalse(result["retry_allowed"])
        self.assertIsNone(state["active"])

    def test_401_403_and_other_nontransient_errors_keep_the_claim(self):
        for status in (401, 403, 404, 422):
            with self.subTest(status=status):
                self.record["query_http_status"] = status
                self.save_receipt()
                before = self.retained_files()
                with self.assertRaises(recovery.WonderTimeoutHold):
                    self.resolve(allow_window_split=True)
                state = self.engine.Control(self.engine.CONTROL).data
                self.assertEqual(state["active"], self.active)
                self.assertEqual(state["resolved"], [])
                self.assertEqual(self.retained_files(), before)

    def test_saved_original_or_download_provenance_requires_original_recovery(self):
        for field, value in (("stage", "validate original"), ("stage", "validated export"),
                             ("file_name", self.job["job_id"] + ".tsv"), ("downloaded_utc", "2026-12-10T00:01:00+00:00")):
            with self.subTest(field=field, value=value):
                record = timeout_receipt(self.engine, self.job, self.attempt, self.terms)
                record[field] = value
                self.engine.atomic_json(self.attempt / "receipt.json", record)
                with self.assertRaises(recovery.WonderTimeoutHold): self.resolve()
                self.assertEqual(self.engine.Control(self.engine.CONTROL).data["active"], self.active)
        self.save_receipt()
        (self.attempt / (self.job["job_id"] + ".tsv")).write_bytes(b"Unrecorded saved original")
        with self.assertRaisesRegex(recovery.WonderTimeoutHold, "saved TSV"):
            self.resolve()

    def test_mismatched_query_agreement_controls_or_form_failure_keeps_claim(self):
        cases = [lambda record: record.update(agreement_sha256="changed"),
                 lambda record: record.update(job=dict(record["job"], end="2017-01")),
                 lambda record: record["controls"].update({"F_D77.V1": ["201701"]}),
                 lambda record: record["controls"].update(O_show_totals=0),
                 lambda record: record.update(agreement_reply_status=403),
                 lambda record: record.update(stage="agreement submission"),
                 lambda record: record.update(query_error="private explicit query error"),
                 lambda record: record.update(dialog_type="confirm")]
        for index, mutate in enumerate(cases):
            with self.subTest(case=index):
                record = timeout_receipt(self.engine, self.job, self.attempt, self.terms)
                mutate(record)
                self.engine.atomic_json(self.attempt / "receipt.json", record)
                with self.assertRaises(recovery.WonderTimeoutHold): self.resolve()
                self.assertEqual(self.engine.Control(self.engine.CONTROL).data["active"], self.active)
                self.assertEqual(self.engine.Control(self.engine.CONTROL).data["resolved"], [])

    def test_missing_or_malformed_receipt_does_not_clear_claim(self):
        path = self.attempt / "receipt.json"
        path.unlink()
        with self.assertRaises(recovery.WonderTimeoutHold): self.resolve()
        path.write_text("not valid JSON")
        with self.assertRaises(recovery.WonderTimeoutHold): self.resolve()
        self.assertEqual(self.engine.Control(self.engine.CONTROL).data["active"], self.active)

    def test_recorded_throttle_retains_the_longest_publisher_deadline(self):
        self.record.update(query_http_status=429, throttled=True,
                           cooldown_until_utc=(datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat())
        self.save_receipt()
        result, state = self.resolve()
        self.assertEqual(state["next_start_utc"], self.deadline)
        self.assertEqual(result["next_start_utc"], self.deadline)
        self.assertTrue(result["retry_allowed"])

    def test_missing_throttle_deadline_is_recorded_once_across_interruption(self):
        self.record.update(query_http_status=429, throttled=True)
        self.save_receipt()
        with self.engine.control_lock(self.engine.CONTROL):
            control = self.engine.Control(self.engine.CONTROL)
            control.data["next_start_utc"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
            control.save()
            actual_save = control.save
            calls = []
            def interrupted_save():
                calls.append(None)
                if len(calls) == 2:
                    raise RuntimeError("fixture interruption after durable throttle")
                actual_save()
            with patch.object(control, "save", side_effect=interrupted_save), self.assertRaises(recovery.WonderTimeoutHold):
                recovery.resolve_terminal_timeout(self.engine, control, self.manifest, self.terms)
        reloaded = self.engine.Control(self.engine.CONTROL)
        deadline = reloaded.data["next_start_utc"]
        self.assertIn(recovery.COOLDOWN_MARKER, reloaded.data["active"])
        self.assertGreater(self.engine.utc(deadline), datetime.now(timezone.utc) + timedelta(minutes=29))
        with self.engine.control_lock(self.engine.CONTROL), patch.object(reloaded, "throttle", side_effect=AssertionError("do not restart cooldown")):
            result = recovery.resolve_terminal_timeout(self.engine, reloaded, self.manifest, self.terms)
        self.assertEqual(reloaded.data["next_start_utc"], deadline)
        self.assertEqual(result["attempt_count"], 1)
        self.assertEqual(len(reloaded.data["resolved"]), 1)

    def test_all_outcome_controls_accept_the_real_collector_field_map(self):
        self.resolve()
        jobs = [job for job in self.manifest["jobs"] if job["database"] == "D77"]
        for index, job in enumerate(jobs):
            with self.subTest(job=job["job_id"]):
                self.start_attempt("controls-" + str(index), job)
                result, state = self.resolve()
                self.assertIsNone(state["active"])
                self.assertEqual(result["job"], self.engine.query(job))

    def test_monthly_split_is_pure_complete_and_idempotent(self):
        before = copy.deepcopy(self.manifest)
        revised, summary = recovery.split_pending_monthly_plan(self.engine, self.manifest)
        self.assertEqual(self.manifest, before)
        self.assertEqual(summary["parents_split"], 10)
        self.assertEqual(summary["additional_jobs"], 50)
        old_counts, new_counts = Counter(), Counter()
        for job in before["jobs"]: self.engine.count_months(old_counts, job)
        for job in revised["jobs"]: self.engine.count_months(new_counts, job)
        self.assertEqual(old_counts, new_counts)
        self.assertEqual(len(revised["jobs"]), len({job["job_id"] for job in revised["jobs"]}))
        for job in revised["jobs"]:
            if job["database"] == "D77" and job["frequency"] == "monthly":
                width = int(job["end"][-2:]) - int(job["start"][-2:]) + 1
                self.assertLessEqual(width, 1 if job["outcome"] == "drug-and-alcohol" else 2)
                parent = job["split_provenance"]["parent_query"]
                self.assertEqual(job["split_provenance"]["parent_query_sha256"], recovery.query_fingerprint(self.engine, parent))
        again, no_change = recovery.split_pending_monthly_plan(self.engine, revised)
        self.assertEqual(again, revised)
        self.assertFalse(no_change["changed"])

    def test_split_preserves_completed_protected_annual_and_d176_jobs(self):
        completed = self.manifest["jobs"][4]
        completed.update(state=self.engine.COMPLETED, receipt="collection_records/wonder/existing.json")
        protected = self.manifest["jobs"][2]["job_id"]
        revised, _ = recovery.split_pending_monthly_plan(self.engine, self.manifest, {protected})
        revised_jobs = {job["job_id"]: job for job in revised["jobs"]}
        for original in self.manifest["jobs"]:
            if (original["database"] == "D176" or original["frequency"] == "annual" or
                    original["state"] == self.engine.COMPLETED or original["job_id"] == protected):
                self.assertEqual(revised_jobs[original["job_id"]], original)

    def test_split_rejects_duplicate_identifiers_and_pending_saved_receipts(self):
        duplicate = copy.deepcopy(self.manifest)
        duplicate["jobs"].append(copy.deepcopy(duplicate["jobs"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            recovery.split_pending_monthly_plan(self.engine, duplicate)
        self.job["receipt"] = "collection_records/wonder/unreconciled.json"
        with self.assertRaisesRegex(ValueError, "reconciled"):
            recovery.split_pending_monthly_plan(self.engine, self.manifest)


if __name__ == "__main__":
    unittest.main()
