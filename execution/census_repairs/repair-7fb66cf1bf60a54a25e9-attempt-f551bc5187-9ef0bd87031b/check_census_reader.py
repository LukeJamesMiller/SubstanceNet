import csv
import gzip
import io
import unittest

from substancenet_census_readers import text_profile


class HrsaTest(unittest.TestCase):
    def profile(self, name, widths, sample_rows=1000):
        text = io.StringIO(newline='')
        writer = csv.writer(text)
        writer.writerow([f'Field {i}' for i in range(54)] + ['Data Warehouse Record Create Date', ''])
        record = ['0', '*'] + [''] * 52 + ['11/16/2025', '']
        writer.writerows(record[:width] for width in widths)
        data = text.getvalue().encode()
        if name.endswith('.gz'):
            data = gzip.compress(data)
        return text_profile(io.BytesIO(data), {'path': name, 'format': 'csv'}, {'sample_rows': sample_rows})

    def test_preserves_position_and_distinguishes_absence(self):
        for name in ('2025-11-16-sites.csv.gz', 'Health_Center_Service_Delivery_and_LookAlike_Sites.csv'):
            with self.subTest(name=name):
                result = self.profile(name, [55, 56])
                self.assertTrue(result['schema_complete'])
                self.assertEqual(len(result['fields']), 56)
                self.assertEqual(result['fields'][-1]['name'], '')
                self.assertEqual(result['fields'][-2]['name'], 'Data Warehouse Record Create Date')
                self.assertEqual(result['row_count'], 2)
                fields = result['sampling']['fields']
                self.assertEqual(fields[-1]['absent_position_count'], 1)
                self.assertEqual(fields[-1]['empty_string_count'], 1)
                self.assertEqual(fields[1]['observed_special_tokens'], {'*': 2})
                sampled = self.profile(name, [55, 55], 1)
                self.assertIsNone(sampled['row_count'])
                self.assertFalse(sampled['sampling']['complete_object'])

    def test_other_ragged_records_still_fail(self):
        with self.assertRaisesRegex(ValueError, 'has 54 fields'):
            self.profile('2025-11-16-sites.csv.gz', [55, 54], 1)
        with self.assertRaisesRegex(ValueError, 'has 55 fields'):
            self.profile('unrelated.csv', [55])


if __name__ == '__main__':
    unittest.main()
