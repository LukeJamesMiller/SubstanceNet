import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

import substancenet_master_batch as batch
import substancenet_master_data as master


class CMSPOSNativeCSVChecks(unittest.TestCase):
    def test_reversible_binary_and_strict_utf8(self):
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / 'source.csv'
            source.write_bytes(b'\xef\xbb\xbfcode,note\r\n001,"\xff,\xc3\xa9"\r\n')
            desc = master.example_descriptor()
            desc['artifact']['path'] = str(source)
            desc['reader'] = dict(format='csv', encoding='utf-8-sig', delimiter=',',
                                  header_records=1, expected_data_rows=1)
            desc['fields'] = [dict(field_id=name, native_name=name, native_position=pos)
                              for pos, name in enumerate(('code', 'note'), 1)]
            with self.assertRaises((UnicodeDecodeError, master.MasterDataError)):
                master.build_table(desc, tmp / 'strict')
            self.assertFalse((tmp / 'strict' / 'MANIFEST.json').exists())
            desc['reader']['preserve_csv_token_bytes'] = True
            broken = copy.deepcopy(desc)
            broken['reader']['expected_data_rows'] = 2
            with self.assertRaisesRegex(master.MasterDataError, 'frozen profile'):
                master.build_table(broken, tmp / 'bad-count')
            self.assertFalse((tmp / 'bad-count' / 'MANIFEST.json').exists())
            result = master.build_table(desc, tmp / 'binary')
            interface = master.MasterInterface(tmp / 'binary')
            record = next(interface.scan(result['master_table_id'])).to_pylist()[0]
            self.assertEqual(record['code'], b'001')
            self.assertEqual(record['note'], b'\xff,\xc3\xa9')
            trace = interface.trace(record[master.RECORD_ID_COLUMN], 'note')
            self.assertEqual(trace['field']['representation'], 'native_csv_token_bytes')
            self.assertEqual(trace['native_selector']['native_record_ordinal'], 2)

    def test_mismatched_sidecar_fails_closed(self):
        for task_id, suffix in batch._ROW29_POS_SIDECARS.items():
            name = suffix.removeprefix('native-originals/').removesuffix('.sidecar.json')
            digest = '1' * 64
            size = 1024
            store = Mock()
            store.json.return_value = dict(source_row=29, file_name=name, sha256='0' * 64,
                                           file_bytes=size)
            with self.assertRaisesRegex(batch.HeldTable, 'does not identify'):
                batch.row29_native_csv_profile(store, batch._ROW29_POS_ROOT + name,
                                               dict(path=name), dict(table_id=task_id, name='csv_profile'),
                                               {}, digest, size)
            store.json.assert_called_once_with(batch._ROW29_POS_ROOT + suffix)


if __name__ == '__main__':
    unittest.main()
