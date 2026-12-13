import io
import unittest
import zipfile

from substancenet_census_readers import (
    ReadAllowanceExhausted, ReaderUnavailable, profile_stream,
)


class AsrReaderTest(unittest.TestCase):
    def profile(self, year, member, content, **kwargs):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr(member, content)
        with zipfile.ZipFile(buffer) as archive, archive.open(member) as stream:
            return profile_stream(stream, member, {'path': f'row_46/asr-{year}.zip'},
                                  {'sample_rows': 10, 'source_row': 46}, **kwargs)[0]

    def test_monthly(self):
        prefix = b'350AK001011C9'
        header = prefix + b'0117000C  0'
        detail = prefix + b'0117011001' + b'01100000' + b'00000000' * 55
        extended = detail[:13] + b'9' + detail[13:]
        tables = self.profile(2017, '2017_ASRMONTHLY_NATIONAL_MASTER_FILE.txt',
                              (prefix + b'0017').ljust(471) + b'\n' + header.ljust(471) + b'\n' + detail + b'\n' + extended + b'\n')
        by_kind = {table['label']: table for table in tables}
        self.assertTrue(by_kind['monthly_header']['schema_complete'])
        fields = {field['name']: field for field in by_kind['monthly_header']['fields']}
        self.assertEqual(fields['juvenile_disposition_adult_court']['byte_end'], 71)
        fields = {field['name']: field for field in by_kind['offense_detail_extended']['fields']}
        self.assertEqual(fields['extended_monthly_geography_bytes']['byte_end'], 14)
        self.assertEqual(fields['arrest_slot_payload']['byte_start'], 25)
        self.assertEqual(fields['arrest_slot_payload']['byte_end'], 472)
        self.assertEqual(by_kind['offense_detail_extended']['sampling']['rows'], 1)

    def test_summary_and_unfinished(self):
        prefix = b'350AK001011C918'
        line = (prefix.ljust(22) + b'000').ljust(564) + b'\n'
        line += (prefix.ljust(22) + b'011').ljust(564) + b'\n'
        for product in ('1', '6', '12'):
            member = f'2018_ASR{product}MON_NATIONAL_MASTER_FILE.txt'
            tables = self.profile(2018, member, line)
            fields = {field['name']: field for field in tables[1]['fields']}
            self.assertEqual(fields['arrests_juvenile_white']['unit'], 'arrests')
            self.assertEqual(fields['arrests_adult_non_hispanic']['byte_end'], 544)
        with self.assertRaises(ReaderUnavailable):
            self.profile(2018, member, line[:-2] + b'\n')
        with self.assertRaises(InterruptedError):
            self.profile(2018, member, line, cancelled=lambda: True)

        class NoBudget:
            def reserve(self, amount):
                return False

        with self.assertRaises(ReadAllowanceExhausted):
            self.profile(2018, member, line, budget=NoBudget())


if __name__ == '__main__':
    unittest.main()
