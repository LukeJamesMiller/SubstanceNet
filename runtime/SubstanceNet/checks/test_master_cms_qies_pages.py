"""Scope regressions for the exact frozen CMS POS publisher page dispatcher."""
import json
from pathlib import Path
import sqlite3
import unittest

import substancenet_master_batch as batch
import substancenet_master_cms_qies_pages as qies
import substancenet_master_dispatch as dispatch


class QiesPagesTests(unittest.TestCase):
    def setUp(self):
        task = 'row-29-table-17b73cbd1f85c470584b1d7a'
        member = 'pages/page-00001.json.gz'
        self.page = dict(row=29, table_id=task, asset_id=qies.ASSET_ID, schema_id=qies.SCHEMA_ID,
                         format='zip', schema_complete=True, row_count=2000,
                         name=member, archive_member=member)
        self.reference = dict(row=29, table_id='row-29-table-b718cc0c736c7d73da7a2fad',
                              asset_id='documentary-asset', schema_id='documentary-schema',
                              format='json', schema_complete=True, name='object metadata')

    def test_exact_identity_member_and_length_are_required(self):
        self.assertEqual(qies.reader(self.page), dict(format='json_array', encoding='utf-8',
                         zip_member='pages/page-00001.json.gz', input_compression='gzip',
                         max_document_characters=23285623))
        for key, value in dict(row=30, table_id=self.reference['table_id'],
                               asset_id=self.reference['asset_id'], schema_id='wrong-schema',
                               name='different', archive_member='pages/page-00002.json.gz',
                               row_count=1999, format='json', schema_complete=False).items():
            with self.subTest(key=key):
                changed = dict(self.page, **{key: value})
                self.assertFalse(qies.selects(changed))
                with self.assertRaises(ValueError):
                    qies.reader(changed)
        self.assertFalse(qies.selects(self.reference))

    def test_discovery_selects_exact_pages_without_claiming_request_references(self):
        with sqlite3.connect(':memory:') as catalog:
            catalog.execute('CREATE TABLE records(catalog,source_row,identity,asset_id,payload)')
            for record in (self.page, self.reference):
                catalog.execute("INSERT INTO records VALUES ('tables', ?, ?, ?, ?)",
                                (record['row'], record['table_id'], record['asset_id'], json.dumps(record)))

            def discover(**kwargs):
                return {c['family']: c for c in dispatch.discover_configurations(
                    catalog, Path('/unused-repo'), Path('/unused-work'), **kwargs)}

            families = discover(source_rows=[29])
            self.assertEqual(set(families), {qies.FAMILY, 'row-29-json'})
            self.assertTrue(batch.selected_table(self.page, families[qies.FAMILY]))
            self.assertFalse(batch.selected_table(self.reference, families[qies.FAMILY]))
            self.assertFalse(batch.selected_table(self.page, families['row-29-json']))
            self.assertEqual(set(discover(table_ids=[self.page['table_id']])), {qies.FAMILY})
            self.assertEqual(set(discover(table_ids=[self.reference['table_id']])), {'row-29-json'})
            self.assertEqual(discover(source_rows=[28]), {})
