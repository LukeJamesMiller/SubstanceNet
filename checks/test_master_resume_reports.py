"""Targeted preservation of generated reports during a master restart."""
from contextlib import contextmanager, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_master_resume_parallel import GENERATED_REPORT_PATHS, run_git, update_checkout
import substancenet_master_resume_parallel as updater
from substancenet_master_controls import update_local_controls


def git(repository, *arguments):
    result = subprocess.run(["git", "-C", str(repository), *arguments],
                            text=True, capture_output=True, check=True)
    return result.stdout.strip()


@contextmanager
def local_authentication(repository, state_directory, environment):
    yield


class MasterResumeReportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.upstream = self.root / "upstream"
        self.checkout = self.root / "checkout"
        self.state = self.root / "state"
        self.upstream.mkdir()
        self.state.mkdir()
        git(self.upstream, "init", "--initial-branch=main")
        self.configure(self.upstream)
        self.write(self.upstream, "master_controls.json", json.dumps({
            "version": 1, "action": "run", "budget_epoch": "parquet-master-v1"}))
        self.write(self.upstream, "OVERRIDES.md", "## Supervisor Settings\n\n| Setting | Value |\n|---|---|\n\n## Instructions\n")
        for path in GENERATED_REPORT_PATHS:
            self.write(self.upstream, path, "baseline report\n")
        self.write(self.upstream, "reader.py", "baseline reader\n")
        self.write(self.upstream, "snapshot/row-54.csv", "preserved source snapshot\n")
        git(self.upstream, "add", ".")
        git(self.upstream, "commit", "-m", "Initial fixture")
        subprocess.run(["git", "clone", str(self.upstream), str(self.checkout)],
                       text=True, capture_output=True, check=True)
        self.configure(self.checkout)
        self.initial_head = git(self.checkout, "rev-parse", "HEAD")
        for path in GENERATED_REPORT_PATHS:
            self.write(self.checkout, path, "local generated report\n")
            self.write(self.upstream, path, "published report\n")
        self.write(self.checkout, "reader.py", "unrelated local reader edit\n")
        (self.checkout / "snapshot/row-54.csv").unlink()

    @staticmethod
    def configure(repository):
        git(repository, "config", "user.name", "SubstanceNet test")
        git(repository, "config", "user.email", "test@example.invalid")
        git(repository, "config", "commit.gpgsign", "false")

    @staticmethod
    def write(repository, path, content):
        target = repository / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    def commit_upstream(self):
        git(self.upstream, "add", ".")
        git(self.upstream, "commit", "-m", "Updated reports and implementation")
        return git(self.upstream, "rev-parse", "HEAD")

    def assert_local_source_edits_preserved(self):
        self.assertEqual((self.checkout / "reader.py").read_text(), "unrelated local reader edit\n")
        self.assertFalse((self.checkout / "snapshot/row-54.csv").exists())

    def assert_report_stash(self):
        saved = git(self.checkout, "rev-parse", "refs/stash")
        self.assertEqual(set(git(self.checkout, "stash", "show", "--name-only", saved).splitlines()),
                         set(GENERATED_REPORT_PATHS))
        for path in GENERATED_REPORT_PATHS:
            self.assertEqual(git(self.checkout, "show", saved + ":" + path), "local generated report")
        self.assertIn("substancenet-master-restart-reports-",
                      git(self.checkout, "stash", "list", "--format=%gs", "--max-count=1"))
        return saved

    def test_fast_forward_stashes_only_generated_reports_and_preserves_source_edits(self):
        expected_head = self.commit_upstream()
        output = StringIO()
        with redirect_stdout(output):
            actual_head = update_checkout(self.checkout, self.state, local_authentication)
        self.assertEqual(actual_head, expected_head)
        self.assert_local_source_edits_preserved()
        self.assertEqual(set(git(self.checkout, "diff", "--name-only").splitlines()),
                         {"reader.py", "snapshot/row-54.csv"})
        for path in GENERATED_REPORT_PATHS:
            self.assertEqual((self.checkout / path).read_text(), "published report\n")
            self.assertIn(path, output.getvalue())
        saved = self.assert_report_stash()
        self.assertIn(saved, output.getvalue())
        self.assertIn("not applied automatically", output.getvalue())

    def test_nonreport_merge_conflict_retains_edits_and_reports_named_path(self):
        self.write(self.upstream, "reader.py", "upstream reader change\n")
        self.commit_upstream()
        with redirect_stdout(StringIO()), self.assertRaises(RuntimeError) as caught:
            update_checkout(self.checkout, self.state, local_authentication)
        self.assertIn("reader.py", str(caught.exception))
        self.assertIn("overwritten", str(caught.exception))
        self.assertEqual(git(self.checkout, "rev-parse", "HEAD"), self.initial_head)
        self.assert_local_source_edits_preserved()
        self.assert_report_stash()
        self.assertFalse(git(self.checkout, "diff", "--cached", "--name-only"))

    def test_staged_nonreport_work_stops_before_any_report_stash(self):
        self.commit_upstream()
        git(self.checkout, "add", "reader.py")
        with self.assertRaisesRegex(RuntimeError, "staged work"):
            update_checkout(self.checkout, self.state, local_authentication)
        self.assertEqual(git(self.checkout, "diff", "--cached", "--name-only"), "reader.py")
        self.assertEqual(git(self.checkout, "rev-parse", "HEAD"), self.initial_head)
        self.assertFalse(git(self.checkout, "stash", "list"))
        self.assert_local_source_edits_preserved()
        for path in GENERATED_REPORT_PATHS:
            self.assertEqual((self.checkout / path).read_text(), "local generated report\n")

    def test_allow_paused_updates_checkout_without_changing_pause_control(self):
        self.write(self.upstream, "master_controls.json", json.dumps({
            "version": 1, "action": "pause", "budget_epoch": "parquet-master-v1"}))
        expected_head = self.commit_upstream()
        with redirect_stdout(StringIO()):
            actual_head = update_checkout(self.checkout, self.state, local_authentication, allow_paused=True)
        self.assertEqual(actual_head, expected_head)
        self.assertEqual(json.loads((self.checkout / "master_controls.json").read_text())["action"], "pause")
        self.assert_local_source_edits_preserved()

    def test_allow_paused_cannot_bypass_stop_control(self):
        self.write(self.upstream, "master_controls.json", json.dumps({
            "version": 1, "action": "stop", "budget_epoch": "parquet-master-v1"}))
        expected_head = self.commit_upstream()
        with redirect_stdout(StringIO()), self.assertRaisesRegex(RuntimeError, "do not request run"):
            update_checkout(self.checkout, self.state, local_authentication, allow_paused=True)
        self.assertEqual(git(self.checkout, "rev-parse", "HEAD"), expected_head)
        self.assertEqual(json.loads((self.checkout / "master_controls.json").read_text())["action"], "stop")
        self.assert_local_source_edits_preserved()

    def test_update_only_installs_under_stop_without_changing_the_owner_control(self):
        self.write(self.upstream, "master_controls.json", json.dumps({
            "version": 1, "action": "stop", "budget_epoch": "parquet-master-v1"}))
        expected_head = self.commit_upstream()
        with redirect_stdout(StringIO()):
            actual_head = update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertEqual(actual_head, expected_head)
        self.assertEqual(json.loads((self.checkout / "master_controls.json").read_text())["action"], "stop")
        self.assert_local_source_edits_preserved()
        self.assert_report_stash()

    def test_local_pause_is_honored_even_when_compatibility_file_says_run(self):
        self.commit_upstream()
        update_local_controls(self.state, {"action": "pause"})
        with redirect_stdout(StringIO()), self.assertRaisesRegex(RuntimeError, "do not request run"):
            update_checkout(self.checkout, self.state, local_authentication)
        with redirect_stdout(StringIO()):
            update_checkout(self.checkout, self.state, local_authentication, allow_paused=True)
        self.assertEqual(updater.effective_owner_controls(self.checkout, self.state)["action"], "pause")

    def test_markdown_stop_is_honored_without_editing_json(self):
        self.write(self.upstream, "OVERRIDES.md", "## Supervisor Settings\n\n| Setting | Value |\n|---|---|\n| Action | stop |\n\n## Instructions\n")
        self.commit_upstream()
        with redirect_stdout(StringIO()), self.assertRaisesRegex(RuntimeError, "do not request run"):
            update_checkout(self.checkout, self.state, local_authentication, allow_paused=True)
        self.assertEqual(updater.effective_owner_controls(self.checkout, self.state)["action"], "stop")

    def test_update_only_does_not_require_valid_control_requests(self):
        expected_head = self.commit_upstream()
        (self.state / "parquet-master").mkdir()
        (self.state / "parquet-master/owner-controls.json").write_text("invalid prior owner edit")
        with redirect_stdout(StringIO()):
            actual_head = update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertEqual(actual_head, expected_head)

    def test_update_only_main_never_executes_the_supervisor(self):
        lock = (self.state / "test.lock").open("a+b")
        state_module = SimpleNamespace(canonical_repository_identity=lambda value: "fixture",
                                       state_path=lambda value: str(self.state))
        auth_module = SimpleNamespace(census_git_authentication=local_authentication)
        def module(name):
            return state_module if name == "substancenet_execution_state" else auth_module
        with patch.object(updater.importlib, "import_module", side_effect=module), \
                patch.object(updater, "load_private_runtime_credentials") as credentials, \
                patch.object(updater, "run_git", return_value="fixture-origin"), \
                patch.object(updater, "acquire_after_stop", return_value=lock), \
                patch.object(updater, "update_checkout", return_value="a" * 40) as update, \
                patch.object(updater.os, "execv") as execute, redirect_stdout(StringIO()):
            result = updater.main(["--repo", str(self.checkout), "--runtime", str(self.root), "--update-only"])
        self.assertEqual(result, 0)
        self.assertTrue(lock.closed)
        self.assertTrue(update.call_args.kwargs["update_only"])
        credentials.assert_called_once_with(self.checkout, self.state)
        execute.assert_not_called()

    def test_update_uses_installed_private_credential_loader_without_fetching(self):
        calls = []
        class Controls:
            def __init__(self, repository, state_directory):
                calls.append((repository, state_directory))
            def poll(self, fetch=False):
                calls.append(fetch)
                return {}
        with patch.object(updater.importlib, "import_module", return_value=SimpleNamespace(CensusControls=Controls)):
            updater.load_private_runtime_credentials(self.checkout, self.state)
        self.assertEqual(calls, [(self.checkout, self.state), False])

    def test_merge_diagnostics_are_bounded_and_remove_remote_urls_and_credentials(self):
        token = "private-github-token-example"
        stderr = ("error: Your local changes would be overwritten by merge:\n\treader.py\n" +
                  "Remote https://user:password@github.com/owner/repository and git@github.com:owner/repository\n" +
                  f"Transport marker: {token}\nAuthorization: Basic private-header-example\n" +
                  "x" * 6000)
        completed = SimpleNamespace(returncode=1, stdout="", stderr=stderr)
        with patch("substancenet_master_resume_parallel.subprocess.run", return_value=completed):
            with self.assertRaises(RuntimeError) as caught:
                run_git(self.checkout, "merge", "--ff-only", "--no-autostash", "origin/main",
                        environment={"GITHUB_TOKEN": token})
        message = str(caught.exception)
        self.assertIn("reader.py", message)
        self.assertIn("[additional Git diagnostics omitted]", message)
        self.assertLess(len(message), 4300)
        for private in (token, "github.com", "private-header-example", "user:password"):
            self.assertNotIn(private, message)


if __name__ == "__main__":
    unittest.main()
