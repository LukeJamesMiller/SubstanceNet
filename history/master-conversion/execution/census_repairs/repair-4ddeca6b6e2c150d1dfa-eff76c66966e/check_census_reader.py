import tempfile
import unittest
from pathlib import Path

from substancenet_census_readers import ReadAllowanceExhausted, text_profile


class PermitsReaderTest(unittest.TestCase):
    def profile(self, leaf=None, row=None, budget=None, sample_rows=100):
        groups = ['Survey', 'FIPS', 'FIPS', 'Region', 'Division', 'County', '']
        for heading in ['1-unit', '2-units', '3-4 units', '5+ units', '1-unit rep', '2-units rep', '3-4 units rep', ' 5+units rep']:
            groups.extend([heading, '', ''])
        leaf = leaf or ['Date', 'State', 'County', 'Code', 'Code', 'Name'] + ['Bldgs', 'Units', 'Value'] * 8
        row = row or ['2024', '72', '001', ' ', ' ', 'County'] + ['0', '', '*'] * 8
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / '2024islandareas.txt'
            path.write_text(','.join(groups[:-2]) + '\n' + ','.join(leaf) + '\n \n' + ','.join(row) + '\n')
            return text_profile(path, {'path': path.name, 'format': 'txt'}, {'sample_rows': sample_rows}, budget)

    def test_native_header_and_observations(self):
        profile = self.profile(sample_rows=1)
        self.assertTrue(profile['schema_complete'])
        self.assertEqual(profile['row_count'], 1)
        self.assertEqual(len(profile['fields']), 30)
        self.assertEqual(profile['fields'][2]['description'], 'FIPS / County')
        self.assertEqual(profile['fields'][6]['native_group_heading'], '1-unit')
        self.assertEqual(profile['fields'][29]['native_group_heading'], ' 5+units rep')
        stats = profile['sampling']['fields']
        self.assertEqual(stats[6]['observed_text_pattern'], 'numeric-like')
        self.assertEqual(stats[7]['empty_string_count'], 1)
        self.assertEqual(stats[8]['observed_special_tokens'], {'*': 1})

    def test_short_row_and_incomplete_header_remain_errors(self):
        with self.assertRaisesRegex(ValueError, 'has 1 fields'):
            self.profile(row=['2024'])
        with self.assertRaisesRegex(ValueError, 'two-tier header'):
            self.profile(leaf=['Date'])

    def test_allowance_exhaustion_remains_pending(self):
        class Denied:
            def available(self):
                return 0

        with self.assertRaises(ReadAllowanceExhausted):
            self.profile(budget=Denied())


if __name__ == '__main__':
    unittest.main()
