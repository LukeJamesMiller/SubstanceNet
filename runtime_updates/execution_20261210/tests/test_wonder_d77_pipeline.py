from contextlib import nullcontext
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "adapters"))
import source_pipeline as common
import wonder_d77_pipeline as adapter

ANNUAL_COLUMNS = ["Deaths", "Population", "Crude Rate", "Crude Rate Lower 95% Confidence Interval",
                  "Crude Rate Upper 95% Confidence Interval", "Crude Rate Standard Error"]
OUTCOMES = {"drug-and-alcohol": ("A,D1,D2,D3,D4", [])}


def d77_original(deaths=("Missing", "Suppressed", "0", "12"), year=2017):
    """The confirmed D77 header and marker vocabulary, with a complete native grid."""
    fields = ["Notes", "County", "County Code", "Year", "Year Code", "UCD - Drug/Alcohol Induced",
              "UCD - Drug/Alcohol Induced Code", *ANNUAL_COLUMNS]
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter="\t", quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    writer.writerow(fields)
    for index, (county, code, group) in enumerate([
        ("Autauga County, AL", "01001", "A"), ("Autauga County, AL", "01001", "D"),
        ("Baldwin County, AL", "01003", "A"), ("Baldwin County, AL", "01003", "D")]):
        writer.writerow(["", county, code, str(year), str(year),
                         "Alcohol-induced causes" if group == "A" else "Drug-induced causes", group,
                         deaths[index], "55000", "Unreliable", "Unreliable", "Unreliable", "Unreliable"])
    for line in ("---", "Suggested Citation:", "CDC WONDER Multiple Cause of Death, 1999-2020",
                 "Caveats:", "Missing denotes data unavailable in the source.", "Query Parameters:",
                 "Group By: County; Year; UCD - Drug/Alcohol Induced", "Calculate Rates Per: 100,000",
                 "Show Totals: Disabled", "Show Suppressed: True", "Show Zero Values: True"):
        writer.writerow([line])
    return stream.getvalue().encode("utf-8")


class FakeControl:
    def __init__(self):
        self.data = {"active": None}
        self.started = 0
        self.holds = []
    def remaining_wait(self): return 0
    def begin_network(self): self.started += 1
    def throttle(self, retry_after): self.holds.append(retry_after)


class FakePage:
    def __init__(self, status):
        self.status = status
        self.handlers = []
        self.text = "D77 CDC WONDER Multiple Cause of Death data-use agreement. " * 8
    def on(self, name, callback): self.handlers.append(callback)
    def route(self, *args): pass
    def goto(self, *args, **kwargs):
        response = SimpleNamespace(status=self.status, headers={"retry-after": "1800"})
        for callback in self.handlers: callback(response)
        return response
    def locator(self, name): return SimpleNamespace(inner_text=lambda: self.text)
    def get_by_role(self, *args, **kwargs):
        return SimpleNamespace(count=lambda: 1, click=lambda: (_ for _ in ()).throw(AssertionError("capture must not accept")))


