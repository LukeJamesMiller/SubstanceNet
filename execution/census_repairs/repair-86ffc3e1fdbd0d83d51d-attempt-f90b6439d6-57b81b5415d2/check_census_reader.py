import io
import unittest

from substancenet_census_readers import ReadAllowanceExhausted, text_profile

ASSET = {'path': 'private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-37/est25all.txt', 'format': 'txt'}


def fixture():
    record = bytearray(b' ' * 264)
    for start, token in [(1, b'01'), (4, b'001'), (15, b'0'), (24, b'*'),
                         (194, b'Example County'), (240, b'AL'),
                         (243, b'est25all.txt 20NOV2026')]:
        record[start - 1:start - 1 + len(token)] = token
    return bytes(record) + b'\n'


class SAIPEReaderCheck(unittest.TestCase):
    def test_production_alias(self):
        asset = dict(ASSET)
        profile = text_profile(io.BytesIO(fixture() * 2), asset, {'sample_rows': 1})
        self.assertTrue(profile['schema_complete'])
        self.assertEqual(profile['row_count'], 2)
        self.assertEqual(len(profile['fields']), 32)
        fields = {f['name']: f for f in profile['fields']}
        self.assertIn(asset['path'], fields['postal_state']['evidence'])
        self.assertEqual(fields['median_household_income_estimate']['unit'], 'USD')
        sampling = profile['sampling']
        self.assertFalse(sampling['complete_field_statistics'])
        samples = {f['name']: f for f in sampling['fields']}
        self.assertEqual(samples['all_ages_poverty_count_estimate']['empty_string_count'], 0)
        self.assertEqual(samples['all_ages_poverty_count_90_ci_lower']['observed_special_tokens'], {'*': 1})
        self.assertEqual(samples['all_ages_poverty_count_90_ci_upper']['empty_string_count'], 1)

    def test_incomplete_evidence_raises(self):
        with self.assertRaises(ValueError):
            text_profile(io.BytesIO(fixture() + b'truncated\n'), ASSET, {'sample_rows': 1})
        with self.assertRaises(InterruptedError):
            text_profile(io.BytesIO(fixture()), ASSET, {}, cancelled=lambda: True)
        class EmptyBudget:
            def available(self):
                return 0
        with self.assertRaises(ReadAllowanceExhausted):
            text_profile(io.BytesIO(fixture()), ASSET, {}, budget=EmptyBudget())


if __name__ == '__main__':
    unittest.main()
