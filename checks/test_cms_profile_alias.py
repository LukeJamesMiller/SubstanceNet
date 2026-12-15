from types import SimpleNamespace as N
import unittest

from substancenet_master_batch import BatchWorkerContext, SourceReferenceError, selected_table


class CMSProfileAliasTest(unittest.TestCase):
    def test_frozen_release_whole_file(self):
        name = 'mup_dpr_ry21_p04_v20_dy18_npi.csv'
        digest = '45df94324257e77b3b6e3f68a6b3d5dfe3110af09b21bd1e1dbb59716dfb974a'
        size = 652962830
        asset = dict(path=name, asset_id='a', evidence_reference='snapshots/first-2025-12/row_18/' + name,
                     sha256=digest, size_bytes=size, acquired=True, format='csv', role='original')
        table = dict(table_id='t', asset_id='a', schema_id='s', name='csv_profile', format='csv', schema_complete=True)
        receipt = dict(sha256=digest, file_bytes=size, release_asset_id=856723756)
        calls = []

        def miss(**kw):
            raise SourceReferenceError('No cleanup preservation receipt')

        def restore(request):
            calls.append(request)
            return '/fixture.csv'

        cfg = dict(source_row=18, gzip_only=False, zip_csv_only=False, json_only=False,
                   workbook_only=False, crosswalk_only=False, table_ids={'t'})
        ctx = N(source_row=18, configuration=cfg,
                lookup=lambda kind, _: asset if kind == 'assets' else dict(fields=[dict(name='NPI', position=0)]),
                catalog=None, cache=N(verification=lambda _: {}), index=None, layouts={}, release_manifests={},
                store=N(json=lambda _: dict(external_originals={name: receipt})), resolver=N(resolve=miss, restore=restore))
        descriptor = BatchWorkerContext.descriptor(ctx, table, {})
        self.assertEqual(descriptor['native_table'], dict(kind='whole_file', name=name))
        self.assertEqual(descriptor['table_id'], 't')
        self.assertEqual(descriptor['metadata']['census_table']['name'], 'csv_profile')
        self.assertEqual(descriptor['reader']['encoding'], 'utf-8-sig')
        self.assertEqual(calls, [dict(sha256=digest, size_bytes=size,
                                      destination=dict(kind='github_release', asset_id=856723756))])
        self.assertTrue(selected_table(table, cfg))
        self.assertFalse(selected_table(dict(table, table_id='other'), cfg))
        receipt['file_bytes'] += 1
        with self.assertRaisesRegex(ValueError, 'frozen external original'):
            BatchWorkerContext.descriptor(ctx, table, {})
        self.assertEqual(len(calls), 1)
