import io
import unittest

from substancenet_census_readers import ReadAllowanceExhausted, text_profile

ASSET = {'path': 'snapshots/first-2025-12/row_37/est15all.txt', 'format': 'txt'}


def record():
    row = bytearray(b' ' * 264)
    row[:6] = b'01   1'
    row[14:15] = b'0'
    row[23:24] = b'.'
    row[193:207] = b'Autauga County'
    row[239:241] = b'AL'
    row[242:] = b'est15ALL.txt 22NOV2016'
    return bytes(row) + b'\n'


class SAIPE(unittest.TestCase):
    def test_schema_and_sample(self):
        result = text_profile(io.BytesIO(record() * 2), ASSET, {'sample_rows': 1})
        self.assertEqual(len(result['fields']), 32)
        self.assertEqual(result['row_count'], 2)
        self.assertTrue(result['schema_complete'])
        self.assertFalse(result['sampling']['complete_field_statistics'])
        fields = {row['name']: row for row in result['sampling']['fields']}
        self.assertEqual(fields['all_ages_poverty_count_estimate']['empty_string_count'], 0)
        self.assertEqual(fields['all_ages_poverty_count_90_ci_lower']['observed_special_tokens'], {'.': 1})
        self.assertEqual(fields['under_age_5_poverty_count_estimate']['empty_string_count'], 1)

    def test_malformed_after_sample(self):
        with self.assertRaisesRegex(ValueError, 'record 2'):
            text_profile(io.BytesIO(record() + record()[:-4]), ASSET, {'sample_rows': 1})

    def test_interrupted_and_exhausted(self):
        class Budget:
            def available(self):
                return 0
        with self.assertRaises(ReadAllowanceExhausted):
            text_profile(io.BytesIO(record()), ASSET, {}, Budget())
        with self.assertRaises(InterruptedError):
            text_profile(io.BytesIO(record()), ASSET, {}, cancelled=lambda: True)


if __name__ == '__main__':
    unittest.main()
