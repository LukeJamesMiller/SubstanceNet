"""Regression tests for the ACS reference projection. No snapshot payloads required."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import substancenet_master_acs_references as acs


class TestReferences(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name).resolve()
        self.inputs = self.work/'inputs'
        self.inputs.mkdir()
        (self.inputs/'input_inventory.json').write_text(json.dumps(dict(evidence_revision=acs.REVISION)))
        self.asset, (name, digest) = next(iter(acs.TEMPLATES.items()))
        self.template = dict(row=47, asset_id=self.asset, path=name, sha256=digest,
                             acquired=True, role='original', format='zip',
                             census_documentary_disposition=dict(
                                 reason='Layouts, not observation tables', evidence=['review']))
        self.sql('CREATE TABLE records(catalog,identity,source_row,asset_id,payload)')
        self.sql("INSERT INTO records VALUES ('assets',?,47,?,?)",
                 (self.asset, self.asset, json.dumps(self.template)))

    def sql(self, statement, values=()):
        with closing(sqlite3.connect(self.inputs/'catalog.sqlite3')) as db, db:
            db.execute(statement, values)

    def test_template_must_have_no_tables(self):
        self.assertIn(self.asset, acs.references(self.work)['templates'])
        self.sql("INSERT INTO records VALUES ('tables','extra',47,?,'{}')", (self.asset,))
        self.assertFalse(acs.references(self.work)['templates'])

    def test_unverified_template_stays_open(self):
        for changes in (dict(sha256='changed'), dict(census_documentary_disposition={}),
                        dict(format='csv'), dict(acquired=False), dict(row=46)):
            with self.subTest(changes=changes):
                self.sql("UPDATE records SET payload=?", (json.dumps({**self.template, **changes}),))
                self.assertFalse(acs.references(self.work)['templates'])

    def test_changed_ordinal_or_output_invalidates_link(self):
        native = dict(member_range=[1, 3634], manifest_sha256='initial')
        with patch.object(acs, '_native', return_value=native):
            acs.bind_subset(self.work, lambda work: list(range(13, 42)))
            self.assertIsNotNone(acs._receipt(self.work))
            native['manifest_sha256'] = 'changed'
            self.assertIsNone(acs._receipt(self.work))
            native['manifest_sha256'] = 'initial'
            path = self.work/acs.SUBSET
            receipt = json.loads(path.read_bytes())
            receipt['native_ordinals_in_derived_order'].reverse()
            path.write_text(json.dumps(receipt))
            self.assertIsNone(acs._receipt(self.work))

    def test_incomplete_or_invalid_locator_creates_no_link(self):
        with patch.object(acs, '_native', return_value=dict(member_range=[1, 3634])):
            for ordinals in (list(range(28)), [1]*29, list(range(29))):
                with self.assertRaises(ValueError):
                    acs.bind_subset(self.work, lambda work: ordinals)
                self.assertFalse((self.work/acs.SUBSET).exists())


if __name__ == '__main__':
    unittest.main()
