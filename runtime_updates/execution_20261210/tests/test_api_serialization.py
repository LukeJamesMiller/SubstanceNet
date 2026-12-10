"""Real SDK parsing and HTTP-body regression checks; transport is entirely local."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import substancenet_execution_agent as development

try:
    import openai
    import pydantic
    try:
        import httpx2 as http_transport
    except ImportError:
        import httpx as http_transport
    from openai.types.responses import ResponseFunctionToolCall
    from openai.types.responses.response_function_tool_call_param import ResponseFunctionToolCallParam
    from openai.types.responses.response_output_message_param import ResponseOutputMessageParam
    from openai.types.responses.response_reasoning_item_param import ResponseReasoningItemParam
except ImportError:
    openai = None

BUDGET_PATH = BASE / "tests" / "fixtures" / "substancenet_budget.py"
if not BUDGET_PATH.exists():
    BUDGET_PATH = BASE / "substancenet_budget.py"
BUDGET_SPEC = importlib.util.spec_from_file_location("serialization_budget_fixture", BUDGET_PATH)
budget = importlib.util.module_from_spec(BUDGET_SPEC)
BUDGET_SPEC.loader.exec_module(budget)


def response_fixture(identifier, output):
    return {
        "id": identifier, "object": "response", "created_at": 1700000000,
        "status": "completed", "error": None, "incomplete_details": None,
        "model": "gpt-6.2-sol", "output": output, "parallel_tool_calls": False,
        "tool_choice": "auto", "tools": development.TOOLS,
        "usage": {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120,
                  "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
                  "output_tokens_details": {"reasoning_tokens": 5}},
    }


@unittest.skipIf(openai is None, "Install the OpenAI SDK to run the offline serialization regressions.")
class SDKSerializationTests(unittest.TestCase):
    def test_sdk_default_dump_reproduces_alias_bug_and_public_serialization_fixes_it(self):
        for asynchronous in (None, False, True):
            with self.subTest(asynchronous=asynchronous):
                item = ResponseFunctionToolCall(
                    type="function_call", id="fc_fixture", call_id="call_fixture",
                    name="run_shell", arguments="{}", **{"async": asynchronous},
                )
                # The old worker forwarded this Python attribute name verbatim.
                self.assertIn("async_", item.model_dump(mode="json"))
                payload = development._response_item_as_input(item)
                self.assertNotIn("async_", payload)
                if asynchronous is None:
                    self.assertNotIn("async", payload)
                else:
                    self.assertIs(payload["async"], asynchronous)
                self.assertEqual(payload["id"], "fc_fixture")
                self.assertEqual(payload["call_id"], "call_fixture")
                self.assertNotIn("namespace", payload)

    def test_pydantic_fallback_uses_aliases_and_preserves_false(self):
        class PydanticFunctionCall(pydantic.BaseModel):
            type: str = "function_call"
            call_id: str
            name: str
            arguments: str
            async_: bool | None = pydantic.Field(alias="async", default=None)

        for asynchronous in (None, False, True):
            with self.subTest(asynchronous=asynchronous):
                item = PydanticFunctionCall(
                    type="function_call", call_id="call_pydantic", name="run_shell",
                    arguments="{}", **{"async": asynchronous},
                )
                payload = development._response_item_as_input(item)
                self.assertNotIn("async_", payload)
                if asynchronous is None:
                    self.assertNotIn("async", payload)
                else:
                    self.assertIs(payload["async"], asynchronous)

    def test_second_http_request_replays_sdk_items_with_valid_aliases_and_reasoning(self):
        for case, asynchronous in (("omitted", None), ("null", None), ("false", False), ("true", True)):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                repository = root / "repo"
                repository.mkdir()
                subprocess.run(["git", "init", "--quiet", str(repository)], check=True)
                function_call = {
                    "type": "function_call", "id": "fc_fixture", "call_id": "call_fixture",
                    "name": "write_file", "arguments": json.dumps({"path": "feature.py", "content": "VALUE = 1\n"}),
                    "status": "completed", "namespace": None, "caller": {"type": "direct"},
                    "output_only_trace": "must not appear in input",
                }
                if case != "omitted":
                    function_call["async"] = asynchronous
                reasoning = {
                    "type": "reasoning", "id": "rs_fixture", "summary": [],
                    "encrypted_content": "opaque-encrypted-reasoning-fixture",
                    "content": [{"type": "reasoning_text", "text": "Fixture context."}],
                    "status": "completed",
                }
                commentary = {
                    "type": "message", "id": "msg_commentary", "role": "assistant",
                    "status": "completed", "phase": "commentary",
                    "content": [{"type": "output_text", "text": "Applying the fixture change.",
                                 "annotations": [], "logprobs": None}],
                }
                final_message = {
                    "type": "message", "id": "msg_final", "role": "assistant", "status": "completed",
                    "phase": "final_answer", "content": [{"type": "output_text", "annotations": [],
                        "text": json.dumps({"state": "partial", "summary": "Offline fixture finished.", "plan_path": ""})}],
                }
                queued = [response_fixture("resp_tools", [function_call, reasoning, commentary]),
                          response_fixture("resp_final", [final_message])]
                request_bodies = []

                def handle_request(request):
                    payload = json.loads(request.content)
                    request_bodies.append(payload)
                    self.assertEqual(request.url.host, "offline.invalid")
                    # A local equivalent of the observed API rejection, inspected
                    # after the real SDK has encoded the final HTTP request body.
                    for item in payload["input"]:
                        if "async_" in item:
                            return http_transport.Response(400, json={"error": {
                                "message": "Unknown parameter: 'input[2].async_'. Did you mean 'async'?",
                                "type": "invalid_request_error", "param": "input[2].async_",
                                "code": "unknown_parameter"}})
                    return http_transport.Response(200, json=queued.pop(0))

                worker = development.DevelopmentWorker(
                    repository=repository, state_directory=root / "state", run_id="sdk-offline-test",
                    repository_identity="github.com/example/substancenet", logger=lambda *args, **kwargs: None,
                    deadline=time.monotonic() + 30, stop_event=threading.Event(),
                )
                worker._budget_module = budget
                worker._ledger = budget.BudgetLedger(root / "state" / "spending.sqlite3",
                    worker.repository_identity, worker.run_id, worker.budget_usd, worker.project_budget_usd)
                worker._client = openai.OpenAI(
                    api_key="offline-fixture-key", base_url="https://offline.invalid/v1", max_retries=0,
                    http_client=http_transport.Client(transport=http_transport.MockTransport(handle_request)),
                )
                try:
                    result = worker.develop("sdk-replay-" + case, "", "Exercise the offline round trip.")
                    self.assertEqual(result["state"], "partial", result["summary"])
                    self.assertEqual(result["summary"].split(" Incomplete")[0], "Offline fixture finished.")
                    self.assertEqual(result["model_calls"], 2)
                    self.assertEqual(len(request_bodies), 2)
                    replayed = request_bodies[1]["input"][2:]
                    self.assertEqual([item["type"] for item in replayed],
                                     ["function_call", "reasoning", "message", "function_call_output"])
                    call_input, reasoning_input, message_input, tool_result = replayed
                    self.assertNotIn("async_", call_input)
                    self.assertNotIn("namespace", call_input)
                    self.assertNotIn("output_only_trace", call_input)
                    if asynchronous is None:
                        self.assertNotIn("async", call_input)
                    else:
                        self.assertIs(call_input["async"], asynchronous)
                    self.assertEqual(call_input["call_id"], tool_result["call_id"])
                    self.assertEqual(call_input["id"], "fc_fixture")
                    self.assertEqual(call_input["arguments"], function_call["arguments"])
                    self.assertEqual(call_input["caller"], {"type": "direct"})
                    self.assertEqual(reasoning_input, reasoning)
                    self.assertEqual(message_input["phase"], "commentary")
                    self.assertEqual(message_input["content"][0]["annotations"], [])
                    self.assertNotIn("logprobs", message_input["content"][0])
                    self.assertLessEqual(call_input.keys(), ResponseFunctionToolCallParam.__annotations__.keys())
                    self.assertLessEqual(reasoning_input.keys(), ResponseReasoningItemParam.__annotations__.keys())
                    self.assertLessEqual(message_input.keys(), ResponseOutputMessageParam.__annotations__.keys())
                    self.assertTrue(all(body["store"] is False for body in request_bodies))
                    self.assertTrue(all("previous_response_id" not in body for body in request_bodies))
                    self.assertEqual(worker._ledger.pending_requests(), [])
                    self.assertGreater(worker.totals()["project_usd"], 0)
                finally:
                    worker.close()


if __name__ == "__main__":
    unittest.main()
