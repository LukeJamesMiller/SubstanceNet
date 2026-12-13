"""Catalog restart, validation, publication and display behavior."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_census_analysis as analysis
import substancenet_census_worker_catalog as catalogs
import substancenet_census_status as status
from test_reports_v10 import source


class CatalogTaskTests(unittest.TestCase):
    def prepare(self, root, context=None):
        records = [source(row) for row in range(1, 5)]
        settings = {"run_id": "catalog-test", "baseline_rows": [1, 2, 3, 4], "selected_source_rows": [1, 2, 3, 4],
                    "selected_sources_total": 4, "probe_configuration": {"temporary_directory": str(root / "private" / "probes"), "reserve_bytes": 0},
                    **(context or {})}
        prepared = analysis.prepare_analysis(root, "snapshot", records, root / "census", settings)
        settings["_analysis_seed_path"] = prepared["seed_path"]
        return records, settings, prepared

    def test_completed_catalog_reuses_receipt_without_iterating_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, _, prepared = self.prepare(root)
            task = next(item for item in prepared["catalog_tasks"] if item["name"] == "assets")
            events = []
            result = catalogs.execute_task(task["task_argument"], lambda message, **details: events.append(details))
            with patch.object(catalogs, "_entries", side_effect=AssertionError("Completed inputs must not be revisited")):
                repeated = catalogs.execute_task(task["task_argument"])
            self.assertTrue(repeated["reused"])
            self.assertEqual(result["catalog"]["records"], 4)
            shard = result["catalog"]["shards"][0]
            self.assertEqual(shard["sha256"], hashlib.sha256((root / shard["path"]).read_bytes()).hexdigest())
            self.assertTrue(any(item.get("event", {}).get("kind") == "completed" for item in events))
            self.assertTrue(any(item.get("done") == 4 for item in events))
            self.assertEqual([item["artifact"] for item in events if item.get("artifact")][-1], "assets-00001.jsonl")

    def test_coverage_catalog_reuses_prepared_contribution_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            record = source(1)
            record["tables"][0]["key_summaries"] = [{"namespace": "county-fips", "complete": True,
                "values": ["01001", "01003"], "fields": ["county"], "geography_vintage": "2020",
                "time_period": "2020", "population": "all counties", "grain": "county",
                "evidence": ["row_1/keys.json"]}]
            context = {"baseline_rows": [1, 2, 3, 4], "selected_source_rows": [1], "selected_sources_total": 1,
                       "probe_configuration": {"temporary_directory": str(root / "private" / "probes"), "reserve_bytes": 0}}
            prepared = analysis.prepare_analysis(root, "snapshot", [record], root / "census", context)
            task = next(item for item in prepared["catalog_tasks"] if item["name"] == "coverage_comparisons")
            with patch.object(catalogs, "_records", side_effect=AssertionError("Coverage export must reuse prepared evidence")), \
                 patch.object(analysis, "_coverage_comparisons", side_effect=AssertionError("Coverage must not be recomputed")):
                result = catalogs.execute_task(task["task_argument"])
            rows = [json.loads(line) for shard in result["catalog"]["shards"] for line in (root / shard["path"]).read_text().splitlines()]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["source_keys"], 2)
            self.assertEqual(rows[0]["evidence_label"], "Recorded")

    def test_restart_keeps_completed_components_and_rebuilds_only_corrupt_one(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, settings, prepared = self.prepare(root)
            results = {}
            for task in prepared["catalog_tasks"]:
                if task["name"] in {"assets", "tables"}:
                    results[task["name"]] = catalogs.execute_task(task["task_argument"])
            path = root / results["assets"]["catalog"]["shards"][0]["path"]
            with path.open("ab") as stream:
                stream.write(b"corrupt")
            with patch.object(analysis, "build_relationships", side_effect=AssertionError("Prepared work must survive restart")):
                resumed = analysis.prepare_analysis(root, "snapshot", records, root / "census", settings)
            states = {item["name"]: item["state"] for item in resumed["catalog_tasks"]}
            self.assertEqual(states["tables"], "complete")
            self.assertEqual(states["assets"], "pending")
            repaired = catalogs.execute_task(next(item["task_argument"] for item in resumed["catalog_tasks"] if item["name"] == "assets"))
            self.assertEqual(repaired["catalog"]["records"], 4)

    def test_failure_event_precedes_return_and_retains_other_completed_catalogs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, _, prepared = self.prepare(root)
            good = next(item for item in prepared["catalog_tasks"] if item["name"] == "assets")
            catalogs.execute_task(good["task_argument"])
            bad = next(item for item in prepared["catalog_tasks"] if item["name"] == "tables")
            events = []
            with patch.object(catalogs, "_entries", side_effect=ValueError("synthetic catalog failure")):
                with self.assertRaisesRegex(ValueError, "synthetic"):
                    catalogs.execute_task(bad["task_argument"], lambda message, **details: events.append(details))
            self.assertEqual(json.loads(Path(bad["result_path"]).read_text())["state"], "failed")
            self.assertTrue(any(item.get("event", {}).get("kind") == "failure" for item in events))
            self.assertIsNotNone(catalogs._valid_result(good))

    def test_metadata_checkpoint_can_be_reused_before_final_estimates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records = [source(row) for row in range(1, 5)]
            context = {"run_id": "old", "source_receipt_revisions": {str(row): {"signature": str(row), "updated_utc": "fixed"} for row in range(1, 5)},
                       "probe_configuration": {"temporary_directory": str(root / "private" / "probes"), "reserve_bytes": 0}}
            analysis.write_metadata_checkpoint(root, "snapshot", records, root / "census", context)
            _, _, prepared = self.prepare(root, context)
            self.assertTrue(all(task["state"] == "complete" for task in prepared["catalog_tasks"] if task["stage"] == "C"))
            self.assertFalse((root / "census" / "MANIFEST.json").exists())

    def test_final_manifest_uses_write_time_hashes_without_rescanning_catalogs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, context, prepared = self.prepare(root)
            for task in prepared["catalog_tasks"]:
                catalogs.execute_task(task["task_argument"])
            checkpoint = analysis.finalize_metadata_checkpoint(root, "snapshot", records, root / "census", context)
            self.assertEqual(checkpoint["state"], "complete")
            late = analysis.prepare_catalog_jobs(root, "snapshot", records, root / "census", context)
            for task in late["catalog_tasks"]:
                if task["state"] != "complete":
                    catalogs.execute_task(task["task_argument"])
            original_open = Path.open
            def guard(path, mode="r", *args, **kwargs):
                if mode == "rb" and "catalog" in path.parts:
                    raise AssertionError("Final assembly must not rescan completed catalogs for hashes")
                return original_open(path, mode, *args, **kwargs)
            with patch.object(Path, "open", guard):
                result = analysis.finalize_analysis(root, "snapshot", records, root / "census", context)
            self.assertEqual(result["state"], "complete")
            manifest = json.loads((root / "census" / "MANIFEST.json").read_text())
            for item in manifest["output_files"]:
                self.assertEqual(item["sha256"], hashlib.sha256((root / item["path"]).read_bytes()).hexdigest(), item["path"])
            self.assertTrue(manifest["validation"]["catalog_receipts_validated"])

    def test_fast_and_fragmented_writers_preserve_data_and_redact_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            record = {"name": "Évidence", "value": "private-test-token", "_runtime_only": "omit", "url": "https://name:secret@example.org/path"}
            with patch.object(analysis, "_REDACTION_SECRETS", ("private-test-token",)):
                result = analysis._catalog(root, root / "catalog", "small", [record])
            stored = json.loads((root / result["shards"][0]["path"]).read_text())
            self.assertEqual(stored, {"name": "Évidence", "value": "[REDACTED]", "url": "https://[REDACTED]@example.org/path"})
            large = {"name": "large", "data": "é" * (9 * 1024 * 1024)}
            result = analysis._catalog(root, root / "catalog", "large", [large])
            descriptor = json.loads((root / result["shards"][0]["path"]).read_text())
            parts = [json.loads((root / path).read_text())["json_text"] for path in descriptor["fragmented_record"]["fragments"]]
            self.assertEqual(json.loads("".join(parts)), large)
            for item in result["fragment_shards"]:
                self.assertEqual(item["sha256"], hashlib.sha256((root / item["path"]).read_bytes()).hexdigest())


class StatusTests(unittest.TestCase):
    def test_source_workers_remain_visible_after_preparation_task_finishes(self):
        for stage in ("A", "B"):
            for supplied in ({"stage": stage}, {"worker_id": stage + "-01"}):
                with self.subTest(stage=stage, supplied=supplied):
                    report = {"state": "running", "stage": stage,
                        "stages_finished": ["A"] if stage == "B" else [],
                        "task_progress": {"tasks": [{"work_id": "prepare:collection", "stage": "A", "state": "completed"}]},
                        "workers": [{"worker_id": stage + "-01", "operation": "metadata", **supplied}]}
                    rows = {letter: state for letter, _, state, _ in status._stage_rows(report)}
                    self.assertEqual(rows[stage], "running")

    def test_simultaneous_stages_agent_and_worker_roles_are_distinct(self):
        report = {"state": "running", "stage": "F", "run_id": "r1", "stages_finished": ["A", "B"],
            "task_progress": {"tasks": [{"work_id": "catalog:fields", "stage": "C", "state": "running"},
                                          {"work_id": "measure:g1", "stage": "E", "state": "running"},
                                          {"work_id": "catalog:decisions", "stage": "F", "state": "pending"}]},
            "agent_action": {"state": "repairing", "message": "Fixing a failed TSV reader", "work_id": "measure:g2"},
            "workers": [{"work_id": "catalog:fields", "operation": "catalog writing", "artifact": "fields-00002.jsonl", "done": 2000, "total": 9000, "unit": "records"}],
            "owner_controls": {"pending_questions": ["Q-101"], "settings": {"workers": 8}}, "capacity_idle_reasons": ["One task waits for a checked repair"],
            "probe_allowance": {"planned_groups": 3, "groups_completed": 1, "groups_pending": 2, "samples_attempted": 4, "samples_measured": 2, "groups_failed": 1}}
        text = status.render_console(report)
        self.assertIn("C Relationships and catalog: running", text)
        self.assertIn("E Storage estimates: running", text)
        self.assertIn("F Snapshots and dispositions: queued", text)
        self.assertIn("Fixing a failed TSV reader", text)
        self.assertIn("2,000 / 9,000 records", text)
        self.assertIn("1/3 groups complete; 4 sample attempts; 2 successful samples; 1 failed groups", text)
        markdown = status.render_markdown(report)
        self.assertIn("Q-101", markdown)
        self.assertIn("final report for this run is not yet complete", markdown)
        self.assertNotIn("50%", markdown)

    def test_old_checkpoint_fallback_shows_all_six_stages_without_fake_completion(self):
        report = {"state": "running", "stage": "F", "stages_finished": ["A", "B", "C"],
                  "counters": {"sources_inventoried": 55, "sources_total": 55, "sources_profiled": 54, "data_sources_total": 54}}
        text = status.render_console(report)
        for letter, title in status.STAGES:
            self.assertIn(letter + " " + title, text)
        self.assertIn("D Source contributions: waiting", text)
        self.assertIn("F Snapshots and dispositions: running", text)
        self.assertNotIn("Final census report", status.render_markdown(report))


if __name__ == "__main__":
    unittest.main()
