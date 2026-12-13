import io
import unittest

from substancenet_census_readers import ReaderUnavailable, profile_stream


class SahieReader(unittest.TestCase):
    def test_native_header_and_sampling(self):
        fields = ['year', 'version', 'statefips', 'countyfips', 'geocat', 'NUI', 'flag', '']
        for extension, delimiter in [('csv', ','), ('txt', '|')]:
            with self.subTest(extension=extension):
                name = f'sahie_2014.{extension}'
                preamble = f'Filename:  {name}\r\nDescription: a, b\r\n'
                data = preamble + '\r\n'.join(delimiter.join(row) for row in [fields, ['2014', '', '01', '000', '40', '0', '*', ''], ['2014', '', '01', '001', '50', '', '', '']])
                profiles, _ = profile_stream(io.BytesIO(data.encode()), name, {'path': 'native.zip'}, {'sample_rows': 1})
                profile = profiles[0]
                self.assertEqual([field['name'] for field in profile['fields']], fields)
                self.assertTrue(profile['schema_complete'])
                self.assertIsNone(profile['row_count'])
                self.assertFalse(profile['sampling']['complete_object'])
                self.assertEqual(profile['sampling']['non_tabular_notes'][1]['text'], 'Description: a, b')
                with self.assertRaises(ReaderUnavailable):
                    profile_stream(io.BytesIO(preamble.encode()), name, {'path': 'native.zip'}, {})
                with self.assertRaises(ValueError):
                    profile_stream(io.BytesIO((data + '\r\n2014').encode()), name, {'path': 'native.zip'}, {})


if __name__ == '__main__':
    unittest.main()
