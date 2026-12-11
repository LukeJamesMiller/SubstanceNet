"""Worker advice uses mocked Responses calls and a temporary real budget ledger."""
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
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
from substancenet_worker_coordination import WorkerCoordinator, compact_capacity_context

BUDGET_SPEC = importlib.util.spec_from_file_location(
    "substancenet_budget", BASE / "tests/fixtures/substancenet_budget.py")
budget = importlib.util.module_from_spec(BUDGET_SPEC)
BUDGET_SPEC.loader.exec_module(budget)


def capacity(workers=6, memory=12 * 1024 ** 3, free=100_000_000_000, ready=8):
    return {
        "safe_worker_limit": workers, "recommended_workers": workers,
        "running_count": 0, "ready_count": ready,
        "capacity": {"effective_cpu_count": 4, "memory_available_bytes": memory,
                     "memory_total_bytes": 16 * 1024 ** 3,
                     "filesystems": [{"roles": ["production"], "free_bytes": free,
                                      "total_bytes": 200_000_000_000, "path": "/private/data"}]},
        "workload": {"families": {"fcc": 8}},
    }


class Response:
    status = "completed"

    def __init__(self, text, identifier="advice-1"):
        self.id = identifier
        self.output_text = text
        self.output = []
        self.usage = {"input_tokens": 300, "output_tokens": 40,
                      "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0}}


class Client:
    def __init__(self):
        self.responses = self
        self.queue, self.requests, self.options = [], [], []

    def with_options(self, **options):
        self.options.append(options)
        return self

    def create(self, **request):
        self.requests.append(request)
        result = self.queue.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    def close(self):
        pass


class BadRequestError(Exception):
    status_code = 400


class WorkerCoordinationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.repository = self.root / "repo"
        self.repository.mkdir()
        self.client = Client()
        self.events = []
        self.clock = 1000.0
        self.environment = mock.patch.dict(os.environ, {"OPENAI_API_KEY": "fixture-coordination-key"})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.modules = mock.patch.dict(sys.modules, {
            "substancenet_budget": budget,
            "openai": types.SimpleNamespace(OpenAI=lambda **kwargs: self.client),
        })
        self.modules.start()
        self.addCleanup(self.modules.stop)
        self.worker = development.DevelopmentWorker(
            self.repository, self.root / "state", "coord-run", "github.com/example/project",
            lambda event, **details: self.events.append((event, details)),
            time.monotonic() + 3600, threading.Event())
        self.addCleanup(self.worker.close)
        self.coordinator = WorkerCoordinator(
            self.worker, lambda event, **details: self.events.append((event, details)), maximum_workers=8)

    def advise(self, snapshot=None):
        with mock.patch("substancenet_worker_coordination.time.monotonic", return_value=self.clock):
            return self.coordinator.recommend(snapshot or capacity())

    def answer(self, workers=6, reason="Use six independent transfers within the measured limits."):
        self.client.queue.append(Response(json.dumps({"workers": workers, "reason": reason})))

    def test_advice_is_tool_free_bounded_and_charged_to_the_existing_ledger(self):
        self.answer()
        self.assertEqual(self.advise(), 6)
        request = self.client.requests[0]
        self.assertEqual(request["tools"], [])
        self.assertEqual(request["max_output_tokens"], 1024)
        self.assertEqual(request["text"]["format"]["type"], "json_schema")
        self.assertTrue(request["text"]["format"]["strict"])
        self.assertLessEqual(self.client.options[0]["timeout"], 30)
        self.assertFalse(request["store"])
        self.assertLess(len(json.dumps(request["input"]).encode()), 8_000)
        self.assertEqual(self.worker.totals()["model_calls"], 1)
        self.assertGreater(self.worker.totals()["run_usd"], 0)
        self.assertEqual(self.coordinator.summary()["model_calls"], 1)
        self.assertEqual(self.worker.totals()["coordination_model_calls"], 1)
        self.assertEqual(self.worker.totals()["coordination_usd"], self.worker.totals()["run_usd"])
        self.assertEqual(self.coordinator.summary()["cost_usd"], self.worker.totals()["run_usd"])
        with sqlite3.connect(self.root / "state/spending.sqlite3") as connection:
            roles = connection.execute("SELECT role FROM requests").fetchall()
        self.assertEqual(roles, [("worker_coordinator",)])
        self.assertTrue(all(details["role"] == "worker_coordinator"
                            for event, details in self.events if event.startswith("api_")))

    def test_repeated_identical_and_small_byte_changes_do_not_make_paid_calls(self):
        self.answer()
        self.assertEqual(self.advise(), 6)
        self.clock += 1000
        modified = capacity(memory=12 * 1024 ** 3 + 50_000, free=100_000_001_000)
        self.assertEqual(self.advise(modified), 6)
        self.assertEqual(len(self.client.requests), 1)
        self.assertEqual(self.coordinator.summary()["state"], "cached")

    def test_meaningful_change_gets_review_only_after_minimum_interval(self):
        self.answer()
        self.assertEqual(self.advise(), 6)
        self.clock += 20
        self.assertEqual(self.advise(capacity(workers=4)), 4)
        self.assertEqual(len(self.client.requests), 1)
        self.clock += 301
        self.answer(3, "Use three workers because the available memory decreased.")
        self.assertEqual(self.advise(capacity(workers=4)), 3)
        self.assertEqual(len(self.client.requests), 2)
        self.assertEqual(self.coordinator.summary()["reviews"], 2)

    def test_review_cap_does_not_keep_an_old_lower_target_after_capacity_changes(self):
        self.coordinator.max_reviews = 1
        self.answer(2, "Two workers are appropriate for the previous workload.")
        self.assertEqual(self.advise(), 2)
        self.clock += 20
        self.assertEqual(self.advise(capacity(workers=8)), 2)
        self.clock += 301
        self.assertIsNone(self.advise(capacity(workers=8)))
        self.assertEqual(len(self.client.requests), 1)
        self.assertIn("allowance reached", self.coordinator.summary()["message"])
        self.assertEqual(self.coordinator.summary()["source"], "deterministic")

    def test_invalid_advice_falls_back_and_unchanged_context_is_not_retried(self):
        self.answer(9, "Choose too many workers.")
        self.assertIsNone(self.advise())
        self.assertEqual(self.coordinator.summary()["state"], "fallback")
        self.assertEqual(self.coordinator.summary()["model_calls"], 1)
        self.assertGreater(self.coordinator.summary()["cost_usd"], 0)
        self.clock += 1000
        self.assertIsNone(self.advise())
        self.assertEqual(len(self.client.requests), 1)
        self.assertFalse(self.worker.stop_event.is_set())

    def test_parser_rejects_noninteger_extra_fields_and_missing_reason(self):
        for decision in ({"workers": True, "reason": "bad"},
                         {"workers": 2.0, "reason": "bad"},
                         {"workers": 2, "reason": "ok", "shell": "anything"},
                         {"workers": 2}, {"workers": 0, "reason": "stop"}):
            self.client.queue.append(Response(json.dumps(decision)))
            with self.assertRaises(ValueError):
                self.worker.recommend_workers(compact_capacity_context(capacity(), 8))
        self.assertEqual(self.worker.totals()["model_calls"], 5)

    def test_no_ready_work_or_no_worker_choice_needs_no_review(self):
        for snapshot in (capacity(ready=0), capacity(workers=1), capacity(workers=0)):
            self.assertIsNone(self.advise(snapshot))
        self.assertFalse(self.client.requests)
        self.assertFalse((self.root / "state/spending.sqlite3").exists())

    def test_disabled_missing_key_and_exhausted_allowances_use_local_capacity(self):
        self.assertIsNone(WorkerCoordinator(None).recommend(capacity()))
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(self.advise())
        self.worker.budget_usd = 0
        self.assertIsNone(self.advise())
        self.worker.budget_usd = 10
        self.worker.max_calls = 0
        self.assertIsNone(self.advise())
        self.worker.max_calls = 40
        self.worker.stop_event.set()
        self.assertIsNone(self.advise())
        self.assertFalse(self.client.requests)

    def test_advice_and_development_share_call_limit(self):
        self.worker.max_calls = 1
        self.answer()
        self.assertEqual(self.advise(), 6)
        with self.assertRaisesRegex(RuntimeError, "allowance exhausted"):
            self.worker._request([{"role": "user", "content": "A development request"}])
        self.assertEqual(len(self.client.requests), 1)

    def test_400_preserves_deterministic_fallback_and_rejects_reservation(self):
        self.client.queue.append(BadRequestError("Unsupported parameter"))
        self.assertIsNone(self.advise())
        self.assertIn("HTTP 400", self.worker.totals()["api_blocked"])
        self.assertFalse(self.worker._ledger.pending_requests())
        self.clock += 1000
        self.assertIsNone(self.advise(capacity(workers=3)))
        self.assertEqual(len(self.client.requests), 1)
        self.assertFalse(self.worker.stop_event.is_set())

    def test_uncertain_charge_prevents_more_model_calls_but_does_not_stop_work(self):
        self.client.queue.append(TimeoutError("Network timeout"))
        self.assertIsNone(self.advise())
        self.assertTrue(self.worker._ledger.pending_requests())
        self.assertIn("unresolved", self.worker.totals()["api_blocked"])
        self.assertEqual(self.worker.totals()["coordination_unresolved_requests"], 1)
        self.assertEqual(self.coordinator.summary()["unresolved_requests"], 1)
        self.assertEqual(self.coordinator.summary()["cost_usd"], 0)
        self.assertFalse(self.worker.stop_event.is_set())

    def test_summary_excludes_paths_commands_and_unrelated_payload(self):
        snapshot = capacity()
        snapshot.update(argv=["private", "command"], dataset_body="private data")
        snapshot["capacity"]["token"] = "private credential"
        context = compact_capacity_context(snapshot, 8)
        encoded = json.dumps(context)
        self.assertNotIn("private", encoded)
        self.assertNotIn("argv", encoded)
        self.assertEqual(context["capacity"]["filesystems"][0]["roles"], ["production"])


if __name__ == "__main__":
    unittest.main()
