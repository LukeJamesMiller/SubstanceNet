"""File-unit coverage, source identity joins and cheap metadata refreshes."""
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_master_coverage as coverage


class FileCoverageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="synthetic-file-coverage-")
        self.work = Path(self.temporary.name)
        (self.work / "inputs").mkdir()
        self.catalog = sqlite3.connect(self.work / "inputs/catalog.sqlite3")
        self.catalog.executescript("""
            CREATE TABLE records(catalog TEXT,ordinal INTEGER,identity TEXT,source_row INTEGER,
                asset_id TEXT,table_id TEXT,schema_id TEXT,payload TEXT,PRIMARY KEY(catalog,ordinal));
            CREATE INDEX records_catalog ON records(catalog);
            CREATE TABLE completed_catalogs(catalog TEXT PRIMARY KEY,fingerprint TEXT,records INTEGER);
        """)
        self.journal = sqlite3.connect(self.work / "parallel_batches.sqlite3")
        self.journal.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE jobs(family TEXT,task_id TEXT,state TEXT,payload TEXT,rows INTEGER,
                bytes INTEGER,disposition TEXT,updated_utc TEXT,PRIMARY KEY(family,task_id));
        """)
        self.ordinals = {"assets": 0, "tables": 0}

    def tearDown(self):
        self.catalog.close()
        self.journal.close()
        self.temporary.cleanup()

    def asset(self, identity, role="original", **values):
        self.ordinals["assets"] += 1
        record = dict(asset_id=identity, source_row=3, role=role, acquired=True, **values)
        self.catalog.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?)",
                             ("assets", self.ordinals["assets"], identity, 3, identity, None, None, json.dumps(record)))

    def table(self, identity, asset, *, schema_complete=True):
        self.ordinals["tables"] += 1
        record = dict(table_id=identity, asset_id=asset, source_row=3, schema_complete=schema_complete)
        self.catalog.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?)",
                             ("tables", self.ordinals["tables"], identity, 3, asset, identity, "schema-" + identity, json.dumps(record)))

    def finish_catalog(self):
        for name, count in self.ordinals.items():
            self.catalog.execute("INSERT OR REPLACE INTO completed_catalogs VALUES (?,?,?)", (name, name + str(count), count))
        self.catalog.commit()

    def job(self, table, state, family="row-03", **metadata):
        payload = dict(task_id=table, state=state, **metadata)
        self.journal.execute("INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?)",
                             (family, table, state, json.dumps(payload), 10, 100, "converted", "2026-12-15T00:00:00Z"))
        self.journal.commit()

    def links(self, records):
        path = self.work / "output-reconciliation.jsonl"
        path.write_text("".join(json.dumps(item) + "\n" for item in records), encoding="utf-8")

    def test_exact_asset_join_deduplicates_attempts_and_retains_missing_work(self):
        for name in "ABCDEFGHIJK":
            self.asset(name, role="documentation" if name in "FH" else "metadata" if name == "G" else "original")
        for table, asset in (("A1", "A"), ("A2", "A"), ("B1", "B"), ("C1", "C"), ("D1", "D"),
                             ("G1", "G"), ("H1", "H"), ("J1", "J"), ("K1", "K")):
            self.table(table, asset)
        self.table("I1", "I", schema_complete=False)
        self.table("orphan", "missing-asset")
        self.table("B1", "B")
        self.asset("B")
        self.finish_catalog()
        self.job("A1", "validated")
        self.job("A2", "held")
        self.job("B1", "validated")
        self.job("B1", "failed", family="row-03-retry")
        self.job("D1", "failed")
        self.job("H1", "validated", adopted_from_family="row-03-private-pilot",
                 output_root="private-staging/kept-pilot", manifest="tables/kept/TABLE.json")
        self.job("not-a-census-table", "validated")
        for table in ("A1", "B1", "C1", "unknown-pilot"):
            self.job(table, "validated", family="row-03-private-pilot")
        self.links([
            {"table_id": "G1", "state": "request_metadata_reference"},
            {"table_id": "J1", "state": "candidate", "output_root": "direct-slice", "manifest": "tables/J/TABLE.json",
             "physical_status": "retained_output_candidate"},
            {"table_id": "J1", "state": "candidate", "output_root": "duplicate", "manifest": "tables/J/TABLE.json",
             "physical_status": "retained_output_candidate"},
        ])
        with mock.patch.object(Path, "read_bytes", side_effect=AssertionError("Payload bytes must not be read")):
            result = coverage.collect_file_coverage(self.work)
        self.assertEqual(result["state"], "measured", result)
        self.assertEqual(result["completed_percent"], 33.33)
        self.assertEqual({name: result["files"][name] for name in ("total", "completed", "partial", "pending", "blocked", "non_data_references")},
                         {"total": 9, "completed": 3, "partial": 1, "pending": 2, "blocked": 3, "non_data_references": 2})
        self.assertEqual(result["files"]["without_table_entries"], 1)
        self.assertEqual(result["files"]["missing_reader_or_table_mapping"], 2)
        self.assertEqual(result["files"]["partial_with_blocked_tables"], 1)
        self.assertEqual(result["journal"]["ignored_pilot_rows"], 4)
        self.assertEqual(result["tables"]["adopted_outputs"], 1)
        self.assertEqual(result["tables"]["direct_output_links"], 1)
        self.assertEqual(result["tables"]["without_matching_asset"], 1)
        self.assertEqual(result["tables"]["completed_journal_ids_outside_catalog"], 1)
        self.assertEqual(result["catalog"]["duplicate_asset_records"], 1)
        self.assertEqual(result["catalog"]["duplicate_table_records"], 1)
        with sqlite3.connect(self.work / result["worklist_path"]) as cache:
            self.assertEqual(cache.execute("SELECT state,completed_tables,required_tables FROM assets WHERE asset_id='A'").fetchone(), ("partial", 1, 2))
            self.assertEqual(cache.execute("SELECT state FROM assets WHERE asset_id='C'").fetchone()[0], "pending")

    def test_existing_census_is_used_without_requiring_batch_jobs(self):
        self.asset("waiting")
        self.table("waiting-table", "waiting")
        self.asset("notice", role="documentation")
        self.asset("reader-needed")
        self.finish_catalog()
        result = coverage.collect_file_coverage(self.work)
        self.assertEqual(result["files"]["total"], 2)
        self.assertEqual(result["files"]["pending"], 1)
        self.assertEqual(result["files"]["blocked"], 1)
        self.assertEqual(result["files"]["non_data_references"], 1)
        self.assertEqual(result["completed_percent"], 0)

    def test_census_gaps_reach_repairs_without_repeating_journal_or_runnable_work(self):
        for name in ("reader", "runnable", "journaled", "reference", "unmapped"):
            self.asset(name)
        self.asset("documentation", role="documentation")
        self.table("reader-table", "reader", schema_complete=False)
        self.table("runnable-table", "runnable")
        self.table("failed-table", "journaled", schema_complete=False)
        self.table("reference-table", "reference", schema_complete=False)
        self.table("orphan-table", "missing-asset")
        self.finish_catalog()
        self.job("failed-table", "held")
        self.links([{"table_id": "reference-table", "state": "non_data_reference"}])
        coverage.collect_file_coverage(self.work)
        with mock.patch.object(Path, "read_bytes", side_effect=AssertionError("Do not read source payloads")):
            active = coverage.census_repair_candidates(self.work)
            drained = coverage.census_repair_candidates(self.work, include_unadmitted=True)
        active_tables = {identity for item in active for identity in item["census_table_ids"]}
        self.assertEqual(active_tables, {"reader-table", "orphan-table"})
        self.assertEqual({identity for item in active for identity in item["census_asset_ids"]},
                         {"reader", "missing-asset", "unmapped"})
        self.assertEqual({identity for item in drained for identity in item["census_table_ids"]},
                         active_tables | {"runnable-table"})
        self.assertTrue(all(not item["original_jobs"] for item in drained))

    def test_missing_table_on_multi_table_file_cannot_count_as_completed(self):
        self.asset("multi")
        self.table("first", "multi")
        self.table("unplanned", "multi")
        self.finish_catalog()
        self.job("first", "validated")
        result = coverage.collect_file_coverage(self.work)
        self.assertEqual(result["files"]["partial"], 1)
        self.assertEqual(result["files"]["completed"], 0)
        self.assertEqual(result["tables"]["pending"], 1)

    def test_cache_survives_calls_and_updates_only_affected_file_after_wal_change(self):
        for name in ("first", "second"):
            self.asset(name)
            self.table(name + "-table", name)
        self.finish_catalog()
        first = coverage.collect_file_coverage(self.work)
        with mock.patch.object(coverage, "_refresh_catalog", side_effect=AssertionError("Frozen catalog must be reused")), \
             mock.patch.object(coverage, "_refresh_journal", wraps=coverage._refresh_journal) as refresh_journal:
            self.assertEqual(coverage.collect_file_coverage(self.work)["cache_state"], "unchanged")
            self.assertEqual(refresh_journal.call_count, 0)
            self.job("first-table", "validated")
            deferred = coverage.collect_file_coverage(self.work, refresh_interval_seconds=3600)
            self.assertEqual(deferred["cache_state"], "deferred")
            self.assertEqual(deferred["as_of"], first["as_of"])
            changed = coverage.collect_file_coverage(self.work, force=True)
            self.assertEqual(changed["files"]["completed"], 1)
            self.assertEqual(changed["refreshed_files"], 1)
            self.assertEqual(refresh_journal.call_count, 1)
            self.assertEqual(coverage.collect_file_coverage(self.work)["cache_state"], "unchanged")

    def test_catalog_generation_refresh_adds_unplanned_files_to_denominator(self):
        self.asset("first")
        self.table("first-table", "first")
        self.finish_catalog()
        self.job("first-table", "validated")
        self.assertEqual(coverage.collect_file_coverage(self.work)["completed_percent"], 100)
        self.asset("newly-indexed")
        self.table("newly-indexed-table", "newly-indexed")
        self.finish_catalog()
        result = coverage.collect_file_coverage(self.work, force=True)
        self.assertEqual(result["completed_percent"], 50)
        self.assertEqual(result["files"]["pending"], 1)

    def test_metadata_failure_retains_marked_stale_measurement(self):
        self.asset("first")
        self.table("first-table", "first")
        self.finish_catalog()
        before = coverage.collect_file_coverage(self.work)
        (self.work / "output-reconciliation.jsonl").write_text('{"incomplete":', encoding="utf-8")
        after = coverage.collect_file_coverage(self.work, force=True)
        self.assertEqual(after["state"], "stale")
        self.assertEqual(after["as_of"], before["as_of"])
        self.assertIn("metadata refresh failed", after["issue"])

    def test_reference_only_table_and_later_adoption_have_distinct_states(self):
        self.asset("reference", role="metadata")
        self.table("reference-table", "reference")
        self.finish_catalog()
        self.links([{"table_id": "reference-table", "state": "archive_metadata_reference"}])
        first = coverage.collect_file_coverage(self.work)
        self.assertIsNone(first["completed_percent"])
        self.assertEqual(first["files"]["non_data_references"], 1)
        self.job("reference-table", "validated", association_receipt="kept/association.json")
        after = coverage.collect_file_coverage(self.work, force=True)
        self.assertEqual(after["completed_percent"], 100)
        self.assertEqual(after["files"]["non_data_references"], 0)

    def test_unfinished_existing_catalog_returns_unavailable_without_claiming_zero(self):
        self.asset("first")
        self.catalog.commit()
        result = coverage.collect_file_coverage(self.work)
        self.assertEqual(result["state"], "unavailable")
        self.assertIsNone(result["completed_percent"])
        self.assertIn("still being prepared", result["issue"])

    def test_conflicting_table_asset_binding_cannot_complete_either_file(self):
        for name in ("first", "second"):
            self.asset(name)
            self.table(name + "-table", name)
            self.table("conflicting-table", name)
            self.job(name + "-table", "validated")
        self.finish_catalog()
        result = coverage.collect_file_coverage(self.work)
        self.assertEqual(result["files"]["completed"], 0)
        self.assertEqual(result["files"]["partial"], 2)
        self.assertEqual(result["tables"]["conflicting_asset_ids"], 1)
        self.assertEqual(result["tables"]["without_matching_asset"], 1)


if __name__ == "__main__":
    unittest.main()
