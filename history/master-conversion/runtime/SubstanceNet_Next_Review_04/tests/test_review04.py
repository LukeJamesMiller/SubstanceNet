"""Local tests of the new command routing and interval reporting (no paid calls)."""
import argparse
from contextlib import redirect_stdout
from datetime import datetime, timezone, timedelta
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import types
import unittest
from unittest.mock import patch

from next_agent import owner, supervisor, production
from next_agent.install import install_launcher
from next_agent.reporting import interval, markdown, terminal
from next_agent.state import write, read, process_identity


def observation(offset, **changes):
    stamp = (datetime(2026,12,15,21,24,28,tzinfo=timezone.utc)+timedelta(seconds=offset)).isoformat()
    result = {'observed_utc':stamp,'task_key':'retained-task','run_id':'same-run','budget_epoch':'parquet-master-v1',
              'file_coverage':{'as_of':stamp,'files':{'completed':23345,'total':35245,'pending':10054,'partial':511,'blocked':1335}},
              'worker_checkpoint_utc':stamp,'counts':{'converted_tables':83814,'reused_parquet_tables':31,'records_written':5679756701,'bytes_written':63951000000,'failed_tables':320,'held_tables':964},
              'resources':{'active_workers':1},'worker_activity_as_of':stamp,
              'disk_free_bytes':{'primary':105*2**30,'data':2*2**30},'spending':{'run_usd':16.7287887,'project_usd':75.2592667,'project_pending_reservations_usd':0},'spending_as_of':stamp,
              'settings':{'requested_workers':8,'budget_usd':60,'project_budget_usd':200},'state':'running','activity':'Converting retained sources','repair_activity':'deterministic only'}
    result.update(changes)
    return result


class DeltaTests(unittest.TestCase):
    def test_real_checkpoint_scale_and_signed_reclassification(self):
        before, after = observation(0), observation(114)
        after['file_coverage']['files'].update(completed=23346,pending=10395,blocked=993)
        after['counts'].update(converted_tables=83816,records_written=5679852237,bytes_written=63953148109)
        after['disk_free_bytes']['data']=6019592192
        result=interval(after,before)
        d=result['metrics']
        self.assertEqual(d['completed_files']['delta'],1)
        self.assertEqual(d['pending_files']['delta'],341)
        self.assertEqual(d['blocked_files']['delta'],-342)
        self.assertEqual(d['output_records']['delta'],95536)
        self.assertAlmostEqual(d['coverage_percent']['delta'],100/35245)
        self.assertEqual(d['project_spending']['delta'],0)
        self.assertIn('-342',markdown(result))
        self.assertIn('95,536',terminal(result))
        self.assertEqual(result['elapsed_seconds'],114)

    def test_stale_coverage_not_zero_and_fresh_batch_progress(self):
        before, after=observation(0),observation(10)
        after['file_coverage']=before['file_coverage']
        after['counts']['converted_tables']+=8
        result=interval(after,before)['metrics']
        self.assertEqual(result['completed_files']['state'],'cached')
        self.assertIsNone(result['completed_files']['delta'])
        self.assertEqual(result['validated_batches']['delta'],8)
        self.assertIn('not refreshed',terminal(interval(after,before)))

    def test_run_change_and_denominator_change_not_subtracted(self):
        before,after=observation(0),observation(30,run_id='new-run')
        after['spending'].update(run_usd=0,project_usd=76.2592667)
        after['file_coverage']['files']['total']+=1
        d=interval(after,before)['metrics']
        self.assertIsNone(d['run_spending']['delta'])
        self.assertIsNone(d['coverage_percent']['delta'])
        self.assertAlmostEqual(d['project_spending']['delta'],1)

    def test_missing_out_of_order_and_zero_are_distinct(self):
        before,after=observation(20),observation(30)
        after['worker_checkpoint_utc']=observation(10)['observed_utc']
        after.pop('disk_free_bytes')
        d=interval(after,before)['metrics']
        self.assertEqual(d['validated_batches']['state'],'out_of_order')
        self.assertNotIn('data_free',d)
        self.assertEqual(d['completed_files']['state'],'measured')
        self.assertEqual(d['completed_files']['delta'],0)

    def test_independent_github_and_terminal_baselines(self):
        published,previous,current=observation(0),observation(270),observation(300)
        previous['counts']['converted_tables']+=50
        current['counts']['converted_tables']+=55
        self.assertEqual(interval(current,previous)['metrics']['validated_batches']['delta'],5)
        self.assertEqual(interval(current,published)['metrics']['validated_batches']['delta'],55)

    def test_first_poll_is_baseline_not_fake_zero(self):
        result=interval(observation(0))
        self.assertIsNone(result['from_utc'])
        self.assertIsNone(result['metrics']['output_records']['delta'])


