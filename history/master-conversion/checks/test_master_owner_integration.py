"""Owner commands reach the supervisor without altering the accounting epoch."""
from copy import deepcopy
import unittest

from checks import test_master_parallel_runner as parallel_fixture
from substancenet_master_controls import update_local_controls
from substancenet_master_reporting import render_markdown


class MasterOwnerIntegrationTests(unittest.TestCase):
    def setUp(self):
        fixture = parallel_fixture.ParallelRunnerTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        self.fixture = fixture
        self.runner = fixture.runner
        self.runner.master_owner_controls = {}
        self.runner._prior_master_owner_controls = {}
        self.runner._owner_controls_loaded = False
        self.runner._launch_cli_settings = {}

    def request(self, **updates):
        return update_local_controls(self.runner.state_directory, updates,
                                     defaults=self.fixture.owner)

    def test_budget_command_reaches_live_ledger_without_resetting_charges(self):
        runner = self.runner
        ledger = runner.state_directory / "parquet-master/accounting/parquet-master-v1/spending.sqlite3"
        ledger.parent.mkdir(parents=True)
        ledger.write_bytes(b"existing charges and pending reservations\n")
        previous = deepcopy(runner.data)
        runner.refresh_controls()
        self.request(budget_usd=60, project_budget_usd=250)
        runner.refresh_controls()
        self.assertEqual((runner.ledger.run_budget_usd, runner.ledger.project_budget_usd), (60, 250))
        for name in ("run_id", "budget_epoch", "model_calls", "spending"):
            self.assertEqual(runner.data[name], previous[name])
        self.assertEqual(ledger.read_bytes(), b"existing charges and pending reservations\n")
        self.assertEqual(runner.data["master_owner_controls"]["sources"]["budget_usd"], "local")
        self.assertEqual(runner.data["owner_control_interface_version"], 1)

    def test_markdown_settings_override_json_and_historical_cleanup_settings(self):
        runner = self.runner
        runner._git_text = lambda revision, path: (
            "## Supervisor Settings\n\n| Setting | Value |\n|---|---|\n"
            "| Run budget USD | 55 |\n| Project budget USD | 225 |\n| Action | pause |\n"
            "| Workers | 3 |\n\n## Instructions\nHistorical run budget was 900.\n")
        runner.refresh_controls()
        self.assertEqual((runner.settings["budget_usd"], runner.settings["project_budget_usd"]), (55, 225))
        self.assertEqual(runner.settings["action"], "pause")
        self.assertEqual(runner.settings["requested_workers"], 3)
        self.assertEqual(runner.data["master_owner_controls"]["sources"]["budget_usd"], "github")

    def test_pause_does_not_lift_saved_lower_budget_but_explicit_budget_does(self):
        runner = self.runner
        runner.refresh_controls()
        runner.cli_settings = {"budget_usd": 20}
        self.request(action="pause")
        runner.refresh_controls()
        self.assertEqual(runner.settings["budget_usd"], 20)
        self.assertEqual(runner.settings["action"], "pause")
        self.request(budget_usd=30)
        runner.refresh_controls()
        self.assertEqual(runner.settings["budget_usd"], 30)
        self.assertNotIn("budget_usd", runner.cli_settings)

    def test_identical_reissued_budget_is_a_new_owner_request(self):
        runner = self.runner
        self.request(budget_usd=30)
        runner.refresh_controls()
        runner.cli_settings = {"budget_usd": 20}
        runner.refresh_controls()
        self.assertEqual(runner.settings["budget_usd"], 20)
        self.request(budget_usd=30)
        runner.refresh_controls()
        self.assertEqual(runner.settings["budget_usd"], 30)

    def test_new_owner_budget_supersedes_old_saved_flag_on_relaunch(self):
        runner = self.runner
        runner.refresh_controls()
        saved_request = deepcopy(runner.master_owner_controls)
        self.request(budget_usd=60)
        runner.master_owner_controls = {}
        runner._prior_master_owner_controls = saved_request
        runner._owner_controls_loaded = False
        runner.cli_settings = {"budget_usd": 20}
        runner.refresh_controls()
        self.assertEqual(runner.settings["budget_usd"], 60)

    def test_fresh_lower_cli_flag_survives_initial_owner_request_loading(self):
        runner = self.runner
        self.request(budget_usd=60)
        runner.cli_settings = runner._launch_cli_settings = {"budget_usd": 10}
        runner.refresh_controls()
        self.assertEqual(runner.settings["budget_usd"], 10)
        self.request(budget_usd=60)
        runner.refresh_controls()
        self.assertEqual(runner.settings["budget_usd"], 60)

    def test_upgrade_preserves_saved_lower_cap_without_new_budget_direction(self):
        runner = self.runner
        runner.cli_settings = {"budget_usd": 20}
        runner.refresh_controls()
        self.assertEqual(runner.settings["budget_usd"], 20)
        self.request(action="run")
        runner.refresh_controls()
        self.assertEqual(runner.settings["budget_usd"], 20)

    def test_reissued_worker_request_overrides_agent_target(self):
        runner = self.runner
        self.request(requested_workers=8)
        runner.refresh_controls()
        runner.set_workers(4, "Measured resource limit")
        runner.refresh_controls()
        self.assertEqual(runner.settings["requested_workers"], 4)
        self.request(requested_workers=8)
        runner.refresh_controls()
        self.assertEqual(runner.settings["requested_workers"], 8)

    def test_public_report_identifies_the_applied_local_controls(self):
        self.request(budget_usd=60)
        self.runner.refresh_controls()
        report = render_markdown(self.runner.data)
        self.assertIn("Control application receipt", report)
        self.assertIn("Local owner settings: budget_usd", report)
        self.assertIn("substancenet controls", report)


if __name__ == "__main__":
    unittest.main()
