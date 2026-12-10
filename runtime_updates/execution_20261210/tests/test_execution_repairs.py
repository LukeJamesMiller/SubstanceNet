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
from substancenet_execution_repairs import MAX_CONTEXT_BYTES, RepairPolicy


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
