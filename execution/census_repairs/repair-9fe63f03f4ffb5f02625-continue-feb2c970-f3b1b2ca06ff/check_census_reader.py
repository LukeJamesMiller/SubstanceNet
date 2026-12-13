import tempfile
import unittest
from pathlib import Path

from substancenet_census_inventory import profile_source


class NativeEvidence(unittest.TestCase):
    def profile(self, filename, text, row, **options):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / filename
            path.write_text(text, encoding='utf-8')
            asset = dict(asset_id='asset', product_id='product', path=filename,
                         local_path=str(path), role='original', format=path.suffix[1:],
                         size_bytes=path.stat().st_size, evidence=[filename], evidence_reference='fixture/' + filename, registered=True)
            result = profile_source(root, 'fixture', dict(row=row, assets=[asset]),
                                    root, options, None, None)
            return (dict(result['evidence_completion']), result['assets'][0]['role'],
                    [[field['name'] for field in schema['fields']] for schema in result['schemas']])

    def test_tab_full_header_with_sample(self):
        status, role, fields = self.profile('countypres.tab',
            'year\tcounty_fips\tflag\n2000\t01001\t\n2004\t01001\tX\n', 51, sample_rows=1)
        self.assertTrue(status['complete'])
        self.assertEqual(status['version'], 'native-evidence-2')
        self.assertEqual(fields, [['year', 'county_fips', 'flag']])

    def test_malformed_tab_remains_pending(self):
        status, _, _ = self.profile('countypres.tab', 'year\tcounty_fips\n2000\n', 51)
        self.assertFalse(status['complete'])
        self.assertEqual(status['assets_pending'], 1)

    def test_citations_are_documentary_not_table(self):
        text = 'Please cite the following papers:\t\nAuthor, Example paper\n'
        status, role, fields = self.profile('citations.txt', text, 53)
        self.assertTrue(status['complete'])
        self.assertEqual(role, 'documentation')
        self.assertEqual(fields, [])
        status, _, _ = self.profile('observations.txt', text, 53)
        self.assertFalse(status['complete'])


if __name__ == '__main__':
    unittest.main()
