"""Offline repair integration: real scheduling and Git, controlled commands and model responses."""
from collections import Counter
from contextlib import redirect_stdout
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import types
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import substancenet_recipes as recipes
import substancenet_run as cli


class RepairedPlanTests(unittest.TestCase):
    def test_only_eligible_command_fields_change_and_inputs_are_preserved(self):
        states = ("failed", "pending", "blocked", "running", "succeeded", "interrupted")
        current = {"version": 1, "id": "fixture", "tasks": [
            {"id": state, "description": state, "argv": ["original"], "revision": "1",
             "timeout_seconds": 30, "cwd": "workspace", "dependencies": [], "outputs": ["result"],
             "resources": ["private"], "writes_checkout": False, "resumable": True, "reserve_bytes": 1}
            for state in states], "execution_states": dict(zip(states, states)),
            "publication_paths": {"succeeded": ["snapshot"]}, "gaps": []}
        original = copy.deepcopy(current)
        reloaded = copy.deepcopy(current)
        for task in reloaded["tasks"]:
            task.update(argv=["corrected"], revision="2", timeout_seconds=60,
                        description="redefined", cwd="repo", dependencies=["missing"], outputs=["other"],
                        resources=["checkout"], writes_checkout=True, resumable=False, reserve_bytes=999)
        revised = cli.merge_repaired_plan(current, reloaded)
        self.assertEqual(current, original)
        self.assertNotIn("execution_states", revised)
        self.assertEqual(revised["publication_paths"], current["publication_paths"])
        for task, previous in zip(revised["tasks"], current["tasks"]):
            expected = dict(previous)
            if task["id"] in {"failed", "pending", "blocked"}:
                expected.update(argv=["corrected"], revision="2", timeout_seconds=60)
            self.assertEqual(task, expected)

    def test_omitted_completed_tasks_and_new_tasks_do_not_replace_current_plan(self):
        completed = {"id": "done", "argv": ["true"], "outputs": ["retained"]}
        failed = {"id": "failed", "argv": ["false"], "dependencies": ["done"]}
        current = {"id": "fixture", "tasks": [completed, failed],
                   "execution_states": {"done": "succeeded", "failed": "failed"}}
        reloaded = {"id": "fixture", "tasks": [
            {**failed, "argv": ["true"], "revision": "2", "dependencies": []},
            {"id": "unrelated-new-work", "argv": ["true"]}]}
        revised = cli.merge_repaired_plan(current, reloaded)
        self.assertEqual(revised["tasks"], [completed, {**failed, "argv": ["true"], "revision": "2"}])

    def test_structural_changes_or_unknown_execution_state_do_not_trigger_retry(self):
        task = {"id": "failed", "argv": ["false"], "outputs": ["retained"]}
        current = {"id": "fixture", "tasks": [task], "execution_states": {"failed": "failed"}}
        candidate = {"id": "fixture", "tasks": [{**task, "outputs": ["other"], "writes_checkout": True}]}
        self.assertIsNone(cli.merge_repaired_plan(current, candidate))
        current.pop("execution_states")
        candidate["tasks"][0]["argv"] = ["true"]
        self.assertIsNone(cli.merge_repaired_plan(current, candidate))
        with self.assertRaisesRegex(ValueError, "plan identity"):
            cli.merge_repaired_plan(current, {**candidate, "id": "replacement"})


class RepairCliTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.repo, self.storage, self.state = self.root / "repo", self.root / "volume", self.root / "state"
        self.repo.mkdir()
        self.storage.mkdir()
        subprocess.run(["git", "init", "--quiet", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "remote", "add", "origin",
                        "https://github.com/example/substancenet.git"], check=True)
        for key, value in (("user.name", "Offline Test"), ("user.email", "offline@example.invalid")):
            subprocess.run(["git", "-C", str(self.repo), "config", key, value], check=True)
        self.plan = {"version": 1, "id": "fixture", "tasks": [], "gaps": []}
        self.command_calls, self.executor_passes, self.worker_options = [], [], []
        self.executor_active = False
        self.commit_development = True
        self.failures = {"broken"}
        self.command_action = self.default_command
        self.api = mock.Mock(return_value={"state": "complete", "summary": "No command correction.",
                                           "changed_paths": [], "model_calls": 1})
        fixture = self

        class LocalPublication:
            def __init__(self, *args, **kwargs):
                pass

            def synchronize(self):
                pass

            def checkpoint(self, paths, description, force=False):
                if description.startswith("implement ") and fixture.commit_development:
                    fixture.commit_paths(paths)
                return {"state": "published"}

            def push(self):
                return {"state": "published"}

        class FakeDevelopmentWorker:
            def __init__(self, *args, **kwargs):
                self.calls = 0
                fixture.worker_options.append(kwargs)

            def develop(self, identifier, instructions, context, **kwargs):
                self.calls += 1
                return fixture.api(identifier, context)

            def totals(self):
                return {"model_calls": self.calls, "run_usd": self.calls * .01,
                        "project_usd": self.calls * .01, "remaining_usd": 10 - self.calls * .01}

            def close(self):
                pass

        original_run = cli.WorkflowExecutor.run

        def run_executor(executor, plan):
            fixture.executor_passes.append(executor)
            fixture.executor_active = True
            try:
                return original_run(executor, plan)
            finally:
                fixture.executor_active = False

        def command(executor, task, attempt):
            fixture.command_calls.append((task["id"], task["revision"]))
            return fixture.command_action(task)

        recipe_module = types.SimpleNamespace(build_plan=lambda *args, **kwargs: self.plan)
        patches = [
            mock.patch.object(cli, "state_path", return_value=self.state),
            mock.patch.object(cli.os.path, "ismount", return_value=True),
            mock.patch.object(cli, "GitPublication", LocalPublication),
            mock.patch.object(cli, "construction_handoff_valid", return_value=True),
            mock.patch.object(cli, "refresh_progress", return_value=[]),
            mock.patch.object(cli.WorkflowExecutor, "run", run_executor),
            mock.patch.object(cli.WorkflowExecutor, "_command", command),
            mock.patch("substancenet_execution_agent.DevelopmentWorker", FakeDevelopmentWorker),
            mock.patch.dict(sys.modules, {"substancenet_recipes": recipe_module}),
            mock.patch.dict(os.environ, {"OPENAI_API_KEY": "offline-fixture-key"}, clear=True),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def tasks(self, *identifiers):
        self.plan["tasks"] = [
            {"id": identifier, "description": identifier, "argv": ["{python}", "{repo}/collectors/original.py",
             "--job", identifier], "revision": "original", "outputs": [], "resumable": True}
            for identifier in identifiers]

    @staticmethod
    def result(code=0, message=""):
        return {"exit_code": code, "seconds": 0, "message": message, "interrupted": False, "log_file": ""}

    def default_command(self, task):
        identifier = task["id"].removeprefix("fixture--")
        if identifier in self.failures and task["revision"] == "original":
            message = "HTTP 403 Forbidden" if identifier == "unrelated" else "ValueError: Unexpected monthly rate or denominator"
            return self.result(1, message)
        return self.result()

    def commit_paths(self, paths):
        subprocess.run(["git", "-C", str(self.repo), "add", "--", *paths], check=True)
        subprocess.run(["git", "-C", str(self.repo), "commit", "--quiet", "-m", "fixture correction"], check=True)

    def write_override(self, *identifiers):
        path = self.repo / "execution/task_overrides.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"version": 1, "tasks": {
            "fixture--" + identifier: {"argv": ["{python}", "{repo}/collectors/corrected.py"], "revision": "corrected"}
            for identifier in identifiers}}))
        return {"state": "complete", "summary": "Focused fixture correction accepted.",
                "changed_paths": ["execution/task_overrides.json"], "model_calls": 1}

    def run_cli(self, *extra):
        with redirect_stdout(io.StringIO()):
            code = cli.main(["--repo", str(self.repo), "--production-root", str(self.storage),
                             "--snapshot", "fixture", "--reserve-gb", "0.000001", "--workers", "3", *extra])
        report = json.loads((self.state / "execution/latest.json").read_text())
        self.assertIsNone(report["error"], report)
        return code, report

    def test_repair_begins_during_first_executor_pass_with_private_work_running(self):
        self.tasks("broken", "independent")
        independent_started, release_independent = threading.Event(), threading.Event()

        def command(task):
            if task["id"] == "fixture--independent":
                independent_started.set()
                self.assertTrue(release_independent.wait(3))
            elif task["revision"] == "original":
                self.assertTrue(independent_started.wait(3))
            return self.default_command(task)

        def repair(identifier, context):
            try:
                self.assertEqual(len(self.executor_passes), 1)
                self.assertTrue(self.executor_active)
                self.assertEqual(self.executor_passes[0].records["fixture--independent"]["state"], "running")
                self.assertTrue(identifier.startswith("repair-"))
                return self.write_override("broken")
            finally:
                release_independent.set()

        self.command_action, self.api.side_effect = command, repair
        code, report = self.run_cli()
        self.assertEqual(code, 0)
        self.assertEqual(report["summary"]["counts"]["succeeded"], 2)
        self.assertEqual(report["summary"]["state"], "complete")
        self.assertEqual(len(self.executor_passes), 1)
        self.api.assert_called_once()

    def test_committed_override_retries_only_changed_failure(self):
        self.tasks("broken", "unrelated", "successful")
        self.failures.add("unrelated")
        self.api.side_effect = lambda *args: self.write_override("broken")
        code, report = self.run_cli()
        self.assertEqual(code, 1)
        self.assertEqual(Counter(identifier for identifier, _ in self.command_calls),
                         {"fixture--broken": 2, "fixture--unrelated": 1, "fixture--successful": 1})
        records = {record["id"]: record for record in report["summary"]["tasks"]}
        self.assertEqual(records["fixture--broken"]["state"], "succeeded")
        self.assertEqual(records["fixture--unrelated"]["state"], "failed")
        self.assertEqual(records["fixture--successful"]["state"], "succeeded")
        self.assertEqual(len(self.executor_passes), 1)
        self.api.assert_called_once()

    def test_complete_without_changed_plan_does_not_retry(self):
        self.tasks("broken")
        code, report = self.run_cli()
        self.assertEqual(code, 1)
        self.assertEqual(self.command_calls, [("fixture--broken", "original")])
        self.assertEqual(report["repair"]["state"], "unchanged")
        self.api.assert_called_once()

    def test_complete_with_uncommitted_override_does_not_retry(self):
        self.tasks("broken")
        self.commit_development = False
        self.api.side_effect = lambda *args: self.write_override("broken")
        code, report = self.run_cli()
        self.assertEqual(code, 1)
        self.assertEqual(self.command_calls, [("fixture--broken", "original")])
        self.assertEqual(report["repair"]["state"], "unchanged")
        self.assertTrue((self.repo / "execution/task_overrides.json").exists())
        self.api.assert_called_once()

    def test_disabled_development_or_zero_allowance_never_calls_model(self):
        self.tasks("broken")
        for arguments in (("--no-development",), ("--budget-usd", "0"), ("--max-model-calls", "0")):
            with self.subTest(arguments=arguments):
                code, report = self.run_cli(*arguments)
                self.assertEqual(code, 1)
                self.assertEqual(report["model"]["model_calls"], 0)
                self.assertEqual(report["repair"]["state"], "disabled")
                self.api.assert_not_called()
        self.assertEqual(self.worker_options[0]["budget_usd"], 0)
        self.assertFalse((self.state / "spending.sqlite3").exists())

    def test_committed_sibling_correction_applies_without_another_model_call(self):
        self.tasks("broken", "sibling")
        self.failures.add("sibling")
        sibling_started, release_sibling = threading.Event(), threading.Event()

        def command(task):
            if task["revision"] == "original":
                if task["id"] == "fixture--sibling":
                    sibling_started.set()
                    self.assertTrue(release_sibling.wait(3))
                else:
                    self.assertTrue(sibling_started.wait(3))
            return self.default_command(task)

        def repair(identifier, context):
            try:
                self.assertEqual(self.executor_passes[0].records["fixture--sibling"]["state"], "running")
                return self.write_override("broken", "sibling")
            finally:
                release_sibling.set()

        self.command_action, self.api.side_effect = command, repair
        code, report = self.run_cli()
        self.assertEqual(code, 0)
        self.assertEqual(report["summary"]["counts"]["succeeded"], 2)
        self.assertEqual(report["summary"]["state"], "complete")
        self.assertEqual(Counter(self.command_calls), {
            ("fixture--broken", "original"): 1, ("fixture--broken", "corrected"): 1,
            ("fixture--sibling", "original"): 1, ("fixture--sibling", "corrected"): 1})
        self.assertEqual(report["repair"]["state"], "applied")
        self.api.assert_called_once()

    def test_request_400_blocks_later_distinct_repair_while_independent_work_finishes(self):
        import substancenet_execution_agent as development

        self.tasks("broken", "later-source", "independent")
        self.plan["tasks"][1]["argv"][1] = "{repo}/collectors/later_source.py"
        later_started, independent_started, repair_finished = threading.Event(), threading.Event(), threading.Event()
        rejection = "BadRequestError: Error code: 400 - Unknown parameter: 'input[2].async_'. Did you mean 'async'?"
        blocked_reason = "The API rejected a request with HTTP 400; further model calls are paused for this run. " + rejection
        original_totals = development.DevelopmentWorker.totals
        original_select = cli.RepairPolicy.select
        selected_failures = []

        def totals(worker):
            return {**original_totals(worker), "api_blocked": blocked_reason if worker.calls else None}

        def select(policy, failures, current_plan):
            selected_failures.append([failure["id"] for failure in failures])
            return original_select(policy, failures, current_plan)

        def command(task):
            if task["id"] == "fixture--later-source":
                later_started.set()
                self.assertTrue(repair_finished.wait(3))
                return self.result(1, "KeyError: missing source geography column")
            if task["id"] == "fixture--independent":
                independent_started.set()
                self.assertTrue(repair_finished.wait(3))
                return self.result()
            self.assertTrue(later_started.wait(3))
            self.assertTrue(independent_started.wait(3))
            return self.default_command(task)

        def repair(identifier, context):
            try:
                self.assertEqual([task["id"] for task in context["failed_tasks"]], ["fixture--broken"])
                records = self.executor_passes[0].records
                self.assertEqual(records["fixture--later-source"]["state"], "running")
                self.assertEqual(records["fixture--independent"]["state"], "running")
                return {"state": "blocked", "summary": rejection, "changed_paths": [], "model_calls": 1}
            finally:
                repair_finished.set()

        self.command_action, self.api.side_effect = command, repair
        with mock.patch.object(development.DevelopmentWorker, "totals", totals), \
                mock.patch.object(cli.RepairPolicy, "select", select):
            code, report = self.run_cli()

        self.assertEqual(code, 1)
        self.api.assert_called_once()
        self.assertEqual(report["model"]["model_calls"], 1)
        self.assertEqual(report["repair"]["packets_started"], 1)
        self.assertEqual(report["repair"]["state"], "blocked")
        self.assertEqual(report["repair"]["message"], blocked_reason)
        self.assertEqual(selected_failures, [["fixture--broken"]])
        attempts = json.loads((self.state / "execution/repair_attempts.json").read_text())["attempts"]
        self.assertEqual(len(attempts), 1)
        records = {record["id"]: record for record in report["summary"]["tasks"]}
        self.assertEqual(records["fixture--broken"]["state"], "failed")
        self.assertEqual(records["fixture--later-source"]["state"], "failed")
        self.assertEqual(records["fixture--independent"]["state"], "succeeded")
        self.assertEqual(Counter(identifier for identifier, _ in self.command_calls),
                         {"fixture--broken": 1, "fixture--later-source": 1, "fixture--independent": 1})


