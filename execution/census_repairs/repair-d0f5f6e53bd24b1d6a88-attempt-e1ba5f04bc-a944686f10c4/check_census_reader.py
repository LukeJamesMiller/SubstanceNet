import tempfile
import unittest
from pathlib import Path

from substancenet_census_inventory import profile_source

BODY = ('This file matches each county to a climate division.\n'
        'Divisions were matched based on the counties centroid.\n\n'
        'POSTAL_FIPS_ID NCDC_FIPS_ID CLIMDIV_ID\n'
        '01033 01033 0101\n01059 01059 0101\n  \n')


class DenyRead:
    def reserve(self, amount):
        return False


class CountyReaders(unittest.TestCase):
    def run_profile(self, body=BODY, **options):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        assets = []
        for name, text in [('county-readme.txt', 'NOAA native layout documentation\n'),
                           ('county-to-climdivs.txt', body)]:
            path = root / name
            path.write_text(text)
            assets.append(dict(path=name, local_path=str(path), asset_id=name,
                               product_id=name, role='original', format='txt', registered=True,
                               evidence_reference=name, evidence=[name]))
        return profile_source(root, 'fixture', dict(row=61, assets=assets), root, options, None, None)

    def test_native_table_and_document(self):
        result = self.run_profile(sample_rows=1)
        self.assertTrue(result['evidence_completion']['complete'])
        self.assertEqual(result['evidence_completion']['version'], 'native-evidence-2')
        self.assertEqual(result['assets'][0]['role'], 'documentation')
        table, = result['tables']
        self.assertTrue(table['schema_complete'])
        self.assertIsNone(table['row_count'])
        self.assertFalse(table['sampling']['complete_field_statistics'])
        fields = next(s['fields'] for s in result['schemas'] if s['schema_id'] == table['schema_id'])
        self.assertEqual([f['name'] for f in fields], ['POSTAL_FIPS_ID', 'NCDC_FIPS_ID', 'CLIMDIV_ID'])
        self.assertTrue(all('county-to-climdivs.txt' in f['evidence'] for f in fields))
        full = self.run_profile()
        self.assertEqual(full['tables'][0]['row_count'], 2)

    def test_unfinished_work(self):
        for result, kind in [(self.run_profile(probe_budget=DenyRead()), 'resource'),
                             (self.run_profile(BODY.replace('01059 01059 0101', '01059 01059')), 'execution')]:
            completion = result['evidence_completion']
            self.assertFalse(completion['complete'])
            pending, = completion['pending']
            self.assertEqual(pending['kind'], kind)
            self.assertEqual(pending['path'], 'county-to-climdivs.txt')


if __name__ == '__main__':
    unittest.main()
