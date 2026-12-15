"""Keep full acquired-object accounting without repeating search suggestions."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_census_analysis as analysis
from substancenet_census_storage import DiskSequence, SQLiteStore


class CandidatePublicationTests(unittest.TestCase):
    def test_durable_candidates_are_referenced_without_iteration(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.catalog.sqlite"
            writer = SQLiteStore(path)
            values = writer.sequence("candidates")
            for index in range(1200):
                values.append({"path": f"/retained/search/{index}/e.csv.gz", "identity": "unconfirmed"})
            node = values.node_id
            writer.close()
            reader = SQLiteStore(path, readonly=True)
            candidates = reader.value(node)
            assets = [{"asset_id": f"a{index}", "path": f"partition-{index}.csv.gz",
                       "size_bytes": 100, "locations": [f"/confirmed/partition-{index}.csv.gz"],
                       "candidate_locations": candidates} for index in range(80)]
            with patch.object(DiskSequence, "__iter__", side_effect=AssertionError("Expanded retained candidate list")):
                exported = list(analysis._asset_records([{"row": 47, "assets": assets}]))
                encoded = analysis._encoded(exported)
            self.assertEqual(len(exported), 80)
            self.assertEqual(sum(item["size_bytes"] for item in exported), 8000)
            self.assertTrue(all(item["locations"] == assets[index]["locations"] for index, item in enumerate(exported)))
            reference = exported[0]["candidate_locations_reference"]
            self.assertEqual(reference["count"], 1200)
            self.assertEqual(reference["node_id"], node)
            self.assertEqual(str(path), reference["retained_catalog_path"])
            self.assertEqual(candidates[-1]["path"], "/retained/search/1199/e.csv.gz")
            self.assertLess(len(encoded), 60000)
            self.assertNotIn("candidate_locations", json.loads(encoded)[0])
            reader.close()

    def test_unstored_candidate_evidence_is_preserved_inline(self):
        candidates = [{"path": "/candidate/data.csv", "identity": "unconfirmed"}]
        exported = list(analysis._asset_records([{"row": 47, "assets": [
            {"asset_id": "a", "path": "data.csv", "candidate_locations": candidates}]}]))
        self.assertEqual(exported[0]["candidate_locations"], candidates)


if __name__ == "__main__":
    unittest.main()
