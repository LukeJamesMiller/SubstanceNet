"""Task-only closeout launch/resume checks without model or network calls."""
from contextlib import contextmanager, redirect_stderr, redirect_stdout
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(PROJECT / "census_v12"))
SHARED_RUNTIME_AVAILABLE = importlib.util.find_spec("substancenet_execution_state") is not None


def git(repository, *arguments):
    return subprocess.run(["git", "-C", str(repository), *arguments], check=True,
                          capture_output=True, text=True).stdout.strip()


def json_file(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


class GitFixture:
    """A private worktree and bare origin; no real repository is accessed."""
    def __init__(self, root):
        self.root, self.repository, self.origin = root, root / "repository", root / "origin.git"
        self.state, self.production = root / "state", root / "production"
        self.snapshot = "fixture-closeout"
        self.state.mkdir()
        self.production.mkdir()
        subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(self.origin)], check=True, capture_output=True)
        self.repository.mkdir()
        git(self.repository, "init", "-q", "-b", "main")
        git(self.repository, "config", "user.name", "Closeout fixture")
        git(self.repository, "config", "user.email", "fixture@example.invalid")
        git(self.repository, "remote", "add", "origin", str(self.origin))
        (self.repository / "OVERRIDES.md").write_text(
            "# User Overrides\n\n## Supervisor Settings\n\n| Setting | Value |\n|---|---|\n\n"
            "## Instructions\n\nRetain native metadata and prior successful evidence.\n", encoding="utf-8")
        (self.repository / "QUESTIONS.md").write_text("# Questions\n", encoding="utf-8")
        (self.repository / "STATUS.md").write_text("# Status\n\nCensus closeout pending.\n", encoding="utf-8")
        git(self.repository, "add", ".")
        git(self.repository, "commit", "-qm", "Create isolated closeout fixture")
        git(self.repository, "push", "-q", "-u", "origin", "main")
        self.original_commit = git(self.repository, "rev-parse", "HEAD")
        self.instruction_file = root / "closeout.md"
        self.instruction_file.write_text("Complete the saved closeout only. Do not restart source profiling.\n", encoding="utf-8")


class FakeResponsesClient:
    """OpenAI-compatible response surface with explicitly supplied replies."""
    def __init__(self, responses):
        self.replies = iter(responses)
        self.requests = []
        self.responses = self
        self.closed = False

    def with_options(self, **options):
        return self

    def create(self, **request):
        self.requests.append(json.loads(json.dumps(request)))
        return next(self.replies)

    def close(self):
        self.closed = True


def tool_response(name, arguments, identity):
    return SimpleNamespace(id="response-" + identity, status="completed",
        usage={"input_tokens": 100, "output_tokens": 20, "input_tokens_details": {"cached_tokens": 0}},
        output=[SimpleNamespace(type="function_call", call_id=identity, name=name,
                                arguments=json.dumps(arguments))])


