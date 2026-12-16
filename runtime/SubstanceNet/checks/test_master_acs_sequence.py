"""Synthetic private fixtures for exact legacy ACS member dispatch and trace."""
import hashlib
from io import BytesIO
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

import substancenet_master_acs_sequence as acs
from substancenet_master_data import build_table, MasterDataError, MasterInterface


class ACSSequenceTests(unittest.TestCase):
    def test_native_values_and_nested_trace(self):
        for year, fmt, kind in [(2017, 'tar', 'm'), (2018, 'zip', 'e')]:
            with self.subTest(year=year), TemporaryDirectory() as tmp:
                self.check_archive(Path(tmp), year, fmt, kind)

    def check_archive(self, root, year, fmt, kind):
        import pyarrow.parquet as pq

        member_pairs = [[f'{name}_All_Geographies_Not_Tracts_Block_Groups.zip',
                         f'{kind}{year}5{state}0025000.txt']
                        for name, state in [('Alabama', 'al'), ('Wyoming', 'wy')]]
        filename = f'All_Geographies_Not_Tracts_Block_Groups.{fmt}'
        archive = root / filename
        entries = []
        expected = []
        for i, ((outer, inner), state) in enumerate(zip(member_pairs, ('al', 'WY'))):
            values = [f'ACSSF,{year}{kind}5,{state},000,0025,0000001,-999999999,,\r\n']
            expected.append('-999999999')
            if i == 0:
                values += [f'ACSSF,{year}{kind}5,{state},000,0025,0000054,"+000.10",\r\n']
                expected.append('+000.10')
            buffer = BytesIO()
            with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as nested:
                nested.writestr(inner, ''.join(values))
                nested.writestr(inner.replace('0025', '0026'), 'must not be read')
            entries.append((outer, buffer.getvalue()))
        if fmt == 'zip':
            with zipfile.ZipFile(archive, 'w') as container:
                for i, (name, data) in enumerate(reversed(entries)):
                    container.writestr(name, data, compress_type=(zipfile.ZIP_DEFLATED if i else zipfile.ZIP_STORED))
        else:
            with tarfile.open(archive, 'w:') as container:
                for name, data in reversed(entries):
                    entry = tarfile.TarInfo(name)
                    entry.size = len(data)
                    container.addfile(entry, BytesIO(data))
        names = ['FILEID', 'FILETYPE', 'STUSAB', 'CHARITER', 'SEQUENCE', 'LOGRECNO', 'VALUE', 'EMPTY']
        fields = [dict(field_id=f'field-{i}', native_name=name, native_position=i)
                  for i, name in enumerate(names, 1)]
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        source = acs.ROOT + f'native-originals/{year}/{filename}'
        table_id, asset_id = 'fixture-table', 'fixture-asset'
        label = f'retained-reader/sequence-0025/{kind}'
        table = dict(table_id=table_id, asset_id=asset_id, row=47, format=fmt, schema_complete=True,
                     schema_binding='Release-specific native reader dictionary', evidence=[acs.dictionary(year)], name=label)
        selector = dict(container_format=fmt, members=member_pairs)
        descriptor = dict(source_row=47, source_occurrence_id=asset_id, table_id=table_id, fields=fields,
            artifact=dict(artifact_id=asset_id, path=str(archive), sha256=digest, source_path=source),
            reader=dict(format=acs.FORMAT, encoding='ascii', delimiter=',', header_records=0, batch_rows=1,
                        acs_sequence=selector), native_table=dict(kind='archive_member', name=label),
            metadata=dict(census_table=table), lineage=dict(level='direct_record_field'))
        target = root / 'master'
        with patch.dict(acs.ARCHIVES, {asset_id: (year, fmt, digest, archive.stat().st_size)}):
            self.assertFalse(acs.selects(dict(table, name='retained-reader/sequence-0025/g')))
            self.assertFalse(acs.selects(dict(table, evidence=[acs.dictionary(year + 1)])))
            wrong = dict(selector, members=[[member_pairs[0][0], member_pairs[0][1].replace('0025', '0026')]])
            with self.assertRaisesRegex(MasterDataError, 'exact edition, sequence and e/m selector'):
                build_table(dict(descriptor, reader=dict(descriptor['reader'], acs_sequence=wrong)), target)
            build_table(descriptor, target)
        [output] = target.rglob('data.parquet')
        decoded = pq.read_table(output).to_pydict()
        self.assertEqual(decoded['VALUE'], expected)
        self.assertEqual(decoded['STUSAB'], ['al', 'al', 'WY'])
        self.assertEqual(decoded['EMPTY'], ['', '', ''])
        self.assertEqual(decoded['LOGRECNO'], ['0000001', '0000054', '0000001'])
        import json
        meta = json.loads(output.with_name('TABLE.json').read_text())
        identity = meta['record_identity']
        self.assertEqual(identity['nested_member_runs'], [[1, 2, *member_pairs[0]], [3, 3, *member_pairs[1]]])
        trace = MasterInterface(target).trace(f"snmr-v1:{identity['namespace']}:3", 'VALUE')['native_selector']
        self.assertEqual((trace['outer_archive_member'], trace['inner_archive_member'],
                          trace['one_based_member_record_ordinal'], trace['native_field_position']),
                         (*member_pairs[1], 1, 7))

    def test_refuses_missing_member_or_nonempty_padding(self):
        outer = 'Alabama_All_Geographies_Not_Tracts_Block_Groups.zip'
        member = 'e20185al0025000.txt'
        selector = dict(container_format='zip', members=[[outer, member]])
        with TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'outer.zip'
            with zipfile.ZipFile(archive, 'w'):
                pass
            with self.assertRaisesRegex(ValueError, 'Missing ACS jurisdiction'):
                list(acs.records(archive, selector, 6, [], {}))
            nested = BytesIO()
            with zipfile.ZipFile(nested, 'w') as container:
                container.writestr(member, 'ACSSF,2018e5,AL,000,0025,0000001,EXTRA\n')
            with zipfile.ZipFile(archive, 'w') as container:
                container.writestr(outer, nested.getvalue())
            with self.assertRaisesRegex(ValueError, 'does not match its native schema'):
                list(acs.records(archive, selector, 6, [], {}))