class ConversionReportingTests(unittest.TestCase):
    def test_actual_conversion_report_writes_interval_to_existing_local_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); work=root/'work'; task=root/'task';work.mkdir()
            before,after=observation(0),observation(10)
            probe={'run_id':'same-run','task_key':'retained-task','input_revision':'rev','last_file_coverage':before['file_coverage'],'spending':before['spending'],'observed_utc':before['observed_utc']}
            for checkpoint in (before,after):
                if checkpoint is after:checkpoint['counts']['converted_tables']+=9
                write(work/'progress.json',{'operation_id':'op','updated_utc':checkpoint['worker_checkpoint_utc'],'counts':checkpoint['counts'],'resources':checkpoint['resources']})
                result=production.local_status(work,task,probe,state='running',operation='op',emit=False)
            self.assertEqual(result['interval']['metrics']['validated_batches']['delta'],9)
            self.assertIn('+9',(task/'next-review03/STATUS.md').read_text())
            self.assertEqual(read(task/'next-review03/STATUS.json')['interval']['metrics']['completed_files']['state'],'cached')


class PublicationTests(unittest.TestCase):
    def test_failed_publish_does_not_advance_baseline_or_remove_owner_text(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);repo=p/'repo';repo.mkdir();directory=p/'state';directory.mkdir()
            original='# Owner heading\n<!-- substancenet-master:start -->\nold\n<!-- substancenet-master:end -->\nOwner notes\n'
            (repo/'STATUS.md').write_text(original)
            service=supervisor.Service.__new__(supervisor.Service)
            service.repository=repo;service.directory=directory;service.probe={'snapshot':'first-2025-12'}
            service.source_map={};service.publication_lock=threading.RLock();service.publication_issue='';service.last_publication=None
            service.safe=str;service.log=lambda *a,**k:None
            baseline=observation(0);write(directory/'PUBLISHED_STATUS.json',baseline)
            new=observation(300);new['counts']['converted_tables']+=50
            fake=types.SimpleNamespace(merge_status_block=lambda old,block: old[:old.index('<!-- substancenet-master:start -->')]+block+old[old.index('<!-- substancenet-master:end -->')+len('<!-- substancenet-master:end -->'):])
            service.publish_files=lambda paths,message:{'state':'local_only','reason':'fixture network failure'}
            with patch.dict('sys.modules',{'substancenet_master_reporting':fake}):
                service.publish_status(new)
                self.assertEqual(read(directory/'PUBLISHED_STATUS.json'),baseline)
                service.publish_files=lambda paths,message:{'state':'published'}
                service.publish_status(new)
            self.assertEqual(read(directory/'PUBLISHED_STATUS.json'),new)
            status=(repo/'STATUS.md').read_text()
            self.assertIn('Owner notes',status);self.assertIn('previous GitHub report',status)
            published=read(repo/'master/first-2025-12/progress.json')
            self.assertEqual(published['interval']['metrics']['validated_batches']['delta'],50)


