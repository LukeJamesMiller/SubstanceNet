"""Exact FCC collector metadata selectors; all writes use synthetic temp roots."""
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import substancenet_master_data as data
from substancenet_master_batch import selected_table
from substancenet_master_dispatch import discover_configurations
import substancenet_master_fcc_terminal as fcc
from substancenet_master_reconcile import matches_schema


class ExactTerminalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / 'cache.json'
        self.path.write_bytes(b'{"partitions":[{"id":"p","terminal":{"rows":0,'
            b'"response":{"status":"ok","bytes":3e+01,"headers":{"id": "00\\u0031"},'
            b'"http_status":200,"content_encoding":null,"ended_utc":"end","started_utc":"start"},'
            b'"metadata_identity":{"columns":[{"position": 0}],"dataset_id":"0012","rowsUpdatedAt":42}'
            b'}}]}')
        self.asset = dict(row=50, asset_id='fixture-asset', format='json', role='metadata',
            logical_original=False, evidence_reference=fcc.PREFIX+'abcd-1234.json',
            sha256=hashlib.sha256(self.path.read_bytes()).hexdigest(), size_bytes=self.path.stat().st_size)
        self.table = dict(row=50, table_id='fixture-table', asset_id=self.asset['asset_id'],
                          schema_id='old-schema', format='json', name='0/terminal/response', schema_complete=False)
        self.binding = dict(source_row=50, state='terminal_metadata_bound', revision=fcc.REV,
            path=self.asset['evidence_reference'], sha256=self.asset['sha256'], size_bytes=self.asset['size_bytes'],
            partition_id='p', terminal_rows=0, metadata_role='response', json_pointer='/partitions/0/terminal/response',
            **{k: self.table[k] for k in ('table_id', 'asset_id', 'schema_id')})
        self.schema = dict(schema_id='old-schema', fields=[dict(name='header-key')])

    def describe(self, binding=None, table=None, asset=None):
        test = self

        class Store:
            def file(self, path, *, revision, sha256, size_bytes):
                test.assertEqual((path, revision, sha256, size_bytes), (test.asset['evidence_reference'], fcc.REV,
                    hashlib.sha256(test.path.read_bytes()).hexdigest(), test.path.stat().st_size))
                return test.path

            class cache:
                @staticmethod
                def verification(path):
                    return None

        return fcc.describe(table or self.table, asset or self.asset, self.schema, binding or self.binding, Store())

    def test_round_trip_two_native_metadata_objects(self):
        fixtures = [
            (self.table, self.binding, {'bytes':'3e+01','headers':r'{"id": "00\u0031"}', 'content_encoding':'null'}),
            (dict(self.table, table_id='fixture-meta', name='0/terminal/metadata_identity'),
             dict(self.binding, table_id='fixture-meta', metadata_role='metadata_identity',
                  json_pointer='/partitions/0/terminal/metadata_identity'),
             {'columns':'[{"position": 0}]', 'dataset_id':'"0012"', 'rowsUpdatedAt':'42'}),
        ]
        namespaces = set()
        for table, binding, expected in fixtures:
            desc = self.describe(binding=binding, table=table)
            self.assertFalse(desc['metadata']['release_eligible'])
            self.assertEqual(desc['metadata']['census_schema'], self.schema)
            self.assertTrue(matches_schema(desc, table['table_id'], 50, table['schema_id']))
            self.assertFalse(matches_schema(desc, table['table_id'], 43, table['schema_id']))
            manifest = data.build_table(desc, self.root / 'output')
            self.assertEqual(manifest['row_count'], 1)
            namespaces.add(manifest['record_identity']['namespace'])
            interface = data.MasterInterface(self.root / 'output')
            [row] = [row for batch in interface.scan(table['table_id']) for row in batch.to_pylist()]
            for field in manifest['descriptor']['fields']:
                name = field['native_name']
                if name in expected:
                    self.assertEqual(row[field['master_column']], expected[name])
                trace = interface.trace(row[data.RECORD_ID_COLUMN], name)
                self.assertEqual(trace['source_occurrence_id'], self.asset['asset_id'])
                selector = trace['native_selector']
                self.assertEqual(selector['native_table']['json_pointer'], binding['json_pointer'])
                self.assertEqual(selector['reader']['json_path'], ['partitions', 0, 'terminal', binding['metadata_role']])
                self.assertEqual(selector['native_field_path'], [name])
                self.assertEqual(selector['native_record_ordinal'], 1)
        self.assertEqual(len(namespaces), 2)

    def test_binding_mismatches_are_not_reinterpreted(self):
        for change in (dict(table_id='other'), dict(schema_id='other'), dict(revision='0'*40),
                       dict(sha256='0'*64), dict(size_bytes=1), dict(json_pointer='/partitions/1/terminal/response'),
                       dict(partition_id='another'), dict(terminal_rows=1), dict(metadata_role='metadata_identity')):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'binding mismatch'):
                self.describe(binding=dict(self.binding, **change))
        with self.assertRaisesRegex(ValueError, 'binding mismatch'):
            self.describe(table=dict(self.table, name='00/terminal/response'))
        with self.assertRaisesRegex(ValueError, 'binding mismatch'):
            self.describe(asset=dict(self.asset, role='original'))

    def test_dispatch_is_exact_even_for_similar_selectors(self):
        sibling = dict(self.table, table_id='sibling')
        (self.root / fcc.BINDINGS_FILE).write_text(json.dumps(self.binding) + '\n' +
            json.dumps(dict(self.binding, table_id='sibling', state='unresolved')) + '\n')
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute("CREATE TABLE records(catalog, identity, source_row, payload, asset_id GENERATED ALWAYS AS (json_extract(payload,'$.asset_id')) VIRTUAL)")
        for table in (self.table, sibling):
            db.execute('INSERT INTO records VALUES(?,?,?,?)', ('tables', table['table_id'], 50, json.dumps(table)))
        configs = discover_configurations(db, self.root, self.root, source_rows=(50,))
        selected = {table['table_id']: Counter(c['family'] for c in configs if selected_table(table, c))
                    for table in (self.table, sibling)}
        self.assertEqual(selected, {'fixture-table': {fcc.FAMILY: 1}, 'sibling': {}})
        targeted = discover_configurations(db, self.root, self.root, table_ids=('sibling',))
        self.assertNotIn(fcc.FAMILY, {c['family'] for c in targeted})
        with (self.root / fcc.BINDINGS_FILE).open('a') as stream:
            stream.write(json.dumps(self.binding) + '\n')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            fcc.load_bindings(self.root)

    def test_path_types_are_not_coerced_and_array_is_checked(self):
        desc = self.describe()
        for step in (False, -1, 1.0, None):
            with self.subTest(step=step), self.assertRaisesRegex(data.MasterDataError, 'json_path'):
                data.build_table(dict(desc, reader=dict(desc['reader'], json_path=['partitions', step])), self.root/'bad')
        for raw, selector in ((r'{"arr":[{"x":0}]}', ['arr','0']),
                              (r'{"arr":{"0":{"x":0}}}', ['arr',0]),
                              (r'[{"x":0}]', [1]), (r'[{"x":0}] true', [0])):
            with self.subTest(raw=raw, selector=selector), self.assertRaises(data.MasterDataError):
                list(data._json_object_records(io.StringIO(raw), ['x'], 100, path=selector))

    def test_compatibility_is_exact_and_keeps_old_scheduler_keys(self):
        for fmt, (current, previous) in data._JSON_INDEX_PATH_SIGNATURE_PAIRS.items():
            # Exercise this specific historical transition in isolation.
            with self.subTest(fmt=fmt), patch.object(data, '_reader_ast_signature', return_value=current):
                impl = data._reader_implementation(fmt)
                self.assertEqual(impl['reader_code_sha256'], current)
                prior = dict(impl, reader_code_sha256=previous)
                self.assertTrue(data.implementation_compatible(prior, reader_format=fmt))
                self.assertEqual(data.reader_compatibility_key(fmt), data._digest(prior))
                self.assertFalse(data.implementation_compatible(dict(prior, reader_code_sha256='0'*64), reader_format=fmt))
                with patch.object(data, '_reader_ast_signature', return_value='1'*64):
                    self.assertFalse(data.implementation_compatible(prior, reader_format=fmt))


if __name__ == '__main__':
    unittest.main()
