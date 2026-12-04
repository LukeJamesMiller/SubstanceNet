"""Reconstruct the ACS county migration tables by household or demographic characteristic."""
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
from derive_gazetteer import LONG_HEADER
from derive_migration_balances import NOTE, RELATIONSHIP, add_record

COLUMNS = 'A B C D E F G H I J K L M N O P Q R S T U V W X Y Z AA AB AC AD AE AF AG AH AI AJ AK AL AM'.split()
DESCRIPTORS = ('A','B','C','D','E','F','G','V','W')
HEADER = (*LONG_HEADER,'worksheet_row',*DESCRIPTORS)
FLOW = 'Movers in County-to-County Flow'
MARGIN = 'MOE - Margin of error based on 90% confidence interval.'


DEMOGRAPHIC = ('age','sex','race','hispanic-origin')
CONTROLLED_MARGIN = '*****'


def rows(stream, strings):
    """Decode populated cells, including the exact unformatted numeric text."""
    for _, element in ElementTree.iterparse(stream):
        if not element.tag.endswith('}row'):
            continue
        fields = {}
        for cell in element:
            assert cell.find('{*}f') is None and cell.find('{*}is') is None
            value = cell.findtext('{*}v')
            if value is not None:
                column = cell.attrib['r'].rstrip('0123456789')
                assert column in COLUMNS and cell.get('t') in ('s','n',None)
                fields[column] = strings[int(value)] if cell.get('t') == 's' else value
        yield element.attrib['r'], fields
        element.clear()


def schema(layout, dictionary, characteristic):
    """Distinguish a county's population totals from movements in the pair, including Puerto Rico headings."""
    variables = {}
    role = None
    heading = ''
    for column in COLUMNS:
        if column in DESCRIPTORS or column not in layout['4']:
            continue
        if column in layout['2']:
            role = 'current' if column == 'H' else 'previous' if column == 'X' else 'pair'
        if layout['4'][column] == 'Estimate':
            heading = layout['2'][column] if role == 'pair' else layout['3'][column]
            assert role != 'pair' or heading.rstrip('0123456789') == FLOW
        else:
            assert layout['4'][column] == 'MOE'
        slug = re.sub('[^a-z0-9]+','_',heading.lower().rstrip('0123456789')).strip('_')
        variable = '_'.join((role,slug,layout['4'][column].lower()))
        definition = dict(source_name=heading, statistic=layout['4'][column], geography=role,
                          unit='people aged one and over' if characteristic in DEMOGRAPHIC else 'people in households' if characteristic == 'relationship-to-householder' else 'householders', definition=MARGIN if layout['4'][column]=='MOE' else heading)
        if variable in dictionary:
            assert dictionary[variable] == definition
        dictionary[variable] = definition
        variables[column] = (variable,role)
    # The Puerto Rico age sheet contains two populated columns beyond its last heading.
    if characteristic == 'age' and layout['2'].get('AH') == FLOW:
        assert len(variables) == 26
        for column in ('AL','AM'):
            variable = 'unlabeled_'+column.lower()
            variables[column] = (variable,'record')
            dictionary[variable] = dict(source_name='not stated', definition='Unheaded worksheet column '+column, unit='not stated',geography='record')
    assert len(variables) in (28,30) and len(set(variables.values())) == len(variables)
    return variables


def flag(variable, value):
    """Blank means unavailable, not a measured zero or an explicit suppression."""
    if value == CONTROLLED_MARGIN:
        assert variable.endswith('_moe')
        return 'controlled_estimate_margin'
    if variable.startswith('unlabeled_'):
        return 'unlabeled_in_source' if value else 'missing_in_source'
    return 'missing_in_source' if not value else 'margin_reported' if variable.endswith('_moe') else 'observed'


def verify(path, name, variables, expected):
    """Pivot every source record and match the ordered values and descriptors to the worksheet digest."""
    checksum = hashlib.sha256()
    with gzip.open(path,'rt',newline='') as stream:
        reader = csv.reader(stream)
        assert next(reader) == list(HEADER)
        for first in reader:
            cells = dict(zip(DESCRIPTORS,first[11:],strict=True))
            for index,(column,(variable,role)) in enumerate(variables.items()):
                record = next(reader) if index else first
                assert record[9:] == first[9:] and record[5] == variable
                assert record[7] == ('' if record[6] == CONTROLLED_MARGIN else record[6]) and record[8] == flag(variable,record[6])
                cells[column] = record[6]
            add_record(checksum,name,first[10],[cells.get(column,'') for column in COLUMNS])
    assert checksum.hexdigest() == expected


