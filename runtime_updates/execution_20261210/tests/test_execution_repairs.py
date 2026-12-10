"""Offline repair-selection checks; no model client or remote requests."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from substancenet_execution_repairs import MAX_CONTEXT_BYTES, MAX_SUPERSEDED_ATTEMPTS, REQUEST_PROTOCOL_VERSION, RepairPolicy


LEGACY_PROTOCOL_ERROR = (
    "BadRequestError: Error code: 400 - {'error': {'message': \"Unknown parameter: "
    "'input[2].async_'. Did you mean 'async'?\", 'type': 'invalid_request_error'}}"
)


class RepairPolicyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state = Path(temporary.name)
        self.events = []
        self.plan = {"id": "fixture-plan", "tasks": [self.task("batch-1"), self.task("batch-2"), self.task("batch-3")]}

    @staticmethod
    def task(identifier, revision="1"):
        return {"id": identifier, "argv": ["{python}", "{repo}/collectors/parse_table.py", "--input", identifier + ".tsv"],
                "revision": revision}

    @staticmethod
    def failure(identifier, message="ValueError: expected a numeric observation", **details):
        return {"id": identifier, "state": "failed", "message": message, **details}

    def policy(self, run_id="run-one", **options):
        return RepairPolicy(self.state, run_id, lambda event, **details: self.events.append((event, details)), **options)

    def legacy_attempt(self, failure=None, state="blocked", message=LEGACY_PROTOCOL_ERROR, run_id="run-one"):
        failure = failure or self.failure("batch-1")
        policy = self.policy(run_id)
        packet = policy.select([failure], self.plan)
        self.assertIsNotNone(packet)
        policy.finish(packet, state, message)
        path = self.state / "execution/repair_attempts.json"
        document = json.loads(path.read_text())
        for key in packet["cause_keys"]:
            document["attempts"][key].pop("request_protocol")
        path.write_text(json.dumps(document))
        return packet, document

    @staticmethod
    def wonder_plan():
        jobs = ["D77-2017-drug-and-alcohol-annual-01", "D77-2017-suicide-monthly-01", "D77-2017-heroin-monthly-01"]
        return {"id": "wonder-fixture", "tasks": [
            {"id": "sources:wonder-" + job.lower(),
             "argv": ["{python}", "{repo}/adapters/wonder_d77_pipeline.py", "collect", "--job-id", job],
             "revision": "1"} for job in jobs]}

    def test_shared_failures_make_one_persisted_packet(self):
        policy = self.policy()
        packet = policy.select([self.failure("batch-2"), self.failure("batch-1")], self.plan)
        self.assertEqual(len(packet["cause_keys"]), 1)
        self.assertEqual(len(packet["context"]["failed_tasks"]), 1)
        self.assertEqual(packet["context"]["failed_tasks"][0]["id"], "batch-1")
        self.assertEqual(packet["handled_failure_ids"], ["batch-1", "batch-2"])
        cached = json.loads((self.state / "execution/repair_attempts.json").read_text())
        self.assertEqual(cached["attempts"][packet["cause_keys"][0]]["state"], "selected")
        policy.finish(packet, "complete", "A focused fixture passed.")
        self.assertEqual(policy.summary()["state"], "complete")
        self.assertEqual(policy.summary()["packets_started"], 1)

    def test_growing_failed_cohort_does_not_create_new_paid_packet(self):
        policy = self.policy()
        self.assertIsNotNone(policy.select([self.failure("batch-1")], self.plan))
        self.assertIsNone(policy.select([self.failure("batch-1"), self.failure("batch-2"), self.failure("batch-3")], self.plan))
        self.assertEqual(policy.summary()["packets_started"], 1)
        self.assertEqual(policy.summary()["unchanged_failures"], 3)

    def test_restart_suppresses_even_an_unfinished_attempt(self):
        self.assertIsNotNone(self.policy().select([self.failure("batch-1")], self.plan))
        restarted = self.policy("run-two")
        self.assertIsNone(restarted.select([self.failure("batch-2")], self.plan))
        self.assertEqual(restarted.summary()["packets_started"], 0)

    def test_changed_revision_is_eligible(self):
        policy = self.policy()
        first = policy.select([self.failure("batch-1")], self.plan)
        changed_plan = copy.deepcopy(self.plan)
        changed_plan["tasks"][0]["revision"] = "parser-fix-2"
        second = policy.select([self.failure("batch-1")], changed_plan)
        self.assertNotEqual(first["cause_keys"], second["cause_keys"])
        self.assertEqual(second["context"]["failure_families"][0]["matching_family_task_ids"], ["batch-1"])

    def test_explicit_forced_retry_is_once_per_run(self):
        self.policy().select([self.failure("batch-1")], self.plan)
        forced = self.policy("run-two", retry_development=True)
        self.assertIsNotNone(forced.select([self.failure("batch-2")], self.plan))
        self.assertIsNone(forced.select([self.failure("batch-3")], self.plan))
        resumed = self.policy("run-two", retry_development=True)
        self.assertIsNone(resumed.select([self.failure("batch-1")], self.plan))

    def test_all_legacy_protocol_packets_can_recover_once_without_force_or_history_reset(self):
        policy = self.policy()
        failures = [self.failure("batch-1", f"ValueError: source validation check {index}") for index in range(3)]
        for failure in failures:
            packet = policy.select([failure], self.plan)
            self.assertIsNotNone(packet)
            policy.finish(packet, "blocked", LEGACY_PROTOCOL_ERROR)
        self.assertEqual(policy.summary()["packets_started"], 3)
        path = self.state / "execution/repair_attempts.json"
        legacy = json.loads(path.read_text())
        for record in legacy["attempts"].values():
            record.pop("request_protocol")
        path.write_text(json.dumps(legacy))
        spending = self.state / "spending.sqlite3"
        spending.write_bytes(b"previous spending and reservations must remain unchanged")
        spending_before = spending.read_bytes()
        self.assertIsNone(self.policy().select(failures, self.plan))

        recovered = self.policy("run-two")
        packet = recovered.select(failures, self.plan)
        self.assertIsNotNone(packet)
        self.assertEqual(len(packet["cause_keys"]), 3)
        self.assertEqual(recovered.summary()["packets_started"], 1)
        document = json.loads(path.read_text())
        self.assertEqual(set(document["attempts"]), set(legacy["attempts"]))
        for key, previous in legacy["attempts"].items():
            self.assertEqual(document["attempts"][key]["request_protocol"], REQUEST_PROTOCOL_VERSION)
            self.assertEqual(document["attempts"][key]["superseded_attempts"], [previous])
        recovered.finish(packet, "blocked", LEGACY_PROTOCOL_ERROR)
        self.assertIsNone(recovered.select(failures, self.plan))
        self.assertIsNone(self.policy("run-three").select(failures, self.plan))
        self.assertEqual(spending.read_bytes(), spending_before)

    def test_legacy_protocol_summary_and_failed_state_are_supported(self):
        packet, document = self.legacy_attempt(state="failed", message=LEGACY_PROTOCOL_ERROR.removeprefix("BadRequestError: "))
        previous = document["attempts"][packet["cause_keys"][0]]
        previous["summary"] = previous.pop("message")
        (self.state / "execution/repair_attempts.json").write_text(json.dumps(document))
        self.assertIsNotNone(self.policy("run-two").select([self.failure("batch-2")], self.plan))

    def test_protocol_recovery_selection_survives_crash_and_obeys_packet_cap(self):
        self.legacy_attempt()
        resumed = self.policy("run-two", max_packets=1)
        self.assertIsNotNone(resumed.select([self.failure("batch-1")], self.plan))
        self.assertIsNone(resumed.select([self.failure("batch-1", "ValueError: a different source defect")], self.plan))
        self.assertEqual(resumed.summary()["state"], "exhausted")
        restarted = self.policy("run-two", max_packets=1)
        self.assertEqual(restarted.summary()["packets_started"], 1)
        self.assertIsNone(restarted.select([self.failure("batch-1")], self.plan))
        self.assertIsNone(self.policy("run-three").select([self.failure("batch-2")], self.plan))

    def test_current_protocol_failure_never_automatically_reopens(self):
        policy = self.policy()
        packet = policy.select([self.failure("batch-1")], self.plan)
        policy.finish(packet, "blocked", LEGACY_PROTOCOL_ERROR)
        for run_id in ("run-one", "run-two", "run-three"):
            self.assertIsNone(self.policy(run_id).select([self.failure("batch-2")], self.plan))

    def test_nonmatching_legacy_history_remains_byte_for_byte_unchanged(self):
        cases = [
            ("failed", "ValueError: source parser is still failing"),
            ("partial", LEGACY_PROTOCOL_ERROR),
            ("complete", LEGACY_PROTOCOL_ERROR),
            ("selected", LEGACY_PROTOCOL_ERROR),
            ("stopped", LEGACY_PROTOCOL_ERROR),
            ("blocked", "HTTPError: HTTP Error 403: Forbidden"),
            ("blocked", LEGACY_PROTOCOL_ERROR.replace("async_", "unsupported_field")),
            ("blocked", LEGACY_PROTOCOL_ERROR.replace("400", "422")),
            ("failed", "ValueError: source contains Unknown parameter: 'input[2].async_' and 400 records"),
        ]
        path = self.state / "execution/repair_attempts.json"
        for index, (state, message) in enumerate(cases):
            with self.subTest(state=state, message=message):
                failure = self.failure("batch-1", f"ValueError: source fixture {index}")
                self.legacy_attempt(failure, state, message, "old-" + str(index))
                before = path.read_bytes()
                policy = self.policy("next-" + str(index))
                self.assertIsNone(policy.select([failure], self.plan))
                self.assertEqual(policy.summary()["packets_started"], 0)
                self.assertEqual(path.read_bytes(), before)
        before = path.read_bytes()
        self.assertIsNone(self.policy("access-run").select([self.failure("batch-2", "HTTPError: HTTP Error 429")], self.plan))
        self.assertEqual(path.read_bytes(), before)

    def test_superseded_audit_is_bounded_and_does_not_nest(self):
        self.legacy_attempt()
        for index in range(MAX_SUPERSEDED_ATTEMPTS + 2):
            policy = self.policy("forced-" + str(index), retry_development=True)
            packet = policy.select([self.failure("batch-1")], self.plan)
            self.assertIsNotNone(packet)
            policy.finish(packet, "failed", "Source validation remains unresolved.")
        document = json.loads((self.state / "execution/repair_attempts.json").read_text())
        record = document["attempts"][packet["cause_keys"][0]]
        self.assertEqual(len(record["superseded_attempts"]), MAX_SUPERSEDED_ATTEMPTS)
        self.assertTrue(all("superseded_attempts" not in item for item in record["superseded_attempts"]))
        self.assertIsNone(self.policy("automatic-next").select([self.failure("batch-1")], self.plan))

    def test_packet_cap_does_not_mark_undispatched_causes(self):
        policy = self.policy(max_packets=2)
        for diagnostic in ("ValueError: missing column", "TypeError: invalid cell"):
            self.assertIsNotNone(policy.select([self.failure("batch-1", diagnostic)], self.plan))
        third = self.failure("batch-1", "KeyError: unsupported category")
        self.assertIsNone(policy.select([third], self.plan))
        self.assertEqual(policy.summary()["state"], "exhausted")
        self.assertIsNotNone(self.policy("run-two").select([third], self.plan))

    def test_diagnostics_ignore_attempts_timestamps_ids_paths_and_traceback_lines(self):
        first = self.failure("batch-1", '2026-12-10T12:00:00Z batch-1 starting\nTraceback (most recent call last):\n  File "/repo/parse.py", line 42\nValueError: batch-1 attempt 1 invalid observation in /work/batch-1/output.tsv at row 73',
                             attempts=1, started_utc="yesterday", log_file="logs/first-attempt-1.log")
        second = self.failure("batch-2", '2026-12-11T12:00:00Z batch-2 starting\nTraceback (most recent call last):\n  File "/repo/parse.py", line 200\nValueError: batch-2 attempt 9 invalid observation in /work/batch-2/output.tsv at row 954',
                              attempts=9, started_utc="today", log_file="logs/second-attempt-9.log")
        policy = self.policy()
        packet = policy.select([first], self.plan)
        self.assertIsNone(policy.select([second], self.plan))
        serialized = json.dumps(packet["context"])
        for excluded in ("started_utc", "log_file", "attempts", "/work/", "2026-12-10", "Traceback"):
            self.assertNotIn(excluded, serialized)

    def test_context_and_identifier_are_stable_when_receipt_metadata_changes(self):
        policy = self.policy()
        first = policy.select([self.failure("batch-1", attempts=1, seconds=4, log_file="one.log")], self.plan)
        second = self.policy("run-two", retry_development=True).select(
            [self.failure("batch-1", attempts=99, seconds=500, log_file="two.log")], self.plan)
        self.assertEqual(first, second)

    def test_county_and_month_metadata_do_not_create_new_shared_causes(self):
        policy = self.policy()
        packet = policy.select([self.failure("batch-1", "ValueError: invalid marker; county=09007 month=2022-08")], self.plan)
        self.assertIsNone(policy.select([self.failure("batch-2", "ValueError: invalid marker; county=06037 month=2023-12")], self.plan))
        self.assertEqual(packet["context"]["failed_tasks"][0]["message"],
                         "ValueError: invalid marker; county=<county> month=<month>")

    def test_http_access_and_cooldown_holds_do_not_reserve_paid_attempts(self):
        policy = self.policy()
        for diagnostic in (
            "HTTPError: HTTP Error 429: Too Many Requests",
            "RuntimeError: A prior FBI HTTP 403 needs a changed access route; repeated identical requests are paused",
            "RuntimeError: FBI publisher cooldown: 300 seconds",
            "ConnectionError: Connection reset by peer",
            "RuntimeError: Retry-After: 120",
        ):
            with self.subTest(diagnostic=diagnostic):
                self.assertIsNone(policy.select([self.failure("batch-1", diagnostic)], self.plan))
                self.assertEqual(policy.summary()["held_failures"], 1)
        self.assertFalse((self.state / "execution/repair_attempts.json").exists())
        self.assertEqual(policy.summary()["packets_started"], 0)

    def test_curl_transport_and_fcc_page_holds_do_not_reserve_paid_attempts(self):
        policy = self.policy()
        diagnostics = [
            "RuntimeError: FCC curl exit 56, HTTP 200: curl: (56) Recv failure: Connection reset by peer",
            "RuntimeError: FCC paginated transfer hold: page 7 failed; retained receipt records HTTP 200 and curl exit 56",
            "RuntimeError: FCC curl exit 22, HTTP 401: authentication required",
            "curl: (22) The requested URL returned error: 403",
        ]
        for exit_code in (5, 6, 7, 18, 28, 52, 55, 56, 92):
            diagnostics.extend((f"RuntimeError: FCC curl exit {exit_code}, HTTP 000: interrupted transfer",
                                f"curl: ({exit_code}) interrupted transfer"))
        for diagnostic in diagnostics:
            with self.subTest(diagnostic=diagnostic):
                self.assertIsNone(policy.select([self.failure("batch-1", diagnostic)], self.plan))
                self.assertEqual(policy.summary()["held_failures"], 1)
                self.assertEqual(policy.summary()["packets_started"], 0)
        self.assertFalse((self.state / "execution/repair_attempts.json").exists())

    def test_local_curl_failures_are_not_misclassified_as_network_holds(self):
        for exit_code in (23, 27, 63, 156):
            with self.subTest(exit_code=exit_code):
                failure = self.failure("batch-1", f"RuntimeError: FCC curl exit {exit_code}, HTTP 200: curl: ({exit_code}) local failure")
                policy = self.policy("local-curl-" + str(exit_code))
                self.assertIsNotNone(policy.select([failure], self.plan))
                self.assertEqual(policy.summary()["held_failures"], 0)

    def test_parser_exceptions_containing_curl_or_page_hold_text_remain_repairable(self):
        policy = self.policy()
        failures = [
            self.failure("batch-1", "curl: (56) earlier transfer recovered\nValueError: invalid county column"),
            self.failure("batch-2", "Source task failed: ValueError: invalid source value 'curl: (56) reset'"),
            self.failure("batch-3", "ParserError: unexpected field named FCC paginated transfer hold: "),
        ]
        packet = policy.select(failures, self.plan)
        self.assertEqual(packet["handled_failure_ids"], ["batch-1", "batch-2", "batch-3"])
        self.assertEqual(policy.summary()["held_failures"], 0)

    def test_derivative_wonder_holds_never_reserve_paid_attempts(self):
        plan = self.wonder_plan()
        diagnostics = [
            "WONDER task stopped: RuntimeError: A prior WONDER attempt remains unresolved; it is preserved for targeted recovery",
            "RuntimeError: Unresolved WONDER attempt exists; preserve its active claim and receipts",
            "RuntimeError: Unresolved prior WONDER attempt; review or recover it before dispatch",
            "WONDER task stopped: RuntimeError: WONDER recovery hold: active payload is missing; see /work/d77-recovery-diagnostic.json",
        ]
        for run_id in ("run-one", "run-two"):
            policy = self.policy(run_id)
            for diagnostic in diagnostics:
                with self.subTest(run_id=run_id, diagnostic=diagnostic):
                    failures = [self.failure(task["id"], diagnostic) for task in plan["tasks"]]
                    self.assertIsNone(policy.select(failures, plan))
                    self.assertEqual(policy.summary()["held_failures"], 3)
                    self.assertEqual(policy.summary()["packets_started"], 0)
        self.assertFalse((self.state / "execution/repair_attempts.json").exists())

    def test_primary_d77_validation_is_shared_without_hiding_the_cause(self):
        plan = self.wonder_plan()
        failures = [self.failure(task["id"], "WONDER task stopped: RuntimeError: D77 validation [export_schema]: "
                               "Missing county column for " + task["argv"][-1]) for task in plan["tasks"][:2]]
        failures.append(self.failure(plan["tasks"][2]["id"], "RuntimeError: A prior WONDER attempt remains unresolved"))
        policy = self.policy()
        packet = policy.select(failures, plan)
        self.assertEqual(len(packet["cause_keys"]), 1)
        diagnostic = packet["context"]["failure_families"][0]["diagnostic"]
        self.assertIn("D77 validation [export_schema]: Missing county column", diagnostic)
        self.assertIn("D77-<job>", diagnostic)
        self.assertNotIn("D77-2017-", diagnostic)
        self.assertEqual(packet["handled_failure_ids"], sorted(item["id"] for item in failures[:2]))
        self.assertEqual(policy.summary()["held_failures"], 1)
        self.assertIsNone(policy.select(failures, plan))
        other_cause = self.failure(plan["tasks"][2]["id"], "WONDER task stopped: RuntimeError: "
                                   "D77 validation [controls]: forbidden is an unexpected source field")
        different = policy.select([other_cause], plan)
        self.assertIsNotNone(different)
        self.assertNotEqual(packet["cause_keys"], different["cause_keys"])

    def test_d77_job_normalization_does_not_reopen_unrelated_legacy_sibling_history(self):
        plan = self.wonder_plan()
        # Saved v2 cause key: wonder_d77_pipeline.py collect, revision 1, and
        # "RuntimeError: D77 validation failed for D77-2017-drug-and-alcohol-annual-01: Missing county column".
        legacy_key = "4798c3af809c602a7e8803e084eb7a857b542a3aedcfae98559ef19868e8b639"
        document = {"version": 1, "attempts": {legacy_key: {
            "identifier": "repair-legacy-d77", "run_id": "old-run", "state": "partial",
            "message": "Source schema still needs an observable correction."}}}
        path = self.state / "execution/repair_attempts.json"
        path.parent.mkdir()
        path.write_text(json.dumps(document))
        before = path.read_bytes()
        for task in plan["tasks"]:
            failure = self.failure(task["id"], "RuntimeError: D77 validation failed for " + task["argv"][-1] + ": Missing county column")
            self.assertIsNone(self.policy("next-run").select([failure], plan))
            self.assertEqual(path.read_bytes(), before)

        document["attempts"][legacy_key].update(state="blocked", message=LEGACY_PROTOCOL_ERROR)
        path.write_text(json.dumps(document))
        old_record = copy.deepcopy(document["attempts"][legacy_key])
        policy = self.policy("next-run")
        packet = policy.select([failure], plan)
        self.assertIsNotNone(packet)
        current = json.loads(path.read_text())
        self.assertEqual(current["attempts"][legacy_key], old_record)
        record = current["attempts"][packet["cause_keys"][0]]
        self.assertEqual(record["request_protocol"], REQUEST_PROTOCOL_VERSION)
        self.assertEqual(record["superseded_cause_keys"], [legacy_key])
        self.assertIsNone(self.policy("another-run").select([failure], plan))

    def test_parser_exception_is_not_held_for_earlier_network_logs_or_data_values(self):
        policy = self.policy()
        packet = policy.select([self.failure("batch-1", "HTTP 429 recovered\nValueError: expected 403 records and 429 county rows")], self.plan)
        self.assertIsNotNone(packet)
        self.assertEqual(policy.summary()["held_failures"], 0)

    def test_parser_fields_named_forbidden_or_rate_limit_are_not_access_holds(self):
        policy = self.policy()
        packet = policy.select([self.failure("batch-1", "pandas.errors.ParserError: unexpected forbidden marker"),
                                self.failure("batch-2", "KeyError: 'rate-limit'")], self.plan)
        self.assertEqual(len(packet["cause_keys"]), 2)
        self.assertEqual(policy.summary()["held_failures"], 0)

    def test_local_permission_errors_are_not_transport_holds(self):
        policy = self.policy()
        packet = policy.select([self.failure("batch-1", "PermissionError: [Errno 13] Permission denied: '/work/output.tsv'"),
                                self.failure("batch-2", "PermissionError: access denied while creating output")], self.plan)
        self.assertEqual(packet["handled_failure_ids"], ["batch-1", "batch-2"])
        self.assertEqual(policy.summary()["held_failures"], 0)

    def test_pending_siblings_are_included_while_active_and_successful_tasks_are_preserved(self):
        self.plan["tasks"].extend([self.task("batch-4"), self.task("batch-5")])
        self.plan["execution_states"] = {"batch-1": "failed", "batch-2": "pending", "batch-3": {"state": "running"},
                                         "batch-4": "succeeded", "batch-5": "interrupted"}
        family = self.policy().select([self.failure("batch-1")], self.plan)["context"]["failure_families"][0]
        self.assertEqual(family["matching_family_task_ids"], ["batch-1", "batch-2"])
        self.assertEqual(family["running_task_ids"], ["batch-3"])
        self.assertEqual(family["succeeded_task_ids"], ["batch-4"])

    def test_different_subcommands_are_not_one_family(self):
        self.plan["tasks"][0]["argv"].insert(2, "wonder")
        self.plan["tasks"][1]["argv"].insert(2, "lehd")
        packet = self.policy().select([self.failure("batch-1"), self.failure("batch-2")], self.plan)
        self.assertEqual(len(packet["cause_keys"]), 2)

    def test_large_shared_plan_produces_bounded_context(self):
        self.plan["tasks"] = [self.task("batch-" + str(index).zfill(5) + "x" * 100) for index in range(500)]
        failures = [self.failure(task["id"], "ValueError: " + str(index % 12) + "x" * 3000)
                    for index, task in enumerate(self.plan["tasks"])]
        packet = self.policy().select(failures, self.plan)
        self.assertLessEqual(len(json.dumps(packet["context"], ensure_ascii=False).encode()), MAX_CONTEXT_BYTES)
        self.assertLessEqual(len(packet["context"]["failed_tasks"]), 8)
        self.assertEqual(packet["context"]["failure_families"][0]["matching_family_count"], 500)

    def test_handled_failure_ids_are_complete_and_exclude_unselected_causes_and_pending_siblings(self):
        self.plan["tasks"] = [self.task("batch-" + str(index).zfill(4) + "x" * 100) for index in range(401)]
        failures = [self.failure(task["id"], "ValueError: cause-" + str(index // 100) + "x" * 1200)
                    for index, task in enumerate(self.plan["tasks"][:-1])]
        packet = self.policy().select(failures, self.plan)
        selected_diagnostics = [family["diagnostic"] for family in packet["context"]["failure_families"]]
        expected = sorted(failure["id"] for failure in failures if any(
            failure["message"].startswith(diagnostic) for diagnostic in selected_diagnostics))
        self.assertEqual(packet["handled_failure_ids"], expected)
        self.assertGreater(len(expected), 60)
        self.assertLess(len(packet["cause_keys"]), 4)
        self.assertNotIn(self.plan["tasks"][-1]["id"], packet["handled_failure_ids"])

    def test_corrupt_cache_is_preserved_and_holds_repeated_selection(self):
        path = self.state / "execution/repair_attempts.json"
        path.parent.mkdir()
        path.write_text("{broken cache")
        for run_id in ("run-one", "run-two"):
            policy = self.policy(run_id)
            self.assertIsNone(policy.select([self.failure("batch-1")], self.plan))
            self.assertEqual(policy.summary()["state"], "held")
        self.assertEqual(path.read_text(), "{broken cache")

    def test_failed_cache_write_holds_without_dispatch(self):
        policy = self.policy()
        with mock.patch("substancenet_execution_repairs.atomic_json", side_effect=OSError("fixture disk error")):
            self.assertIsNone(policy.select([self.failure("batch-1")], self.plan))
        self.assertIsNone(policy.select([self.failure("batch-1")], self.plan))
        self.assertEqual(policy.summary()["packets_started"], 0)


if __name__ == "__main__":
    unittest.main()
