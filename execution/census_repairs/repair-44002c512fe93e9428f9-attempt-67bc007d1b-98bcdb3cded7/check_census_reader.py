import io
import unittest

from substancenet_census_readers import ReadAllowanceExhausted, text_profile


def fixture(year, county, count):
    prefix = f'01 {county:3} {count:>8}'
    record = prefix.ljust(193) + f'{"Example County":45} AL est{year}ALL.txt 22NOV2016'
    return record.encode('ascii') + b'\r\n'


def profile(year, data, **kwargs):
    return text_profile(io.BytesIO(data), {'format': 'txt', 'path': f'snapshots/first-2025-12/row_37/est{year}all.txt'}, {'sample_rows': 2}, **kwargs)


class SaipeTests(unittest.TestCase):
    def test_native_dispatch(self):
        for year in range(15, 26):
            with self.subTest(year=year):
                result = profile(year, fixture(year, 1, '0') + fixture(year, 3, '.') + fixture(year, 5, ''))
                self.assertTrue(result['schema_complete'])
                self.assertTrue(profile(year, fixture(year, 1, '0'), name='display.txt')['schema_complete'])
                self.assertEqual(result['row_count'], 3)
                fields = result['fields']
                self.assertEqual(len(fields), 32)
                self.assertEqual(fields[2]['name'], 'all_ages_poverty_count_estimate')
                self.assertEqual(fields[2]['unit'], 'people')
                self.assertTrue(fields[-1]['evidence'][-1].endswith('2025-estimate-layout.txt'))
                sample = result['sampling']
                self.assertFalse(sample['complete_field_statistics'])
                self.assertEqual(sample['fields'][2]['observed_special_tokens'], {'.': 1})
                self.assertEqual(sample['fields'][2]['empty_string_count'], 0)
                self.assertEqual(sample['fields'][2]['distinct_values_in_sample'], 2)
                self.assertEqual(sample['fields'][3]['empty_string_count'], 2)

    def test_unfinished(self):
        valid = fixture(15, 1, '0')
        with self.assertRaises(ValueError):
            profile(15, valid + b'truncated\n')
        with self.assertRaises(InterruptedError):
            profile(15, valid, cancelled=lambda: True)
        class Denied:
            def available(self):
                return 0
        with self.assertRaises(ReadAllowanceExhausted):
            profile(15, valid, budget=Denied())


if __name__ == '__main__':
    unittest.main()
