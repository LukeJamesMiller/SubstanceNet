"""Offline integration of the pinned WONDER engine, adapter, and scoped Git commits."""
from collections import Counter
import copy
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_wonder_d77_pipeline as reference_fixtures
import test_wonder_timeout_recovery as timeout_fixtures

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "adapters"))
import source_pipeline as common
import substancenet_execution_publication as publication
import wonder_d77_pipeline as adapter
import wonder_timeout_recovery as timeout_recovery

PLAN_PATH = "collection_records/wonder/job-plan.json"


def monthly_original(job, periods):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter="\t", quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    grouped = job["group_induced_parent"]
    columns = ["Notes", "County", "County Code", "Month", "Month Code"]
    if grouped:
        columns.extend(["UCD - Drug/Alcohol Induced", "UCD - Drug/Alcohol Induced Code"])
    writer.writerow([*columns, "Deaths"])
    for county, county_code in (("Autauga County, AL", "01001"), ("Baldwin County, AL", "01003")):
        for period in periods:
            for group in (("A", "D") if grouped else (None,)):
                row = ["", county, county_code, period, period]
                if grouped:
                    row.extend(["Alcohol-induced causes" if group == "A" else "Drug-induced causes", group])
                writer.writerow([*row, "Missing"])
    footer = ["---", "Suggested Citation:", "CDC WONDER Multiple Cause of Death, 1999-2020",
              "Caveats:", "Missing denotes data unavailable in the source.", "Query Parameters:"]
    if job["outcome"] == "suicide":
        footer.append("Intentional self-harm (suicide)")
    elif job["multiple_cause"]:
        footer.extend(["MCD - ICD-10 Codes: " + "; ".join(job["multiple_cause"]),
                       "UCD: X40-X44; X60-X64; X85; Y10-Y14"])
    footer.extend(["Group By: County; Month", "Show Totals: Disabled", "Show Suppressed: True",
                   "Show Zero Values: True"])
    for line in footer:
        writer.writerow([line])
    return stream.getvalue().encode("utf-8")


