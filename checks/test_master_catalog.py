"""Focused synthetic cases for frozen membership and exact restoration."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_master_catalog import (
    ActiveCatalog, DigestMismatch, ExactArtifactResolver, GitMetadataStore,
    RestorationIndex, SourceReferenceError, VerifiedFileCache, canonical,
)


class FrozenInputs(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repository"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic verification")
        self.git("config", "user.email", "verification@example.invalid")
        self.cache = VerifiedFileCache(self.root / "cache", minimum_free_bytes=0)
        self.index = RestorationIndex(self.root / "restoration.sqlite3")

    def tearDown(self):
        self.cache.close()
        self.index.close()
        self.temporary.cleanup()

    def git(self, *arguments):
        return subprocess.check_output(["git", "-C", str(self.repo), *arguments], stderr=subprocess.STDOUT).decode().strip()

    def write(self, path, value):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        data = value.encode() if isinstance(value, str) else value
        target.write_bytes(data)
        return {"path": path, "sha256": hashlib.sha256(data).hexdigest(), "size_bytes": len(data)}

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "Synthetic test input")
        return self.git("rev-parse", "HEAD")

    def test_active_manifest_excludes_stale_shards_and_restores_fragments(self):
        record = {"table_id": "synthetic-table", "row": 9, "native_notes": "line\nwith unicode \u03b1", "fields": ["001", ""]}
        serialized = canonical(record)
        digest = hashlib.sha256(serialized.encode()).hexdigest()
        fragments = []
        for sequence, text in enumerate((serialized[:24], serialized[24:]), 1):
            entry = self.write(f"catalog/fragment-{sequence}.jsonl", canonical({"record_sha256": digest, "sequence": sequence, "json_text": text}) + "\n")
            fragments.append({**entry, "sequence": sequence, "records": 1})
        descriptor = {"table_id": "synthetic-table", "row": 9, "fragmented_record": {"encoding": "JSON text segments", "fragments": [item["path"] for item in fragments], "sha256": digest, "serialized_utf8_bytes": len(serialized.encode())}}
        shard = self.write("catalog/tables-00001.jsonl", canonical(descriptor) + "\n")
        self.write("catalog/tables-00002.jsonl", '{"table_id":"stale"}\n')
        self.write("MANIFEST.json", canonical({"catalogs": [{"name": "tables", "records": 1, "shards": [{**shard, "records": 1}], "fragment_shards": fragments}]}))
        revision = self.commit()
        catalog = ActiveCatalog(GitMetadataStore(self.repo, self.cache, revision=revision), "MANIFEST.json")
        self.assertEqual(list(catalog.iter_records("tables")), [record])
        with self.assertRaises(SourceReferenceError):
            list(catalog.iter_records("unknown"))

    def test_reordered_fragments_fail_instead_of_creating_corrupt_table(self):
        record = canonical({"table_id": "synthetic-table", "rows": [1, 2]})
        digest = hashlib.sha256(record.encode()).hexdigest()
        entries = []
        for sequence, text in enumerate((record[:10], record[10:]), 1):
            entry = self.write(f"fragment-{sequence}", canonical({"sequence": sequence, "record_sha256": digest, "json_text": text}))
            entries.append({**entry, "sequence": sequence})
        info = {"encoding": "JSON text segments", "sha256": digest, "serialized_utf8_bytes": len(record.encode()), "fragments": [item["path"] for item in reversed(entries)]}
        shard = self.write("tables.jsonl", canonical({"fragmented_record": info}) + "\n")
        self.write("MANIFEST.json", canonical({"catalogs": [{"name": "tables", "records": 1, "shards": [{**shard, "records": 1}], "fragment_shards": entries}]}))
        catalog = ActiveCatalog(GitMetadataStore(self.repo, self.cache, revision=self.commit()), "MANIFEST.json")
        with self.assertRaises(SourceReferenceError):
            list(catalog.iter_records("tables"))

    def test_git_receipt_restores_exact_content_despite_edited_worktree(self):
        original = self.write("input.csv", "code,value\n001,Suppressed\n")
        revision = self.commit()
        self.write("input.csv", "code,value\n001,0\n")
        store = GitMetadataStore(self.repo, self.cache, revision=revision)
        resolver = ExactArtifactResolver(store, self.index)
        receipt = {**original, "destination": {"kind": "git", "commit": revision, "path": "input.csv"}}
        restored = resolver.restore(receipt)
        self.assertEqual(restored.read_text(), "code,value\n001,Suppressed\n")
        self.assertEqual((self.repo / "input.csv").read_text(), "code,value\n001,0\n")
        # An unchanged cached restoration must not trigger another source read.
        store.git_stream = lambda *args: self.fail("Unexpected repeated restoration read")
        self.assertEqual(resolver.restore(receipt), restored)

    def test_latest_path_receipt_does_not_fall_back_to_older_bytes(self):
        old = {"receipt_id": "old", "path": "/saved/input", "sha256": "1" * 64, "size_bytes": 1, "destination": {"kind": "git"}}
        new = {"receipt_id": "new", "path": "/saved/input", "sha256": "2" * 64, "size_bytes": 2, "destination": {"kind": "git"}}
        for sequence, record in enumerate((old, new)):
            self.index.database.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?)", (record["receipt_id"], record["path"], record["sha256"], record["size_bytes"], sequence, canonical(record)))
        self.index.database.commit()
        class RecordedResolver(ExactArtifactResolver):
            def restore(self, receipt):
                if receipt["receipt_id"] == "new":
                    raise SourceReferenceError("New exact location unavailable")
                raise AssertionError("Older content must not be substituted")
        resolver = RecordedResolver(None, self.index)
        with self.assertRaises(SourceReferenceError):
            resolver.resolve(path="/saved/input")

    def test_final_disposition_selects_exact_content_over_newer_receipt(self):
        records = [{"receipt_id": "selected", "path": "/saved/input", "sha256": "3" * 64, "size_bytes": 3},
                   {"receipt_id": "unselected", "path": "/saved/input", "sha256": "4" * 64, "size_bytes": 4}]
        for sequence, record in enumerate(records):
            self.index.database.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?)", (record["receipt_id"], record["path"], record["sha256"], record["size_bytes"], sequence, canonical(record)))
        self.index.database.execute("INSERT INTO dispositions VALUES (?,?,?)", ("/saved/input", 5, canonical({"path": "/saved/input", "receipt_id": "selected", "sha256": "3" * 64, "size": 3})))
        self.index.database.commit()
        class RecordedResolver(ExactArtifactResolver):
            def restore(self, receipt):
                return receipt["receipt_id"]
        self.assertEqual(RecordedResolver(None, self.index).resolve(path="/saved/input"), "selected")

    def test_multiple_tar_members_reuse_one_header_index(self):
        archive = self.root / "saved.tar"
        contents = {"native/first.csv": b"code,value\n001,1\n", "native/second.csv": b"code,value\n002,Suppressed\n"}
        with tarfile.open(archive, "w", format=tarfile.PAX_FORMAT) as container:
            for name, payload in contents.items():
                member = tarfile.TarInfo(name)
                member.size = len(payload)
                container.addfile(member, io.BytesIO(payload))
        archive_digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        archive_size = archive.stat().st_size
        self.cache.ingest("artifact:" + archive_digest, lambda: archive.open("rb"),
                          expected_sha256=archive_digest, expected_size=archive_size)
        store = GitMetadataStore(self.repo, self.cache, revision="0" * 40)
        resolver = ExactArtifactResolver(store, self.index)
        with mock.patch("substancenet_master_catalog.tarfile.open", wraps=tarfile.open) as opened:
            for name, payload in contents.items():
                checksum = hashlib.sha256(payload).hexdigest()
                receipt = {"sha256": checksum, "size_bytes": len(payload), "destination": {
                    "kind": "archive_member", "member": name, "member_sha256": checksum,
                    "member_size_bytes": len(payload), "membership_verified": True,
                    "archive": {"kind": "github_release", "asset_id": 1,
                                "sha256": archive_digest, "size_bytes": archive_size}}}
                self.assertEqual(resolver.restore(receipt).read_bytes(), payload)
            self.assertEqual(opened.call_count, 1)
        container = next(iter(resolver._archives.values()))["container"]
        resolver.close()
        self.assertTrue(container.closed)


if __name__ == "__main__":
    unittest.main()
