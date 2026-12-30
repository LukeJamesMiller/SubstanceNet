"""Source-map snapshots under recovery, adoption and a single changed job."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from substancenet_master_parallel import BatchJournal
import substancenet_master_receipt_map as mapping


class ReceiptMapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.path = self.work / mapping.FILE
        self.opened = []
        self.connect()
        self.addCleanup(lambda: self.journal.close())

    def connect(self):
        self.journal = BatchJournal(self.work)
        self.db = self.journal.connection
        self.index = mapping.open_map(self.db, self.work, self.root)

    def root(self, work, family, receipt):
        self.opened.append(receipt['manifest'])
        path = (work / receipt.get('output_root', family + '-batch')).resolve()
        if not path.is_relative_to(work):
            raise ValueError('Escaping workspace')
        return path

    def job(self, task, family='row-47', when='1', **kwargs):
        payload = dict(manifest=task + '/TABLE.json', source_row=47, source_occurrence_id='source',
                       record_namespace='test', source_path='original', native_locator_convention='ordinal')
        payload.update(kwargs)
        self.journal.record(family, task, 'validated', updated_utc=when, bytes_written=1, **payload)

    def contents(self):
        data = json.loads(self.path.read_text())
        self.assertEqual(data['schema_version'], 'substancenet-conversion-source-map-v1')
        self.assertEqual([item['table_id'] for item in data['tables']],
                         sorted(item['table_id'] for item in data['tables']))
        return {item['table_id']:item for item in data['tables']}

    def test_winner_and_adopted_receipts(self):
        self.job('first', 'a', '2')
        self.job('first', 'z', '2', output_root='private-staging/private-batch',
                 adopted_from_family='z-private-pilot')
        self.job('first', 'zz', '3', manifest=None)
        self.job('first', 'z-private-pilot', '4')
        self.job('other', 'z-private-unresolved')
        self.assertEqual(self.index.finish()['tables'], 1)
        first = self.contents()['first']
        self.assertEqual(first, dict(table_id='first', family='z', output_root='private-staging/private-batch',
            manifest='first/TABLE.json', source_row=47, source_occurrence_id='source',
            retained_source_reference='original', record_namespace='test', native_locator_convention='ordinal',
            row_mapping='TABLE.json: record_identity and descriptor.artifact',
            field_mapping='TABLE.json: descriptor.fields', adopted_from_family='z-private-pilot'))
        self.journal.record('z', 'first', 'failed')
        self.index.finish()
        self.assertEqual(self.contents()['first']['family'], 'a')
        with self.db:
            self.db.execute("DELETE FROM jobs WHERE family='a'")
        self.index.finish()
        self.assertEqual(self.contents(), {})

    def test_only_changed_jobs_reloaded_across_restarts(self):
        for i in range(70):
            self.job(str(i))
        self.assertEqual(self.index.finish()['refreshed_tasks'], 70)
        self.opened.clear()
        old = self.path.stat().st_ino
        self.journal.close()
        self.connect()
        self.assertEqual(self.index.finish()['state'], 'unchanged')
        self.job('31', when='2')
        self.assertEqual(self.index.finish()['state'], 'unchanged')
        self.assertEqual(self.path.stat().st_ino, old)
        self.opened.clear()
        self.job('31', when='3', source_path='edited')
        with patch.object(mapping.json, 'loads', wraps=json.loads) as decode:
            result = self.index.finish()
            self.assertEqual(decode.call_count, 1)
        self.assertEqual((result['state'],result['refreshed_tasks'],result['tables']), ('updated',1,70))
        self.assertEqual(self.opened, ['31/TABLE.json'])
        self.assertEqual(self.contents()['31']['retained_source_reference'], 'edited')

    def test_out_of_order_changes_escape_and_delete(self):
        self.index.finish()
        special = '"水\n\\'
        for task in ('a','z',special,'b'):
            self.job(task)
        self.index.finish()
        with self.db:
            self.db.execute("UPDATE jobs SET task_id='d' WHERE task_id='a'")
            self.db.execute("DELETE FROM jobs WHERE task_id='z'")
        self.job('0')
        self.job('c')
        self.job('zz')
        self.job(special, source_path='changed')
        self.assertEqual(self.index.finish()['tables'], 6)
        self.assertEqual(list(self.contents()), [special, '0','b','c','d','zz'])
        self.assertEqual(self.contents()[special]['retained_source_reference'],'changed')

    def test_failed_rename_preserves_snapshot_and_dirty_ids(self):
        self.job('a')
        self.index.finish()
        snapshot = self.path.read_bytes()
        self.job('b')
        with patch.object(mapping.os, 'replace', side_effect=OSError('disk full')):
            with self.assertRaisesRegex(OSError, 'disk full'):
                self.index.finish()
        self.assertEqual(self.path.read_bytes(), snapshot)
        self.assertFalse(list(self.work.glob('.receipt-map-*')))
        self.journal.close()
        self.connect()
        self.assertEqual(self.index.finish()['refreshed_tasks'], 1)
        self.assertEqual(list(self.contents()), ['a','b'])

    def test_job_rollback_and_external_snapshot_damage(self):
        self.job('a')
        self.index.finish()
        self.db.execute("UPDATE jobs SET state='held' WHERE task_id='a'")
        self.db.rollback()
        self.assertEqual(self.index.finish()['state'], 'unchanged')
        self.path.write_text('truncated')
        self.assertEqual(self.index.finish()['state'], 'rebuilt')
        self.assertEqual(list(self.contents()), ['a'])
        self.path.unlink()
        self.assertEqual(self.index.finish()['state'], 'rebuilt')

    def test_new_snapshot_with_uncommitted_journal_marker(self):
        self.job('a')
        self.index.finish()
        self.job('b')
        with patch.object(mapping.os, 'fsync', side_effect=[None, OSError('interrupted')]):
            with self.assertRaisesRegex(OSError, 'interrupted'):
                self.index.finish()
        self.journal.close()
        self.connect()
        self.assertEqual(self.index.finish()['state'], 'rebuilt')
        self.assertEqual(list(self.contents()), ['a', 'b'])

    def test_changed_lookup_does_not_scan_job_history(self):
        with self.db:
            self.db.executemany("""INSERT INTO jobs VALUES ('fam',?,'validated',?,1,1,'converted','t')""",
                ((str(i), json.dumps(dict(manifest='table.json'))) for i in range(1000)))
        self.index.finish()
        self.job('new')
        # Fail any statement doing thousands of sequential receipt checks.
        self.db.set_progress_handler(lambda: 1, 2000)
        try:
            self.assertEqual(self.index.finish()['refreshed_tasks'], 1)
        finally:
            self.db.set_progress_handler(None, 0)

    def test_invalid_root_and_recovery(self):
        self.index.finish()
        self.job('bad', output_root='../outside')
        with self.assertRaisesRegex(ValueError, 'Escaping workspace'):
            self.index.finish()
        self.assertFalse(self.contents())
        self.job('bad', output_root='correct')
        self.index.finish()
        self.assertEqual(self.contents()['bad']['output_root'], 'correct')


if __name__ == '__main__':
    unittest.main()
