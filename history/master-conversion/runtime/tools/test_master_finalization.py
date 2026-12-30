"""Run the finalization and resume paths against a synthetic stopped master."""
from contextlib import closing,redirect_stdout
import io
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import finalize_master as runner
import master_drive
import master_volumes
import read_master
import test_master_drive
import test_master_volumes


class Finalization(unittest.TestCase):
    def setUp(self):
        self.case = test_master_volumes.RoundTrip()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        c = self.case
        self.home,self.work,self.directory = c.home,c.work,c.plan
        self.delivery = test_master_drive.Drive()
        self.entry = c.entry
        self.entry.update(private=True,public_release_ready=False,created_utc='test-time',
                          result={'state':'prepared'})
        self.entry['counts'].update(unresolved_tables=0,documents=1)
        (self.work/'unresolved-links.jsonl').touch()
        self.entry['files']['unresolved']=dict(path='unresolved-links.jsonl',size_bytes=0)
        (self.work/'source-map').mkdir()
        (self.work/'parallel_batches.sqlite3').touch()
        master_volumes.save(self.work/'master-entrypoint.json',self.entry)
        with closing(sqlite3.connect(self.work/'file-coverage.sqlite3')) as db, db:
            db.executescript("""CREATE TABLE metadata(key,value);
                CREATE TABLE tables(table_id);
                CREATE TABLE journal_tables(table_id,complete);
                CREATE TABLE linked_tables(table_id,complete);""")
            db.executemany('INSERT INTO tables VALUES (?)',[(key,) for key in c.required])
            db.execute("INSERT INTO journal_tables SELECT table_id,1 FROM tables WHERE table_id LIKE 'p%'")
            db.execute("INSERT INTO linked_tables SELECT table_id,1 FROM tables WHERE table_id LIKE 'zip%'")
            summary=dict(files=dict(completed=16,total=16,pending=0,partial=0,blocked=0),
                         tables=dict(with_output_evidence=24,pending=0,blocked=0))
            db.execute("INSERT INTO metadata VALUES ('summary',?)",(json.dumps(summary),))
        self.package = Path(runner.__file__).resolve().parent.parent/'SubstanceNet_Master_Drive.zip'

    def invoke(self,source,upload=True):
        with patch.multiple(runner,FILES=16,TABLES=24,REV='snapshot'), \
             patch.object(runner,'drive_connection',return_value=self.delivery), \
             patch.object(runner.shutil,'disk_usage',return_value=SimpleNamespace(free=2**31)), \
             patch.object(master_drive,'Session',test_master_drive.FakeSession), \
             ZipFile(self.package) as package,redirect_stdout(io.StringIO()):
            active = lambda:None
            record = runner.assemble(self.home,self.work,self.directory,source,active)
            runner.finalize(self.home,self.work,self.directory,record,active,package,upload)

    def test_complete_with_retry(self):
        def verify(work):
            report = dict(state='master_ready',input_revision='snapshot',counts=self.entry['counts'],
                          missing_table_locators=0,unavailable_members=0)
            master_volumes.save(work/'master-product-verification.json',report)
            return report
        self.invoke(SimpleNamespace(verify_master_product=verify))
        self.invoke(SimpleNamespace())
        received = self.delivery.uploads
        self.assertEqual(len(received),len(dict(received)))
        self.assertEqual(received[-1][0],'COMPLETE.json')
        for name,data in received:
            (self.case.drive/name).write_bytes(data)
        result = read_master.read(self.case.drive,table='p0',destination=self.home/'extracted')
        self.assertEqual(result['row_count'],2)
        self.assertEqual(json.loads(received[-1][1])['mapped_catalog_ids'],24)

    def test_legacy_and_changed_inputs(self):
        def verify(work):
            work.trace()
            self.fail('Do not call old verification')
        self.invoke(SimpleNamespace(verify_master_product=verify,build_source_document_map=lambda w:None),False)
        self.assertFalse(self.delivery.uploads)
        (self.work/'parallel_batches.sqlite3').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'changed since assembly'):
            self.invoke(SimpleNamespace())
        self.assertFalse(self.delivery.uploads)

    def test_partial(self):
        self.entry['counts']['unresolved_tables']=1
        master_volumes.save(self.work/'master-entrypoint.json',self.entry)
        with self.assertRaisesRegex(ValueError,'Missing row-to-document'):
            self.invoke(SimpleNamespace(build_source_document_map=lambda w:None))
        self.assertFalse(self.delivery.uploads)


if __name__=='__main__':
    unittest.main()

