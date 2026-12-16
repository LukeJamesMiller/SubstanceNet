"""Focused checks of recovery and actual frozen bytes; no paid model requests."""
import csv
from contextlib import closing
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from next_agent.models import LedgerGateway, ResponsesBackend, RetryableRequest, RequestUncertain, BudgetUnavailable
from next_agent.production import SAMPLE, SAMPLE_EVIDENCE, locate_tables
from next_agent.state import read
from next_agent.storage import relocate, stat_identity, digest_file
from next_agent.provider_usage import report


class Ledger:
    def __init__(self): self.rows = {}
    def check_available(self): pass
    def start_request(self, model, role, reservation_usd):
        i = str(len(self.rows)+1)
        self.rows[i] = dict(state='pending', reservation_usd=reservation_usd, charge_usd=0)
        return i
    def reject_request(self, identity): self.rows[identity].update(state='rejected', reservation_usd=0)
    def finish_request(self, identity, usage, response_id):
        self.rows[identity].update(state='complete', reservation_usd=0, charge_usd=.1, response_id=response_id)
        return .1
    def totals(self):
        return {'pending':sum(v['reservation_usd'] for v in self.rows.values()), 'charged':sum(v['charge_usd'] for v in self.rows.values())}


class TransportTests(unittest.TestCase):
    def test_confirmed_connect_failures_release_reservations_and_count_exact_input(self):
        try: import httpx
        except ImportError: self.skipTest('httpx is not installed')
        class Client:
            def __init__(self): self.responses = self; self.input_tokens = self; self.count_calls = 0
            def with_options(self, **kwargs): return self
            def count(self, **kwargs): self.count_calls += 1; self.kwargs = kwargs; return SimpleNamespace(input_tokens=123)
            def create(self, **kwargs): raise httpx.ConnectError('DNS or connection failure')
        client = Client()
        priced = []
        def pricing(model, usage): priced.append(usage); return .7
        gateway = LedgerGateway(Ledger, pricing)
        try:
            backend = ResponsesBackend(gateway, client=client)
            for _ in range(12):
                with self.assertRaises(RetryableRequest): backend.respond([{'role':'user','content':'data'}], [], 'sol','low','supervisor', lambda _: None)
            self.assertEqual(client.count_calls, 12)
            self.assertEqual(gateway.totals()['pending'], 0)
            self.assertEqual(gateway.totals()['unreconciled_exposure_usd'], 0)
            self.assertTrue(all(row['input_tokens']==123 for row in priced))
        finally: gateway.close()

    def test_ambiguous_read_failures_bounded_and_persisted(self):
        try: import httpx
        except ImportError: self.skipTest('httpx is not installed')
        class Client:
            def __init__(self): self.responses = self
            def with_options(self, **kwargs): return self
            def create(self, **kwargs): raise httpx.ReadTimeout('request may have reached provider')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'exposure.json'
            gateway = LedgerGateway(Ledger, lambda *_: 1.2, exposure_path=path)
            try:
                backend = ResponsesBackend(gateway, client=Client())
                for _ in range(4):
                    with self.assertRaises(RequestUncertain): backend.respond([], [], 'sol','low','supervisor', lambda _: None)
                with self.assertRaises(BudgetUnavailable): backend.respond([], [], 'sol','low','supervisor', lambda _: None)
                self.assertAlmostEqual(gateway.totals()['pending'], 4.8)
                self.assertAlmostEqual(sum(read(path).values()), 4.8)
            finally: gateway.close()

    def test_token_count_unavailable_does_not_reserve_inference(self):
        class Client:
            def __init__(self): self.responses = self; self.input_tokens = self
            def count(self, **kwargs): raise OSError('offline')
            def create(self, **kwargs): raise AssertionError('No inference should be sent')
        gateway = LedgerGateway(Ledger, lambda *_: 1)
        try:
            with self.assertRaises(RetryableRequest): ResponsesBackend(gateway, client=Client()).respond([], [], 'sol','low','supervisor',lambda _:None)
            self.assertEqual(gateway.totals()['pending'],0)
        finally: gateway.close()

    def test_provider_usage_aggregates_pages_without_releasing_reservations(self):
        requested=[]
        def opener(req, timeout):
            requested.append(req.full_url)
            if '/costs?' in req.full_url:
                data={'data':[{'results':[{'amount':{'value':.25,'currency':'usd'}}]}], 'has_more':False}
            elif 'page=next' in req.full_url:
                data={'data':[{'results':[{'model':'sol','input_tokens':40,'output_tokens':10,'num_model_requests':1}]}], 'has_more':False}
            else:
                data={'data':[{'results':[{'model':'sol','input_tokens':100,'output_tokens':20,'num_model_requests':2}]}], 'has_more':True,'next_page':'next'}
            return io.BytesIO(json.dumps(data).encode())
        with patch.dict(os.environ, {'OPENAI_ADMIN_KEY':'fixture-secret'}):
            result=report(1,2,'proj_fixture',key_id='key_fixture',opener=opener)
        self.assertEqual(result['reported_cost_usd'],'0.25')
        self.assertEqual(result['usage_by_model']['sol']['num_model_requests'],3)
        self.assertEqual(result['usage_by_model']['sol']['input_tokens'],140)
        self.assertEqual(len(requested),3)
        self.assertTrue(all('project_ids=proj_fixture' in url and 'api_key_ids=key_fixture' in url for url in requested))
        self.assertNotIn('fixture-secret',json.dumps(result,default=str))


