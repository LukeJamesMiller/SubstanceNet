"""Deterministic TAR offset reconstruction, I/O fences and corruption tests."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import pyarrow as pa
import pyarrow.parquet as pq

from substancenet_reader.read_master import MEMBER_COLUMNS, MasterIntegrityError
from substancenet_reader.remote_members import RemoteMembers, READ_BUFFER_BYTES

DATA_ARCHIVE = "row-02-part-0001.tar"
MANIFEST_ARCHIVE = "manifests-0001.tar"


class MockTransport:
    """Serves only the exact requested byte ranges; records every read."""

    def __init__(self, volumes):
        self.volumes = volumes
        self.files = {name: {"bytes": len(payload)} for name, payload in volumes.items()}
        self.requests = []
        self.short_read = False

    def read_range(self, archive, start, length):
        self.requests.append((archive, start, length))
        assert start >= 0 and length > 0 and start + length <= len(self.volumes[archive])
        result = self.volumes[archive][start:start + length]
        return result[:-1] if self.short_read else result


def archive_bytes(members):
    """Use the original packer's GNU header and default 10KiB padding."""
    output = io.BytesIO()
    with tarfile.open(fileobj=output, format=tarfile.GNU_FORMAT, mode="w") as archive:
        for name, data in members:
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(data), 0o600, 0
            archive.addfile(info, io.BytesIO(data))
    return output.getvalue()


class RemoteMembersTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.table = pa.table({"value": [3, 5, 8]})
        output = io.BytesIO()
        pq.write_table(self.table, output)
        payload = output.getvalue()

        self.n1, self.alt, self.n2 = "1" * 64, "2" * 64, "3" * 64
        self.manifests = [
            (self.n1, b"manifest one"),
            (self.alt, b"alternate manifest"),
            (self.n2, b"manifest two"),
        ]
        self.canonical = [
            (self.n1, 1, b"X" * (2 * READ_BUFFER_BYTES + 113)),
            (self.n1, 2, payload),
            (self.n2, 1, b"third payload"),
        ]
        self.rows = []

        def row(namespace, table_id, alternate, physical_namespace, number, data):
            return dict(zip(MEMBER_COLUMNS, (
                "2", table_id, namespace, "doc", alternate, 3,
                MANIFEST_ARCHIVE, f"manifests/{namespace}.json",
                number, DATA_ARCHIVE, f"data/{physical_namespace}-{number:05d}.parquet",
                len(data), hashlib.sha256(data).hexdigest(),
            )))

        for namespace, number, data in self.canonical[:2]:
            self.rows.append(row(namespace, "table-A", 0, namespace, number, data))
        for _, number, data in self.canonical[:2]:
            self.rows.append(row(self.alt, "table-A", 1, self.n1, number, data))
        self.rows.append(row(self.n2, "table-B", 0, self.n2, 1, self.canonical[2][2]))
        self.write_csv()

        with sqlite3.connect(self.root / "source-documents.sqlite3") as db:
            for relation in ("tables", "alternate_namespaces"):
                db.execute(f"CREATE TABLE {relation}(record_namespace TEXT, table_id TEXT, payload TEXT)")
            for namespace, manifest in self.manifests:
                relation = "alternate_namespaces" if namespace == self.alt else "tables"
                table = "table-B" if namespace == self.n2 else "table-A"
                database_payload = json.dumps({"manifest_signature": [0, 0, len(manifest), 0]})
                db.execute(f"INSERT INTO {relation} VALUES (?, ?, ?)", (namespace, table, database_payload))
        self.transport = MockTransport({
            DATA_ARCHIVE: archive_bytes(
                [(f"data/{namespace}-{number:05d}.parquet", data)
                 for namespace, number, data in self.canonical]),
            MANIFEST_ARCHIVE: archive_bytes(
                [(f"manifests/{namespace}.json", manifest) for namespace, manifest in self.manifests]),
        })
        self.remote = RemoteMembers(self.root, self.transport)

    def write_csv(self):
        with (self.root / "members.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=MEMBER_COLUMNS)
            writer.writeheader()
            writer.writerows(self.rows)

    def test_offset_after_large_preceding_member_and_pyarrow(self):
        member = f"data/{self.n1}-00002.parquet"
        with self.remote.member_stream(DATA_ARCHIVE, member) as stream:
            self.assertEqual(stream.seek(0, 2), len(self.canonical[1][2]))
            stream.seek(0)
            self.assertEqual(pq.read_table(stream).to_pydict(), self.table.to_pydict())
        self.assertEqual(self.transport.requests[0][2], 512 + len(self.canonical[1][2]))
        start = self.transport.requests[0][1]
        self.assertGreater(start, READ_BUFFER_BYTES * 2)
        self.assertEqual(len(self.transport.requests), 1)
        self.assertLess(sum(n for _, _, n in self.transport.requests), 20_000)

    def test_alternate_manifest_order_and_canonical_member_not_duplicated(self):
        for namespace, manifest in self.manifests:
            with self.remote.member_stream(MANIFEST_ARCHIVE, f"manifests/{namespace}.json") as stream:
                self.assertEqual(stream.read(), manifest)
        with self.remote.member_stream(DATA_ARCHIVE, f"data/{self.n2}-00001.parquet") as stream:
            self.assertEqual(stream.read(), self.canonical[-1][2])
        manifest_headers = [start for archive, start, n in self.transport.requests
                            if archive == MANIFEST_ARCHIVE and n > 512]
        self.assertEqual(manifest_headers, [0, 1024, 2048])

    def test_seek_and_bounded_transport(self):
        with self.remote.member_stream(DATA_ARCHIVE, f"data/{self.n1}-00001.parquet") as stream:
            stream.seek(-5, io.SEEK_END)
            self.assertEqual(stream.read(30), b"XXXXX")
            self.assertEqual(stream.read(1), b"")
            stream.seek(0)
            self.assertEqual(stream.read(), self.canonical[0][2])
        self.assertTrue(all(n <= READ_BUFFER_BYTES for _, _, n in self.transport.requests))
        self.assertTrue(all(start + n <= len(self.canonical[0][2]) + 512
                            for _, start, n in self.transport.requests))
        self.assertEqual(self.transport.requests[0], (DATA_ARCHIVE, 0, 512))

    def test_small_payload_reused_across_member_streams_and_close_clears_cache(self):
        name = f"manifests/{self.alt}.json"
        for _ in range(3):
            with self.remote.member_stream(MANIFEST_ARCHIVE, name) as stream:
                self.assertEqual(stream.read(), self.manifests[1][1])
                self.assertFalse(stream.writable())
        self.assertEqual(self.transport.requests,
                         [(MANIFEST_ARCHIVE, 1024, 512 + len(self.manifests[1][1]))])
        self.remote.close()
        with self.remote.member_stream(MANIFEST_ARCHIVE, name) as stream:
            self.assertEqual(stream.read(), self.manifests[1][1])
        self.assertEqual(len(self.transport.requests), 2)

    def test_small_cache_least_recently_used_entry_bound(self):
        def fetch(namespace):
            with self.remote.member_stream(MANIFEST_ARCHIVE, f"manifests/{namespace}.json") as stream:
                stream.read()

        with patch("substancenet_reader.remote_members.SMALL_MEMBER_CACHE_ENTRIES", 2):
            fetch(self.n1)
            fetch(self.alt)
            fetch(self.n1)  # Make n1 the most recently used of the first two.
            fetch(self.n2)  # Evict the alternate manifest.
            fetch(self.n1)
            self.assertEqual(len(self.transport.requests), 3)
            fetch(self.alt)
            self.assertEqual(len(self.transport.requests), 4)

    def test_small_cache_byte_bound(self):
        def fetch(namespace):
            with self.remote.member_stream(MANIFEST_ARCHIVE, f"manifests/{namespace}.json") as stream:
                stream.read()

        with patch("substancenet_reader.remote_members.SMALL_MEMBER_CACHE_BYTES", 25):
            fetch(self.n1)
            fetch(self.alt)
            fetch(self.alt)
            self.assertEqual(len(self.transport.requests), 2)
            fetch(self.n1)
            self.assertEqual(len(self.transport.requests), 3)

    def test_small_bad_header_rejected_and_not_cached(self):
        correct = self.transport.volumes[MANIFEST_ARCHIVE]
        volume = bytearray(correct)
        volume[0] ^= 1
        self.transport.volumes[MANIFEST_ARCHIVE] = bytes(volume)
        name = f"manifests/{self.n1}.json"
        with self.assertRaisesRegex(MasterIntegrityError, "header differs"):
            with self.remote.member_stream(MANIFEST_ARCHIVE, name):
                pass
        self.transport.volumes[MANIFEST_ARCHIVE] = correct
        with self.remote.member_stream(MANIFEST_ARCHIVE, name) as stream:
            self.assertEqual(stream.read(), self.manifests[0][1])
        self.assertEqual(len(self.transport.requests), 2)

    def test_reconstructed_size_mismatch_stops_before_network(self):
        self.transport.files[DATA_ARCHIVE]["bytes"] += 512
        with self.assertRaisesRegex(MasterIntegrityError, "TAR size"):
            with self.remote.member_stream(DATA_ARCHIVE, f"data/{self.n2}-00001.parquet"):
                pass
        self.assertEqual(self.transport.requests, [])

    def test_wrong_remote_header_rejected(self):
        volume = bytearray(self.transport.volumes[DATA_ARCHIVE])
        volume[0] ^= 1
        self.transport.volumes[DATA_ARCHIVE] = bytes(volume)
        with self.assertRaisesRegex(MasterIntegrityError, "header differs"):
            with self.remote.member_stream(DATA_ARCHIVE, f"data/{self.n1}-00001.parquet"):
                pass
        self.assertEqual(len(self.transport.requests), 1)

    def test_remote_short_read_rejected(self):
        self.transport.short_read = True
        with self.assertRaisesRegex(MasterIntegrityError, "Short or invalid"):
            with self.remote.member_stream(DATA_ARCHIVE, f"data/{self.n1}-00001.parquet"):
                pass

    def test_alternate_invalid_reference_rejected(self):
        self.rows[2]["size_bytes"] = int(self.rows[2]["size_bytes"]) - 1
        self.write_csv()
        with self.assertRaisesRegex(MasterIntegrityError, "Alternate member"):
            with self.remote.member_stream(DATA_ARCHIVE, f"data/{self.n2}-00001.parquet"):
                pass

    def test_missing_volume_and_invalid_path(self):
        del self.transport.files[DATA_ARCHIVE]
        self.assertFalse(self.remote.has_archive(DATA_ARCHIVE))
        with self.assertRaises(FileNotFoundError):
            with self.remote.member_stream(DATA_ARCHIVE, f"data/{self.n1}-00001.parquet"):
                pass
        with self.assertRaises(MasterIntegrityError):
            self.remote.has_archive("../" + DATA_ARCHIVE)


if __name__ == "__main__":
    unittest.main()
