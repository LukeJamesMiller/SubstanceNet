"""Focused collection-closeout and compact-status fixtures."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import substancenet_execution_progress as progress
import substancenet_run as cli

SPEC = importlib.util.spec_from_file_location("source_count_fixtures", BASE / "substancenet_recipes.py")
recipes = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(recipes)

OWNER = """### Final collection and transition to construction
- Stop open-ended investigations of unavailable historical products.
- Document unresolved coverage limitations and close those collections.
- Sources that remain inaccessible may be excluded from the first usable dataset.
"""


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.snapshot = "fixture"
        self.results = {}
        self.cms_result = ([], [], None)
        self.fcc_result = ([], [], None)
        self.mods = mock.patch.dict(sys.modules, {
            "substancenet_recipes": types.SimpleNamespace(summarize_sources=lambda *args: self.results),
            "adapters.cms_fcc_pipeline": types.SimpleNamespace(cms_inventory=lambda *args: self.cms_result, fcc_inventory=lambda *args: self.fcc_result),
            "adapters.acs_pipeline": types.SimpleNamespace(summarize_acs=lambda *args: None),
        })
        self.mods.start()
        self.addCleanup(self.mods.stop)

    def write(self, relative, value):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value) if isinstance(value, dict) else value)
        return path

    def rows(self, values):
        lines = ["| Row | Source | State | Coverage | Remaining | Responsibility |", "| --- | --- | --- | --- | --- | --- |"]
        lines.extend(f"| {number} | Source {number} | {state} | original coverage | original detail | original owner |" for number, state in values.items())
        self.write("collection_records/PROGRESS.md", "\n".join(lines)+"\n")

    def test_heading_alone_does_not_authorize_closure_or_exclusion(self):
        self.rows({26: "Blocked", 28: "In progress"})
        self.write("OVERRIDES.md", "### Final collection and transition to construction\nDo not close these sources.\n")
        self.write("collection_records/nppes/nber-screen/README.md", "Verified archive restriction evidence.")
        self.write("snapshots/fixture/row_28/manifest.json", {"files": {"sites.csv": "recorded-hash"}})
        progress.refresh_progress(self.repo, self.snapshot)
        states = progress.read_progress(self.repo)
        self.assertEqual(states[26][2], "Blocked")
        self.assertEqual(states[28][2], "In progress")

    def test_authorized_closeout_needs_nonempty_evidence_and_keeps_exclusion_separate(self):
        self.rows({26: "Blocked", 28: "In progress", 43: "In progress", 55: "In progress", 61: "Complete"})
        self.write("OVERRIDES.md", OWNER)
        self.write("collection_records/nppes/nber-screen/README.md", "Archive terms remain unresolved; no historical payload registered.")
        self.write("snapshots/fixture/row_28/manifest.json", {"files": {"sites.csv": "recorded-hash"}})
        self.write("snapshots/fixture/row_43/manifest.json", {"files": {}})
        progress.refresh_progress(self.repo, self.snapshot)
        states = progress.read_progress(self.repo)
        self.assertEqual(states[26][2], "Excluded from first version")
        self.assertEqual(states[28][2], "Complete with limitations")
        self.assertEqual(states[43][2], "In progress")
        self.assertEqual(states[55][2:], ["In progress", "original coverage", "original detail", "original owner"])
        tally = progress.counts(self.repo)
        self.assertEqual(tally["selected"], 5)
        self.assertEqual(tally["Complete"], 1)
        self.assertEqual(tally["Excluded from first version"], 1)
        closeout = json.loads((self.repo / "collection_records/execution/collection-closeout.json").read_text())
        self.assertFalse(closeout["collection_closed"])
        self.assertEqual(closeout["remaining_rows"], [43, 55])

    def test_recovery_note_without_collected_row10_data_does_not_close(self):
        self.rows({10: "In progress"})
        self.write("OVERRIDES.md", OWNER)
        self.write("collection_records/cdc-county-overdose/historical-recovery/q042/Q042_HANDOFF.md", "A tested recovery route did not return earlier months.")
        progress.refresh_progress(self.repo, self.snapshot)
        self.assertEqual(progress.read_progress(self.repo)[10][2], "In progress")
        self.write("snapshots/fixture/row_10/manifest.json", {"files": {"counties.csv": "recorded-hash"}})
        progress.refresh_progress(self.repo, self.snapshot)
        self.assertEqual(progress.read_progress(self.repo)[10][2], "Complete with limitations")

    def test_empty_inventory_and_empty_native_manifest_never_count_as_complete(self):
        self.rows({29: "In progress", 50: "In progress", 56: "In progress"})
        self.results = {56: {"state": "Complete with limitations", "originals_expected": 0}}
        self.cms_result = ([], [], self.repo / "saved-cms.csv")
        self.fcc_result = ([], ["Later years unavailable"], self.repo / "saved-fcc.json")
        self.write("snapshots/fixture/row_29/manifest.json", {"files": {}})
        self.write("snapshots/fixture/row_50/manifest.json", {"files": {}})
        progress.refresh_progress(self.repo, self.snapshot)
        self.assertTrue(all(cells[2] == "In progress" for cells in progress.read_progress(self.repo).values()))

    def test_actual_source_counts_require_originals_and_usable_tables(self):
        self.write("collection_records/fbi-crime/selector-inventory/inventory.json", {"in_period_choices": [
            {"original_filename": "national.zip", "product": "national_arrest_archive"},
            {"original_filename": "AL-2019.zip", "product": "jurisdiction_nibrs_incident_archive"},
        ]})
        manifest = {"files": {"national.zip": "hash", "AL-2019.zip": "hash"}, "external_originals": {}}
        self.write("snapshots/fixture/row_46/manifest.json", manifest)
        result = recipes.summarize_sources(self.repo, self.snapshot)[46]
        self.assertEqual(result["originals_registered"], 2)
        self.assertEqual(result["incident_archives_remaining"], 1)
        self.assertEqual(result["state"], "In progress")
        manifest["files"]["AL-2019/suspected-drugs.csv"] = "derived-hash"
        self.write("snapshots/fixture/row_46/manifest.json", manifest)
        result = recipes.summarize_sources(self.repo, self.snapshot)[46]
        self.assertEqual(result["incident_archives_remaining"], 0)
        self.assertEqual(result["state"], "Complete with limitations")

    def test_status_archives_previous_log_once_and_remains_bounded(self):
        self.rows({9: "In progress", 18: "Complete"})
        old = "# SubstanceNet status\n" + "Old detailed run log.\n"*2000 + "## Supervisor Status\nState: failed\n"
        self.write("STATUS.md", old)
        summary = {"state": "complete", "counts": {"succeeded": 942}, "tasks": []}
        first = cli.write_public_status(self.repo, summary, {"run_usd": 0, "project_usd": 123}, [], [], "published")
        second = cli.write_public_status(self.repo, summary, {"run_usd": 0, "project_usd": 123}, [], [], "published")
        self.assertEqual(len(first), 1)
        self.assertEqual(second, [])
        self.assertEqual((self.repo / first[0]).read_text(), old)
        current = (self.repo / "STATUS.md").read_text()
        self.assertLess(len(current), 5000)
        self.assertNotIn("State: failed", current)
        self.assertEqual(current.count("Collection sources:"), 1)
        self.assertIn("selected: 2", current)


if __name__ == "__main__":
    unittest.main()
