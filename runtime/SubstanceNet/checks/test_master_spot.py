"""Synthetic checks for pre-commit footer verification and bounded row samples."""
from copy import deepcopy
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pyarrow as arrow
import pyarrow.parquet as parquet

import substancenet_master_data as data
import substancenet_master_spot as spot


class SpotChecks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / 'output'
        self.path = self.root.parent / 'fixture.csv'
        self.descriptor = data.example_descriptor()
        self.descriptor['artifact']['path'] = str(self.path)
        self.descriptor['reader']['batch_rows'] = 4
        self.options = dict(task=self.descriptor['table_id'], asset=self.descriptor['source_occurrence_id'],
                            row=self.descriptor['source_row'], sample=True)

    def build(self, content=None):
        if content is not None:
            self.path.write_text(content, encoding='utf-8')
        output = data.build_table(self.descriptor, self.root, commit=False)
        self.receipt, self.manifest, _ = data._load_ready(self.root, output['ready_receipt'])
        self.output = data._input_path_for_file(self.root, self.manifest['data_files'][0])

    def check(self, **changes):
        return spot.check_output(self.root, self.receipt, self.manifest, **{**self.options, **changes})

    def test_three_groups_and_original_csv_lexemes(self):
        self.build('code,value\r\n001,"Line\r\ntwo"\r\n002,"hi,there"\r\n'
                   + ''.join(f'{i:03d},Peña-{i}\r\n' for i in range(3, 21)))
        self.assertEqual(self.check(), dict(files=1, groups_sampled=3, rows_sampled=9,
                                            source_values_checked=6))
        with patch.object(spot, '_sample', side_effect=AssertionError), \
                patch.object(spot, '_source_prefix', side_effect=AssertionError):
            self.assertEqual(self.check(sample=False), dict(files=1, groups_sampled=0, rows_sampled=0,
                                                            source_values_checked=0))
        self.path.unlink()
        self.assertEqual(self.check()['source_values_checked'], 0)

    def test_invalid_receipt_and_task_identity_before_sampling(self):
        self.build('code,value\n001,1\n')
        for key in ('task', 'asset', 'row'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check(sample=False, **{key: 'wrong'})
        self.receipt['table_id'] = 'other'
        with self.assertRaisesRegex(ValueError, 'table'):
            self.check(sample=False)

    def test_invalid_metadata_rejected_even_if_unsampled(self):
        self.build('code,value\n001,1\n')
        clean = self.manifest
        for section, key, value in (
                ((), 'physical_schema_sha256', '0' * 64), ((), 'field_count', 3),
                (('descriptor', 'fields', 0), 'arrow_type', 'int64'),
                (('descriptor', 'fields', 0), 'physical_column', 'value'),
                (('descriptor', 'reader'), 'expected_data_rows', 5),
                (('data_files', 0), 'artifact_id', 'other'),
                (('data_files', 0), 'row_count', 7),
                (('validation',), 'record_count_from_conversion', 2),
                (('record_identity',), 'flat_member_runs', [[2, 2, 'file']]),
                (('record_identity',), 'nested_member_runs', [[1, 2, 'archive', 'file']]),
                (('record_identity',), 'ordinal_runs', [[1, 2]])):
            with self.subTest(key=key):
                self.manifest = deepcopy(clean)
                node = self.manifest
                for part in section:
                    node = node[part]
                node[key] = value
                with self.assertRaises(ValueError):
                    self.check(sample=False)

    def test_actual_footer_and_page_contents_checked_independently(self):
        self.build('code,value\n001,secret\n')
        table = parquet.ParquetFile(self.output).read()
        parquet.write_table(table.slice(0, 0), self.output)
        with self.assertRaisesRegex(ValueError, 'row count'):
            self.check(sample=False)
        parquet.write_table(table.set_column(1, table.schema.field(1),
                          arrow.array(['1'], type=arrow.large_string())), self.output)
        with self.assertRaisesRegex(ValueError, '^Parquet value differs from local CSV sample$'):
            self.check()
        self.output.write_bytes(b'not a parquet file')
        with self.assertRaisesRegex(ValueError, '^Cannot verify receipt, Parquet metadata or sample$'):
            self.check(sample=False)

    def test_sparse_ordinals_cross_group_boundaries(self):
        self.build('code,value\n' + '001,test\n' * 10)
        self.path.unlink()
        table = parquet.ParquetFile(self.output).read()
        self.manifest['record_identity']['ordinal_runs'] = [[4, 5], [12, 16], [22, 24]]
        with self.assertRaisesRegex(ValueError, 'locator'):
            self.check()
        adjusted = table.set_column(0, table.schema.field(0),
                                    arrow.array([4, 5, 12, 13, 14, 15, 16, 22, 23, 24]))
        parquet.write_table(adjusted, self.output, row_group_size=4)
        self.assertEqual(self.check()['rows_sampled'], 8)

    def test_empty_table_and_truncated_csv_prefix(self):
        self.build('code,value\n')
        self.assertEqual(self.check(), dict(files=1, groups_sampled=0, rows_sampled=0,
                                            source_values_checked=0))
        self.build('code,value\n001,OK\n002,"text\n' + 'a' * 80000 + '"\n')
        self.assertEqual(self.check()['source_values_checked'], 2)

    def test_adopted_parquet_preserves_native_schema_without_ordinal(self):
        parquet.write_table(arrow.table({'code': [1, 2], 'value': [[1, 2], [3]]}), self.path)
        self.descriptor['reader'] = dict(format='parquet', adoption_mode='reference')
        self.build()
        self.assertEqual(self.check(), dict(files=1, groups_sampled=1, rows_sampled=2,
                                            source_values_checked=0))
        self.manifest['data_files'][0]['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Adopted Parquet identity'):
            self.check(sample=False)

    def test_adopted_duplicate_names_still_decode(self):
        parquet.write_table(arrow.Table.from_arrays([[1], [2]], names=['code', 'code']), self.path)
        self.descriptor['reader'] = dict(format='parquet', adoption_mode='copy')
        self.descriptor['fields'][1]['native_name'] = 'code'
        self.build()
        self.assertEqual(self.check()['rows_sampled'], 1)

    def test_empty_sheet_with_only_ordinal_column(self):
        self.build('code,value\n')
        self.manifest['descriptor'].update(reader=dict(format='xlsx', expected_data_rows=0), fields=[])
        self.manifest['field_count'] = self.manifest['validation']['field_count'] = 0
        self.manifest['record_identity']['ordinal_runs'] = []
        schema = arrow.schema([arrow.field(data.RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)])
        self.manifest['physical_schema_sha256'] = hashlib.sha256(schema.serialize().to_pybytes()).hexdigest()
        with parquet.ParquetWriter(self.output, schema):
            pass
        self.assertEqual(self.check(), dict(files=1, groups_sampled=0, rows_sampled=0,
                                            source_values_checked=0))

    def make_xls(self):
        import substancenet_master_formats as formats
        from test_native_layers import biff8_sheet
        payload, _ = biff8_sheet()
        self.path.write_bytes(payload)
        self.descriptor['artifact']['sha256'] = hashlib.sha256(payload).hexdigest()
        table = dict(name='Data', format='xls', schema_complete=True, row_count=4,
                     row=self.options['row'], table_id=self.options['task'], asset_id=self.options['asset'])
        self.descriptor['metadata']['census_table'] = table
        self.descriptor['reader'] = formats.prepare(table, self.descriptor['fields'], 'xls')
        self.build()
        # A final note follows the selected rows. The third row includes text
        # with leading zeros and the numeric cached result of a BIFF8 formula.
        self.manifest['validation']['worksheet_layout'] = dict(
            first_data_row=2, last_data_row=3, data_row_count=2)

    @unittest.skipUnless(importlib.util.find_spec('xlrd'), 'BIFF8 requires xlrd')
    def test_xls_data_rows_use_native_coordinates_and_cached_numeric_values(self):
        self.make_xls()
        self.assertEqual(self.check(), dict(files=1, groups_sampled=1, rows_sampled=2,
                                            source_values_checked=4))
        table = parquet.ParquetFile(self.output).read()
        for index, key, changed in ((1, 'text', '5'), (2, 'number', 5.0)):
            with self.subTest(key=key):
                field = table.schema.field(index)
                cells = table.column(index).to_pylist()
                cells[2][key] = changed
                rewritten = table.set_column(index, field, arrow.array(cells, type=field.type))
                parquet.write_table(rewritten, self.output, row_group_size=2)
                with self.assertRaisesRegex(ValueError, '^Parquet cell differs from local XLS sample$'):
                    self.check()
        rewritten = table.set_column(0, table.schema.field(0), arrow.array([1, 1, 3, 4]))
        parquet.write_table(rewritten, self.output, row_group_size=2)
        with self.assertRaisesRegex(ValueError, 'XLS row locator'):
            self.check()

    @unittest.skipUnless(importlib.util.find_spec('xlrd'), 'BIFF8 requires xlrd')
    def test_xls_bounds_and_fallback(self):
        self.make_xls()
        self.manifest['validation']['worksheet_layout']['last_data_row'] = 7
        with self.assertRaisesRegex(ValueError, 'Invalid XLS data row bounds'):
            self.check()
        del self.manifest['validation']['worksheet_layout']
        self.assertEqual(self.check()['source_values_checked'], 6)
        reader = self.manifest['descriptor']['reader']
        with patch('xlrd.open_workbook', side_effect=AssertionError):
            self.assertEqual(self.check(sample=False)['source_values_checked'], 0)
            self.assertIsNone(spot._xls_source(self.receipt, reader, {}, 200001, 1))
            oversized = dict(self.receipt, input_stat=dict(size=2 * 1024**2 + 1))
            self.assertIsNone(spot._xls_source(oversized, reader, {}, 4, 2))
            self.path.unlink()
            self.assertEqual(self.check()['source_values_checked'], 0)


if __name__ == '__main__':
    unittest.main()
