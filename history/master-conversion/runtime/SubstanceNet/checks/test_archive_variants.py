"""Offline replay of a measured 9+1 archive shape, with synthetic values only."""
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

import pyarrow.parquet as parquet
import substancenet_master_data as data
from substancenet_master_archive_variants import bind_archive_variants
from substancenet_master_formats import prepare
from substancenet_master_spot import check_output


class ArchivedProperties(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.rows = [dict(identifier=f'{i:03}', payload=None) for i in range(10)]
        self.rows[4]['optional'] = 12345
        self.names = ['identifier', 'payload', 'optional']
        self.fields = [dict(native_name=name, native_position=i, field_id=f'f{i}')
                       for i, name in enumerate(self.names, 1)]
        variants = [dict(field_names=self.names[:2], records=9),
                    dict(field_names=self.names[:], records=1)]
        self.table = dict(table_id='example', asset_id='example-tar', row=34,
            archive_member='demo/leads.json', name='demo/leads.json#records', format='tar',
            json_container='records', schema_complete=True, row_count=10,
            sampling=dict(encoding='utf-8-sig', complete_record_count=True, complete_object=True),
            native_structure=dict(record_kind='JSON object', schema_variants=variants))

    def archive(self, payload=None, *, zipped=False, duplicate=False):
        if zipped:
            self.table.update(format='zip', json_container='files', name='demo/leads.json#files')
        if payload is None:
            payload = json.dumps(dict(files=self.rows) if zipped else self.rows).encode()
        self.table['member_uncompressed_size_bytes'] = len(payload)
        path = self.work / ('input.' + self.table['format'])
        if zipped:
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr(self.table['archive_member'], payload)
        else:
            with tarfile.open(path, 'w') as archive:
                for _ in range(2 if duplicate else 1):
                    info = tarfile.TarInfo(self.table['archive_member'])
                    info.size = len(payload)
                    archive.addfile(info, io.BytesIO(payload))
        self.path = path
        self.reader = prepare(self.table, self.fields, 'archive_json')

    def bind(self):
        return bind_archive_variants(self.table, self.fields, self.reader, self.path)

    def descriptor(self):
        return dict(source_row=34, source_occurrence_id=self.table['asset_id'],
            table_id=self.table['table_id'], fields=deepcopy(self.fields), reader=deepcopy(self.reader),
            artifact=dict(asset_id=self.table['asset_id'], path=str(self.path),
                          sha256=hashlib.sha256(self.path.read_bytes()).hexdigest()),
            lineage=dict(level='direct_record_field'))

    def test_strict_failure_then_optional_property_roundtrip(self):
        self.archive()
        with self.assertRaisesRegex(data.MasterDataError, 'JSON properties do not match'):
            data.build_table(self.descriptor(), self.work/'before', commit=False)
        self.assertTrue(self.bind())
        root = self.work/'after'
        built = data.build_table(self.descriptor(), root, commit=False)
        receipt, manifest, _ = data._load_ready(root, built['ready_receipt'])
        check_output(root, receipt, manifest, task='example', asset=self.table['asset_id'],
                     row=34, sample=True)
        actual = parquet.read_table(root/manifest['data_files'][0]['relative_path']).to_pydict()
        self.assertEqual(actual[data.RECORD_ORDINAL_COLUMN], list(range(1, 11)))
        self.assertEqual(actual['optional'], [None]*4 + ['12345'] + [None]*5)
        self.assertEqual(actual['payload'], ['null']*10)
        self.assertEqual(actual['identifier'], [json.dumps(row['identifier']) for row in self.rows])

    def test_named_array_in_zip(self):
        self.archive(zipped=True)
        self.assertTrue(self.bind())
        self.assertEqual(self.reader['json_path'], ['files'])
        self.assertEqual(data.build_table(self.descriptor(), self.work/'out')['row_count'], 10)

    def test_drift_and_unknown_keys_leave_fields_unchanged(self):
        for case in ('extra', 'fewer', 'frequency', 'missing', 'unexpected', 'duplicate'):
            with self.subTest(case=case):
                rows = deepcopy(self.rows)
                if case == 'extra':
                    rows.append(rows[0])
                elif case == 'fewer':
                    rows.pop()
                elif case == 'frequency':
                    rows[1]['optional'] = 100
                elif case == 'missing':
                    del rows[0]['payload']
                elif case == 'unexpected':
                    rows[3]['new'] = 12
                payload = json.dumps(rows).encode()
                if case == 'duplicate':
                    payload = payload.replace(b'{"identifier"', b'{"identifier":1,"identifier"', 1)
                self.archive(payload)
                with self.assertRaises(ValueError):
                    self.bind()
                self.assertFalse(any('native_path' in f for f in self.fields))

    def test_reject_duplicate_member(self):
        self.archive(duplicate=True)
        with self.assertRaisesRegex(ValueError, 'one regular TAR'):
            self.bind()

    def test_field_union_must_match(self):
        self.archive()
        self.fields.pop()
        with self.assertRaisesRegex(ValueError, 'Field union'):
            self.bind()

    def test_incomplete_evidence_rejected(self):
        self.archive()
        self.table['sampling']['complete_object'] = False
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            self.bind()

    def test_unrelated_readers_keep_original_strictness(self):
        self.archive()
        self.table['native_structure']['schema_variants'].pop()
        self.path.unlink()
        self.assertFalse(self.bind())
        self.assertFalse(any('native_path' in f for f in self.fields))
        self.reader['format'] = 'json_object'
        self.assertFalse(self.bind())


if __name__ == '__main__':
    unittest.main()
