"""Focused local-Git tests for evidence-based closeout completion."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from substancenet_closeout_verification import (
    CloseoutVerificationError, expected_counts_from_checkpoint, verify_closeout,
)


class CloseoutVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.repository, self.remote = root / "repository", root / "remote.git"
        self.repository.mkdir()
        self.git("init", "-q", "--initial-branch=main")
        self.git("config", "user.name", "Closeout test")
        self.git("config", "user.email", "closeout@example.invalid")
        subprocess.run(["git", "init", "--bare", "-q", str(self.remote)], check=True)
        self.git("remote", "add", "origin", str(self.remote))
        self.snapshot, self.run_id = "first-test", "original-completed-run"
        self.prefix = "census/" + self.snapshot + "/"
        self.output = self.repository / self.prefix
        self.output.mkdir(parents=True)
        self.checkpoint = {
            "snapshot": self.snapshot, "run_id": self.run_id, "state": "paused",
            "stages_finished": list("ABCDEF"), "workers": [],
            "sources": [{"row": 1}, {"row": 5}],
            "counters": {"sources_total": 2, "data_sources_total": 1, "sources_inventoried": 2,
                         "sources_profiled": 1, "sources_assessed": 2, "sources_profile_pending": 0,
                         "running": 0, "failed": 0, "blocked": 0},
            "probe_allowance": {"planned_groups": 3, "groups_completed": 3, "groups_pending": 0, "complete": True},
        }
        self.expected = expected_counts_from_checkpoint(copy.deepcopy(self.checkpoint))
        allowance = copy.deepcopy(self.checkpoint["probe_allowance"])
        self.write_json("MEASUREMENT_ALLOWANCE.json", allowance)
        self.write_json("BASELINE.json", {"state": "not_applicable", "source_rows": [],
                                        "reason": "The current census is not building upon earlier four-source work."})
        self.write_json("OVERVIEW.json", {"snapshot": self.snapshot, "run_id": self.run_id,
                                        "state": "complete_with_limitations", "provisional": False})
        self.write_json("STORAGE.json", {"known_bytes": 12, "unknown_sizes": 1})
        self.write_json("progress.json", self.checkpoint)
        (self.output / "REPORT.md").write_text("# Completed census\n\nEarlier baseline comparison: outside current scope.\nUnknown source metadata remains explicit.\n")
        catalog = self.output / "catalog" / "representation_estimates-00001.jsonl"
        catalog.parent.mkdir()
        catalog.write_text('{"table":1}\n{"table":2}\n{"table":3}\n')
        scope = {"selected_sources_total": 2, "supplied_sources_total": 2,
                 "selected_source_rows": [1, 5], "supplied_source_rows": [1, 5],
                 "missing_source_rows": [], "unexpected_source_rows": [], "coverage_complete": True}
        self.manifest = {
            "snapshot": self.snapshot, "run_id": self.run_id, "state": "complete_with_limitations",
            "executable_work_complete": True, "coverage_complete": True,
            "counts": {"sources": 2, "data_bearing_sources": 1, "missing_sources": 0,
                       "execution_errors": 0, "native_sources_pending": 0,
                       "measurement_groups_total": 3, "measurement_groups_complete": 3, "measurement_groups_pending": 0},
            "source_scope": scope, "assessed_source_rows": [1, 5],
            "native_evidence_coverage": {"complete": True, "sources_complete": 2, "sources_pending": 0,
                                         "complete_source_rows": [1, 5], "pending_sources": []},
            "stage_results": {stage: {"state": "complete_with_limitations"} for stage in "CDEF"},
            "measurement_allowance": allowance,
            "catalogs": [{"name": "representation_estimates", "records": 3,
                          "shards": [self.metadata("catalog/representation_estimates-00001.jsonl")]}],
        }
        collection = self.repository / "collection_records" / "execution" / "collection-closeout.json"
        collection.parent.mkdir(parents=True)
        collection.write_text(json.dumps({"collection_closed": True, "snapshot": self.snapshot,
                                         "remaining_rows": [], "counts": {"selected": 2}}))
        self.refresh_manifest()
        self.publish()

    def git(self, *arguments):
        return subprocess.run(["git", "-C", str(self.repository), *arguments], check=True,
                              capture_output=True, text=True).stdout.strip()

    def write_json(self, name, value):
        (self.output / name).write_text(json.dumps(value, indent=2) + "\n")

    def metadata(self, name):
        body = (self.output / name).read_bytes()
        return {"path": self.prefix + name, "size_bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}

    def refresh_manifest(self):
        self.manifest["output_files"] = [self.metadata(name) for name in (
            "BASELINE.json", "MEASUREMENT_ALLOWANCE.json", "REPORT.md", "OVERVIEW.json", "STORAGE.json",
            "catalog/representation_estimates-00001.jsonl")]
        self.write_json("MANIFEST.json", self.manifest)

    def publish(self):
        self.git("add", "--all")
        self.git("commit", "-qm", "Retain completed census output")
        self.git("push", "-q", "origin", "HEAD:main")
        self.git("fetch", "-q", "origin", "main")

    def verify(self):
        return verify_closeout(self.repository, self.snapshot, self.run_id, self.expected)

    def test_published_result_accepts_stopped_original_status_and_unknown_metadata(self):
        evidence = self.verify()
        self.assertTrue(evidence["verified"])
        self.assertTrue(evidence["original_status_needs_update"])
        self.assertEqual(evidence["result_commit"], self.git("rev-parse", "HEAD"))
        self.assertEqual(evidence["counts"]["measurement_groups_complete"], 3)

    def test_complete_label_cannot_override_unfinished_manifest(self):
        self.manifest["executable_work_complete"] = False
        self.refresh_manifest()
        self.publish()
        with self.assertRaisesRegex(CloseoutVerificationError, "completed executable work"):
            self.verify()

    def test_unpushed_result_commit_is_rejected(self):
        (self.output / "REPORT.md").write_text("# Completed result\nBaseline is outside current scope.\n")
        self.refresh_manifest()
        self.git("add", "--all")
        self.git("commit", "-qm", "Unpublished closeout")
        with self.assertRaisesRegex(CloseoutVerificationError, "not confirmed"):
            self.verify()

    def test_uncommitted_same_size_catalog_change_is_rejected_without_full_rehash(self):
        path = self.output / "catalog" / "representation_estimates-00001.jsonl"
        path.write_text(path.read_text().replace('"table":1', '"table":9'))
        with self.assertRaisesRegex(CloseoutVerificationError, "uncommitted changes"):
            self.verify()

    def test_core_documents_are_verified_even_when_index_skips_worktree_checks(self):
        relative = self.prefix + "progress.json"
        self.git("update-index", "--assume-unchanged", "--", relative)
        path = self.repository / relative
        path.write_text(path.read_text().replace('"paused"', '"failed"'))
        with self.assertRaisesRegex(CloseoutVerificationError, "differs from committed bytes"):
            self.verify()

    def test_unknown_baseline_does_not_count_as_owner_waiver(self):
        self.write_json("BASELINE.json", {"state": "unresolved", "source_rows": []})
        self.refresh_manifest()
        self.publish()
        with self.assertRaisesRegex(CloseoutVerificationError, "explicitly outside"):
            self.verify()

    def test_compact_allowance_and_catalog_references_accept_existing_metadata(self):
        allowance = copy.deepcopy(self.checkpoint["probe_allowance"])
        allowance["predictions"] = {"catalog": "representation_estimates", "records": 3}
        self.write_json("MEASUREMENT_ALLOWANCE.json", allowance)
        self.manifest["measurement_allowance"] = {"path": "MEASUREMENT_ALLOWANCE.json"}
        self.refresh_manifest()
        self.publish()
        self.assertTrue(self.verify()["verified"])

    def test_compact_allowance_cannot_point_to_missing_catalog(self):
        allowance = copy.deepcopy(self.checkpoint["probe_allowance"])
        allowance["predictions"] = {"catalog": "absent_estimates", "records": 3}
        self.write_json("MEASUREMENT_ALLOWANCE.json", allowance)
        self.refresh_manifest()
        self.publish()
        with self.assertRaisesRegex(CloseoutVerificationError, "no catalog or output"):
            self.verify()

    def test_expected_checkpoint_prevents_shrinking_census_scope(self):
        self.expected["sources"] = 3
        with self.assertRaisesRegex(CloseoutVerificationError, "total changed"):
            self.verify()

    def test_missing_catalog_is_rejected(self):
        (self.output / "catalog" / "representation_estimates-00001.jsonl").unlink()
        with self.assertRaisesRegex(CloseoutVerificationError, "Missing output"):
            self.verify()

    def test_original_checkpoint_with_pending_groups_cannot_seed_completion(self):
        self.checkpoint["probe_allowance"]["groups_pending"] = 1
        with self.assertRaisesRegex(CloseoutVerificationError, "unfinished measurements"):
            expected_counts_from_checkpoint(self.checkpoint)


if __name__ == "__main__":
    unittest.main()
