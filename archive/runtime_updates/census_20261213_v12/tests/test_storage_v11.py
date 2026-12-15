"""Durable immutable references must retain evidence without recopying it."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_census_cleanup import inspect_runtime_catalogs
from substancenet_census_storage import (
    DiskSequence, SQLiteStore, _read_reference, materialize,
    read_source_receipt, stream_json, write_source_receipt,
)


class ImmutableReceiptTests(unittest.TestCase):
    def base_catalog(self, root, count=2000):
        path = root / ("inventory.catalog-" + "a" * 32 + ".sqlite")
        store = SQLiteStore(path)
        candidates = store.sequence("candidate-locations")
        candidates.extend(f"retained/location-{index}" for index in range(count))
        root_record = store.mapping("record")
        root_record.update({"row": 47, "candidate_locations": candidates,
                            "small": {"nested": {"values": ["alpha", "beta"]}}})
        store.close()
        readonly = SQLiteStore(path, readonly=True)
        return readonly, readonly.mapping("record")

    def test_writer_never_iterates_unchanged_foreign_candidates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base_store, base = self.base_catalog(root)
            before = hashlib.sha256(base_store.path.read_bytes()).hexdigest()
            candidates = base["candidate_locations"]
            record = {"row": 47, "assets": [{"asset_id": str(index), "candidate_locations": candidates} for index in range(100)],
                      "schemas": [{"schema_id": "retained-schema", "fields": [{"name": "total", "data_type": "integer"}]}]}
            original_iterator = DiskSequence.__iter__

            def guarded(value):
                if value.store.path == candidates.store.path and value.node_id == candidates.node_id:
                    raise AssertionError("Receipt write must not iterate the retained candidate list")
                return original_iterator(value)

            with patch.object(DiskSequence, "__iter__", guarded):
                saved = write_source_receipt(root / "profile.json", {"completed": True}, record)
            self.assertEqual(saved["assets"][0]["candidate_locations"][0], "retained/location-0")
            self.assertEqual(saved["assets"][-1]["candidate_locations"][-1], "retained/location-1999")
            self.assertEqual(saved["assets"][0]["candidate_locations"].store.path, base_store.path)
            self.assertTrue(saved["assets"][0]["candidate_locations"].store.readonly)
            self.assertEqual(saved["schemas"][0]["fields"][0]["data_type"], "integer")
            self.assertEqual(saved.store.connection.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(saved.store.connection.execute("SELECT count(*) FROM nodes WHERE kind='reference'").fetchone()[0], 1)
            stream_json(root / "explicit-export.json", {"candidate_locations": saved["assets"][0]["candidate_locations"]})
            self.assertEqual(len(json.loads((root / "explicit-export.json").read_text())["candidate_locations"]), 2000)
            with self.assertRaises(TypeError):
                saved["assets"][0]["candidate_locations"][0] = "changed"
            saved.close()
            base_store.close()
            self.assertEqual(hashlib.sha256(base_store.path.read_bytes()).hexdigest(), before)

    def test_readonly_roots_and_nested_packed_paths_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store, base = self.base_catalog(root, count=3)
            original_path = store.path
            copied_root = write_source_receipt(root / "inventory.json", {"completed": True}, base)
            self.assertEqual(copied_root.store.path, original_path)
            nested = copied_root["small"]["nested"]
            self.assertTrue(nested._path)
            saved = write_source_receipt(root / "profile.json", {}, {"nested": nested, "values": nested["values"]})
            self.assertEqual(materialize(saved), {"nested": {"values": ["alpha", "beta"]}, "values": ["alpha", "beta"]})
            saved.close()
            copied_root.close()
            store.close()

    def test_second_generation_dependencies_survive_cleanup_and_missing_base_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store, base = self.base_catalog(root, count=3)
            middle_path = root / "profile.json"
            middle = write_source_receipt(middle_path, {}, {"assets": [{"candidate_locations": base["candidate_locations"]}]})
            middle_catalog = middle.store.path
            final_path = root / "synthesize.result.json"
            final = write_source_receipt(final_path, {}, {"retained_assets": middle["assets"]})
            final_catalog = final.store.path
            final.close()
            middle.close()
            middle_path.unlink()
            envelope = json.loads(final_path.read_text())
            dependencies = {item["catalog_file"] for item in envelope["_census_catalog_dependencies"]}
            self.assertEqual(dependencies, {store.path.name, middle_catalog.name})
            inspected = inspect_runtime_catalogs(root)
            self.assertEqual(inspected["state"], "ready")
            self.assertTrue({str(store.path), str(middle_catalog), str(final_catalog)} <= set(inspected["protected_paths"]))
            loaded = read_source_receipt(final_path)["record"]
            self.assertEqual(loaded["retained_assets"][0]["candidate_locations"][-1], "retained/location-2")
            loaded.close()
            store.close()
            store.path.unlink()
            with self.assertRaisesRegex(ValueError, "dependency|dependencies"):
                read_source_receipt(final_path)

    def test_receipt_counts_and_dependency_declarations_are_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store, base = self.base_catalog(root, count=3)
            path = root / "profile.json"
            saved = write_source_receipt(path, {}, {"assets": [{"candidate_locations": base["candidate_locations"]}]})
            saved.close()
            original = json.loads(path.read_text())
            bad_count = json.loads(json.dumps(original))
            bad_count["_census_storage"]["collection_counts"]["assets"] = 2
            stream_json(path, bad_count)
            with self.assertRaisesRegex(ValueError, "count mismatch"):
                read_source_receipt(path)
            missing_dependency = dict(original)
            missing_dependency.pop("_census_catalog_dependencies")
            stream_json(path, missing_dependency)
            with self.assertRaisesRegex(ValueError, "dependencies"):
                read_source_receipt(path)
            store.close()

    def test_mutable_and_temporary_foreign_catalogs_are_copied(self):
        for readonly in (False, True):
            with self.subTest(readonly=readonly), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                temporary = root / "temporary"
                temporary.mkdir()
                writable = SQLiteStore(temporary / "source.sqlite")
                values = writable.sequence("values")
                values.extend(["first", "last"])
                writable.close()
                source = SQLiteStore(writable.path, readonly=readonly)
                values = source.sequence("values")
                saved = write_source_receipt(root / "durable" / "profile.json", {}, {"values": values})
                self.assertEqual(saved.store.dependencies(), set())
                source.close()
                source.path.unlink()
                self.assertEqual(list(saved["values"]), ["first", "last"])
                saved.close()

    def test_reference_root_is_resolved_before_mapping_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store, base = self.base_catalog(root, count=3)
            target = SQLiteStore(root / "root-reference.sqlite")
            target._reference_directory = root
            node = target._new(base)
            target.close()
            handle = _read_reference(root / "manual.json", {"version": 1, "catalog_file": target.path.name,
                "record_node": node, "record_path": [], "collection_counts": {"candidate_locations": 3}},
                [{"version": 1, "catalog_file": store.path.name}])
            self.assertEqual(handle["row"], 47)
            self.assertEqual(handle["candidate_locations"][-1], "retained/location-2")
            handle.close()
            store.close()


if __name__ == "__main__":
    unittest.main()
