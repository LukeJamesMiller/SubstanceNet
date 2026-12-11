from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

UPDATE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(UPDATE / "adapters"))
import release_api
import source_pipeline as pipeline


class ParallelReleasePublicationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.workspaces = [self.root / name for name in ("release-a", "release-b")]
        for workspace in self.workspaces:
            workspace.mkdir()
        self.api_path = "/repos/owner/project"
        self.revision = "a" * 40
        self.catalog = self.root / ".release-draft-catalog.json"

    def release(self, identifier, tag):
        return dict(id=identifier, tag_name=tag, target_commitish=self.revision, draft=True)

    def test_distinct_releases_reach_upload_together(self):
        upload_barrier = threading.Barrier(2)
        payload = b"saved source response"
        checksum = hashlib.sha256(payload).hexdigest()
        records = {"original.zip": dict(file_name="original.zip", file_bytes=len(payload), sha256=checksum)}
        for workspace in self.workspaces:
            (workspace / "original.zip").write_bytes(payload)

        def make_service(transfer, workspace):
            identifier = self.workspaces.index(workspace) + 1
            release = self.release(identifier, workspace.name)
            assets = {}

            def request(method, route, expected, body=None):
                if method == "GET" and route == self.api_path + "/releases/tags/" + workspace.name:
                    return {"status": 404}
                if method == "GET" and route == self.api_path + "/git/ref/heads/main":
                    return {"object": {"type": "commit", "sha": self.revision}}
                if method == "POST" and route == self.api_path + "/releases":
                    self.assertEqual(body["tag_name"], workspace.name)
                    return release
                if method == "GET" and route == self.api_path + "/releases/" + str(identifier):
                    return dict(release)
                raise AssertionError((method, route))

            def upload(current, path):
                upload_barrier.wait(timeout=5)
                asset = dict(id=100 + identifier, name=path.name, size=len(payload),
                    digest="sha256:" + checksum, state="uploaded",
                    browser_download_url="https://github.com/owner/project/releases/download/"
                                         + workspace.name + "/" + path.name)
                assets[path.name] = asset
                return asset

            def publish(current):
                release.update(draft=False, published_at="2026-12-11T00:00:00Z")

            return SimpleNamespace(request=request, pages=lambda route: iter([]),
                verify_tag=lambda *args, **kwargs: None, list_assets=lambda current: dict(assets),
                upload=upload, publish=publish)

        def check_remote(asset, record):
            self.assertEqual(asset["size"], record["file_bytes"])
            self.assertEqual(asset["digest"], "sha256:" + record["sha256"])
            self.assertEqual(asset["state"], "uploaded")

        transfer = SimpleNamespace(API_PATH=self.api_path, check_remote=check_remote)

        def publish(workspace):
            args = SimpleNamespace(repo=self.root / "repository", workspace=workspace)
            return pipeline.publish_originals(args, records, {"original.zip": workspace / "original.zip"},
                                              workspace.name, "Saved source responses")

        with patch.object(pipeline, "repository_modules"), patch.object(pipeline, "release_credential"), \
             patch.object(pipeline.importlib, "import_module", return_value=SimpleNamespace(transfer=transfer)), \
             patch.object(release_api, "make_release_service", side_effect=make_service), \
             patch.object(pipeline, "digest", side_effect=AssertionError("saved payload must not be rehashed")), \
             ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(publish, workspace) for workspace in self.workspaces]
            results = [future.result(timeout=10) for future in futures]
        self.assertEqual({result["tag"] for result in results}, {workspace.name for workspace in self.workspaces})
        self.assertTrue(all(result["draft"] is False for result in results))
        for workspace in self.workspaces:
            receipt = json.loads((workspace / (workspace.name + "-release.json")).read_text())
            self.assertEqual(receipt["tag"], workspace.name)
            self.assertFalse(receipt["draft"])
        self.assertEqual(json.loads(self.catalog.read_text())["drafts"], {})

    def assert_waits_for_existing_lock(self, first_tag, second_tag):
        lock_attempted, lock_acquired = threading.Event(), threading.Event()
        original_flock = pipeline.fcntl.flock
        blocked_operation = pipeline.fcntl.LOCK_SH if first_tag is None else pipeline.fcntl.LOCK_EX

        def observe_flock(descriptor, operation):
            if threading.current_thread().name.startswith("waiting-release") and operation == blocked_operation:
                lock_attempted.set()
            return original_flock(descriptor, operation)

        def acquire():
            with pipeline.release_lock(self.workspaces[1], second_tag):
                lock_acquired.set()

        with patch.object(pipeline.fcntl, "flock", side_effect=observe_flock), \
             ThreadPoolExecutor(max_workers=1, thread_name_prefix="waiting-release") as executor:
            with pipeline.release_lock(self.workspaces[0], first_tag):
                future = executor.submit(acquire)
                self.assertTrue(lock_attempted.wait(timeout=5))
                self.assertFalse(lock_acquired.wait(timeout=0.1))
            future.result(timeout=5)
        self.assertTrue(lock_acquired.is_set())

    def test_same_tag_is_serialized_across_workspaces(self):
        self.assert_waits_for_existing_lock("same-release", "same-release")

    def test_legacy_exclusive_upload_lock_still_blocks_scoped_publishers(self):
        self.assert_waits_for_existing_lock(None, "new-release")

    def test_concurrent_catalog_updates_preserve_both_releases(self):
        pipeline.save(self.catalog, dict(api_path=self.api_path, checked_epoch=time.time(), drafts={}))
        update_barrier = threading.Barrier(2)
        releases = [self.release(index, workspace.name) for index, workspace in enumerate(self.workspaces, 1)]

        def remember(workspace, release):
            update_barrier.wait(timeout=5)
            pipeline.remember_release(workspace, self.api_path, release)

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(remember, workspace, release)
                       for workspace, release in zip(self.workspaces, releases)]
            for future in futures:
                future.result(timeout=5)
        self.assertEqual(json.loads(self.catalog.read_text())["drafts"],
                         {release["tag_name"]: release for release in releases})
        pipeline.remember_release(self.workspaces[0], self.api_path, dict(releases[0], draft=False))
        self.assertEqual(json.loads(self.catalog.read_text())["drafts"], {releases[1]["tag_name"]: releases[1]})
        self.assertFalse(self.catalog.with_name(self.catalog.name + ".tmp").exists())

    def test_catalog_refresh_does_not_hold_lock_or_overwrite_concurrent_update(self):
        pipeline.save(self.catalog, dict(api_path=self.api_path, checked_epoch=0, drafts={}))
        refresh_started, finish_refresh = threading.Event(), threading.Event()

        def pages(route):
            refresh_started.set()
            if not finish_refresh.wait(timeout=5):
                raise AssertionError("catalog update was blocked by the remote listing")
            return iter([])

        service = SimpleNamespace(request=lambda *args: {"status": 404}, pages=pages)
        release = self.release(2, "release-b")
        with ThreadPoolExecutor(max_workers=2) as executor:
            refresh = executor.submit(pipeline.find_release_for_upload, service, self.api_path,
                                      self.workspaces[0], "release-a", refresh=True)
            try:
                self.assertTrue(refresh_started.wait(timeout=5))
                update = executor.submit(pipeline.remember_release, self.workspaces[1], self.api_path, release)
                update.result(timeout=5)
            finally:
                finish_refresh.set()
            self.assertIsNone(refresh.result(timeout=5))
        self.assertEqual(json.loads(self.catalog.read_text())["drafts"], {release["tag_name"]: release})


if __name__ == "__main__":
    unittest.main()
