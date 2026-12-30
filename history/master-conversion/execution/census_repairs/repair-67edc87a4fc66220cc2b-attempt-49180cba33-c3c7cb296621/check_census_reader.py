import tempfile
import unittest
from pathlib import Path
from substancenet_census_worker_county_climate import profile
import substancenet_census_inventory


class CountyClimate(unittest.TestCase):
    def test_native_layout_and_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'climdiv-pcpncy-v1.0.0-20261105'
            row = '01001011895' + ''.join(v.rjust(7) for v in ['0.00', '-9.99'] + ['2.96'] * 10) + '   \r\n'
            path.write_bytes((row * 2).encode())
            asset = {'path': path.name}
            result = profile(path, asset, {'sample_rows': 1}, None, None)
            self.assertEqual(len(result['fields']), 16)
            self.assertEqual(result['fields'][-1]['native_columns'], [89, 95])
            self.assertEqual(result['fields'][-1]['unit'], 'inches')
            self.assertEqual(result['sampling']['fields'][5]['observed_special_tokens'], {'-9.99': 1})
            self.assertEqual(result['sampling']['fields'][4]['observed_special_tokens'], {})
            self.assertIsNone(result['row_count'])
            self.assertFalse(result['sampling']['complete_record_count'])
            self.assertEqual(profile(path, asset, {}, None, None)['row_count'], 2)
            path.write_bytes((row + '01001011896\n').encode())
            with self.assertRaisesRegex(ValueError, 'invalid county climate record 2'):
                profile(path, asset, {'sample_rows': 1}, None, None)


if __name__ == '__main__':
    unittest.main()