class D77Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()

    def browser(self, status):
        page = FakePage(status)
        browser = SimpleNamespace(new_page=lambda **kwargs: page, close=Mock())
        playwright = SimpleNamespace(chromium=SimpleNamespace(launch=lambda **kwargs: browser))
        return SimpleNamespace(sync_playwright=lambda: nullcontext(playwright)), browser

    def test_public_capture_records_terms_without_acceptance(self):
        module, browser = self.browser(200)
        control = FakeControl()
        engine = SimpleNamespace(ENTRY={"D77": "https://wonder.cdc.gov/mcd-icd10.html"})
        with patch.dict(sys.modules, {"playwright.sync_api": module}):
            terms, receipt = adapter.capture_agreement(engine, control, self.base)
        self.assertGreater(terms.stat().st_size, 200)
        self.assertIn("D77", terms.read_text())
        self.assertNotIn("D176", terms.read_text())
        self.assertFalse(common.read(receipt)["accepted_during_capture"])
        self.assertEqual(control.started, 1)
        browser.close.assert_called_once()

    def test_429_extends_existing_cooldown_and_never_accepts(self):
        module, browser = self.browser(429)
        control = FakeControl()
        engine = SimpleNamespace(ENTRY={"D77": "https://wonder.cdc.gov/mcd-icd10.html"})
        with patch.dict(sys.modules, {"playwright.sync_api": module}), self.assertRaises(RuntimeError):
            adapter.capture_agreement(engine, control, self.base)
        self.assertEqual(control.holds, ["1800"])
        self.assertFalse((self.base / "d77-agreement.txt").exists())
        browser.close.assert_called_once()

    def test_finite_plan_requires_terms_before_each_query(self):
        jobs = [dict(job_id=f"D77-2017-{outcome}-annual-01", database="D77", outcome=outcome,
                     underlying=underlying, multiple_cause=[], group_induced_parent=outcome == "drug-and-alcohol",
                     frequency="annual", start="2017-01", end="2017-12", measures=ANNUAL_COLUMNS,
                     release_status="final", state="pending")
                for outcome, underlying in (("drug-and-alcohol", "A,D1,D2,D3,D4"),
                                            ("suicide", "Intentional self-harm (suicide)"))]
        plan = adapter.build_tasks(self.base / "repo", "snapshot", self.base / "work", ROOT, jobs)
        self.assertEqual(len(plan["tasks"]), 6)
        queries = [task for task in plan["tasks"] if task["id"] != "wonder-d77-agreement" and not task.get("writes_checkout", False)]
        self.assertEqual(len(queries), 2)
        self.assertTrue(all(task["dependencies"] == ["wonder-d77-agreement-register"] for task in queries))
        self.assertTrue(all(task["resources"] == ["host:wonder"] for task in queries))
        for task, job in zip(queries, jobs):
            fingerprint = adapter.planned_query_fingerprint(job)
            self.assertEqual(task["revision"], adapter.VERSION + ":" + fingerprint[:16])
            self.assertEqual(task["argv"][task["argv"].index("--query-fingerprint") + 1], fingerprint)
        self.assertTrue(all(task["revision"] == adapter.AGREEMENT_VERSION for task in plan["tasks"] if task not in queries))

    def test_confirmed_missing_marker_is_unavailable_and_original_is_unchanged(self):
        original = d77_original()
        before = hashlib.sha256(original).hexdigest()
        parsed = adapter.validate_d77_export(original, 2017, False, "drug-and-alcohol", None, ANNUAL_COLUMNS, OUTCOMES)
        self.assertEqual((parsed["rows"], parsed["counties"]), (4, 2))
        self.assertEqual(parsed["columns"][1:3], ["County", "County Code"])
        self.assertEqual(hashlib.sha256(original).hexdigest(), before)
        self.assertEqual(adapter.SOURCE_DEATH_MARKERS,
                         {"Missing": "unavailable_in_source", "Suppressed": "suppressed_by_source", "0": "released_zero"})

    def test_only_literal_missing_is_added_to_the_existing_death_rule(self):
        for marker in ("missing", "Unavailable", "", "9", "-1", "1.5"):
            with self.subTest(marker=marker), self.assertRaisesRegex(adapter.D77ValidationError, r"\[death-markers\]"):
                adapter.validate_d77_export(d77_original((marker, "Suppressed", "0", "12")), 2017, False,
                                            "drug-and-alcohol", None, ANNUAL_COLUMNS, OUTCOMES)

    def test_other_existing_validation_predicates_remain_enforced(self):
        original = d77_original()
        alterations = [(b'"2017"', b'"2018"', "requested-periods"),
                       (b'"01001"', b'"72001"', "county-identifiers"),
                       (b'"A"', b'"Z"', "induced-groups"),
                       (b"Show Totals: Disabled", b"Show Totals: Enabled", "totals-footer"),
                       (b"Show Suppressed: True", b"Show Suppressed: False", "required-footer"),
                       (b"Crude Rate Standard Error", b"Unknown Measure", "required-measures")]
        for prior, replacement, predicate in alterations:
            with self.subTest(predicate=predicate), self.assertRaisesRegex(adapter.D77ValidationError, predicate):
                adapter.validate_d77_export(original.replace(prior, replacement), 2017, False,
                                            "drug-and-alcohol", None, ANNUAL_COLUMNS, OUTCOMES)

    def test_registration_updates_only_the_completed_job(self):
        repo = self.base / "repo"
        snapshot = repo / "snapshots/snapshot"
        snapshot.mkdir(parents=True)
        common.save(snapshot / "manifest.json", {"snapshot": "snapshot", "files": {}})
        common.save(repo / "collection_records/wonder/job-plan.json", {"jobs": [
            {"job_id": "D77-2017-a-annual-01", "database": "D77", "state": "pending"},
            {"job_id": "D77-2017-b-annual-01", "database": "D77", "state": "pending"}]})
        work = self.base / "work"
        work.mkdir()
        receipt = work / "receipt.json"
        common.save(receipt, {"file_name": "original.tsv"})
        package = common.new_package("snapshot", "row_09")
        common.add_repository_file(package, receipt, "collection_records/wonder/D77-2017-a-annual-01.json")
        package["wonder_job_updates"] = {"D77-2017-a-annual-01": {"query": {"database": "D77"}}}
        common.finish(work, package)
        common.integrate(SimpleNamespace(repo=repo, snapshot="snapshot", candidate=work / "package", workspace=work / "import"))
        jobs = common.read(repo / "collection_records/wonder/job-plan.json")["jobs"]
        self.assertEqual(jobs[0]["state"], "validated-private-original")
        self.assertEqual(jobs[1]["state"], "pending")


