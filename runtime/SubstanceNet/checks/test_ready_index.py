"""Recovery at a journal/registry boundary using local synthetic tables."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import substancenet_master_data as data
from substancenet_master_dispatch import _receipt_root
from substancenet_master_parallel import BatchJournal
from substancenet_master_ready_index import ReadyIndex


class RecoveryIndexTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name).resolve()
        self.journal = BatchJournal(self.work)
        self.addCleanup(self.journal.close)
        self.db = self.journal.connection

    def index(self):
        return ReadyIndex(self.db, self.work, _receipt_root)

    def receipt(self, family, task, manifest, **options):
        self.journal.record(family, task, 'validated', manifest=manifest, bytes_written=1, **options)

    def test_private_adoption_mounted_root_and_legacy_receipts(self):
        private = self.work / 'private-staging' / 'pilot-batch'
        private.mkdir(parents=True)
        alternate = self.work / 'output' / 'converted-batch'
        alternate.mkdir(parents=True)
        self.receipt('pilot', '1', 'legacy.json')
        self.receipt('adopt', '2', 'adopted.json', output_root='private-staging/pilot-batch')
        self.receipt('converted', '3', 'mounted.json', output_root=str(alternate))
        self.receipt('converted', '4', 'ordinary.json')
        self.receipt('other', '5', 'moved.json', output_root='output/./converted-batch')
        self.receipt('other', '6', '')
        self.journal.record('other', '7', 'held', manifest='unaccepted.json')
        actual = self.index()
        self.assertEqual(actual.get(str(private)), {'legacy.json', 'adopted.json'})
        self.assertEqual(actual.get(str(alternate)), {'mounted.json', 'moved.json'})
        self.assertEqual(actual.get(str(self.work / 'converted-batch')), {'ordinary.json'})
        self.assertIsNone(actual.get(str(self.work / 'other-batch')))

    def test_journal_state_and_output_root_changes(self):
        root = self.work / 'a-batch'
        self.receipt('a', '1', 'first')
        self.assertEqual(self.index().get(root), {'first'})
        with self.db:
            self.db.execute("UPDATE jobs SET state='failed'")
        self.assertIsNone(self.index().get(root))
        self.receipt('a', '1', 'replacement', output_root='b-batch')
        self.assertIsNone(self.index().get(root))
        self.assertEqual(self.index().get(self.work / 'b-batch'), {'replacement'})
        with self.db:
            self.db.execute("DELETE FROM jobs")
        self.assertIsNone(self.index().get(self.work / 'b-batch'))

    def test_untrusted_location_is_rejected(self):
        self.receipt('a', '1', 'manifest', output_root='../elsewhere')
        with self.assertRaisesRegex(ValueError, 'escapes'):
            self.index()

    def test_warm_lookup_seeks_past_unrelated_jobs(self):
        with self.db:
            self.db.executemany(
                "INSERT INTO jobs(family,task_id,state,payload,updated_utc) VALUES('a',?,'validated',?,'')",
                ((str(i), json.dumps({'manifest': f'{i}.json'})) for i in range(10000)))
        self.receipt('b', '1', 'needle')
        self.index()
        resolver = Mock(wraps=_receipt_root)
        # A full scan of 10,000 rows cannot finish in 2,000 VM instructions.
        self.db.set_progress_handler(lambda: 1, 2000)
        try:
            index = ReadyIndex(self.db, self.work, resolver)
            self.assertEqual(index.get(self.work / 'b-batch'), {'needle'})
        finally:
            self.db.set_progress_handler(None, 0)
        self.assertEqual(resolver.call_count, 2)

    def test_only_skip_when_both_journal_and_registry_agree(self):
        source = self.work / 'input.csv'
        source.write_text('code,value\n01,kept\n')
        descriptor = data.example_descriptor()
        descriptor['artifact']['path'] = str(source)
        task = descriptor['table_id']
        root = self.work / 'first-batch'
        first = data.build_table(descriptor, root, commit=False)
        manifest = first['manifest_path']
        self.receipt('first', task, manifest)
        # Simulate an interruption just before staging was promoted.
        pointer = json.loads((root / first['ready_receipt']).read_text())
        (root / manifest).parent.rename((root / pointer['staging_receipt']).parent)
        with data.MasterCommitCoordinator(root) as coordinator:
            found = coordinator.recover_ready(validated_manifests=self.index().get(root))
            self.assertEqual([r['table_id'] for r in found], [task])
            self.assertEqual(coordinator.recovery_skipped, 0)
            self.assertTrue((root / manifest).is_file())
            self.assertEqual(coordinator.recover_ready(validated_manifests=self.index().get(root)), [])
            self.assertEqual(coordinator.recovery_skipped, 1)
        # The same relative manifest in another root cannot suppress recovery.
        second = self.work / 'second-batch'
        self.assertEqual(data.build_table(descriptor, second)['manifest_path'], manifest)
        with data.MasterCommitCoordinator(second) as coordinator:
            recovered = coordinator.recover_ready(validated_manifests=self.index().get(second))
            self.assertEqual([r['table_id'] for r in recovered], [task])
            self.assertEqual(coordinator.recovery_skipped, 0)


if __name__ == '__main__':
    unittest.main()