@unittest.skipUnless(SHARED_RUNTIME_AVAILABLE, "installed shared execution runtime must be on PYTHONPATH")
class CloseoutLauncherTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.fixture = GitFixture(Path(self.temporary.name))
        self.launcher = importlib.import_module("substancenet_census_closeout")
        self.runtime = self.launcher.load_runtime(PROJECT / "census_v12")
        self.verification = importlib.import_module("substancenet_closeout_verification")
        self.saved_instructions = "Complete saved census closeout; preserve all retained source receipts."
        self.runtime.controls.update_local_controls(self.fixture.state,
            settings={"budget_usd": 17.5, "project_budget_usd": 701.0, "max_model_calls": None},
            instructions=self.saved_instructions)
        self.original = {"snapshot": self.fixture.snapshot, "run_id": "original-completed-run", "state": "paused",
            "stages_finished": list("ABCDEF"), "workers": [], "sources": [{"row": 1}],
            "counters": {"sources_total": 1, "data_sources_total": 1, "sources_inventoried": 1,
                         "sources_profiled": 1, "sources_assessed": 1, "sources_profile_pending": 0,
                         "running": 0, "failed": 0, "blocked": 0},
            "probe_allowance": {"planned_groups": 0, "groups_completed": 0, "groups_pending": 0, "complete": True}}
        json_file(self.fixture.state / "census/latest.json", self.original)
        json_file(self.fixture.repository / "census" / self.fixture.snapshot / "progress.json", self.original)
        git(self.fixture.repository, "add", "census")
        git(self.fixture.repository, "commit", "-qm", "Retain completed source checkpoint")
        git(self.fixture.repository, "push", "-q", "origin", "main")
        self.fixture.original_commit = git(self.fixture.repository, "rev-parse", "HEAD")
        json_file(self.fixture.state / "census/controls-applied.json",
                  {"settings": {"budget_usd": 11.0, "project_budget_usd": 700.0}})
        self.initial_control_bytes = (self.fixture.state / "census/owner-controls.json").read_bytes()
        self.base_arguments = ["--repo", str(self.fixture.repository), "--runtime", str(PROJECT / "census_v12"),
                               "--snapshot", self.fixture.snapshot]

    @property
    def latest(self):
        return json.loads((self.fixture.state / "census-closeout/latest.json").read_text())

    def evidence(self, repository, snapshot, source_run_id=None, expected_counts=None):
        self.assertEqual(Path(repository), self.fixture.repository)
        self.assertEqual(snapshot, self.fixture.snapshot)
        self.assertEqual(source_run_id, self.original["run_id"])
        self.assertEqual(expected_counts["sources"], 1)
        commit = git(repository, "rev-parse", "HEAD")
        self.assertEqual(commit, git(repository, "rev-parse", "origin/main"))
        return {"verified": True, "state": "complete_with_limitations", "snapshot": snapshot,
                "source_run_id": source_run_id, "result_commit": commit, "remote_main_commit": commit,
                "counts": {"sources": 1, "data_bearing_sources": 1,
                           "measurement_groups_total": 0, "measurement_groups_complete": 0, "measurement_groups_pending": 0},
                "baseline_state": "not_applicable", "verified_output_files": [],
                "original_status_needs_update": True, "checked_utc": self.launcher.now()}

    @contextmanager
    def environment(self, client, verify=None):
        # Redirect only the known production work root, leaving all other Path
        # operations real. No test writes to /mnt or the user's state directory.
        def private_path(*parts):
            if parts and str(parts[0]) == "/mnt/substancenet_data":
                return Path(self.fixture.production, *parts[1:])
            return Path(*parts)
        private_path.home = Path.home
        fake_openai = SimpleNamespace(OpenAI=Mock(return_value=client))
        forbidden_census = SimpleNamespace(main=Mock(side_effect=AssertionError("Census must not restart")),
                                           CensusRun=Mock(side_effect=AssertionError("Census queue must not start")))
        with patch.object(self.launcher, "Path", private_path), \
             patch.object(self.launcher, "load_runtime", return_value=self.runtime), \
             patch.object(self.runtime.state, "state_path", return_value=self.fixture.state), \
             patch.object(self.verification, "verify_closeout", side_effect=verify or self.evidence) as verified, \
             patch.dict(sys.modules, {"openai": fake_openai, "substancenet_execution_census": forbidden_census}), \
             patch.dict(os.environ, {"OPENAI_API_KEY": "fixture-private-openai-key"}), \
             redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            yield verified, forbidden_census, fake_openai

    def run_main(self, client, *arguments, verify=None):
        with self.environment(client, verify):
            return self.launcher.main([*self.base_arguments, *arguments])

    def test_task_only_tools_execute_and_publish_without_restarting_census(self):
        relative = f"census/{self.fixture.snapshot}/closeout-note.md"
        client = FakeResponsesClient([
            tool_response("run_shell", {"command": "python substancenet_execution_census.py --minutes 0",
                "description": "Forbidden queue restart", "timeout_seconds": None}, "forbidden-restart"),
            tool_response("write_file", {"path": relative, "content": "# Verified closeout fixture\n"}, "write-result"),
            tool_response("publish_files", {"paths": [relative], "message": "Publish closeout fixture"}, "publish-result"),
            tool_response("finish", {"summary": "Published fixture closeout is verified."}, "finish-result"),
        ])
        with self.environment(client) as (_, forbidden, _):
            result = self.launcher.main([*self.base_arguments, "--instructions", str(self.fixture.instruction_file)])
            forbidden.main.assert_not_called()
            forbidden.CensusRun.assert_not_called()
        self.assertEqual(result, 0, self.latest.get("issue"))
        self.assertEqual(self.latest["state"], "complete_with_limitations")
        self.assertTrue(self.latest["verification"]["verified"])
        self.assertEqual(len(client.requests), 4)
        self.assertEqual(git(self.fixture.repository, "show", "origin/main:" + relative), "# Verified closeout fixture")
        request_text = json.dumps(client.requests[0]["input"])
        self.assertIn(self.fixture.instruction_file.read_text().strip(), request_text)
        self.assertIn(self.saved_instructions, request_text)
        self.assertIn("Retain native metadata", request_text)
        rejected = Path(self.latest["task_directory"]) / ("tool-" + hashlib.sha256(b"forbidden-restart").hexdigest()[:24] + ".json")
        self.assertEqual(json.loads(rejected.read_text())["result"]["state"], "error")
        self.assertIn("does not restart", json.loads(rejected.read_text())["result"]["error"])

    def test_budget_inherits_saved_controls_and_explicit_arguments_override_without_rewriting_them(self):
        client = FakeResponsesClient([])
        with self.environment(client) as (verified, _, fake_openai):
            self.assertEqual(self.launcher.main([*self.base_arguments, "--check"]), 0)
            inherited = self.latest
            self.assertEqual(inherited["settings"]["budget_usd"], 17.5)
            self.assertEqual(inherited["settings"]["project_budget_usd"], 701.0)
            self.assertIsNone(inherited["settings"]["max_model_calls"])
            self.assertEqual(self.launcher.main([*self.base_arguments, "--check", "--budget-usd", "9.25", "--project-budget-usd", "730"]), 0)
            overridden = self.latest
            self.assertEqual(overridden["settings"]["budget_usd"], 9.25)
            self.assertEqual(overridden["settings"]["project_budget_usd"], 730.0)
            fake_openai.OpenAI.assert_not_called()
            verified.assert_not_called()
        self.assertEqual((self.fixture.state / "census/owner-controls.json").read_bytes(), self.initial_control_bytes)
        self.assertEqual(git(self.fixture.repository, "rev-parse", "HEAD"), self.fixture.original_commit)
        self.assertEqual(self.launcher.parser().parse_args([]).minutes, 0)
        self.assertIsNone(self.launcher.parser().parse_args([]).max_model_calls)

    def test_saved_instruction_task_runs_without_an_instruction_file(self):
        client = FakeResponsesClient([tool_response("finish", {"summary": "Saved task verified."}, "saved-task-finish")])
        self.assertEqual(self.run_main(client), 0, self.latest.get("issue"))
        self.assertIn("CURRENT OWNER TASK:\\n" + self.saved_instructions, json.dumps(client.requests[0]["input"]))
        self.assertEqual(self.latest["source_run_id"], self.original["run_id"])

    def test_completed_task_reverifies_without_buying_another_model_call(self):
        first = FakeResponsesClient([tool_response("finish", {"summary": "Saved task verified."}, "complete-once")])
        self.assertEqual(self.run_main(first), 0, self.latest.get("issue"))
        completed = self.latest
        second = FakeResponsesClient([])
        with self.environment(second) as (verified, _, fake_openai):
            self.assertEqual(self.launcher.main(self.base_arguments), 0, self.latest.get("issue"))
            verified.assert_called_once()
            fake_openai.OpenAI.assert_not_called()
        self.assertEqual(self.latest["run_id"], completed["run_id"])
        self.assertEqual(self.latest["model_calls"], completed["model_calls"])
        self.assertEqual(self.latest["spending"]["run_usd"], completed["spending"]["run_usd"])

    def test_identical_failed_operation_is_not_replayed_on_unchanged_evidence(self):
        arguments = {"command": "exit 7", "description": "Reproduce a persistent closeout failure", "timeout_seconds": None}
        client = FakeResponsesClient([
            tool_response("run_shell", arguments, "first-failure"),
            tool_response("run_shell", arguments, "unchanged-repeat"),
        ])
        self.assertEqual(self.run_main(client), 1)
        self.assertEqual(self.latest["state"], "blocked")
        self.assertIn("RepeatedUnchangedFailure", self.latest["issue"])
        self.assertEqual(len(client.requests), 2)
        shell_logs = list(Path(self.latest["task_directory"]).glob("shell-*.log"))
        self.assertEqual(len(shell_logs), 1)

    def test_resume_retains_task_and_billed_calls_without_replaying_interrupted_shell(self):
        first = FakeResponsesClient([tool_response("run_shell", {"command": "printf harmless",
            "description": "Interrupted fixture operation", "timeout_seconds": None}, "interrupted-shell")])
        with self.environment(first), patch.object(self.launcher.TaskRunner, "run_shell", side_effect=InterruptedError("fixture stop")):
            self.assertEqual(self.launcher.main(self.base_arguments), 130)
        paused = self.latest
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(paused["model_calls"], 1)
        self.assertEqual(json.loads((self.fixture.state / "census/latest.json").read_text()), self.original)
        second = FakeResponsesClient([tool_response("finish", {"summary": "Resumed task verified."}, "resumed-finish")])
        with self.environment(second), patch.object(self.launcher.TaskRunner, "run_shell", side_effect=AssertionError("Interrupted command must not replay")) as shell:
            self.assertEqual(self.launcher.main(self.base_arguments), 0, self.latest.get("issue"))
            shell.assert_not_called()
        resumed = self.latest
        self.assertEqual(resumed["run_id"], paused["run_id"])
        self.assertEqual(resumed["task_key"], paused["task_key"])
        self.assertEqual(resumed["model_calls"], 2)
        self.assertGreaterEqual(resumed["spending"]["run_usd"], paused["spending"]["run_usd"])
        outputs = [item for item in second.requests[0]["input"] if item.get("type") == "function_call_output"]
        self.assertEqual(json.loads(outputs[-1]["output"])["state"], "interrupted")

    def test_model_finish_cannot_mark_complete_before_publication_is_verified(self):
        relative = f"census/{self.fixture.snapshot}/new-closeout-result.md"
        calls = []
        def verified(repository, snapshot, **kwargs):
            calls.append(self.latest["state"])
            tracked = git(repository, "ls-files", "--", relative)
            if not tracked:
                self.assertNotIn(self.latest["state"], {"complete", "complete_with_limitations"})
                self.assertEqual(json.loads((self.fixture.state / "census/latest.json").read_text()), self.original)
                raise self.verification.CloseoutVerificationError("Result publication is not verified yet")
            return self.evidence(repository, snapshot, **kwargs)
        client = FakeResponsesClient([
            tool_response("write_file", {"path": relative, "content": "# Closeout result\n"}, "write-before-confirmation"),
            tool_response("finish", {"summary": "Premature model completion claim"}, "premature-finish"),
            tool_response("publish_files", {"paths": [relative], "message": "Publish result after verification failure"}, "publish-after-failure"),
            tool_response("finish", {"summary": "Published result now confirmed"}, "confirmed-finish"),
        ])
        self.assertEqual(self.run_main(client, verify=verified), 0, self.latest.get("issue"))
        self.assertEqual(len(calls), 3)
        self.assertTrue(all(state == "running" for state in calls))
        self.assertEqual(self.latest["state"], "complete_with_limitations")
        original = json.loads((self.fixture.state / "census/latest.json").read_text())
        self.assertEqual(original["counters"], self.original["counters"])
        self.assertEqual(original["state"], "complete_with_limitations")


if __name__ == "__main__":
    unittest.main()
