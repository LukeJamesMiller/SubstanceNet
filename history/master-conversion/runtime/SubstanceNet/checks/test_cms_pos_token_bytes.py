"""Lossless CSV token storage for a POS-style mixed-byte original."""
import tempfile
import unittest
from pathlib import Path

import substancenet_master_data as master


class PosTokenBytesTest(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'original.csv'
            source.write_bytes(b'code,note\r\n001,"caf\xc3\xa9,\x96\r\nline"\r\n002,\r\n')
            desc = master.example_descriptor()
            desc['artifact']['path'] = str(source)
            desc['fields'] = [dict(field_id=name, native_name=name, native_position=i)
                              for i, name in enumerate(('code', 'note'), 1)]
            with self.assertRaises(UnicodeDecodeError):
                master.build_table(desc, root / 'strict')
            desc['reader']['preserve_csv_token_bytes'] = True
            result = master.build_table(desc, root / 'native')
            self.assertEqual(result['row_count'], 2)
            interface = master.MasterInterface(root / 'native')
            rows = next(interface.scan(desc['table_id'])).to_pylist()
            self.assertEqual([(r['code'], r['note']) for r in rows],
                             [(b'001', b'caf\xc3\xa9,\x96\r\nline'), (b'002', b'')])
            locator = interface.trace(rows[0][master.RECORD_ID_COLUMN], 'note')['native_selector']
            self.assertEqual(locator['native_record_ordinal'], 2)
            self.assertEqual(locator['native_field_position'], 2)
