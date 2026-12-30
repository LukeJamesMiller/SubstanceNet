"""Offline checks for geography partition bindings and document-level XML."""
import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile

from substancenet_master_data import MasterDataError, RECORD_ORDINAL_COLUMN
from substancenet_master_partitions import convert, XML_BYTES, _xml_values

try:
    import pyarrow.parquet as pq
except ImportError:
    pq = None


class XmlBounds(unittest.TestCase):
    def test_declared_entities_rejected_in_both_byte_orders(self):
        sample = '<!DOCTYPE a [<!ENTITY x SYSTEM "file:///missing">]><a>&x;</a>'
        for encoding in ('utf-8', 'utf-16'):
            with self.assertRaisesRegex(MasterDataError, 'prohibited'):
                _xml_values(sample.encode(encoding), {'a': 1})

    def test_census_counts_must_match(self):
        with self.assertRaisesRegex(MasterDataError, 'counts'):
            _xml_values(b'<x><y/></x>', {'x': 1, 'x/y': 2})


@unittest.skipIf(pq is None, 'Parquet checks require pyarrow')
class Partitions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'archive.zip'

    def descriptor(self, table, names, **reader):
        return dict(artifact=dict(path=str(self.path), sha256=hashlib.sha256(self.path.read_bytes()).hexdigest()),
                    reader=dict(format='native_extra', batch_rows=5, batch_bytes=4096, **reader),
                    metadata=dict(census_table=table),
                    fields=[dict(native_name=name, master_column=name, field_id=str(i), native_position=i)
                            for i, name in enumerate(names, 1)])

    def test_document_hierarchy_and_original_bytes(self):
        payload = b'<ROOT name="file"><LINE>01</LINE><LINE>O&amp;M</LINE></ROOT>'
        with zipfile.ZipFile(self.path, 'w') as archive:
            archive.writestr('definition.xml', payload)
        expected = {'ROOT': 1, 'ROOT/@name': 1, 'ROOT/LINE': 2}
        table = dict(native_structure=dict(occurrences_by_path=expected))
        result = convert(self.descriptor(table, expected, kind='xml', zip_member='definition.xml'), self.root)
        row, = pq.read_table(self.root / result['filename']).to_pylist()
        self.assertEqual(row[XML_BYTES], payload)
        self.assertEqual(row['ROOT/@name'], [dict(ordinal=2, parent=1, text='file')])
        self.assertEqual(row['ROOT/LINE'], [dict(ordinal=3, parent=1, text='01'),
                                           dict(ordinal=4, parent=1, text='O&M')])

    def test_full_geography_member_order_and_lexical_fields(self):
        jurisdictions = ('ak al ar az ca co ct dc de fl ga hi ia id il in ks ky la ma md me mi mn mo ms '
                         'mt nc nd ne nh nj nm nv ny oh ok or pa pr ri sc sd tn tx us ut va vt wa wi wv wy').split()
        names = [f'column{i}' for i in range(53)]
        names[:5] = ['FILEID', 'STUSAB', 'SUMLEVEL', 'COMPONENT', 'LOGRECNO']
        names[9:11] = ['STATE', 'COUNTY']
        names[48:50] = ['GEOID', 'NAME']
        for year in (2016, 2020):
            prefix = 'geo/' if year == 2016 else ''
            members = [f'{prefix}g{year}5{j}.csv' for j in jurisdictions]
            with zipfile.ZipFile(self.path, 'w') as archive:
                for member, code in zip(reversed(members), reversed(jurisdictions)):
                    row = ['ACSSF', code.upper(), '040', '00', '0000001'] + [''] * 48
                    row[49] = '"Río, A"'
                    archive.writestr(member, (','.join(row) + '\r\n').encode('latin-1'))
                archive.writestr('other.xlsx', b'not a CSV')
            directory = members + ['other.xlsx']
            if year == 2016:
                table = dict(name='geo/*.csv', recorded_archive_profile=dict(
                    members=directory, csv_columns=53, csv_rows=53, rows_by_native_summary_level={'040': 53}))
            else:
                table = dict(name='geography CSV partitions', members=members, coverage=dict(year=year),
                             recorded_archive_profile=dict(members=54, member_names=directory))
            desc = self.descriptor(table, names, kind='geography')
            result = convert(desc, self.root)
            self.assertEqual(result['nested_member_runs'][-1], [53, 53, None, members[-1]])
            rows = pq.read_table(self.root / result['filename']).to_pylist()
            self.assertEqual([r['STUSAB'] for r in rows], [s.upper() for s in jurisdictions])
            self.assertEqual(rows[0]['LOGRECNO'], '0000001')
            self.assertEqual(rows[0]['NAME'], 'Río, A')
            self.assertEqual(rows[52][RECORD_ORDINAL_COLUMN], 53)
            directory.pop()
            with self.assertRaisesRegex(MasterDataError, 'directory'):
                convert(desc, self.root)
