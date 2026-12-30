"""Regression counterexamples for the installed-runtime recovery (zero paid inference)."""
import json
import sqlite3
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock
from concurrent.futures import Future

from next_agent.agent import Runtime, Session
from next_agent.demo import ScriptedModel, finish, shell_python
from next_agent.problems import ProblemDeferred
from next_agent.problem_policy import ProblemPolicy
from next_agent.repair_admission import RepairAdmission, SOLVE, IMPLEMENT, patch_key
from next_agent.state import key, write, read, now
from next_agent.supervisor import Service, ASTRA, SOL, RELOAD_EXIT, supervise, launch, ASSIGNMENT
from next_agent import supervisor, production, owner


class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.work=self.root/'work';self.work.mkdir()
        self.service=SimpleNamespace(directory=self.root/'private',task=self.root/'task',work=self.work,safe=str,directions={'revision':'initial'})
        self.policy=ProblemPolicy(self.service)
        self.backend=ScriptedModel({})
        self.runtime=Runtime(self.service.directory,self.work,'Astra owns task',self.backend,problem_service=self.policy)
        self.runtime.__enter__();self.addCleanup(self.runtime.__exit__,None,None,None)
        self.s=Session(self.runtime,'supervisor','objective')
        self.a=self.policy.book.register('native-a','bad header',['a'])
        self.b=self.policy.book.register('native-b','other defect',['b'])

    def test_blocked_reports_do_not_select_or_charge_unrelated_problems(self):
        self.policy.begin(self.s,self.a,'existing','Inspect existing evidence')
        for i in range(11):
            self.s.state['model_calls']=i
            self.assertIsNone(self.policy.blocked(self.s,'Same shared controller prerequisite',False))
        self.assertEqual(self.policy.book.get(self.a)['failures'],0)
        self.assertEqual(self.policy.book.get(self.b)['attempts'],[])
        self.assertEqual(self.policy.book.get(self.a)['state'],'open')
        with self.assertRaisesRegex(ValueError,'linked, settled'):
            self.policy.finish_attempt(self.s,self.a,'failed','No intervention ran',['imaginary.log'])

    def test_shared_child_blocked_and_patch_pending_do_not_count(self):
        a=self.policy.begin(self.s,self.a,'child-start','Investigate native reader')
        child='repair-'+key('child-start');path=self.service.directory/'sessions'/child/'session.json'
        self.policy.book.attach(self.a,a['id'],'child',child)
        write(path,{'state':'blocked','updated_utc':now(),'result':{'summary':'Shared prerequisite','evidence':[]}})
        self.policy.poll_children();self.policy.review_problem({'identity':child,'disposition':'blocked','note':'Missing shared prerequisite','evidence':[]})
        self.assertEqual(self.policy.book.get(self.a)['failures'],0)
        with self.assertRaises(ValueError):self.policy.finish_attempt(self.s,self.a,'failed','Bare blocked return',[str(path)])
        self.policy.finish_attempt(self.s,self.a,'inconclusive','Shared prerequisite, no reader intervention',[str(path)])
        self.assertEqual(self.policy.book.get(self.a)['attempts'][-1]['state'],'inconclusive')
        a=self.policy.begin(self.s,self.a,'child-start-2','Return proposed patch')
        self.policy.book.attach(self.a,a['id'],'child',child)
        workspace=path.parent/'workspace';workspace.mkdir();proposal=workspace/'reader.patch'
        proposal.write_bytes(b'--- a/reader.py\n+++ b/reader.py\n@@ -1 +1 @@\n-old\n+new\n')
        write(path,{'state':'complete','updated_utc':now(),'result':{'summary':'Patch ready; validation pending','evidence':[str(proposal)]}})
        self.policy.review_problem({'identity':child,'disposition':'needs_followup','note':'Test production','evidence':[str(proposal)]})
        self.assertEqual(self.policy.book.get(self.a)['failures'],0)
        self.assertEqual(self.policy.refresh_admission()['pending_fix_count'],1)

    def test_five_actual_failed_jobs_and_exact_owner_release(self):
        # Real local command is executed for each distinct intervention and
        # produces a settled result; the supervisor adjudicates its relevance.
        for i in range(5):
            call='attempt-'+str(i);cmd=shell_python(f"print('reader approach {i} failed its assertion'); raise SystemExit(1)")
            args={'command':cmd,'purpose':'Execute distinct scoped reader repair test','problem_id':self.a,'fix_id':None}
            self.policy.authorize_local(self.s,call,args)
            job=self.runtime.jobs.start(call,self.s.identity,cmd,self.work,args['purpose'])
            deadline=time.monotonic()+5
            while self.runtime.jobs.status(job['job_id'])['state'] not in ('failed','completed') and time.monotonic()<deadline:time.sleep(.02)
            job=self.runtime.jobs.status(job['job_id']);self.assertEqual(job['state'],'failed')
            self.assertEqual(job['result']['exit_code'],1)
            result=self.policy.finish_attempt(self.s,self.a,'failed','Distinct scoped reader assertion failed',[job['output_path']])
            self.assertEqual(result['failed_attempts'],i+1)
            # Replayed completion cannot increment the count.
            self.assertEqual(self.policy.finish_attempt(self.s,self.a,'failed','Replay',[job['output_path']])['failed_attempts'],i+1)
        self.assertEqual(self.policy.book.get(self.a)['state'],'deferred')
        self.assertEqual(read(self.policy.exclusions),['a'])
        with self.assertRaises(ProblemDeferred):self.policy.begin(self.s,self.a,'sixth','Forbidden sixth')
        self.policy.begin(self.s,self.b,'independent','Independent scope remains available')
        self.policy.book.question(self.a,'Q-100','','r1')
        self.assertEqual(self.policy.book.apply_owner({},'continue '+self.b,'r2'),[])
        self.assertEqual(self.policy.book.apply_owner({},'continue '+self.a,'r3'),[self.a])
        self.assertEqual(len(self.policy.book.get(self.a)['attempts']),5)
        self.assertEqual(self.policy.book.get(self.a)['failures'],0)
        self.assertEqual(len(self.policy.book.get(self.a)['grants']),1)

    def test_retries_partial_noop_held_interrupted_not_failed(self):
        for i,inv,resources in [
            (0,{},{}),(1,{'held_tables':1},{'resource_deferred':1}),
            (2,{'failed_tables':1,'validated_tables':1},{}),
            (3,{'failed_tables':1,'interrupted_tables':1},{'stopped':True})]:
            attempt=self.policy.begin(self.s,self.a,'retry-'+str(i),'Scoped retry',retry=True)
            path=self.service.directory/('retry-'+str(i)+'.json')
            result={'returncode':1,'worker_checkpoint':{'invocation':inv,'resources':resources}}
            record={'problem_id':self.a,'attempt_id':attempt['id'],'state':'returned','receipt':str(path),'outcome_evidence':result}
            write(path,record);self.policy.book.attach(self.a,attempt['id'],'conversion',str(path))
            self.policy.conversion_outcome(record,result)
            self.assertEqual(self.policy.book.get(self.a)['failures'],0)
            with self.assertRaises(ValueError):self.policy.finish_attempt(self.s,self.a,'failed','No concluded relevant failure',[str(path)])
            self.policy.finish_attempt(self.s,self.a,'inconclusive','Retain evidence for next work',[str(path)])
        attempt=self.policy.begin(self.s,self.a,'retry-real','Scoped failed canonical retry',retry=True)
        path=self.service.directory/'real-retry.json'
        result={'returncode':1,'worker_checkpoint':{'invocation':{'failed_tables':1},'resources':{}}}
        rec={'problem_id':self.a,'attempt_id':attempt['id'],'state':'returned','receipt':str(path),'outcome_evidence':result}
        write(path,rec);self.policy.book.attach(self.a,attempt['id'],'conversion',str(path))
        self.policy.conversion_outcome(rec,result)
        self.assertEqual(self.policy.book.get(self.a)['failures'],0)
        self.policy.finish_attempt(self.s,self.a,'failed','Reviewed exact failed original-table retry',[str(path)])
        self.assertEqual(self.policy.book.get(self.a)['failures'],1)

    def test_canonical_validation_not_private_pilot(self):
        db=sqlite3.connect(self.work/'parallel_batches.sqlite3')
        db.execute('CREATE TABLE jobs(family text,task_id text,state text,payload text)')
        db.execute("INSERT INTO jobs VALUES ('native-a-private-pilot','a','validated','{}')");db.commit()
        self.policy.begin(self.s,self.a,'resolve','Verify original')
        with self.assertRaisesRegex(ValueError,'original table'):
            self.policy.finish_attempt(self.s,self.a,'resolved','Private pilot',['pilot'])
        db.execute("INSERT INTO jobs VALUES ('native-a','a','validated','{}')");db.commit();db.close()
        self.policy.finish_attempt(self.s,self.a,'resolved','Original accepted',['canonical'])
        self.assertEqual(self.policy.book.get(self.a)['state'],'resolved')

    def test_backlog_hysteresis_distinct_fixes_and_infrastructure(self):
        # Exercise actual persistent ledger and real policy gate, not only the
        # threshold function. No production changes or model calls.
        returned=[('fix-'+str(i),'source-'+str(i),self.a,['a'],['receipt']) for i in range(15)]
        view=self.policy.admission.sync(returned[:14]);self.assertEqual(view['mode'],SOLVE)
        view=self.policy.admission.sync([returned[0],('fix-0','duplicate',self.a,['a'],['another receipt'])]);self.assertEqual(view['pending_fix_count'],14)
        view=self.policy.admission.sync(returned[14:]);self.assertEqual(view['mode'],IMPLEMENT)
        self.policy.admission=RepairAdmission(self.service.directory)
        self.assertEqual(self.policy.refresh_admission()['mode'],IMPLEMENT)
        with self.assertRaisesRegex(ValueError,'Implement fixes'):
            self.policy.begin(self.s,self.b,'new','New independent reader investigation')
        infrastructure=self.policy.register('infrastructure','Broken controller activation',[])
        self.policy.begin(self.s,infrastructure,'maintenance','Fix shared controller')
        self.policy.begin(self.s,self.a,'follow-up','Targeted follow-up','fix-0')
        self.policy.admission.mark('fix-0','integrated','Applied, not validated',['receipt'])
        self.assertEqual(self.policy.refresh_admission()['pending_fix_count'],15)
        for i in range(1,10):self.policy.admission.mark('fix-'+str(i),'rejected','Reviewed and unsuitable',['receipt'])
        self.assertEqual(self.policy.refresh_admission()['mode'],IMPLEMENT)
        self.assertEqual(self.policy.refresh_admission()['pending_fix_count'],6)
        self.policy.admission.mark('fix-10','rejected','Reviewed and unsuitable',['receipt'])
        self.assertEqual(self.policy.refresh_admission()['pending_fix_count'],5)
        self.assertEqual(self.policy.refresh_admission()['mode'],SOLVE)
        self.policy.begin(self.s,self.b,'new-after','Independent work admitted again')
        p1=b'diff --git a/r.py b/r.py\n--- a/r.py\n+++ b/r.py\n@@ -1 +1 @@\n-old\n+new\n'
        p2=p1.replace(b'@@ -1 +1 @@',b'@@ -12 +12 @@')
        self.assertEqual(patch_key(p1),patch_key(p2));self.assertIsNone(patch_key(b'no proposed fix'))

    def test_saved_sol_route_migrates_and_receipts_survive(self):
        self.assertEqual(self.s.state['model'],ASTRA)
        self.s.state.update(model=SOL,state='working',model_calls=12,pending=[
            {'name':'start_local','call_id':'committed','arguments':'{}'},
            {'name':'start_local','call_id':'unexecuted','arguments':'{}'}])
        committed={'call_id':'committed','name':'start_local','output':'{"actual":"retained"}'}
        write(self.s.directory/'calls'/(key('committed')+'.json'),committed);self.s.save()
        other=Session(self.runtime,'supervisor','objective')
        other.prepare_resume('Owner authorized same run',model=ASTRA,reassess_pending=True)
        self.assertEqual(other.state['model'],ASTRA);self.assertEqual(other.state['model_calls'],12)
        self.assertEqual(other.state['pending'],[])
        self.assertEqual(read(other.directory/'calls'/(key('committed')+'.json')),committed)
        self.assertEqual(json.loads(read(other.directory/'calls'/(key('unexecuted')+'.json'))['output'])['state'],'not_replayed')
        self.assertEqual(self.runtime.repair_model,SOL)
        with self.assertRaisesRegex(ValueError,'requires Astra'):
            other.call_tool({'name':'select_model','call_id':'downgrade','arguments':json.dumps({'model':SOL,'effort':'low','reason':'cheap','output_tokens':None})})

    def test_stale_pending_tool_reconsidered_after_owner_revision(self):
        directions={'revision':'old','instruction':'old action'}
        self.runtime.owner_directions=lambda:dict(directions)
        self.s.new_context('Current owner directions')
        output=self.work/'must-not-run';call={'name':'start_local','call_id':'old-action','arguments':json.dumps({'command':shell_python(f"open({str(output)!r},'w').write('wrong')"),'purpose':'Old command','problem_id':None,'fix_id':None})}
        self.s.state['pending']=[call];self.s.save();directions.update(revision='new',instruction='do not perform old action')
        self.s.execute_pending();self.s.maybe_rotate()
        self.assertFalse(output.exists());self.assertEqual(self.s.state['pending'],[])
        self.assertIn('do not perform old action',json.dumps(self.s.state['messages']))

    def test_recovered_intents_wait_for_supervisor_choice(self):
        service=Service.__new__(Service);service.directory=self.service.directory;service.task=self.service.task
        service.problem_policy=self.policy;service.mutex=threading.RLock();service.current=lambda:{'action':'run'}
        service.conversion_futures={};service._submit_conversion=Mock();path=service.directory/'conversion-calls'/(key('old-intent')+'.json')
        record={'state':'running','call_key':'old-intent','source_rows':[47],'table_ids':[],'retry':None,'receipt':str(path)}
        write(path,record);service.recover_conversion_queue();service._submit_conversion.assert_not_called()
        self.assertEqual(read(path)['state'],'queued')
        service.resume_conversion(path.stem);service._submit_conversion.assert_called_once()
        self.assertEqual(service._submit_conversion.call_args.args[1]['source_rows'],[47])
        service.current=lambda:{'action':'stop'};self.assertEqual(service.resume_conversion(path.stem)['state'],'not_started')

    def test_reload_is_agent_requested_and_needs_quiescence(self):
        service=Service.__new__(Service);service.probe={'run_id':'retained-run'};service.log=Mock();service.safe=str
        service.current=lambda:{'action':'run'};service.active_conversion=lambda:True;service.reload_requested=False
        self.assertEqual(service.request_reload(self.s,{'reason':'Tested code','evidence':['test receipt']})['state'],'not_started')
        self.assertFalse(service.reload_requested)
        service.active_conversion=lambda:False
        self.assertEqual(service.request_reload(self.s,{'reason':'Tested code','evidence':['test receipt']})['state'],'reload_requested')
        self.assertTrue(service.reload_requested)
        service.problem_policy=self.policy;service.work_events=lambda:{'active':False,'revision':'same'}
        self.assertEqual(supervise(service,self.s),RELOAD_EXIT)
        service.current=lambda:{'action':'stop'}
        self.assertEqual(supervise(service,self.s),130)


