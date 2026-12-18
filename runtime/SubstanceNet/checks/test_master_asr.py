"""Exact frozen ASR dispatch, reversible payloads, and companion trace."""
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import warnings
from zipfile import ZipFile

import substancenet_master_asr as asr
from substancenet_master_batch import selected_table
import substancenet_master_data as data
from substancenet_master_dispatch import discover_configurations
from substancenet_master_sources import build_source_document_map, MasterSourceInterface


class ASRTests(unittest.TestCase):
    member = '2017_ASRMONTHLY_NATIONAL_MASTER_FILE.txt'
    archive = 'asr-2017.zip'
    kind = 'offense_detail_extended'

    def setUp(self):
        stage = tempfile.TemporaryDirectory()
        self.addCleanup(stage.cleanup)
        self.work = Path(stage.name)
        (self.work/'inputs').mkdir()
        self.path = self.work/'inputs'/self.archive
        self.rows = [self.line(b'00', b'007'), self.line(b'01', b'000'),
                     self.line(b'01', b'018', extended=True), self.line(b'02', b'018'),
                     self.line(b'03', b'019', extended=True)]
        self.write_archive(self.rows)
        self.table = dict(row=46, table_id='row-46-table-fixture', format='zip', schema_complete=True,
                          archive_member=self.member, name=self.member+'#'+self.kind,
                          asset_id='fixture-asset', schema_id='fixture-schema')

    @staticmethod
    def line(month, offense, *, extended=False):
        prefix = b'300ABCDE12 3' + (b'99' if extended else b'9') + month + b'17' + offense
        width = 472 if extended else 471
        return prefix + b' 0000\xff  ' + b' ' * (width-len(prefix)-8) + b'\n'

    def write_archive(self, rows, *, duplicate=False):
        with ZipFile(self.path, 'w') as archive:
            archive.writestr(self.member, b''.join(rows))
            archive.writestr('decoy.txt', b'not ASR')
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore', UserWarning)
                    archive.writestr(self.member, b''.join(rows))

    def descriptor(self):
        artifact = dict(artifact_id=self.table['asset_id'], path=str(self.path),
                        sha256=hashlib.sha256(self.path.read_bytes()).hexdigest(),
                        size_bytes=self.path.stat().st_size, source_path=asr.SOURCE_PREFIX+self.archive)
        asset = dict(asset_id=artifact['artifact_id'], row=46, path=self.archive, role='original', acquired=True,
                     logical_original=True, sha256=artifact['sha256'], size_bytes=artifact['size_bytes'])
        return dict(source_row=46, source_occurrence_id=asset['asset_id'], table_id=self.table['table_id'],
                    schema_id=self.table['schema_id'], artifact=artifact,
                    native_table=dict(kind='archive_member', name=self.table['name']),
                    reader=dict(format=asr.FORMAT, zip_member=self.member, record_kind=self.kind, batch_rows=1),
                    fields=[dict(field_id='prefix-id', native_name='prefix', native_position=1, byte_start=1, byte_end=21),
                            dict(field_id='payload-id', native_name='payload', native_position=2, byte_start=22, byte_end=472)],
                    lineage=dict(level='direct_record_field'), metadata=dict(census_table=self.table,
                        release_eligible=False, source_provenance=dict(census_asset=asset, logical_original=True,
                            source_role='original', retained_source_reference=artifact['source_path'])))

    def test_only_exact_complete_native_members_dispatch(self):
        siblings = [dict(self.table, table_id='inputs', archive_member=None, name='inputs'),
                    dict(self.table, table_id='extension', name=self.member+'#agency_header_extended'),
                    dict(self.table, table_id='name', name='offense_detail_extended'),
                    dict(self.table, table_id='wrong-folder', archive_member='asr-2017/'+self.member,
                         name='asr-2017/'+self.table['name'])]
        with sqlite3.connect(':memory:') as db:
            db.execute("CREATE TABLE records(catalog, identity, source_row, payload, asset_id GENERATED ALWAYS AS (json_extract(payload,'$.asset_id')) VIRTUAL)")
            for table in [self.table, *siblings]:
                db.execute('INSERT INTO records VALUES (?,?,?,?)', ('tables', table['table_id'], 46, json.dumps(table)))
            conf, = discover_configurations(db, self.work, self.work, source_rows=(46,))
            self.assertEqual(conf['family'], asr.FAMILY)
            self.assertTrue(selected_table(self.table, conf))
            self.assertFalse(any(selected_table(t, conf) for t in siblings))
            self.assertEqual(discover_configurations(db, self.work, self.work, table_ids=('inputs',)), [])

    def test_reject_wrong_archive_wrong_span_bad_unselected_record_and_duplicate_member(self):
        desc = self.descriptor()
        with self.assertRaisesRegex(data.MasterDataError, 'exact FBI ASR'):
            data.build_table(dict(desc, artifact=dict(desc['artifact'], source_path=asr.SOURCE_PREFIX+'asr-2018.zip')), self.work/'bad')
        with self.assertRaisesRegex(data.MasterDataError, 'noncontiguous'):
            data.build_table(dict(desc, fields=[desc['fields'][0], dict(desc['fields'][1], byte_start=23)]), self.work/'bad')
        self.write_archive([self.rows[0], b'malformed unselected row\n', self.rows[2]])
        with self.assertRaisesRegex(data.MasterDataError, 'physical line 2'):
            data.build_table(self.descriptor(), self.work/'bad')
        self.write_archive(self.rows, duplicate=True)
        with self.assertRaisesRegex(data.MasterDataError, 'exactly one file'):
            data.build_table(self.descriptor(), self.work/'bad')

    def test_roundtrip_sparse_physical_lines_and_companion(self):
        desc = self.descriptor()
        root = asr.FAMILY+'-batch'
        output = data.build_table(desc, self.work/root)
        self.assertFalse(output['descriptor']['metadata']['release_eligible'])
        self.assertEqual(output['record_identity']['ordinal_runs'], [[3, 3], [5, 5]])
        self.assertEqual(output['record_identity']['first_native_ordinal'], 3)
        rows = [r for b in data.MasterInterface(self.work/root).scan(self.table['table_id']) for r in b.to_pylist()]
        columns = [f['master_column'] for f in output['descriptor']['fields']]
        self.assertEqual([r[data.RECORD_ORDINAL_COLUMN] for r in rows], [3, 5])
        for row, line in zip(rows, self.rows[2::2]):
            self.assertEqual(''.join(row[col] for col in columns).encode('latin-1'), line[:-1])
        asset = desc['metadata']['source_provenance']['census_asset']
        with sqlite3.connect(self.work/'inputs/catalog.sqlite3') as db:
            db.executescript('''CREATE TABLE records(catalog,ordinal,identity,source_row,asset_id,table_id,schema_id,payload);
                CREATE TABLE completed_catalogs(catalog TEXT PRIMARY KEY,fingerprint TEXT,records INTEGER);''')
            for name, identity, payload in [('assets', asset['asset_id'], asset), ('tables', self.table['table_id'], self.table)]:
                db.execute('INSERT INTO records VALUES (?,?,?,?,?,?,?,?)', (name, 1, identity, 46, asset['asset_id'],
                    self.table['table_id'] if name=='tables' else None, self.table['schema_id'], json.dumps(payload)))
                db.execute('INSERT INTO completed_catalogs VALUES (?,?,?)', (name, 'synthetic-'+name, 1))
        with sqlite3.connect(self.work/'parallel_batches.sqlite3') as db:
            db.execute('CREATE TABLE jobs(family,task_id,state,payload,rows,bytes,disposition,updated_utc)')
            receipt = dict(task_id=self.table['table_id'], state='validated', output_root=root,
                           manifest=output['manifest_path'], build_fingerprint=output['build_fingerprint'])
            db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?)', (asr.FAMILY, self.table['table_id'], 'validated',
                json.dumps(receipt), 2, 100, 'converted', '2026-12-15T00:00:00Z'))
        # The source map and lookup need retained receipts, not the restored ZIP cache.
        self.path.unlink()
        source_map = build_source_document_map(self.work)
        interface = MasterSourceInterface(self.work/source_map['manifest'])
        hit = interface.trace(rows[1][data.RECORD_ID_COLUMN], 'payload-id')
        self.assertEqual(hit['source_document']['census_asset_id'], self.table['asset_id'])
        selector = hit['native_selector']
        self.assertEqual(selector['reader']['zip_member'], self.member)
        self.assertEqual(selector['native_record_ordinal'], 5)
        self.assertEqual(selector['native_field_byte_span'], {'one_based_inclusive_start': 22, 'one_based_inclusive_end': 472})
        with self.assertRaisesRegex(data.MasterDataError, 'outside the committed'):
            interface.trace(rows[1][data.RECORD_ID_COLUMN].rsplit(':', 1)[0]+':4', 'payload-id')


if __name__ == '__main__':
    unittest.main()
