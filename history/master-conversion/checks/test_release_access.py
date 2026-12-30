"""Scoped release-boundary checks; no real release or workspace data."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import substancenet_master_data as master
from substancenet_release_access import ReleaseMasterInterface

try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:
    pa = pq = None


def digest(data):
    return hashlib.sha256(data).hexdigest()


class ReleaseAccessTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.part = self.root / 'master/data.parquet'
        self.part.parent.mkdir()
        self.part.write_bytes(b'placeholder; boundary checks must not decode this')
        self.table_id = 'source-qualified/test'
        self.build = 'b' * 64
        self.namespace = 'a' * 64
        self.table = dict(master_table_id=self.table_id, build_fingerprint=self.build,
                          record_identity=dict(namespace=self.namespace, first_native_ordinal=2,
                                               locator_convention='including_header'),
                          row_count=1, lineage_level='direct_record_field', lineage_gaps=[],
                          package_mapping_gaps=[], descriptor=master.example_descriptor())
        self.table['descriptor']['fields'][0]['master_column'] = 'code'
        self.table['descriptor']['fields'][1]['master_column'] = 'value'
        self.table['descriptor']['fields'][0]['internal_note'] = '/private/field'
        self.table['descriptor']['reader']['internal_path'] = '/private/reader'

    def put(self, name, value):
        data = json.dumps(value).encode()
        (self.root / name).write_bytes(data)
        return digest(data)

    def release(self, *, part_path='data.parquet', extra=None, include_part=True):
        data = self.part.read_bytes()
        part = dict(relative_path=part_path, size=len(data), sha256=digest(data))
        part.update(extra or {})
        self.table['data_files'] = [part]
        table_hash = self.put('master/TABLE.json', self.table)
        self.put('master/MANIFEST.json', dict(schema_version=master.SCHEMA_VERSION, tables=[dict(
            master_table_id=self.table_id, build_fingerprint=self.build, record_namespace=self.namespace,
            table_id='native-alias', manifest='TABLE.json', manifest_sha256=table_hash)]))
        names = ['master/MANIFEST.json', 'master/TABLE.json']
        if include_part:
            names.append('master/data.parquet')
        files = [dict(path=name, sha256=digest((self.root / name).read_bytes()),
                      size_bytes=(self.root / name).stat().st_size) for name in names]
        pin = self.put('inventory.json', dict(snapshot_id='snapshot', master_build_id='master-build', files=files))
        self.put('release.json', dict(components=dict(master=dict(path='inventory.json', sha256=pin))))
        return self.open()

    def open(self):
        return ReleaseMasterInterface(self.root / 'release.json', master_index='master/MANIFEST.json')

    def test_exact_selection_and_projected_trace(self):
        interface = self.release()
        self.assertEqual(interface.list_tables(), [dict(master_table_id=self.table_id, build_fingerprint=self.build)])
        for table_id, build in [('native-alias', self.build), (self.table_id, 'wrong')]:
            with self.assertRaises(master.MasterDataError):
                interface.describe_table(table_id, build)
        description = interface.describe_table(self.table_id, self.build)
        self.assertNotIn('descriptor', description)
        self.assertNotIn('internal_note', description['fields'][0])
        trace = interface.trace(self.table_id, self.build, f'snmr-v1:{self.namespace}:2', 'code')
        self.assertEqual(trace['native_selector']['native_record_ordinal'], 2)
        self.assertEqual(trace['native_selector']['native_field_position'], 1)
        self.assertEqual(trace['artifact']['member_path'], 'originals/example.csv')
        self.assertNotIn('path', trace['artifact'])
        self.assertNotIn('internal_path', trace['native_selector']['reader'])
        with self.assertRaises(master.MasterDataError):
            interface.trace(self.table_id, self.build, f'snmr-v1:{"0" * 64}:2', 'code')

    def test_reject_path_and_membership_violations(self):
        for args in [dict(part_path='../data.parquet'), dict(part_path=str(self.part)),
                     dict(extra={'external_path': str(self.part)}), dict(include_part=False)]:
            with self.subTest(args=args):
                interface = self.release(**args)
                with self.assertRaises(master.MasterDataError):
                    interface.scan(self.table_id, self.build)
        interface = self.release()
        outside = self.root / 'not-a-member.parquet'
        self.part.rename(outside)
        self.part.symlink_to(outside)
        with self.assertRaises(master.MasterDataError):
            interface.scan(self.table_id, self.build)

    def test_reject_tampered_inventory_and_parquet(self):
        interface = self.release()
        self.part.write_bytes(b'x' * self.part.stat().st_size)
        with self.assertRaisesRegex(master.MasterDataError, 'does not match inventory'):
            interface.scan(self.table_id, self.build)
        (self.root / 'inventory.json').write_text('{}')
        with self.assertRaisesRegex(master.MasterDataError, 'digest mismatch'):
            self.open()

    @unittest.skipIf(pa is None, 'pyarrow not installed in this interpreter')
    def test_real_parquet_scan_preserves_lexical_values_and_locator(self):
        pq.write_table(pa.table({master.RECORD_ORDINAL_COLUMN: [2], 'code': ['001'], 'value': ['NULL']}), self.part)
        interface = self.release()
        batches = list(interface.scan(self.table_id, self.build, filters={'code': '001'}, batch_size=1))
        row, = batches[0].to_pylist()
        self.assertEqual((row['code'], row['value']), ('001', 'NULL'))
        trace = interface.trace(self.table_id, self.build, row[master.RECORD_ID_COLUMN], 'value')
        self.assertEqual(trace['native_selector']['native_record_ordinal'], 2)
        self.assertEqual(trace['native_selector']['native_field_position'], 2)
