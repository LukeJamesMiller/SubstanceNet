"""Exercise source-row mapping with local temporary FBI-shaped files."""
from array import array
import csv
from io import TextIOWrapper, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import warnings
from zipfile import ZipFile, ZIP_DEFLATED

import pyarrow as pa
import pyarrow.parquet as pq

import substancenet_master_fbi_ordinals as mapping


class SourcePositions(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root/'input.zip'
        self.parts = []
        self.rows = [('2021','1','00010','1.000','2','0009'),
                     ('2021','1','00011','','','0009'),
                     ('2021','1','00010','1.00','2','0010')]

    def archive(self, rows, member=mapping.MEMBER, header=None, repeat=False):
        content = StringIO(newline='')
        writer = csv.writer(content, quoting=csv.QUOTE_ALL)
        writer.writerow(mapping.HEADERS[member] if header is None else header)
        writer.writerows(rows)
        with ZipFile(self.source, 'w', compression=ZIP_DEFLATED) as out:
            out.writestr('NIBRS_PROPERTY.csv', 'unrelated')
            out.writestr(member,content.getvalue().encode('utf-8-sig'))
            if repeat:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore',UserWarning)
                    out.writestr(member,content.getvalue())

    def part(self, rows, names=mapping.NATIVE):
        path = self.root/f'{len(self.parts)}.parquet'
        columns = list(zip(*rows,strict=True))
        table = pa.table([pa.array(col) for col in columns], names=names)
        pq.write_table(table,path,row_group_size=1)
        self.parts.append(path)

    def legacy(self,count=3,member=mapping.MEMBER):
        return mapping.legacy_ordinals(self.source,self.parts,member,count)

    def recorded(self,count=3):
        return mapping.recorded_ordinals(self.parts,count)

    def test_bom_quoted_header_and_reordered_parts(self):
        self.archive(self.rows)
        self.part(self.rows[2:])
        self.part(self.rows[:2])
        self.assertEqual(self.legacy(),array('I',[3,1,2]))

    def test_legacy_uppercase_uses_record_not_physical_line(self):
        member='TX/'+mapping.MEMBER
        self.rows[0]=('2020','1','00010','1.00\r\n0','2','0009')
        self.archive(self.rows,member)
        self.part(self.rows)
        self.assertEqual(self.legacy(member=member),array('I',[1,2,3]))

    def test_resolve_native_fields_by_name(self):
        self.archive(self.rows)
        self.part([r[::-1] for r in self.rows],mapping.NATIVE[::-1])
        self.assertEqual(self.legacy(),array('I',[1,2,3]))

    def test_quantity_format_and_padding_are_significant(self):
        self.archive(self.rows)
        self.part([('2021','1','00010','1.00','2','0009')]+self.rows[1:])
        with self.assertRaisesRegex(ValueError,'Unmatched'):
            self.legacy()

    def test_missing_and_repeated_member(self):
        self.part(self.rows)
        self.archive(self.rows,'TX/'+mapping.MEMBER)
        with self.assertRaisesRegex(ValueError,'one copy'):
            self.legacy()
        self.archive(self.rows,repeat=True)
        with self.assertRaisesRegex(ValueError,'one copy'):
            self.legacy()
        with self.assertRaisesRegex(ValueError,'Unrecognized'):
            self.legacy(member='../'+mapping.MEMBER)

    def test_duplicate_source_and_collection(self):
        self.part([self.rows[0]]*3)
        self.archive([self.rows[0]]*3)
        with self.assertRaisesRegex(ValueError,'Ambiguous'):
            self.legacy()
        self.archive(self.rows)
        with self.assertRaisesRegex(ValueError,'Unmatched'):
            self.legacy()

    def test_source_and_collection_counts(self):
        self.archive(self.rows)
        self.part(self.rows[:2])
        with self.assertRaisesRegex(ValueError,'remain'):
            self.legacy()
        for count in [2,4,0,-1,True]:
            with self.assertRaises(ValueError):
                self.legacy(count)

    def test_reject_wrong_header_and_width(self):
        self.part(self.rows)
        self.archive(self.rows,header=mapping.NATIVE[::-1])
        with self.assertRaisesRegex(ValueError,'header'):
            self.legacy()
        self.archive([self.rows[0][:-1]]+self.rows[1:])
        with self.assertRaisesRegex(ValueError,'width'):
            self.legacy()

    def test_reject_invalid_encoding(self):
        with ZipFile(self.source,'w') as out:
            out.writestr(mapping.MEMBER,b'\xff and invalid data')
        with self.assertRaisesRegex(ValueError,'decode'):
            self.legacy()

    def test_null_does_not_replace_empty(self):
        self.archive(self.rows)
        self.part([self.rows[0],('2021','1','00011',None,'','0009'),self.rows[2]])
        with self.assertRaisesRegex(ValueError,'null'):
            self.legacy()

    def test_recorded_crosses_parts(self):
        self.part([('1',),('2',)],['source_record_number'])
        self.part([('3',)],['source_record_number'])
        self.assertEqual(self.recorded(),array('I',[1,2,3]))
        for count in [2,4,0,-1]:
            with self.assertRaises(ValueError):
                self.recorded(count)

    def test_recorded_wrong_types_and_orders(self):
        for values in (['1','2','1'],['1','3','2'],['1','2','03'],['1',None,'3'],[1,2,3]):
            self.parts.clear()
            self.part([(value,) for value in values],['source_record_number'])
            with self.assertRaises(ValueError):
                self.recorded()

    def test_recorded_missing_column(self):
        self.part(self.rows)
        with self.assertRaisesRegex(ValueError,'Missing'):
            self.recorded()


if __name__=='__main__':
    unittest.main()
