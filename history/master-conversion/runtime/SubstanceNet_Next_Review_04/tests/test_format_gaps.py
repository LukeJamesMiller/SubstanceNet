"""Exercise missing reader discovery with the real coverage writer, without payload reads."""
from concurrent.futures import Future
from pathlib import Path
from threading import RLock
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import substancenet_master_coverage as coverage
import test_master_coverage as fixtures

from next_agent import problems, supervisor
from next_agent.state import now, read
from next_agent.problem_policy import ProblemPolicy
from next_agent.problems import ProblemDeferred


class FormatGapTests(unittest.TestCase):
    def setUp(self):
        self.f = f = fixtures.FileCoverageTests()
        f.setUp()
        self.addCleanup(f.tearDown)
        self.service = SimpleNamespace(work=f.work, directory=f.work/'controller', task=f.work, safe=str)
        self.policy = ProblemPolicy(self.service)
        self.book = self.policy.book

    def add(self, table, fmt='xls', member=None, complete=True, role='original'):
        f = self.f
        f.asset('asset-' + table, role=role)
        f.table(table, 'asset-' + table, schema_complete=complete)
        f.catalog.execute("""UPDATE records SET payload=json_set(payload,'$.format',?,'$.archive_member',?)
                             WHERE catalog='tables' AND table_id=?""", (fmt, member, table))

    def snapshot(self):
        self.f.finish_catalog()
        result = coverage.collect_file_coverage(self.f.work, force=True)
        self.assertEqual(result["state"], "measured", result)

    def refresh(self):
        self.policy.discover(force=True)

    def problem(self, table):
        identity, = self.book.for_tables([table])
        return self.book.get(identity)

    def test_discover_all_ids_by_format_once_per_revision(self):
        names = ['sheet-%02d' % index for index in range(15)]
        for name in names:
            self.add(name)
        self.add('geo', 'zip', 'files/regional.gdb')
        self.add('county', 'zip', 'county.txt')
        self.add('schema', 'json', complete=False, role='metadata')
        self.add('done')
        self.f.job('done', 'validated')
        self.add('linked')
        self.add('reference')
        self.f.links([dict(table_id='linked', state='candidate', physical_status='retained_output_candidate',
                           output_root='output', manifest='TABLE.json'),
                      dict(table_id='reference', state='non_data_reference')])
        self.f.asset("unmapped")
        self.f.asset("notice", role='documentation')
        self.snapshot()
        with patch.object(problems, '_coverage_rows', wraps=problems._coverage_rows) as reader:
            self.refresh()
            with patch.object(self.book, 'save', side_effect=AssertionError('unchanged snapshot')):
                self.refresh()
            self.assertEqual(reader.call_count, 1)
        self.assertEqual(self.problem(names[0])['tables'], names)
        self.assertNotEqual(self.problem('geo')['id'], self.problem('county')['id'])
        self.assertEqual(self.problem('schema')['coverage_gap'], 'reader')
        self.assertFalse(self.book.for_tables(['done', 'reference', 'linked']))
        mapping, = [r for r in self.book.records.values() if r.get('assets')]
        self.assertEqual(mapping['assets'], ['unmapped'])
        self.assertEqual(mapping['tables'], [])
        self.assertEqual(self.book.view()['counts'], {'open': 5})
        self.assertFalse(any(r['attempts'] for r in self.book.records.values()))

    def test_live_admissions_and_resource_holds_win_over_an_old_snapshot(self):
        for name in ('active','valid','resource','failed','held','private'):
            self.add(name)
        self.snapshot()
        for name, state in [('active','running'), ('valid','validated'), ('failed','failed'), ('held','held')]:
            self.f.job(name, state, message=name)
        self.f.job('resource','held', hold_kind='resource')
        self.f.job('private', 'validated', family='source-private-pilot')
        self.refresh()
        self.assertFalse(self.book.for_tables(['valid','active','resource']))
        self.assertEqual(self.problem('held')['family'], 'row-03')
        self.assertEqual(self.problem('failed')['family'], 'row-03')
        self.assertEqual(self.book.gap_tables, {'private'})
        self.assertEqual(self.problem('private')['state'], 'open')
        self.assertFalse(any(r['family'].endswith('-private-pilot') for r in self.book.records.values()))

    def test_first_admission_has_no_retry_flag_and_no_failure(self):
        for name in ('one','two','failed'):
            self.add(name)
        self.f.job('failed','failed', message='conversion failure')
        self.snapshot()
        self.refresh()
        p = self.problem('one')
        for forbidden in ({'table_ids':['one','failed']}, {'table_ids':['one'],'retry':'--retry-failed'}):
            with self.assertRaises(ValueError):
                self.policy.prepare_retry(None,'mixed',forbidden)
        args = self.policy.prepare_retry(None,'first',{'problem_id':p['id']})
        self.assertEqual(args['table_ids'], ['one','two'])
        self.assertIsNone(args['retry'])
        self.f.job('one','validated')
        self.refresh()
        self.assertEqual(p['state'],'open')
        narrowed = self.policy.prepare_retry(None,'remaining',{'problem_id':p['id']})
        self.assertEqual(narrowed['table_ids'], ['two'])
        self.f.job('two','validated')
        self.refresh()
        self.assertEqual((p['state'],p['failures']), ('resolved',0))

    def test_resume_preserves_attempt_cap_and_problem_identity(self):
        self.add('held-back')
        self.snapshot()
        self.refresh()
        p = self.problem('held-back')
        for i in range(5):
            a = self.book.begin(p['id'], str(i), 'repair')
            self.book.finish(p['id'], a['id'], result='fixture')
        resumed = ProblemPolicy(self.service)
        resumed.discover(force=True)
        self.assertEqual(resumed.book.for_tables(['held-back']), [p['id']])
        with self.assertRaises(ProblemDeferred):
            resumed.prepare_retry(None,'sixth',{'table_ids':['held-back']})
        self.assertEqual(resumed.book.excluded_tables(), ['held-back'])

    def test_active_dispatch_does_not_register_runnable_tables(self):
        self.add('queued')
        self.add('incomplete',complete=False)
        self.snapshot()
        self.service.conversion = SimpleNamespace(done=lambda: False)
        self.refresh()
        self.assertFalse(self.book.for_tables(['queued']))
        self.assertEqual(self.problem('incomplete')['coverage_gap'], 'reader')
        self.service.conversion = None
        self.refresh()
        self.assertEqual(self.problem('queued')['coverage_gap'], 'unadmitted')

    def test_unmapped_asset_cannot_close_on_a_claim_or_partial_conversion(self):
        self.f.asset('missing')
        self.snapshot()
        self.refresh()
        issue, = self.book.records.values()
        attempt = self.book.begin(issue['id'],'first','Recover the table')
        with self.assertRaises(ValueError):
            self.book.finish(issue['id'], attempt['id'], resolved=True)
        self.f.table('recovered','missing')
        self.snapshot()
        self.refresh()
        self.assertEqual(issue['state'], 'open')
        self.f.job('recovered','validated')
        self.snapshot()
        self.refresh()
        self.assertEqual(issue['state'],'resolved')
        self.assertEqual(issue['mapping_outcomes']['missing']['state'],'completed')

    def test_unresolved_private_work_does_not_count_as_an_original(self):
        self.add('private')
        self.f.job('private','validated',family='source-private-unresolved')
        self.snapshot()
        self.refresh()
        self.assertEqual(self.problem('private')['coverage_gap'], 'unadmitted')
        current = coverage.collect_file_coverage(self.f.work, force=True)
        self.assertEqual(current['files']['completed'], 0)
        self.assertEqual(current['journal']['ignored_pilot_rows'], 1)

    def test_saved_conversion_replay_and_partial_first_admission(self):
        for name in ('a','b','c'):
            self.add(name)
        self.snapshot()

        def submit(run):
            future = Future()
            future.set_result(run())
            return future

        def controller():
            service = supervisor.Service.__new__(supervisor.Service)
            service.work = service.task = service.state = self.f.work
            service.repository = service.runtime = self.f.work
            service.probe = {}
            service.directory = self.service.directory
            service.safe = str
            service.current = lambda: {'action':'run'}
            service.mutex = RLock()
            service.conversion_futures = {}
            service.conversion = None
            service.conversions = SimpleNamespace(submit=submit)
            service.problem_policy = ProblemPolicy(service)
            service.recover_conversion_queue()
            return service, {spec['name']:fn for spec,fn in service.domain_tools()}

        def convert(*args, **kwargs):
            states = expected.pop(0)
            self.assertEqual(args[6], [])
            self.assertEqual(args[7], list(states))
            self.assertEqual(kwargs['retry'], '--retry-failed' if list(states)==['b'] else None)
            for name,state in states.items():
                if state:
                    self.f.job(name,state,message='sample issue')
                    with self.f.journal:
                        self.f.journal.execute('UPDATE jobs SET updated_utc=? WHERE task_id=?',(now(),name))
            return {'returncode':0, 'operation_id':str(len(expected))}

        service, tools = controller()
        identity, = service.problem_policy.book.for_tables(['a'])
        args = {'table_ids':['a','b','c'], 'source_rows':[], 'retry':None,
                'problem_id':identity, 'failed_cohort':None, 'target_free_gib':12}
        with patch.object(service,'_submit_conversion') as queue:
            first = tools['start_conversion'](None,'first',args)
            self.assertEqual(first, tools['start_conversion'](None,'first',args))
            queue.assert_called_once()
        path = Path(first['receipt'])
        self.assertEqual(read(path)['table_ids'], ['a','b','c'])
        self.assertIsNone(read(path)['retry'])
        expected = [{'a':'validated','b':'failed','c':None}, {'c':'validated'}, {'b':'validated'}]
        with patch.object(supervisor.production,'run_conversion',side_effect=convert):
            _, tools = controller()
            tools['resume_conversion'](None,'resume',{'receipt_id':path.stem})
            self.assertEqual(read(path)['state'],'returned')
            self.assertEqual(set(read(path)['table_outcomes']), {'a','b'})
            service, tools = controller()
            for call in ('never-admitted','failed'):
                summary = tools['start_conversion'](None, call, {**args,'table_ids':[]})
                self.assertEqual(read(summary['receipt'])['state'],'returned')
        self.assertEqual(expected, [])
        record = service.problem_policy.book.get(identity)
        self.assertEqual((record['state'], record['failures'], len(record['attempts'])), ('resolved',0,1))

    def test_failed_first_admission_matches_only_its_native_error(self):
        self.add('a')
        self.add('b')
        self.snapshot()
        self.refresh()
        p = self.problem('a')
        self.f.job('a', 'failed', family='row-03-xls', message='missing columns')
        self.f.job('b', 'failed', family='row-03-xls', message='unknown formula')
        self.snapshot()
        resumed = ProblemPolicy(self.service)
        result = resumed.prepare_retry(None, 'repair', {'failed_cohort':{
            'family':'row-03-xls', 'error_literals':['missing columns'], 'limit':5}})
        self.assertEqual(result['table_ids'], ['a'])
        self.assertEqual(result['retry'], '--retry-failed')
        self.assertEqual(result['problem_id'], p['id'])
        item, = resumed.book.view()['open']
        self.assertEqual(item['current_failed_jobs'], 2)
        self.assertEqual(item['sample_failure']['family'], 'row-03-xls')
