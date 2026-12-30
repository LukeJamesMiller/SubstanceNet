import unittest
from unittest.mock import patch

import substancenet_census_analysis as a


class CountedKeys(list):
    passes = 0

    def __iter__(self):
        self.passes += 1
        return super().__iter__()


class AnalysisTest(unittest.TestCase):
    @a._bounded_working_set
    def test_prepare_reuses_domains_and_indexes_contribution_memberships(self):
        keys = CountedKeys(['é', 'x', 'x', 0, None])
        rows = [dict(row=1, tables=[dict(table_id='t', row_count=0, key_summaries=[
            dict(complete=True, namespace='county', evidence=['receipt'], values=keys),
            dict(complete=False, namespace='county', evidence=['sample'], values=['ignored'])])],
            fields=[dict(name='county', field_id='f')],
            schemas=[dict(schema_id='s', fields=[dict(name='county', field_id='f'), 'value'])]),
            dict(row=2, collection_state='Excluded from first version')]
        domains = list(a._recorded_domains(rows))
        expected = sorted({a._encoded(value) for value in ['é', 'x', 0, None]})
        self.assertEqual(list(domains[0]['values']), expected)
        self.assertEqual(domains[0]['domain_id'], a._identity('key-domain', [1, 't', domains[0]['dimensions'], expected]))
        self.assertEqual(len(domains), 1)
        relationships = a.build_relationships(rows)
        with patch.object(a, '_read_recorded_domains', side_effect=AssertionError('repeated extraction')):
            first, excluded = a._contributions(rows, [], relationships, {'source_rows': [1]})
        self.assertEqual(keys.passes, 1)
        self.assertEqual(first['schema_field_entries'], 2)
        self.assertEqual(first['example_native_record_counts'][0]['row_count'], 0)
        self.assertEqual(first['relationship_ids'], [a._identity('source-assessment', 1)])
        comparison, = first['recorded_key_coverage_effects']
        self.assertEqual(comparison['source_keys'], 4)
        self.assertEqual(comparison['new_keys_above_available_baseline'], 0)
        self.assertFalse(comparison['alignment_established'])
        self.assertEqual(excluded['table_records'], 0)
        self.assertEqual(excluded['recorded_key_coverage_effects'], [])


if __name__ == '__main__':
    unittest.main()
