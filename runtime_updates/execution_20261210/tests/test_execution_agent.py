"""Mocked API and real temporary-ledger checks; never makes an API request."""
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import substancenet_execution_agent as development

BUDGET_PATH = BASE / "tests" / "fixtures" / "substancenet_budget.py"
if not BUDGET_PATH.exists():
    BUDGET_PATH = BASE.parents[1] / "reporting_update" / "substancenet_budget.py"
if not BUDGET_PATH.exists():
    BUDGET_PATH = BASE / "substancenet_budget.py"
BUDGET_SPEC = importlib.util.spec_from_file_location("substancenet_budget", BUDGET_PATH)
budget = importlib.util.module_from_spec(BUDGET_SPEC)
BUDGET_SPEC.loader.exec_module(budget)


class FakeCall:
    type = "function_call"

    def __init__(self, name, arguments, identifier):
        self.name, self.arguments, self.call_id = name, json.dumps(arguments), identifier

    def model_dump(self, mode="json", *, by_alias=False, exclude_unset=False, exclude_none=False):
        return {"type": self.type, "name": self.name, "arguments": self.arguments, "call_id": self.call_id}


class FakeResponse:
    status = "completed"

    def __init__(self, identifier, calls=None, final=None):
        self.id, self.output = identifier, calls or []
        self.output_text = json.dumps(final or {})
        self.usage = {"input_tokens": 100, "output_tokens": 20,
                      "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0}}


class FakeClient:
    def __init__(self, responses):
        self.queue, self.requests, self.responses = list(responses), [], self

    def with_options(self, **kwargs):
        return self

    def create(self, **request):
        self.requests.append(request)
        action = self.queue.pop(0)
        if isinstance(action, BaseException):
            raise action
        return action

    def close(self):
        pass


class BadRequestError(Exception):
    status_code = 400


ASYNC_SERIALIZATION_ERROR = (
    "Error code: 400 - {'error': {'message': \"Unknown parameter: 'input[2].async_'. "
    "Did you mean 'async'?\", 'type': 'invalid_request_error', "
    "'param': 'input[2].async_', 'code': 'unknown_parameter'}}"
)


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "--quiet", str(self.repo)], check=True)
        self.state = self.root / "state"
        self.messages = []
        self.client = FakeClient([])
        self.openai_constructor = mock.Mock(side_effect=lambda **kwargs: self.client)
        self.modules = mock.patch.dict(sys.modules, {
            "substancenet_budget": budget,
            "openai": types.SimpleNamespace(OpenAI=self.openai_constructor),
        })
        self.modules.start()
        self.addCleanup(self.modules.stop)
        self.environment = mock.patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-secret-not-a-real-key-123456",
            "SUBSTANCENET_RELEASE_TOKEN": "test-release-not-a-real-token-654321",
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.worker = self.make_worker()
        self.addCleanup(self.worker.close)

    def make_worker(self, **kwargs):
        return development.DevelopmentWorker(
            repository=self.repo, state_directory=self.state, run_id="new-run",
            repository_identity="github.com/example/substancenet",
            logger=lambda event, **details: self.messages.append((event, details)),
            deadline=time.monotonic()+30, stop_event=threading.Event(), **kwargs,
        )

    def test_unused_worker_needs_no_key_client_or_ledger(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            worker = self.make_worker()
            self.assertEqual(worker.totals()["run_usd"], 0)
            worker.close()
        self.openai_constructor.assert_not_called()
        self.assertFalse((self.state / "spending.sqlite3").exists())

    def test_real_code_and_focused_test_accept_completion(self):
        self.client.queue = [
            FakeResponse("r1", [
                FakeCall("write_file", {"path": "feature.py", "content": "def value():\n    return 7\n"}, "c1"),
                FakeCall("write_file", {"path": "tests/test_feature.py", "content":
                    "import unittest\nfrom feature import value\nclass TestValue(unittest.TestCase):\n    def test_value(self):\n        self.assertEqual(value(),7)\n"}, "c2"),
            ]),
            FakeResponse("r2", [FakeCall("run_shell", {"command": "python3 -m unittest discover -s tests -v", "description": "Check the new function with a small fixture"}, "c3")]),
            FakeResponse("r3", final={"state": "complete", "summary": "Added function; one unittest passed.", "plan_path": ""}),
        ]
        result = self.worker.develop("fixture", "Preserve owner decisions.", "Implement the fixture function.")
        self.assertEqual(result["state"], "complete")
        self.assertTrue(result["tests_passed"])
        self.assertIn("feature.py", result["changed_paths"])
        self.assertEqual(result["model_calls"], 3)
        self.assertEqual(len(self.client.requests), 3)
        self.assertGreater(self.worker.totals()["run_usd"], 0)
        self.assertTrue(all(request["store"] is False for request in self.client.requests))
        self.assertFalse(any("previous_response_id" in request for request in self.client.requests))

    def test_unverified_success_is_partial(self):
        self.client.queue = [FakeResponse("r1", final={"state": "complete", "summary": "Done", "plan_path": ""})]
        result = self.worker.develop("no-artifact", "", "Implement code.")
        self.assertEqual(result["state"], "partial")
        self.assertFalse(result["tests_passed"])

    def test_same_failed_task_is_not_paid_again(self):
        self.client.queue = [FakeResponse("r1", final={"state": "blocked", "summary": "Missing schema", "plan_path": ""})]
        first = self.worker.develop("same", "", {"gap": "schema"})
        second = self.worker.develop("same", "", {"gap": "schema"})
        self.assertEqual(first["state"], "blocked")
        self.assertTrue(second["reused"])
        self.assertEqual(len(self.client.requests), 1)

    def test_legacy_async_failure_retries_once_preserving_spend_receipt_and_edits(self):
        self.client.queue = [
            FakeResponse("r1", [FakeCall("write_file", {"path": "feature.py", "content": "VALUE = 3\n"}, "c1")]),
            BadRequestError(ASYNC_SERIALIZATION_ERROR),
        ]
        first = self.worker.develop("protocol-upgrade", "", "Implement the feature.")
        self.assertEqual(first["state"], "blocked")
        receipt_path = Path(first["receipt_path"])
        legacy_receipt = json.loads(receipt_path.read_text())
        # Represent an unchanged task recorded by the deployment before this fix.
        legacy_receipt.pop("request_protocol")
        development._atomic_json(receipt_path, legacy_receipt)
        with sqlite3.connect(self.state / "spending.sqlite3") as connection:
            original_spend_rows = connection.execute("SELECT * FROM requests ORDER BY request_id").fetchall()
        paid_before = self.worker.totals()["project_usd"]
        self.assertGreater(paid_before, 0)
        recovery_file = Path(first["recovery_path"]) / "feature.py"
        self.assertEqual(recovery_file.read_text(), "VALUE = 3\n")

        self.worker.close()
        upgraded_worker = self.make_worker()
        self.addCleanup(upgraded_worker.close)
        self.client.queue = [FakeResponse("r3", final={"state": "blocked", "summary": "A separate schema gap remains."})]
        retried = upgraded_worker.develop("protocol-upgrade", "", "Implement the feature.")
        self.assertFalse(retried.get("reused", False))
        self.assertEqual(retried["model_calls"], 1)
        current_receipt = json.loads(receipt_path.read_text())
        self.assertEqual(current_receipt["request_protocol"], development.REQUEST_PROTOCOL_VERSION)
        archived = Path(current_receipt["superseded_receipt_path"])
        self.assertEqual(json.loads(archived.read_text()), legacy_receipt)
        self.assertEqual(recovery_file.read_text(), "VALUE = 3\n")
        self.assertGreater(upgraded_worker.totals()["project_usd"], paid_before)
        with sqlite3.connect(self.state / "spending.sqlite3") as connection:
            retained_spend_rows = connection.execute("SELECT * FROM requests ORDER BY request_id").fetchall()
        self.assertEqual(len(retained_spend_rows), len(original_spend_rows) + 1)
        self.assertTrue(all(row in retained_spend_rows for row in original_spend_rows))

        cached = upgraded_worker.develop("protocol-upgrade", "", "Implement the feature.")
        self.assertTrue(cached["reused"])
        self.assertEqual(len(self.client.requests), 3)
        self.assertEqual(len(list(receipt_path.parent.glob("attempt-before-protocol-upgrade-*.json"))), 1)

    def test_current_protocol_failure_is_not_retried(self):
        self.client.queue = [BadRequestError(ASYNC_SERIALIZATION_ERROR)]
        self.worker.develop("current-failure", "", "Implement the feature.")
        result = self.worker.develop("current-failure", "", "Implement the feature.")
        self.assertTrue(result["reused"])
        self.assertEqual(len(self.client.requests), 1)

    def test_request_400_pauses_new_tasks_without_charging_or_caching_them(self):
        self.client.queue = [
            FakeResponse("r1", [FakeCall("run_shell", {"command": "true", "description": "Read fixture state"}, "c1")]),
            BadRequestError(ASYNC_SERIALIZATION_ERROR),
        ]
        first = self.worker.develop("incompatible-request", "", "Inspect fixture.")
        paid_before = self.worker.totals()["project_usd"]
        self.assertEqual(first["state"], "blocked")
        self.assertIn("BadRequestError: " + ASYNC_SERIALIZATION_ERROR, first["summary"])
        self.assertIn("HTTP 400", self.worker.totals()["api_blocked"])
        self.assertEqual(self.worker._ledger.pending_requests(), [])
        second = self.worker.develop("another-task", "", "Implement another fixture.")
        self.assertEqual(second["state"], "blocked")
        self.assertEqual(second["model_calls"], 0)
        self.assertEqual(len(self.client.requests), 2)
        self.assertEqual(self.worker.totals()["project_usd"], paid_before)
        self.assertEqual(len(list((self.state / "development_attempts").glob("*/attempt.json"))), 1)
        self.assertFalse(self.worker.stop_event.is_set())

    def test_upgrade_retry_remains_subject_to_budget(self):
        self.client.queue = [BadRequestError(ASYNC_SERIALIZATION_ERROR)]
        first = self.worker.develop("upgrade-budget", "", "Implement the feature.")
        receipt_path = Path(first["receipt_path"])
        legacy_receipt = json.loads(receipt_path.read_text())
        legacy_receipt.pop("request_protocol")
        development._atomic_json(receipt_path, legacy_receipt)
        worker = self.make_worker(budget_usd=0)
        self.addCleanup(worker.close)
        result = worker.develop("upgrade-budget", "", "Implement the feature.")
        self.assertEqual(result["state"], "blocked")
        self.assertEqual(len(self.client.requests), 1)
        self.assertEqual(json.loads(receipt_path.read_text()), legacy_receipt)

    def test_legacy_retry_signature_is_specific_to_the_confirmed_400(self):
        known = "BadRequestError: " + ASYNC_SERIALIZATION_ERROR
        self.assertTrue(development.is_legacy_async_serialization_failure({"state": "blocked", "summary": known}))
        self.assertTrue(development.is_legacy_async_serialization_failure({"state": "failed", "message": ASYNC_SERIALIZATION_ERROR}))
        for record in (
            {"state": "complete", "summary": known},
            {"state": "partial", "summary": known},
            {"state": "blocked", "summary": known, "request_protocol": development.REQUEST_PROTOCOL_VERSION},
            {"state": "blocked", "summary": known, "request_protocol": "other-protocol"},
            {"state": "blocked", "summary": known.replace("400", "401")},
            {"state": "blocked", "summary": known.replace("async_", "unrelated")},
            {"state": "blocked", "summary": "TimeoutError: connection timed out"},
            {"state": "blocked", "summary": "Unknown parameter: 'input[2].async_'"},
            {"state": "blocked", "summary": "BadRequestError: Error code: 400 - Invalid schema"},
            {"state": "blocked", "summary": known.replace("async_'", "async_typo'")},
        ):
            with self.subTest(record=record):
                self.assertFalse(development.is_legacy_async_serialization_failure(record))

    def test_changed_context_permits_new_attempt(self):
        self.client.queue = [FakeResponse("r1", final={"state": "blocked", "summary": "Missing schema"}),
                             FakeResponse("r2", final={"state": "partial", "summary": "Changed context reviewed"})]
        self.worker.develop("same", "", {"gap": "schema"})
        result = self.worker.develop("same", "", {"gap": "schema", "evidence": "new"})
        self.assertEqual(result["model_calls"], 1)
        self.assertEqual(len(self.client.requests), 2)

    def test_existing_project_spend_preserved(self):
        ledger = budget.BudgetLedger(self.state / "spending.sqlite3", "github.com/example/substancenet", "older-run", 10, 650)
        request = ledger.start_request("gpt-6.2-sol", "previous", 1)
        ledger.reconcile_request(request, 4.25)
        ledger.close()
        self.client.queue = [FakeResponse("r1", final={"state": "partial", "summary": "Fixture"})]
        self.worker.develop("accounted", "", "Inspect fixture.")
        self.assertGreater(self.worker.totals()["project_usd"], 4.25)
        with sqlite3.connect(self.state / "spending.sqlite3") as connection:
            prior = connection.execute("SELECT charge_usd FROM requests WHERE request_id=?", (request,)).fetchone()[0]
        self.assertEqual(prior, 4.25)

    def test_budget_cap_prevents_api_request(self):
        worker = self.make_worker(budget_usd=0.001)
        self.addCleanup(worker.close)
        result = worker.develop("tiny-budget", "", "Need implementation.")
        self.assertEqual(result["state"], "blocked")
        self.assertEqual(self.client.requests, [])
        self.assertEqual(worker.totals()["run_usd"], 0)

    def test_global_call_cap_prevents_new_task_request(self):
        worker = self.make_worker(max_calls=1)
        self.addCleanup(worker.close)
        self.client.queue = [FakeResponse("r1", final={"state": "partial", "summary": "First task."})]
        worker.develop("one", "", "Task one")
        second = worker.develop("two", "", "Task two")
        self.assertEqual(second["state"], "blocked")
        self.assertEqual(len(self.client.requests), 1)

    def test_unknown_api_charge_stops_new_calls_but_not_stop_event(self):
        self.client.queue = [TimeoutError("simulated API timeout")]
        first = self.worker.develop("timeout", "", "Task one")
        second = self.worker.develop("next", "", "Task two")
        self.assertEqual(first["state"], "blocked")
        self.assertEqual(second["state"], "blocked")
        self.assertEqual(len(self.client.requests), 1)
        self.assertFalse(self.worker.stop_event.is_set())
        self.assertEqual(len(self.worker._ledger.pending_requests()), 1)

    def test_child_environment_strips_keys_and_logs_redact_values(self):
        directory = self.root / "attempt"
        directory.mkdir()
        (self.repo / "secret-fixture.txt").write_text(os.environ["OPENAI_API_KEY"])
        result = self.worker._run_shell(
            "python3 -c 'import os; print(\"OPENAI_API_KEY\" in os.environ); print(\"SUBSTANCENET_RELEASE_TOKEN\" in os.environ)'\ncat secret-fixture.txt",
            "Inspect development fixture", directory,
        )
        self.assertIn("False\nFalse\n", result["output"])
        self.assertIn("[REDACTED]", result["output"])
        self.assertNotIn(os.environ["OPENAI_API_KEY"], result["output"])
        for path in directory.glob("*.log"):
            self.assertNotIn(os.environ["OPENAI_API_KEY"], path.read_text())

    def test_write_protects_owner_controls_runtime_credentials_and_escape(self):
        for name in ("OVERRIDES.md", "QUESTIONS.md", "protocols/standing_rules.md", "../outside.py",
                     "substancenet_supervisor.py", "substancenet_execution_agent.py", ".env", "private.pem"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    self.worker._write_file(name, "value = 1\n")

    def test_attempt_receipt_and_summary_redact_secrets(self):
        key = os.environ["OPENAI_API_KEY"]
        self.client.queue = [FakeResponse("r1", final={"state": "blocked", "summary": "Observed " + key})]
        result = self.worker.develop("redacted", "", "A fixture")
        self.assertNotIn(key, result["summary"])
        self.assertNotIn(key, Path(result["receipt_path"]).read_text())
        self.assertNotIn(key, json.dumps(self.messages))

    def test_incomplete_development_preserves_private_edits_and_restores_preexisting_source(self):
        (self.repo / "feature.py").write_text("VALUE = 1\n")
        # The preexisting file is deliberately uncommitted owner work.
        self.client.queue = [
            FakeResponse("r1", [
                FakeCall("write_file", {"path": "feature.py", "content": "VALUE = 99\n"}, "c1"),
                FakeCall("write_file", {"path": "execution/plans/incomplete.json", "content": json.dumps({"id": "partial", "tasks": [{"id": "run", "argv": ["true"]}]})}, "c2"),
            ]),
            FakeResponse("r2", final={"state": "partial", "summary": "The implementation needs another correction."}),
        ]
        result = self.worker.develop("partial-source", "", "Implement an adapter.")
        self.assertEqual(result["state"], "partial")
        self.assertEqual((self.repo / "feature.py").read_text(), "VALUE = 1\n")
        self.assertFalse((self.repo / "execution/plans/incomplete.json").exists())
        self.assertEqual((Path(result["recovery_path"]) / "feature.py").read_text(), "VALUE = 99\n")
        self.assertEqual(result["changed_paths"], [])
        self.assertIn("feature.py", result["attempted_changed_paths"])


if __name__ == "__main__":
    unittest.main()
