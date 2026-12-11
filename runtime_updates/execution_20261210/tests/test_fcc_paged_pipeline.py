"""Offline FCC page packaging, source identity, and scoped preparation checks."""
from contextlib import redirect_stdout
from concurrent.futures import ThreadPoolExecutor
import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "adapters"))
import fcc_paged_pipeline as pipeline
import substancenet_execution_publication as publication
import substancenet_recipes as recipes


FIELDS = "logrecno provider_id frn providername dbaname holdingcompanyname hoconum hocofinal stateabbr blockcode techcode consumer maxaddown maxadup business maxcirdown maxcirup".split()


class FccPageFixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.repo, self.runtime = self.root / "repo", self.root / "runtime"
        self.repo.mkdir()
        self.runtime.mkdir()
        self.work_root = self.root / "volume/execution/repository"
        self.workspace = self.work_root / "source-workflows/first-2025-12/fcc-aaaa-1111"
        self.workspace.mkdir(parents=True)
        self.release = dict(id="aaaa-1111", title="Fixed Broadband Deployment Data: June 2017 Status V1",
            observation_date="2017-06-30", column_ids=FIELDS, column_labels=FIELDS,
            cached_rows=999, bulk_csv="https://opendata.fcc.gov/api/v3/views/aaaa-1111/export.csv?accessType=DOWNLOAD")
        self.inventory_path = self.repo / "collection_records/fcc-form477/2017-06/inventory.json"
        pipeline.common.save(self.inventory_path, dict(releases=[self.release], terms=[]))
        self.snapshot = pipeline.SNAPSHOT
        self.row = self.repo / "snapshots" / self.snapshot / "row_50"
        pipeline.common.save(self.row / "manifest.json", dict(files={}, external_originals={}))
        pipeline.common.save(self.row.parent / "manifest.json", dict(snapshot=self.snapshot, files={}))
        self.args = SimpleNamespace(repo=self.repo, runtime=self.runtime, work_root=self.work_root,
            workspace=self.workspace, snapshot=self.snapshot, item=self.release["id"])
        space = patch.object(pipeline.shutil, "disk_usage", return_value=SimpleNamespace(free=20_000_000_000))
        space.start()
        self.addCleanup(space.stop)

    def pages(self, large=False):
        directory = self.workspace / "api-pages-v1"
        directory.mkdir()
        rows = [{":id": "opaque-a", "blockcode": "010010000001001", "frn": "0000000001", "stateabbr": "AL",
                 "consumer": "0", "maxaddown": "1,000", "maxadup": "", "business": None},
                {":id": "opaque-b", "blockcode": "020130000001001", "frn": "0000000002", "stateabbr": "AK",
                 "maxaddown": "0.0", "maxadup": "N/A"}]
        if large:
            for row in rows:
                row["providername"] = "".join(hashlib.sha256(str(number).encode()).hexdigest() for number in range(180))
        pages, payloads = [], {}
        cursor = None
        for number, row in enumerate(rows, 1):
            name = f"pages/page-{number:06d}.json.gz"
            body = (json.dumps([row], separators=(",", ":")) + "\n").encode()
            payload = gzip.compress(body, mtime=0)
            path = directory / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(payload)
            request = pipeline.source_address(self.release["id"]) + "?" + urlencode({
                "$select": ":id," + ",".join(FIELDS), "$order": ":id ASC", "$limit": "50000"})
            pages.append(dict(file=name, bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest(), rows=1,
                start_cursor=cursor, end_cursor=row[":id"], source_address=request,
                decoded_sha256=hashlib.sha256(body).hexdigest()))
            payloads[name] = payload
            cursor = row[":id"]
        manifest = dict(status="complete", dataset_id=self.release["id"],
            source_address=pipeline.source_address(self.release["id"]), fields=FIELDS,
            columns=[dict(fieldName=field, dataTypeName="text") for field in FIELDS],
            expected_rows=2, rows=2, pages=pages, started_utc="2026-12-10T00:00:00+00:00",
            ended_utc="2026-12-10T00:01:00+00:00", metadata_identity=dict(dataset_id=self.release["id"], rowsUpdatedAt=123))
        return directory, manifest, payloads

    def publish(self, args, records, originals, tag, description):
        self.published_tag, self.published_description = tag, description
        return dict(assets={name: dict(id=index + 1, name=name, size=record["file_bytes"],
            digest="sha256:" + record["sha256"], state="uploaded",
            browser_download_url=f"https://github.com/example/substancenet/releases/download/{tag}/{name}")
            for index, (name, record) in enumerate(records.items())})

    def integrate(self):
        with redirect_stdout(io.StringIO()):
            pipeline.common.integrate(SimpleNamespace(repo=self.repo, snapshot=self.snapshot,
                workspace=self.workspace / "integration", candidate=self.workspace / "package"))