class DataTests(unittest.TestCase):
    def test_real_frozen_source_hash_and_native_lexical_values(self):
        evidence=read(SAMPLE_EVIDENCE)
        self.assertEqual(digest_file(SAMPLE),evidence['sha256'])
        with SAMPLE.open(encoding='utf-8-sig',newline='') as stream:
            header,*rows=csv.reader(stream)
        self.assertEqual((len(rows),len(header)),(1,123))
        self.assertEqual(rows[0][header.index('FIPS')],'11001')
        self.assertEqual(rows[0][header.index('SPL_THEMES')],'-999.0')
        self.assertEqual(len(rows[0]),len(header))

    def test_source_selection_uses_existing_asset_table_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'catalog.sqlite3'
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('CREATE TABLE records(catalog,identity,source_row,asset_id,ordinal,payload)')
                asset={'asset_id':'fixture-asset','path':SAMPLE.name,'evidence_reference':read(SAMPLE_EVIDENCE)['source_path'],'sha256':read(SAMPLE_EVIDENCE)['sha256']}
                db.execute('INSERT INTO records VALUES(?,?,?,?,?,?)',('assets','fixture-asset',48,'fixture-asset',1,json.dumps(asset)))
                db.execute('INSERT INTO records VALUES(?,?,?,?,?,?)',('tables','fixture-table',48,'fixture-asset',2,json.dumps({'table_id':'fixture-table','asset_id':'fixture-asset'})))
            result,tables=locate_tables(path,read(SAMPLE_EVIDENCE)['source_path'],source_row=48)
            self.assertEqual(result,asset)
            self.assertEqual(tables[0]['table_id'],'fixture-table')

    def test_real_cached_source_moves_across_filesystems_without_touching_parquet_or_original(self):
        if not Path('/dev/shm').is_dir() or os.stat('/dev/shm').st_dev==os.stat(tempfile.gettempdir()).st_dev:
            self.skipTest('No second writable filesystem available')
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory(dir='/dev/shm') as other:
            work=Path(d);cache=work/'inputs/cache'; objects=cache/'objects';objects.mkdir(parents=True)
            payload=objects/'retained'; shutil.copyfile(SAMPLE,payload)
            parquet=objects/'accepted-reference'; parquet.write_bytes(b'PAR1-reference-fixture-PAR1')
            original=SAMPLE.read_bytes()
            with closing(sqlite3.connect(cache/'cache.sqlite3')) as db, db:
                db.execute('CREATE TABLE cache(key TEXT PRIMARY KEY,path TEXT,identity TEXT,sha256 TEXT,size_bytes INTEGER)')
                for i,p in enumerate((payload,parquet)):
                    db.execute('INSERT INTO cache VALUES(?,?,?,?,?)',(str(i),str(p),json.dumps(stat_identity(p)),digest_file(p),p.stat().st_size))
            inode=parquet.stat().st_ino
            result=relocate(work,Path(other),2**63-1,reserve_bytes=0,progress=lambda _:None)
            self.assertEqual(result['moved_bytes'],len(original))
            self.assertTrue(payload.is_symlink())
            self.assertEqual(payload.read_bytes(),original)
            self.assertEqual(SAMPLE.read_bytes(),original)
            self.assertEqual(parquet.stat().st_ino,inode)
            with closing(sqlite3.connect(cache/'cache.sqlite3')) as db, db:
                new_path,new_identity=db.execute('SELECT path,identity FROM cache WHERE key=?',('0',)).fetchone()
            self.assertEqual(Path(new_path).stat().st_dev,os.stat(other).st_dev)
            self.assertEqual(json.loads(new_identity),stat_identity(new_path))


if __name__=='__main__': unittest.main()
