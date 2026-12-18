"""Check new routes, historical table reuse, authority boundaries and report semantics."""
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import substancenet_master_data as data
from substancenet_master_format_audit import classify, audit
from substancenet_master_coverage import _initialize
from substancenet_master_formats import restore_archive, prepare
from substancenet_master_catalog import SourceReferenceError


class Routes(unittest.TestCase):
    def test_county_list_preserves_last_county_and_rejects_ambiguous_end(self):
        from substancenet_master_native_layers import county_list_layout
        header = ['CBSA Code'] + [''] * 6 + ['County/County Equivalent', 'State Name',
                                            'FIPS State Code', 'FIPS County Code', 'Status']
        county = ['49820'] + [''] * 6 + ['Zapata County', 'Texas', '48', '505', 'Central']
        rows = [[], ['Title'], header, county, county, [], ['Source: Census']]
        sheet = SimpleNamespace(ncols=12, row_values=rows.__getitem__)
        result = county_list_layout(sheet,len(rows))
        self.assertEqual((result['header_row'],result['first_data_row'],result['last_data_row'],
                          result['data_row_count']), (3,4,5,2))
        rows.append(county)
        self.assertIsNone(county_list_layout(sheet,len(rows)))
        rows.pop()
        rows[4] = county[:10] + ['5']
        self.assertIsNone(county_list_layout(sheet,len(rows)))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def test_previous_reader_keys(self):
        self.assertEqual(set(data._FORMAT_SIGNATURE_PAIRS), set(data._FORMAT_READER_DEFINITIONS)-{'native_extra'})
        for fmt,(new,previous) in data._FORMAT_SIGNATURE_PAIRS.items():
            with self.subTest(fmt=fmt):
                actual = data._reader_implementation(fmt)
                self.assertEqual(actual['reader_code_sha256'], new)
                self.assertTrue(data.implementation_compatible(
                    dict(actual, reader_code_sha256=previous), reader_format=fmt))
                with patch.object(data,'_reader_ast_signature',return_value=previous):
                    old_key = data.reader_compatibility_key(fmt)
                self.assertEqual(data.reader_compatibility_key(fmt),old_key)
                with patch.object(data,'_reader_ast_signature',return_value='0'*64):
                    self.assertFalse(data.implementation_compatible(
                        dict(actual, reader_code_sha256=previous), reader_format=fmt))

    @staticmethod
    def record(row, fmt, name, **details):
        return dict(row=row, table_id='table-'+name, asset_id='asset-'+name, name=name,
                    format=fmt, schema_complete=True, **details)

    def test_routes_are_exclusive(self):
        ts=[self.record(3,'xls','List 1'),self.record(6,'zip','a',archive_member='a.txt'),
            self.record(5,'zip','c.gdb#map',archive_member='c.gdb'),
            self.record(51,'tab','vote.tab'),self.record(18,'jsonl','sample.jsonl'),
            self.record(61,'0-20261207','climdiv-tmpccy-v1.0.0-20261207'),
            self.record(34,'tar','data.json#records',archive_member='data.json',json_container='records'),
            self.record(36,'zip','d.xml',archive_member='d.xml',native_structure={'occurrences_by_path':{'a':1}}),
            self.record(47,'json','completed'),self.record(47,'zip','geo/*.csv'),
            self.record(51,'csv','county.csv'),self.record(3,'xlsx','new')]
        other=[self.record(61,'0-20261207','request'),self.record(5,'zip','not-a-table'),
               self.record(27,'pdf','retrieval_receipt'),self.record(50,'tar','metadata_identity')]
        mapping=classify(ts+other,self.work)
        for table in ts:
            self.assertEqual(len(mapping[table['table_id']]),1,table)
        for table in other:
            self.assertFalse(mapping[table['table_id']])

    def test_audit_preserves_actual_job_state(self):
        records=[self.record(3,'xls',f'sheet{i}') for i in range(6)]
        (self.work/'inputs').mkdir()
        with sqlite3.connect(self.work/'inputs/catalog.sqlite3') as cat, sqlite3.connect(
                self.work/'file-coverage.sqlite3') as cov:
            cat.execute('create table records(catalog,identity,payload)')
            _initialize(cov)
            for i,t in enumerate(records):
                cat.execute('insert into records values(?,?,?)',('tables', t['table_id'], json.dumps(t)))
                cov.execute('insert into assets(asset_id,source_row,table_count,reference_without_tables) values(?,3,1,0)',(t['asset_id'],))
                cov.execute('insert into tables values(?,?,1,0)',(t['table_id'], t['asset_id']))
                if i in (1,2,3):
                    cov.execute('insert into journal_tables values(?,?,?,?,0)', (t['table_id'],i==1,i==2,i==3))
                if i in (4,5):
                    cov.execute('insert into linked_tables values(?,?,?)',(t['table_id'],i==4,i==5))
            cov.execute("insert into assets(asset_id,source_row,table_count,reference_without_tables,state) values('untabled',47,0,0,'blocked')")
        self.assertEqual(audit(self.work)['counts'],dict(ordinary=1,**{'retry-held':1,'retry-failed':1,'asset':1}))

    def test_archive_match(self):
        table=self.record(5,'zip','c.gdb#map',archive_member='c.gdb')
        source='snapshots/first-2025-12/row_05/map.zip'
        store=SimpleNamespace(json=lambda _:dict(sha256='a'*64,file_bytes=42,release_asset_id=12))
        result=restore_archive(store,SimpleNamespace(restore=lambda r:r),table,source,'a'*64,42)
        self.assertEqual(result['destination'],dict(kind='github_release',asset_id=12))
        with self.assertRaises(SourceReferenceError):
            restore_archive(store,None,table,source,'b'*64,42)
        with self.assertRaises(ValueError):
            prepare(dict(table,archive_member='../c.gdb'),[], 'filegdb')

    def test_real_tar_json_and_timestamps(self):
        import tarfile,io
        for tar in (True,False):
            name='q.json'
            contents=b'[{"id":"012"}]' if tar else b'{"reused_capture_timestamps":["00012"]}'
            src=self.work/('file.tar' if tar else 'report.json')
            if tar:
                with tarfile.open(src,'w') as writer:
                    info=tarfile.TarInfo(name)
                    info.size=len(contents)
                    writer.addfile(info,io.BytesIO(contents))
                table=self.record(34,'tar','q.json#records',archive_member=name,json_container='records')
                reader=prepare(table,[],'archive_json')
            else:
                src.write_bytes(contents)
                table=self.record(27,'json','reused_capture_timestamps')
                reader=dict(format='json_array',encoding='utf-8',string_scalar_array=True,json_path=[table['name']])
            desc=dict(source_row=table['row'],source_occurrence_id=table['asset_id'],table_id=table['table_id'],
                      artifact=dict(path=str(src),asset_id=table['asset_id'],sha256=hashlib.sha256(src.read_bytes()).hexdigest()),
                      reader=reader,fields=[dict(native_position=1,native_name='id' if tar else '$value',field_id='field')],
                      lineage={'level':'direct_record_field'})
            built=data.build_table(desc,self.work/'output')
            self.assertEqual(built['row_count'],1)
            self.assertTrue(data.build_table(desc,self.work/'output')['resumed'])


if __name__ == '__main__':
    unittest.main()
