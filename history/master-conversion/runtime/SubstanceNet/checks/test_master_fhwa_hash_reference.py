"""Exercise exact FHWA member references through the existing refresh path."""
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import substancenet_master_reconcile as reconciliation


class FHWAHashReferenceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        inputs = self.work / 'inputs'
        inputs.mkdir()
        self.revision = inputs / 'input_inventory.json'
        self.revision.write_text(json.dumps({'evidence_revision': reconciliation._FHWA_HASH_REVISION}))
        self.catalog = inputs / 'catalog.sqlite3'
        self.receipt = self.work / reconciliation._FHWA_HASH_REFERENCES
        self.inventory = self.work / 'output-reconciliation.jsonl'
        self.journal = self.work / 'parallel_batches.sqlite3'
        self.candidate = dict(table_id='obs', state='candidate', physical_status='retained_output_candidate',
                              output_root='root', manifest='root/obs/TABLE.json')
        self.inventory.write_text(json.dumps(self.candidate) + '\n')
        self.item = dict(table_id='ref', asset_id='zip', schema_id='ref-s', observation_table_id='obs',
                         evidence='snapshots/first-2025-12/row_59/native-2024.05.01-0000000.zip',
                         archive_member='input-hashes.json', archive_sha256='a' * 64, archive_size_bytes=500,
                         member_sha256='b' * 64, member_size_bytes=120, vintage='2024.05.01', input_pages=1)
        path = self.item['evidence']
        with sqlite3.connect(self.catalog) as db:
            db.executescript('''CREATE TABLE records(catalog,identity,source_row,asset_id,schema_id,payload);
                CREATE INDEX records_source ON records(catalog,source_row);
                CREATE INDEX records_identity ON records(catalog,identity);''')
            rows = [
                ('tables', 'ref', 59, 'zip', 'ref-s', dict(format='zip', name='input-hashes.json',
                    archive_member='input-hashes.json', row_count=1, member_uncompressed_size_bytes=120, evidence=[path])),
                ('tables', 'obs', 59, 'zip', 'obs-s', dict(format='zip', archive_member='native-segments.csv', evidence=[path])),
                ('assets', 'zip', 59, None, None, dict(format='zip', evidence_reference=path, sha256='a' * 64, size_bytes=500)),
                ('tables', 'same-name-unlisted', 59, 'zip2', 'other-s', dict(format='zip', name='input-hashes.json',
                    archive_member='input-hashes.json', row_count=1, member_uncompressed_size_bytes=120, evidence=[path])),
            ]
            db.executemany('INSERT INTO records VALUES (?,?,?,?,?,?)',
                           [(*row[:-1], json.dumps(row[-1])) for row in rows])
        with sqlite3.connect(self.journal) as db:
            db.execute('CREATE TABLE jobs (task_id, family, state)')

    def refresh(self, *, tamper=False):
        raw = (json.dumps(self.item) + '\n').encode()
        self.receipt.write_bytes(raw + (b' ' if tamper else b''))
        with patch.multiple(reconciliation, _FHWA_HASH_SHA256=hashlib.sha256(raw).hexdigest(), _FHWA_HASH_COUNT=1):
            reconciliation.reconcile(self.work, references_only=True)
        lines = list(map(json.loads, self.inventory.read_text().splitlines()))
        records = {row['table_id']: row for row in lines}
        self.assertEqual(len(records), len(lines))
        return records

    def test_exact_reference_preserves_observation_candidate_and_is_idempotent(self):
        rows = self.refresh()
        self.assertEqual(rows['obs'], self.candidate)
        self.assertEqual(rows['same-name-unlisted']['state'], 'no_matching_output')
        self.assertEqual(rows['ref']['state'], 'non_data_reference')
        self.assertFalse(rows['ref']['release_ready'])
        self.assertEqual(rows['ref']['release_disposition'], 'private_review')
        self.assertEqual(rows['ref']['owner_ruling'], 'Q-022')
        for key, value in self.item.items():
            self.assertEqual(rows['ref'][key], value)
        self.assertEqual(rows, self.refresh())

    def test_canonical_output_wins_over_reference_not_private_pilot(self):
        with sqlite3.connect(self.journal) as db:
            db.execute("INSERT INTO jobs VALUES ('ref','row-59-json-private-pilot','validated')")
        self.assertEqual(self.refresh()['ref']['state'], 'non_data_reference')
        with sqlite3.connect(self.journal) as db:
            db.execute("INSERT INTO jobs VALUES ('ref','row-59-json','validated')")
        self.assertFalse(any(r['state'] == 'non_data_reference' for r in self.refresh().values()))

    def test_tampered_receipt_and_wrong_revision_leave_previous_inventory_unchanged(self):
        original = self.inventory.read_bytes()
        with self.assertRaisesRegex(ValueError, 'evidence digest'):
            self.refresh(tamper=True)
        self.revision.write_text('{"evidence_revision":"wrong"}')
        with self.assertRaisesRegex(ValueError, 'different frozen census revision'):
            self.refresh()
        self.assertEqual(self.inventory.read_bytes(), original)

    def test_even_pinned_receipt_requires_exact_member_and_archive_catalog_binding(self):
        self.item['archive_member'] = 'native-segments.csv'
        with self.assertRaisesRegex(ValueError, 'reference identity'):
            self.refresh()
        self.item['archive_member'] = 'input-hashes.json'
        self.item['archive_sha256'] = 'c' * 64
        with self.assertRaisesRegex(ValueError, 'differs from frozen catalog'):
            self.refresh()


if __name__ == '__main__':
    unittest.main()
