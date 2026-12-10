"""Local Git fixtures only; no network or model requests."""
import importlib
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
publication = importlib.import_module("substancenet_execution_publication")


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo, self.remote = self.root / "repo", self.root / "remote.git"
        self.repo.mkdir()
        subprocess.run(["git", "init", "--bare", "--quiet", str(self.remote)], check=True)
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("config", "user.name", "Offline Test")
        self.git("config", "user.email", "offline@example.invalid")
        self.git("remote", "add", "origin", str(self.remote))
        (self.repo / "README.md").write_text("Original README\n")
        self.git("add", "README.md")
        self.git("commit", "--quiet", "-m", "initial")
        self.git("push", "--quiet", "-u", "origin", "main")
        self.events = []
        self.publisher = publication.GitPublication(
            self.repo, self.root / "state", lambda event, **details: self.events.append((event, details)),
            deadline=time.monotonic()+30, stop_event=threading.Event(),
            publish_every=1,
        )
        self.controls = mock.patch.object(self.publisher, "refresh_controls")
        self.controls.start()
        self.addCleanup(self.controls.stop)

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.strip()

    def test_scoped_checkpoint_does_not_commit_unrelated_changes(self):
        (self.repo / "README.md").write_text("Unrelated owner edit\n")
        (self.repo / "result.json").write_text('{"result": 1}\n')
        outcome = self.publisher.checkpoint(["result.json"], "record a successful task")
        self.assertEqual(outcome["state"], "published")
        self.assertEqual(self.git("show", "origin/main:README.md"), "Original README")
        self.assertEqual(self.git("show", "origin/main:result.json"), '{"result": 1}')
        self.assertIn(" M README.md", self.git("status", "--porcelain").rjust(len(" M README.md")))
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_existing_index_is_preserved(self):
        (self.repo / "owner.txt").write_text("owner staged work\n")
        (self.repo / "result.json").write_text("{}\n")
        self.git("add", "owner.txt")
        with self.assertRaisesRegex(RuntimeError, "already contains staged work"):
            self.publisher.checkpoint(["result.json"], "result")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "owner.txt")

    def test_timeout_after_remote_acceptance_does_not_repeat_push(self):
        (self.repo / "result.json").write_text("{}\n")
        self.publisher.commit_paths(["result.json"], "result")
        real_git = self.publisher.git
        pushes = []

        def accepted_then_timeout(*args, **kwargs):
            if args[0] == "push":
                pushes.append(args)
                real_git(*args, **kwargs)
                raise TimeoutError("response lost after remote acceptance")
            return real_git(*args, **kwargs)

        with mock.patch.object(self.publisher, "git", side_effect=accepted_then_timeout):
            outcome = self.publisher.push()
        self.assertEqual(outcome["state"], "published")
        self.assertEqual(len(pushes), 1)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "origin/main"))

    def test_failed_push_preserves_commits_and_next_checkpoint(self):
        real_git = self.publisher.git

        def unavailable(*args, **kwargs):
            if args[0] == "push":
                raise RuntimeError("simulated remote unavailable")
            return real_git(*args, **kwargs)

        with mock.patch.object(self.publisher, "git", side_effect=unavailable):
            for number in (1, 2):
                path = f"result-{number}.json"
                (self.repo / path).write_text("{}\n")
                result = self.publisher.checkpoint([path], f"result {number}")
                self.assertEqual(result["state"], "pending" if number == 1 else "queued")
                self.assertEqual(self.git("show", "HEAD:" + path), "{}")
                self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.assertEqual(self.publisher.push()["state"], "published")

    def test_failed_commit_unstages_only_its_paths(self):
        (self.repo / "result.json").write_text("{}\n")
        (self.repo / "README.md").write_text("Unrelated owner edit\n")
        real_git = self.publisher.git

        def fail_commit(*args, **kwargs):
            if args[0] == "commit":
                raise RuntimeError("simulated commit failure")
            return real_git(*args, **kwargs)

        with mock.patch.object(self.publisher, "git", side_effect=fail_commit):
            with self.assertRaisesRegex(RuntimeError, "commit failure"):
                self.publisher.checkpoint(["result.json"], "result")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.assertEqual((self.repo / "result.json").read_text(), "{}\n")
        self.assertEqual((self.repo / "README.md").read_text(), "Unrelated owner edit\n")

    def test_paths_cannot_select_entire_repo_owner_controls_or_globs(self):
        for path in (".", "./", "*", "collectors/*.py", ":(glob)**", "OVERRIDES.md", "protocols", "../outside", ".env"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    self.publisher.validate_paths([path])

    def test_stopped_or_expired_run_does_not_start_git(self):
        self.publisher.deadline = time.monotonic()-1
        with mock.patch.object(publication.subprocess, "Popen") as process:
            with self.assertRaises(TimeoutError):
                self.publisher.git("status")
            process.assert_not_called()
        self.publisher.deadline = time.monotonic()+30
        self.publisher.stop_event.set()
        with mock.patch.object(publication.subprocess, "Popen") as process:
            with self.assertRaises(TimeoutError):
                self.publisher.git("status")
            process.assert_not_called()

    def test_local_only_preserves_commit_without_push(self):
        self.publisher.enabled = False
        (self.repo / "result.json").write_text("{}\n")
        result = self.publisher.checkpoint(["result.json"], "result")
        self.assertEqual(result["state"], "local_only")
        self.assertNotEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "origin/main"))

    def test_checkpoints_batch_into_one_push(self):
        self.publisher.publish_every = 3
        original = self.git("rev-parse", "origin/main")
        for number in (1, 2, 3):
            name = f"result-{number}.json"
            (self.repo / name).write_text("{}\n")
            result = self.publisher.checkpoint([name], f"result {number}")
            if number < 3:
                self.assertEqual(result["state"], "queued")
                self.assertEqual(self.git("rev-parse", "origin/main"), original)
        self.assertEqual(result["state"], "published")
        self.assertEqual(self.publisher.published_commits, 1)
        self.assertEqual(self.publisher.queued_commits, 0)

    def test_forced_final_checkpoint_flushes_pending_commits(self):
        self.publisher.publish_every = 10
        (self.repo / "result.json").write_text("{}\n")
        self.assertEqual(self.publisher.checkpoint(["result.json"], "result")["state"], "queued")
        (self.repo / "STATUS.md").write_text("done\n")
        self.assertEqual(self.publisher.checkpoint(["STATUS.md"], "final report", force=True)["state"], "published")
        self.assertEqual(self.git("show", "origin/main:result.json"), "{}")

    def test_failed_push_does_not_retry_for_every_following_checkpoint(self):
        real_git = self.publisher.git
        pushes = []

        def unavailable(*args, **kwargs):
            if args[0] == "push":
                pushes.append(args)
                raise RuntimeError("simulated outage")
            return real_git(*args, **kwargs)

        with mock.patch.object(self.publisher, "git", side_effect=unavailable):
            for number in range(5):
                name = f"result-{number}.json"
                (self.repo / name).write_text("{}\n")
                self.publisher.checkpoint([name], f"result {number}")
        self.assertEqual(len(pushes), 1)
        self.assertIn("simulated outage", self.publisher.pending_path.read_text())


if __name__ == "__main__":
    unittest.main()
