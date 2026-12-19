"""Private occurrence mapping and export tests using synthetic locations."""
from contextlib import closing
import csv
import hashlib
import json
import sqlite3
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import cms_source_update as update
import master_volumes as volumes
import read_master
import substancenet_master_cms_links as cms
import test_master_volumes as sample


class Associations(unittest.TestCase):
    def setUp(self):
        self.base = sample.RoundTrip()
        self.base.setUp()
        self.addCleanup(self.base.doCleanups)
        self.work,self.index = self.base.work,self.base.index
        self.inputs = self.work/'inputs'
        self.inputs.mkdir()
        self.ids = {item[0] for item in cms.PAIRS}
        self.patch = patch.dict(sys.modules,substancenet_master_cms_occurrences=SimpleNamespace(
            read_occurrences=lambda work: self.ids))
        self.patch.start()
        self.addCleanup(self.patch.stop)
        with closing(sqlite3.connect(self.inputs/'catalog.sqlite3')) as cat,cat, \
             closing(sqlite3.connect(self.inputs/'restoration.sqlite3')) as receipts,receipts, \
             closing(sqlite3.connect(self.index)) as db,db:
            cat.execute('create table records(catalog,identity,source_row,payload)')
            receipts.execute('create table receipts(path,sha256,size_bytes)')
            for alias,occurrence,task,asset,name,count,size,sha in cms.PAIRS:
                year = name.split('/')[0][-4:]
                old = 'private-production/tests/row18-'+year+'/'+name.split('/')[-1]
                for t,a,path in ((alias,occurrence,old),(task,asset,name)):
                    table = dict(name=path,table_id=t,asset_id=a,format='jsonl.gz',schema_id=cms.SCHEMA,
                                 edition=year,row_count=count,evidence=['matching-manifest'])
                    source = dict(asset_id=a,format='jsonl.gz',path=path,local_path=path,sha256=sha if t==task else None,
                                  size_bytes=size,evidence_reference=path)
                    cat.execute('insert into records values ("tables",?,18,?)',(t,json.dumps(table)))
                    cat.execute('insert into records values ("assets",?,18,?)',(a,json.dumps(source)))
                receipts.execute('insert into receipts values (?,?,?)',(old,sha,size))
                doc = dict(source_document_id=asset,census_asset_id=asset,artifact=dict(sha256=sha))
                db.execute('insert into documents values (?,?)',(asset,json.dumps(doc)))
                namespace = hashlib.sha256(task.encode()).hexdigest()
                path = self.work/namespace/'TABLE.json'
                path.parent.mkdir()
                volumes.save(path,dict(record_identity=dict(namespace=namespace,first_native_ordinal=2),
                    descriptor=dict(table_id=task),row_count=count,build_fingerprint=namespace,
                    data_files=[dict(size=len(sample.PARQUET),sha256=sample.SHA)]))
                loc = dict(table_id=task,master_table_id='master-'+task,census_asset_id=asset,
                    census_schema_id=cms.SCHEMA,record_namespace=namespace,source_row=18,source_document_id=asset,
                    native_table=dict(name=name),locator_convention='jsonl',reader=dict(format='jsonl',header_records=1),
                    first_native_ordinal=2,row_count=count,table_manifest=namespace+'/TABLE.json',
                    manifest_signature=volumes.signature(path.stat()),build_fingerprint=namespace,
                    data_files=[dict(path='selected.parquet',sha256=sample.SHA,size_bytes=len(sample.PARQUET))])
                db.execute('insert into tables values (?,?,?,?,?)',(namespace,task,'master-'+task,asset,json.dumps(loc)))
                self.base.required.update([task,alias])
        self.base.entry['counts'].update(tables=36,data_files=36)
        self.refresh()

    def refresh(self):
        self.base.entry['files']['index']['size_bytes']=self.index.stat().st_size

    def test_attach_verify_export_and_read(self):
        c = self.base
        update.preflight(self.work,c.required,c.entry)
        bindings = cms.bindings(self.work)
        with closing(sqlite3.connect(self.index)) as db,db:
            links = cms.connect(db,bindings,attach=True)
            self.assertEqual(links,cms.connect(db,bindings))
        self.refresh()
        c.entry['counts']['cms_occurrence_associations']=20
        update.preflight(self.work,c.required,c.entry)
        totals,objects = c.prepare()
        self.assertEqual(totals['mapped_catalog_ids'],64)
        self.assertEqual(totals['parquet_members'],36)
        self.assertEqual(totals['rows'],2367833+32)
        for obj in objects:
            (c.drive/obj.name).write_bytes(b''.join(obj.chunks()))
        with (c.drive/'cms-occurrences.csv').open() as f:
            self.assertEqual(len(list(csv.DictReader(f))),20)
        for alias,item in links.items():
            scan = read_master.read(c.drive,table=item['table_id'])
            duplicate = read_master.read(c.drive,table=alias)
            self.assertEqual(duplicate['files'],scan['files'])
            self.assertEqual(duplicate['requested_table_id'],alias)
            rid = 'snmr-v1:'+scan['record_namespace']+':'
            for ordinal in (2,item['rows']+1):
                located = read_master.read(c.drive,record=rid+str(ordinal))
                self.assertEqual(located['cms_occurrence'],item)
                self.assertEqual(located['selector']['native_record_ordinal'],ordinal)
            with self.assertRaises(ValueError):
                read_master.read(c.drive,record=rid+'1')

    def test_not_just_a_count(self):
        self.ids.remove(cms.PAIRS[0][0])
        self.ids.add('wrong')
        with self.assertRaisesRegex(ValueError,'Unexpected credited'):
            cms.bindings(self.work)

    def test_changed_private_bytes(self):
        with closing(sqlite3.connect(self.inputs/'restoration.sqlite3')) as db,db:
            db.execute("UPDATE receipts SET sha256='different' WHERE rowid=1")
        with self.assertRaisesRegex(ValueError,'private receipt'):
            cms.bindings(self.work)

    def test_wrong_scan_count(self):
        with closing(sqlite3.connect(self.index)) as db,db:
            db.execute("""UPDATE tables SET payload=json_set(payload,'$.row_count',1) WHERE table_id=?""",
                       (cms.PAIRS[0][2],))
            with self.assertRaisesRegex(ValueError,'ordinal range'):
                cms.connect(db,cms.bindings(self.work),attach=True)

    def test_no_credit_without_association(self):
        with self.assertRaisesRegex(ValueError,'missing from map'):
            self.base.prepare()

    def test_unrelated_mapper_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'Cannot identify'):
            update.update(b'pass\n')


if __name__=='__main__':
    unittest.main()

