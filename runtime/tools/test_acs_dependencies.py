"""Scratch-only tests against the production ACS converter and SQLite writers."""
from contextlib import closing
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import sqlite3
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

import acs_dependencies as guard
import substancenet_master_acs_sequence as acs
import substancenet_master_coverage as coverage
import substancenet_master_data as data
from substancenet_master_parallel import BatchJournal


def change(path, statement, values=()):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(statement, values)


def make_archive(path, year, fmt):
    outer = 'Alabama_All_Geographies_Not_Tracts_Block_Groups.zip'
    inner = f'e{year}5al0025000.txt'
    target = BytesIO()
    with zipfile.ZipFile(target, 'w') as bundle:
        bundle.writestr(inner, f'ACSSF,{year}e5,al,000,0025,0000001,125\n')
    payload = target.getvalue()
    if fmt == 'zip':
        with zipfile.ZipFile(path, 'w') as bundle:
            bundle.writestr(outer, payload)
    else:
        with tarfile.open(path, 'w') as bundle:
            entry = tarfile.TarInfo(outer)
            entry.size = len(payload)
            bundle.addfile(entry, BytesIO(payload))
    return dict(container_format=fmt, members=[[outer, inner]])


class GuardTests(unittest.TestCase):
    def setup_archive(self, year=2017):
        config = Path(guard.__file__).with_name('ACS_REPAIR_MANIFEST.json')
        route = self.route = next(r for r in json.loads(config.read_text())['routes'] if r['year'] == year)
        asset = self.asset = guard.ARCHIVES[year][0]
        fmt = acs.ARCHIVES[asset][1]
        self.assertEqual((year, fmt, route['sha256'], route['size']), acs.ARCHIVES[asset])
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name).resolve()
        work = self.work = home/'work'
        (work/'inputs').mkdir(parents=True)
        target = home/'archive'
        selector = make_archive(target, year, fmt)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        size = target.stat().st_size
        self.path = target.rename(home/digest)
        self.identity = guard._stat(self.path)
        route.update(sha256=digest,size=size)
        synthetic = patch.dict(guard.ARCHIVES, {year: (asset, digest, size)})
        synthetic.start()
        self.addCleanup(synthetic.stop)
        task = self.task = 'row-47-table-1234567890abcdef12345678'
        source = route['sidecar'].removesuffix('.sidecar.json')
        label = 'retained-reader/sequence-0025/e'
        table = dict(table_id=task, asset_id=asset, row=47, format=fmt, schema_complete=True,
                     schema_binding='Release-specific native reader dictionary', evidence=[acs.dictionary(year)], name=label)
        original = dict(asset_id=asset, evidence_reference=source, sha256=digest, size_bytes=size)
        catalog = self.catalog = work/'inputs/catalog.sqlite3'
        change(catalog,'CREATE TABLE records(catalog,ordinal,source_row,identity,table_id,asset_id,payload)')
        change(catalog,"INSERT INTO records VALUES ('assets',0,47,?,NULL,?,?)",(asset,asset,json.dumps(original)))
        change(catalog,"INSERT INTO records VALUES ('tables',1,47,?,?,?,?)",(task,task,asset,json.dumps(table)))
        labels = 'FILEID FILETYPE STUSAB CHARITER SEQUENCE LOGRECNO VALUE'.split()
        fields = [dict(field_id=f'field-{i}', native_name=name, native_position=i) for i,name in enumerate(labels,1)]
        descriptor = dict(source_row=47, source_occurrence_id=asset, table_id=task, fields=fields,
            artifact=dict(asset_id=asset, path=str(self.path), sha256=digest, source_path=source),
            reader=dict(format=acs.FORMAT, encoding='ascii', delimiter=',', header_records=0, acs_sequence=selector),
            native_table=dict(kind='archive_member',name=label), metadata=dict(census_table=table),
            lineage=dict(level='direct_record_field'))
        root = self.root = work/'private-staging'/('home-output' if year==2018 else '')/(acs.FAMILY+'-batch')
        with patch.dict(acs.ARCHIVES, {asset:(year,fmt,digest,size)}):
            manifest = data.build_table(descriptor,root)
        self.manifest = root/manifest['manifest_path']
        self.output = root/manifest['data_files'][0]['relative_path']
        self.registry = root/'provenance.sqlite'
        self.journal = work/'parallel_batches.sqlite3'
        with closing(BatchJournal(work)) as journal:
            journal.record(acs.FAMILY,task,'validated',rows=manifest['row_count'],bytes_written=self.output.stat().st_size,
                           source_row=47,output_root=str(root.relative_to(work)),
                           manifest=manifest['manifest_path'],build_fingerprint=manifest['build_fingerprint'])
        self.coverage = work/'file-coverage.sqlite3'
        with closing(sqlite3.connect(self.coverage)) as db, db:
            coverage._initialize(db)
            db.execute('CREATE TEMP TABLE changed_tables(table_id TEXT PRIMARY KEY)')
            coverage._refresh_catalog(db,catalog)
            coverage._refresh_journal(db,self.journal)
            coverage._refresh_files(db,all_assets=True)

    def verify(self):
        return guard.verify(self.work,self.route,self.path,self.identity)

    def test_read_only(self):
        self.setup_archive()
        def record():
            # SQLite's shared-memory reader locks may update the -shm timestamp.
            return {p:(None if p.name.endswith('-shm') else guard._stat(p),hashlib.sha256(p.read_bytes()).hexdigest())
                    for p in self.work.parent.rglob('*') if p.is_file()}
        before = record()
        self.assertEqual(self.verify(),1)
        self.assertEqual(before,record())

    def test_zip(self):
        self.setup_archive(2018)
        self.assertEqual(self.verify(),1)

    def test_incomplete(self):
        self.setup_archive()
        change(self.coverage, "UPDATE assets SET state='partial'")
        with self.assertRaisesRegex(ValueError,'coverage'): self.verify()

    def test_failed(self):
        self.setup_archive()
        for state in ('failed','planned','running','held','output_written'):
            change(self.journal, 'UPDATE jobs SET state=?',(state,))
            with self.subTest(state=state), self.assertRaises(ValueError): self.verify()

    def test_stale_coverage(self):
        self.setup_archive()
        change(self.catalog, "UPDATE records SET identity='row-47-table-changed' WHERE catalog='tables'")
        with self.assertRaisesRegex(ValueError,'identities'): self.verify()

    def test_unknown_use(self):
        self.setup_archive()
        change(self.registry, "UPDATE materializations SET table_manifest='unreviewed.json'")
        with self.assertRaisesRegex(ValueError,'materialization'): self.verify()

    def test_inactive_output(self):
        self.setup_archive()
        change(self.registry,'DELETE FROM active_table_builds')
        with self.assertRaisesRegex(ValueError,'registry'): self.verify()

    def test_unreadable_metadata(self):
        self.setup_archive()
        change(self.registry,"UPDATE materializations SET stat_json='null'")
        with self.assertRaisesRegex(ValueError,'Invalid input'): self.verify()

    def test_changed_journal(self):
        self.setup_archive()
        change(self.journal,'UPDATE jobs SET rows=rows+1')
        with self.assertRaisesRegex(ValueError,'journal metadata'): self.verify()

    def test_ambiguous(self):
        self.setup_archive()
        change(self.coverage,'INSERT INTO ambiguous_tables VALUES (?,?)',(self.task,self.asset))
        with self.assertRaisesRegex(ValueError,'identities'): self.verify()

    def test_alias(self):
        self.setup_archive()
        alias = self.work/'alias'
        alias.symlink_to(self.path)
        change(self.registry, 'UPDATE materializations SET input_path=?',(str(alias),))
        with self.assertRaisesRegex(ValueError,'registry'): self.verify()

    def test_hardlink(self):
        self.setup_archive()
        os.link(self.path,self.work/'other')
        self.identity = guard._stat(self.path)
        with self.assertRaisesRegex(ValueError,'identity'): self.verify()

    def test_changed_output(self):
        self.setup_archive()
        self.output.write_bytes(b'PAR1')
        with self.assertRaisesRegex(ValueError,'independent'): self.verify()

    def test_manifest_changed(self):
        self.setup_archive()
        self.manifest.write_bytes(self.manifest.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'receipt'): self.verify()

    def test_external(self):
        self.setup_archive()
        doc = json.loads(self.manifest.read_text())
        doc['data_files'][0]['external_path'] = str(self.path)
        self.manifest.write_text(json.dumps(doc))
        ready = self.manifest.with_name('READY.json')
        info = json.loads(ready.read_text())
        info['manifest_sha256'] = hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        ready.write_text(json.dumps(info))
        change(self.registry, "UPDATE active_table_builds SET entry_json=json_set(entry_json,'$.manifest_sha256',?)",
               (info['manifest_sha256'],))
        with self.assertRaisesRegex(ValueError,'external'): self.verify()


if __name__ == '__main__':
    unittest.main()
