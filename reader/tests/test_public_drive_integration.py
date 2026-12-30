"""End-to-end public storage integration without contacting Google."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pyarrow as pa

from substancenet_reader import (
    SubstanceNetMaster, RECORD_ID_COLUMN, DriveRangeError,
)
from test_substancenet_dataset_production import PortableFixture, TABLE_ID, NAMESPACE
from test_remote_members import archive_bytes


class FakePublicTransport:
    def __init__(self, values):
        self.values = values
        self.files = {name: {"id": f"file-{number}", "name": name,
                             "bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
                      for number, (name, value) in enumerate(values.items())}
        self.receipt = {"state": "complete", "verified_files": list(self.files.values())}
        self.downloads, self.ranges, self.closed = [], [], False
        self.fail_ranges = False

    def download_metadata(self, name, dest):
        self.downloads.append(name)
        assert not name.endswith(".tar")
        content = json.dumps(self.receipt).encode() if name == "COMPLETE.json" else self.values[name]
        Path(dest).write_bytes(content)

    def read_range(self, name, start, length):
        if self.fail_ranges:
            raise DriveRangeError("range refused")
        self.ranges.append((name, start, length))
        assert 0 <= start <= start + length <= len(self.values[name])
        return self.values[name][start:start + length]

    def close(self):
        self.closed = True


class PublicDriveIntegrationTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cache = Path(directory.name) / "cache"
        self.local = Path(directory.name) / "source"
        self.table = pa.table({"x": [11, 22]})
        fixture = PortableFixture(self.local, [self.table])
        raw_manifest = json.dumps(fixture.manifest).encode()
        fixture.rows[0]["manifest_member"] = f"manifests/{NAMESPACE}.json"
        fixture.rows[0]["member"] = f"data/{NAMESPACE}-00001.parquet"
        fixture.locator["manifest_signature"] = [0, 0, len(raw_manifest), 0]
        fixture.write_locator()
        fixture.write_csv()
        values = {
            "members.csv": (self.local / "members.csv").read_bytes(),
            "source-documents.sqlite3": (self.local / "source-documents.sqlite3").read_bytes(),
            fixture.rows[0]["manifest_archive"]: archive_bytes([(fixture.rows[0]["manifest_member"], raw_manifest)]),
            fixture.rows[0]["archive"]: archive_bytes([(fixture.rows[0]["member"], fixture.payloads[0])]),
        }
        self.transport = FakePublicTransport(values)

    def test_public_reader_uses_only_metadata_and_requested_ranges(self):
        with patch("substancenet_reader.drive_transport.PublicDriveTransport", return_value=self.transport):
            with SubstanceNetMaster.from_public_drive(cache_dir=self.cache) as master:
                self.assertTrue((master.root / "COMPLETE.json").is_file())
                self.assertEqual(master.list_tables()[0]["table_id"], TABLE_ID)
                self.assertEqual(len(master.required_archives(TABLE_ID, include_manifest=True)), 2)
                self.assertTrue(all(master.has_archive(n) for n in master.required_archives(TABLE_ID)))
                self.assertFalse(list(master.root.glob("*.tar")))
                self.assertEqual(master.schema(TABLE_ID), self.table.schema)
                loaded = master.load(TABLE_ID, include_record_id=True)
                self.assertEqual(loaded.column("x").to_pylist(), [11, 22])
                self.assertEqual(loaded.column(RECORD_ID_COLUMN).to_pylist(),
                                 [f"snmr-v1:{NAMESPACE}:1", f"snmr-v1:{NAMESPACE}:2"])
                self.assertEqual(pa.Table.from_batches(list(master.iter_batches(TABLE_ID))), self.table)
                self.assertEqual(master.manifest(TABLE_ID)["row_count"], 2)
                self.assertEqual(master.trace(f"snmr-v1:{NAMESPACE}:2")["selector"]["native_record_ordinal"], 2)
                self.assertEqual(master.verify(TABLE_ID, include_manifest=True)["verified_members"], 1)
            self.assertTrue(self.transport.closed)
            self.assertEqual(self.transport.downloads, ["COMPLETE.json", "members.csv", "source-documents.sqlite3"])
            self.assertTrue(all(length < self.transport.files[name]["bytes"]
                                for name, _, length in self.transport.ranges))
            with self.assertRaisesRegex(ValueError, "closed"):
                master.list_sources()

    def test_range_probe_failure_precedes_metadata_download(self):
        self.transport.fail_ranges = True
        with patch("substancenet_reader.drive_transport.PublicDriveTransport", return_value=self.transport):
            with self.assertRaises(DriveRangeError):
                SubstanceNetMaster.from_public_drive(cache_dir=self.cache)
        self.assertEqual(self.transport.downloads, [])
        self.assertTrue(self.transport.closed)

    def test_temporary_metadata_is_deleted(self):
        with patch("substancenet_reader.drive_transport.PublicDriveTransport", return_value=self.transport):
            with SubstanceNetMaster.from_public_drive() as master:
                root = master.root
                self.assertTrue(root.exists())
            self.assertFalse(root.exists())


if __name__ == "__main__":
    unittest.main()
