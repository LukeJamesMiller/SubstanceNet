"""Eviction Lab dictionaries are private references, not duplicate CSV tables."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_master_batch import selected_table
import substancenet_master_coverage as coverage
import test_master_coverage as fixtures


BINDINGS = (
    ('09f2dff519bee9a28e5eef9f', '151ec3d92d9733d7f6417161',
     'f9c9a6c215fe6dc1acdae52a', '20218ba70e3c535138b698dc', 'allstates_monthly_county_2020_2021'),
    ('95edbac983292223c3ff31e3', '52fe9c6b3ca7c8fa1bea48af',
     'eafd12a4823783146943a3c3', 'b676a215c7c8a400e59ad415', 'all_sites_weekly_county_2020_2021'),
    ('abe4a3299866f68cbc362f50', 'b64318cfea4a0f698f194c48',
     '6c28b7c2b7b5d4867bb28655', '8468c8210040db631e86530d', 'allstates_weekly_county_2020_2021'),
    ('ccbb88b10f94015c03072006', '52fe9c6b3ca7c8fa1bea48af',
     '9128e47d257d5fed4fc9e425', 'b676a215c7c8a400e59ad415', 'all_sites_monthly_county_2020_2021'),
)


def dictionary_cases():
    for base, suffix, asset, schema, stem in BINDINGS:
        canonical = f'row-45-table-{base}'
        yield canonical, dict(table_id=f'{canonical}-{suffix}', row=45, format='csv',
                              asset_id=f'row-45-asset-{asset}', schema_id=f'row-45-schema-{schema}',
                              name=f'{stem}.csv', schema_complete=True,
                              evidence=[f'snapshots/first-2025-12/row_45/{stem}.variables.json'])


class EvictionDictionaryDispatch(unittest.TestCase):
    def test_exact_references_are_not_selected_even_for_scoped_retry(self):
        cfg = dict(source_row=45, family='row-45-csv', census_dispatch=True, native_formats=['csv'],
                   crosswalk_only=False, workbook_only=False, json_only=False, gzip_only=False, zip_csv_only=False)
        for canonical, table in dictionary_cases():
            alias = table['table_id']
            with self.subTest(alias=alias):
                self.assertFalse(selected_table(table, cfg))
                self.assertFalse(selected_table(table, dict(cfg, table_ids=(alias,))))
                physical = dict(table, table_id=canonical, evidence=[table['evidence'][0].replace('.variables.', '.issues.')])
                self.assertTrue(selected_table(physical, dict(cfg, table_ids=(canonical,))))
                for change in (dict(table_id=f'{canonical}-different'), dict(asset_id='other-asset'),
                               dict(schema_id='other-schema'), dict(evidence=['other.variables.json'])):
                    self.assertTrue(selected_table(dict(table, **change), cfg), change)


class EvictionDictionaryCoverage(unittest.TestCase):
    def test_reference_reclassifies_aliases_without_rewriting_failed_jobs(self):
        fixture = fixtures.FileCoverageTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        links = []
        cases = list(dictionary_cases())
        for canonical, table in cases:
            asset, alias = table['asset_id'], table['table_id']
            fixture.asset(asset)
            fixture.table(canonical, asset)
            fixture.table(alias, asset)
            fixture.job(canonical, 'validated', family='row-45-csv')
            fixture.job(alias, 'failed', family='row-45-csv')
            links.append(dict(table_id=alias, state='variable_dictionary_reference', source_row=45,
                              evidence=table['evidence'][0], canonical_table_id=canonical,
                              release_disposition='private_review'))
        fixture.finish_catalog()
        fixture.links(links)
        with patch.object(coverage, 'REFERENCE_STATES', coverage.REFERENCE_STATES - {'variable_dictionary_reference'}), \
                patch.object(coverage, 'DIRECT_LINK_RULESET', 1):
            old = coverage.collect_file_coverage(fixture.work, force=True)
        self.assertEqual(old['files']['partial'], 4)
        current = coverage.collect_file_coverage(fixture.work, force=True)
        self.assertEqual(current['files']['completed'], 4)
        self.assertEqual(current['tables']['with_output_evidence'], 4)
        self.assertEqual(current['tables']['non_data_references'], 4)
        self.assertEqual(current['tables']['blocked'], 0)
        self.assertEqual(fixture.journal.execute(
            "SELECT state,COUNT(*) FROM jobs GROUP BY state ORDER BY state").fetchall(),
            [('failed', 4), ('validated', 4)])
