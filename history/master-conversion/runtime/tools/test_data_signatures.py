"""Check the installer against the conversion signatures published with the ZIP."""
import ast
from pathlib import Path
import unittest
import zipfile

from data_signatures import pin_reader_transition


def signature_table(source):
    return next(node for node in ast.parse(source).body if isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == '_FORMAT_SIGNATURE_PAIRS')


class ReaderTransition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = Path(__file__).resolve().parent.parent
        archive = parent / 'SubstanceNet_Agent_Install.zip'
        if not archive.exists():
            archive = parent / 'release' / archive.name
        key = 'runtime/SubstanceNet/substancenet_master_data.py'
        with zipfile.ZipFile(archive) as z:
            cls.before = z.read('base/' + key)
            reference = z.read(key)
        table = signature_table(reference)
        cls.expected = ast.literal_eval(table.value)
        lines = reference.splitlines(keepends=True)
        lines[table.lineno - 1:table.end_lineno] = [b'_FORMAT_SIGNATURE_PAIRS = {}\n']
        cls.after = b''.join(lines)

    def test_reference_hashes(self):
        result = pin_reader_transition(self.before, self.after)
        self.assertEqual(ast.literal_eval(signature_table(result).value), self.expected)
        self.assertNotIn('native_extra', self.expected)
        with self.assertRaisesRegex(ValueError, 'single new'):
            pin_reader_transition(self.before, result)

    def test_local_locator_changes_both_sides_without_execution(self):
        def local(source):
            self.assertIn(b'one_based_root_json_object', source)
            return source.replace(b'one_based_root_json_object', b'fixture_locator') + b'\nraise RuntimeError()\n'
        result = pin_reader_transition(local(self.before), local(self.after))
        pairs = ast.literal_eval(signature_table(result).value)
        self.assertEqual(pairs.keys(), self.expected.keys())
        for reader, (new, old) in pairs.items():
            self.assertNotEqual(new, self.expected[reader][0])
            self.assertNotEqual(old, self.expected[reader][1])

    def test_unexpected_reader_change(self):
        changed = self.after.replace(b'def _convert_text_table(', b'def _unrelated(', 1)
        self.assertNotEqual(changed, self.after)
        with self.assertRaisesRegex(ValueError, 'Unexpected edit'):
            pin_reader_transition(self.before, changed + b'\ndef _convert_text_table(): return None\n')

    def test_unknown_schema(self):
        with self.assertRaisesRegex(ValueError, 'Unknown reader fingerprint schema'):
            pin_reader_transition(self.before, self.after.replace(
                b'substancenet-reader-ast-v1', b'substancenet-reader-ast-v2'))


if __name__ == '__main__':
    unittest.main()
