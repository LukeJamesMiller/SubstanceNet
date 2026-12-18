"""Exercise the local resolver extension without requiring any private source."""
from pathlib import Path
import json
import sys
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

import apply_acs_references as app


EXAMPLE = b"""class OriginalReferences:
    work = 'retained'

    def resolved(self, ids, validated):
        return {key: 'local' for key in ids if validated(key)}
"""


class ResolverUpdate(TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1]/'SubstanceNet_ACS_References.zip'
        with ZipFile(path) as archive:
            self.public = archive.read(app.OUTCOMES)
            spec = json.loads(archive.read(app.MANIFEST))['files'][app.OUTCOMES]
            self.assertEqual(app.digest(self.public), spec['after'])
            self.assertEqual(spec['preserve_before'], app.PRIVATE_OUTCOMES)
            self.assertEqual(archive.read('__main__.py'), Path(app.__file__).read_bytes())
        self.original_hash = app.digest(EXAMPLE)

    def test_repeated_install_preserves_earlier_rules(self):
        source = app.extend_resolver(EXAMPLE, self.public, self.original_hash)
        self.assertEqual(source, app.extend_resolver(source, self.public, self.original_hash))
        namespace = {}
        exec(source, namespace)
        resolver = namespace['OriginalReferences']()
        self.assertEqual(resolver.resolved({'earlier'}, bool), {'earlier': 'local'})
        known = 'row-47-table-local'
        extra = 'row-47-table-additional'
        def outcomes(work, missing, validated):
            self.assertEqual(work, 'retained')
            self.assertEqual(missing, {extra})
            return {extra: 'additional', known: 'conflicting'}
        with patch.dict(sys.modules, substancenet_master_acs_references=SimpleNamespace(outcomes=outcomes)):
            self.assertEqual(resolver.resolved({known,extra}, lambda key: key == known),
                             {known:'local', extra:'additional'})

    def test_changed_source_rejected_before_and_after(self):
        merged = app.extend_resolver(EXAMPLE, self.public, self.original_hash)
        for changed in (EXAMPLE+b'# later change', merged+b'# later change',
                        merged.replace(b'missing = set(ids)', b'missing = set()')):
            with self.assertRaises(ValueError):
                app.extend_resolver(changed, self.public, self.original_hash)

    def test_incompatible_contract_rejected_even_with_matching_digest(self):
        for input_code in (EXAMPLE.replace(b'ids, validated', b'ids'),
                           EXAMPLE.replace(b'    def resolved', b'    @staticmethod\n    def resolved'),
                           EXAMPLE + EXAMPLE):
            with self.assertRaises(ValueError):
                app.extend_resolver(input_code, self.public, app.digest(input_code))