class LaunchRecovery(unittest.TestCase):
    """Actual launch branch and actual Session loop; mock external I/O only."""
    def test_autonomous_vs_deterministic_and_reload_stop_guard(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);repo=root/'repo';runtime=root/'runtime';state=root/'state';work=root/'work';task=root/'task'
            for p in (repo,runtime,state/'parquet-master',work,task):p.mkdir(parents=True,exist_ok=True)
            ledger=root/'ledger';ledger.touch();probe={'run_id':'retained','source_run_id':'census','paths':{'spending_ledger':{'path':str(ledger)}}}
            receipt={'run_id':'retained','source_run_id':'census','input_revision':'frozen'};write(state/'parquet-master/latest.json',receipt)
            controls={'action':'run','budget_usd':100,'project_budget_usd':200};requests=[];calls=[];models=[]
            legacy=SimpleNamespace(request_changes=lambda *a:requests.append(a[-1]),requested_controls=lambda *a:{'controls':controls})
            installed=SimpleNamespace(state=SimpleNamespace(canonical_repository_identity=lambda _: 'repo'),budget=SimpleNamespace(estimate_usage_cost=lambda *a:.1,BudgetExceeded=ValueError))
            class FakeGateway:
                def __init__(self,*a,**kw):pass
                def close(self):pass
            class Backend(ScriptedModel):
                def __init__(self,*a):super().__init__({'supervisor':[('start_conversion',{'source_rows':[47]}),('finish',finish('fixture verified'))]})
                def respond(self,messages,tools,model,effort,role,on_reservation,**kw):
                    if not models:self_outer.assertEqual(calls,[])
                    models.append(model)
                    return super().respond(messages,tools,model,effort,role,on_reservation,**kw)
            self_outer=self
            class FakeService:
                def __init__(self,*a):
                    self.directory=task/'next-agent';self.directory.mkdir(exist_ok=True);self.conversion=None;self.stop=threading.Event();self.deadline=None;self.problem_policy=Mock();self.model_state='starting';self.reload_requested=False
                def safe(self,x):return str(x)
                def current(self):return controls
                def owner_directions(self):return {'revision':'new','instruction':'current owner directions'}
                def refresh_remote(self):pass
                def refresh_controls(self,**kw):pass
                def start_monitor(self):pass
                def recover_conversion_queue(self):pass
                def compact_project(self):return {'run_id':'retained'}
                def work_events(self):return {'active':False,'revision':'same'}
                def domain_tools(self):return [(supervisor.tool('start_conversion','explicit',source_rows={'type':'array','items':{'type':'integer'}}),lambda s,c,a:self.start_conversion(a['source_rows']))]
                def start_conversion(self,source_rows,*a,**kw):
                    calls.append(source_rows);self.conversion=Future();self.conversion.set_result({'returncode':0});return {'state':'returned'}
                def assemble(self,verify=False):return {'verified':True}
                def close(self):pass
            with patch.object(production,'load_paths',return_value=(repo,runtime,state,work,task,probe)),patch.object(supervisor,'coordinator_live',return_value=(None,{})),patch('substancenet_census_closeout.load_runtime',return_value=installed),patch.object(supervisor,'Service',FakeService),patch.object(supervisor,'LedgerGateway',FakeGateway),patch.object(supervisor,'ResponsesBackend',Backend),patch.object(supervisor.subprocess,'check_output',return_value='repo'):
                result=launch(repo,runtime,state,SimpleNamespace(command='start',minutes=0),legacy)
                self.assertEqual(result,0);self.assertEqual(models,[ASTRA,ASTRA]);self.assertEqual(calls,[[47]])
                calls.clear();models.clear()
                self.assertEqual(launch(repo,runtime,state,SimpleNamespace(command='convert',source_row=[3],table_id=[],minutes=0),legacy),0)
                self.assertEqual(calls,[[3]]);self.assertEqual(models,[])
                before=list(requests);controls['action']='stop';write(state/'parquet-master/stop.json',{})
                self.assertEqual(launch(repo,runtime,state,SimpleNamespace(command='resume',controller_reload='retained',reload_deadline=0,minutes=0),legacy),130)
                self.assertEqual(requests,before);self.assertTrue((state/'parquet-master/stop.json').exists())
                self.assertEqual(read(state/'parquet-master/latest.json')['run_id'],'retained')


if __name__=='__main__':unittest.main()
