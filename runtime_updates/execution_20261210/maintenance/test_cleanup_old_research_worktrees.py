"""Offline preservation checks for the four explicitly selected old worktrees."""
from __future__ import annotations

from contextlib import redirect_stdout
import fcntl
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cleanup_old_research_worktrees as cleanup_helper


class OldResearchWorktreeCleanupTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.home = self.root / "home"
        self.repository = self.home / "SubstanceNet"
        self.repository.mkdir(parents=True)
        self.production_root = self.root / "production-data"
        self.production_root.mkdir()
        self.state = self.home / ".substancenet-runtime" / cleanup_helper.STATE_ID
        self.state.mkdir(parents=True)
        self.supervisor_lock = self.state / "supervisor.lock"
        self.supervisor_lock.touch()
        self.target_name = "row_19_a76374f8f7ee"
        self.worktree_root = self.state / "research_worktrees" / cleanup_helper.RESEARCH_RUN
        self.target = self.worktree_root / self.target_name
        self.unrelated = self.worktree_root / "unrelated_fixture"
        self.git(self.repository, "init", "--quiet", "--initial-branch=main")
        self.git(self.repository, "config", "user.name", "Offline Maintenance Test")
        self.git(self.repository, "config", "user.email", "offline@example.invalid")
        self.git(self.repository, "config", "commit.gpgsign", "false")
        self.git(self.repository, "remote", "add", "origin", "https://github.com/LukeJamesMiller/SubstanceNet.git")
        (self.repository / ".gitignore").write_text("ignored/\n*.private\n")
        (self.repository / "README.md").write_text("Committed main checkout\n")
        (self.repository / "tracked.txt").write_text("Original tracked file\n")
        (self.repository / "staged.txt").write_text("Original staged file\n")
        (self.repository / "versions.bin").write_bytes(b"\x00original binary\xff\n")
        (self.repository / "unchanged-copy.bin").write_bytes(bytes(range(256)) * 64)
        (self.repository / "nested").mkdir()
        (self.repository / "nested/deleted.txt").write_text("Deleted only in the old worktree\n")
        self.git(self.repository, "add", "--", ".")
        self.git(self.repository, "commit", "--quiet", "-m", "fixture baseline")
        self.head = self.git(self.repository, "rev-parse", "HEAD")
        self.git(self.repository, "worktree", "add", "--quiet", "--detach", str(self.target), self.head)
        self.git(self.repository, "worktree", "add", "--quiet", "--detach", str(self.unrelated), self.head)
        self.backup = (self.production_root / "recovery" /
                       ("old-research-worktrees-" + cleanup_helper.RESEARCH_RUN) / self.target_name)
        self.recovery_ref = "refs/maintenance/old-research-worktrees/" + cleanup_helper.RESEARCH_RUN + "/" + self.target_name
        self.patches = [
            patch.object(cleanup_helper, "TARGET_HEADS", {self.target_name: self.head}),
            patch.object(cleanup_helper, "running_git_process_names", return_value=[]),
            patch.object(cleanup_helper.shutil, "disk_usage", return_value=SimpleNamespace(free=100_000_000_000)),
        ]
        for mocked in self.patches:
            mocked.start()
            self.addCleanup(mocked.stop)

    def git(self, repository, *arguments, check=True, binary=False):
        result = subprocess.run(["git", "-C", str(repository), *arguments], check=check,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if not check:
            return result
        return result.stdout if binary else result.stdout.decode().strip()

    def cleanup(self):
        with redirect_stdout(io.StringIO()):
            return cleanup_helper.cleanup(self.repository, self.production_root, home=self.home)

    def test_unique_work_and_both_patch_layers_survive_only_named_tree_removal(self):
        working_text = b"Modified tracked working file\n"
        staged_text = b"Saved staged version\n"
        staged_binary = b"\x00unique staged bytes\xfe\n"
        working_binary = b"\x00unique working bytes\xfd\n"
        (self.target / "tracked.txt").write_bytes(working_text)
        (self.target / "staged.txt").write_bytes(staged_text)
        (self.target / "versions.bin").write_bytes(staged_binary)
        self.git(self.target, "add", "--", "staged.txt", "versions.bin")
        (self.target / "versions.bin").write_bytes(working_binary)
        (self.target / "nested/deleted.txt").unlink()
        (self.target / "new notes.txt").write_bytes(b"Unique untracked notes\n")
        (self.target / "ignored").mkdir()
        (self.target / "ignored/receipt.json").write_bytes(b'{"status":"saved privately"}\n')
        (self.target / "attempt.private").write_bytes(b"Unique ignored attempt\n")
        (self.target / "ignored/external.link").symlink_to(self.repository / "README.md")
        (self.repository / "README.md").write_bytes(b"Main checkout owner edit\n")
        (self.repository / "owner.private").write_bytes(b"Main ignored artifact\n")
        (self.unrelated / "unrelated.private").write_bytes(b"Other old worktree evidence\n")
        main_index = (self.repository / ".git/index").read_bytes()
        original_target_index = Path(self.git(self.target, "rev-parse", "--git-path", "index")).read_bytes()

        self.cleanup()

        self.assertFalse(self.target.exists())
        self.assertTrue(self.unrelated.is_dir())
        self.assertEqual((self.unrelated / "unrelated.private").read_bytes(), b"Other old worktree evidence\n")
        self.assertEqual((self.repository / "README.md").read_bytes(), b"Main checkout owner edit\n")
        self.assertEqual((self.repository / "owner.private").read_bytes(), b"Main ignored artifact\n")
        self.assertEqual((self.repository / ".git/index").read_bytes(), main_index)
        self.assertEqual(self.git(self.repository, "rev-parse", "HEAD"), self.head)
        self.assertEqual(self.backup.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.backup / "index").read_bytes(), original_target_index)
        self.assertTrue((self.backup / "complete.json").is_file())
        with tarfile.open(self.backup / "files.tar") as archive:
            members = {member.name: member for member in archive.getmembers()}
            for name, expected in {
                "tracked.txt": working_text,
                "staged.txt": staged_text,
                "versions.bin": working_binary,
                "new notes.txt": b"Unique untracked notes\n",
                "ignored/receipt.json": b'{"status":"saved privately"}\n',
                "attempt.private": b"Unique ignored attempt\n",
            }.items():
                self.assertIn(name, members)
                self.assertEqual(archive.extractfile(members[name]).read(), expected)
            self.assertNotIn("unchanged-copy.bin", members)
            self.assertTrue(members["ignored/external.link"].issym())
            self.assertEqual(members["ignored/external.link"].linkname, str(self.repository / "README.md"))
        self.assertIn(b"GIT binary patch", (self.backup / "staged.patch").read_bytes())
        self.assertIn(b"GIT binary patch", (self.backup / "working.patch").read_bytes())
        restored = self.root / "restored-fixture"
        self.git(self.repository, "worktree", "add", "--quiet", "--detach", str(restored), self.head)
        self.git(restored, "apply", "--index", str(self.backup / "staged.patch"))
        self.git(restored, "apply", str(self.backup / "working.patch"))
        self.assertEqual((restored / "tracked.txt").read_bytes(), working_text)
        self.assertEqual((restored / "staged.txt").read_bytes(), staged_text)
        self.assertEqual((restored / "versions.bin").read_bytes(), working_binary)
        self.assertEqual(self.git(restored, "show", ":versions.bin", binary=True), staged_binary)
        self.assertFalse((restored / "nested/deleted.txt").exists())

    def test_existing_supervisor_lock_stops_cleanup_before_any_target_change(self):
        garbage = self.repository / ".git/objects/pack/tmp_pack_zmmuHr"
        garbage.parent.mkdir(exist_ok=True)
        garbage.write_bytes(b"Reported temporary pack remains while runtime is active")
        with self.supervisor_lock.open("r+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(RuntimeError, "lock|running|active"):
                self.cleanup()
        self.assertTrue(self.target.is_dir())
        self.assertTrue(garbage.is_file())
        self.assertFalse((self.backup / "complete.json").exists())

    def test_unexpected_detached_head_holds_the_target(self):
        (self.repository / "README.md").write_text("Later main commit\n")
        self.git(self.repository, "add", "--", "README.md")
        self.git(self.repository, "commit", "--quiet", "-m", "different expected commit")
        unexpected = self.git(self.repository, "rev-parse", "HEAD")
        with patch.object(cleanup_helper, "TARGET_HEADS", {self.target_name: unexpected}), \
             self.assertRaisesRegex(RuntimeError, "HEAD|head|expected"):
            self.cleanup()
        self.assertTrue(self.target.is_dir())
        self.assertEqual(self.git(self.target, "rev-parse", "HEAD"), self.head)
        self.assertFalse((self.backup / "complete.json").exists())

    def test_assume_unchanged_hidden_edit_holds_the_target(self):
        self.git(self.target, "update-index", "--assume-unchanged", "--", "tracked.txt")
        hidden_contents = b"Unique modified bytes hidden by assume-unchanged\n"
        (self.target / "tracked.txt").write_bytes(hidden_contents)
        with self.assertRaisesRegex(RuntimeError, "hidden|flag|assume|skip"):
            self.cleanup()
        self.assertTrue(self.target.is_dir())
        self.assertEqual((self.target / "tracked.txt").read_bytes(), hidden_contents)
        self.assertFalse((self.backup / "complete.json").exists())

    def test_private_ref_retains_a_detached_commit_after_its_worktree_is_removed(self):
        (self.target / "unique-committed.txt").write_text("Committed only on the detached worktree\n")
        self.git(self.target, "add", "--", "unique-committed.txt")
        self.git(self.target, "commit", "--quiet", "-m", "unique detached commit")
        detached_head = self.git(self.target, "rev-parse", "HEAD")
        with patch.object(cleanup_helper, "TARGET_HEADS", {self.target_name: detached_head}):
            self.cleanup()
        self.assertFalse(self.target.exists())
        self.assertEqual(self.git(self.repository, "rev-parse", self.recovery_ref), detached_head)
        self.assertEqual(self.git(self.repository, "show", self.recovery_ref + ":unique-committed.txt"),
                         "Committed only on the detached worktree")
        self.assertNotEqual(self.git(self.repository, "rev-parse", "HEAD"), detached_head)
        metadata = json.loads((self.backup / "metadata.json").read_text())
        self.assertIn(detached_head, json.dumps(metadata))

    def test_only_exact_reported_garbage_file_is_removed(self):
        self.git(self.repository, "repack", "-ad")
        pack_directory = self.repository / ".git/objects/pack"
        packs = {path.name: path.read_bytes() for path in pack_directory.iterdir() if path.suffix in (".pack", ".idx")}
        self.assertTrue(any(name.endswith(".pack") for name in packs))
        garbage = pack_directory / "tmp_pack_zmmuHr"
        other = pack_directory / "tmp_pack_preserve"
        garbage.write_bytes(b"Exact abandoned temporary pack fixture")
        other.write_bytes(b"Unrelated temporary file must remain")
        observed = self.git(self.repository, "count-objects", "-v", check=False)
        self.assertIn(b"tmp_pack_zmmuHr", observed.stderr)
        main_index = (self.repository / ".git/index").read_bytes()

        self.cleanup()

        self.assertFalse(garbage.exists())
        self.assertEqual(other.read_bytes(), b"Unrelated temporary file must remain")
        self.assertEqual((self.repository / ".git/index").read_bytes(), main_index)
        self.assertEqual({name: (pack_directory / name).read_bytes() for name in packs}, packs)

    def test_rerun_preserves_completed_backup_and_other_worktree(self):
        (self.target / "attempt.private").write_bytes(b"Preserved evidence\n")
        self.cleanup()
        before = {path.name: path.read_bytes() for path in self.backup.iterdir() if path.is_file()}
        recovered_head = self.git(self.repository, "rev-parse", self.recovery_ref)

        self.cleanup()

        self.assertFalse(self.target.exists())
        self.assertTrue(self.unrelated.is_dir())
        self.assertEqual({path.name: path.read_bytes() for path in self.backup.iterdir() if path.is_file()}, before)
        self.assertEqual(self.git(self.repository, "rev-parse", self.recovery_ref), recovered_head)

    def test_active_git_process_stops_cleanup(self):
        with patch.object(cleanup_helper, "running_git_process_names", return_value=["git"]), \
             self.assertRaisesRegex(RuntimeError, "Git|git"):
            self.cleanup()
        self.assertTrue(self.target.is_dir())
        self.assertFalse((self.backup / "complete.json").exists())

    def test_backup_space_reserve_holds_worktree_without_removal(self):
        with patch.object(cleanup_helper.shutil, "disk_usage", return_value=SimpleNamespace(free=4_000_000_000)), \
             self.assertRaisesRegex(RuntimeError, "space|reserve|capacity"):
            self.cleanup()
        self.assertTrue(self.target.is_dir())
        self.assertFalse((self.backup / "complete.json").exists())


if __name__ == "__main__":
    unittest.main()
