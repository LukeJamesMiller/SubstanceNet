"""Storage mode keeps preservation completion separate from the census."""
from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import test_closeout_launcher as closeout_test_support
from test_closeout_launcher import (FakeResponsesClient,
                                   SHARED_RUNTIME_AVAILABLE, git, json_file, tool_response)


@unittest.skipUnless(SHARED_RUNTIME_AVAILABLE, "shared execution runtime required on PYTHONPATH")
class StorageModeTests(unittest.TestCase):
    def setUp(self):
        closeout_test_support.CloseoutLauncherTests.setUp(self)
        self.base_arguments += ["--task-mode", "storage-cleanup", "--production-root", str(self.fixture.production),
                                "--instructions", str(self.fixture.instruction_file)]
        self.fixture.instruction_file.write_text("Preserve the Droplet data elsewhere, then remove verified local copies.\n")
        self.census_checkpoint = (self.fixture.state / "census/latest.json").read_bytes()
        self.census_report = (self.fixture.repository / "census" / self.fixture.snapshot / "progress.json").read_bytes()
        self.storage_complete = True
        self.counts = {"files_total": 2, "bytes_total": 31, "remote_verified_files": 2,
                      "remote_verified_bytes": 31, "newly_saved_files": 1, "newly_saved_bytes": 20,
                      "deleted_files": 2, "deleted_bytes": 31, "remaining_files": 0,
                      "remaining_bytes": 0, "blocked_files": 0, "blocked_bytes": 0}
        self.helper_source = self.fixture.root / "fixture_storage_helper.py"
        self.helper_source.write_text("# An offline helper fixture; performs no source deletion or network IO.\n")

        def summarize(config):
            return {"state": "complete" if self.storage_complete else "blocked",
                    "complete": self.storage_complete, "inventory_complete": True, "counts": dict(self.counts)}

        def initialize(config):
            value = json.loads(Path(config).read_text())
            Path(value["session_directory"]).mkdir(parents=True, exist_ok=True)
            return summarize(config)

        def export_report(config, output):
            output = Path(output)
            output.mkdir(parents=True, exist_ok=True)
            path = output / "RESTORATION-00001.jsonl"
            path.write_text(json.dumps({"file": "fixture.csv", "destination": "verified.fixture", "sha256": "a" * 64}) + "\n")
            return {"publication_paths": [str(path)]}

        def verify(config, require_complete=True):
            value = summarize(config)
            if require_complete and not self.storage_complete:
                raise RuntimeError("One local file has no verified durable destination")
            return value

        self.helper = SimpleNamespace(__file__=str(self.helper_source), USAGE="Offline fixture helper API.",
            initialize=Mock(side_effect=initialize), summarize=Mock(side_effect=summarize),
            export_report=Mock(side_effect=export_report), verify_completion=Mock(side_effect=verify))

    @property
    def latest(self):
        return json.loads((self.fixture.state / "storage-cleanup/latest.json").read_text())

    @contextmanager
    def environment(self, client):
        with patch.dict(sys.modules, {"substancenet_storage_cleanup": self.helper}):
            with closeout_test_support.CloseoutLauncherTests.environment(self, client,
                    verify=Mock(side_effect=AssertionError("Storage completion must not use census verification"))) as result:
                yield result

    def test_storage_finishes_with_separate_report_and_actual_remote_commit(self):
        client = FakeResponsesClient([tool_response("finish", {"summary": "Preservation and retirement receipts verified."}, "storage-finish")])
        with self.environment(client) as (census_verifier, forbidden, _):
            self.assertEqual(self.launcher.main(self.base_arguments), 0, self.latest.get("issue"))
            census_verifier.assert_not_called()
            forbidden.main.assert_not_called()
        state = self.latest
        self.assertEqual(state["state"], "complete")
        self.assertEqual(state["task_mode"], "storage-cleanup")
        self.assertIn("-storage-cleanup-", state["run_id"])
        self.assertEqual(state["verification"]["counts"]["deleted_bytes"], 31)
        self.assertEqual(state["publication"]["commit"], git(self.fixture.repository, "rev-parse", "origin/main"))
        self.assertEqual((self.fixture.state / "census/latest.json").read_bytes(), self.census_checkpoint)
        self.assertEqual((self.fixture.repository / "census" / self.fixture.snapshot / "progress.json").read_bytes(), self.census_report)
        self.assertFalse((self.fixture.repository / "census" / self.fixture.snapshot / "CLOSEOUT_PROGRESS.md").exists())
        self.assertIn("storage cleanup", git(self.fixture.repository, "show", "origin/main:STORAGE_CLEANUP_PROGRESS.md"))
        self.assertFalse((self.fixture.state / "execution/active.json").exists())
        request = json.dumps(client.requests[0]["input"])
        self.assertIn("Preserve the Droplet data", request)
        self.assertNotIn("known blocker\nduplicates allowance", request)
        config = json.loads(Path(state["storage_config"]).read_text())
        self.assertIn(str(self.fixture.state), config["protected_paths"])
        self.assertIn(str(self.fixture.repository / ".git"), config["protected_paths"])

    def test_storage_restart_reverifies_storage_without_another_model_request(self):
        first = FakeResponsesClient([tool_response("finish", {"summary": "Verified storage fixture."}, "finish-once")])
        with self.environment(first):
            self.assertEqual(self.launcher.main(self.base_arguments), 0)
        before = self.latest
        second = FakeResponsesClient([])
        with self.environment(second) as (census_verifier, _, openai):
            self.assertEqual(self.launcher.main(self.base_arguments), 0)
            openai.OpenAI.assert_not_called()
            census_verifier.assert_not_called()
        self.assertEqual(self.latest["run_id"], before["run_id"])
        self.assertEqual(self.latest["model_calls"], before["model_calls"])

    def test_missing_preservation_blocks_storage_even_when_census_is_complete(self):
        self.storage_complete = False
        self.counts.update(remaining_files=1, remaining_bytes=20, blocked_files=1, blocked_bytes=20)
        client = FakeResponsesClient([])
        with self.environment(client):
            runner = self.launcher.TaskRunner(self.launcher.parser().parse_args(self.base_arguments), self.runtime)
            try:
                runner.initialize()
                with self.assertRaisesRegex(RuntimeError, "verified durable destination"):
                    runner.finish("Unsupported completion claim")
                self.assertFalse(runner.completed)
                self.assertNotEqual(runner.data["state"], "complete")
            finally:
                runner.close()

    def test_shell_receives_only_the_existing_repository_credential(self):
        client = FakeResponsesClient([])
        with self.environment(client), patch.dict(os.environ, {
                "GH_TOKEN": "fixture-repository-token", "UNRELATED_SECRET": "fixture-unrelated-secret"}, clear=False):
            runner = self.launcher.TaskRunner(self.launcher.parser().parse_args(self.base_arguments), self.runtime)
            try:
                runner.initialize()
                result = runner.run_shell("python3 - <<'PY'\nimport os,json\nprint(json.dumps({k:bool(os.getenv(k)) for k in ('SUBSTANCENET_RELEASE_TOKEN','GH_TOKEN','OPENAI_API_KEY','UNRELATED_SECRET','SUBSTANCENET_STORAGE_CLEANUP_CONFIG')}))\nPY",
                    "Check credential availability without revealing values")
                available = json.loads(result["output"])
                self.assertEqual(available, {"SUBSTANCENET_RELEASE_TOKEN": True, "GH_TOKEN": False,
                    "OPENAI_API_KEY": False, "UNRELATED_SECRET": False, "SUBSTANCENET_STORAGE_CLEANUP_CONFIG": True})
            finally:
                runner.close()

    def test_storage_accounting_requires_the_storage_phase(self):
        client = FakeResponsesClient([])
        with self.environment(client):
            runner = self.launcher.TaskRunner(self.launcher.parser().parse_args(self.base_arguments), self.runtime)
            try:
                runner.initialize()
                active_path = self.fixture.state / "execution/active.json"
                active = json.loads(active_path.read_text())
                self.assertEqual(active["phase"], "storage_cleanup")
                reason, _ = runner.accounting._closeout_lock_evidence(self.fixture.state, runner.run_id, runner.lock)
                self.assertIsNone(reason)
                active["phase"] = "census_closeout"
                json_file(active_path, active)
                reason, _ = runner.accounting._closeout_lock_evidence(self.fixture.state, runner.run_id, runner.lock)
                self.assertIsNotNone(reason)
                active["phase"] = "storage_cleanup"
                json_file(active_path, active)
            finally:
                runner.close()

    def test_long_operation_publishes_small_progress_without_reexporting_inventory(self):
        client = FakeResponsesClient([])
        with self.environment(client):
            runner = self.launcher.TaskRunner(self.launcher.parser().parse_args(self.base_arguments), self.runtime)
            try:
                runner.initialize()
                self.helper.export_report.assert_not_called()
                runner.current_command = Mock()
                runner.last_storage_publication = 0
                runner.heartbeat(force=True)
                self.helper.export_report.assert_not_called()
                self.assertIn("Inventoried: 2 files; 31 bytes",
                    git(self.fixture.repository, "show", "origin/main:STORAGE_CLEANUP_PROGRESS.md"))
                self.assertEqual((self.fixture.state / "census/latest.json").read_bytes(), self.census_checkpoint)
            finally:
                runner.current_command = None
                runner.close()

    def test_real_storage_helper_refuses_unpreserved_files_despite_completed_census(self):
        source = Path(__file__).resolve().parents[1] / "substancenet_storage_cleanup.py"
        spec = importlib.util.spec_from_file_location("substancenet_storage_cleanup_real_fixture", source)
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        client = FakeResponsesClient([])
        with self.environment(client) as (census_verifier, _, openai), \
                patch.dict(sys.modules, {"substancenet_storage_cleanup": helper}):
            runner = self.launcher.TaskRunner(self.launcher.parser().parse_args(self.base_arguments), self.runtime)
            try:
                runner.initialize()
                config = json.loads(runner.storage_config_path.read_text())
                # The fixture never scans a real home-directory staging path.
                config["roots"] = [str(self.fixture.production), str(self.fixture.repository)]
                json_file(runner.storage_config_path, config)
                initial = helper.summarize(runner.storage_config_path)
                self.assertFalse(initial["inventory_complete"])
                self.assertFalse(initial["complete"])
                published = runner.publish_storage_progress()
                self.assertEqual(published["state"], "published")
                self.assertTrue(published["publication_paths"])
                with self.assertRaisesRegex(helper.PreservationError, "not complete"):
                    runner.finish("The old census being complete is insufficient")
                after = helper.summarize(runner.storage_config_path)
                self.assertGreater(after["counts"]["remaining_files"], 0)
                self.assertFalse(runner.completed)
                self.assertEqual((self.fixture.state / "census/latest.json").read_bytes(), self.census_checkpoint)
                census_verifier.assert_not_called()
                openai.OpenAI.assert_not_called()
            finally:
                runner.close()

    def test_wait_for_owner_refuses_unfinished_independent_work(self):
        self.storage_complete = False
        self.counts.update(remaining_files=2, remaining_bytes=31, blocked_files=1, blocked_bytes=20)
        client = FakeResponsesClient([])
        with self.environment(client):
            runner = self.launcher.TaskRunner(self.launcher.parser().parse_args(self.base_arguments), self.runtime)
            try:
                runner.initialize()
                question = runner.ask_question("private-files", "Private archive destination needed",
                    "One private log has no approved private off-host destination.", ["Provide a private destination"], "private_destination")
                with self.assertRaisesRegex(RuntimeError, "Independent storage work remains"):
                    runner.wait_for_owner(question["question_id"], "A private archive destination is missing.")
                self.assertFalse(runner.exit_requested)
                self.assertFalse(runner.completed)
            finally:
                runner.close()

    def test_wait_for_owner_publishes_waiting_and_stops_api_calls_without_claiming_complete(self):
        self.storage_complete = False
        self.counts.update(remaining_files=1, remaining_bytes=20, blocked_files=1, blocked_bytes=20)
        client = FakeResponsesClient([
            tool_response("ask_question", {"key": "private-files", "title": "Private archive destination needed",
                "detail": "One private log has no approved private off-host destination.",
                "options": ["Provide a private destination"], "decision_kind": "private_destination"}, "ask-owner"),
            tool_response("wait_for_owner", {"question_id": "Q-045", "reason": "A private archive destination is missing."}, "wait-owner"),
        ])
        with self.environment(client) as (census_verifier, _, _):
            self.assertEqual(self.launcher.main(self.base_arguments), 3)
            census_verifier.assert_not_called()
        self.assertEqual(len(client.requests), 2)
        self.assertEqual(self.latest["state"], "waiting_for_owner")
        self.assertNotIn("verification", self.latest)
        self.assertIn("waiting_for_owner", git(self.fixture.repository, "show", "origin/main:STORAGE_CLEANUP_PROGRESS.md"))
        self.assertEqual((self.fixture.state / "census/latest.json").read_bytes(), self.census_checkpoint)
        waiting_run = self.latest["run_id"]
        self.runtime.controls.update_local_controls(self.fixture.state,
            answer=("Q-045", "Use the approved private archive destination already configured."))
        self.storage_complete = True
        self.counts.update(remaining_files=0, remaining_bytes=0, blocked_files=0, blocked_bytes=0)
        resumed = FakeResponsesClient([tool_response("finish", {"summary": "Remaining storage work is verified."}, "finish-after-answer")])
        with self.environment(resumed):
            self.assertEqual(self.launcher.main(self.base_arguments), 0)
        self.assertEqual(self.latest["run_id"], waiting_run)
        self.assertEqual(self.latest["model_calls"], 3)
        self.assertIn("approved private archive destination", json.dumps(resumed.requests[0]["input"]))


if __name__ == "__main__":
    unittest.main()
