import tempfile
import unittest
import zipfile
from pathlib import Path

from substancenet_census_readers import text_profile


class BeaFooterCheck(unittest.TestCase):
    def profile(self, tail, limit=1000):
        member = 'CAINC35_AZ_1969_2022.csv'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'CAINC35.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr(member, 'GeoFIPS,GeoName,Region,TableName,LineCode,IndustryClassification,Description,Unit,1969,1970,1971\n04027,Yuma,,CAINC35,1,,Transfers,Dollars,0,(D),\n' + tail)
            with zipfile.ZipFile(path) as archive, archive.open(member) as stream:
                return text_profile(stream, {'path': path.name, 'format': 'csv'}, {'sample_rows': limit}, name=f'{path.name}#{member}')

    footer = 'Note: See the included footnote file.\nCAINC35: Personal current transfer receipts\nLast updated: November 16 2023\nU.S. Bureau of Economic Analysis\n'

    def test_footer_and_lookahead(self):
        for limit in (1, 1000):
            profile = self.profile(self.footer, limit)
            self.assertEqual(profile['row_count'], 1)
            self.assertEqual(len(profile['fields']), 11)
            self.assertEqual(len(profile['sampling']['non_tabular_notes']), 4)
            self.assertTrue(profile['sampling']['complete_record_count'])

    def test_bad_records_remain_errors(self):
        for tail in ('corrupt\n', self.footer + 'unexpected\n', self.footer.splitlines()[0] + '\n'):
            for limit in (1, 1000):
                with self.assertRaises(ValueError):
                    self.profile(tail, limit)


if __name__ == '__main__':
    unittest.main()
