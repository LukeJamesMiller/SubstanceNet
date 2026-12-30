import importlib.util
import json
from pathlib import Path
import os
import tempfile
import unittest

from substancenet_master_map_cleanup import prune_current_source_map, install_into_source_builder

class CleanupTests(unittest.TestCase):
    def test_keep_active_and_unrecognized(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            maps = root / "source-map"
            maps.mkdir()
            a, b, c, d = [maps / (x * 32) for x in "abcd"]
            for p in (a,b,c):
                p.mkdir()
            (a/"source-documents.sqlite3").write_bytes(b"current")
            os.link(a/"source-documents.sqlite3", b/"source-documents.sqlite3")
            (b/"source-documents.csv").write_bytes(b"old")
            (c/"unknown.txt").write_bytes(b"preserve")
            d.symlink_to(c, target_is_directory=True)
            manifest = {"kind":"private_master_source_documents","generation":a.name,"files":{"index":{"path":f"source-map/{a.name}/source-documents.sqlite3"}}}
            (root/"master-entrypoint.json").write_text(json.dumps(manifest))
            result = prune_current_source_map(root)
            self.assertEqual(result["removed_generations"], [b.name])
            self.assertEqual((a/"source-documents.sqlite3").read_bytes(),b"current")
            self.assertTrue(c.exists() and d.is_symlink())
            self.assertEqual(prune_current_source_map(root)["removed_generations"], [])
            (a/"source-documents.sqlite3").unlink()
            (b).mkdir()
            (b/"source-documents.sqlite3").write_bytes(b"old")
            self.assertEqual(prune_current_source_map(root)["removed_generations"], [])
            self.assertTrue(b.exists())

    def test_install_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"builder.py"
            path.write_text('from substancenet_master_catalog import EVIDENCE_REVISION\ndef build(work, entrypoint, manifest):\n    try:\n        if entrypoint.is_file():\n            previous = json.loads(entrypoint.read_text(encoding="utf-8"))\n        _write_json(entrypoint, manifest)\n    finally:\n        pass\n')
            self.assertTrue(install_into_source_builder(path))
            self.assertFalse(install_into_source_builder(path))
            self.assertEqual(path.read_text().count("prune_source_map_generations(work,"),2)

if __name__ == "__main__":
    unittest.main()
