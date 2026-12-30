"""Offline tests of the private export reader using small synthetic volumes."""
from contextlib import closing
import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest

from substancenet_reader import read_master as reader

HEADER = ('source_row,table_id,record_namespace,source_document_id,alternate,table_rows,manifest_archive,'
          'manifest_member,file_number,archive,member,size_bytes,sha256').split(',')
DATA = b'PAR1samplePAR1'
SHA = hashlib.sha256(DATA).hexdigest()
KEY = 'a' * 64
OTHER = 'b' * 64
RID = 'snmr-v1:' + KEY + ':'


class Reader(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.output = self.root / 'A new folder'
        self.index = self.root / 'source-documents.sqlite3'
        self.rows = []
        self.manifests = {}
        with closing(sqlite3.connect(self.index)) as db, db:
            db.executescript("""
                CREATE TABLE tables(record_namespace,table_id,master_table_id,source_document_id,payload);
                CREATE TABLE alternate_namespaces(record_namespace,table_id,payload);
                CREATE TABLE documents(source_document_id,payload);
                INSERT INTO documents VALUES ('doc','{"source_document_id":"doc","artifact_id":"file"}');
            """)
            for alt, namespace in enumerate((KEY, OTHER)):
                name = namespace + '/TABLE.json'
                loc = dict(source_row=47, table_id='table', master_table_id='mt', record_namespace=namespace,
                           source_document_id='doc', row_count=3, build_fingerprint=namespace,
                           first_native_ordinal=2, native_table={'name':'native.csv'}, locator_convention='test',
                           reader={'format':'csv'}, data_files=[dict(size_bytes=len(DATA), sha256=SHA)])
                if alt:
                    db.execute("INSERT INTO alternate_namespaces VALUES (?,'table',?)", (namespace,json.dumps(loc)))
                else:
                    db.execute("INSERT INTO tables VALUES (?,'table','mt','doc',?)", (namespace,json.dumps(loc)))
                identity = dict(namespace=namespace, first_native_ordinal=2, ordinal_runs=[[2,2],[4,5]],
                                nested_member_runs=[[2,2,None,'1.gz'],[4,5,'2.zip','2.csv']])
                self.manifests[name] = json.dumps(dict(record_identity=identity, build_fingerprint=namespace,
                    descriptor={'table_id':'table'}, row_count=3, data_files=[dict(size=len(DATA), sha256=SHA)])).encode()
                self.rows.append([47,'table',namespace,'doc',alt,3,'meta.tar',name,1,'data.tar','data/p.parquet',len(DATA),SHA])
        self.write_csv()

    def write_csv(self):
        with (self.root / 'members.csv').open('w', newline='') as stream:
            csv.writer(stream).writerows([HEADER, *self.rows])

    def volume(self, name, members):
        with tarfile.open(self.root / name, 'w:') as tar:
            for key, payload in members.items():
                info = tarfile.TarInfo(key)
                if payload is None:
                    info.type, info.linkname = tarfile.SYMTYPE, '../target'
                    tar.addfile(info)
                else:
                    info.size = len(payload)
                    tar.addfile(info, io.BytesIO(payload))

    def test_cli_partial_download(self):
        command = [sys.executable, '-IB', reader.__file__, '--root', str(self.root), '--table', 'mt']
        value = json.loads(subprocess.check_output(command))
        self.assertEqual(value['files'][0]['archive'], 'data.tar')
        self.assertEqual(value['source_document']['artifact_id'], 'file')
        with self.assertRaises(FileNotFoundError):
            reader.read(self.root, record=RID+'2')
        with self.assertRaises(ValueError):
            reader.read(self.root, table='unknown')

    def test_record_without_data_volume(self):
        self.volume('meta.tar', self.manifests)
        value = reader.read(self.root, record='snmr-v1:'+OTHER+':5')
        self.assertTrue(value['alternate'])
        self.assertEqual(value['canonical_namespace'], KEY)
        self.assertEqual(value['selector']['outer_archive_member'], '2.zip')
        self.assertEqual(value['selector']['one_based_member_record_ordinal'], 2)
        for invalid in (RID+'1', RID+'3', RID+'6', RID+'-1', RID+'0', 'snmr-v1:x:3'):
            with self.assertRaises(ValueError):
                reader.read(self.root, record=invalid)

    def test_fbi_mapping(self):
        identity = dict(first_native_ordinal=1)
        link = dict(first=101, rows=3)
        loc = dict(reader={'format':'parquet'}, row_count=3, fbi_source=link)
        self.assertEqual(reader.locate(loc, identity, 2)['fbi_source']['source_record_number'], 102)
        link['ordinals'] = [22, 17, 203]
        self.assertEqual(reader.locate(loc, identity, 2)['fbi_source']['source_record_number'], 17)

    def test_extract_exact_bytes_no_overwrite(self):
        self.volume('meta.tar', self.manifests)
        self.volume('data.tar', {'skip':b'skip', 'data/p.parquet':DATA})
        result = reader.read(self.root, table='table', destination=self.output)
        self.assertEqual((self.output / 'TABLE.json').read_bytes(), self.manifests[KEY+'/TABLE.json'])
        self.assertEqual((self.output / result['files'][0]['local_file']).read_bytes(), DATA)
        with self.assertRaises(FileExistsError):
            reader.read(self.root, table='table', destination=self.output)

    def test_corrupt_or_unsafe_member(self):
        self.volume('meta.tar', self.manifests)
        for bad in (None, DATA[:-1], DATA[::-1]):
            self.volume('data.tar', {'data/p.parquet':bad})
            with self.assertRaises(ValueError):
                reader.read(self.root, record=RID+'4', destination=self.output)
            self.assertFalse(self.output.exists())
        self.rows[0][9] = '../escape.tar'
        self.write_csv()
        with self.assertRaises(ValueError):
            reader.read(self.root, table='table', destination=self.output)
        self.assertFalse(self.output.exists())

    def test_wrong_manifest_or_duplicate_csv(self):
        self.volume('meta.tar', {KEY+'/TABLE.json': self.manifests[OTHER+'/TABLE.json']})
        with self.assertRaises(ValueError):
            reader.read(self.root, record=RID+'2')
        self.rows.append(self.rows[0])
        self.write_csv()
        with self.assertRaises(ValueError):
            reader.read(self.root, table='table')


if __name__ == '__main__':
    unittest.main()
