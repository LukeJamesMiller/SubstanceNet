"""Exercise explicit family requests, real receipts and the retained attempt book."""
import errno
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from next_agent.problem_policy import ProblemPolicy
from next_agent.problems import ProblemDeferred
from next_agent.repair_admission import IMPLEMENT, SOLVE
from next_agent.state import key, now, read
from next_agent.supervisor import Service


class FamilySelection(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        service = self.service = Service.__new__(Service)
        service.mutex = threading.RLock()
        service.work = service.task = Path(tmp.name)
        service.directory = service.work / 'controller'
        service.current = lambda: {'action':'run'}
        service.directions = {}
        service.safe = str
        service.conversion_futures = {}
        service._submit_conversion = Mock()  # No workers or model calls.
        self.jobs = sqlite3.connect(service.work / 'parallel_batches.sqlite3')
        self.addCleanup(self.jobs.close)
        self.jobs.executescript("""
            CREATE TABLE jobs(family, task_id, state, payload, updated_utc);
            CREATE INDEX jobs_task_state ON jobs(task_id,state);
        """)
        self.family = 'row-07-native'
        self.ids = ['t%03d'%i for i in range(209)]
        rows = [(self.family,t,'failed',json.dumps({'message':'layout mismatch '+t}),now())
                for t in self.ids]
        rows += [(self.family,'other','failed','{"message":"missing column"}',now()),
                 ('row-08-native','alien','failed','{"message":"layout mismatch"}',now()),
                 (self.family+'-private-pilot',self.ids[0],'validated','{}',now())]
        with self.jobs:
            self.jobs.executemany('INSERT INTO jobs VALUES(?,?,?,?,?)',rows)
        self.policy = service.problem_policy = ProblemPolicy(service)
        self.policy.discover(force=True)
        self.book = self.policy.book
        self.tools = {spec['name']:fn for spec,fn in service.domain_tools()}

    def select(self, limit):
        return {'failed_cohort':dict(family=self.family,error_literals=['layout','mismatch'],limit=limit)}

    def test_one_supervisor_selected_family_two_checkpoints_and_bounded_tool_results(self):
        existing = self.book.for_tables([self.ids[0]])[0]
        prior = self.book.begin(existing,'existing','Retained repair')
        with patch.object(self.book,'save',wraps=self.book.save) as save:
            result = self.tools['start_conversion'](None,'wide',self.select(209))
            self.assertEqual(save.call_count,2)  # Attempts, then durable receipt bindings.
            self.assertEqual(result['selected_ids'],209)
            self.assertEqual(result['original_problems'],209)
            path = Path(result['receipt'])
            receipt = read(path)
            self.assertEqual(receipt['table_ids'],self.ids)
            self.assertEqual(receipt['retry_scopes'][existing]['attempt_id'],prior['id'])
            self.assertEqual(self.tools['start_conversion'](None,'wide',self.select(209)),result)
            self.assertEqual(save.call_count,2)
        self.service._submit_conversion.assert_called_once()
        self.service.problem_policy = ProblemPolicy(self.service)
        self.assertEqual(self.service.problem_policy.book.records,self.book.records)
        resumed = self.tools['resume_conversion'](None,'resume',{'receipt_id':path.stem})
        self.assertEqual(resumed,result)
        self.assertLess(len(json.dumps(resumed)),1024)
        self.assertEqual(read(path),receipt)
        self.assertEqual(self.service._submit_conversion.call_count,2)
        self.assertIn('256',next(d['description'] for d,_ in self.service.domain_tools()
                                 if d['name']=='start_conversion'))

    def test_unrelated_failed_held_interrupted_and_deferred_are_never_substituted(self):
        deferred = self.book.for_tables(['t002'])[0]
        for i in range(5):
            a = self.book.begin(deferred,str(i),'repair')
            self.book.finish(deferred,a['id'],result='failed',evidence=['test result'])
        with self.jobs:
            self.jobs.execute("UPDATE jobs SET state='held' WHERE task_id='t001'")
            self.jobs.execute("UPDATE jobs SET state='interrupted' WHERE task_id='t003'")
        for limit in (0,True,257):
            with self.assertRaises(ValueError):
                self.policy.prepare_retry(None,'invalid',self.select(limit))
        with self.assertRaises(ProblemDeferred):
            self.policy.prepare_retry(None,'deferred',{'table_ids':['t002','t004']})
        selected = self.policy.prepare_retry(None,'family',self.select(256))
        self.assertEqual(selected['table_ids'],self.ids[:1]+self.ids[4:])
        self.assertEqual(self.book.get(deferred)['failures'],5)
        self.assertEqual(self.book.get(deferred)['state'],'deferred')

    def test_interrupted_requires_explicit_ids_with_same_active_attempt(self):
        first = self.policy.prepare_retry(None,'first',self.select(7))
        with self.jobs:
            self.jobs.execute("UPDATE jobs SET state='interrupted' WHERE family=? AND task_id<'t008'",(self.family,))
        for args in ({'table_ids':['t000','t008']}, {'table_ids':['t007']},
                     {'table_ids':['t000'],'retry':'--retry-failed'},
                     {'problem_id':next(iter(first['retry_scopes']))}):
            with self.assertRaises(ValueError):
                self.policy.prepare_retry(None,'refuse',args)
        resumed = self.policy.prepare_retry(None,'explicit',{'table_ids':self.ids[:7],'retry':None})
        self.assertIsNone(resumed['retry'])
        self.assertEqual(resumed['retry_scopes'],first['retry_scopes'])
        self.assertEqual(sum(len(p['attempts']) for p in self.book.records.values()),7)
        self.assertFalse(any(p['failures'] for p in self.book.records.values()))

    def test_shared_problem_has_one_attempt_in_implement_mode(self):
        with self.jobs:
            self.jobs.executemany("INSERT INTO jobs VALUES(?,?,'failed',?,?)",
                [(self.family,'group'+str(i),'{"message":"same cause"}',now()) for i in range(75)])
        self.policy.discover(force=True)
        changes = [('fix-'+str(i),'source-'+str(i),None,[],['receipt']) for i in range(15)]
        self.assertEqual(self.policy.admission.sync(changes)['mode'],IMPLEMENT)
        unrelated = self.book.for_tables(['other'])[0]
        with self.assertRaisesRegex(ValueError,'Implement fixes'):
            self.policy.begin(None,unrelated,'new','new investigation')
        args = self.select(256)
        args['failed_cohort']['error_literals'] = ['same cause']
        selected = self.policy.prepare_retry(None,'group',args)
        self.assertEqual(len(selected['table_ids']),75)
        self.assertEqual(len(selected['retry_scopes']),1)
        self.assertEqual(self.policy.admission.sync()['pending_fix_count'],15)
        for i in range(10):
            self.policy.admission.mark('fix-'+str(i),'rejected','Reviewed and unsuitable',['receipt'])
        self.assertEqual(self.policy.admission.sync()['mode'],SOLVE)

    def test_failure_before_checkpoint_preserves_prior_attempts_and_does_not_submit(self):
        existing = self.book.for_tables(['t000'])[0]
        self.book.begin(existing,'existing','retained')
        before = read(self.book.path)
        with patch.object(self.book,'save',side_effect=OSError('disk full')):
            with self.assertRaisesRegex(OSError,'disk full'):
                self.tools['start_conversion'](None,'full',self.select(209))
        self.assertEqual(self.book.data,before)
        self.assertEqual(read(self.book.path),before)
        self.service._submit_conversion.assert_not_called()

    def test_directory_sync_error_after_replace_preserves_reload_identity(self):
        real_save = self.book.save
        def synced_late():
            real_save()
            raise OSError('directory sync')
        with patch.object(self.book,'save',side_effect=synced_late):
            with self.assertRaisesRegex(OSError,'directory sync'):
                self.tools['start_conversion'](None,'sync',self.select(209))
        self.assertEqual(self.book.data,read(self.book.path))
        self.service._submit_conversion.assert_not_called()
        self.tools['start_conversion'](None,'sync',self.select(209))
        self.assertEqual(sum(len(p['attempts']) for p in self.book.records.values()),209)

    def test_full_disk_during_binding_keeps_durable_intent_for_explicit_resume(self):
        real_save = self.book.save
        def bind_fails():
            if self.service.conversion_requests():
                raise OSError(errno.ENOSPC,'disk full')
            real_save()
        with patch.object(self.book,'save',side_effect=bind_fails):
            with self.assertRaisesRegex(OSError,'disk full'):
                self.tools['start_conversion'](None,'bind',self.select(209))
        intent, = self.service.conversion_requests()
        self.assertEqual(intent['state'],'queued')
        self.service.problem_policy = ProblemPolicy(self.service)
        self.service.recover_conversion_queue()
        self.service._submit_conversion.assert_not_called()
        self.tools['resume_conversion'](None,'resume',{'receipt_id':key('bind')})
        self.service._submit_conversion.assert_called_once()
        self.assertEqual(self.service._submit_conversion.call_args.args[1],intent)
        book = self.service.problem_policy.book
        for identity, scope in intent['retry_scopes'].items():
            attempt = book.active(book.get(identity))
            self.assertEqual(attempt['id'],scope['attempt_id'])
            self.assertEqual(attempt['links']['conversion'],intent['receipt'])

    def test_stale_binding_cannot_be_replayed(self):
        with patch.object(self.book,'require',side_effect=ValueError('already resolved')):
            with self.assertRaisesRegex(ValueError,'already resolved'):
                self.service.start_conversion(table_ids=self.ids[:1],call_key='stale',
                    retry_scopes={'obsolete':{'attempt_id':'old','table_ids':self.ids[:1]}})
        self.assertEqual(self.service.resume_conversion(key('stale'))['state'],'not_required')
        self.service._submit_conversion.assert_not_called()