def reference_collectors():
    """Use the real repository engine when running the offline integration suite."""
    candidates = [Path(os.environ.get("SUBSTANCENET_REPO", "/not-configured")) / "collectors",
                  ROOT / "collectors", ROOT.parent / "collectors",
                  ROOT.parent / "current_reference/collectors", ROOT.parent / "repo_reference/collectors",
                  ROOT / "tests/fixtures/wonder_reference/collectors"]
    return next((path for path in candidates if all((path / name).is_file()
                 for name in ("wonder_batch.py", "wonder_browser.py"))), None)


def load_reference_engine(test_case, base):
    """Load isolated bundled engine modules with every live browser start disabled."""
    modules = patch.dict(sys.modules)
    modules.start()
    test_case.addCleanup(modules.stop)
    playwright = ModuleType("playwright.sync_api")
    playwright.TimeoutError = TimeoutError
    playwright.sync_playwright = Mock(side_effect=AssertionError("Offline test cannot use the browser"))
    sys.modules["playwright.sync_api"] = playwright
    directory = reference_collectors()
    for name in ("wonder_browser", "wonder_batch"):
        spec = importlib.util.spec_from_file_location(name, directory / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    engine = sys.modules["wonder_batch"]
    engine.WORKSPACES = base / "production-jobs"
    engine.WORKSPACES.mkdir(mode=0o700)
    engine.CONTROL = base / "wonder-control"
    engine.CONTROL.mkdir(mode=0o700)
    return engine, sys.modules["wonder_browser"]


@unittest.skipUnless(reference_collectors(), "Set SUBSTANCENET_REPO to test against the installed WONDER engine")
class D77RecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.engine, self.browser = load_reference_engine(self, self.base)
        self.workspace = self.base / "task-workspace"
        self.workspace.mkdir(mode=0o700)
        self.repo = self.base / "repo"
        (self.repo / "collection_records/wonder").mkdir(parents=True)
        self.terms = b"Recorded exact public D77 agreement\n"
        (self.repo / "collection_records/wonder/d77-agreement.txt").write_bytes(self.terms)
        self.job = self.engine.plan()["jobs"][0]
        self.manifest = {"jobs": [self.job]}
        self.revision = "a" * 40
        self.attempt = self.engine.WORKSPACES / "previous-workspace/attempts" / (self.job["job_id"] + "-fixture")
        self.attempt.mkdir(parents=True, mode=0o700)
        self.original = self.attempt / (self.job["job_id"] + ".tsv")
        self.original.write_bytes(d77_original())
        self.record = dict(attempt_id=self.attempt.name, job=self.engine.query(self.job), collector_commit="b" * 40,
            address=self.engine.ENTRY["D77"], agreement_sha256=hashlib.sha256(self.terms).hexdigest(),
            stage="validate original", failure_type="AssertionError", clicked_utc="2026-12-10T00:00:00+00:00",
            downloaded_utc="2026-12-10T00:01:00+00:00", file_name=self.original.name,
            file_bytes=self.original.stat().st_size, sha256=hashlib.sha256(self.original.read_bytes()).hexdigest(),
            controls={"B_1": "D77.V9-level2", "B_2": "D77.V1-level1", "B_3": "D77.V25-level1",
                      "F_D77.V1": "2017", "F_D77.V25": ["A", "D1", "D2", "D3", "D4"],
                      "O_show_zeros": True, "O_show_suppressed": True, "O_show_totals": False})
        self.engine.atomic_json(self.attempt / "receipt.json", self.record)
        (self.attempt / "error.txt").write_bytes(b"original AssertionError evidence\n")
        self.active = dict(attempt=str(self.attempt), job=self.engine.query(self.job), started_utc="2026-12-10T00:00:00+00:00")
        self.deadline = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        self.engine.atomic_json(self.engine.CONTROL / "state.json", dict(schema=1, active=self.active,
            successes={"unrelated-success": {"retained": True}}, resolved=[], next_start_utc=self.deadline,
            legacy_cooldown_sha256="legacy-evidence"))
        self.original_receipt = (self.attempt / "receipt.json").read_bytes()

    def recover(self):
        with self.engine.control_lock(self.engine.CONTROL):
            control = self.engine.Control(self.engine.CONTROL)
            with adapter.d77_validation(self.engine, control, self.workspace):
                result = adapter.recover_active_attempt(self.engine, control, self.manifest, self.terms,
                                                        self.workspace, self.revision)
            return result, control.data

    def test_existing_control_recovers_missing_without_request_or_cooldown_change(self):
        before = self.original.read_bytes()
        with patch.object(self.engine, "run_one", side_effect=AssertionError("No redownload")):
            entry, state = self.recover()
        self.assertIsNone(state["active"])
        self.assertEqual(state["next_start_utc"], self.deadline)
        self.assertEqual(state["legacy_cooldown_sha256"], "legacy-evidence")
        self.assertEqual(state["successes"]["unrelated-success"], {"retained": True})
        self.assertEqual(len(state["resolved"]), 1)
        self.assertEqual(self.original.read_bytes(), before)
        self.assertEqual((self.attempt / "receipt.before-d77-recovery.json").read_bytes(), self.original_receipt)
        self.assertEqual((self.attempt / "error.txt").read_bytes(), b"original AssertionError evidence\n")
        receipt = common.read(self.attempt / "receipt.json")
        self.assertEqual(receipt["stage"], "validated export")
        self.assertEqual(receipt["collector_commit"], "b" * 40)
        self.assertEqual(receipt["failure_type"], "AssertionError")
        self.assertFalse(receipt["d77_validation_recovery"]["publisher_request_made"])
        self.assertEqual(receipt["validation_adapter"]["version"], adapter.VERSION)
        self.assertEqual(entry["receipt_sha256"], common.digest(self.attempt / "receipt.json"))
        report = common.read(self.workspace / adapter.DIAGNOSTIC_NAME)
        self.assertEqual(report["status"], "recovered")
        self.assertEqual(report["source_death_marker_counts"], {"Missing": 1, "Suppressed": 1, "0": 1})
        self.assertEqual(self.recover()[1], state)

    def test_collect_packages_recovered_original_and_reuses_success_on_rerun(self):
        args = SimpleNamespace(repo=self.repo, snapshot="fixture", workspace=self.workspace, job_id=self.job["job_id"])
        with patch.object(adapter, "load_engine", return_value=self.engine), \
             patch.object(adapter.subprocess, "check_output", return_value=self.revision), \
             patch.object(self.engine, "get_plan", return_value=self.manifest), \
             patch.object(self.engine, "check_program"), \
             patch.object(self.engine, "run_one", side_effect=AssertionError("No publisher request")), \
             patch.object(adapter, "wait_for_pacing", side_effect=AssertionError("Recovery must not wait for a request")), \
             patch.dict(os.environ):
            adapter.collect(args)
            receipt = (self.attempt / "receipt.json").read_bytes()
            adapter.collect(args)
        self.assertEqual((self.attempt / "receipt.json").read_bytes(), receipt)
        package = common.read(self.workspace / "package/package.json")
        self.assertEqual(package["files"][self.original.name]["sha256"], common.digest(self.original))
        self.assertEqual(set(package["wonder_job_updates"]), {self.job["job_id"]})
        sidecar = common.read(self.workspace / (self.original.name + ".sidecar.json"))
        self.assertEqual(sidecar["source_death_markers"]["Missing"], "unavailable_in_source")

    def test_missing_or_partial_original_keeps_claim_and_original_receipt(self):
        self.original.rename(self.original.with_suffix(".tsv.incoming"))
        with self.assertRaisesRegex(adapter.D77RecoveryHold, "WONDER recovery hold"):
            self.recover()
        state = common.read(self.engine.CONTROL / "state.json")
        self.assertEqual(state["active"], self.active)
        self.assertEqual(state["next_start_utc"], self.deadline)
        self.assertEqual(state["resolved"], [])
        self.assertEqual((self.attempt / "receipt.json").read_bytes(), self.original_receipt)
        self.assertFalse((self.attempt / "receipt.before-d77-recovery.json").exists())
        self.assertTrue(self.original.with_suffix(".tsv.incoming").exists())

    def test_changed_original_hash_or_controls_cannot_be_promoted(self):
        for alteration in ("hash", "controls", "agreement", "query"):
            with self.subTest(alteration=alteration):
                original = d77_original()
                self.original.write_bytes(original.replace(b'"12"', b'"13"') if alteration == "hash" else original)
                record = {**self.record, "controls": dict(self.record["controls"])}
                if alteration == "controls": record["controls"]["F_D77.V1"] = "2018"
                if alteration == "agreement": record["agreement_sha256"] = "different"
                if alteration == "query": record["job"] = {**record["job"], "outcome": "suicide"}
                self.engine.atomic_json(self.attempt / "receipt.json", record)
                before = (self.attempt / "receipt.json").read_bytes()
                with self.assertRaises(adapter.D77RecoveryHold): self.recover()
                self.assertEqual(common.read(self.engine.CONTROL / "state.json")["active"], self.active)
                self.assertEqual((self.attempt / "receipt.json").read_bytes(), before)
                self.assertFalse((self.attempt / "receipt.before-d77-recovery.json").exists())

    def test_other_invalid_marker_has_exact_diagnostic_and_retains_claim(self):
        body = d77_original(("Unavailable", "Suppressed", "0", "12"))
        self.original.write_bytes(body)
        self.record.update(file_bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        self.engine.atomic_json(self.attempt / "receipt.json", self.record)
        with self.assertRaisesRegex(adapter.D77ValidationError, r"D77 validation \[death-markers\]"):
            self.recover()
        report = common.read(self.workspace / adapter.DIAGNOSTIC_NAME)
        self.assertEqual(report["validation_check"], "death-markers")
        self.assertEqual(report["columns"][1:3], ["County", "County Code"])
        self.assertEqual(common.read(self.engine.CONTROL / "state.json")["active"], self.active)

    def test_recovery_survives_interruption_after_receipt_write_before_ledger_save(self):
        with self.engine.control_lock(self.engine.CONTROL):
            control = self.engine.Control(self.engine.CONTROL)
            with adapter.d77_validation(self.engine, control, self.workspace), \
                 patch.object(control, "save", side_effect=RuntimeError("simulated interrupted ledger write")), \
                 self.assertRaises(adapter.D77RecoveryHold):
                adapter.recover_active_attempt(self.engine, control, self.manifest, self.terms, self.workspace, self.revision)
        self.assertEqual(common.read(self.engine.CONTROL / "state.json")["active"], self.active)
        self.assertEqual(common.read(self.attempt / "receipt.json")["stage"], "validated export")
        entry, state = self.recover()
        self.assertIsNone(state["active"])
        self.assertEqual(len(state["resolved"]), 1)
        self.assertEqual((self.attempt / "receipt.before-d77-recovery.json").read_bytes(), self.original_receipt)

    def test_d176_validator_is_unchanged_and_runtime_hooks_are_restored(self):
        original_engine, original_browser = self.engine.validate_export, self.browser.validate_export
        control = self.engine.Control(self.engine.CONTROL)
        with adapter.d77_validation(self.engine, control, self.workspace):
            with self.assertRaises(AssertionError):
                self.engine.validate_export(d77_original(year=2018), 2018, False, "drug-and-alcohol", None)
        self.assertIs(self.engine.validate_export, original_engine)
        self.assertIs(self.browser.validate_export, original_browser)

    def test_fresh_run_one_uses_same_missing_rule_and_records_adapter_provenance(self):
        state = common.read(self.engine.CONTROL / "state.json")
        state["active"] = None
        self.engine.atomic_json(self.engine.CONTROL / "state.json", state)
        body = d77_original()

        def offline_inspect(job, attempt, terms, record, *callbacks):
            original = attempt / (job["job_id"] + ".tsv")
            original.write_bytes(body)
            record.update({key: value for key, value in self.record.items()
                           if key not in ("attempt_id", "collector_commit", "failure_type")})
            record.update(self.browser.validate_export(body, 2017, False, job["outcome"], None))

        with self.engine.control_lock(self.engine.CONTROL):
            control = self.engine.Control(self.engine.CONTROL)
            with patch.object(self.engine, "inspect", side_effect=offline_inspect), \
                 adapter.d77_validation(self.engine, control, self.workspace):
                entry = self.engine.run_one(control, self.workspace, self.job, self.terms, self.revision)
        record = common.read(Path(entry["attempt"]) / "receipt.json")
        self.assertEqual(record["stage"], "validated export")
        self.assertEqual(record["validation_adapter"]["version"], adapter.VERSION)
        self.assertEqual(record["collector_commit"], self.revision)
        self.assertEqual((Path(entry["attempt"]) / self.original.name).read_bytes(), body)
        self.assertIsNone(control.data["active"])

    def test_unrecognized_or_throttled_active_attempt_is_never_cleared(self):
        for alteration in ("other-database", "throttled", "unvalidated-stage"):
            with self.subTest(alteration=alteration):
                state = common.read(self.engine.CONTROL / "state.json")
                state["active"] = {**self.active, "job": dict(self.active["job"])}
                record = dict(self.record)
                if alteration == "other-database": state["active"]["job"]["database"] = "D176"
                if alteration == "throttled": record["throttled"] = True
                if alteration == "unvalidated-stage": record["stage"] = "submit query and download TSV"
                self.engine.atomic_json(self.engine.CONTROL / "state.json", state)
                self.engine.atomic_json(self.attempt / "receipt.json", record)
                with self.assertRaises(adapter.D77RecoveryHold): self.recover()
                self.assertEqual(common.read(self.engine.CONTROL / "state.json"), state)

    def test_lock_contention_prevents_recovery_from_touching_an_active_worker(self):
        with self.engine.control_lock(self.engine.CONTROL):
            with self.assertRaises(BlockingIOError):
                self.recover()
        self.assertEqual(common.read(self.engine.CONTROL / "state.json")["active"], self.active)
        self.assertEqual((self.attempt / "receipt.json").read_bytes(), self.original_receipt)


if __name__ == "__main__": unittest.main()
