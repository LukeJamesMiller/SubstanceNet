"""Offline CLI integration for FCC seed preparation and the expanded shared DAG."""
from collections import Counter
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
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
import substancenet_run as cli
import substancenet_worker_capacity as worker_capacity
from adapters import cms_fcc_pipeline
from substancenet_workflows import WorkflowExecutor


class LocalPublication:
    def __init__(self, *arguments, **options):
        self.operations = []

    def synchronize(self):
        self.operations.append("synchronize")

    def checkpoint(self, paths, description, force=False):
        self.operations.append(("checkpoint", paths))
        return {"state": "published"}

    def push(self):
        self.operations.append("push")
        return {"state": "published"}


class FccSeedExecutionChecks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.repository = self.root / "repository"
        self.storage = self.root / "volume"
        self.state = self.root / "state"
        self.repository.mkdir()
        self.storage.mkdir()
        subprocess.run(["git", "init", "--quiet", str(self.repository)], check=True)
        subprocess.run(["git", "-C", str(self.repository), "remote", "add", "origin",
                        "https://github.com/example/substancenet.git"], check=True)
        self.editions = ["abcd-0001", "abcd-0002", "abcd-0003"]
        self.failed_seed_editions = set()
        self.seed_failures_remaining = Counter()
        self.instances, self.built_plans, self.commands = [], [], []
        self.active, self.peak = Counter(), Counter()
        self.command_lock = threading.Lock()
        test = self

        class RecordingExecutor(WorkflowExecutor):
            def __init__(self, *arguments, **options):
                super().__init__(*arguments, **options)
                self.creation_options = options
                self.received_plans = []
                test.instances.append(self)

            def run(self, plan):
                self.received_plans.append(json.loads(json.dumps(plan)))
                return super().run(plan)

            def _command(self, task, attempt):
                return test.run_fixture_command(self, task, attempt)

        def build_plan(repository, work_root, runtime, snapshot):
            result = cms_fcc_pipeline.build_tasks(repository, snapshot, work_root, runtime)
            plan = dict(version=1, id="collection-fixture", **result)
            self.built_plans.append(json.loads(json.dumps(plan)))
            return plan

        snapshot = dict(effective_cpu_count=4, memory_total_bytes=16 * 1024**3,
                        memory_available_bytes=14 * 1024**3, warnings=[], filesystems=[
                            dict(roles=["production", "repository", "state"],
                                 free_bytes=100_000_000_000, total_bytes=200_000_000_000)])
        self.source_request = mock.Mock(side_effect=AssertionError("An offline test made a source request."))
        patches = [
            mock.patch.object(cli, "state_path", return_value=self.state),
            mock.patch.object(cli.os.path, "ismount", return_value=True),
            mock.patch.object(cli, "GitPublication", LocalPublication),
            mock.patch.object(cli, "WorkflowExecutor", RecordingExecutor),
            mock.patch.object(cli, "refresh_progress", return_value=[]),
            mock.patch.dict(sys.modules, {"substancenet_recipes": types.SimpleNamespace(build_plan=build_plan)}),
            mock.patch.object(cms_fcc_pipeline, "cms_inventory", return_value=([], [], {})),
            mock.patch.object(cms_fcc_pipeline, "fcc_inventory", side_effect=lambda *args:
                              ([dict(id=identifier) for identifier in self.editions], [], {})),
            mock.patch("substancenet_worker_capacity.probe_capacity", return_value=snapshot),
            mock.patch("urllib.request.urlopen", self.source_request),
            mock.patch.dict(os.environ, {}, clear=True),
        ]
        for active_patch in patches:
            active_patch.start()
            self.addCleanup(active_patch.stop)

    @staticmethod
    def task_action(task):
        arguments = task["argv"]
        for index, argument in enumerate(arguments[:-1]):
            if Path(argument).name in {"fcc_paged_pipeline.py", "source_pipeline.py"}:
                return arguments[index + 1]
        raise AssertionError("Unexpected fixture command.")

    def run_fixture_command(self, executor, task, attempt):
        action = self.task_action(task)
        directory = executor._cwd(task)
        directory.mkdir(parents=True, exist_ok=True)
        arguments = task["argv"]
        edition = arguments[arguments.index("--item") + 1] if "--item" in arguments else directory.name[4:]
        with self.command_lock:
            self.commands.append(dict(id=task["id"], edition=edition, action=action, attempt=attempt))
            self.active["all"] += 1
            self.active[action] += 1
            self.peak["all"] = max(self.peak["all"], self.active["all"])
            self.peak[action] = max(self.peak[action], self.active[action])
        try:
            time.sleep(.025)
            if action == "seed":
                if edition in self.failed_seed_editions or self.seed_failures_remaining[edition] > 0:
                    self.seed_failures_remaining[edition] -= 1
                    return dict(exit_code=1, seconds=.025, interrupted=False,
                                message="Fixture seed failure; only this edition is unavailable.")
                manifest = directory / "api-pages-v1/partition-plan.json"
                manifest.parent.mkdir(parents=True, exist_ok=True)
                manifest.write_text(json.dumps(dict(dataset_id=edition, partitions=[
                    dict(id="p0000", label="records 1 through 200000"),
                    dict(id="p0001", label="records 200001 through 400000")])) + "\n")
            for output in executor._outputs(task):
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text("{}\n")
            return dict(exit_code=0, seconds=.025, interrupted=False, message="Fixture complete.")
        finally:
            with self.command_lock:
                self.active["all"] -= 1
                self.active[action] -= 1

    def run_cli(self, *additional):
        with redirect_stdout(io.StringIO()) as output:
            result = cli.main(["--repo", str(self.repository), "--production-root", str(self.storage),
                               "--reserve-gb", "0.000001", "--workers", "auto", "--max-workers", "2",
                               *additional])
        return result, output.getvalue()

    def test_plan_only_never_executes_seed_or_fcc_queries(self):
        with mock.patch("substancenet_execution_agent.DevelopmentWorker",
                        side_effect=AssertionError("Planning created a model worker.")):
            result, output = self.run_cli("--plan-only")
        self.assertEqual(result, 0)
        self.assertIn('"model_calls": 0', output)
        self.assertEqual(self.instances, [])
        self.assertEqual(self.commands, [])
        self.source_request.assert_not_called()
        self.assertEqual(len(self.built_plans), 1)
        tasks = self.built_plans[0]["tasks"]
        self.assertEqual(sum(self.task_action(task) == "seed" for task in tasks), 3)
        self.assertFalse(any(self.task_action(task) == "partition" for task in tasks))

    def test_failed_seed_blocks_only_its_edition_after_plan_expansion(self):
        self.failed_seed_editions.add("abcd-0001")
        result, _ = self.run_cli("--no-development")
        self.assertEqual(result, 1)  # Useful work completes; one edition remains partial.
        self.source_request.assert_not_called()
        self.assertEqual(len(self.instances), 2)
        seed_executor, main_executor = self.instances
        seed_plan, expanded_plan = seed_executor.received_plans[0], main_executor.received_plans[0]
        self.assertEqual(seed_plan["id"], expanded_plan["id"])
        self.assertTrue(all(self.task_action(task) == "seed" for task in seed_plan["tasks"]))
        self.assertEqual(len(self.built_plans), 3)
        self.assertFalse(any(self.task_action(task) == "partition" for task in self.built_plans[1]["tasks"]))
        self.assertEqual(sum(self.task_action(task) == "partition" for task in expanded_plan["tasks"]), 4)
        states = {task["id"].split("--", 1)[-1]: task["state"] for task in main_executor.records.values()}
        self.assertEqual(states["fcc-abcd-0001-seed"], "failed")
        self.assertEqual(states["fcc-abcd-0001-prepare"], "blocked")
        self.assertEqual(states["fcc-abcd-0001-import"], "blocked")
        for edition in ("abcd-0002", "abcd-0003"):
            self.assertEqual(states[f"fcc-{edition}-partition-p0000"], "succeeded")
            self.assertEqual(states[f"fcc-{edition}-partition-p0001"], "succeeded")
            self.assertEqual(states[f"fcc-{edition}-prepare"], "succeeded")
            self.assertEqual(states[f"fcc-{edition}-import"], "succeeded")
        seed_calls = [command for command in self.commands if command["action"] == "seed"]
        self.assertEqual(len(seed_calls), 3)
        self.assertTrue(all(command["attempt"] == 1 for command in seed_calls))

    def test_retry_failed_does_not_rerun_a_seed_after_its_dag_was_expanded(self):
        # A second seed invocation would succeed, but its new partitions would
        # be absent from the already expanded main DAG. Preserve the first
        # failure until another launch can seed and expand in the proper order.
        self.seed_failures_remaining["abcd-0001"] = 1
        result, _ = self.run_cli("--no-development", "--retry-failed")
        self.assertEqual(result, 1)
        main_executor = self.instances[-1]
        failed_id = "collection-fixture--fcc-abcd-0001-seed"
        self.assertTrue(main_executor.retry_failed)
        self.assertEqual(main_executor.retry_failed_exclude, frozenset({failed_id}))
        bad_seed_calls = [command for command in self.commands if command["action"] == "seed"
                          and command["edition"] == "abcd-0001"]
        self.assertEqual(len(bad_seed_calls), 1)
        self.assertEqual(main_executor.records[failed_id]["state"], "failed")
        self.assertEqual(main_executor.records[failed_id]["attempts"], 1)
        self.assertEqual(main_executor.records["collection-fixture--fcc-abcd-0002-import"]["state"], "succeeded")

        # Explicit retry on a later launch is still allowed in its seed phase;
        # that phase now succeeds and the subsequent plan contains its chunks.
        resumed, _ = self.run_cli("--no-development", "--retry-failed")
        self.assertEqual(resumed, 0)
        main_executor = self.instances[-1]
        self.assertEqual(main_executor.retry_failed_exclude, frozenset())
        self.assertEqual(main_executor.records[failed_id]["state"], "succeeded")
        for partition in ("p0000", "p0001"):
            identifier = f"collection-fixture--fcc-abcd-0001-partition-{partition}"
            self.assertEqual(main_executor.records[identifier]["state"], "succeeded")
        self.source_request.assert_not_called()

    def test_capacity_held_seed_waits_for_the_next_planning_phase(self):
        original_admission = worker_capacity.assess_task_admission

        def admission(snapshot, task, active_tasks, newly_admitted_tasks=(), reserve_bytes=5_000_000_000):
            if len(self.instances) == 1 and task["id"].endswith("fcc-abcd-0001-seed"):
                return dict(allowed=False, reason_code="memory", message="Fixture seed capacity hold.")
            return original_admission(snapshot, task, active_tasks, newly_admitted_tasks, reserve_bytes)

        with mock.patch.object(worker_capacity, "assess_task_admission", side_effect=admission):
            result, _ = self.run_cli("--no-development")
        self.assertEqual(result, 1)
        failed_id = "collection-fixture--fcc-abcd-0001-seed"
        seed_executor, main_executor = self.instances
        self.assertEqual(seed_executor.records[failed_id]["state"], "blocked")
        self.assertEqual(main_executor.held_task_ids, frozenset({failed_id}))
        self.assertEqual(main_executor.records[failed_id]["state"], "blocked")
        self.assertEqual(main_executor.records[failed_id]["attempts"], 0)
        self.assertIn("Planning did not complete in the earlier phase", main_executor.records[failed_id]["message"])
        self.assertEqual(main_executor.records["collection-fixture--fcc-abcd-0001-prepare"]["state"], "blocked")
        self.assertFalse(any(command["edition"] == "abcd-0001" for command in self.commands))
        self.assertEqual(main_executor.records["collection-fixture--fcc-abcd-0002-import"]["state"], "succeeded")

        # Capacity now permits it, but only a new seed phase can create and
        # expose its partition DAG before finalization is considered.
        resumed, _ = self.run_cli("--no-development")
        self.assertEqual(resumed, 0)
        main_executor = self.instances[-1]
        self.assertEqual(main_executor.held_task_ids, frozenset())
        self.assertEqual(main_executor.records[failed_id]["state"], "succeeded")
        for partition in ("p0000", "p0001"):
            identifier = f"collection-fixture--fcc-abcd-0001-partition-{partition}"
            self.assertEqual(main_executor.records[identifier]["state"], "succeeded")
        self.source_request.assert_not_called()

    def test_seed_and_main_execution_share_limit_without_seed_model_coordination(self):
        with mock.patch("substancenet_execution_agent.DevelopmentWorker.recommend_workers",
                        side_effect=AssertionError("Fixture requested model coordination.")) as recommendation:
            result, _ = self.run_cli("--no-development")
        self.assertEqual(result, 0)
        self.source_request.assert_not_called()
        recommendation.assert_not_called()
        self.assertEqual(len(self.instances), 2)
        seed_executor, main_executor = self.instances
        self.assertEqual((seed_executor.workers, main_executor.workers), (2, 2))
        self.assertTrue(seed_executor.capacity_checks)
        self.assertTrue(seed_executor.automatic_workers)
        self.assertIsNone(seed_executor.worker_coordinator)
        self.assertIsNone(seed_executor.on_success)
        self.assertIsNone(seed_executor.on_failure)
        self.assertIsNotNone(main_executor.worker_coordinator)
        self.assertEqual(self.peak["all"], 2)
        self.assertEqual(self.peak["seed"], 2)
        self.assertEqual(self.peak["partition"], 2)
        actions = [command["action"] for command in self.commands]
        self.assertEqual(actions[:3], ["seed"] * 3)
        self.assertEqual(actions.count("seed"), 3)
        self.assertEqual(actions.count("partition"), 6)
        latest = json.loads((self.state / "execution/latest.json").read_text())
        self.assertEqual(latest["summary"]["state"], "complete")
        self.assertEqual(latest["routine_model_calls"], 0)
        self.assertTrue(all(task["attempts"] == 1 for task in latest["summary"]["tasks"]))


if __name__ == "__main__":
    unittest.main()
