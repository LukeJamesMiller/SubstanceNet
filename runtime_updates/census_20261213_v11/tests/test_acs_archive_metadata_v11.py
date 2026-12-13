"""Retained ACS archive bindings preserve provenance and count scope."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_metadata_v10 import asset, record
import substancenet_census_worker_acs_archives as acs
import substancenet_census_worker_metadata as metadata


class ACSArchiveMetadataTests(unittest.TestCase):
    def fixture(self, root, *, missing_receipt=False, bad_crc=False, extra_member=False, unknown_counts=False):
        member = "data/acsdt5y2024-b01001.dat"
        names = ["GEO_ID", "B01001_E001", "B01001_M001"]
        native_names = [f"COLUMN_{index}" for index in range(53)]
        native_names[11] = native_names[29] = "BLANK"
        documents = {
            acs.TEMPLATE + ".sidecar.json": {"sha256": "a" * 64, "file_name": acs.TEMPLATE,
                "profile": {"members": ["templates/Seq1.xls"], "workbook_count": 1}},
            acs.GEOGRAPHY + ".sidecar.json": {"sha256": "b" * 64, "file_name": acs.GEOGRAPHY,
                "profile": {"members": ["geo/g.csv", "geo/g.txt", "geo/g.xlsx"], "csv_columns": 53, "csv_rows": 101}},
            acs.DATA + ".reassembly.json": {"sha256": "c" * 64, "file_name": acs.DATA,
                "profile": {"members": ["data/", member] + (["data/unlinked.dat"] if extra_member else [])}},
            acs.CATALOG: {"B01001": {"member": member, "member_zip_crc32": "1234abcd", "member_bytes": 700,
                "fields_in_source_order": names, "field_map": {"B01001_E001": {"measure": "estimate", "shell_id": "B01001_001"},
                                                              "B01001_M001": {"measure": "margin of error", "shell_id": "B01001_001"}}}},
            acs.DICTIONARY: {"templates/2016_SFGeoFileTemplate.xls": {"sheets": [{"name": "geographytemplate",
                "rows": [native_names, [f"Meaning {index}" for index in range(53)]]}]}},
            "2020-2024/B01001/receipt.json": {"table_id": "B01001", "member": member,
                "member_zip_crc32": "wrong" if bad_crc else "1234abcd", "source_member_rows": 700,
                "county_rows": 2, "provenance": {"period_start": "2020-01-01", "period_end": "2024-12-31",
                    "originals": {acs.DATA: {"sha256": "c" * 64}}}}
        }
        if missing_receipt:
            del documents["2020-2024/B01001/receipt.json"]
        if unknown_counts:
            del documents[acs.GEOGRAPHY + ".sidecar.json"]["profile"]["csv_rows"]
            del documents["2020-2024/B01001/receipt.json"]["source_member_rows"]
        assets = []
        for index, (name, document) in enumerate(documents.items()):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if name.endswith(".gz"):
                with gzip.open(path, "wt") as stream:
                    json.dump(document, stream)
            else:
                path.write_text(json.dumps(document))
            assets.append(asset(name, f"metadata-{index}", local=path, role="metadata", row=47))
        for name, digest in ((acs.TEMPLATE, "a"), (acs.GEOGRAPHY, "b"), (acs.DATA, "c")):
            value = asset(name, name, role="original", row=47, metadata_value={"row_count": 999999} if unknown_counts else {})
            value["sha256"] = digest * 64
            assets.append(value)
        return record(assets, 47)

    def profile(self, root, source):
        with patch.object(metadata, "_probe", side_effect=AssertionError("Archive payload must not be opened")):
            return metadata.profile_source(root, "fixture", source, root / "work", {}, None, lambda: False)

    def test_archive_identity_layout_counts_and_original_names_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = self.profile(root, self.fixture(root))
            self.assertTrue(result["evidence_completion"]["complete"])
            self.assertEqual(result["metrics"]["targeted_payload_inspections"], 0)
            self.assertEqual(result["census_summary"]["metadata_documents_read"], 6)
            self.assertEqual({table["row_count"] for table in result["tables"]}, {101, 700})
            geography = next(table for table in result["tables"] if table["asset_id"] == acs.GEOGRAPHY)
            self.assertIn("TXT and XLSX layouts not validated", geography["representation_scope"])
            data = next(table for table in result["tables"] if table["asset_id"] == acs.DATA)
            self.assertEqual(data["coverage"]["period_start"], "2020-01-01")
            self.assertEqual(data["coverage"]["period_end"], "2024-12-31")
            self.assertIn("2020-2024/B01001/receipt.json", data["evidence"][0])
            self.assertTrue(data["archive_inventory_evidence"].endswith(acs.DATA + ".reassembly.json"))
            blanks = [field for field in result["fields"] if field.get("source_name") == "BLANK"]
            self.assertEqual({field["source_position"] for field in blanks}, {12, 30})
            self.assertEqual({field["name"] for field in blanks}, {"BLANK_12", "BLANK_30"})
            self.assertTrue(all(field["logical_type"] is None for field in result["fields"]))
            templates = next(item for item in result["assets"] if item["asset_id"] == acs.TEMPLATE)
            self.assertIn("census_documentary_disposition", templates)

    def test_missing_or_invalid_member_provenance_keeps_entire_data_archive_pending(self):
        for change in ("missing_receipt", "bad_crc", "extra_member"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                result = self.profile(root, self.fixture(root, **{change: True}))
                self.assertFalse(result["evidence_completion"]["complete"])
                self.assertEqual(result["evidence_completion"]["assets_pending"], 1)
                self.assertEqual(result["evidence_completion"]["pending"][0]["asset_id"], acs.DATA)
                self.assertFalse(any(table["asset_id"] == acs.DATA for table in result["tables"]))

    def test_unknown_member_counts_do_not_inherit_county_or_archive_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = self.profile(root, self.fixture(root, unknown_counts=True))
            self.assertTrue(result["evidence_completion"]["complete"])
            self.assertTrue(all(table["row_count"] is None for table in result["tables"]))
            self.assertTrue(all(table["row_count_evidence"] == "Unknown" for table in result["tables"]))

    def test_mismatched_original_hash_is_not_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self.fixture(root)
            next(item for item in source["assets"] if item["asset_id"] == acs.DATA)["sha256"] = "d" * 64
            result = self.profile(root, source)
            self.assertFalse(result["evidence_completion"]["complete"])
            self.assertFalse(any(table["asset_id"] == acs.DATA for table in result["tables"]))


if __name__ == "__main__":
    unittest.main()
