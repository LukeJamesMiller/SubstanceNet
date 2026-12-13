import io
import unittest

from substancenet_census_readers import documentary_name, text_profile, ReadAllowanceExhausted

HEADER = 'GeoFIPS,GeoName,Region,TableName,LineCode,IndustryClassification,Description,Unit,' + ','.join(map(str, range(1969, 2023)))
ROW = '"00000",Area,0,CAINC35,10,,Transfers,Dollars,0,(D),' + ','.join([''] * 52)
FOOTER = '\n'.join(['"Note: See the included footnote file."', '"CAINC35: Personal current transfer receipts "', '"Last updated: November 16, 2023"', '"U.S. Bureau of Economic Analysis"'])


def profile(token='MDIV', trailer=FOOTER, limit=1):
    path = f'CAINC35.zip#CAINC35_{token}_1969_2022.csv'
    return text_profile(io.BytesIO(f'{HEADER}\n{ROW}\n{trailer}\n'.encode()),
                        {'path': path, 'format': 'csv'}, {'sample_rows': limit})


class ReaderCheck(unittest.TestCase):
    def test_footer_and_fields(self):
        for token in ('MDIV', 'CSA', 'MIC', 'MSA', 'PORT', '_ALL_AREAS', 'AK'):
            for limit in (1, 1000):
                with self.subTest(token=token, limit=limit):
                    result = profile(token, limit=limit)
                    self.assertTrue(result['schema_complete'])
                    self.assertEqual([f['name'] for f in result['fields']], HEADER.split(','))
                    self.assertEqual(result['row_count'], 1)
                    self.assertEqual(len(result['sampling']['non_tabular_notes']), 4)

    def test_unfinished_errors_are_not_accepted(self):
        for trailer in ('malformed', FOOTER + '\nextra', FOOTER.splitlines()[0]):
            with self.assertRaises(ValueError):
                profile(trailer=trailer)
        with self.assertRaises(ValueError):
            profile(token='UNKNOWN')

    def test_documentary_dispatch(self):
        for basename in ('apps-robots.txt', 'www-robots.txt'):
            self.assertTrue(documentary_name('itable/documentation/' + basename))
        self.assertFalse(documentary_name('itable/documentation/other.txt'))


if __name__ == '__main__':
    unittest.main()
