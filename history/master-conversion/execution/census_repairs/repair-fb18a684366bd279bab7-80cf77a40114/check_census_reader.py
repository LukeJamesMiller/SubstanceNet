import io
import unittest

from substancenet_census_readers import ReaderUnavailable, documentary_name, profile_stream


class RetainedLicenseTest(unittest.TestCase):
    def test_license_is_documentary(self):
        path = 'snapshots/first-2025-12/row_27/ODbL-1.0.txt'
        self.assertTrue(documentary_name(path))
        text = io.BytesIO(b'## ODC Open Database License (ODbL)\n\nLicense terms\n')
        self.assertEqual(profile_stream(text, 'ODbL-1.0.txt', {'path': path}, {}), ([], 0))

    def test_native_fields_preserved(self):
        table = io.BytesIO(b'Area ID,Score,Suppression Flag\n001,0,\n002,,S\n')
        profiles, _ = profile_stream(table, 'areas.txt', {'path': 'fixture.zip'}, {})
        self.assertTrue(profiles[0]['schema_complete'])
        self.assertEqual([field['name'] for field in profiles[0]['fields']],
                         ['Area ID', 'Score', 'Suppression Flag'])

    def test_unknown_text_layout_stays_unfinished(self):
        name = 'ODbL-1.0-records.txt'
        self.assertFalse(documentary_name(name))
        with self.assertRaises(ReaderUnavailable):
            profile_stream(io.BytesIO(b'001  000\n002     \n'), name, {'path': 'fixture.zip'}, {})


if __name__ == '__main__':
    unittest.main()
