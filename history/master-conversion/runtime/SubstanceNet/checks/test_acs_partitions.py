"""Offline checks for direct 2016 ACS sequence TAR members and source ordinals."""
from contextlib import contextmanager
import hashlib
import io
from pathlib import Path
import random
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import substancenet_master_acs_partitions as acs
from substancenet_master_data import MasterDataError, RECORD_ORDINAL_COLUMN

try:
    import pyarrow.parquet as pq
except ImportError:
    pq = None


def member(state, kind='e'):
    return f'{acs.DIRECTORY}{kind}20165{state}0003000.txt'


def source(rows_by_state=None):
    defaults = {state: f'ACSSF,2016e5,{state},000,0003,0000001,0012,\n'.encode()
                for state in sorted(acs.JURISDICTIONS)}
    defaults.update(rows_by_state or {})
    return defaults


def archive(path, entries):
    with tarfile.open(path, 'w:gz') as tar:
        for name, content in entries:
            info = tarfile.TarInfo(name)
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))


def descriptor(path, states):
    schema_id = 'row-47-schema-' + '1' * 24
    parts = [dict(member=member(state), size_bytes=len(content), row_count=None if state == 'us' else 1)
             for state, content in states.items()]
    table = dict(asset_id=acs.ASSET, row=47, format='tar.gz', name='e0003-' + schema_id,
                 schema_id=schema_id, table_id='table-1', schema_complete=True, native_partitions=parts,
                 recorded_partition_rows=len(parts) - 1)
    return dict(artifact=dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest()),
                table_id=table['table_id'], source_occurrence_id=acs.ASSET,
                reader=dict(kind='acs_partitions', batch_rows=11, batch_bytes=1024),
                fields=[dict(native_name=name, field_id='f' + str(i), native_position=i, master_column=name)
                        for i, name in enumerate(acs.HEADER + ['B01001G_001'], 1)],
                metadata=dict(census_table=table))


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(acs._index.cache_clear)
        self.path = Path(self.tmp.name) / 'archive.tar.gz'

    def index(self):
        return acs._index(self.path, acs._identity(self.path), hashlib.sha256(self.path.read_bytes()).hexdigest())

    @contextmanager
    def fixture(self, replacements=None):
        states = source(replacements)
        archive(self.path, [(member(state), data) for state, data in reversed(states.items())])
        bound = descriptor(self.path, states)
        with patch.object(acs, 'DIGEST', bound['artifact']['sha256']), \
                patch.object(acs, 'ARCHIVE_SIZE', self.path.stat().st_size):
            yield bound

    def test_index_restores_exact_windows_in_arbitrary_order_and_reuses(self):
        random_bytes = random.Random(13).randbytes
        rows = [(member(state), random_bytes(42173 + i * 21))
                for i, state in enumerate(['ak', 'ca', 'tx', 'us'])]
        archive(self.path, rows)
        with patch.object(acs, 'SPACING', 16000):
            index = self.index()
            self.assertIs(index, self.index())
        members, points, offsets = index
        self.assertGreater(len(offsets), 2)
        with self.path.open('rb') as stream:
            for name, expected in reversed(rows):
                start, size = members[name]
                point = points[max(k for k in offsets if k <= start)]
                with acs._GzipWindow(stream, point=point, start=start, length=size) as window:
                    self.assertEqual(window.read(), expected)

    def test_corruption_duplicate_and_digest_are_rejected(self):
        archive(self.path, [('same', b'a'), ('same', b'b')])
        with self.assertRaisesRegex(MasterDataError, 'repeated'):
            self.index()
        archive(self.path, [('one', b'a')])
        with self.assertRaisesRegex(MasterDataError, 'digest'):
            acs._index(self.path, acs._identity(self.path), '0' * 64)
        self.path.write_bytes(self.path.read_bytes()[:-4])
        with self.assertRaisesRegex(MasterDataError, 'Truncated'):
            self.index()

    def test_check_every_jurisdiction_and_sequence(self):
        with self.fixture() as bound:
            table = bound['metadata']['census_table']
            for value in (member('ak', 'm'), member('ca'), '../unknown'):
                with self.subTest(value=value), self.assertRaises(MasterDataError):
                    table['native_partitions'][0]['member'] = value
                    acs.partitions(table, bound['fields'])

    @unittest.skipUnless(pq, 'Requires the master PyArrow runtime')
    def test_across_members_in_receipt_order_and_unmeasured_national_count(self):
        with self.fixture({'us': source()['us'] + b'ACSSF,2016e5,US,000,0003,0000002,.,\n'}) as bound:
            result = acs.convert(bound, self.path.parent)
            table = pq.read_table(self.path.parent / result['filename'])
            self.assertEqual(table.num_rows, 54)
            self.assertEqual(table[RECORD_ORDINAL_COLUMN].to_pylist(), list(range(1, 55)))
            self.assertEqual(table['STUSAB'].to_pylist()[0], 'ak')
            self.assertEqual(table['B01001G_001'].to_pylist()[0], '0012')
            self.assertEqual(result['validation']['national_rows'], 2)
            self.assertEqual(result['validation']['unnamed_trailing_empty_tokens'], {'1': 54})
            index = sorted(acs.JURISDICTIONS).index('us')
            self.assertEqual(result['nested_member_runs'][index], [index + 1, index + 2, acs.ARCHIVE, member('us')])

    @unittest.skipUnless(pq, 'Requires the master PyArrow runtime')
    def test_bad_member_does_not_yield_a_receipt(self):
        for replacement in (b'ACSSF,2016e5,ak,000,0003,0000001,1,2\n',
                            b'ACSSF,2016m5,ak,000,0003,0000001,1\n',
                            b'ACSSF,2016e5,ak,000,0003,0000001\n',
                            source()['ak'] * 2,
                            source()['ak'] + source()['ak'].replace(b'0000001', b'0000002')):
            with self.fixture({'ak': replacement}) as bound, self.assertRaises(MasterDataError):
                acs.convert(bound, self.path.parent)
        with self.fixture() as bound, self.assertRaisesRegex(MasterDataError, 'size mismatch'):
            bound['metadata']['census_table']['native_partitions'][0]['size_bytes'] += 1
            acs.convert(bound, self.path.parent)
