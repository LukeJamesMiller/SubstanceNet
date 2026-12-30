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

    def add_runtime_baseline(self, files):
        """Add tracked Python before creating the local/published repair split."""
        for path, content in files.items():
            self.write(self.upstream, path, content)
        git(self.upstream, "add", "--", *files)
        git(self.upstream, "commit", "-m", "Baseline runtime repair fixture")
        git(self.checkout, "fetch", "origin", "main")
        git(self.checkout, "merge", "--ff-only", "origin/main")
        self.initial_head = git(self.checkout, "rev-parse", "HEAD")

    def retained_repair_receipt(self):
        receipts = list((self.state / "parquet-master/update-repairs").glob("*/receipt.json"))
        self.assertEqual(len(receipts), 1)
        return receipts[0].parent, json.loads(receipts[0].read_text())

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

    def test_two_runtime_conflicts_install_update_and_queue_exact_retained_evidence(self):
        baseline = {
            "substancenet_master_batch.py": "def choose_table():\n    return 'baseline batch'\n",
            "substancenet_master_data.py": "def native_value():\n    return 'baseline data'\n",
        }
        self.add_runtime_baseline(baseline)
        local = {
            "substancenet_master_batch.py": b"def choose_table():\r\n    return 'retained local batch'\r\n",
            "substancenet_master_data.py": b"def native_value():\n    return 'retained local data'\n",
        }
        incoming = {
            "substancenet_master_batch.py": b"def choose_table():\n    return 'published batch'\n",
            "substancenet_master_data.py": b"def native_value():\n    return 'published data'\n",
        }
        for path in baseline:
            (self.checkout / path).write_bytes(local[path])
            (self.upstream / path).write_bytes(incoming[path])
        expected_head = self.commit_upstream()
        update_local_controls(self.state, {"action": "pause"})
        owner_path = self.state / "parquet-master/owner-controls.json"
        owner_bytes = owner_path.read_bytes()
        ledger_path = self.state / "accounting/retained-ledger.json"
        ledger_path.parent.mkdir()
        ledger_bytes = b'{"run_id":"retained-run","epoch":"parquet-master-v1","spent_usd":17.25,"reservations":["pending"]}\n'
        ledger_path.write_bytes(ledger_bytes)
        latest = self.state / "parquet-master/latest.json"
        latest_bytes = b'{"task_mode":"parquet-master","run_id":"retained-run","task_key":"frozen-master"}\n'
        latest.write_bytes(latest_bytes)
        with redirect_stdout(StringIO()):
            actual_head = update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertEqual(actual_head, expected_head)
        self.assert_local_source_edits_preserved()
        self.assertEqual(owner_path.read_bytes(), owner_bytes)
        self.assertEqual(ledger_path.read_bytes(), ledger_bytes)
        self.assertEqual(latest.read_bytes(), latest_bytes)
        self.assertFalse(git(self.checkout, "ls-files", "--unmerged"))
        self.assertFalse(git(self.checkout, "diff", "--cached", "--name-only"))
        directory, receipt = self.retained_repair_receipt()
        self.assertEqual(receipt["state"], "needs_supervisor_integration")
        self.assertEqual(receipt["base_commit"], self.initial_head)
        self.assertEqual(receipt["incoming_commit"], expected_head)
        saved = receipt["stash_commit"]
        self.assertIn(saved, git(self.checkout, "stash", "list", "--format=%H").splitlines())
        self.assertEqual(git(self.checkout, "cat-file", "-t", saved), "commit")
        entries = {entry["path"]: entry for entry in receipt["files"]}
        self.assertEqual(set(entries), set(baseline))
        for path, entry in entries.items():
            self.assertEqual((self.checkout / path).read_bytes(), incoming[path])
            self.assertEqual(entry["state"], "deferred")
            self.assertTrue(entry["reason"])
            self.assertEqual((directory / entry["base_file"]).read_bytes(), baseline[path].encode())
            self.assertEqual((directory / entry["local_file"]).read_bytes(), local[path])
            self.assertEqual((directory / entry["incoming_file"]).read_bytes(), incoming[path])
            self.assertIn(path.encode(), (directory / entry["patch_file"]).read_bytes())
            saved_bytes = subprocess.run(["git", "-C", str(self.checkout), "show", saved + ":" + path],
                                         capture_output=True, check=True).stdout
            self.assertEqual(saved_bytes, local[path])
            self.assertEqual((directory / entry["local_file"]).stat().st_mode & 0o777, 0o600)
        work = self.root / "existing-master-work"
        work.mkdir()
        candidates = updater.pending_update_repair_candidates(self.state, work)
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        self.assertEqual(set(candidate["files"]), set(baseline))
        self.assertEqual(candidate["original_jobs"], [])
        self.assertEqual(candidate["tables"], 0)
        self.assertEqual(candidate["priority"], 0)
        self.assertTrue(candidate["repair_receipt"].startswith("work/retained-code-repairs/"))
        copied_path = work / candidate["repair_receipt"].removeprefix("work/")
        self.assertEqual(copied_path.read_bytes(), (directory / "receipt.json").read_bytes())
        for entry in receipt["files"]:
            for key in ("base_file", "local_file", "patch_file", "incoming_file"):
                self.assertEqual((copied_path.parent / entry[key]).read_bytes(), (directory / entry[key]).read_bytes())
        self.assertEqual(updater.pending_update_repair_candidates(self.state, work), candidates)

    def test_nonoverlapping_runtime_and_nested_check_repairs_reapply_cleanly(self):
        baseline = ("def local_rule():\n    return 'baseline local'\n\n\n"
                    "def published_rule():\n    return 'baseline published'\n")
        paths = ("substancenet_master_batch.py", "checks/runtime/test_native.py")
        self.add_runtime_baseline(dict.fromkeys(paths, baseline))
        for path in paths:
            self.write(self.checkout, path, baseline.replace("baseline local", "retained local fix"))
            self.write(self.upstream, path, baseline.replace("baseline published", "published update"))
        expected_head = self.commit_upstream()
        with redirect_stdout(StringIO()):
            actual_head = update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertEqual(actual_head, expected_head)
        directory, receipt = self.retained_repair_receipt()
        self.assertEqual(receipt["state"], "reconciled")
        self.assertEqual({entry["state"] for entry in receipt["files"]}, {"reapplied"})
        expected = baseline.replace("baseline local", "retained local fix").replace("baseline published", "published update")
        for path in paths:
            self.assertEqual((self.checkout / path).read_text(), expected)
        self.assertFalse(git(self.checkout, "ls-files", "--unmerged"))
        self.assertFalse(git(self.checkout, "diff", "--cached", "--name-only"))
        self.assertEqual(updater.pending_update_repair_candidates(self.state, self.root / "work"), [])
        self.assertIn(receipt["stash_commit"], git(self.checkout, "stash", "list", "--format=%H"))
        self.assert_local_source_edits_preserved()

    def test_runtime_repair_already_published_is_not_deferred_or_replayed(self):
        path = "substancenet_master_data.py"
        self.add_runtime_baseline({path: "VALUE = 'baseline'\n"})
        updated = "VALUE = 'same retained repair'\n"
        self.write(self.checkout, path, updated)
        self.write(self.upstream, path, updated)
        expected_head = self.commit_upstream()
        with redirect_stdout(StringIO()):
            actual_head = update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertEqual(actual_head, expected_head)
        directory, receipt = self.retained_repair_receipt()
        self.assertEqual(receipt["state"], "reconciled")
        self.assertEqual(receipt["files"][0]["state"], "already_present")
        self.assertEqual((self.checkout / path).read_text(), updated)
        self.assertEqual(git(self.checkout, "diff", "--name-only", "--", path), "")
        self.assertEqual(updater.pending_update_repair_candidates(self.state, self.root / "work"), [])
        with redirect_stdout(StringIO()):
            update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertEqual(self.retained_repair_receipt()[1]["id"], receipt["id"])
        self.assertIn(receipt["stash_commit"], git(self.checkout, "stash", "list", "--format=%H"))

    def test_mixed_clean_and_conflicting_modules_keep_the_published_group_active(self):
        clean_path = "substancenet_master_batch.py"
        conflict_path = "substancenet_master_data.py"
        baseline_clean = ("def local_rule():\n    return 'baseline local'\n\n\n"
                          "def published_rule():\n    return 'baseline published'\n")
        self.add_runtime_baseline({clean_path: baseline_clean, conflict_path: "VALUE = 'baseline'\n"})
        local_clean = baseline_clean.replace("baseline local", "related local repair")
        incoming_clean = baseline_clean.replace("baseline published", "published update")
        self.write(self.checkout, clean_path, local_clean)
        self.write(self.upstream, clean_path, incoming_clean)
        self.write(self.checkout, conflict_path, "VALUE = 'related local implementation'\n")
        incoming_conflict = "VALUE = 'published implementation'\n"
        self.write(self.upstream, conflict_path, incoming_conflict)
        expected_head = self.commit_upstream()
        with redirect_stdout(StringIO()):
            actual_head = update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertEqual(actual_head, expected_head)
        self.assertEqual((self.checkout / clean_path).read_text(), incoming_clean)
        self.assertEqual((self.checkout / conflict_path).read_text(), incoming_conflict)
        directory, receipt = self.retained_repair_receipt()
        self.assertEqual(receipt["state"], "needs_supervisor_integration")
        entries = {entry["path"]: entry for entry in receipt["files"]}
        self.assertEqual({entry["state"] for entry in entries.values()}, {"deferred"})
        proposed = directory / entries[clean_path]["merged_file"]
        self.assertEqual(proposed.read_text(), incoming_clean.replace("baseline local", "related local repair"))
        self.assertEqual(proposed.stat().st_mode & 0o777, 0o600)
        work = self.root / "work"
        work.mkdir()
        candidates = updater.pending_update_repair_candidates(self.state, work)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(set(candidates[0]["files"]), {clean_path, conflict_path})
        self.assertFalse(git(self.checkout, "diff", "--cached", "--name-only"))
        self.assertFalse(git(self.checkout, "ls-files", "--unmerged"))

    def test_syntax_invalid_local_runtime_merge_is_retained_for_integration(self):
        path = "substancenet_master_batch.py"
        baseline = ("def local_rule():\n    return 'baseline local'\n\n\n"
                    "def published_rule():\n    return 'baseline published'\n")
        self.add_runtime_baseline({path: baseline})
        self.write(self.checkout, path, baseline.replace("return 'baseline local'", "return ("))
        incoming = baseline.replace("baseline published", "published update")
        self.write(self.upstream, path, incoming)
        expected_head = self.commit_upstream()
        with redirect_stdout(StringIO()):
            actual_head = update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertEqual(actual_head, expected_head)
        self.assertEqual((self.checkout / path).read_text(), incoming)
        directory, receipt = self.retained_repair_receipt()
        self.assertEqual(receipt["files"][0]["state"], "deferred")
        self.assertIn("syntax", receipt["files"][0]["reason"].lower())
        self.assertIn(b"return (", (directory / receipt["files"][0]["local_file"]).read_bytes())

    def test_owner_conflict_is_not_deferred_and_saved_runtime_edits_are_restored(self):
        path = "substancenet_master_batch.py"
        self.add_runtime_baseline({path: "VALUE = 'baseline'\n"})
        local = "VALUE = 'local runtime repair'\n"
        self.write(self.checkout, path, local)
        self.write(self.upstream, path, "VALUE = 'published runtime update'\n")
        local_owner = "## Current owner instruction\nPreserve this local direction.\n"
        self.write(self.checkout, "OVERRIDES.md", local_owner)
        self.write(self.upstream, "OVERRIDES.md", "## Current owner instruction\nPublished direction.\n")
        self.commit_upstream()
        with redirect_stdout(StringIO()), self.assertRaises(RuntimeError) as caught:
            update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertIn("OVERRIDES.md", str(caught.exception))
        self.assertEqual(git(self.checkout, "rev-parse", "HEAD"), self.initial_head)
        self.assertEqual((self.checkout / "OVERRIDES.md").read_text(), local_owner)
        self.assertEqual((self.checkout / path).read_text(), local)
        directory, receipt = self.retained_repair_receipt()
        self.assertEqual({entry["path"] for entry in receipt["files"]}, {path})
        self.assertFalse(git(self.checkout, "ls-files", "--unmerged"))
        self.assertFalse(git(self.checkout, "diff", "--cached", "--name-only"))
        self.assert_local_source_edits_preserved()

    def test_divergence_stops_before_preserving_reports_or_runtime_edits(self):
        path = "substancenet_master_batch.py"
        self.add_runtime_baseline({path: "VALUE = 'baseline'\n"})
        self.write(self.checkout, "local-commit.txt", "retained local commit\n")
        git(self.checkout, "add", "local-commit.txt")
        git(self.checkout, "commit", "-m", "Local history must not be rewritten")
        local_head = git(self.checkout, "rev-parse", "HEAD")
        self.write(self.checkout, path, "VALUE = 'uncommitted local repair'\n")
        self.write(self.upstream, path, "VALUE = 'published code'\n")
        self.commit_upstream()
        with redirect_stdout(StringIO()), self.assertRaises(RuntimeError):
            update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertEqual(git(self.checkout, "rev-parse", "HEAD"), local_head)
        self.assertFalse(git(self.checkout, "stash", "list"))
        self.assertEqual((self.checkout / path).read_text(), "VALUE = 'uncommitted local repair'\n")
        self.assertFalse((self.state / "parquet-master/update-repairs").exists())
        self.assert_local_source_edits_preserved()

    def test_unmerged_runtime_index_is_preserved_before_any_update_work(self):
        path = "substancenet_master_batch.py"
        self.add_runtime_baseline({path: "VALUE = 'baseline'\n"})
        self.write(self.checkout, path, "VALUE = 'local commit'\n")
        git(self.checkout, "add", "--", path)
        git(self.checkout, "commit", "-m", "Local conflicting runtime commit")
        local_head = git(self.checkout, "rev-parse", "HEAD")
        self.write(self.upstream, path, "VALUE = 'incoming commit'\n")
        git(self.upstream, "add", "--", path)
        git(self.upstream, "commit", "-m", "Incoming conflicting runtime commit")
        git(self.checkout, "fetch", "origin", "main")
        merge = subprocess.run(["git", "-C", str(self.checkout), "merge", "origin/main"],
                               capture_output=True, text=True)
        self.assertNotEqual(merge.returncode, 0)
        unmerged = git(self.checkout, "ls-files", "--unmerged")
        self.assertTrue(unmerged)
        conflict_bytes = (self.checkout / path).read_bytes()
        with self.assertRaisesRegex(RuntimeError, "unresolved merge"):
            update_checkout(self.checkout, self.state, local_authentication, update_only=True)
        self.assertEqual(git(self.checkout, "rev-parse", "HEAD"), local_head)
        self.assertEqual(git(self.checkout, "ls-files", "--unmerged"), unmerged)
        self.assertEqual((self.checkout / path).read_bytes(), conflict_bytes)
        self.assertFalse(git(self.checkout, "stash", "list"))
        self.assertFalse((self.state / "parquet-master/update-repairs").exists())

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
