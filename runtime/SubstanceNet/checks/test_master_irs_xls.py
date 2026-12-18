"""Focused checks for the scoped IRS BIFF8 adapter (no retained data needed)."""
import copy
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

from substancenet_master_batch import selected_table
from substancenet_master_data import (
    MasterDataError, _IRS_XLS_SIGNATURE_PAIRS, _pre_irs_xls_signature, _reader_implementation,
    implementation_compatible, reader_compatibility_key, _digest,
)
import substancenet_master_irs_xls as xls


def record(op, payload=b''):
    return struct.pack('<HH', op, len(payload)) + payload


def book_for(stream):
    return SimpleNamespace(mem=stream, base=0, stream_len=len(stream), _sh_abs_posn=[0])


class IRSLegacyWorksheetTests(unittest.TestCase):
    def test_selection_and_frozen_binding(self):
        configuration = dict(family=xls.FAMILY, source_row=57)
        workbook = dict(table_id='test-xls', row=57, format='zip', archive_member='1617tx.xls',
                        name='1617tx.xls#State Outflow', schema_complete=True)
        self.assertTrue(selected_table(workbook, configuration))
        for change in (dict(row=56), dict(archive_member='1617tx.xlsx'),
                       dict(name='State Outflow'), dict(schema_complete=False)):
            self.assertFalse(selected_table(dict(workbook, **change), configuration))
        name = '1617migrationdata.zip'
        desc = dict(source_row=57, artifact=dict(source_path=xls.SOURCE_ROOT + name,
                    sha256=xls.ARCHIVES[name]), reader=dict(zip_member='1617tx.xls',
                    sheet='State Outflow', expected_rows=12, member_size_bytes=3456))
        xls.validate_descriptor(desc)
        self.assertEqual(desc['reader']['first_row'], 1)
        for section, change in (('artifact', dict(sha256='0'*64)),
                                ('artifact', dict(source_path='other/' + name)),
                                ('reader', dict(first_row=2)),
                                ('reader', dict(expected_rows=True))):
            bad = copy.deepcopy(desc)
            bad[section].update(change)
            with self.assertRaises(MasterDataError):
                xls.validate_descriptor(bad)

    def test_formula_retains_cache_and_tokens_and_ignores_nested_stream(self):
        formula = struct.pack('<HHHdHIHB', 2, 60, 67, 3.25, 0, 0, 1, 0x05)
        bof, eof = record(0x0809), record(0x000A)
        raw = bof + bof + record(0x0006, b'not a sheet formula') + eof + record(0x0006, formula) + eof
        self.assertEqual(xls.formula_records(book_for(raw), 0), {(2, 60): formula})
        for bad in (record(0x0006, formula[:-1]), record(0x0006, formula[:-1] + b'\x01'),
                    record(0x04BC), record(0x0006, formula) * 2):
            with self.assertRaises(MasterDataError):
                xls.formula_records(book_for(bof + bad + eof), 0)

    def test_member_identity_is_case_sensitive_and_length_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'member.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('works.xls', b'data')
            for member, size, reason in (('Works.xls', 4, 'missing or ambiguous'),
                                         ('works.xls', 3, 'differs from frozen census')):
                with self.assertRaisesRegex(MasterDataError, reason):
                    with xls.worksheet(path, dict(zip_member=member, member_size_bytes=size), 1):
                        self.fail('invalid selector opened a workbook')

    def test_unchanged_receipt_aliases_are_exact(self):
        for fmt, (added, previous) in _IRS_XLS_SIGNATURE_PAIRS.items():
            # The original key already incorporated earlier compatible changes.
            with patch('substancenet_master_data._reader_ast_signature', return_value=previous):
                prior_key = reader_compatibility_key(fmt)
            with patch('substancenet_master_data._reader_ast_signature', return_value=added):
                implementation = _reader_implementation(fmt)
                self.assertEqual(implementation['reader_code_sha256'], added, fmt)
                prior = dict(implementation, reader_code_sha256=previous)
                self.assertTrue(implementation_compatible(prior, reader_format=fmt), fmt)
                self.assertEqual(reader_compatibility_key(fmt), prior_key, fmt)
                self.assertFalse(implementation_compatible(dict(prior, reader_code_sha256='0'*64),
                                                           reader_format=fmt), fmt)
            self.assertEqual(_pre_irs_xls_signature(fmt, added), previous)
            self.assertEqual(_pre_irs_xls_signature(fmt, 'unrelated'), 'unrelated')
