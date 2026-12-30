"""Offline fixtures for the two forms of ACS operational JSON."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from substancenet_master_data import MasterDataError, RECORD_ORDINAL_COLUMN
import substancenet_master_native_json as native

try:
    import pyarrow.parquet as pq
except ImportError:
    pq = None


class ACSJson(unittest.TestCase):
    def test_exact_pair_lexemes_and_duplicates(self):
        payload = r'{"selected":[["a\"b","0001"],["a\"b","0001"],["\u0041","\u0032"]]}'
        rows = list(native._records(payload, 'selected', ['position_1','position_2']))
        self.assertEqual(rows, [[r'"a\"b"','"0001"'], [r'"a\"b"','"0001"'], [r'"\u0041"',r'"\u0032"']])
        scalar = list(native._records('{"available_sequence_ids":["0001","0010"]}', 'available_sequence_ids', ['$value']))
        self.assertEqual(scalar, [['"0001"'],['"0010"']])

    def test_exact_metadata(self):
        values = list(native._records('{"ids":[1],"count":1.50e+01,"extra":{ "a" : 2 },"missing":null}',
                                      'object metadata',['extra','missing','count']))
        self.assertEqual(values, [['{ "a" : 2 }','null','1.50e+01']])

    def test_refuse_ambiguous_or_incomplete_scope(self):
        for text, name, keys in [
            ('{"selected":[["A"]]}','selected',['position_1','position_2']),
            ('{"selected":[["A",1]]}','selected',['position_1','position_2']),
            ('{"selected":[]}', 'selected', ['position_1','position_2']),
            ('{"a":1,"a":2}', 'object metadata', ['a']),
            ('{"a":1}', 'unknown', ['a']),
            ('{"available_sequence_ids":[1]}', 'available_sequence_ids', ['$value']),
            ('{"year":2020,"pooled_period":["a","b"]}', 'native-originals/2018/reading.json', ['$value','year']),
            ('{"year":2020,"pooled_period":["a","b"],"x":[]}', 'native-originals/2020/reading.json', ['$value','year']),
        ]:
            with self.subTest(text=text), self.assertRaises(MasterDataError):
                list(native._records(text,name,keys))

    @unittest.skipUnless(pq, 'Requires PyArrow')
    def test_reading_order_and_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            stage = Path(folder)
            payload = json.dumps({'year':2020,'pooled_period':['2016-01-01','2020-12-31'],'reader':None}).encode()
            (stage/'input').write_bytes(payload)
            descriptor = dict(artifact=dict(path=str(stage/'input'), sha256=hashlib.sha256(payload).hexdigest()),
                              reader=dict(source_row=47, kind='native_json', sheet='native-originals/2020/reading.json',
                                          expected_rows=3, batch_rows=1),
                              fields=[dict(native_name=k, master_column=k, field_id=k, native_position=i)
                                      for i,k in enumerate(['$value','reader','year'])])
            receipt = native.convert(descriptor,stage)
            result = pq.read_table(stage/receipt['filename']).to_pydict()
            self.assertEqual(result,{RECORD_ORDINAL_COLUMN:[1,2,3], '$value':['"2016-01-01"','"2020-12-31"',None],
                                     'reader':[None,None,'null'], 'year':[None,None,'2020']})
            descriptor['reader']['expected_rows']=4
            with self.assertRaisesRegex(MasterDataError,'row count'):
                native.convert(descriptor,stage)
            descriptor['artifact']['sha256']='0'*64
            with self.assertRaisesRegex(MasterDataError,'SHA-256'):
                native.convert(descriptor,stage)
