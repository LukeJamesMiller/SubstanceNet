import gzip
from pathlib import Path
import tempfile
import unittest
import zipfile

from census_reader import _archive_profile, _text_table


class NativeLayouts(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def text(self, name, body, **options):
        path = self.root / name
        if name.endswith('.gz'):
            path.write_bytes(gzip.compress(body.encode()))
        else:
            path.write_text(body, encoding='utf-8')
        return _text_table(path, {'path': name, 'format': name.split('.', 1)[1]}, options, None)

    def test_crosswalk_glossary(self):
        table = '|'.join(['"STATEFP\n(INCITS38)"'] + [f'f{i}' for i in range(12)]) + '\n'
        table += '|'.join(['09'] * 13) + '\n'
        name = 'ct_cou_to_cousub_crosswalk.txt'
        profile = self.text(name, table + '\nGLOSSARY\nSTATEFP = State FIPS Code\n')
        self.assertEqual(profile['row_count'], 1)
        self.assertEqual(len(profile['fields']), 13)
        self.assertFalse(profile['sampling']['complete_object'])
        self.assertIn('GLOSSARY', profile['sampling']['layout_note'])
        with self.assertRaisesRegex(ValueError, 'has 1 fields'):
            self.text(name, table + 'BROKEN\nGLOSSARY\n')

    def test_headerless_adjacency(self):
        name = 'county_adjacency2010.txt'
        first = '"Autauga County, AL"\t01001\t"Autauga County, AL"\t01001\n'
        profile = self.text(name, first + '\t\t"Chilton County, AL"\t01021\n')
        self.assertEqual(profile['row_count'], 2)
        self.assertEqual([field['name'] for field in profile['fields']], [f'column_{i}' for i in range(1, 5)])
        self.assertEqual(profile['sampling']['fields'][0]['empty_string_count'], 1)
        with self.assertRaisesRegex(ValueError, 'has 3 fields'):
            self.text(name, first + '\t\tChilton\n')

    def test_hrsa_extra_header_token(self):
        header = ','.join([f'f{i}' for i in range(54)] + ['Data Warehouse Record Create Date', '']) + '\n'
        row = ','.join(['0'] * 54 + ['11/16/2025'])
        for name in ['2025-11-16-sites.csv.gz', 'Health_Center_Service_Delivery_and_LookAlike_Sites.csv']:
            with self.subTest(name=name):
                profile = self.text(name, header + row + '\n')
                self.assertEqual(profile['row_count'], 1)
                self.assertEqual(len(profile['fields']), 55)
                self.assertEqual(profile['fields'][-1]['name'], 'Data Warehouse Record Create Date')
                with self.assertRaisesRegex(ValueError, 'has 56 fields'):
                    self.text(name, header + row + ',unexpected\n')
        with self.assertRaisesRegex(ValueError, 'has 55 fields'):
            self.text('unrelated.csv', header + row + '\n')

    def test_pep_metadata_is_not_observations(self):
        stem = 'PEP_2015_PEPANNCHG.ST05'
        path = self.root / (stem + '.zip')
        metadata = stem + '_metadata.csv'

        def profile(data):
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr(metadata, 'GEO.id,Id\nGC.display-label,Geography,GC.display-label\n')
                archive.writestr(stem + '.csv', data)
            return _archive_profile(path, {'path': path.name, 'format': 'zip'}, {}, None, None)

        result = profile('GEO.id,respop72015\n0500000US01001,55035\n')
        self.assertTrue(result['complete_member_inventory'])
        self.assertIn('profile_exclusion', result['members'][0])
        self.assertEqual([(p['label'], p['row_count']) for p in result['member_profiles']], [(stem + '.csv', 1)])
        with self.assertRaisesRegex(ValueError, 'row width differs'):
            profile('GEO.id,respop72015\n0500000US01001\n')


if __name__ == '__main__':
    unittest.main()
