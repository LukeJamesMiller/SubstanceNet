"""Original-task closure using a tiny real retained private Parquet build."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from substancenet_master_data import MasterInterface, build_table
from substancenet_master_parallel import BatchJournal, coordinator_lock
from substancenet_master_reconcile import (associate_existing_output, original_task_counts,
                                         reconcile, verify_original_outcomes)


@unittest.skipUnless(importlib.util.find_spec('pyarrow'), 'Use the pinned master test dependency')
class RetainedOutputTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.work = Path(self.temporary.name) / 'work'
        (self.work / 'inputs').mkdir(parents=True)
        self.family = 'row-22-csv'
        self.task_id = 'row-22-table-synthetic'
        self.root = 'private-staging/' + self.family + '-private-pilot-batch'
        self.source = self.work / 'inputs' / 'synthetic.csv'
        self.source.write_text('county,value\n001,\n001,..\n001,..\n', encoding='utf8')
        self.asset = {'asset_id': 'row-22-asset-synthetic', 'path': 'synthetic.csv', 'role': 'unclassified',
                      'evidence_reference': 'snapshots/first-2025-12/row_22/synthetic.csv',
                      'sha256': hashlib.sha256(self.source.read_bytes()).hexdigest(),
                      'size_bytes': self.source.stat().st_size}
        self.table = {'table_id': self.task_id, 'asset_id': self.asset['asset_id'],
                      'schema_id': self.task_id + '-schema', 'name': 'synthetic.csv', 'format': 'csv'}
        descriptor = {'source_row': 22, 'source_occurrence_id': self.asset['asset_id'],
            'table_id': self.task_id, 'schema_id': self.table['schema_id'],
            'artifact': {'asset_id': self.asset['asset_id'], 'path': str(self.source),
                         'sha256': self.asset['sha256'], 'source_path': self.asset['evidence_reference']},
            'reader': {'format': 'csv', 'encoding': 'utf-8', 'delimiter': ',', 'header_records': 1},
            'fields': [{'field_id': self.task_id + '-county', 'native_name': 'county', 'native_position': 1},
                       {'field_id': self.task_id + '-value', 'native_name': 'value', 'native_position': 2}],
            'native_table': {'kind': 'whole_file', 'name': 'synthetic.csv'},
            'lineage': {'level': 'direct_record_field'},
            'metadata': {'census_table': self.table, 'fixture': 'Explicitly synthetic regression data'}}
        self.output = build_table(descriptor, self.work / self.root)
        with sqlite3.connect(self.work / 'inputs/catalog.sqlite3') as catalog:
            catalog.execute('CREATE TABLE records (catalog TEXT, identity TEXT, source_row INTEGER, asset_id TEXT, schema_id TEXT, payload TEXT)')
            catalog.execute('INSERT INTO records VALUES (?,?,?,?,?,?)',
                ('tables', self.task_id, 22, self.asset['asset_id'], self.table['schema_id'], json.dumps(self.table)))
            catalog.execute('INSERT INTO records VALUES (?,?,?,?,?,?)',
                ('assets', self.asset['asset_id'], 22, None, None, json.dumps(self.asset)))
        journal = BatchJournal(self.work)
        try:
            journal.record(self.family, self.task_id, 'held', message='Upstream source role is unresolved')
            journal.record(self.family + '-private-pilot', self.task_id, 'validated',
                manifest=self.output['manifest_path'], rows=self.output['row_count'],
                bytes_written=sum(item['size'] for item in self.output['data_files']),
                build_fingerprint=self.output['build_fingerprint'])
        finally:
            journal.close()

    def tearDown(self):
        self.temporary.cleanup()

    def associate(self):
        return associate_existing_output(self.work, family=self.family, task_id=self.task_id,
            output_root=self.root, manifest=self.output['manifest_path'])

    def test_private_pilot_closes_original_once_without_payload_reread_or_identity_change(self):
        before = original_task_counts(self.work, include_identities=True)
        self.assertEqual(before['known_original_tables'], 1)
        self.assertEqual(before['physically_complete_original_tables'], 0)
        manifest_path = self.work / self.root / self.output['manifest_path']
        manifest_before = manifest_path.read_bytes()
        payload_path = self.work / self.root / self.output['data_files'][0]['relative_path']
        interface = MasterInterface(self.work / self.root)
        records_before = [row for batch in interface.scan(self.output['master_table_id']) for row in batch.to_pylist()]
        self.source.unlink()  # Retained conversion evidence is sufficient; do not restore originals again.
        real_open = Path.open
        def forbid_payload_read(path, *args, **kwargs):
            if path == payload_path or path == self.source:
                raise AssertionError('Association reread a completed payload')
            return real_open(path, *args, **kwargs)
        with patch.object(Path, 'open', forbid_payload_read):
            result = self.associate()
            again = self.associate()
            outcomes = verify_original_outcomes(self.work, [{'family': self.family, 'task_id': self.task_id}])
        self.assertFalse(result['already_complete'])
        self.assertTrue(again['already_complete'])
        self.assertEqual(result['release_disposition'], 'private')
        self.assertFalse(result['release_ready'])
        self.assertEqual(result['provenance_status'], 'upstream_evidence_pending')
        self.assertTrue(result['lineage_gaps'])
        self.assertEqual(outcomes[0]['physical_status'], 'complete')
        self.assertEqual(manifest_path.read_bytes(), manifest_before)
        records_after = [row for batch in MasterInterface(self.work / self.root).scan(self.output['master_table_id']) for row in batch.to_pylist()]
        self.assertEqual(records_after, records_before)
        self.assertEqual([row['county'] for row in records_after], ['001', '001', '001'])
        self.assertEqual([row['value'] for row in records_after], ['', '..', '..'])
        # Reopening/importing the durable journal preserves the association.
        with coordinator_lock(self.work):
            reopened = BatchJournal(self.work)
            try:
                reopened.import_existing()
                self.assertEqual(reopened.get(self.family, self.task_id)['state'], 'validated')
                self.assertEqual(reopened.get(self.family + '-private-pilot', self.task_id)['state'], 'validated')
            finally:
                reopened.close()
        after = original_task_counts(self.work, include_identities=True)
        self.assertEqual(after['known_original_tables'], 1)
        self.assertEqual(after['physically_complete_original_tables'], 1)
        self.assertEqual(after['held_original_tables'], 0)
        self.assertEqual(after['adopted_original_tables'], 1)
        self.assertEqual(after['completed_original_task_ids'], [self.task_id])
        self.assertEqual(after['adopted_original_task_ids'], [self.task_id])
        self.assertEqual(len(list((self.work / 'output-associations').glob('*.json'))), 1)

    def test_nested_reconciliation_refresh_preserves_other_roots_and_private_status(self):
        stats = reconcile(self.work, [self.root])
        self.assertEqual(stats['tables_with_candidate'], 1)
        records = [json.loads(line) for line in (self.work / 'output-reconciliation.jsonl').read_text().splitlines()]
        self.assertEqual(records[0]['release_disposition'], 'private')
        self.assertFalse(records[0]['release_ready'])
        self.assertEqual(records[0]['provenance_status'], 'not_reconciled')
        self.assertEqual(reconcile(self.work)['tables_with_candidate'], 1)
        # Scoped refresh removes the old nested-root entry rather than duplicating it.
        self.assertEqual(reconcile(self.work, [self.root])['candidate'], 1)
        for root in ('../outside', '/tmp', '.'):
            with self.assertRaises(ValueError):
                reconcile(self.work, [root])

    def test_wrong_frozen_digest_never_closes_original(self):
        wrong = dict(self.asset, sha256='0' * 64)
        with sqlite3.connect(self.work / 'inputs/catalog.sqlite3') as catalog:
            catalog.execute("UPDATE records SET payload=? WHERE catalog='assets'", (json.dumps(wrong),))
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            self.associate()
        self.assertEqual(original_task_counts(self.work)['held_original_tables'], 1)

    def test_changed_output_stat_never_closes_original(self):
        payload = self.work / self.root / self.output['data_files'][0]['relative_path']
        payload.touch()
        with self.assertRaisesRegex(ValueError, 'metadata changed'):
            self.associate()
        self.assertEqual(original_task_counts(self.work)['physically_complete_original_tables'], 0)

    def test_missing_frozen_digest_requires_unique_preserved_identity(self):
        without_digest = dict(self.asset, sha256=None)
        with sqlite3.connect(self.work / 'inputs/catalog.sqlite3') as catalog:
            catalog.execute("UPDATE records SET payload=? WHERE catalog='assets'", (json.dumps(without_digest),))
        with sqlite3.connect(self.work / 'inputs/restoration.sqlite3') as receipts:
            receipts.execute('CREATE TABLE receipts (receipt_id TEXT, path TEXT, sha256 TEXT, size_bytes INTEGER)')
            receipts.executemany('INSERT INTO receipts VALUES (?,?,?,?)', [
                ('matching', self.asset['evidence_reference'], self.asset['sha256'], self.asset['size_bytes']),
                ('historical-other', self.asset['evidence_reference'], '0' * 64, self.asset['size_bytes'])])
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            self.associate()
        self.assertEqual(original_task_counts(self.work)['held_original_tables'], 1)
        with sqlite3.connect(self.work / 'inputs/restoration.sqlite3') as receipts:
            receipts.execute("DELETE FROM receipts WHERE receipt_id='historical-other'")
        self.assertEqual(self.associate()['input_identity']['receipt_ids'], ['matching'])

    def test_pilot_itself_cannot_be_used_as_original_resolution(self):
        with self.assertRaisesRegex(ValueError, 'private-pilot'):
            verify_original_outcomes(self.work, [{'family': self.family + '-private-pilot', 'task_id': self.task_id}])
        with self.assertRaisesRegex(ValueError, 'not complete'):
            verify_original_outcomes(self.work, [{'family': self.family, 'task_id': self.task_id}])

    def test_adoption_refuses_to_race_existing_coordinator(self):
        with coordinator_lock(self.work):
            with self.assertRaisesRegex(RuntimeError, 'Another master batch coordinator'):
                self.associate()

    def test_ready_output_requires_exact_prior_coordinator_acceptance(self):
        registry = self.work / self.root / 'provenance.sqlite'
        with sqlite3.connect(registry) as database:
            prior = database.execute('SELECT * FROM active_table_builds').fetchone()
            database.execute('DELETE FROM active_table_builds')
        with self.assertRaisesRegex(ValueError, 'no existing coordinator acceptance'):
            self.associate()
        with sqlite3.connect(registry) as database:
            entry = json.loads(prior[2])
            entry['manifest_sha256'] = '0' * 64
            database.execute('INSERT INTO active_table_builds VALUES (?,?,?)', (prior[0], prior[1], json.dumps(entry)))
        with self.assertRaisesRegex(ValueError, 'differs from its existing coordinator acceptance'):
            self.associate()
        self.assertEqual(original_task_counts(self.work)['held_original_tables'], 1)

    def test_partial_prior_journal_tail_is_preserved_before_association_append(self):
        path = self.work / (self.family + '-jobs.jsonl')
        partial = b'{"task_id":"interrupted'
        with path.open('ab') as stream:
            stream.write(partial)
        self.associate()
        records = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual(records[-1]['state'], 'validated')
        self.assertEqual(records[-1]['task_id'], self.task_id)
        saved = list((self.work / '_journal_recovery').glob('*.partial'))
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0].read_bytes(), partial)
        self.assertEqual(verify_original_outcomes(self.work, [{'family': self.family, 'task_id': self.task_id}])[0]['state'], 'validated')


if __name__ == '__main__':
    unittest.main()