class OwnerTests(unittest.TestCase):
    def test_install_is_idempotent_and_keeps_original_launcher(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);repo=p/'repo';repo.mkdir();package=p/'package';package.mkdir()
            path=repo/'substancenet';path.write_text('#!/bin/sh\necho old\n');path.chmod(0o755)
            install_launcher(repo,package);install_launcher(repo,package)
            self.assertIn('-m next_agent.owner',path.read_text())
            backups=list((package/'launcher-backups').glob('*'))
            self.assertEqual(len(backups),1);self.assertIn('echo old',backups[0].read_text())

    def test_status_uses_fresh_progress_and_real_ledger(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);state=p/'state';task=state/'parquet-master/retained-task';work=p/'work';work.mkdir()
            before=observation(0);after=observation(10)
            receipt={'task_directory':str(task),'work_directory':str(work),'task_key':'retained-task','run_id':'same-run','input_revision':'rev','file_coverage':before['file_coverage'],'settings':before['settings']}
            write(state/'parquet-master/latest.json',receipt)
            write(task/'next-review03/STATUS.json',{'saved_file_coverage':after['file_coverage']})
            import os
            write(task/'next-review03/active-conversion.json',{'pid':os.getpid(),'start_identity':process_identity(os.getpid()),'operation_id':'op'})
            write(work/'progress.json',{'operation_id':'op','updated_utc':after['observed_utc'],'resources':{'active_workers':4},'counts':after['counts']})
            ledger=state/'parquet-master/accounting/parquet-master-v1/spending.sqlite3';ledger.parent.mkdir(parents=True)
            with sqlite3.connect(ledger) as db:
                db.execute('CREATE TABLE requests(run_id TEXT,state TEXT,reservation_usd REAL,charge_usd REAL)')
                db.execute("INSERT INTO requests VALUES('same-run','completed',2,0.5)")
            doc=owner.status_document(state)
            self.assertTrue(doc['process']['conversion_active']);self.assertEqual(doc['resources']['active_workers'],4)
            self.assertEqual(doc['file_coverage']['as_of'],after['observed_utc']);self.assertEqual(doc['spending']['run_usd'],0.5)

    def test_resume_never_invokes_old_supervisor(self):
        # Exercise command routing with the installed parser interface mocked,
        # not the installed live runtime (unavailable in this environment).
        def parser():
            p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path('/repo'));p.add_argument('--runtime',type=Path,default=Path('/runtime'))
            sub=p.add_subparsers(dest='command')
            for name in ('start','resume'):
                child=sub.add_parser(name);child.add_argument('--minutes',type=float,default=0)
                if name=='start':child.add_argument('--new-run',action='store_true')
            return p,sub.choices
        fake=types.SimpleNamespace(argument_parser=parser,repository_state_directory=lambda *_:Path('/state'))
        with patch.object(owner,'legacy_modules',return_value=fake),patch.object(owner,'lock_held',return_value=False),patch.object(supervisor,'launch',return_value=0) as launch:
            self.assertEqual(owner.main(['resume']),0)
            self.assertEqual(launch.call_args.args[3].command,'resume')
            self.assertFalse(getattr(launch.call_args.args[3],'new_run',False))
            self.assertEqual(owner.main(['start','--new-run']),0)
            self.assertTrue(launch.call_args.args[3].new_run)

    def test_pause_resume_active_conversion_does_not_launch(self):
        def parser():
            p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path('/repo'));p.add_argument('--runtime',type=Path,default=Path('/runtime'))
            sub=p.add_subparsers(dest='command')
            for name in ('start','resume'):
                child=sub.add_parser(name);child.add_argument('--minutes',type=float,default=0)
            sub.add_parser('pause');return p,sub.choices
        with tempfile.TemporaryDirectory() as temp:
            actions=[];fake=types.SimpleNamespace(argument_parser=parser,repository_state_directory=lambda *_:Path(temp),request_changes=lambda repo,state,updates:actions.append(updates))
            with patch.object(owner,'legacy_modules',return_value=fake),patch.object(owner,'lock_held',return_value=True),patch.object(owner,'status_document',return_value={'process':{'conversion_active':True}}),patch.object(supervisor,'launch') as launch:
                self.assertEqual(owner.main(['pause']),0);self.assertEqual(owner.main(['resume']),0)
                launch.assert_not_called();self.assertEqual(actions,[{'action':'pause'},{'action':'run'}])


    def test_resume_retains_deterministic_mode_and_scope(self):
        def parser():
            p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path('/repo'));p.add_argument('--runtime',type=Path,default=Path('/runtime'))
            sub=p.add_subparsers(dest='command')
            for name in ('start','resume'):
                child=sub.add_parser(name);child.add_argument('--minutes',type=float,default=0)
            return p,sub.choices
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);task=state/'parquet-master/test'
            write(state/'parquet-master/latest.json',{'run_id':'same-run','task_directory':str(task)})
            write(task/'next-agent/controller.json',{'run_id':'same-run','mode':'deterministic','conversion_options':{'table_id':['retained-table'],'retry_held':True}})
            fake=types.SimpleNamespace(argument_parser=parser,repository_state_directory=lambda *_:state)
            with patch.object(owner,'legacy_modules',return_value=fake),patch.object(owner,'lock_held',return_value=False),patch.object(supervisor,'launch',return_value=0) as launch:
                self.assertEqual(owner.main(['resume']),0)
                args=launch.call_args.args[3]
                self.assertTrue(args.deterministic);self.assertEqual(args.table_id,['retained-table']);self.assertTrue(args.retry_held)
                self.assertEqual(owner.main(['start']),0)
                self.assertFalse(launch.call_args.args[3].deterministic)


if __name__=='__main__': unittest.main()
