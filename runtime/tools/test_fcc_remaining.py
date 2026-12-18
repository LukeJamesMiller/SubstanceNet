"""Exercise FCC group selection and stops with temporary journals and a stub launcher."""
from contextlib import ExitStack
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import run_fcc_remaining as runner


class Groups(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.home = Path(self.stack.enter_context(TemporaryDirectory())).resolve()
        master = self.home/runner.STATE/'parquet-master'
        self.marker = master/'stop.json'
        self.work = self.home/'work'
        self.journal = self.work/'parallel_batches.sqlite3'
        self.index = self.work/'file-coverage.sqlite3'
        for path in [self.marker,master.parent/'supervisor.lock',master/runner.TASK/'next-agent/controller.lock',
                     self.work/'.parallel-coordinator.lock']:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text('{}')
        (master/'latest.json').write_text(json.dumps(dict(task_key=runner.TASK,work_directory=str(self.work))))
        with sqlite3.connect(self.journal) as db:
            db.execute('CREATE TABLE jobs (task_id,state,rows,bytes,family)')
            db.executemany("INSERT INTO jobs VALUES (?,'validated',1,15000,'row-50-native-fcc-identity')",
                           [(b.identity_id,) for b in runner.BUNDLES])
        with sqlite3.connect(self.index) as db:
            db.execute('CREATE TABLE linked_tables(table_id,complete,reference)')
            db.execute('CREATE TABLE metadata(key,value)')
            db.execute("INSERT INTO metadata VALUES ('summary',?)",(json.dumps(dict(
                files=dict(completed=34945,total=34977,pending=13,partial=13,blocked=6),
                tables=dict(with_output_evidence=102103,pending=25,blocked=8))),))
        self.record(runner.PILOT)
        self.attempts = []
        self.free = 7926722560
        self.data = 2242580480
        self.mode = 'run'
        self.restore = 13860957658
        self.history = True
        def mock(obj,key,**kw):
            return self.stack.enter_context(patch.object(obj,key,**kw))
        mock(runner,'workspace',return_value=self.work)
        mock(runner,'report')
        mock(runner.fcc_reporting,'sync',side_effect=lambda home:self.history)
        mock(runner.shutil,'disk_usage',side_effect=lambda p:SimpleNamespace(free=self.free if p==self.home else self.data))
        self.reclaim = mock(runner.fcc_reclaim,'reclaim',side_effect=self.recover)
        self.begin = mock(runner.fcc_batch_cache,'begin',return_value=True)
        self.finish = mock(runner.fcc_batch_cache,'finish',return_value=0)
        self.launch = mock(runner.subprocess,'run',side_effect=self.controller)

    def record(self,b,state='validated'):
        size = round(b.rows*387261849/17945833)
        with sqlite3.connect(self.journal) as db:
            db.execute("INSERT INTO jobs VALUES (?,?,?,?,'row-50-native-fcc-pages')",(b.pages_id,state,b.rows,size))
        return size

    def recover(self,home,work,marker,routes,check):
        check()
        self.free += self.restore
        if self.mode == 'changed':
            marker.write_text('{"stop":true}')

    def controller(self,cmd,cwd,check=False):
        self.assertEqual(cmd[0],str(self.home/'SubstanceNet/substancenet'))
        if cmd[1:] == ['stop']:
            self.marker.write_text('{}')
            return SimpleNamespace(returncode=0)
        self.assertEqual(cmd[1:3],['convert','--workers'])
        self.assertEqual(cmd[4:8],['--target-free-gib','1','--source-row','50'])
        ids = cmd[9::2]
        group = [b for b in runner.BUNDLES if b.pages_id in ids]
        self.assertEqual(len(ids),len(group))
        self.assertEqual(cmd[8::2],['--table-id']*len(group))
        self.assertEqual(int(cmd[3]),len(group))
        self.assertNotIn(runner.PILOT,group)
        self.assertFalse(set(group).intersection(self.attempts))
        self.assertTrue(1<=len(group)<=4)
        self.assertLessEqual(sum(map(runner.cost,group)),self.free-640*runner.MIB)
        self.attempts.extend(group)
        if self.mode=='stop':
            return SimpleNamespace(returncode=130)
        self.marker.unlink()
        if self.mode=='pause':
            self.marker.with_name('owner-controls.json').write_text('{"settings":{"action":"pause"}}')
            return SimpleNamespace(returncode=130)
        for b in group:
            if self.mode=='defer':
                break
            self.free -= self.record(b,'failed' if self.mode=='failure' else 'validated')
        return SimpleNamespace(returncode=0)

    def process(self):
        return runner.run(self.home,{},[],True)

    def test_measured_space(self):
        self.assertEqual(self.process(),0)
        self.assertEqual(set(self.attempts),set(runner.BUNDLES[:-1]))
        self.assertEqual(sum(b.rows for b in self.attempts),565681656)
        self.assertEqual(self.finish.call_count,11)
        self.assertEqual(self.process(),0)
        self.assertEqual(self.reclaim.call_count,1)
        self.assertTrue(self.marker.exists())

    def test_preview(self):
        self.assertEqual(runner.run(self.home,{},[],False),0)
        self.launch.assert_not_called()
        self.reclaim.assert_not_called()

    def test_report_pending(self):
        self.history = False
        self.assertEqual(self.process(),0)

    def test_safe_restart(self):
        for b in runner.BUNDLES[:7]:
            self.record(b)
        self.assertEqual(self.process(),0)
        self.assertEqual(len(self.attempts),4)

    def test_constrained(self):
        self.restore = 0
        self.assertEqual(self.process(),3)
        self.assertTrue(0<len(self.attempts)<11)

    def test_journal_low(self):
        self.data = runner.MIB
        self.assertEqual(self.process(),3)
        self.launch.assert_not_called()

    def test_failed(self):
        self.mode = 'failure'
        with self.assertRaisesRegex(ValueError,'No retry'):
            self.process()
        self.assertEqual(self.launch.call_count,2)
        self.assertTrue(self.marker.exists())

    def test_deferred(self):
        self.mode = 'defer'
        self.assertEqual(self.process(),2)
        self.assertEqual(self.launch.call_count,2)

    def test_owner_stop(self):
        self.mode='stop'
        with self.assertRaisesRegex(RuntimeError,'Stop or pause'):
            self.process()
        self.finish.assert_not_called()
        self.assertEqual(self.launch.call_count,1)

    def test_owner_pause(self):
        self.mode='pause'
        with self.assertRaisesRegex(RuntimeError,'Stop or pause'):
            self.process()
        self.finish.assert_not_called()
        self.assertEqual(self.launch.call_count,1)

    def test_change(self):
        self.mode='changed'
        with self.assertRaisesRegex(RuntimeError,'controls'):
            self.process()
        self.launch.assert_not_called()

    def test_preexisting_links(self):
        with sqlite3.connect(self.index) as db:
            db.execute('INSERT INTO linked_tables VALUES (?,1,0)',(runner.BUNDLES[0].pages_id,))
        with self.assertRaisesRegex(ValueError,'direct link'):
            self.process()
        self.launch.assert_not_called()

    def test_missing_identity(self):
        with sqlite3.connect(self.journal) as db:
            db.execute('DELETE FROM jobs WHERE task_id=?',(runner.PILOT.identity_id,))
        with self.assertRaisesRegex(ValueError,'metadata'):
            self.process()
        self.launch.assert_not_called()


if __name__=='__main__':
    unittest.main()
