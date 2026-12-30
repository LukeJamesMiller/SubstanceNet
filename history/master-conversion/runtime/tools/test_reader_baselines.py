"""Exercise the two checked reader baselines without touching the installed repository."""
from pathlib import Path
import hashlib
import tempfile
import unittest
import apply_format_support as installer


class MergeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.root, self.base, self.target, self.live = (self.folder / k for k in ('root','base','target','live'))
        self.root.write_text('FIRST = 1\n\n# middle\n\nLAST = 1\n')
        self.base.write_text('FIRST = 2\n\n# middle\n\nLAST = 1\n')
        self.target.write_text('FIRST = 3\n\n# middle\n\nLAST = 1\n')

    def test_root_and_runtime(self):
        for baseline in (self.root, self.base):
            self.live.write_bytes(baseline.read_bytes())
            self.assertEqual(installer.merge(self.live,self.base,self.target,alternate=self.root),self.target.read_bytes())
            self.assertEqual(self.live.read_bytes(),baseline.read_bytes())

    def test_local_edit_and_alternate(self):
        self.live.write_bytes(self.root.read_bytes().replace(b'LAST = 1', b'LAST = 5'))
        out = installer.merge(self.live,self.base,self.target,alternate=self.root)
        self.assertEqual(out,self.target.read_bytes().replace(b'LAST = 1',b'LAST = 5'))

    def test_unrecognized_overlap(self):
        self.live.write_bytes(self.root.read_bytes().replace(b'FIRST = 1',b'FIRST = 8'))
        original = self.live.read_bytes()
        with self.assertRaisesRegex(ValueError,hashlib.sha256(original).hexdigest()):
            installer.merge(self.live,self.base,self.target,alternate=self.root)
        self.assertEqual(self.live.read_bytes(),original)
