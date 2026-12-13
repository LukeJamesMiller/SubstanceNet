import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from substancenet_census_inventory import _Checkpoint, _cached_document, _document_nodes


class ReceiptCheck(unittest.TestCase):
    def test_warm_acs_receipt_keeps_fields_without_catalog_repacking(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'receipt.json'
            source.write_text(json.dumps({'tables': {'e.csv.gz': {'fields': ['GEOID', 'B01001_001E'], 'row_count': 1, 'schema_complete': False}}}))
            cache = _Checkpoint(root)
            try:
                cold, size = _cached_document(source, cache)
                self.assertGreater(size, 0)
                expected = [(label, [f['name'] for f in fields], node['schema_complete']) for label, node, fields in _document_nodes(cold, ['receipt.json'])]
                with patch.object(cache.store, '_new', side_effect=AssertionError('warm cache repacked receipt')):
                    warm, size = _cached_document(source, cache)
                    self.assertEqual(size, 0)
                actual = [(label, [f['name'] for f in fields], node['schema_complete']) for label, node, fields in _document_nodes(warm, ['receipt.json'])]
                self.assertEqual(actual, expected)
                self.assertEqual(actual, [('e.csv.gz', ['GEOID', 'B01001_001E'], False)])
            finally:
                cache.close()


class CmsCheck(unittest.TestCase):
    def test_remote_bundle_requires_complete_identity_bound_page_catalog(self):
        from substancenet_census_inventory import profile_source
        digest = 'a' * 64
        descriptor = dict(source_row=29, status='complete', dataset_uuid='example',
                          collector=dict(version='2026-12-cms-qies-api-1',
                                         path='adapters/cms_qies_collection_finish.py'),
                          bundle=dict(file_name='qies.zip', sha256=digest, dataset_uuid='example'),
                          fields=['PRVDR_CTGRY_CD', 'SSA_CNTY_CD', 'ELGBLTY_SW'], records=3,
                          expected_records=3, pages=[dict(file=f'pages/page-{i:05d}.json.gz',
                          offset=i-1, records=i, sha256='b'*64) for i in (1, 2)])
        for variation in ('complete', 'missing page', 'wrong digest'):
            with self.subTest(variation=variation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                path = root / 'qies.json'
                data = dict(descriptor)
                if variation == 'missing page':
                    data['pages'] = data['pages'][:1]
                path.write_text(json.dumps(data))
                result = profile_source(root, 'first-2025-12', dict(row=29, assets=[
                    dict(asset_id='descriptor', path=path.name, local_path=str(path), format='json', role='metadata', product_id='qies', evidence_reference='qies.json'),
                    dict(asset_id='zip', path='qies.zip', format='zip', role='original', product_id='qies', evidence_reference='qies.zip',
                         sha256='c'*64 if variation == 'wrong digest' else digest),
                ]), root, {}, None, None)
                self.assertEqual(result['evidence_completion']['complete'], variation == 'complete')
                if variation == 'complete':
                    self.assertEqual(list(result['assets'][1]['recorded_archive_members']),
                                     [p['file'] for p in data['pages']])
                    self.assertEqual(sorted(t['row_count'] for t in result['tables']), [1, 2])
                    self.assertEqual({f['name'] for f in result['fields']}, set(data['fields']))


class FbiSqlCheck(unittest.TestCase):
    def test_archive_schema_and_unfinished_sql(self):
        from zipfile import ZipFile
        from substancenet_census_readers import archive_profile

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.zip'
            for extra in ('', 'INSERT INTO example VALUES (1);\n', 'CREATE TABLE incomplete (\n'):
                with ZipFile(path, 'w') as archive:
                    archive.writestr('postgres_setup.sql', 'CREATE TABLE example (\n    value numeric(12, 2) NOT NULL,\n    flag character varying(1)\n);\nCOMMENT ON COLUMN example.flag IS \'Native flag\';\n' + extra)
                    archive.writestr('postgres_load.sql', "\\COPY example FROM 'example.csv' DELIMITER ',' HEADER CSV;\n")
                    archive.writestr('database_dump.sql', 'drop schema public cascade;\ncreate schema public;\n')
                    archive.writestr('example.csv', 'value,flag\n0,S\n')
                result = archive_profile(path, {'path': path.name, 'format': 'zip', 'asset_id': 'fixture'}, {'source_row': 46})
                self.assertEqual(result['schema_complete'], not extra)
                if extra:
                    self.assertEqual([x['member'] for x in result['pending_members']], ['postgres_setup.sql'])
                else:
                    fields = result['member_profiles'][0]['fields']
                    self.assertEqual([(f['name'], f['data_type'], f['nullable']) for f in fields], [('value', 'numeric(12, 2)', False), ('flag', 'character varying(1)', True)])
                    self.assertEqual(fields[1]['description'], 'Native flag')
                    self.assertIsNone(result['member_profiles'][0]['row_count'])
                    self.assertEqual(len(result['members']), 4)


if __name__ == '__main__':
    unittest.main()
