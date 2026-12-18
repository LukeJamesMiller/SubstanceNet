"""Offline checks for the FBI update and its stopped-run guard."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

RUNTIME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RUNTIME/'SubstanceNet'), str(RUNTIME/'tools')]
import apply_fbi as installer
import substancenet_master_fbi_links as fbi
from substancenet_master_fbi_bindings import BINDINGS
from fbi_source_update import update


class ArchiveLinks(unittest.TestCase):
    def setUp(self):
        scope = TemporaryDirectory()
        self.addCleanup(scope.cleanup)
        self.home = Path(scope.name).resolve()
        self.work = self.home/'master'
        self.work.mkdir()

    def test_release(self):
        with ZipFile(RUNTIME/'SubstanceNet_FBI.zip') as archive:
            hashes = json.loads(archive.read(installer.MANIFEST))
            self.assertEqual(set(hashes),set(installer.KEYS))
            for key, digest in hashes.items():
                data = (RUNTIME.parent/key).read_bytes()
                self.assertEqual(data,archive.read(key))
                self.assertEqual(digest,hashlib.sha256(data).hexdigest())
            source = archive.read(installer.SOURCES)
            self.assertEqual(source,update(source))

    def test_all_parts(self):
        self.assertEqual(len(BINDINGS),8)
        self.assertEqual(len(fbi.PART_TABLES),15)
        self.assertEqual(sum(b.rows for b in BINDINGS.values()),1103223)
        self.assertEqual(sum(b.rows for b in BINDINGS.values() if b.version==1),427062)
        for b in BINDINGS.values():
            start = 1
            for p in b.parts:
                self.assertEqual(p.first,start)
                key=fbi.PART_IDS[p.path][1]
                link=dict(table_id=key,archive_table_id=b.table_id,archive_asset_id=b.asset_id,
                    source_path=b.source,archive_sha256=b.archive_sha256,member=b.member,
                    first=p.first,rows=p.rows,ordinal_convention='one_based_data_record_excluding_header')
                for n,expected in [(1,start),(p.rows,p.last)]:
                    self.assertEqual(fbi.locate(link,n)['source_record_number'],expected)
                with self.assertRaises(ValueError):
                    fbi.locate(link,p.rows+1)
                start = p.last+1
            self.assertEqual(start,b.rows+1)

    def test_changed_permutation(self):
        proof=dict(ordinal_basis='six_native_fields',rows=3)
        with self.assertRaises(ValueError):
            fbi._match(dict(proof),dict(proof,ordinals=[2,3,2]))
        self.assertEqual(fbi._match(dict(proof),dict(proof,ordinals=[2,3,1]))['ordinals'],[2,3,1])

    def test_terminal_fcc(self):
        with sqlite3.connect(self.work/'parallel_batches.sqlite3') as db:
            db.execute('CREATE TABLE jobs(task_id,family,state,rows)')
            for b in installer.FCC.values():
                db.executemany("INSERT INTO jobs VALUES (?,'row-50','validated',?)",
                               [(b.pages_id,b.rows),(b.identity_id,1)])
            db.commit()
            installer.fcc_finished(self.home,self.work)
            db.execute("UPDATE jobs SET state='running' WHERE task_id=?",(b.pages_id,))
            db.commit()
            with self.assertRaises(ValueError):
                installer.fcc_finished(self.home,self.work)
            db.execute("DELETE FROM jobs WHERE task_id=?",(b.pages_id,))
            db.commit()
            with self.assertRaises(ValueError):
                installer.fcc_finished(self.home,self.work)
        folder = self.home/'substancenet-fcc.test'
        folder.mkdir()
        (folder/'fcc.zip').write_bytes(b'test package')
        log = folder/'run.log'
        log.write_text('FCC deferred | 1 left | primary budget 100 bytes | smallest reservation 200 bytes | controller stopped\n')
        with patch.object(installer,'FCC_PACKAGE',hashlib.sha256(b'test package').hexdigest()):
            installer.fcc_finished(self.home,self.work)
            self.assertFalse(installer.terminal_defer(self.home,2))
            log.write_text(log.read_text()+'Next group starting\n')
            self.assertFalse(installer.terminal_defer(self.home,1))


if __name__=='__main__':
    unittest.main()
