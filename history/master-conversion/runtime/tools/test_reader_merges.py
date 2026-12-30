"""Offline tests for the four-file installer on synthetic sources."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import apply_format_support as installer


class ReviewedMerge(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.package = self.home / 'package'
        self.raw_path = self.package / 'runtime/tools/reader_merges.json'
        self.raw_path.parent.mkdir(parents=True)
        self.old = b'PRESERVED = 1\r\n# before\nTEXT = "unchanged"\n'
        self.new = self.old.replace(b'# before', b'# after')
        self.recipes = {k: dict(sha256=installer.digest(self.old),
                           edits=[dict(start=1,stop=2,insert=['# after\n'])])
                        for k in installer.CONVERTERS}
        self.raw_path.write_text(json.dumps(self.recipes))
        self.manifest = dict(files={k:{} for k in self.recipes},
                             reader_merges_sha256=installer.digest(self.raw_path.read_bytes()))
        self.source = json.dumps(self.manifest).encode()
        self.paths = {k: self.home / installer.destination(k) for k in self.recipes}
        for path in self.paths.values():
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(self.old)

    def review(self):
        # Fingerprint compatibility on real code is tested in test_data_signatures.
        with patch('data_signatures.pin_reader_transition', side_effect=lambda a,b:b):
            return installer.reviewed_converters(self.package, self.home, self.manifest, self.source)

    def test_whole_group_no_writes(self):
        self.assertEqual(self.review(), {k:(self.old,self.new) for k in self.recipes})
        self.assertTrue(all(path.read_bytes()==self.old for path in self.paths.values()))

    def test_unrecognized_member(self):
        next(iter(self.paths.values())).write_bytes(b'# local edit\n'+self.old)
        with self.assertRaisesRegex(ValueError,'unreviewed'):
            self.review()

    def test_invalid_edit_list(self):
        self.raw_path.write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'differs'):
            self.review()

    def test_bad_range_or_digest(self):
        key = installer.CONVERTERS[0]
        with self.assertRaisesRegex(ValueError,'differs'):
            installer.apply_reviewed_edits(key, b'X = True', self.recipes[key])
        self.recipes[key]['edits'][0]['stop'] = 50
        with self.assertRaisesRegex(ValueError,'range'):
            installer.apply_reviewed_edits(key, self.old, self.recipes[key])

    def test_repeat_recreates_result_from_original(self):
        changes = [installer.Change(k,p,self.old,self.new,0o600) for k,p in self.paths.items()]
        (self.package / installer.MANIFEST).write_bytes(self.source)
        installer.backup(self.home, self.package, changes)
        for item in changes:
            installer.commit(item)
        self.assertEqual(self.review(),{k:(self.new,self.new) for k in self.recipes})
        backup, = self.home.glob(installer.BACKUP_PREFIX+'*')
        (backup / installer.CONVERTERS[0]).write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError,'unreviewed'):
            self.review()


if __name__ == '__main__':
    unittest.main()
