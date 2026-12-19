"""Check HRSA selection, restart and closure without accessing a live master."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from profile_routes import before_profiles
from hrsa_routes import BATCH, DISPATCH, READER, EDITS, extend
import run_hrsa as run
from substancenet_master_hrsa import BINDINGS, selects

ROOT = Path(__file__).resolve().parents[1]


class Bindings(unittest.TestCase):
    def test_selectors(self):
        self.assertEqual(len(BINDINGS),4)
        for key,b in BINDINGS.items():
            item = dict(table_id=key,asset_id=b.asset_id,schema_id=b.schema_id,
                        row=27,format='pdf',profile_method='retained metadata',
                        name='retrieval_receipt',schema_complete=True)
            self.assertTrue(selects(item))
            for name,value in [('table_id','other'),('row',28),('format','json'),
                               ('name','listings'),('archive_member','other'),('row_count',1),
                               ('schema_id','other'),('asset_id','other'),('schema_complete',False)]:
                self.assertFalse(selects(dict(item,**{name:value})))

    def test_unchanged_code(self):
        for name in (BATCH,DISPATCH):
            updated = (ROOT/'SubstanceNet'/name).read_bytes()
            local = b'# retained owner edit\n'+updated
            prior = local
            for _,anchor,insert in EDITS[name]:
                prior = prior.replace((insert+anchor).encode(),anchor.encode())
            self.assertEqual(extend(name,prior),local)
            self.assertEqual(extend(name,local),local)
            with self.assertRaises(ValueError):
                extend(name,b'def unknown(): pass')

    def test_archive(self):
        with ZipFile(ROOT/'SubstanceNet_HRSA.zip') as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.read(READER),(ROOT/'SubstanceNet'/READER).read_bytes())
            self.assertEqual(archive.read('__main__.py'),Path(run.__file__).read_bytes())
            for name,entry in json.loads(archive.read('HRSA_MANIFEST.json')).items():
                baseline = before_profiles(name,(ROOT/'SubstanceNet'/name).read_bytes())
                self.assertEqual(run.digest(baseline),entry['after'])


class Journal(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root/'parallel_batches.sqlite3'
        self.sql('CREATE TABLE jobs(task_id,family,state,rows,bytes)')

    def sql(self,sql,params=()):
        with closing(sqlite3.connect(self.db)) as db,db:
            db.execute(sql,params)

    def record(self,key,state='validated',family=None,rows=None):
        group,count = run.TARGETS[key]
        self.sql('INSERT INTO jobs VALUES(?,?,?,?,1000)',
                 (key,family or group,state,count if rows is None else rows))

    def pending(self):
        return list(run.groups(run.tasks(self.root)))

    def test_failed_report(self):
        self.record(run.TIMES,'failed')
        self.assertEqual(self.pending(),[(list(BINDINGS),False),([run.TIMES],True)])
        for key in BINDINGS:
            self.record(key)
        self.assertEqual(self.pending(),[([run.TIMES],True)])
        self.sql("UPDATE jobs SET state='validated'")
        self.assertEqual(self.pending(),[])

    def test_unattempted_report(self):
        for key in BINDINGS:
            self.record(key)
        self.assertEqual(self.pending(),[([run.TIMES],False)])

    def test_already_completed_report(self):
        self.record(run.TIMES)
        self.assertEqual(self.pending(),[(list(BINDINGS),False)])

    def test_failed_header(self):
        self.record(next(iter(BINDINGS)),'failed')
        with self.assertRaises(ValueError):
            self.pending()

    def test_ambiguous(self):
        self.record(run.TIMES)
        self.record(run.TIMES)
        with self.assertRaises(ValueError):
            self.pending()

    def test_held(self):
        self.record(run.TIMES,'held')
        with self.assertRaises(ValueError):
            self.pending()

    def test_truncated(self):
        self.record(run.TIMES,rows=3)
        with self.assertRaises(ValueError):
            self.pending()


if __name__=='__main__':
    unittest.main()
