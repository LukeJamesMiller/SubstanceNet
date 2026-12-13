import io
import unittest

from substancenet_census_readers import ReadAllowanceExhausted, text_profile


def record(year):
    line = bytearray(b' ' * 264)
    for start, value in [(1,b'01'), (4,b'  1'), (8,b'       0'), (17,b'       *'),
                         (134,b' 56580'), (194,b'Example County'), (240,b'AL'),
                         (243,f'est{year}ALL.txt 22NOV2016'.encode())]:
        line[start-1:start-1+len(value)] = value
    return bytes(line) + b'\r\n'


def profile(year, body, **kwargs):
    return text_profile(io.BytesIO(body), {'path': f'snapshots/first-2025-12/row_37/est{year}all.txt',
                                           'format': 'txt'}, {'sample_rows': 1}, **kwargs)


class FixedWidth(unittest.TestCase):
    def test_failed_editions(self):
        for year in (15, 16, 17):
            with self.subTest(year=year):
                result = profile(year, record(year) * 2)
                self.assertTrue(result['schema_complete'])
                self.assertEqual(result['row_count'], 2)
                self.assertEqual(len(result['fields']), 32)
                self.assertEqual(result['fields'][2]['unit'], 'people')
                self.assertEqual(result['fields'][-1]['name'], 'filename_and_creation_date_tag')
                sample = result['sampling']
                self.assertFalse(sample['complete_field_statistics'])
                self.assertEqual(sample['fields'][2]['empty_string_count'], 0)
                self.assertEqual(sample['fields'][3]['observed_special_tokens'], {'*': 1})
                self.assertEqual(sample['fields'][23]['empty_string_count'], 1)

    def test_truncated_record_after_sample(self):
        with self.assertRaisesRegex(ValueError, 'record 2'):
            profile(15, record(15) + record(15)[:100])

    def test_exhausted_allowance(self):
        class NoBudget:
            def available(self):
                return 0
        with self.assertRaises(ReadAllowanceExhausted):
            profile(17, record(17), budget=NoBudget())


if __name__ == '__main__':
    unittest.main()
