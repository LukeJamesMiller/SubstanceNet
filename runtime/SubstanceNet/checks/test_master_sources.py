"""Real retained tables trace through one private companion across families."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_master_catalog import EVIDENCE_REVISION
from substancenet_master_data import MasterDataError, MasterInterface, RECORD_ID_COLUMN, build_table
from substancenet_master_lehd_source_pairs import LehdSourcePair
from substancenet_master_sources import MasterSourceInterface, build_source_document_map, verify_master_product


@unittest.skipUnless(importlib.util.find_spec("pyarrow"), "Use the pinned master test dependency")
class SourceDocumentTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="synthetic-master-sources-")
        self.work = Path(self.temporary.name)
        (self.work / "inputs").mkdir()
        (self.work / "inputs/input_inventory.json").write_text(json.dumps({"evidence_revision": EVIDENCE_REVISION}), encoding="utf-8")
        self.catalog = sqlite3.connect(self.work / "inputs/catalog.sqlite3")
        self.catalog.executescript("""
            CREATE TABLE records(catalog TEXT,ordinal INTEGER,identity TEXT,source_row INTEGER,
                asset_id TEXT,table_id TEXT,schema_id TEXT,payload TEXT,PRIMARY KEY(catalog,ordinal));
            CREATE INDEX records_catalog ON records(catalog);
            CREATE TABLE completed_catalogs(catalog TEXT PRIMARY KEY,fingerprint TEXT,records INTEGER);
        """)
        self.journal = sqlite3.connect(self.work / "parallel_batches.sqlite3")
        self.journal.execute("CREATE TABLE jobs(family TEXT,task_id TEXT,state TEXT,payload TEXT,rows INTEGER,bytes INTEGER,disposition TEXT,updated_utc TEXT,PRIMARY KEY(family,task_id))")
        self.outputs, self.paths, self.input_paths = [], [], []
        for number in (3, 4):
            asset_id, task_id = f"row-{number}-asset", f"row-{number}-table"
            source = self.work / "inputs" / f"original-{number}.csv"
            source.write_text(f"code,value\n001,{number}\n001,{number}\n", encoding="utf-8")
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            asset = {"asset_id": asset_id, "source_row": number, "role": "original", "acquired": True,
                     "logical_original": True, "path": str(source), "sha256": digest, "size_bytes": source.stat().st_size}
            table = {"table_id": task_id, "source_row": number, "asset_id": asset_id,
                     "schema_id": task_id + "-schema", "schema_complete": True}
            for catalog, identity, payload in (("assets", asset_id, asset), ("tables", task_id, table)):
                self.catalog.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?)", (catalog, number, identity,
                    number, asset_id, task_id if catalog == "tables" else None, table["schema_id"] if catalog == "tables" else None, json.dumps(payload)))
            descriptor = {"source_row": number, "source_occurrence_id": asset_id, "table_id": task_id,
                "schema_id": table["schema_id"], "artifact": {"asset_id": asset_id, "path": str(source),
                    "sha256": digest, "size_bytes": asset["size_bytes"],
                    "source_path": f"snapshots/first-2025-12/row_{number:02d}/source.csv"},
                "reader": {"format": "csv", "encoding": "utf-8", "delimiter": ",", "header_records": 1},
                "native_table": {"kind": "whole_file", "name": source.name},
                "fields": [{"field_id": task_id + "-code", "native_name": "code", "native_position": 1},
                           {"field_id": task_id + "-value", "native_name": "value", "native_position": 2}],
                "lineage": {"level": "direct_record_field"},
                "metadata": {"census_table": table, "source_provenance": {"census_asset": asset,
                    "source_role": "original", "logical_original": True, "retained_source_reference": "frozen-reference"}}}
            output_root = (f"row-{number}-batch" if number == 3 else "private-staging/retained-private-pilot")
            output = build_table(descriptor, self.work / output_root)
            self.outputs.append(output)
            self.paths.append(output_root)
            self.input_paths.append(source)
            payload = {"task_id": task_id, "state": "validated", "output_root": output_root,
                       "manifest": output["manifest_path"], "build_fingerprint": output["build_fingerprint"]}
            if number == 4:
                payload["adopted_from_family"] = "row-4-private-pilot"
            self.journal.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?)", (f"row-{number}", task_id,
                "validated", json.dumps(payload), output["row_count"], 100, "converted", "2026-12-15T00:00:00Z"))
        for name in ("assets", "tables"):
            self.catalog.execute("INSERT INTO completed_catalogs VALUES (?,?,?)", (name, "synthetic-" + name, 2))
        self.catalog.commit()
        self.journal.commit()

    def tearDown(self):
        self.catalog.close()
        self.journal.close()
        self.temporary.cleanup()

    def _lehd_fixture(self, *, relink_state="validated"):
        import pyarrow as arrow
        import pyarrow.parquet as parquet

        task, relink_task, asset_id = "row-56-table-test", "row-56-test-JT00", "row-56-asset-test"
        schema = task + "-schema"
        payload = self.work / "inputs" / "aggregate.parquet"
        parquet.write_table(arrow.table({"county": ["001", "002"], "S000": [7, None]}), payload)
        digest = hashlib.sha256(payload.read_bytes()).hexdigest()
        asset = {"asset_id": asset_id, "source_row": 56, "role": "derived", "acquired": True,
                 "logical_original": False, "path": str(payload), "sha256": digest, "size_bytes": payload.stat().st_size}
        table = {"table_id": task, "source_row": 56, "asset_id": asset_id, "schema_id": schema, "schema_complete": True}
        for catalog, identity, item in (("assets", asset_id, asset), ("tables", task, table)):
            self.catalog.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?)",
                                 (catalog, 56, identity, 56, asset_id, task, schema, json.dumps(item)))
            self.catalog.execute("UPDATE completed_catalogs SET records=3 WHERE catalog=?", (catalog,))
        self.catalog.commit()
        descriptor = {"source_row": 56, "source_occurrence_id": asset_id, "schema_id": schema, "table_id": task,
                      "artifact": {"asset_id": asset_id, "path": str(payload), "sha256": digest,
                                   "source_path": "snapshots/first-2025-12/row_56/aggregate.parquet",
                                   "size_bytes": payload.stat().st_size},
                      "reader": {"format": "parquet", "adoption_mode": "reference"},
                      "fields": [{"field_id": "generic-county", "native_name": "county", "native_position": 1},
                                 {"field_id": "generic-S000", "native_name": "S000", "native_position": 2}],
                      "lineage": {"level": "direct_record_field"},
                      "metadata": {"census_table": table, "source_provenance": {"census_asset": asset}}}
        historical = copy.deepcopy(descriptor)
        historical["metadata"] = {}
        for field in historical["fields"]:
            field["field_id"] = field["field_id"].replace("generic-", "historical-")
        historical["lineage"] = {"level": "input_tables_and_transformation", "transformation": {
            "transformation_id": "retained-test-sum", "inputs": [{"artifact_id": "state-flow", "sha256": "a" * 64,
                                                                "table_id": "retained-state-table"}],
            "operation": {"sum": {"S000": "S000"}}, "grouping_keys": ["county"], "configuration": {"job_type": "JT00"},
            "known_gaps": ["Test missing historical executable"]}}
        generic, aggregate = [build_table(spec, self.work / root) for spec, root in
                              ((descriptor, "row-56-parquet-batch"), (historical, "vertical-aggregate"))]
        for family, job, root, state, output in (
            ("row-56-parquet", task, "row-56-parquet-batch", "validated", generic),
            ("lehd", relink_task, "vertical-aggregate", relink_state, aggregate),
        ):
            event = {"manifest": output["manifest_path"], "output_root": root,
                     "build_fingerprint": output["build_fingerprint"], "request_fingerprint": output["request_fingerprint"]}
            self.journal.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?)", (family, job, state, json.dumps(event),
                                output["row_count"], 100, "reused_parquet", "now"))
        self.journal.commit()
        aggregate_path = self.work / "vertical-aggregate" / aggregate["manifest_path"]
        generic_path = self.work / "row-56-parquet-batch" / generic["manifest_path"]
        binding = LehdSourcePair(relink_task, aggregate["request_fingerprint"], aggregate["row_count"],
                                 aggregate["manifest_path"], hashlib.sha256(aggregate_path.read_bytes()).hexdigest(),
                                 generic["manifest_path"], hashlib.sha256(generic_path.read_bytes()).hexdigest())
        return task, binding, generic, aggregate, aggregate_path

    @staticmethod
    def _first_record(output):
        identity = output["record_identity"]
        return f"snmr-v1:{identity['namespace']}:{identity['first_native_ordinal']}"

    def test_exact_lehd_pair_prefers_aggregate_scan_and_retains_both_namespace_lookups(self):
        task, binding, generic, aggregate, _ = self._lehd_fixture()
        with patch("substancenet_master_sources.LEHD_SOURCE_PAIRS", {task: binding}):
            result = build_source_document_map(self.work)
            self.assertEqual(build_source_document_map(self.work)["cache_state"], "unchanged")
            verified = verify_master_product(self.work)
        self.assertEqual(result["state"], "prepared", result)
        self.assertEqual(verified["state"], "master_ready", verified)
        self.assertEqual({key: result["counts"][key] for key in ("tables", "data_files", "documents", "alternate_namespaces")},
                         {"tables": 3, "data_files": 3, "documents": 3, "alternate_namespaces": 1})
        locators = [json.loads(line) for line in (self.work / result["locators"]).read_text().splitlines()]
        self.assertEqual([row["record_namespace"] for row in locators if row["table_id"] == task],
                         [aggregate["record_identity"]["namespace"]])
        interface = MasterSourceInterface(self.work / result["manifest"])
        for identifier in (task, generic["master_table_id"]):
            rows = [row for batch in interface.scan(identifier, columns=["S000"]) for row in batch.to_pylist()]
            self.assertEqual([row["S000"] for row in rows], [7, None])
            self.assertEqual(rows[0][RECORD_ID_COLUMN], self._first_record(aggregate))
        old = interface.trace(self._first_record(aggregate), "historical-S000")
        direct = interface.trace(self._first_record(generic), "generic-S000")
        self.assertEqual(old["transformation"]["inputs"][0]["table_id"], "retained-state-table")
        self.assertIn("transformation.code_commit is missing", old["lineage_gaps"])
        self.assertNotIn("transformation", direct)
        self.assertEqual(direct["lineage_level"], "direct_record_field")
        self.assertEqual(old["source_document_id"], direct["source_document_id"])
        self.assertEqual(old["source_document"]["role"], "derived")
        with self.assertRaises(MasterDataError):
            interface.trace(self._first_record(generic), "historical-S000")

    def test_lehd_requires_frozen_revision_and_validated_relink(self):
        task, binding, generic, aggregate, _ = self._lehd_fixture(relink_state="held")
        with patch("substancenet_master_sources.LEHD_SOURCE_PAIRS", {task: binding}):
            held = build_source_document_map(self.work)
            self.journal.execute("UPDATE jobs SET state='validated' WHERE family='lehd'")
            self.journal.commit()
            (self.work / "inputs/input_inventory.json").write_text('{"evidence_revision":"different"}')
            other_revision = build_source_document_map(self.work)
        for result in (held, other_revision):
            self.assertEqual(result["state"], "prepared")
            self.assertEqual(result["counts"]["alternate_namespaces"], 0)
        interface = MasterSourceInterface(self.work / other_revision["manifest"])
        self.assertEqual(interface.trace(self._first_record(generic), "S000")["lineage_level"], "direct_record_field")
        with self.assertRaises(MasterDataError):
            interface.trace(self._first_record(aggregate), "S000")

    def test_exact_lehd_manifest_mutation_rebuilds_to_generic_fallback(self):
        task, binding, generic, _, aggregate_path = self._lehd_fixture()
        with patch("substancenet_master_sources.LEHD_SOURCE_PAIRS", {task: binding}):
            self.assertEqual(build_source_document_map(self.work)["counts"]["alternate_namespaces"], 1)
            aggregate_path.write_bytes(aggregate_path.read_bytes() + b" ")
            result = build_source_document_map(self.work)
        self.assertEqual(result["state"], "prepared")
        self.assertEqual(result["counts"]["alternate_namespaces"], 0)
        self.assertEqual(result["counts"]["tables"], 3)
        self.assertEqual(result["counts"]["unresolved_tables"], 0)
        interface = MasterSourceInterface(self.work / result["manifest"])
        self.assertEqual(interface.trace(self._first_record(generic), "S000")["lineage_level"], "direct_record_field")

    def test_old_version_source_map_remains_readable(self):
        result = build_source_document_map(self.work)
        entrypoint = self.work / result["manifest"]
        metadata = json.loads(entrypoint.read_text())
        metadata["version"] = 1
        entrypoint.write_text(json.dumps(metadata))
        with sqlite3.connect(self.work / result["index"]) as index:
            index.execute("DROP TABLE alternate_namespaces")
        interface = MasterSourceInterface(entrypoint)
        self.assertEqual(interface.trace(self._first_record(self.outputs[0]), "value")["lineage_level"], "direct_record_field")
        self.assertEqual(build_source_document_map(self.work)["cache_state"], "refreshed")

    def test_two_family_native_rows_resolve_exact_documents_without_payload_reads(self):
        rows = []
        for root, output in zip(self.paths, self.outputs):
            rows.append([row for batch in MasterInterface(self.work / root).scan(output["master_table_id"]) for row in batch.to_pylist()])
        data_paths = {self.work / root / item["relative_path"] for root, output in zip(self.paths, self.outputs) for item in output["data_files"]}
        real_open = Path.open
        def forbid_payload(path, *args, **kwargs):
            if path in data_paths or path in self.input_paths:
                raise AssertionError("Companion generation or tracing reopened a data payload")
            return real_open(path, *args, **kwargs)
        with patch.object(Path, "open", forbid_payload):
            result = build_source_document_map(self.work)
            self.assertEqual(result["counts"]["tables"], 2)
            self.assertEqual(result["counts"]["documents"], 2)
            self.assertEqual(result["state"], "prepared")
            interface = MasterSourceInterface(self.work / result["manifest"])
            traces = [interface.trace(family_rows[1][RECORD_ID_COLUMN], "value") for family_rows in rows]
            self.assertNotEqual(traces[0]["source_document_id"], traces[1]["source_document_id"])
            for number, trace in zip((3, 4), traces):
                self.assertEqual(trace["native_selector"]["native_record_ordinal"], 3)
                self.assertEqual(trace["source_document"]["census_asset_id"], f"row-{number}-asset")
                self.assertEqual(trace["source_document"]["artifact"]["source_path"], f"snapshots/first-2025-12/row_{number:02d}/source.csv")
                self.assertTrue(trace["source_document"]["logical_original"])
            with patch.object(MasterSourceInterface, "trace", side_effect=AssertionError("Completion must not independently trace source links")), \
                 patch.object(MasterSourceInterface, "scan", side_effect=AssertionError("Completion must not read Parquet")):
                verified = verify_master_product(self.work)
        self.assertEqual(verified["state"], "master_ready", verified)
        self.assertEqual(verified["native_trace_roots_demonstrated"], 0)
        self.assertFalse(verified["public_release_ready"])
        self.assertFalse(verified["originals_package_assembled"])
        self.assertEqual(os.stat(self.work / result["documents"]).st_mode & 0o777, 0o600)
        self.assertEqual(build_source_document_map(self.work)["cache_state"], "unchanged")
        scanned = [row for batch in interface.scan("row-4-table") for row in batch.to_pylist()]
        self.assertEqual(scanned, rows[1])

    def test_unplanned_census_file_blocks_product_ready_but_map_remains_useful(self):
        asset = {"asset_id": "waiting", "source_row": 5, "role": "original", "acquired": True}
        self.catalog.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?)", ("assets", 5, "waiting", 5, "waiting", None, None, json.dumps(asset)))
        self.catalog.execute("UPDATE completed_catalogs SET records=3,fingerprint='new-assets' WHERE catalog='assets'")
        self.catalog.commit()
        result = verify_master_product(self.work)
        self.assertEqual(result["state"], "incomplete")
        self.assertEqual(result["counts"]["tables"], 2)
        self.assertEqual(result["file_coverage"]["blocked"], 1)

    def test_missing_parquet_is_detected_without_clearing_retained_receipts(self):
        build_source_document_map(self.work)
        payload = self.work / self.paths[0] / self.outputs[0]["data_files"][0]["relative_path"]
        payload.unlink()
        result = verify_master_product(self.work)
        self.assertEqual(result["state"], "incomplete")
        self.assertEqual(result["unavailable_members"], 1)
        self.assertEqual(self.journal.execute("SELECT COUNT(*) FROM jobs WHERE state='validated'").fetchone()[0], 2)

    def test_wrong_census_asset_cannot_create_source_link_and_private_pilot_is_ignored(self):
        self.catalog.execute("UPDATE records SET asset_id='wrong-asset' WHERE catalog='tables' AND identity='row-3-table'")
        self.catalog.commit()
        payload = {"manifest": self.outputs[0]["manifest_path"], "output_root": self.paths[0]}
        self.journal.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?)", ("row-extra-private-pilot", "not-in-census", "validated", json.dumps(payload), 2, 100, "converted", "now"))
        self.journal.commit()
        result = build_source_document_map(self.work)
        self.assertEqual(result["state"], "partial")
        self.assertEqual(result["counts"]["tables"], 1)
        self.assertEqual(result["counts"]["unresolved_tables"], 1)
        self.assertEqual(result["counts"]["ignored_outside_catalog"], 0)

    def test_existing_reconciled_direct_output_is_joined_once_without_canonical_job(self):
        self.journal.execute("DELETE FROM jobs WHERE task_id='row-4-table'")
        self.journal.commit()
        item = {"table_id": "row-4-table", "state": "candidate", "physical_status": "retained_output_candidate",
                "output_root": self.paths[1], "manifest": self.paths[1] + "/" + self.outputs[1]["manifest_path"],
                "fingerprint": self.outputs[1]["build_fingerprint"]}
        (self.work / "output-reconciliation.jsonl").write_text((json.dumps(item) + "\n") * 2, encoding="utf-8")
        result = verify_master_product(self.work)
        self.assertEqual(result["state"], "master_ready", result)
        self.assertEqual(result["counts"]["tables"], 2)
        self.assertEqual(result["counts"]["documents"], 2)

    def test_inconsistent_native_namespace_is_rejected_without_payload_reads(self):
        manifest = self.work / self.paths[0] / self.outputs[0]["manifest_path"]
        changed = json.loads(manifest.read_text(encoding="utf-8"))
        changed["descriptor"]["source_occurrence_id"] = "changed-occurrence-with-old-namespace"
        manifest.write_text(json.dumps(changed), encoding="utf-8")
        result = build_source_document_map(self.work)
        self.assertEqual(result["state"], "partial")
        self.assertEqual(result["counts"]["tables"], 1)
        issues = (self.work / result["unresolved"]).read_text(encoding="utf-8")
        self.assertIn("record identity does not match", issues)


if __name__ == "__main__":
    unittest.main()
