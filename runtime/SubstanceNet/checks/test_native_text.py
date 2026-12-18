"""Offline tests for the native text readers. No private inputs required."""
import hashlib
import io
from pathlib import Path
import tempfile
import tarfile
import unittest
import zipfile

from substancenet_master_data import MasterDataError, RECORD_ORDINAL_COLUMN
import substancenet_master_native_text as text

try:
    import pyarrow.parquet as parquet
except ImportError:
    parquet = None


def zipped(name, content):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        archive.writestr(name, content)
    return stream.getvalue()


def fields(names):
    return [dict(native_name=name, field_id=f'field-{i}', native_position=i,
                 master_column=f'c{i}') for i, name in enumerate(names, 1)]


class TextLayoutTests(unittest.TestCase):
    def test_http_request_is_not_a_climate_observation(self):
        for name in ('request', 'unknown', 'climdiv-fake-v1.0.0-20261207'):
            with self.assertRaisesRegex(MasterDataError, 'HTTP request'):
                text.options(dict(source_row=61, sheet=name), fields(text.NOAA_FIELDS))

    def test_gazetteer_sampling_encoding_changes(self):
        for year, encoding, separator in [(2016, 'latin-1', '\t'), (2017, 'latin-1', '\t'),
                                          (2018, 'utf-8-sig', '\t'), (2025, 'utf-8-sig', '|')]:
            reader = text.options(dict(source_row=6, encoding='utf-8-sig',
                                       zip_member=f'{year}_Gaz_counties_national.txt'), [])
            self.assertEqual((reader['encoding'], reader['delimiter']), (encoding, separator))


@unittest.skipUnless(parquet is not None, 'Requires the master PyArrow runtime')
class TextRoundTrips(unittest.TestCase):
    def read(self, source, name, data, names, sha=None, **options):
        reader = dict(format='native_extra', kind='text', source_row=source, sheet=name,
                      batch_rows=1, batch_bytes=1024, **options)
        with tempfile.TemporaryDirectory() as tmp:
            staging = Path(tmp)
            path = staging / 'frozen-input'
            path.write_bytes(data)
            descriptor = dict(artifact=dict(path=str(path), sha256=sha or hashlib.sha256(data).hexdigest()),
                              fields=fields(names), reader=reader)
            receipt = text.convert(descriptor, staging)
            table = parquet.read_table(staging / receipt['filename'])
            self.assertEqual(table.num_rows, receipt['row_count'])
            self.assertEqual(receipt['sha256'], hashlib.sha256((staging / receipt['filename']).read_bytes()).hexdigest())
            return receipt, table.to_pydict()

    def test_gazetteer_padding_and_latin1(self):
        member = '2016_Gaz_counties_national.txt'
        data = zipped(member, b'GEOID\tNAME\tINTPTLONG  \r\n35013\tDo\xf1a Ana\t-106.0   \r\n')
        receipt, rows = self.read(6, member, data, ['GEOID', 'NAME', 'INTPTLONG  '],
                                  zip_member=member, encoding='utf-8-sig', expected_rows=1)
        self.assertEqual(receipt['ordinal_runs'], [[2, 2]])
        self.assertEqual(rows, {RECORD_ORDINAL_COLUMN: [2], 'c1': ['35013'], 'c2': ['Doña Ana'], 'c3': ['-106.0   ']})

    def test_county_and_generic_delimited(self):
        for name, separator in [('county.tab', '\t'), ('nested/foo.psv', '|'), ('nested/bar.txt', ';'),
                                ('2025_Gaz_counties_national.txt', '|')]:
            source = 6 if name.startswith('2025') else 51
            data = f'GEOID{separator}NAME\n00123{separator}"x\ny"\n00123{separator}\n'.encode()
            member = None if name.endswith('.tab') else name
            receipt, rows = self.read(source, name, zipped(name, data) if member else data,
                                      ['GEOID', 'NAME'], zip_member=member)
            self.assertEqual(receipt['validation']['delimiter'], separator)
            self.assertEqual(rows, {RECORD_ORDINAL_COLUMN: [2, 3], 'c1': ['00123', '00123'], 'c2': ['x\ny', '']})

    def test_exact_tar_member(self):
        stream = io.BytesIO()
        body = b'id|value\n00001|.\n'
        info = tarfile.TarInfo('folder/source.psv')
        info.size = len(body)
        with tarfile.open(fileobj=stream, mode='w:gz') as archive:
            archive.addfile(info, io.BytesIO(body))
        _, rows = self.read(34, 'sample', stream.getvalue(), ['id', 'value'], tar_member=info.name)
        self.assertEqual(rows, {RECORD_ORDINAL_COLUMN: [2], 'c1': ['00001'], 'c2': ['.']})

    def test_mismatched_field_counts_digest_and_member(self):
        for data, kwargs, reason in [
            (b'a\tb\nshort\n', {}, 'fields'), (b'a\tb\n', dict(expected_rows=1), 'Expected'),
            (b'a\tb\n', dict(sha='0' * 64), 'SHA-256'), (b'b\ta\n', {}, 'header'),
            (zipped('members/input.txt', b'a|b\n'), dict(zip_member='input.txt'), 'exactly one')]:
            with self.subTest(reason=reason), self.assertRaisesRegex(MasterDataError, reason):
                self.read(51, 'sample.tab', data, ['a', 'b'], **kwargs)

    def test_jsonl_retains_first_line_and_exact_array_lexemes(self):
        payload = b'["GEOID","value"]\r\n["0007",1.230e+02]\n["A\\u0062",null]\n'
        receipt, rows = self.read(18, 'sample.jsonl', payload, ['position_1', 'position_2'], expected_rows=3)
        self.assertEqual(receipt['ordinal_runs'], [[1, 3]])
        self.assertEqual(rows['c1'], ['"GEOID"', '"0007"', '"A\\u0062"'])
        self.assertEqual(rows['c2'], ['"value"', '1.230e+02', 'null'])
        for malformed in (b'[1]', b'["a",]', b'["a",NaN]', b'[1,2] [3,4]', b'{}', b'\n'):
            with self.subTest(malformed=malformed), self.assertRaises(MasterDataError):
                self.read(18, 'sample.jsonl', malformed, ['position_1', 'position_2'])

    def test_jsonl_objects_reuse_existing_projection(self):
        _, rows = self.read(18, 'sample.jsonl', b'{"b":true,"a":"001"}\n', ['a', 'b'])
        self.assertEqual(rows, {RECORD_ORDINAL_COLUMN: [1], 'c1': ['"001"'], 'c2': ['true']})

    def test_noaa_keeps_all_fields_and_checks_padding(self):
        name = 'climdiv-tmpccy-v1.0.0-20261207'
        line = b'01001021995' + b'  34.10' * 11 + b' -99.99   \n'
        receipt, rows = self.read(61, name, line * 2, text.NOAA_FIELDS)
        self.assertEqual(rows[RECORD_ORDINAL_COLUMN], [1, 2])
        self.assertEqual(receipt['ordinal_runs'], [[1, 2]])
        self.assertEqual(rows['c16'][0], ' -99.99')
        self.assertEqual(''.join(rows[f'c{i}'][0] for i in range(1, 17)).encode() + b'   \n', line)
        for invalid in (line[:-1], line[:-4] + b'abc\n', b'A' + line[1:]):
            with self.assertRaisesRegex(MasterDataError, '99-byte'):
                self.read(61, name, invalid, text.NOAA_FIELDS)
