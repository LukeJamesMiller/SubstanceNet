"""Regression checks for misleading master coverage and worker reports."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_master_reporting import (
    QUESTION_END, QUESTION_START, STATUS_END, STATUS_START,
    merge_question_sections, merge_status_block, render_markdown,
    render_status_block, render_terminal, status_summary,
)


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

    def test_static_dashboard_uses_observation_time_and_omits_batch_percentage(self):
        record = deepcopy(CHECKPOINT)
        for renderer in (render_status_block, render_markdown):
            text = renderer(record, now=NOW)
            self.assertIn("2026-12-15 06:37:26 CST", text)
            self.assertIn("2026-12-15 12:37:26 UTC", text)
            self.assertIn("live process state is unverified", text)
            self.assertNotIn("ago", text)
            self.assertNotIn("Age at this read", text)
        dashboard = render_status_block(record, now=NOW)
        self.assertIn("Not yet defensibly estimated", dashboard)
        self.assertNotIn("98.8%", dashboard)
        self.assertNotIn("83,253", dashboard)
        self.assertIn("MASTER_PROGRESS.md#overall-completion-estimate", dashboard)
        self.assertIn("read-only access interface", dashboard)

    def test_estimate_requires_final_product_scope_and_recorded_basis(self):
        record = deepcopy(CHECKPOINT)
        record["progress_estimate"] = {"lower_percent": 98.8, "upper_percent": 98.8}
        self.assertFalse(status_summary(record)["estimate"]["available"])
        record["progress_estimate"] = {
            "scope": "final_product", "lower_percent": 60, "upper_percent": 75,
            "basis": "Native outputs and provenance are ready; access and packaging work remain.",
            "evidence_paths": ["master/first-2025-12/progress.json"],
            "assumptions": ["Remaining reader complexity is bounded by the listed repairs."],
        }
        self.assertTrue(status_summary(record)["estimate"]["available"])
        self.assertIn("60–75% estimated", render_status_block(record))
        self.assertIn("Remaining reader complexity", render_markdown(record))
        record["progress_estimate"]["upper_percent"] = 101
        self.assertFalse(status_summary(record)["estimate"]["available"])
        record["progress_estimate"].update(upper_percent=75, evidence_paths=["https://private.example/file?token=secret"])
        self.assertFalse(status_summary(record)["estimate"]["available"])
        self.assertNotIn("token=secret", render_markdown(record))

    def test_joined_file_estimate_is_prominent_without_model_assessment(self):
        record = deepcopy(CHECKPOINT)
        record.update(progress_estimate=None, milestones=None)
        record["file_coverage"] = {
            "scope": "frozen_census_file_processing", "state": "measured", "approximate": True,
            "as_of": "2026-12-15T12:37:26Z", "completed_percent": 50,
            "files": {"total": 10, "completed": 5, "partial": 2, "pending": 1, "blocked": 2,
                      "non_data_references": 3, "without_table_entries": 1, "missing_reader_or_table_mapping": 1},
            "basis": "Exact census table IDs joined to asset IDs.",
            "denominator": "Equal-weight source-qualified data files.",
        }
        for renderer in (render_terminal, render_markdown, render_status_block):
            rendered = renderer(record)
            self.assertIn("~50.0% files complete (5 / 10 data files)", rendered)
            self.assertIn("Final assembly", rendered)
            self.assertIn("No completed read-only access demonstration recorded", rendered)
        dashboard = render_status_block(record)
        self.assertNotIn("Not yet defensibly estimated", dashboard)
        self.assertIn("MASTER_PROGRESS.md#file-processing-estimate", dashboard)
        details = render_markdown(record)
        self.assertIn("2 partial; 1 pending; 2 blocked", details)
        self.assertIn("3 non-data references outside the data denominator", details)
        self.assertIn("Exact census table IDs joined to asset IDs", details)

    def test_stale_file_estimate_is_marked_and_invalid_file_counts_are_not_percentage(self):
        record = deepcopy(CHECKPOINT)
        record["file_coverage"] = {
            "scope": "frozen_census_file_processing", "state": "stale", "issue": "Metadata index busy",
            "files": {"total": 2, "completed": 1, "partial": 0, "pending": 1, "blocked": 0, "non_data_references": 0},
        }
        self.assertIn("Last measured ~50.0%", render_status_block(record))
        self.assertIn("Metadata index busy", render_markdown(record))
        record["file_coverage"]["files"]["completed"] = 3
        self.assertFalse(status_summary(record)["file_coverage"]["available"])
        self.assertNotIn("150.0%", render_status_block(record))

    def test_primary_master_verification_is_separate_from_upload_readiness(self):
        record = deepcopy(CHECKPOINT)
        record["master_product_verification"] = {"scope": "private_master_parquet_and_source_documents",
            "state": "complete", "native_trace_roots_demonstrated": 2, "public_release_ready": False}
        record["milestones"] = {"linked_package": {"state": "not_started"}}
        dashboard = render_status_block(record)
        self.assertIn("Master Parquet and sibling source-document companion verified", dashboard)
        self.assertIn("tracing demonstrated across 2 retained output roots", dashboard)
        self.assertIn("public upload readiness are tracked separately", dashboard)
        self.assertNotIn("upload-ready collection", dashboard)
        self.assertIn("Master Parquet and sibling source-document companion verified", render_markdown(record))

    def test_advancement_needs_interval_and_does_not_come_from_batch_totals(self):
        record = deepcopy(CHECKPOINT)
        record["counts"].update(converted_tables=90000, known_batch_tables=91046)
        self.assertIn("No measured advancement interval", render_status_block(record))
        record["advancement"] = {
            "since_utc": "2026-12-15T12:00:00Z", "until_utc": "2026-12-15T12:37:26Z",
            "original_tasks_resolved": 1, "outputs_adopted": 1,
            "milestones_completed": [], "intermediate_progress": ["An indexed provenance shard was committed."],
            "evidence_paths": ["master/first-2025-12/progress.json"],
        }
        text = render_markdown(record)
        self.assertIn("1 original tasks resolved; 1 existing outputs adopted", text)
        self.assertIn("2026-12-15 06:00:00 CST", text)
        self.assertIn("An indexed provenance shard was committed.", text)
        self.assertNotIn("6,747 original", text)

    def test_owner_status_text_is_preserved_and_ambiguous_markers_do_not_overwrite(self):
        prefix = "# Status\n\nOwner question: preserve this exactly.\n"
        suffix = "\nOwner answer: continue with the existing ledger.\n"
        original = prefix + STATUS_START + "\nold generated text\n" + STATUS_END + suffix
        block = render_status_block(CHECKPOINT, now=NOW)
        result = merge_status_block(original, block)
        self.assertEqual(result, prefix + block + suffix)
        self.assertEqual(merge_status_block(result, block), result)
        self.assertEqual(merge_status_block(prefix, block), prefix + "\n\n" + block + "\n")
        for malformed in (prefix + STATUS_START, original + STATUS_START, STATUS_END + STATUS_START):
            with self.assertRaises(ValueError):
                merge_status_block(malformed, block)

    def test_budget_stop_distinguishes_review_from_ongoing_authorized_work(self):
        record = deepcopy(CHECKPOINT)
        record.update(state="blocked_budget", issue="Run request reservation exceeded allowance")
        record["repair_agents"] = {
            "active": 0, "requested": 3, "ceiling": 3, "ready": 4, "blocked": 21,
            "tasks": [{"task_id": "fix-source", "state": "ready", "activity": "Reader fix", "reason": "Awaiting integration"}],
        }
        text = render_markdown(record, now=NOW)
        self.assertIn("4 returned for coordinator", text)
        self.assertIn("Returned engineering results", text)
        self.assertIn("Routine development and deterministic work remain authorized", text)
        self.assertIn("Duration not recorded", text)
        self.assertIn("$187.60 remaining after reservations", text)
        self.assertIn("Reader fix: Awaiting integration", text)

    def test_blocker_duration_is_measured_to_checkpoint_in_static_report(self):
        record = deepcopy(CHECKPOINT)
        record["issue_since_utc"] = "2026-12-15T12:00:00Z"
        text = render_markdown(record, now=datetime(2027, 1, 1, tzinfo=timezone.utc))
        self.assertIn("unchanged for 37m 26s at this checkpoint", text)
        self.assertNotIn("17d", text)

    def test_owner_instruction_receipt_distinguishes_read_from_applied(self):
        record = deepcopy(CHECKPOINT)
        record["owner_inputs"] = {
            "revision": "abc123", "received_utc": "2026-12-15T12:00:00Z",
            "settings_state": "applied", "instructions_state": "received",
            "instruction_ids": ["OVR-MASTER-001"],
        }
        text = render_markdown(record)
        self.assertIn("Settings: applied. Instructions: received", text)
        self.assertIn("Receipt and review alone do not establish applied behavior", text)
        self.assertIn("OVR-MASTER-001", text)

    def test_question_merge_keeps_local_owner_edits_over_cached_answers(self):
        before = "# Questions\n\nOwner introduction, kept exactly.\n"
        after = "\nOwner footer, kept exactly.\n"
        question = (
            "### Q-054 — Owner-edited title\n\n**Status:** awaiting owner\n\n"
            "Owner-edited scope and conditions.\n\n**Answer:** Use the private copy.\n"
            "Keep the original IDs and the existing ledger.\n\n"
            "```text\n### Q-099 — Example inside the answer\n**Resolution:** not a runtime field\n```\n\n"
        )
        existing = before + QUESTION_START + "\n## Operational questions\n\n" + question + QUESTION_END + after
        new_question = "### Q-055 — New source question\n\n**Status:** awaiting owner\n\nDetails.\n\n**Answer:** \n\n"
        cached = question.replace("Owner-edited title", "Old generated title").replace(
            "Owner-edited scope and conditions.", "Old generated prompt.").replace(
            "Use the private copy.\nKeep the original IDs and the existing ledger.", "Cached remote answer.")
        rendered = "WRONG EXTERNAL HEADER\n" + QUESTION_START + "\n## Old generated heading\n\n" + cached + new_question + QUESTION_END + "\nWRONG EXTERNAL FOOTER"
        merged = merge_question_sections(existing, rendered)
        self.assertTrue(merged.startswith(before))
        self.assertTrue(merged.endswith(QUESTION_END + after))
        self.assertIn(question, merged)
        self.assertIn(new_question, merged)
        self.assertNotIn("Cached remote answer", merged)
        self.assertNotIn("Old generated prompt", merged)
        self.assertNotIn("WRONG EXTERNAL", merged)
        resolved = merge_question_sections(merged, rendered, "Q-054", "Applied the recorded owner decision.\nReceipt: retained.")
        self.assertIn("**Status:** resolved", resolved)
        self.assertIn("**Resolution:** Applied the recorded owner decision. Receipt: retained.", resolved)
        self.assertIn(question.split("**Answer:**", 1)[1], resolved)
        self.assertEqual(resolved.count(new_question), 1)
        self.assertIn("### Q-099 — Example inside the answer\n**Resolution:** not a runtime field", resolved)
        self.assertEqual(merge_question_sections(resolved, rendered), resolved)

    def test_question_merge_does_not_reopen_archived_or_remove_local_questions(self):
        existing = "# Questions\n\n## Q-053 (ruled)\n\nArchived ruling.\n\n" + QUESTION_START + "\n## Operational questions\n\n### Q-054 — Locally added\n\n**Answer:** Preserve this.\n\n" + QUESTION_END
        rendered = QUESTION_START + "\n### Q-053 — Stale generated question\n\n**Answer:** \n\n### Q-055 — New\n\n**Answer:** \n\n" + QUESTION_END
        result = merge_question_sections(existing, rendered)
        self.assertNotIn("Stale generated question", result)
        self.assertIn("### Q-054 — Locally added", result)
        self.assertIn("### Q-055 — New", result)
        with self.assertRaises(ValueError):
            merge_question_sections(existing, rendered, "Q-053", "Replace the old ruling")
        with self.assertRaises(ValueError):
            merge_question_sections(existing + QUESTION_START, rendered)

    def test_original_outcomes_and_retained_measurement_are_not_batch_coverage(self):
        record = deepcopy(CHECKPOINT)
        record["original_task_counts"] = {
            "known_original_tables": 10, "physically_complete_original_tables": 7,
            "failed_original_tables": 1, "held_original_tables": 2, "pending_original_tables": 0,
            "adopted_original_tables": 3, "as_of": "2026-12-15T12:30:00Z",
            "scope": "Distinct original task IDs in the retained journal; pilots excluded. Not whole-master coverage.",
        }
        record["last_advancement_utc"] = "2026-12-15T12:25:00Z"
        text = render_markdown(record, now=datetime(2027, 1, 1, tzinfo=timezone.utc))
        self.assertIn("7 physically complete / 10 known original task IDs; 3 adopted outputs included", text)
        self.assertIn("2026-12-15 06:30:00 CST", text)
        self.assertIn("Last recorded advancement:** 2026-12-15 06:25:00 CST", text)
        self.assertIn("12m 26s elapsed through this checkpoint", text)
        self.assertNotIn("70.0%", text)
        self.assertIn("Not whole-master coverage", text)
        record["original_outcome_tracking_issue"] = "Journal temporarily unavailable"
        dashboard = render_status_block(record)
        detailed = render_markdown(record)
        self.assertIn("Outcome measurement could not refresh", dashboard)
        self.assertIn("Journal temporarily unavailable", detailed)
        self.assertIn("retained measurements; they do not establish current advancement", detailed)
        self.assertIn("7 physically complete / 10 known original task IDs", detailed)

    def test_new_question_is_appended_outside_preserved_resolved_collapse(self):
        old = "### Q-053 — Resolved\n\n**Status:** resolved\n\n**Answer:** Owner answer.\n\n**Resolution:** Applied.\n\n"
        existing = QUESTION_START + "\n## Operational questions\n\n<details>\n<summary>Resolved questions</summary>\n\n" + old + "</details>\n\n" + QUESTION_END
        new = "### Q-054 — New question\n\n**Status:** awaiting owner\n\n**Answer:** \n\n"
        rendered = QUESTION_START + "\n" + old + new + QUESTION_END
        merged = merge_question_sections(existing, rendered)
        self.assertLess(merged.index("</details>"), merged.index("### Q-054"))
        self.assertEqual(merged.count("</details>"), 1)
        resolved = merge_question_sections(merged, rendered, "Q-053", "Updated application receipt.")
        self.assertEqual(resolved.count("</details>"), 1)
        self.assertIn("**Answer:** Owner answer.\n\n", resolved)


if __name__ == "__main__":
    unittest.main()
