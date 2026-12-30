import json
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import Mock

import substancenet_master_acs_2024_native as acs
from substancenet_master_batch import plan_table_chunks, selected_table
from substancenet_master_dispatch import discover_configurations


class ACS2024NativeTests(unittest.TestCase):
    def setUp(self):
        self.table = dict(row=47, asset_id=acs.ASSET_ID, format='zip',
                          schema_complete=True, archive_inventory_evidence=acs.RECEIPT,
                          name='data/prt01/prod/sumfile_new/output/2024/5YRData/acsdt5y2024-b01001.dat',
                          table_id='fixture-native', member_bytes=200356282)
        self.asset = dict(asset_id=acs.ASSET_ID, format='zip', evidence_reference=acs.SOURCE,
                          path='5YRData.zip', sha256='wrong-census-digest', size_bytes=5)

    def test_dispatch_and_cache_plan_use_exact_table_and_archive(self):
        catalog = sqlite3.connect(':memory:')
        self.addCleanup(catalog.close)
        catalog.execute('CREATE TABLE records(catalog, identity, source_row, asset_id, ordinal, payload)')
        unrelated = dict(self.table, table_id='fixture-unrelated', archive_inventory_evidence='other')
        for table in self.table, unrelated:
            catalog.execute('INSERT INTO records VALUES(?,?,?,?,?,?)',
                            ('tables', table['table_id'], 47, acs.ASSET_ID, 0, json.dumps(table)))
        catalog.execute('INSERT INTO records VALUES(?,?,?,?,?,?)',
                        ('assets', acs.ASSET_ID, 47, acs.ASSET_ID, 0, json.dumps(self.asset)))
        repo, work = Path('repo'), Path('work')
        config, = discover_configurations(catalog, repo, work, source_rows=[47])
        self.assertEqual(config['family'], acs.FAMILY)
        self.assertTrue(selected_table(self.table, config))
        self.assertFalse(selected_table(unrelated, config))
        self.assertFalse(selected_table(self.table, dict(config, family='row-47-zip-csv')))
        self.assertFalse(discover_configurations(catalog, repo, work, source_rows=[47],
                                                 table_ids=['fixture-unrelated']))
        cache, journal = Mock(), Mock()
        journal.get.return_value = None
        chunk, = plan_table_chunks(catalog, cache, journal, acs.FAMILY, config, chunk_tables=1)
        cache.lookup.assert_called_once_with('artifact:' + acs.SHA256, acs.SHA256, acs.SIZE)
        self.assertEqual(chunk['input_bytes'], 0)
        self.assertEqual(chunk['input_identity'], acs.SHA256)
        self.assertGreaterEqual(chunk['disk_bytes'], self.table['member_bytes'])
        self.assertEqual([job['task_id'] for job in chunk['jobs']], ['fixture-native'])

    def test_restore_checks_frozen_identity_and_preserves_part_order(self):
        store, resolver = Mock(), Mock()
        original = dict(sha256=acs.SHA256, file_bytes=acs.SIZE, file_name='5YRData.zip',
                        coverage_start='2020-01-01', coverage_end='2024-12-31',
                        ordered_parts=[dict(release_asset_id=i, sha256=str(i) * 64, file_bytes=size)
                                       for i, size in [(2, 3), (1, acs.SIZE - 3)]])
        store.json.return_value = original
        self.assertIs(acs.restore(resolver, store, self.asset), resolver.restore.return_value)
        store.json.assert_called_once_with(acs.RECEIPT)
        receipt, = resolver.restore.call_args.args
        self.assertEqual(receipt['sha256'], acs.SHA256)
        self.assertEqual(receipt['destination']['kind'], 'github_split')
        self.assertEqual([p['asset_id'] for p in receipt['destination']['parts']], [2, 1])
        resolver.restore.reset_mock()
        for change in ({'coverage_end': '2023-12-31'}, {'sha256': 'wrong'}, {'file_bytes': 1}):
            store.json.return_value = dict(original, **change)
            with self.assertRaises(ValueError):
                acs.restore(resolver, store, self.asset)
        with self.assertRaises(ValueError):
            acs.restore(resolver, store, dict(self.asset, evidence_reference='wrong'))
        resolver.restore.assert_not_called()


if __name__ == '__main__':
    unittest.main()