@unittest.skipUnless(reference_fixtures.reference_collectors(), "Bundled WONDER engine is required")
class WonderV4IntegrationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.engine, self.browser = reference_fixtures.load_reference_engine(self, self.base)
        self.workspace = self.base / "preparation"
        self.workspace.mkdir(mode=0o700)
        self.state_directory = self.base / "execution-state"
        self.state_directory.mkdir(mode=0o700)
        self.repo = self.base / "repo"
        (self.repo / "collection_records/wonder").mkdir(parents=True)
        (self.repo / "collectors").mkdir()
        for name in ("wonder_batch.py", "wonder_browser.py"):
            shutil.copyfile(reference_fixtures.reference_collectors() / name, self.repo / "collectors" / name)
        self.manifest = self.engine.plan()
        self.terms = b"Recorded exact public D77 agreement\n"
        (self.repo / "collection_records/wonder/d77-agreement.txt").write_bytes(self.terms)
        (self.repo / "README.md").write_text("Original owner text\n")
        self.engine.atomic_json(self.repo / PLAN_PATH, self.manifest)
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("config", "user.name", "Offline WONDER Test")
        self.git("config", "user.email", "offline@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("add", "--", PLAN_PATH, "collection_records/wonder/d77-agreement.txt", "collectors", "README.md")
        self.git("commit", "--quiet", "-m", "approved WONDER fixture")
        self.revision = self.git("rev-parse", "HEAD")
        self.deadline = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        self.engine.atomic_json(self.engine.CONTROL / "state.json", dict(schema=1, active=None,
            successes={}, resolved=[], next_start_utc=self.deadline, legacy_cooldown_sha256="legacy-evidence"))
        self.publisher = publication.GitPublication(self.repo, self.state_directory, lambda *a, **k: None,
                                                    enabled=False)

    def git(self, *arguments):
        return subprocess.run(["git", "-C", str(self.repo), *arguments], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.strip()

    def job(self, outcome="drug-and-alcohol", frequency="monthly", start="2017-01"):
        return next(job for job in self.manifest["jobs"]
                    if (job["database"], job["outcome"], job["frequency"], job["start"]) ==
                    ("D77", outcome, frequency, start))

    def state(self):
        return common.read(self.engine.CONTROL / "state.json")

    def save_state(self, state):
        self.engine.atomic_json(self.engine.CONTROL / "state.json", state)

    def commit_manifest(self):
        self.engine.atomic_json(self.repo / PLAN_PATH, self.manifest)
        self.git("add", "--", PLAN_PATH)
        self.git("commit", "--quiet", "-m", "fixture collection state")
        self.revision = self.git("rev-parse", "HEAD")

    def prepare_plan(self):
        with self.engine.control_lock(self.engine.CONTROL), \
             patch.object(self.engine, "run_one", side_effect=AssertionError("Preparation cannot collect")) as run_one, \
             patch.object(self.engine.Control, "begin_network", side_effect=AssertionError("Preparation cannot request")) as request, \
             patch.object(adapter, "capture_agreement", side_effect=AssertionError("Preparation cannot capture terms")) as capture:
            result = adapter.prepare_locked_plan(self.engine, self.engine.Control(self.engine.CONTROL),
                                                 self.repo, self.workspace, self.publisher)
            run_one.assert_not_called()
            request.assert_not_called()
            capture.assert_not_called()
            self.browser.sync_playwright.assert_not_called()
            return result

    def save_original(self, job, *, validation_failed=False):
        attempt = self.engine.WORKSPACES / "saved-originals/attempts" / (job["job_id"] + "-fixture")
        attempt.mkdir(parents=True, mode=0o700)
        record = timeout_fixtures.timeout_receipt(self.engine, job, attempt, self.terms)
        record.pop("failure_type")
        record["collector_commit"] = self.revision
        monthly = job["frequency"] == "monthly"
        periods = record["controls"]["F_D77.V1"] if monthly else None
        body = monthly_original(job, periods) if monthly else reference_fixtures.d77_original()
        original = attempt / (job["job_id"] + ".tsv")
        original.write_bytes(body)
        record.update(file_name=original.name, file_bytes=len(body), sha256=hashlib.sha256(body).hexdigest(),
                      downloaded_utc="2026-12-10T00:01:00+00:00")
        with adapter.d77_validation(self.engine, self.engine.Control(self.engine.CONTROL), self.workspace):
            record.update(self.engine.validate_export(body, 2017, monthly, job["outcome"], periods))
            self.engine.atomic_json(attempt / "receipt.json", record)
            self.engine.validate_artifact(attempt, job, self.terms)
        if validation_failed:
            record.update(stage="validate original", failure_type="AssertionError")
            self.engine.atomic_json(attempt / "receipt.json", record)
            (attempt / "error.txt").write_bytes(b"Original Missing marker validation failure\n")
        return attempt, original, self.engine.staged_entry(attempt, job)

    def save_active_timeout(self, job, status=None):
        attempt = self.engine.WORKSPACES / "interrupted/attempts" / (job["job_id"] + "-timeout")
        attempt.mkdir(parents=True, mode=0o700)
        record = timeout_fixtures.timeout_receipt(self.engine, job, attempt, self.terms)
        if status is not None:
            record["query_http_status"] = status
        self.engine.atomic_json(attempt / "receipt.json", record)
        (attempt / "error.txt").write_bytes(b"Terminal browser download timeout\n")
        (attempt / "submit-page.txt").write_bytes(b"Retained private publisher response\n")
        (attempt / "unfinished.tsv.incoming").write_bytes(b"Unfinished response bytes\n")
        state = self.state()
        state["active"] = dict(attempt=str(attempt), job=self.engine.query(job),
                               started_utc="2026-12-10T00:00:00+00:00")
        self.save_state(state)
        return attempt

    def collect_args(self, job, name):
        workspace = self.base / name
        workspace.mkdir(mode=0o700)
        return SimpleNamespace(repo=self.repo, snapshot="fixture", workspace=workspace,
                               job_id=job["job_id"], query_fingerprint=adapter.planned_query_fingerprint(job))

    def offline_inspector(self, rejected_job, calls, status=None):
        def inspect(job, attempt, terms, record, begin_network, throttle, before_request):
            calls.append(self.engine.query(job))
            before_request()
            begin_network()
            fixture = timeout_fixtures.timeout_receipt(self.engine, job, attempt, terms)
            fixture.pop("collector_commit")
            fixture.pop("failure_type")
            record.update(fixture)
            if job["job_id"] == rejected_job["job_id"]:
                if status is not None:
                    record["query_http_status"] = status
                (attempt / "submit-page.txt").write_bytes(b"Retained terminal response\n")
                (attempt / "unfinished.tsv.incoming").write_bytes(b"Partial bytes retained\n")
                raise TimeoutError("offline terminal download timeout")
            body = reference_fixtures.d77_original()
            original = attempt / (job["job_id"] + ".tsv")
            original.write_bytes(body)
            record.update(file_name=original.name, file_bytes=len(body), sha256=hashlib.sha256(body).hexdigest(),
                          downloaded_utc="2026-12-10T00:01:00+00:00")
            record.update(self.browser.validate_export(body, 2017, False, job["outcome"], None))
        return inspect

    def test_prepare_refuses_running_supervisor_before_plan_or_control_changes(self):
        plan_before, state_before = (self.repo / PLAN_PATH).read_bytes(), self.state()
        args = SimpleNamespace(repo=self.repo, workspace=self.workspace)
        with patch.object(adapter, "load_engine", return_value=self.engine), \
             patch.object(adapter, "runtime_state_directory", return_value=self.state_directory), \
             patch.object(adapter, "prepare_locked_plan", side_effect=AssertionError("Must stop at supervisor lock")) as prepare, \
             adapter.preparation_lock(self.repo), \
             self.assertRaisesRegex(RuntimeError, "agent is running"):
            adapter.prepare(args)
        prepare.assert_not_called()
        self.assertEqual((self.repo / PLAN_PATH).read_bytes(), plan_before)
        self.assertEqual(self.state(), state_before)

    def test_prepare_refuses_an_active_wonder_worker(self):
        plan_before, state_before = (self.repo / PLAN_PATH).read_bytes(), self.state()
        args = SimpleNamespace(repo=self.repo, workspace=self.workspace)
        with patch.object(adapter, "load_engine", return_value=self.engine), \
             patch.object(adapter, "runtime_state_directory", return_value=self.state_directory), \
             self.engine.control_lock(self.engine.CONTROL), self.assertRaises(BlockingIOError):
            adapter.prepare(args)
        self.assertEqual((self.repo / PLAN_PATH).read_bytes(), plan_before)
        self.assertEqual(self.state(), state_before)

    def test_prepare_commits_exact_scope_and_preserves_saved_and_unrelated_work(self):
        completed = self.job("suicide")
        completed.update(state=self.engine.COMPLETED, receipt="collection_records/wonder/completed.json",
                         original_sha256="f" * 64)
        staged = self.job()
        attempt, original, entry = self.save_original(staged)
        original_before, receipt_before = original.read_bytes(), (attempt / "receipt.json").read_bytes()
        self.job("heroin")["state"] = "failed"
        state_before = self.state()
        state_before["successes"][staged["job_id"]] = entry
        self.save_state(state_before)
        self.commit_manifest()
        prior = copy.deepcopy(self.manifest)
        (self.repo / "README.md").write_text("Unrelated owner edit\n")
        result = self.prepare_plan()
        self.assertTrue(result["changed"])
        prepared = self.engine.get_plan(self.repo, result["commit"])
        self.engine.check_program(self.repo, result["commit"])
        by_id = {job["job_id"]: job for job in prepared["jobs"]}
        coverage_before, coverage_after = Counter(), Counter()
        for job in prior["jobs"]:
            self.engine.count_months(coverage_before, job)
            if (job["database"] != "D77" or job["frequency"] == "annual" or job["state"] != "pending"
                    or job["job_id"] == staged["job_id"]):
                self.assertEqual(by_id[job["job_id"]], job)
        for job in prepared["jobs"]:
            self.engine.count_months(coverage_after, job)
            if (job["database"] == "D77" and job["frequency"] == "monthly" and job["state"] == "pending"
                    and job["job_id"] != staged["job_id"]):
                self.assertLessEqual(int(job["end"][-2:]) - int(job["start"][-2:]) + 1,
                                     1 if job["outcome"] == "drug-and-alcohol" else 2)
        self.assertEqual(coverage_after, coverage_before)
        self.assertEqual(self.git("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"), PLAN_PATH)
        self.assertEqual(self.git("show", "HEAD:README.md"), "Original owner text")
        self.assertEqual((self.repo / "README.md").read_text(), "Unrelated owner edit\n")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.assertEqual(original.read_bytes(), original_before)
        self.assertEqual((attempt / "receipt.json").read_bytes(), receipt_before)
        self.assertEqual(self.state(), state_before)

    def test_prepare_rerun_is_idempotent(self):
        first = self.prepare_plan()
        plan_before, state_before = (self.repo / PLAN_PATH).read_bytes(), self.state()
        second = self.prepare_plan()
        self.assertFalse(second["changed"])
        self.assertEqual(second["commit"], first["commit"])
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "2")
        self.assertEqual((self.repo / PLAN_PATH).read_bytes(), plan_before)
        self.assertEqual(self.state(), state_before)

    def test_prepare_recovers_a_crash_after_plan_write_before_commit(self):
        committed_before = self.git("rev-parse", "HEAD")
        with patch.object(self.publisher, "commit_paths", side_effect=RuntimeError("interrupted before commit")), \
             self.assertRaisesRegex(RuntimeError, "interrupted before commit"):
            self.prepare_plan()
        self.assertEqual(self.git("rev-parse", "HEAD"), committed_before)
        prepared_bytes = (self.repo / PLAN_PATH).read_bytes()
        journal = common.read(self.workspace / "prepared-plan.json")
        self.assertEqual(journal["after_sha256"], hashlib.sha256(prepared_bytes).hexdigest())
        self.assertNotEqual(journal["after_sha256"], journal["before_sha256"])
        result = self.prepare_plan()
        self.assertNotEqual(result["commit"], committed_before)
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "2")
        self.assertEqual((self.repo / PLAN_PATH).read_bytes(), prepared_bytes)
        self.assertEqual(self.git("diff", "--name-only"), "")
        self.assertEqual(self.git("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"), PLAN_PATH)
        self.assertEqual(self.engine.get_plan(self.repo, result["commit"]), common.read(self.repo / PLAN_PATH))
        self.assertFalse(self.prepare_plan()["changed"])

    def test_prepare_preserves_existing_index_and_unrelated_plan_edits(self):
        plan_before, state_before = (self.repo / PLAN_PATH).read_bytes(), self.state()
        (self.repo / "README.md").write_text("Staged owner edit\n")
        self.git("add", "--", "README.md")
        with self.assertRaisesRegex(RuntimeError, "staged work"):
            self.prepare_plan()
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "README.md")
        self.assertEqual((self.repo / PLAN_PATH).read_bytes(), plan_before)
        self.assertEqual(self.state(), state_before)
        self.git("reset", "--", "README.md")
        altered = dict(self.manifest, owner_note="Uncommitted plan annotation")
        self.engine.atomic_json(self.repo / PLAN_PATH, altered)
        altered_before = (self.repo / PLAN_PATH).read_bytes()
        with self.assertRaisesRegex(RuntimeError, "unrelated uncommitted changes"):
            self.prepare_plan()
        self.assertEqual((self.repo / PLAN_PATH).read_bytes(), altered_before)
        self.assertEqual(self.state(), state_before)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.revision)

    def test_prepare_resolves_old_query_before_splitting_and_retains_timeout_evidence(self):
        job = self.job()
        old_query = copy.deepcopy(job)
        attempt = self.save_active_timeout(job, status=400)
        evidence = {path.name: path.read_bytes() for path in attempt.iterdir()}
        result = self.prepare_plan()
        prepared = self.engine.get_plan(self.repo, result["commit"])
        replacement = next(item for item in prepared["jobs"] if item["job_id"] == job["job_id"])
        state = self.state()
        self.assertIsNone(state["active"])
        self.assertEqual(len(state["resolved"]), 1)
        resolution = state["resolved"][0]
        self.assertEqual(resolution["job"], self.engine.query(old_query))
        self.assertTrue(resolution["requires_window_split"])
        self.assertFalse(resolution["retry_allowed"])
        self.assertFalse(resolution["publisher_request_made"])
        self.assertEqual(replacement["end"], "2017-01")
        control = self.engine.Control(self.engine.CONTROL)
        self.assertEqual(timeout_recovery.query_attempt_count(self.engine, control, old_query), 1)
        self.assertEqual(timeout_recovery.query_attempt_count(self.engine, control, replacement), 0)
        self.assertEqual(state["next_start_utc"], self.deadline)
        self.assertEqual({path.name: path.read_bytes() for path in attempt.iterdir()}, evidence)

    def test_prepare_recovers_download_validation_before_protecting_its_query(self):
        job = self.job()
        attempt, original, entry = self.save_original(job, validation_failed=True)
        original_before, receipt_before = original.read_bytes(), (attempt / "receipt.json").read_bytes()
        state = self.state()
        state["active"] = dict(attempt=entry["attempt"], job=self.engine.query(job),
                               started_utc="2026-12-10T00:00:00+00:00")
        self.save_state(state)
        result = self.prepare_plan()
        prepared = self.engine.get_plan(self.repo, result["commit"])
        self.assertEqual(next(item for item in prepared["jobs"] if item["job_id"] == job["job_id"]), job)
        self.assertEqual(original.read_bytes(), original_before)
        self.assertEqual((attempt / "receipt.before-d77-recovery.json").read_bytes(), receipt_before)
        self.assertEqual((attempt / "error.txt").read_bytes(), b"Original Missing marker validation failure\n")
        receipt = common.read(attempt / "receipt.json")
        self.assertEqual(receipt["stage"], "validated export")
        self.assertFalse(receipt["d77_validation_recovery"]["publisher_request_made"])
        self.assertIsNone(self.state()["active"])
        self.assertEqual(self.state()["successes"][job["job_id"]]["job"], self.engine.query(job))
        self.assertEqual(self.state()["next_start_utc"], self.deadline)

    def test_queue_query_identity_changes_with_end_date_but_not_collection_state(self):
        job = copy.deepcopy(self.job())
        revised = dict(job, end="2017-01")
        original_plan = adapter.build_tasks(self.repo, "fixture", self.base / "queue", ROOT, [job])
        revised_plan = adapter.build_tasks(self.repo, "fixture", self.base / "queue", ROOT, [revised])
        original = next(task for task in original_plan["tasks"] if "--job-id" in task["argv"])
        changed = next(task for task in revised_plan["tasks"] if "--job-id" in task["argv"])
        self.assertEqual(original["id"], changed["id"])
        self.assertNotEqual(original["revision"], changed["revision"])
        self.assertNotEqual(original["argv"], changed["argv"])
        for current_job, task in ((job, original), (revised, changed)):
            fingerprint = timeout_recovery.query_fingerprint(self.engine, current_job)
            self.assertEqual(adapter.planned_query_fingerprint(current_job), fingerprint)
            self.assertEqual(task["argv"][task["argv"].index("--query-fingerprint") + 1], fingerprint)
        self.assertEqual(adapter.planned_query_fingerprint(job),
                         adapter.planned_query_fingerprint(dict(job, state=self.engine.COMPLETED, receipt="saved.json")))

    def test_collect_checks_queued_query_against_current_plan_while_holding_wonder_lock(self):
        args = self.collect_args(self.job(), "stale-query-workspace")
        self.prepare_plan()
        state_before = self.state()
        get_plan = self.engine.get_plan
        def locked_plan(repository, revision):
            with self.assertRaises(BlockingIOError), self.engine.control_lock(self.engine.CONTROL):
                pass
            return get_plan(repository, revision)
        with patch.object(adapter, "load_engine", return_value=self.engine), \
             patch.object(self.engine, "get_plan", side_effect=locked_plan), \
             patch.object(self.engine, "run_one", side_effect=AssertionError("Stale query cannot run")) as run_one, \
             patch.dict(adapter.os.environ), self.assertRaisesRegex(adapter.D77RecoveryHold, "query plan changed"):
            adapter.collect(args)
        run_one.assert_not_called()
        self.assertEqual(self.state(), state_before)
        self.assertFalse((args.workspace / "package").exists())

    def test_timeout_retries_once_then_restart_stays_exhausted_and_next_job_collects(self):
        job = self.job()
        next_job = self.job(frequency="annual")
        args, next_args = self.collect_args(job, "timeout-query"), self.collect_args(next_job, "next-query")
        calls = []
        with patch.object(adapter, "load_engine", return_value=self.engine), \
             patch.object(self.engine, "inspect", side_effect=self.offline_inspector(job, calls)), \
             patch.object(self.engine, "check_space"), patch.object(adapter, "wait_for_pacing") as pacing, \
             patch.dict(adapter.os.environ):
            with self.assertRaisesRegex(RuntimeError, "retry.*exhausted"):
                adapter.collect(args)
            self.assertEqual(calls, [self.engine.query(job)] * 2)
            self.assertEqual(pacing.call_count, 2)
            state = self.state()
            self.assertIsNone(state["active"])
            self.assertEqual(len(state["resolved"]), 2)
            self.assertEqual([item["retry_allowed"] for item in state["resolved"]], [True, False])
            for resolution in state["resolved"]:
                attempt = Path(resolution["attempt"])
                self.assertEqual((attempt / "unfinished.tsv.incoming").read_bytes(), b"Partial bytes retained\n")
                self.assertEqual(resolution["evidence"]["receipt"]["sha256"], common.digest(attempt / "receipt.json"))
                self.assertFalse(list(attempt.glob("*.tsv")))
            with self.assertRaisesRegex(RuntimeError, "retry.*exhausted"):
                adapter.collect(args)
            self.assertEqual(calls, [self.engine.query(job)] * 2)
            self.assertEqual(pacing.call_count, 2)
            adapter.collect(next_args)
        self.assertEqual(calls, [self.engine.query(job)] * 2 + [self.engine.query(next_job)])
        self.assertIsNone(self.state()["active"])
        self.assertEqual(len(self.state()["resolved"]), 2)
        self.assertEqual(set(self.state()["successes"]), {next_job["job_id"]})
        self.assertEqual(self.state()["next_start_utc"], self.deadline)
        package = common.read(next_args.workspace / "package/package.json")
        self.assertEqual(set(package["wonder_job_updates"]), {next_job["job_id"]})
        self.assertEqual(package["files"][next_job["job_id"] + ".tsv"]["sha256"],
                         hashlib.sha256(reference_fixtures.d77_original()).hexdigest())

    def test_http_400_query_is_not_retried_after_resolution_or_restart(self):
        job = self.job()
        args = self.collect_args(job, "rejected-query")
        calls = []
        with patch.object(adapter, "load_engine", return_value=self.engine), \
             patch.object(self.engine, "inspect", side_effect=self.offline_inspector(job, calls, status=400)), \
             patch.object(self.engine, "check_space"), patch.object(adapter, "wait_for_pacing") as pacing, \
             patch.dict(adapter.os.environ):
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    adapter.collect(args)
                self.assertEqual(calls, [self.engine.query(job)])
        self.assertEqual(pacing.call_count, 1)
        self.assertIsNone(self.state()["active"])
        self.assertEqual(len(self.state()["resolved"]), 1)
        self.assertEqual(self.state()["resolved"][0]["classification"], "query-rejected")
        self.assertFalse(self.state()["resolved"][0]["retry_allowed"])


if __name__ == "__main__":
    unittest.main()
