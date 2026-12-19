"""Offline selector, journal and installer checks. No source bytes or production jobs."""
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import run_profiles as run
from profile_routes import EDITS, READER, extend
from substancenet_master_profiles import BINDINGS, family, selects

ROOT = Path(__file__).resolve().parents[1]


class Routes(unittest.TestCase):
    def test_bound_ids(self):
        self.assertEqual(Counter(b.row for b in BINDINGS.values()),{5:3,11:2,36:1,49:2,61:1})
        self.assertEqual(len({b.asset_id for b in BINDINGS.values()}),7)
        self.assertEqual(len({b.sha256 for b in BINDINGS.values()}),6)
        for key,b in BINDINGS.items():
            record = dict(table_id=key,name=b.name,asset_id=b.asset_id,row=b.row,
                          schema_id=b.schema_id,profile_method='retained metadata',
                          schema_complete=b.row in (36,61),
                          format={36:'zip',61:'0-20261207'}.get(b.row,'json'))
            self.assertEqual(selects(record),b.name is not None)
            for attr,value in [('asset_id','other'),('schema_id','other'),('row',4),('format','csv'),
                               ('table_id','other'),('archive_member','member'),('name','other'),
                               ('schema_complete',not record['schema_complete'])]:
                self.assertFalse(selects(dict(record,**{attr:value})))

    def test_preserve_local_edits(self):
        for name,changes in EDITS.items():
            source = b'# Local edit\n'+(ROOT/'SubstanceNet'/name).read_bytes()
            before = source
            for _,anchor,insert in changes:
                before = before.replace((insert+anchor).encode(),anchor.encode())
            self.assertEqual(extend(name,before),source)
            self.assertEqual(extend(name,source),source)
            with self.assertRaises(ValueError):
                extend(name,b'def unrelated(): pass')

    def test_package(self):
        with ZipFile(ROOT/'SubstanceNet_Profiles.zip') as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.read('__main__.py'),Path(run.__file__).read_bytes())
            self.assertEqual(z.read(READER),(ROOT/'SubstanceNet'/READER).read_bytes())
            for name,item in json.loads(z.read('PROFILE_MANIFEST.json')).items():
                self.assertEqual(run.digest((ROOT/'SubstanceNet'/name).read_bytes()),item['after'])


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.path = self.work/'parallel_batches.sqlite3'
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute('CREATE TABLE jobs(task_id,family,state,rows,bytes)')
        self.key = next(iter(BINDINGS))

    def add(self,key,group=None,state='validated',rows=1,size=100):
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute('INSERT INTO jobs VALUES(?,?,?,?,?)',
                       (key,group or family(BINDINGS[key].row),state,rows,size))

    def test_resumes(self):
        self.add(self.key)
        remaining = set(BINDINGS)-{self.key}
        with patch.object(run,'progress',return_value=(remaining,7,8)):
            self.assertEqual(run.pending(self.work)[0],remaining)
        for key in remaining:
            self.add(key)
        self.assertEqual(run.accepted(self.work),set(BINDINGS))

    def test_coverage_mismatch(self):
        with patch.object(run,'progress',return_value=(set(),0,0)),self.assertRaises(ValueError):
            run.pending(self.work)

    def test_legacy_pilot(self):
        self.add(self.key,group='other-private-pilot')
        self.assertFalse(run.accepted(self.work))

    def test_empty(self):
        self.add(self.key,size=0)
        with self.assertRaises(ValueError):
            run.accepted(self.work)

    def test_duplicated(self):
        self.add(self.key)
        self.add(self.key)
        with self.assertRaises(ValueError):
            run.accepted(self.work)

    def test_previous_failure(self):
        self.add(self.key,state='failed')
        with self.assertRaises(ValueError):
            run.accepted(self.work)

    def test_not_one_object(self):
        self.add(self.key,rows=12)
        with self.assertRaises(ValueError):
            run.accepted(self.work)

    def test_unexpected_family(self):
        self.add(self.key,group='other-converter')
        with self.assertRaises(ValueError):
            run.accepted(self.work)


if __name__=='__main__':
    unittest.main()