class FccPagePackagingChecks(FccPageFixture):
    def test_packages_unchanged_page_bytes_with_api_provenance_and_current_count(self):
        directory, manifest, payloads = self.pages()
        with patch.object(pipeline.common, "publish_originals", side_effect=self.publish):
            pipeline.package_pages(self.args, self.release, self.inventory_path, directory, manifest)
        package = pipeline.common.read(self.workspace / "package/package.json")
        descriptor = pipeline.common.read(Path(package["files"]["api-pages/aaaa-1111.json"]["path"]))
        self.assertEqual(descriptor["fields"], FIELDS)
        self.assertEqual(descriptor["rows"], 2)
        self.assertNotEqual(descriptor["rows"], self.release["cached_rows"])
        self.assertEqual(descriptor["source_address"], pipeline.source_address(self.release["id"]))
        self.assertEqual(descriptor["canonical_bulk_source_address"], self.release["bulk_csv"])
        self.assertIn("not a native whole CSV export", descriptor["representation"])
        self.assertEqual(self.published_tag, "first-2025-12-fcc-aaaa-1111-api-pages")
        self.assertIn("API response pages", self.published_description)
        unpacked = {}
        for bundle in descriptor["bundles"]:
            path = self.workspace / "api-page-bundles-v1" / bundle["file_name"]
            with tarfile.open(path) as archive:
                unpacked.update({member.name: archive.extractfile(member).read() for member in archive.getmembers()})
        self.assertEqual(unpacked, payloads)
        self.assertIn(b'"frn":"0000000001"', gzip.decompress(unpacked[manifest["pages"][0]["file"]]))
        self.assertIn(b'"business":null', gzip.decompress(unpacked[manifest["pages"][0]["file"]]))
        self.assertNotIn(b'"business"', gzip.decompress(unpacked[manifest["pages"][1]["file"]]))
        self.assertTrue(all(entry["source_address"] != self.release["bulk_csv"] for entry in package["external_originals"].values()))

    def test_bundle_limit_and_receipts_reuse_payloads_without_a_second_tar_pass(self):
        directory, manifest, _ = self.pages(large=True)
        limit = pipeline.tar_bytes([manifest["pages"][0]])
        records, files, membership = pipeline.bundle_pages(self.args, self.release, directory, manifest, limit=limit)
        self.assertEqual(len(records), 2)
        self.assertTrue(all(path.stat().st_size <= limit for path in files.values()))
        identities = {name: pipeline.common.stat_identity(path) for name, path in files.items()}
        with patch.object(pipeline.tarfile, "open", side_effect=AssertionError("completed bundle was rebuilt")), \
             patch.object(pipeline.common, "digest", side_effect=AssertionError("completed payload was rehashed")):
            repeated = pipeline.bundle_pages(self.args, self.release, directory, manifest, limit=limit)
        self.assertEqual(repeated, (records, files, membership))
        self.assertEqual(identities, {name: pipeline.common.stat_identity(path) for name, path in files.items()})

    def test_source_identity_schema_count_and_page_address_are_required(self):
        _, original, _ = self.pages()
        variants = [dict(dataset_id="bbbb-2222"), dict(source_address=self.release["bulk_csv"]),
                    dict(fields=FIELDS[:-1]), dict(expected_rows=3), dict(status="collecting"),
                    dict(metadata_identity=dict(dataset_id="bbbb-2222")), dict(observation_date="2019-06-30")]
        for change in variants:
            with self.subTest(change=change), self.assertRaises(ValueError):
                pipeline.validate_completed_pages(self.release, dict(original, **change))
        changed = copy.deepcopy(original)
        changed["pages"][0]["source_address"] = "https://opendata.fcc.gov/resource/bbbb-2222.json"
        with self.assertRaisesRegex(ValueError, "source"):
            pipeline.validate_completed_pages(self.release, changed)

    def test_bundle_recovers_its_completed_rename_without_reading_pages_again(self):
        directory, manifest, _ = self.pages()
        save = pipeline.common.save

        def interrupted_save(path, value):
            if str(path).endswith(".tar.receipt.json") and value.get("status") == "complete":
                raise RuntimeError("interrupted after bundle rename")
            save(path, value)

        with patch.object(pipeline.common, "save", side_effect=interrupted_save), \
             self.assertRaisesRegex(RuntimeError, "after bundle rename"):
            pipeline.bundle_pages(self.args, self.release, directory, manifest)
        with patch.object(pipeline.tarfile, "open", side_effect=AssertionError("completed bundle was rebuilt")):
            records, _, _ = pipeline.bundle_pages(self.args, self.release, directory, manifest)
        self.assertEqual(len(records), 1)
        receipt = next((self.workspace / "api-page-bundles-v1").glob("*.receipt.json"))
        self.assertEqual(pipeline.common.read(receipt)["status"], "complete")

    def test_bundle_respects_free_space_without_discarding_completed_pages(self):
        directory, manifest, payloads = self.pages()
        with patch.object(pipeline.shutil, "disk_usage", return_value=SimpleNamespace(free=pipeline.native.MIN_FREE)), \
             self.assertRaisesRegex(RuntimeError, "free-space reserve"):
            pipeline.bundle_pages(self.args, self.release, directory, manifest)
        self.assertEqual({name: (directory / name).read_bytes() for name in payloads}, payloads)
        self.assertEqual(list((self.workspace / "api-page-bundles-v1").glob("*.tar")), [])

    def test_distinct_release_workers_hold_their_locks_concurrently(self):
        overlap = threading.Barrier(2)
        def hold(identifier):
            with pipeline.worker_lock(self.work_root, self.snapshot, identifier):
                overlap.wait(timeout=5)
                return identifier
        with ThreadPoolExecutor(max_workers=2) as executor:
            workers = [executor.submit(hold, identifier) for identifier in ("aaaa-1111", "bbbb-2222")]
            self.assertEqual([worker.result(timeout=10) for worker in workers], ["aaaa-1111", "bbbb-2222"])

    def test_same_release_worker_is_excluded_and_lock_is_released(self):
        with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"]):
            with self.assertRaisesRegex(RuntimeError, "aaaa-1111 is already active"):
                with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"]):
                    self.fail("duplicate release worker acquired its lock")
            with pipeline.worker_lock(self.work_root, self.snapshot, "bbbb-2222"):
                pass
        with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"]):
            pass

    def test_prepare_and_legacy_exclusive_lock_exclude_parallel_workers(self):
        with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"]):
            with self.assertRaisesRegex(RuntimeError, "FCC worker is active"):
                with pipeline.worker_lock(self.work_root, self.snapshot):
                    self.fail("preparation overlapped a release worker")
        with pipeline.worker_lock(self.work_root, self.snapshot):
            with self.assertRaisesRegex(RuntimeError, "preparation is in progress"):
                with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"]):
                    self.fail("release worker overlapped preparation or a legacy worker")

    def test_partial_pages_do_not_complete_inventory_and_registered_descriptor_does(self):
        directory, manifest, _ = self.pages()
        row_manifest = dict(files={}, external_originals={"page.json.gz": dict(source_address=manifest["source_address"])})
        pipeline.common.save(self.row / "manifest.json", row_manifest)
        self.assertEqual([release["id"] for release in pipeline.native.fcc_inventory(self.repo, self.snapshot)[0]], [self.release["id"]])
        descriptor_path = self.row / "api-pages/aaaa-1111.json"
        pipeline.common.save(descriptor_path, dict(manifest, status="collecting"))
        row_manifest["files"]["api-pages/aaaa-1111.json"] = pipeline.common.digest(descriptor_path)
        pipeline.common.save(self.row / "manifest.json", row_manifest)
        self.assertFalse(pipeline.registered_api_complete(self.repo, self.snapshot, self.release))
        self.assertEqual(len(pipeline.native.fcc_inventory(self.repo, self.snapshot)[0]), 1)
        descriptor_path.unlink()
        pipeline.common.save(self.row / "manifest.json", dict(files={}, external_originals={}))
        with patch.object(pipeline.common, "publish_originals", side_effect=self.publish):
            pipeline.package_pages(self.args, self.release, self.inventory_path, directory, manifest)
        self.integrate()
        self.assertTrue(pipeline.registered_api_complete(self.repo, self.snapshot, self.release))
        self.assertEqual(pipeline.native.fcc_inventory(self.repo, self.snapshot)[0], [])
        registered = pipeline.common.read(self.row / "manifest.json")
        descriptor = pipeline.common.read(descriptor_path)
        descriptor["dataset_id"] = "bbbb-2222"
        pipeline.common.save(descriptor_path, descriptor)
        registered["files"]["api-pages/aaaa-1111.json"] = pipeline.common.digest(descriptor_path)
        pipeline.common.save(self.row / "manifest.json", registered)
        with self.assertRaisesRegex(ValueError, "different source"):
            pipeline.native.fcc_inventory(self.repo, self.snapshot)

    def test_registered_completion_is_reused_after_owned_page_cleanup(self):
        directory, manifest, _ = self.pages()
        with patch.object(pipeline.common, "publish_originals", side_effect=self.publish):
            pipeline.package_pages(self.args, self.release, self.inventory_path, directory, manifest)
        self.integrate()
        cleanup = pipeline.common.reclaim_package(self.repo, self.workspace / "package", self.work_root)
        self.assertEqual(cleanup["removed"], 3)
        self.assertTrue(all(not (directory / page["file"]).exists() for page in manifest["pages"]))
        with patch.object(pipeline, "download_pages", side_effect=AssertionError("registered pages were requested again")), \
             patch.object(pipeline.common, "publish_originals", side_effect=AssertionError("registered assets were republished")), \
             redirect_stdout(io.StringIO()):
            pipeline.run(self.args)

    def test_current_completed_bulk_original_uses_native_package_without_api(self):
        original = self.workspace / "original/aaaa-1111.csv.gz"
        original.parent.mkdir()
        original.write_bytes(gzip.compress(b"unchanged completed CSV", mtime=0))
        receipt = dict(status="downloaded_unverified", address=self.release["bulk_csv"], file_name=original.name,
            bytes=original.stat().st_size, sha256_of_saved_payload_bytes=hashlib.sha256(original.read_bytes()).hexdigest(),
            ended_utc="2026-12-10T00:00:00+00:00", content_encoding="gzip")
        pipeline.common.save(original.parent / "transfer.json", receipt)
        pipeline.common.save(self.workspace / "native-profile.json", dict(source_sha256=receipt["sha256_of_saved_payload_bytes"],
            profile=dict(matched_cached_rows=True, malformed_block_rows=0, malformed_state_rows=0)))
        collector = self.repo / "collectors/fcc_form477.py"
        collector.parent.mkdir()
        collector.write_text("def profile_csv(*args):\n    raise AssertionError('saved profile was repeated')\n")
        with patch.object(pipeline, "download_pages", side_effect=AssertionError("completed native CSV was redownloaded")), \
             patch.object(pipeline.native, "package_original") as package:
            pipeline.run(self.args)
        self.assertEqual(package.call_args.args[2], original)
        self.assertEqual(package.call_args.args[3]["source_address"], self.release["bulk_csv"])
        self.assertEqual(original.stat().st_size, receipt["bytes"])

    def test_completed_http2_wrapper_original_uses_native_package_without_api(self):
        original = self.workspace / "2026-12-fcc-http2-1/aaaa-1111.csv.gz"
        original.parent.mkdir()
        payload = gzip.compress(b"completed HTTP/2 original", mtime=0)
        original.write_bytes(payload)
        receipt = dict(status="downloaded_unverified", address=self.release["bulk_csv"], file_name=original.name,
            bytes=len(payload), sha256_of_saved_payload_bytes=hashlib.sha256(payload).hexdigest(),
            ended_utc="2026-12-10T00:00:00+00:00", content_encoding="gzip", transport="curl HTTP/2")
        pipeline.common.save(original.parent / "transfer.json", receipt)
        with patch.object(pipeline, "download_pages", side_effect=AssertionError("completed HTTP/2 original was redownloaded")), \
             patch.object(pipeline, "package_bulk_original") as package:
            pipeline.run(self.args)
        package.assert_called_once_with(self.args, self.release, self.inventory_path, original, receipt)
        self.assertEqual(original.read_bytes(), payload)

    def test_completed_legacy_bulk_receipt_is_found_by_exact_source(self):
        directory = self.root / "volume/production-jobs/repository/run/job/originals" / self.snapshot / self.release["id"]
        directory.mkdir(parents=True)
        original = directory / "aaaa-1111.csv"
        original.write_bytes(b"original")
        receipt = dict(status="downloaded_unverified", address=self.release["bulk_csv"], file_name=original.name,
            bytes=original.stat().st_size, sha256_of_saved_payload_bytes=hashlib.sha256(original.read_bytes()).hexdigest())
        pipeline.common.save(directory / "transfer.json", receipt)
        self.assertEqual(pipeline.completed_bulk_original(self.args, self.release), (original, receipt))
        receipt["address"] = self.release["bulk_csv"].replace("aaaa-1111", "bbbb-2222")
        pipeline.common.save(directory / "transfer.json", receipt)
        with self.assertRaisesRegex(ValueError, "different source"):
            pipeline.completed_bulk_original(self.args, self.release)

    def test_builder_preserves_task_identity_and_adds_publication_revision(self):
        plan = pipeline.native.build_tasks(self.repo, self.snapshot, self.work_root, self.runtime)
        seed, prepare, integrate = plan["tasks"]
        self.assertEqual(seed["id"], "fcc-aaaa-1111-seed")
        self.assertEqual(prepare["id"], "fcc-aaaa-1111-prepare")
        self.assertEqual(prepare["argv"][1:3], [str(self.runtime / "adapters/fcc_paged_pipeline.py"), "finalize"])
        self.assertEqual(prepare["revision"], "2026-12-fcc-partitions-1")
        self.assertEqual(prepare["resources"], ["fcc-release:aaaa-1111"])
        self.assertEqual(prepare["timeout_seconds"], 86400)
        self.assertEqual(prepare["dependencies"], [seed["id"]])
        self.assertEqual(integrate["dependencies"], [prepare["id"]])
        recipes.apply_collection_revisions(plan["tasks"])
        self.assertEqual(prepare["revision"], "2026-12-fcc-partitions-1+" + recipes.RELEASE_PUBLICATION_REVISION)


