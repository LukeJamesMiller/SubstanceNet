"""Exercise FCC selectors and sidecar binding without TARs or a Git checkout."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import substancenet_master_fcc_bindings as fcc


def table_for(b, identity=False):
    return dict(asset_id=b.asset_id, row=50, format='tar', schema_complete=True, evidence=[b.sidecar],
                coverage=dict(source_observation_date=b.date),
                table_id=b.identity_id if identity else b.pages_id,
                schema_id=b.identity_schema if identity else b.pages_schema,
                row_count=None if identity else b.rows, name='metadata_identity' if identity else b.name,
                archive_member='metadata_identity' if identity else None)


class Bindings(TestCase):
    def test_frozen_selection(self):
        selected = set()
        for b in fcc.BINDINGS.values():
            for identity, route in ((True, 'fcc_identity'), (False, 'fcc_pages')):
                t = table_for(b, identity)
                self.assertEqual(fcc.route_for(t), route)
                selected.add(t['table_id'])
                for key in ('table_id', 'schema_id', 'format', 'archive_member', 'row_count',
                            'asset_id', 'name', 'row', 'evidence', 'coverage'):
                    self.assertIsNone(fcc.route_for(dict(t, **{key: 'other'})))
        self.assertEqual(len(selected), 24)
        self.assertEqual(sum(x.rows for x in fcc.BINDINGS.values()), 583627489)
        self.assertEqual(sum(x.page_count for x in fcc.BINDINGS.values()), 12677)
        self.assertEqual(sum(x.archive_size for x in fcc.BINDINGS.values()), 16603648000)

    def setUp(self):
        b = next(x for x in fcc.BINDINGS.values() if x.start_cursor)
        self.b = b._replace(page_count=3, rows=6)
        self.asset = dict(row=50, format='tar', role='original', asset_id=b.asset_id, path=b.name,
                          size_bytes=b.archive_size, sha256=b.archive_sha256, evidence=[b.sidecar],
                          recorded_table_ids=[b.pages_id, b.identity_id])
        identity = dict(dataset_id=b.dataset, rowsUpdatedAt=100,
                        columns=[dict(fieldName='logrecno', dataTypeName='number', id=1)])
        pages = [dict(file='pages/page-000003.json.gz', rows=2, start_cursor=b.start_cursor,
                      first_cursor='row-aaaa.aaaa.aaaa', end_cursor='row-aaaa.aaaa.aaab'),
                 dict(file='pages/page-000004.json.gz', rows=2, start_cursor='row-aaaa.aaaa.aaab',
                      first_cursor='row-aaaa.aaaa.aaac', end_cursor='row-aaaa.aaaa.aaad'),
                 dict(file='partitions/p0001/pages/page-000001.json.gz', rows=2, start_cursor=None,
                      first_cursor='row-bbbb.aaaa.aaaa', end_cursor='row-bbbb.aaaa.aaab')]
        for page in pages:
            page.update(metadata_identity=deepcopy(identity), bytes=45, sha256='0'*64, decoded_sha256='1'*64,
                        storage_encoding='gzip', response=dict(http_status=200, bytes=45))
        self.doc = dict(metadata_identity=identity, fields=['logrecno'], pages=pages, dataset_id=b.dataset,
                        source_observation_date=b.date, file_name=b.name, file_bytes=b.archive_size,
                        source_row=50, sha256=b.archive_sha256, release_asset_id=b.release_id,
                        source_address=f'https://opendata.fcc.gov/resource/{b.dataset}.json',
                        version='2026-12-fcc-api-pages-1', snapshot='first-2025-12')
        self.schema = dict(row=50, schema_id=b.pages_schema, fields=[dict(position=0, name='logrecno')])

    def test_sidecar_lookup_for_both_selectors(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/'receipt.json'
            raw = json.dumps(self.doc).encode()
            path.write_bytes(raw)
            b = self.b._replace(sidecar_sha256=hashlib.sha256(raw).hexdigest(), sidecar_size=len(raw))
            store = Mock()
            store.file.return_value = path
            with patch.dict(fcc.BINDINGS, {b.asset_id:b}):
                for identity in (False, True):
                    schema = deepcopy(self.schema)
                    if identity:
                        schema['schema_id'] = b.identity_schema
                        schema['fields'][0]['data_type'] = 'number'
                    self.assertEqual(fcc.bind(store, table_for(b, identity), self.asset, schema),
                                     (path, self.doc))
                    store.file.assert_called_with(b.sidecar, revision=fcc.REV, sha256=b.sidecar_sha256,
                                                  size_bytes=b.sidecar_size)
                path.write_bytes(raw+b' ')
                with self.assertRaises(ValueError):
                    fcc.bind(store, table_for(b), self.asset, self.schema)

    def test_wrong_scope_stops_before_reading(self):
        store = Mock()
        for asset, schema in ((dict(self.asset, sha256='other'), self.schema),
                              (self.asset, dict(self.schema, schema_id=self.b.identity_schema))):
            with self.assertRaises(ValueError):
                fcc.bind(store, table_for(self.b), asset, schema)
        store.file.assert_not_called()

    def test_inconsistent_receipt(self):
        for change in (dict(start_cursor=None), dict(first_cursor=''), dict(rows=1),
                       dict(file='../bad'), dict(file=self.doc['pages'][0]['file']),
                       dict(metadata_identity={}), dict(decoded_sha256='invalid')):
            with self.subTest(change=change):
                bad = deepcopy(self.doc)
                bad['pages'][1].update(change)
                with self.assertRaises(ValueError):
                    fcc._check_document(bad, self.b, self.schema, 'fcc_pages')
        self.schema['fields'][0]['name'] = 'other'
        with self.assertRaises(ValueError):
            fcc._check_document(self.doc, self.b, self.schema, 'fcc_pages')
