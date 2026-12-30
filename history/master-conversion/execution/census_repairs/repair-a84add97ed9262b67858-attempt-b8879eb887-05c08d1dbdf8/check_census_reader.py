import tempfile
import unittest
import zipfile
from pathlib import Path

from substancenet_census_readers import archive_profile, profile_stream, ReadAllowanceExhausted
from io import BytesIO

ASSET = dict(path='row_46/asr-2017.zip', asset_id='asr', format='zip')
OPTIONS = dict(source_row=46)


def records():
    header = bytearray(b' ' * 564)
    header[:15] = b'350AK001011C917'
    header[22:25] = b'000'
    detail = header.copy()
    detail[18:25] = b'1110011'
    detail[40:49] = b'000000000'
    detail[58:67] = b'00000000A'
    return bytes(header) + b'\n' + bytes(detail) + b'\n'


def name(product):
    return f'2017_ASR{product}MON_NATIONAL_MASTER_FILE.txt'


class ASR(unittest.TestCase):
    def test_all_products(self):
        for product in ('1', '6', '12'):
            tables, read = profile_stream(BytesIO(records()), name(product), ASSET, OPTIONS)
            self.assertEqual(read, 1130)
            for table in tables:
                self.assertTrue(table['schema_complete'])
                self.assertEqual(table['row_count'], 1)
                self.assertEqual([i for f in table['fields'] for i in range(f['byte_start'], f['byte_end']+1)], list(range(1, 565)))
                self.assertIn('asr-help.zip#help/', table['evidence'][1])
            detail = tables[1]
            counts = [f for f in detail['fields'] if f['unit'] == 'arrests']
            self.assertEqual(len(counts), 56)
            stats = detail['sampling']['fields']
            self.assertEqual(stats[counts[0]['position']]['observed_text_pattern'], 'numeric-like')
            self.assertEqual(stats[counts[1]['position']]['observed_special_tokens'], {'         ': 1})
            self.assertEqual(stats[counts[2]['position']]['observed_text_pattern'], 'text')

    def test_pending_and_sample(self):
        tables, _ = profile_stream(BytesIO(records()), name('1'), ASSET, dict(OPTIONS, sample_rows=1))
        self.assertEqual(len(tables), 2)
        self.assertIsNone(tables[1]['row_count'])
        self.assertFalse(tables[1]['sampling']['complete_object'])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'asr-2017.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr(name('1'), records()[:-10])
            result = archive_profile(path, ASSET, OPTIONS)
            self.assertFalse(result['schema_complete'])
        class Exhausted:
            def available(self):
                return 0
        with self.assertRaises(ReadAllowanceExhausted):
            profile_stream(BytesIO(records()), name('1'), ASSET, OPTIONS, budget=Exhausted())
        with self.assertRaises(InterruptedError):
            profile_stream(BytesIO(records()), name('1'), ASSET, OPTIONS, cancelled=lambda: True)


if __name__ == '__main__':
    unittest.main()
