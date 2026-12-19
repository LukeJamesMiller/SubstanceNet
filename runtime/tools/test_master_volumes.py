"""Offline round trip across the real export planner, TAR stream and reader."""
from base64 import b64decode
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import master_volumes as volumes
import read_master

# PyArrow 20, int64 column v=[1,2], no compression, statistics or Arrow schema.
PARQUET = b64decode('UEFSMRUAFSwVLCwVBBUAFQYVBhwAAAACAAAABAEBAAAAAAAAAAIAAAAAAAAAFQQZLDUAGAZzY2hlbWEV'
                    'AgAVBCUCGAF2ABYEGRwZHCYAHBUEGSUGABkYAXYVABYEFlIWUiYISRwVABUAFQIAPCkGGSYABAAAABZS'
                    'FgQmCBZSACggcGFycXVldC1jcHAtYXJyb3cgdmVyc2lvbiAyMC4wLjAZHBwAAAB6AAAAUEFSMQ==')
SHA = hashlib.sha256(PARQUET).hexdigest()


class RoundTrip(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.work, self.plan, self.drive = (self.home / name for name in ('work','plan','drive'))
        for directory in (self.work, self.plan, self.drive):
            directory.mkdir()
        self.cache = self.home / '.substancenet-runtime' / 'master-cache-test' / SHA
        self.cache.parent.mkdir(parents=True)
        self.cache.write_bytes(PARQUET)
        (self.work / 'selected.parquet').write_bytes(PARQUET)
        (self.work / 'unrelated.parquet').write_bytes(b'private')
        self.index = self.work / 'source-documents.sqlite3'
        direct = {f'zip{i}':[f'p{j}' for j in range(i*2, min(i*2+2,15))] for i in range(8)}
        self.required = set(direct) | {f'p{i}' for i in range(16)}
        metadata = dict(generation='test', input_revision='snapshot', fbi_archive_links=direct)
        with closing(sqlite3.connect(self.index)) as db, db:
            db.executescript("""
                CREATE TABLE tables(record_namespace, table_id, master_table_id, source_document_id, payload);
                CREATE TABLE alternate_namespaces(record_namespace, table_id, payload);
                CREATE TABLE documents(source_document_id,payload);
                CREATE TABLE metadata(key,value);
                INSERT INTO documents VALUES ('doc','{"source_document_id":"doc"}');
            """)
            db.executemany('INSERT INTO metadata VALUES (?,?)', ((k,json.dumps(v)) for k,v in metadata.items()))
            for i in range(17):
                task, ns = f'p{min(i,15)}', f'{i:064x}'
                path = self.work / ns / 'TABLE.json'
                path.parent.mkdir()
                data = dict(external_path=str(self.cache)) if i == 0 else dict(path='selected.parquet')
                volumes.save(path,dict(record_identity=dict(namespace=ns,first_native_ordinal=1),row_count=2,
                      descriptor=dict(table_id=task),build_fingerprint=ns,data_files=[dict(size=len(PARQUET),sha256=SHA)]))
                loc = dict(table_id=task,master_table_id='m'+task,record_namespace=ns,source_document_id='doc',
                    source_row=46 if i<15 else 56,row_count=2,native_table={},locator_convention='test',
                    reader=dict(format='parquet'),build_fingerprint=ns,first_native_ordinal=1,
                    table_manifest=path.relative_to(self.work).as_posix(),manifest_signature=volumes.signature(path.stat()),
                    data_files=[dict(data,sha256=SHA,size_bytes=len(PARQUET))])
                if i<15:
                    loc['fbi_source'] = dict(archive_table_id=f'zip{i//2}',rows=2,first=1+2*(i%2))
                if i==16:
                    db.execute('INSERT INTO alternate_namespaces VALUES (?,?,?)',(ns,task,json.dumps(loc)))
                else:
                    db.execute("INSERT INTO tables VALUES (?,?,?,'doc',?)",(ns,task,'m'+task,json.dumps(loc)))
        files = dict(index=dict(path=self.index.name,size_bytes=self.index.stat().st_size))
        self.entry = dict(generation='test',input_revision='snapshot',files=files,
                          counts=dict(tables=16,alternate_namespaces=1,data_files=16))
        for name in ('master-entrypoint.json','acs-2016-alaska-county-reference.json','fbi-archive-associations-v1.json'):
            volumes.save(self.work/name,self.entry)

    def prepare(self):
        return volumes.prepare(self.home,self.work,self.plan,self.entry,self.required,lambda:None)

    def test_round_trip(self):
        with patch.object(volumes,'MIB',8):  # Force multiple small volumes.
            totals, objects = self.prepare()
        self.assertEqual([totals[k] for k in ('rows','referenced_members','mapped_catalog_ids','parquet_members',
                                              'alternate_namespaces','fbi_archive_associations')],[32,1,24,16,1,8])
        self.assertGreater(sum(obj.name.startswith('row-46-') for obj in objects),1)
        for obj in objects:
            raw = b''.join(obj.chunks())
            self.assertEqual(len(raw),obj.size)
            self.assertEqual(raw,b''.join(obj.chunks()))
            target = self.drive/obj.name
            target.write_bytes(raw)
            if obj.name.endswith('.tar'):
                with tarfile.open(target,'r:') as tar:
                    self.assertNotIn('unrelated.parquet',tar.getnames())
                    self.assertTrue(all(m.isfile() and not m.name.startswith('/') for m in tar))
        self.work.rename(self.home/'offline')
        self.cache.unlink()
        out = self.home/'extracted'
        read_master.read(self.drive,table='p0',destination=out)
        self.assertEqual((out/'part-00001.parquet').read_bytes(),PARQUET)
        link = read_master.read(self.drive,record=f'snmr-v1:{1:064x}:2')['selector']['fbi_source']
        self.assertEqual(link['source_record_number'],4)
        alt = read_master.read(self.drive,record=f'snmr-v1:{16:064x}:1')
        self.assertTrue(alt['alternate'])
        self.assertEqual(alt['files'][0]['member'],read_master.read(self.drive,table='p15')['files'][0]['member'])

    def test_mismatched_receipt(self):
        self.cache.write_bytes(b'PAR1'+bytes(len(PARQUET)-4))
        _, objects = self.prepare()
        with self.assertRaisesRegex(ValueError,'receipt mismatch'):
            b''.join(next(o for o in objects if o.name.startswith('row-46-')).chunks())

    def test_incomplete_and_changed(self):
        self.required.add('missing')
        with self.assertRaisesRegex(ValueError,'missing from map'):
            self.prepare()
        self.required.remove('missing')
        (self.work / ('0'*64) / 'TABLE.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'Changed table manifest'):
            self.prepare()

    def test_forbidden_external(self):
        p = self.home/'other.parquet'
        p.write_bytes(PARQUET)
        with self.assertRaisesRegex(ValueError,'external Parquet'):
            volumes.resolve_payload(self.home,self.work,dict(reader=dict(format='parquet'),table_id='test'),
                                    dict(external_path=str(p),sha256=SHA,size_bytes=len(PARQUET)))


if __name__ == '__main__':
    unittest.main()