class WonderRecipeRevisionTests(unittest.TestCase):
    def test_source_corrections_do_not_bump_base_or_registration_revisions(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repository = root / "repo"
            wonder = repository / "snapshots/fixture/row_09"
            wonder.mkdir(parents=True)
            (wonder / "manifest.json").write_text(json.dumps({"files": {"D176-2022-any-opioid-monthly-07.tsv": "hash"}}))
            inventory = repository / "collection_records/fbi-crime/selector-inventory/inventory.json"
            inventory.parent.mkdir(parents=True)
            inventory.write_text(json.dumps({"in_period_choices": [{
                "product": "jurisdiction_nibrs_incident_archive", "original_filename": "AL-2024.zip",
                "object_key": "nibrs/incident/2024/AL-2024.zip"}]}))
            empty_adapter = types.SimpleNamespace(build_tasks=lambda *args: {"tasks": [], "publication_paths": {}, "gaps": []})
            with mock.patch.dict(sys.modules, {"adapters.acs_pipeline": empty_adapter,
                                               "adapters.cms_fcc_pipeline": empty_adapter}):
                plan = recipes.build_plan(repository, root / "work", BASE, snapshot="fixture", python_executable=sys.executable)
        self.assertEqual(recipes.RECIPE_REVISION, "2026-12-deterministic-1")
        self.assertNotEqual(recipes.WONDER_MONTHLY_REVISION, recipes.RECIPE_REVISION)
        tasks = {task["id"]: task for task in plan["tasks"]}
        self.assertEqual(set(tasks), {"wonder-monthly-2022", "wonder-monthly-2022-register", "fbi-al-2024", "fbi-al-2024-register"})
        for identifier, task in tasks.items():
            expected = recipes.WONDER_MONTHLY_REVISION if identifier == "wonder-monthly-2022" else recipes.RECIPE_REVISION
            if identifier == "fbi-al-2024":
                expected += "+release-api-3+fbi-context-3"
            self.assertEqual(task["revision"], expected)


if __name__ == "__main__":
    unittest.main()
