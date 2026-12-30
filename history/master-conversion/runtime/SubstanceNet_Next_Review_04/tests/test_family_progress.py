"""Replay distinct control and retry cases without production data or model calls."""
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from next_agent import agent, supervisor
from next_agent.problem_policy import ProblemPolicy
from next_agent.state import now, write


class FamilyProgress(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.service=SimpleNamespace(directory=self.root/'test',work=self.root,task=self.root,safe=str,directions={})
        self.policy=ProblemPolicy(self.service)
        self.family='row-07-native'
        with sqlite3.connect(self.root/'parallel_batches.sqlite3') as db:
            db.execute('create table jobs(family text, task_id text, state text, payload text, updated_utc text)')
            for i in range(17):
                db.execute('insert into jobs values (?,?,?,?,?)',(self.family,'t%02d'%i,'failed',
                         json.dumps({'message':f'member {i} column mismatch'}),now()))
            db.execute('insert into jobs values (?,?,?,?,?)',('row-08-json','other','failed',
                       json.dumps({'message':'column mismatch'}),now()))
        self.args={'failed_cohort':{'family':self.family,'error_literals':['column mismatch'],'limit':8}}
        self.policy.discover(force=True)
        self.book=self.policy.book

    def test_summary_shows_other_families_without_merging_scopes(self):
        view=self.book.view(2)
        self.assertEqual(view['counts']['open'],18)
        self.assertEqual(view['open_families'][0],{'family':self.family,'problems':17,'linked_tables':17})
        self.assertEqual({p['family'] for p in view['open']},{self.family,'row-08-json'})
        self.assertFalse(any(p['attempts'] for p in self.book.records.values()))

    def test_disjoint_explicit_selections_preserve_queued_and_deferred_scopes(self):
        identity=self.book.for_tables(['t08'])[0]
        for i in range(5):
            a=self.book.begin(identity,'attempt-'+str(i),'scoped repair')
            self.book.finish(identity,a['id'],result='failed',evidence=['receipt'])
        first=self.policy.prepare_retry(None,'first',self.args)
        first['receipt']='first.json'
        self.policy.bind_conversion(first)
        with self.assertRaisesRegex(ValueError,'already has a queued'):
            self.policy.prepare_retry(None,'explicit',{'table_ids':first['table_ids']})
        second=self.policy.prepare_retry(None,'second',self.args)
        second['receipt']='second.json'
        self.policy.bind_conversion(second)
        self.assertEqual(first['table_ids'],['t%02d'%i for i in range(8)])
        self.assertEqual(second['table_ids'],['t%02d'%i for i in range(9,17)])
        self.assertTrue(first['retry_scopes'].keys().isdisjoint(second['retry_scopes']))
        self.assertEqual(self.book.get(identity)['failures'],5)
        self.assertEqual(self.book.get(identity)['state'],'deferred')
        self.assertEqual(self.book.get(self.book.for_tables(['other'])[0])['attempts'],[])
        with self.assertRaises(ValueError):
            self.policy.prepare_retry(None,'third',self.args)
        summary=supervisor.conversion_summary(first)
        self.assertEqual((summary['receipt'],summary['selected_ids'],summary['original_problems']),('first.json',8,8))
        self.assertNotIn('table_ids',summary)
        self.assertEqual(len(first['table_ids']),8)

    def test_status_and_shared_blocker_are_not_failed_interventions(self):
        identity=self.book.for_tables(['t02'])[0]
        a=self.book.begin(identity,'a','investigation')
        self.book.attach(identity,a['id'],'local:x','job')
        self.book.attach(identity,a['id'],'child','repair-1')
        path=self.service.directory/'sessions'/'repair-1'
        write(path/'session.json',{'state':'blocked','updated_utc':'1','result':{'evidence':['dependency.log']}})
        write(path/'review.json',{'recorded_utc':'2','disposition':'blocked'})
        jobs=SimpleNamespace(status=lambda job:dict(state='completed',result={'exit_code':0},output_path='status.log'),
                             path=lambda job:self.root)
        session=SimpleNamespace(runtime=SimpleNamespace(jobs=jobs,repair_futures={}))
        for name in ('status.log','dependency.log'):
            with self.assertRaisesRegex(ValueError,'linked, settled'):
                self.policy.finish_attempt(session,identity,'failed','test',[name])
            self.assertEqual(self.book.get(identity)['failures'],0)
        jobs.status=lambda job:dict(state='failed',result={'exit_code':1},output_path='targeted-test.log')
        result=self.policy.finish_attempt(session,identity,'failed','Scoped regression still fails',['targeted-test.log'])
        self.assertEqual(self.book.get(identity)['failures'],1)

    def test_shell_shows_family_and_results_public_status_keeps_only_counts(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from next_agent.owner import display
        record={'receipt':'private/path','state':'returned','finished_utc':'fixture-time',
                'table_ids':['private-id','another-id'],'failed_cohort':{'family':self.family,'error_literals':['secret']},
                'invocation':{'validated_tables':1,'interrupted_tables':1,'note':'private'}}
        document={'latest_cohort':supervisor.conversion_summary(record),'problems':self.book.view(),
                  'repair_admission':{'mode':'implement_fixes','pending_fix_count':6}}
        shell=StringIO()
        with redirect_stdout(shell):display(document)
        for word in (self.family,'validated 1','interrupted 1','6 pending fixes'):
            self.assertIn(word,shell.getvalue())
        public=supervisor.Service.cohort_report(document)
        for word in ('2 selected IDs','validated 1','interrupted 1'):
            self.assertIn(word,public)
        for word in (self.family,'private','secret','another-id'):
            self.assertNotIn(word,public)

    def test_named_supervisor_wait_preserves_the_target_and_wakes_on_idle(self):
        for role,seconds,reason in [('supervisor',2,'conversion_queue_idle'),('repair',60,None)]:
            clock=SimpleNamespace(t=0)
            def advance(x):
                clock.t=round(clock.t+x,4)
            runtime=agent.Runtime.__new__(agent.Runtime)
            runtime.jobs=SimpleNamespace(status=lambda identity:{'state':'running','job_id':identity})
            runtime.action=lambda:'run'
            runtime.owner_directions=lambda:{'revision':'retained'}
            runtime.conversion_active=lambda:clock.t<2
            session=agent.Session.__new__(agent.Session)
            session.role=role
            session.identity=role
            session.runtime=runtime
            session.tools=agent.BASE_TOOLS
            with patch.object(agent,'time',SimpleNamespace(monotonic=lambda:clock.t,sleep=advance)):
                result=session.call_tool({'name':'wait','call_id':'fixture',
                                          'arguments':json.dumps({'identity':'job','seconds':60})})
            self.assertEqual(clock.t,seconds)
            self.assertEqual(result['state'],'running')
            self.assertEqual(result.get('wake_reason'),reason)


if __name__=='__main__':
    unittest.main()
