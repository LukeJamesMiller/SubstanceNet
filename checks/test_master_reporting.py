"""Regression checks for misleading master coverage and worker reports."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_master_reporting import render_markdown, render_terminal, status_summary


NOW = datetime(2026, 12, 15, 12, 38, tzinfo=timezone.utc)
CHECKPOINT = {
    "state": "running", "step": 3, "updated_utc": "2026-12-15T12:37:26+00:00",
    "activity": "Building provenance indexes", "expected_census_counts": {"tables": 120794},
    "engine": {"activity": "Frozen Census batch drained", "operation_id": "old"},
    "resources": {"active_workers": 0, "requested_workers": 8, "configured_workers": 8,
                  "admitted_workers": None, "throttling_reason": "No foreground conversion command is running"},
    "settings": {"budget_usd": 30.0, "project_budget_usd": 200.0, "github_seconds": 300},
    "spending": {"run_usd": 12.4, "project_usd": 12.4, "remaining_usd": 17.6,
                 "run_reserved_usd": 0, "project_reserved_usd": 0},
    "counts": {"converted_tables": 83253, "reused_parquet_tables": 0, "known_batch_tables": 84299,
               "failed_tables": 230, "held_tables": 816, "running_tables": 0,
               "pending_batch_tables": 0, "output_written_tables": 0,
               "records_written": 5437947826, "bytes_written": 60222257104},
}


class MasterReportingTests(unittest.TestCase):
    def test_idle_checkpoint_separates_batch_from_global_and_prefers_supervisor(self):
        for report in (render_terminal, render_markdown):
            text = report(CHECKPOINT, now=NOW)
            self.assertIn("83,253 / 84,299 (98.8%) validated", text)
            self.assertIn("1,046 need attention: 230 failed, 816 held", text)
            self.assertIn("120,794 frozen catalog entries", text)
            self.assertIn("whole-master coverage has not been reconciled", text)
            self.assertIn("0 active / 8 requested", text)
            self.assertIn("Building provenance indexes", text)
            self.assertNotIn("Frozen Census batch drained", text)
            self.assertIn("no repair-agent telemetry", text)
            self.assertIn("2026-12-15 06:37:26 CST", text)

    def test_active_conversion_and_repairs_have_separate_counts_and_assignments(self):
        record = deepcopy(CHECKPOINT)
        record["resources"].update(active_workers=3, admitted_workers=5)
        record.update(current_operation_id="new", current_operation_bulk=True)
        record["engine"].update(operation_id="new", activity="Converting Census partitions")
        record["workers"] = [{"task_id": "census-1", "state": "running", "activity": "Writing rows"}]
        record["repair_agents"] = {"active": 2, "requested": 3, "ceiling": 3,
                                  "tasks": [{"task_id": "cms-selector", "state": "running",
                                             "activity": "Repairing source selectors"}]}
        text = render_terminal(record, now=NOW)
        self.assertIn("Current: Converting Census partitions", text)
        self.assertIn("Conversion workers: 3 active / 8 requested; ceiling 8, admitted 5", text)
        self.assertIn("Repair agents: 2 active / 3 requested; ceiling 3", text)
        self.assertIn("Conversion: census-1 — Writing rows", text)
        self.assertIn("Repair: cms-selector — Repairing source selectors", text)

    def test_missing_zero_and_stale_telemetry_are_distinct(self):
        record = {"state": "running", "updated_utc": "2026-12-15T11:00:00Z",
                  "counts": {"known_batch_tables": 0, "converted_tables": 0, "reused_parquet_tables": 0}}
        text = render_terminal(record, now=NOW)
        self.assertIn("0 / 0 validated", text)
        self.assertNotIn("100.0%", text)
        self.assertIn("unknown frozen catalog entries", text)
        self.assertIn("stale checkpoint, live state unverified", text)
        self.assertIn("Conversion workers: unknown active", text)

    def test_global_coverage_requires_explicit_reconciliation_and_matching_total(self):
        record = deepcopy(CHECKPOINT)
        record["coverage"] = {"catalog_tables_expected": 120794, "catalog_tables_accounted": 120794}
        self.assertIn("has not been reconciled", status_summary(record, now=NOW)["inventory"])
        record["coverage"]["state"] = "reconciled"
        self.assertIn("120,794 / 120,794 (100.0%) catalog entries accounted", status_summary(record, now=NOW)["inventory"])
        record["coverage"]["catalog_tables_expected"] = 84299
        self.assertIn("has not been reconciled", status_summary(record, now=NOW)["inventory"])

    def test_private_saved_engine_and_reserved_budget(self):
        record = deepcopy(CHECKPOINT)
        record["engine"]["counts"] = record.pop("counts")
        record["spending"] = {"run_usd": 12, "project_usd": 190,
                              "run_reserved_usd": 2, "project_reserved_usd": 3}
        summary = status_summary(record, now=NOW)
        self.assertIn("83,253 / 84,299", summary["batch"])
        self.assertIn("$7.00 available this run", summary["budget"])
        self.assertIn("reserved $3.00", summary["budget"])


if __name__ == "__main__":
    unittest.main()
