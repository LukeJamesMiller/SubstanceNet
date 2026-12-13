import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from contextlib import contextmanager

from substancenet_storage_cleanup import StorageCleanup, PreservationError, stable_identity, identity


def sha(data):
    return hashlib.sha256(data).hexdigest()


class FakeRemote:
    def __init__(self):
        self.assets = {}
        self.bodies = {}
        self.calls = []
        self.published = True

    def add(self, identifier, body, *, digest=True):
        self.assets[identifier] = {"id": identifier, "state": "uploaded", "size": len(body),
                                  "digest": "sha256:" + sha(body) if digest else None,
                                  "browser_download_url": f"https://github.com/LukeJamesMiller/SubstanceNet/releases/download/testing/{identifier}"}
        self.bodies[identifier] = body

    def github_get(self, route):
        self.calls.append(route)
        if "/releases/assets/" in route:
            return dict(self.assets[int(route.rsplit("/", 1)[1])])
        if "/assets?" in route:
            return list(self.assets.values())
        return {"id": 7, "draft": not self.published, "published_at": "2026-12-13T00:00:00Z" if self.published else None,
                "tag_name": "testing", "assets": list(self.assets.values())}

    @contextmanager
    def stream(self, url):
        yield io.BytesIO(self.bodies[int(url.rsplit("/", 1)[1])])


class LocalGitGate(StorageCleanup):
    """Use real temporary Git objects with a local remote in offline tests only."""
    def _published_commit(self, commit):
        if self._git("merge-base", "--is-ancestor", commit, "refs/remotes/origin/main", check=False).returncode:
            raise PreservationError("Commit not published to temporary remote")
        self.git_verified.add(commit)


class StorageGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        self.data = self.base / "data"
        self.data.mkdir()
        self.session = self.base / "session"
        self.config = self.base / "config.json"
        self.config.write_text(json.dumps({"repository": str(self.repo), "roots": [str(self.repo), str(self.data)],
                                           "session_directory": str(self.session), "protected_paths": [str(self.repo / ".git")]}))
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        (self.repo / "README.md").write_text("fixture\n")
        self.git("add", "README.md")
        self.git("commit", "-m", "initial")
        self.git("update-ref", "refs/remotes/origin/main", self.git("rev-parse", "HEAD"))
        self.remote = FakeRemote()
        self.gate = LocalGitGate(self.config, remote_client=self.remote)

    def tearDown(self):
        self.gate.close()
        self.temp.cleanup()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.DEVNULL).decode().strip()

    def payload(self, name="data.csv", body=b"a,b\n1,2\n", *, tracked=False):
        path = (self.repo if tracked else self.data) / name
        path.write_bytes(body)
        if tracked:
            self.git("add", name)
            self.git("commit", "-m", "data")
            self.git("update-ref", "refs/remotes/origin/main", self.git("rev-parse", "HEAD"))
        self.gate.inventory()
        return path

    def prepare(self, path, identifier=1):
        self.remote.add(identifier, path.read_bytes())
        return self.gate.prepare(path, {"kind": "github_release", "asset_id": identifier, "release_id": 7})

    def publish(self):
        result = self.gate.export_report(self.repo / "storage" / "cleanup" / "test")
        self.git("add", "--", *result["publication_paths"])
        self.git("commit", "-m", "preservation receipts")
        commit = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", commit)
        self.gate.confirm_publication(commit)
        return commit

    def test_unpublished_receipt_cannot_delete(self):
        path = self.payload()
        self.prepare(path)
        result = self.gate.retire()
        self.assertEqual(result["deleted_files_this_batch"], 0)
        self.assertTrue(path.exists())

    def test_verified_published_release_deletes_and_records(self):
        path = self.payload()
        self.prepare(path)
        self.publish()
        result = self.gate.retire()
        self.assertEqual(result["deleted_files_this_batch"], 1)
        self.assertFalse(path.exists())
        self.assertEqual(result["summary"]["counts"]["deleted_bytes"], 8)
        self.assertGreaterEqual(len(self.remote.calls), 4)  # fresh API read at retirement

    def test_remote_hash_mismatch_preserves_local(self):
        path = self.payload()
        self.remote.add(1, b"wrong!!!")
        with self.assertRaises(PreservationError):
            self.gate.prepare(path, {"kind": "github_release", "asset_id": 1, "release_id": 7})
        self.assertTrue(path.exists())

    def test_changed_local_after_published_proof_is_held(self):
        path = self.payload()
        self.prepare(path)
        self.publish()
        path.write_bytes(b"different content")
        result = self.gate.retire()
        self.assertEqual(result["held_files_this_batch"], 1)
        self.assertTrue(path.exists())

    def test_remote_changed_after_prepare_is_held(self):
        path = self.payload()
        self.prepare(path)
        self.publish()
        self.remote.assets[1]["digest"] = "sha256:" + "0" * 64
        result = self.gate.retire()
        self.assertEqual(result["held_files_this_batch"], 1)
        self.assertTrue(path.exists())

    def test_missing_remote_digest_uses_stream_verification(self):
        path = self.payload()
        self.remote.add(1, path.read_bytes(), digest=False)
        self.gate.prepare(path, {"kind": "github_release", "asset_id": 1, "release_id": 7})
        self.publish()
        self.assertEqual(self.gate.retire()["deleted_files_this_batch"], 1)

    def test_partial_or_reordered_split_cannot_delete(self):
        path = self.payload(body=b"abcdef")
        self.remote.add(1, b"abc")
        self.remote.add(2, b"def")
        parts = [{"asset_id": i, "release_id": 7, "size_bytes": 3, "sha256": sha(v)} for i, v in [(1, b"abc"), (2, b"def")]]
        with self.assertRaises(PreservationError):
            self.gate.prepare(path, {"kind": "github_split", "parts": parts[:1]})
        with self.assertRaises(PreservationError):
            self.gate.prepare(path, {"kind": "github_split", "parts": list(reversed(parts))})
        self.gate.prepare(path, {"kind": "github_split", "parts": parts})
        self.publish()
        self.assertEqual(self.gate.retire()["deleted_files_this_batch"], 1)

    def test_dirty_tracked_file_is_never_retired(self):
        path = self.payload(tracked=True)
        path.write_bytes(b"new edits\n")
        self.gate.inventory()
        with self.assertRaises(PreservationError):
            self.prepare(path)
        self.assertTrue(path.exists())

    def test_unchanged_git_file_keeps_index_and_clean_worktree(self):
        path = self.payload(tracked=True)
        commit = self.git("rev-parse", "HEAD")
        self.gate.prepare(path, {"kind": "git", "commit": commit, "path": path.name})
        self.publish()
        self.assertEqual(self.gate.retire()["deleted_files_this_batch"], 1)
        self.assertFalse(path.exists())
        self.assertTrue(self.git("ls-files", "-v", "--", path.name).startswith("S "))
        self.assertEqual(self.git("status", "--porcelain", "--", path.name), "")

    def test_symlink_escape_is_not_inventory_or_deletion(self):
        outside = self.base / "outside.csv"
        outside.write_bytes(b"outside")
        link = self.data / "link.csv"
        link.symlink_to(outside)
        self.gate.inventory()
        with self.assertRaises(PreservationError):
            self.gate.prepare(link, {"kind": "github_release", "asset_id": 1, "release_id": 7})
        self.assertEqual(outside.read_bytes(), b"outside")

    def test_bundle_membership_required_and_verified(self):
        path = self.payload()
        bundle = self.session / "bundle.tar"
        with tarfile.open(bundle, "w") as stream:
            stream.add(path, arcname="data.csv")
        self.remote.add(1, bundle.read_bytes())
        with self.assertRaises(PreservationError):
            self.gate.prepare_archive(bundle, {"kind": "github_release", "asset_id": 1, "release_id": 7}, [{"path": str(path), "member": "absent.csv"}])
        self.gate.prepare_archive(bundle, {"kind": "github_release", "asset_id": 1, "release_id": 7}, [{"path": str(path), "member": "data.csv"}])
        self.publish()
        self.assertEqual(self.gate.retire()["deleted_files_this_batch"], 1)

    def test_final_reconciliation_detects_new_file(self):
        self.gate.inventory()
        self.gate.retain_required([self.repo / "README.md"], "Agent instructions")
        self.assertTrue(self.gate.verify_completion()["complete"])
        (self.data / "new.csv").write_text("new data")
        with self.assertRaises(PreservationError):
            self.gate.verify_completion()

    def test_hash_reuse_requires_full_stat_identity(self):
        path = self.payload()
        first, first_identity = self.gate._hash(path)
        first_mtime = path.stat().st_mtime_ns
        path.write_bytes(b"a,b\n3,4\n")
        os.utime(path, ns=(path.stat().st_atime_ns, first_mtime))
        with self.assertRaises(PreservationError):
            self.gate._hash(path)
        self.gate.inventory()
        second, second_identity = self.gate._hash(path)
        self.assertNotEqual(first, second)
        self.assertNotEqual(first_identity["ctime_ns"], second_identity["ctime_ns"])

    def test_parent_traversal_rejected(self):
        outside = self.base / "outside.csv"
        outside.write_bytes(b"outside")
        with self.assertRaises(PreservationError):
            self.gate._safe_path(self.data / ".." / "outside.csv")

    def test_operational_retention_requires_offsite_preservation(self):
        path = self.repo / "unique.py"
        path.write_text("print('unique')\n")
        self.gate.inventory()
        with self.assertRaises(PreservationError):
            self.gate.retain_required([path], "Keep the runtime worker")
        self.assertFalse(self.gate.summarize()["complete"])

    def test_interrupted_unlink_is_reconciled_from_published_receipt(self):
        path = self.payload()
        self.prepare(path)
        self.publish()
        self.gate.db.execute("UPDATE files SET status='unlinking' WHERE path=?", (str(path),))
        self.gate.db.commit()
        path.unlink()
        result = self.gate.inventory()
        self.assertEqual(result["counts"]["deleted_files"], 1)
        self.assertEqual(result["counts"]["blocked_files"], 0)

    def test_hardlink_aliases_retire_without_per_file_rehash_cycles(self):
        first = self.payload(name="first.csv")
        second = self.data / "second.csv"
        os.link(first, second)
        self.gate.inventory()
        self.remote.add(1, first.read_bytes())
        proof = {"kind": "github_release", "asset_id": 1, "release_id": 7}
        self.gate.prepare(first, proof)
        self.gate.prepare(second, proof)
        self.publish()
        result = self.gate.retire()
        self.assertEqual(result["deleted_files_this_batch"], 2)
        self.assertEqual(result["held_files_this_batch"], 0)
        self.assertEqual(result["summary"]["reclaimed_allocated_bytes"], 4096)

    def test_private_file_cannot_be_public_archive_member(self):
        path = self.payload(name="credentials.json", body=b"private")
        with self.assertRaises(PreservationError):
            self.prepare(path)


if __name__ == "__main__":
    unittest.main()
