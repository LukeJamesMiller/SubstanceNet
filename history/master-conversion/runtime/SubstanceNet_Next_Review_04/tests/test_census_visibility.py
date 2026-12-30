"""Read the real coverage fixture from the checkout's checks directory."""
import json
import threading
import unittest
from unittest.mock import patch

from next_agent import supervisor, production
import substancenet_master_coverage as coverage
import test_master_coverage as fixtures


class CensusVisibility(unittest.TestCase):
    def setUp(self):
        self.f = f = fixtures.FileCoverageTests()
        f.setUp()
        self.addCleanup(f.tearDown)
        self.s = s = supervisor.Service.__new__(supervisor.Service)
        s.work = s.task = s.state = s.repository = s.runtime = f.work
        s.current = lambda: {'action': 'stop'}
        s.conversion = s.conversion_call = s.session = None
        s.work_events = lambda: {'revision': 'retained'}
        s.last_issue, s.coverage, s.source_map = '', {}, {}
        s.probe = {'run_id': 'original'}
        s.mutex = threading.RLock()

    def observe(self):
        with patch.object(supervisor, 'status_document', return_value={}), \
                patch.object(coverage, 'collect_file_coverage', side_effect=AssertionError('unexpected refresh')), \
                patch.object(self.s, 'start_conversion', side_effect=AssertionError('unexpected work')):
            return self.s.compact_project()

    def test_saved_join_has_more_than_the_journal_without_creating_work(self):
        f = self.f
        f.asset('unmapped')
        f.asset('documentation', role='documentation')
        for name in ('reader', 'unadmitted', 'failed', 'direct', 'reference', 'complete'):
            f.asset(name)
            f.table(name, name, schema_complete=name != 'reader')
        f.finish_catalog()
        f.job('failed', 'failed')
        f.job('complete', 'validated')
        f.links([{'table_id': 'reference', 'state': 'request_metadata_reference'},
                 {'table_id': 'direct', 'state': 'candidate', 'physical_status': 'retained_output_candidate',
                  'manifest': 'table.json', 'output_root': 'existing'}])
        measured = coverage.collect_file_coverage(f.work, force=True)
        self.s.coverage = {'files': measured['files'], 'as_of': measured['as_of']}
        before = list(f.journal.execute('SELECT * FROM jobs'))
        helper = coverage.census_repair_candidates
        with patch.object(coverage, 'census_repair_candidates', wraps=helper) as calls:
            first = self.observe()
            self.assertEqual(first, self.observe())
            calls.assert_called_once_with(f.work, include_unadmitted=True)
        gaps = first['census_gaps']
        self.assertEqual(gaps['largest'], {'census-row-03-reader': 1, 'census-row-03-unadmitted': 1,
                                          'census-row-03-table-mapping': 1})
        self.assertEqual((gaps['tables'], gaps['files_without_tables']), (2, 1))
        self.assertEqual(first['file_coverage']['tables'], measured['tables'])
        self.assertEqual(gaps['as_of'], measured['as_of'])
        self.assertEqual(before, list(f.journal.execute('SELECT * FROM jobs')))
        self.assertFalse((f.work / 'problems.json').exists())
        f.job('unadmitted', 'validated')
        updated = coverage.collect_file_coverage(f.work, force=True)
        self.assertEqual(self.observe()['census_gaps']['tables'], 1)
        self.assertEqual(self.s.coverage['as_of'], updated['as_of'])

    def test_missing_and_changed_indexes_never_report_zero_gaps(self):
        f = self.f
        self.assertEqual(self.observe()['census_gaps']['state'], 'unavailable')
        self.assertFalse((f.work / 'file-coverage.sqlite3').exists())
        f.asset('A')
        f.table('T', 'A')
        f.finish_catalog()
        refresh = coverage.collect_file_coverage
        initial = refresh(f.work, force=True)
        def changed(work, **kwargs):
            f.job('T', 'validated')
            refresh(work, force=True)
            return []
        with patch.object(coverage, 'census_repair_candidates', side_effect=changed):
            self.assertEqual(self.observe()['census_gaps']['state'], 'changed_during_read')
        updated = self.observe()['census_gaps']
        self.assertNotEqual(initial['as_of'], updated['as_of'])
        self.assertEqual(updated['tables'], 0)

    def test_receipt_retains_table_counts_and_older_or_sparse_heartbeats_cannot_drop_them(self):
        measured = {'files': {'completed': 1}, 'as_of': '2026-12-16T09:01:51Z', 'tables': {'blocked': 3},
                    'worklist_path': 'file-coverage.sqlite3', 'journal': {'canonical_job_rows': 4}}
        receipt = production.coverage_receipt(dict(measured, private='sensitive'))
        self.assertEqual(receipt, measured)
        for entry in [receipt, {'as_of': measured['as_of']}, {'as_of': '2026-12-15', 'tables': {}}]:
            self.s.receive_conversion({'saved_file_coverage': entry})
        self.assertEqual(self.s.coverage, measured)
        self.assertNotIn('sensitive', json.dumps(self.s.coverage))
