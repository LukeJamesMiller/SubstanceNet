import io
import unittest

from substancenet_census_readers import ReadAllowanceExhausted, text_profile
from substancenet_census_worker_saipe import LAYOUT


def inputs(year):
    name = f'est{year}all.txt'
    asset = {'path': name, 'format': 'txt',
             'local_path': f'/fixture/snapshots/first-2025-12/row_37/{name}'}
    record = bytearray(b' ' * 264)
    record[:6] = b'01   0'
    record[14:15] = b'0'
    record[23:24] = b'*'
    record[193:200] = b'Alabama'
    record[239:241] = b'AL'
    record[242:] = f'est{year}ALL.txt 22NOV2016'.encode()
    return asset, bytes(record) + b'\r\n'


class CheckSaipe(unittest.TestCase):
    def test_manifest_basename_profiles_all_fields(self):
        for year in (15, 16, 17):
            with self.subTest(year=year):
                asset, line = inputs(year)
                result = text_profile(io.BytesIO(line * 2), asset, {'sample_rows': 1}, name='display.txt')
                self.assertTrue(result['schema_complete'])
                self.assertEqual(result['row_count'], 2)
                self.assertEqual(len(result['fields']), 32)
                self.assertTrue(all(f['evidence'] == [f'snapshots/first-2025-12/row_37/{asset["path"]}', LAYOUT] for f in result['fields']))
                sample = result['sampling']
                self.assertFalse(sample['complete_field_statistics'])
                stats = {f['name']: f for f in sample['fields']}
                self.assertEqual(stats['all_ages_poverty_count_estimate']['observed_text_pattern'], 'numeric-like')
                self.assertEqual(stats['all_ages_poverty_count_90_ci_lower']['observed_special_tokens'], {'*': 1})
                self.assertEqual(stats['all_ages_poverty_count_90_ci_upper']['empty_string_count'], 1)

    def test_unfinished_on_malformed_record_cancellation_or_budget(self):
        asset, line = inputs(15)
        with self.assertRaisesRegex(ValueError, 'record 2'):
            text_profile(io.BytesIO(line + b'truncated'), asset, {})
        with self.assertRaises(InterruptedError):
            text_profile(io.BytesIO(line), asset, {}, cancelled=lambda: True)

        class EmptyBudget:
            def available(self):
                return 0

        with self.assertRaises(ReadAllowanceExhausted):
            text_profile(io.BytesIO(line), asset, {}, budget=EmptyBudget())


if __name__ == '__main__':
    unittest.main()