class FccPreparationChecks(FccPageFixture):
    def setUp(self):
        super().setUp()
        self.state_directory = self.root / "runtime-state"
        self.state_directory.mkdir()
        self.identifier = "collection-first-2025-12--fcc-aaaa-1111-prepare"
        self.wrapper = dict(revision="2026-12-fcc-http2-1+release-api-4", argv=["{python}",
            str(self.repo / "collectors/fcc_http2_prepare.py"), str(self.runtime / "adapters/cms_fcc_pipeline.py"),
            "fcc", "--repo", str(self.repo), "--snapshot", self.snapshot, "--workspace", str(self.workspace),
            "--work-root", str(self.work_root), "--item", self.release["id"]])
        self.unrelated = dict(revision="owner-fixture", argv=["true"])
        self.overrides = dict(version=1, owner_note="Preserve this metadata", tasks={
            self.identifier: self.wrapper, "collection-first-2025-12--lehd-2019": self.unrelated})
        pipeline.common.save(self.repo / pipeline.OVERRIDES_PATH, self.overrides)
        (self.repo / "README.md").write_text("Committed owner text\n")
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("config", "user.name", "Offline FCC Test")
        self.git("config", "user.email", "offline@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("remote", "add", "origin", "https://github.com/example/substancenet.git")
        self.git("add", "--", ".")
        self.git("commit", "--quiet", "-m", "fixture")
        self.publisher = publication.GitPublication(self.repo, self.state_directory, lambda *a, **k: None, enabled=False)

    def git(self, *arguments):
        return subprocess.run(["git", "-C", str(self.repo), *arguments], check=True, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.strip()

    def test_prepare_is_idempotent_scoped_and_preserves_unrelated_work(self):
        (self.repo / "README.md").write_text("Unrelated owner edit\n")
        with patch.object(pipeline, "download_pages", side_effect=AssertionError("preparation attempted acquisition")), \
             patch.object(self.publisher, "push", side_effect=AssertionError("preparation attempted publication")):
            first = pipeline.prepare_locked_overrides(self.args, self.publisher)
            second = pipeline.prepare_locked_overrides(self.args, self.publisher)
        self.assertTrue(first["changed"])
        self.assertEqual(first["removed"], [self.identifier])
        self.assertFalse(second["changed"])
        self.assertEqual(second["commit"], first["commit"])
        result = pipeline.common.read(self.repo / pipeline.OVERRIDES_PATH)
        self.assertEqual(result, dict(self.overrides, tasks={"collection-first-2025-12--lehd-2019": self.unrelated}))
        self.assertEqual(self.git("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"), pipeline.OVERRIDES_PATH)
        self.assertEqual(self.git("show", "HEAD:README.md"), "Committed owner text")
        self.assertEqual((self.repo / "README.md").read_text(), "Unrelated owner edit\n")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_changed_custom_overrides_are_preserved(self):
        for changes in (dict(self.wrapper, revision="2026-12-fcc-http2-1+owner-change"),
                        dict(self.wrapper, argv=self.wrapper["argv"] + ["--owner-setting", "yes"]),
                        dict(self.wrapper, timeout_seconds=86400)):
            with self.subTest(changes=changes):
                self.assertFalse(pipeline.known_http2_override(self.identifier, changes, self.args, {self.release["id"]}))
        changed = copy.deepcopy(self.overrides)
        changed["tasks"][self.identifier]["argv"].append("--custom")
        pipeline.common.save(self.repo / pipeline.OVERRIDES_PATH, changed)
        self.git("add", "--", pipeline.OVERRIDES_PATH)
        self.git("commit", "--quiet", "-m", "custom FCC override")
        before = (self.repo / pipeline.OVERRIDES_PATH).read_bytes()
        result = pipeline.prepare_locked_overrides(self.args, self.publisher)
        self.assertFalse(result["changed"])
        self.assertEqual((self.repo / pipeline.OVERRIDES_PATH).read_bytes(), before)

    def test_uncommitted_overrides_and_staged_work_are_not_modified(self):
        path = self.repo / pipeline.OVERRIDES_PATH
        before = path.read_bytes()
        path.write_bytes(before + b"\n")
        with self.assertRaisesRegex(RuntimeError, "unrelated uncommitted"):
            pipeline.prepare_locked_overrides(self.args, self.publisher)
        self.assertEqual(path.read_bytes(), before + b"\n")
        path.write_bytes(before)
        (self.repo / "README.md").write_text("Staged owner edit\n")
        self.git("add", "--", "README.md")
        with self.assertRaisesRegex(RuntimeError, "staged work"):
            pipeline.prepare_locked_overrides(self.args, self.publisher)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "README.md")

    def test_prepare_recovers_its_own_interrupted_scoped_commit(self):
        with patch.object(self.publisher, "commit_paths", side_effect=RuntimeError("interrupted before commit")), \
             self.assertRaisesRegex(RuntimeError, "interrupted before commit"):
            pipeline.prepare_locked_overrides(self.args, self.publisher)
        prepared = (self.repo / pipeline.OVERRIDES_PATH).read_bytes()
        result = pipeline.prepare_locked_overrides(self.args, self.publisher)
        self.assertEqual((self.repo / pipeline.OVERRIDES_PATH).read_bytes(), prepared)
        self.assertEqual(self.git("show", "HEAD:" + pipeline.OVERRIDES_PATH), prepared.decode().strip())
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "2")
        self.assertIsNotNone(result["commit"])

    def test_prepare_checks_supervisor_and_fcc_worker_locks_before_mutation(self):
        before = (self.repo / pipeline.OVERRIDES_PATH).read_bytes()
        with patch.object(pipeline, "runtime_state_directory", return_value=self.state_directory), \
             patch.object(pipeline, "prepare_locked_overrides", side_effect=AssertionError("must stop at lock")) as prepare:
            with pipeline.preparation_lock(self.repo), self.assertRaisesRegex(RuntimeError, "agent is running"):
                pipeline.prepare(self.args)
            with pipeline.worker_lock(self.work_root), self.assertRaisesRegex(RuntimeError, "FCC worker is active"):
                pipeline.prepare(self.args)
            with pipeline.worker_lock(self.work_root, self.snapshot, self.release["id"]), \
                 self.assertRaisesRegex(RuntimeError, "FCC worker is active"):
                pipeline.prepare(self.args)
            prepare.assert_not_called()
        self.assertEqual((self.repo / pipeline.OVERRIDES_PATH).read_bytes(), before)

    def test_prepare_production_root_resolves_the_existing_runtime_identity(self):
        storage = self.root / "volume"
        with patch.object(pipeline, "runtime_state_directory", return_value=self.state_directory), \
             patch.object(pipeline, "prepare") as prepare:
            pipeline.main(["prepare", "--repo", str(self.repo), "--runtime", str(self.runtime),
                           "--production-root", str(storage)])
        self.assertEqual(prepare.call_args.args[0].work_root, storage / "execution" / self.state_directory.name)


if __name__ == "__main__":
    unittest.main()
