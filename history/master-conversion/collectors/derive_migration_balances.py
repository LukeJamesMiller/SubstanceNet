"""Reshape Census county migration balance sheets. Compare every reconstructed record in source order."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import time
from xml.etree import ElementTree
from zipfile import ZipFile

from acs_migration import MANIFEST, ROW, SNAPSHOTS, YEARS, digest, save_json, screen
from check_gazetteer_codes import county_codes
from check_migration_balance_sheets import HEADINGS, MEASURES
from derive_gazetteer import LONG_HEADER

COLUMNS = 'ABCDEFGHIJKLMNOP'
DESCRIPTORS = COLUMNS[:8]
OUTPUT_HEADER = (*LONG_HEADER, 'sheet', 'worksheet_row', *DESCRIPTORS)
NAMES = ('flow_b_to_a','counterflow_a_to_b','net_b_to_a','gross_a_and_b')
VARIABLES = tuple(name+suffix for name in NAMES for suffix in ('','_moe'))
RELATIONSHIP = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
NOTE = 'Blank cells represent estimates that are not available.'


def source_rows(stream, strings):
    """Decode shared strings and numeric cell text without formatting or converting numbers."""
    for _, element in ElementTree.iterparse(stream):
        if not element.tag.endswith('}row'):
            continue
        fields = [''] * len(COLUMNS)
        for cell in element:
            assert cell.find('{*}f') is None and cell.find('{*}is') is None
            value = cell.findtext('{*}v')
            if value is not None:
                assert cell.get('t') in (None, 's', 'n')
                column = COLUMNS.index(cell.attrib['r'].rstrip('0123456789'))
                fields[column] = strings[int(value)] if cell.get('t') == 's' else value
        yield element.attrib['r'], fields
        element.clear()


def add_record(checksum, sheet, position, cells):
    """Hash one unambiguous serialized row for the streaming reconstruction check."""
    checksum.update(json.dumps([sheet,position,*cells], ensure_ascii=False).encode()+b'\n')


def verify(output, expected):
    """Pivot the eight variables back to source order and check every descriptor and measure."""
    checksum = hashlib.sha256()
    with gzip.open(output,'rt',newline='') as stream:
        reader = csv.reader(stream)
        assert next(reader) == list(OUTPUT_HEADER)
        for first in reader:
            rebuilt = first[12:].copy()
            assert len(rebuilt) == 8
            for index, variable in enumerate(VARIABLES):
                record = next(reader) if index else first
                assert record[:5] == first[:5] and record[9:] == first[9:]
                assert record[5] == variable and record[6] == record[7]
                assert record[8] == ('missing_in_source' if not record[6] else 'margin_reported' if index % 2 else 'observed')
                rebuilt.append(record[6])
            add_record(checksum, first[10], first[11], rebuilt)
    assert checksum.hexdigest() == expected


def derive(label, year):
    """Create one locally verified migration balance long table, dictionary, layout and issue list."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    path = directory/f'county-to-county-{year-4}-{year}-ins-outs-nets-gross.xlsx'
    sidecar = json.loads(path.with_suffix('.xlsx.sidecar.json').read_text())
    checksum = digest(path.read_bytes())
    assert checksum == sidecar['sha256'] == manifest['files'][path.name]
    prefix = f'balance-{year-4}-{year}'
    record_hash = hashlib.sha256()
    counts, noncounty_origins, exceptions = Counter(), Counter(), set()
    roster_path = directory.parent/'row_01'/f'all-geocodes-v{year}.xlsx'
    roster = county_codes(roster_path) if roster_path.exists() else None
    layouts = {}
    started = time.monotonic()
    with TemporaryDirectory(dir=directory) as staging_name, ZipFile(path) as archive:
        staging = Path(staging_name)
        output = staging/(prefix+'.csv.gz')
        strings = [''.join(node.text or '' for node in item.findall('.//{*}t')) for item in ElementTree.fromstring(archive.read('xl/sharedStrings.xml'))]
        assert NOTE in strings
        relations = {entry.get('Id'):entry.get('Target') for entry in ElementTree.fromstring(archive.read('xl/_rels/workbook.xml.rels'))}
        sheets = ElementTree.fromstring(archive.read('xl/workbook.xml')).findall('.//{*}sheet')
        assert len(sheets) == 52
        with gzip.GzipFile(filename='',fileobj=(raw := output.open('wb')),mode='wb',mtime=0,compresslevel=3) as compressed, io.TextIOWrapper(compressed,newline='') as text:
            writer = csv.writer(text)
            writer.writerow(OUTPUT_HEADER)
            for sheet in sheets:
                name = sheet.attrib['name']
                layout = {}
                layouts[name] = layout
                with archive.open('xl/'+relations[sheet.attrib[RELATIONSHIP]]) as stream:
                    for position, cells in source_rows(stream,strings):
                        if not cells[0].isdigit():
                            assert not cells[1].isdigit(), (name,position)
                            layout[position] = cells
                            continue
                        state_a, county_a, state_b, county_b = cells[:4]
                        assert re.fullmatch('[0-9]{3}', state_a) and re.fullmatch('[0-9]{3}', county_a)
                        kind = 'county_pair' if county_b.isdigit() else 'county_area_pair'
                        if kind == 'county_pair':
                            assert re.fullmatch('[0-9]{3}', state_b) and len(county_b) == 3 and county_b != '000'
                        else:
                            assert not county_b and cells[7] == '-', cells[:8]
                            noncounty_origins[state_b+' '+cells[6]] += 1
                        for state, county in ((state_a,county_a),(state_b,county_b)):
                            if county and roster is not None:
                                assert state.startswith('0')
                                if state[1:]+county not in roster:
                                    exceptions.add(state[1:]+county)
                        key = state_a+county_a+'_'+state_b+county_b
                        base = [kind,key,'not stated',sidecar['coverage_start'],sidecar['coverage_end']]
                        descriptors = [sidecar['release'],name,position,*cells[:8]]
                        for index, variable in enumerate(VARIABLES):
                            value = cells[index+8]
                            assert not value or re.fullmatch('-?[0-9]+', value), (position, variable, value)
                            flag = 'missing_in_source' if not value else 'margin_reported' if index % 2 else 'observed'
                            counts[flag] += 1
                            writer.writerow([*base,variable,value,value,flag,*descriptors])
                        counts[kind] += 1
                        add_record(record_hash,name,position,cells)
                for column, heading in HEADINGS.items():
                    assert layout['2'][COLUMNS.index(column)].rstrip('0123456789') == heading
                assert layout['3'][8:] == ['Estimate','MOE']*4
                if len(layouts) % 10 == 0:
                    print(prefix, len(layouts), 'sheets', round(time.monotonic()-started,1),'seconds', flush=True)
        raw.close()
        verify(output, record_hash.hexdigest())
        dictionary = {}
        for index, variable in enumerate(VARIABLES):
            heading = list(HEADINGS.values())[index//2]
            dictionary[variable] = dict(source_name=heading+(' – MOE' if index % 2 else ' – Estimate'), unit='people',
                definition='MOE - Margin of error based on 90% confidence interval.' if index % 2 else heading,
                notes='Geography A precedes B in geo_code, irrespective of the direction named by the measure.')
        save_json(staging/(prefix+'-variables.json'), dictionary)
        save_json(staging/(prefix+'-layouts.json'), dict(input_sha256=checksum, nondata_rows=layouts, columns=COLUMNS))
        save_json(staging/(prefix+'-issues.json'),dict(input_sha256=checksum, reconstructed_rows_sha256=record_hash.hexdigest(),
            counts=counts, explicit_suppression_markers=0, blank_cell_note=NOTE, noncounty_b_records=noncounty_origins,
            survey_end_roster_exceptions=sorted(exceptions) if roster is not None else 'no reference roster',
            notes='Five-year pooled estimates. Blank cells are not reported zeros. Geographic vintage is unstated. No county was assigned to a foreign region or island area.'))
        for artifact in staging.iterdir():
            payload = artifact.read_bytes()
            screen(payload)
            target = directory/artifact.name
            assert not target.exists() or digest(target.read_bytes()) == digest(payload)
            artifact.replace(target)
            manifest['files'][target.name] = digest(payload)
        save_json(directory/MANIFEST,manifest)
    print(prefix,counts,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('survey_end_year',type=int,choices=YEARS)
    arguments = parser.parse_args()
    derive(arguments.snapshot,arguments.survey_end_year)
