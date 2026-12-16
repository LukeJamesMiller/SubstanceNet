import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from substancenet_master_batch import BatchWorkerContext


class TestPrivatePOS(unittest.TestCase):
    def test_exact_path_and_digest(self):
        suffix = 'production-jobs/job/qies-prepared/part-001.csv.gz'
        source = 'private-production/' + suffix
        physical = '/mnt/substancenet_data/' + suffix
        digest = '1' * 64
        asset = dict(path=source, evidence_reference=source, size_bytes=100,
                     acquired=True, format='csv.gz', asset_id='asset', role='unknown')
        table = dict(table_id='task', name=source, format='csv.gz', asset_id='asset',
                     schema_id='schema', sampling=dict(encoding='utf-8-sig', delimiter=','))
        index, resolver, cache = Mock(), Mock(), Mock()
        resolver.resolve.return_value = Path('fixture.csv.gz')
        context = SimpleNamespace(source_row=29, configuration=dict(gzip_only=True, zip_csv_only=False),
                                  lookup=lambda kind, _: asset if kind == 'assets' else
                                  dict(fields=[dict(name='PRVDR_NUM', position=0, field_id='field')]),
                                  catalog=None, cache=cache, index=index, store=None, resolver=resolver, layouts={})
        index.candidates.return_value = [dict(path=physical, sha256=digest)]
        with patch('substancenet_master_batch.emit_worker_event'):
            descriptor = BatchWorkerContext.descriptor(context, table, {})
        index.candidates.assert_called_once_with(path=physical, size_bytes=100)
        resolver.resolve.assert_called_once_with(path=physical, size_bytes=100, sha256=digest)
        self.assertEqual(descriptor['artifact']['source_path'], source)
        self.assertEqual(descriptor['reader']['input_compression'], 'gzip')
        self.assertEqual(descriptor['reader']['encoding'], 'utf-8-sig')
        self.assertTrue(descriptor['metadata']['private_input_review_pending'])
        index.candidates.return_value.append(dict(path=physical, sha256='2' * 64))
        with self.assertRaisesRegex(ValueError, 'no unique exact preservation digest'):
            BatchWorkerContext.descriptor(context, table, {})
        self.assertEqual(resolver.resolve.call_count, 1)

    def test_frozen_part_identity_and_schema(self):
        from substancenet_master_batch import HeldTable, row29_prepared_part

        name = 'address-tables/qies/2019-01-01/part-003.csv.gz'
        source = 'snapshots/first-2025-12/row_29/' + name
        part = dict(file='part-003.csv.gz', sha256='1' * 64, bytes=100, rows=2)
        manifest = dict(family='qies', fields=['PRVDR_NUM', 'ZIP_CD'], parts=[part],
                        serialization='UTF-8 CSV, CRLF record delimiters, header in every gzip part; all cells text',
                        source=dict(file_name='publisher.csv'))
        store = Mock()
        store.json.return_value = manifest
        asset = dict(path=name, sha256=part['sha256'], size_bytes=100)
        table = dict(name=name, row_count=2)
        schema = dict(fields=[dict(name=x) for x in manifest['fields']])
        receipt = row29_prepared_part(store, source, asset, table, schema)
        store.json.assert_called_once_with(source.rsplit('/', 1)[0] + '/manifest.json')
        self.assertEqual(receipt['part'], part)
        for altered in (dict(asset, sha256='2' * 64), dict(asset, size_bytes=101)):
            with self.assertRaises(HeldTable):
                row29_prepared_part(store, source, altered, table, schema)
        with self.assertRaises(HeldTable):
            row29_prepared_part(store, source, asset, dict(table, row_count=3), schema)
        with self.assertRaises(HeldTable):
            row29_prepared_part(store, source, asset, table, dict(fields=schema['fields'][::-1]))
