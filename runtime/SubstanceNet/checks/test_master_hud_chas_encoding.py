"""CHAS CP1252 applies only to exact frozen county members and prefix profiles."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_master_batch import census_text_reader, hud_chas_sample_encoding


class HudChasEncodingTests(unittest.TestCase):
    cases = (
        ('f9dc0beda076f427713ef58e0e6862ad5335460b866d8c425904684c5662066e',
         '2013thru2017-050-csv/050/Table18C.csv', 'parse_hud_chas_county_2013_2017.py'),
        ('956498c1d14047d0789eb6486cbdad8d175dd13be58098e8b5d6e7295684517c',
         '050/Table1.csv', 'parse_hud_chas_county_2014_2018.py'),
        ('8e513c9b0fae21997c5253deb77c5f8eaa372127ad6e30843d57d87b7dad0bcf',
         '2016thru2020-050-csv/Table14B.csv', 'parse_hud_chas_county_archive.py'),
    )

    def test_exact_members_override_sample_without_changing_sample_metadata(self):
        for digest, member, collector in self.cases:
            with self.subTest(member=member):
                table = dict(format='zip', archive_member=member,
                             sampling=dict(encoding='utf-8-sig', complete_object=False, delimiter=','))
                reader = census_text_reader(table, archive_member=member)
                reader.update(hud_chas_sample_encoding(table, digest))
                self.assertEqual(reader['encoding'], 'cp1252')
                self.assertIn(collector, reader['encoding_evidence'])
                self.assertEqual(reader['delimiter'], ',')
                self.assertEqual(table['sampling']['encoding'], 'utf-8-sig')
                raw = b'001,Pe\xf1a,\x93name\x94,\r\n'
                self.assertEqual(raw.decode(reader['encoding']), '001,Peña,“name”,\r\n')
                self.assertEqual(raw.decode(reader['encoding']).encode(reader['encoding']), raw)
                with self.assertRaises(UnicodeDecodeError):
                    b'\x81'.decode(reader['encoding'])

    def test_no_override_for_unverified_archive_member_or_encoding(self):
        digest, member, _ = self.cases[0]
        sampling = dict(encoding='utf-8-sig', complete_object=False)
        table = dict(format='zip', archive_member=member, sampling=sampling)
        for other, candidate in (
            (table, '0' * 64),
            (table, self.cases[1][0]),
            (dict(table, archive_member='050/Table18C.csv'), digest),
            (dict(table, archive_member=member.replace('18C', '19')), digest),
            (dict(table, archive_member=member.replace('.csv', '.xlsx')), digest),
            (dict(table, sampling=dict(sampling, complete_object=True)), digest),
            (dict(table, sampling=dict(sampling, encoding='utf-16')), digest),
            (dict(table, sampling={}), digest),
        ):
            with self.subTest(table=other, digest=candidate):
                self.assertEqual(hud_chas_sample_encoding(other, candidate), {})
