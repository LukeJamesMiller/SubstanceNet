"""Check FCC token preservation, cursor bounds and exact JSON field matching."""
import json
import random
import unittest

import pyarrow as pa

from substancenet_master_data import MasterDataError
from substancenet_master_fcc_decode import decode

NAMES = [':id', 'provider_id', 'blockcode', 'business']
PAGE = dict(rows=1, first_cursor='r1', end_cursor='r1')


def read(data, names=NAMES, page=PAGE):
    arrays = decode(data, names, page)
    assert all(col.type == pa.large_string() for col in arrays)
    return [list(row) for row in zip(*(column.to_pylist() for column in arrays))]


class TestResponseTokens(unittest.TestCase):
    def test_compact_response_changes_layout(self):
        data = (b'[{":id":"r1","provider_id":"000","blockcode":"06","business":false},'
                b'{":id":"r2","provider_id":"001","business":true},'
                b'{"blockcode":"02","business":null,":id":"r3"}]')
        self.assertEqual(read(data, page=dict(PAGE, rows=3, end_cursor='r3')), [
            ['"r1"', '"000"', '"06"', 'false'],
            ['"r2"', '"001"', None, 'true'],
            ['"r3"', None, '"02"', 'null']])

    def test_original_lexemes_and_sparse_rows(self):
        data = br''' [
          { ":id":"r1", "provider_id": "00037", "blockcode" : "01\u0032", "business": null },
          { ":id":"r2", "blockcode" : "00\\14" },
          { "\u003aid":"r3", "business": -3.120e+01, "provider_id": "A\\B\"C\/D" }
        ] '''
        self.assertEqual(read(data, page=dict(PAGE, rows=3, end_cursor='r3')), [
            ['"r1"', '"00037"', r'"01\u0032"', 'null'],
            ['"r2"', None, r'"00\\14"', None],
            ['"r3"', r'"A\\B\"C\/D"', None, '-3.120e+01']])

    def test_shuffled_sparse_records_match_standard_encoder(self):
        randomizer = random.Random(11)
        names = [':id'] + [f'field{i}' for i in range(17)]
        options = [True, False, '001', 'μ', 'A\n\tB', '",}', None, 0, -5.25, '']
        rows = []
        for i in range(60):
            keys = names.copy()
            if i < 10:
                keys.reverse()
            elif i % 3 == 0:
                randomizer.shuffle(keys)
            rows.append({k: f'r{i}' if k == ':id' else randomizer.choice(options)
                         for k in keys if k == ':id' or randomizer.random() < 0.8})
        raw = json.dumps(rows, ensure_ascii=False).encode('utf-8')
        expected = [[json.dumps(r[k], ensure_ascii=False) if k in r else None for k in names]
                    for r in rows]
        self.assertEqual(read(raw, names, dict(rows=60, first_cursor='r0', end_cursor='r59')), expected)

    def test_reject_invalid_page_structure(self):
        for data in (b'{}', b'[]', b'[{},]', b'[{"provider_id":"missing cursor"}]',
                     b'[{":id":"r1","provider_id":"abc","provider_id":"def"}]',
                     br'[{":id":"r1","\u003aid":"r1"}]', b'[{":id":"r1","extra":0}]',
                     b'[{":id":"r1","business":01}]', b'[{":id":"r1","business":NaN}]',
                     br'[{":id":"r1","business":"\K"}]', b'[{":id":"r1",}]',
                     b'[{":id":"r1","provider_id":"\xff"}]', b'[{":id":"r1"}] trailing',
                     b'[{":id":"r1","blockcode":[]}]', b'[{":id":"r1"},{}]'):
            with self.subTest(data=data), self.assertRaises(MasterDataError):
                read(data)

    def test_reject_invalid_receipt(self):
        data = b'[{":id":"r1"}]'
        for change in [dict(first_cursor='r2'), dict(end_cursor='r2'), dict(rows=2),
                       dict(rows=0), dict(rows=True), dict(rows=50001)]:
            with self.subTest(change=change), self.assertRaises(MasterDataError):
                read(data, page=dict(PAGE, **change))
        with self.assertRaises(MasterDataError):
            read(data, names=NAMES+['business'])


if __name__ == '__main__':
    unittest.main()