def derive(label, characteristic):
    """Write and verify one table per jurisdiction sheet. Register the edition only after all pass."""
    directory = SNAPSHOTS/label/ROW
    window = '2011-2015' if characteristic in DEMOGRAPHIC else '2010-2014'
    path = directory/f'county-to-county-by-{characteristic}-{window}-previous-residence-sort.xlsx'
    manifest = json.loads((directory/MANIFEST).read_text())
    sidecar = json.loads(path.with_suffix('.xlsx.sidecar.json').read_text())
    checksum = digest(path.read_bytes())
    assert checksum == sidecar['sha256'] == manifest['files'][path.name]
    prefix = f'{characteristic}-{window}'
    roster_path = directory.parent/'row_01'/f'all-geocodes-v{window[-4:]}.xlsx'
    roster = county_codes(roster_path) if roster_path.exists() else None
    exceptions = set()
    layouts, dictionary = {}, {}
    counts = Counter()
    started = time.monotonic()
    with TemporaryDirectory(dir=directory) as temporary, ZipFile(path) as archive:
        staging = Path(temporary)
        strings = []
        for item in ElementTree.fromstring(archive.read('xl/sharedStrings.xml')):
            strings.append(''.join(node.text or '' for node in item.findall('.//{*}t')))
        if characteristic == 'age':
            assert any('controlled to an independent population estimate' in text for text in strings)
            assert MARGIN.rstrip('.') in strings
        else:
            assert NOTE in strings and MARGIN in strings
            assert any('Because of suppression' in text for text in strings)
        targets = {entry.get('Id'):entry.get('Target') for entry in ElementTree.fromstring(archive.read('xl/_rels/workbook.xml.rels'))}
        sheets = ElementTree.fromstring(archive.read('xl/workbook.xml')).findall('.//{*}sheet')
        assert len(sheets) == 52
        for sheet in sheets:
            name = sheet.attrib['name']
            output = staging/(prefix+'-'+name.replace(' ','-')+'.csv.gz')
            original_hash = hashlib.sha256()
            layout = {}
            variables = {}
            with archive.open('xl/'+targets[sheet.attrib[RELATIONSHIP]]) as stream, output.open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=4) as compressed, io.TextIOWrapper(compressed,newline='') as text:
                writer = csv.writer(text)
                writer.writerow(HEADER)
                for position,cells in rows(stream,strings):
                    if not cells.get('A','').isdigit():
                        assert not cells.get('B','').isdigit()
                        layout[position] = cells
                        if position == '4':
                            variables = schema(layout,dictionary,characteristic)
                        continue
                    assert variables and not set(cells).difference(DESCRIPTORS,variables)
                    current = cells['A']+cells['B']
                    previous = cells['C']+cells.get('D','')
                    for state_column,county_column in (('A','B'),('C','D')):
                        state = cells[state_column]
                        county = cells.get(county_column,'')
                        if county == 'XXX':
                            assert characteristic == 'age' and county_column == 'D'
                        elif county:
                            assert re.fullmatch('0[0-9]{2}',state) and re.fullmatch('[0-9]{3}',county)
                            if roster is not None and state[1:]+county not in roster:
                                exceptions.add(state[1:]+county)
                    assert cells['B'] and cells['D']
                    assert re.fullmatch('[0-9]{2}',cells['E'])
                    counts['characteristic_'+cells['E']] += 1
                    descriptors = [cells.get(column,'') for column in DESCRIPTORS]
                    geography = {'current':('county',current),'previous':('county',previous),'pair':('county_pair',previous+'_'+current)}
                    geography['record'] = ('worksheet_record',name+'_'+position)
                    if cells['D'] == 'XXX':
                        counts['remainder_of_state_origins'] += 1
                        geography['previous'] = ('remainder_of_state',previous)
                        geography['pair'] = ('remainder_of_state_to_county',previous+'_'+current)
                    for column,(variable,role) in variables.items():
                        value = cells.get(column,'')
                        assert not value or (characteristic == 'age' and value == CONTROLLED_MARGIN) or value.isascii() and value.isdigit(), (column,value)
                        status = flag(variable,value)
                        counts[status] += 1
                        writer.writerow([*geography[role],'not stated',sidecar['coverage_start'],sidecar['coverage_end'],variable,value,'' if value == CONTROLLED_MARGIN else value,status,sidecar['release'],position,*descriptors])
                    counts['records'] += 1
                    add_record(original_hash,name,position,[cells.get(column,'') for column in COLUMNS])
            verify(output,name,variables,original_hash.hexdigest())
            layouts[name] = dict(file=output.name, input_sha256=checksum, nondata_rows=layout, measures=variables, reconstructed_sha256=original_hash.hexdigest())
            if len(layouts)%10 == 0:
                print(prefix,len(layouts),'sheets',round(time.monotonic()-started,1),'seconds',flush=True)
        save_json(staging/(prefix+'-layouts.json'),layouts)
        save_json(staging/(prefix+'-variables.json'),dictionary)
        save_json(staging/(prefix+'-issues.json'),dict(input_sha256=checksum, counts=counts, explicit_suppression_markers=0,
            **({'additional_flags':{'unlabeled_in_source':'Number in a column without a heading. Its meaning and unit were not inferred.', 'controlled_estimate_margin':'The source prints five asterisks when the estimate is controlled to an independent population estimate and effectively has no sampling error.'}} if counts['unlabeled_in_source'] else {}),
            survey_end_roster_exceptions=sorted(exceptions) if roster is not None else 'no reference roster',
            
            notes='Five-year pooled age groups. Blank cells have no numeric value. Margin markers are not suppressions. See the worksheet footnotes for age codes. No boundary vintage was inferred.' if characteristic == 'age' else 'The publisher warns that suppression prevents calculating county inflows and outflows by summing these flow records. No omitted flow was reconstructed. See worksheet footnotes for characteristic definitions. Five-year pooled estimates. County population and mobility totals repeat across flow records. Do not sum these totals across pairs. Pair code is previous residence followed by current residence. Blank cells represent unavailable estimates. No boundary vintage was inferred.'))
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
    parser.add_argument('characteristic',choices=('housing-tenure','household-type','relationship-to-householder',*DEMOGRAPHIC))
    arguments = parser.parse_args()
    derive(arguments.snapshot,arguments.characteristic)
