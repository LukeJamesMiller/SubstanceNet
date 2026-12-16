"""Exercise immutable generation reuse on the real private metadata writer."""
import json
import os
import unittest
from unittest.mock import patch

import substancenet_master_sources as sources
import test_master_product_access as product


class MapReuse(unittest.TestCase):
    def setUp(self):
        case = self.case = product.MasterReadChecks()
        self.addCleanup(case.doCleanups)
        case.setUp()
        self.work = case.work
        self.catalog = case.fixture
        case.add()
        self.first = self.build()
        self.entry = self.work / self.first["manifest"]
        self.directory = self.work / "source-map"

    def build(self):
        return sources.build_source_document_map(self.work)

    def test_unrelated_journal_writes_and_wal_checkpoint_reuse_generation(self):
        first_index = self.work / self.first["index"]
        original = first_index.stat()
        self.catalog.job("U", "failed")
        self.catalog.job("Y", "validated", family="row-04-private-pilot")
        with patch.object(sources, "_projection", side_effect=AssertionError("unrelated rebuild")):
            self.assertEqual(self.build()["cache_state"], "unchanged")
            self.catalog.journal.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            self.assertEqual(self.build()["index"], self.first["index"])
        with patch.object(sources, "_candidates", side_effect=AssertionError("unchanged scan")):
            self.case.check("master_ready")
        self.assertEqual(len(list(self.directory.iterdir())), 1)
        self.assertTrue(os.path.samestat(first_index.stat(), original))
        self.assertEqual(first_index.stat().st_mtime_ns, original.st_mtime_ns)

    def test_same_count_changed_fingerprint_does_not_reuse_the_old_result(self):
        self.catalog.job("T", "validated", output_root=self.case.root.name, manifest="T.json",
                         build_fingerprint="b" * 64)
        changed = self.build()
        self.assertNotEqual(changed["index"], self.first["index"])
        self.assertEqual(changed["state"], "partial")
        self.assertEqual(changed["counts"]["unresolved_tables"], 1)
        self.assertTrue((self.work / self.first["index"]).is_file())

    def test_concurrent_change_cannot_publish_stale_reuse(self):
        before = self.entry.read_bytes()
        self.catalog.job("U", "failed")
        read = sources._candidates
        def concurrent_update(work):
            result = read(work)
            self.catalog.job("T", "held")
            return result
        with patch.object(sources, "_candidates", concurrent_update):
            with self.assertRaisesRegex(ValueError, "journal changed"):
                self.build()
        self.assertEqual(self.entry.read_bytes(), before)
        self.assertEqual(self.build()["counts"]["tables"], 0)

    def test_reopening_settled_wal_journal_after_dispatch_does_not_trigger_rebuild(self):
        self.catalog.job("U", "interrupted")
        self.catalog.journal.close()
        self.assertEqual(self.build()["index"], self.first["index"])
        with patch.object(sources, "_candidates", side_effect=AssertionError("unchanged scan")):
            self.assertEqual(self.build()["index"], self.first["index"])

    def test_out_of_band_manifest_edits_still_block_verification_and_lookup(self):
        path = self.case.root / "T.json"
        path.write_bytes(path.read_bytes() + b" ")
        self.catalog.job("U", "failed")
        self.case.check("incomplete")
        with self.assertRaisesRegex(sources.MasterDataError, "metadata changed"):
            sources.MasterSourceInterface(self.entry)._select("T")

    def test_changed_census_and_direct_evidence_cannot_hide_behind_journal_hit(self):
        self.catalog.links([{"table_id": "outside", "state": "candidate",
                             "physical_status": "retained_output_candidate"}])
        self.catalog.job("V", "held")
        changed = self.build()
        self.assertEqual(changed["counts"]["ignored_outside_catalog"], 1)
        self.catalog.catalog.execute("UPDATE records SET asset_id='other' WHERE catalog='tables'")
        self.catalog.catalog.commit()
        self.catalog.job("V", "failed")
        self.assertEqual(self.build()["state"], "partial")

    def test_map_members_are_checked_without_overwriting_shared_inodes(self):
        current = self.first
        for mode in ("truncated", "replaced", "missing"):
            with self.subTest(mode=mode):
                path = self.work / current["documents"]
                copy = self.work / (mode + "-retained.jsonl")
                original = path.read_bytes()
                os.link(path, copy)
                path.unlink()
                if mode != "missing":
                    path.write_bytes(b"!" * (len(original) if mode == "replaced" else 1))
                result = self.build()
                self.assertNotEqual(result["index"], current["index"])
                self.assertEqual((self.work / result["documents"]).read_bytes(), original)
                self.assertEqual(copy.read_bytes(), original)
                current = result

    def test_preexisting_complete_map_without_new_digest_remains_readable(self):
        data = json.loads(self.entry.read_text())
        data.pop("validated_receipts_sha256", None)
        for item in data["files"].values():
            item.pop("signature", None)
        self.entry.write_text(json.dumps(data))
        self.assertEqual(self.build()["index"], self.first["index"])
        self.case.check("master_ready")
