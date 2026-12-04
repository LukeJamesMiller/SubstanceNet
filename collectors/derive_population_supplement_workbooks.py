"""Reconstruct the native, name-only population tables from Census municipio and intercensal workbooks."""
import argparse
from collections import Counter
import csv
from datetime import date, datetime, timedelta
import gzip
import io
import json
import re
from xml.etree import ElementTree
from zipfile import ZipFile

from census_population import MANIFEST, ROW, SNAPSHOTS, digest, save_json, screen
from profile_population_supplement import NUMBER, OUTPUT as PROFILE

FIELDS = ['geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published',
          'value','value_flag','source_release','worksheet_row','geographic_area_as_published']
DICTIONARY = 'supplement-workbook-dictionaries.json'
ISSUES = 'supplement-workbook-issues.json'
EPOCH = date(1899,12,30)
FULL_DATE = re.compile(r'(?:April|July) 1, \d{4}')


def coordinate(address):
    """These tables use single-letter columns A through W."""
    column, row = re.fullmatch(r'([A-Z])(\d+)',address).groups()
    return int(row),ord(column)-64


def read_sheet(path):
    """Read original stored numbers as text. Resolve shared strings without numeric coercion."""
    with ZipFile(path) as archive:
        strings = [''.join(entry.itertext()) for entry in ElementTree.fromstring(archive.read('xl/sharedStrings.xml'))]
        sheet = ElementTree.fromstring(archive.read('xl/worksheets/sheet1.xml'))
        sheet_list = ElementTree.fromstring(archive.read('xl/workbook.xml')).findall('.//{*}sheet')
        assert len(sheet_list) == 1
    cells = {}
    for cell in sheet.findall('.//{*}row/{*}c'):
        text = cell.findtext('{*}v')
        if text is not None:
            cells[coordinate(cell.get('r'))] = strings[int(text)] if cell.get('t')=='s' else text
    return cells,sheet,strings


def headings(cells,sheet,first,width):
    """Associate only explicitly merged headings with adjacent columns."""
    expanded = dict(cells)
    for merge in sheet.findall('.//{*}mergeCell'):
        begin,end = merge.get('ref').split(':')
        top,left = coordinate(begin)
        bottom,right = coordinate(end)
        if 3 <= top < first:
            for row in range(top,bottom+1):
                for column in range(left,right+1):
                    expanded[row,column] = cells[top,left]
    result = []
    for column in range(2,width+1):
        parts = []
        for row in range(3,first):
            label = expanded[row,column]
            if not parts or parts[-1] != label:
                parts.append(label)
        result.append(parts)
    return result


def definition(parts,receipt):
    """Distinguish base, census and estimate dates from the two endpoints of a change."""
    decoded = []
    for part in parts:
        if re.fullmatch(r'\d{5}',part):
            decoded.append((EPOCH+timedelta(days=int(part))).strftime('%B %-d, %Y'))
        else:
            decoded.append(' '.join(part.split()))
    label = ' / '.join(decoded)
    dates = [datetime.strptime(text,'%B %d, %Y').date().isoformat() for text in FULL_DATE.findall(label)]
    if not dates:
        if 'Change,' in label:
            assert re.findall(r'\d{4}',label)==[receipt['coverage_start'][:4],receipt['coverage_end'][:4]]
            dates = [receipt['coverage_start'],receipt['coverage_end']]
        else:
            assert 'July 1' in label and re.fullmatch(r'\d{4}',parts[-1]),label
            dates = [parts[-1]+'-07-01']
    assert len(dates) in (1,2) and receipt['coverage_start'] <= dates[0] <= dates[-1] <= receipt['coverage_end']
    unit = 'rank' if 'Rank' in label else 'percent' if 'Percent' in label else 'persons'
    return dict(source_headings=parts,definition=label,unit=unit,period_start=dates[0],period_end=dates[-1])


def measure(text,unit,area,notes):
    """Keep inapplicable ranks and the printed zero-or-rounds-to-zero mark nonnumeric."""
    if text == '(X)':
        assert area == 'Puerto Rico' and unit=='rank' and '(X) Not applicable.' in notes
        return '', 'not_applicable'
    if text == '-':
        assert 'Dash (-) represents zero or rounds to zero.' in notes
        return '', 'zero_or_rounds_to_zero'
    assert NUMBER.fullmatch(text),text
    return text,'observed'


def derive(path,manifest,profile):
    """Verify the original, derive its cells, then rebuild every data row from the stored table."""
    receipt = json.loads(path.with_suffix('.xlsx.sidecar.json').read_text())
    assert digest(path.read_bytes()) == manifest[path.name] == receipt['sha256'] == profile['sha256']
    cells,sheet,notes = read_sheet(path)
    vintage, = re.findall(r'geographic boundaries[^.]{0,100}?as of (?:January 1, )?(\d{4})',' '.join(notes),re.I)
    areas = sorted(row for (row,column),text in cells.items() if column==1 and
                   (text in ('Puerto Rico','United States') or (text.startswith('.') and text!='.Geographic Area')))
    assert len(areas)==profile['geographic_records'] and areas==list(range(areas[0],areas[-1]+1))
    width = max(column for row,column in cells if row in (areas[0],areas[-1]))
    labels = headings(cells,sheet,areas[0],width)
    definitions = {chr(66+offset):definition(parts,receipt) for offset,parts in enumerate(labels)}
    flags = Counter()
    geographies = Counter()
    table = path.with_suffix('.long.csv.gz')
    with gzip.GzipFile(str(table),'wb',mtime=0) as compressed, io.TextIOWrapper(compressed,newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        for row in areas:
            area = cells[row,1]
            geography = 'national' if area=='United States' else 'territory' if area=='Puerto Rico' else 'county'
            geographies[geography] += 1
            for column,(name,entry) in enumerate(definitions.items(),2):
                text = cells[row,column]
                number,flag = measure(text,entry['unit'],area,notes)
                writer.writerow((geography,'',vintage,entry['period_start'],entry['period_end'],name,text,number,
                                 flag,receipt['release'],row,area))
                flags[flag] += 1
    with gzip.open(table,'rt',newline='') as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames==FIELDS
        for row in areas:
            rebuilt = {}
            for column,(name,entry) in enumerate(definitions.items(),2):
                record = next(reader)
                assert record['variable']==name and record['worksheet_row']==str(row)
                assert [record['period_start'],record['period_end']]==[entry['period_start'],entry['period_end']]
                assert record['geo_code']=='' and record['geo_vintage']==vintage
                rebuilt[1] = record['geographic_area_as_published']
                rebuilt[column] = record['value_as_published']
                assert rebuilt[1]==cells[row,1]
            assert rebuilt=={column:cells[row,column] for column in range(1,width+1)}
        assert next(reader,None) is None
    assert sum(geographies.values())*width == sum(1 for row,column in cells if areas[0]<=row<=areas[-1])
    markers = profile['nonnumeric_measure_strings']
    assert flags['not_applicable']==markers.get('(X)',0) and flags['zero_or_rounds_to_zero']==markers.get('-',0)
    return table,dict(title=cells[2,1],variables=definitions),dict(sha256=receipt['sha256'],geo_vintage=vintage,
        records=geographies,measure_cells=flags)


def run(label):
    """Register only verified long tables from the pre-profiled workbook inventory."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    profile = json.loads((directory/PROFILE).read_text())
    outputs = []
    dictionaries = {}
    issues = {}
    for name,details in profile.items():
        if name.endswith('.xlsx'):
            table,dictionaries[name],issues[name] = derive(directory/name,manifest['files'],details)
            outputs.append(table)
    assert len(outputs)==15
    save_json(directory/DICTIONARY,dictionaries)
    save_json(directory/ISSUES,dict(tables=issues,geography='Workbooks identify areas by printed names, not codes. No identifier was assigned or tested against a roster.',
        flags={'not_applicable':'(X) Not applicable.','zero_or_rounds_to_zero':'Dash (-) represents zero or rounds to zero.'}))
    for path in [*outputs,directory/ISSUES,directory/DICTIONARY]:
        payload = path.read_bytes()
        screen(payload)
        manifest['files'][path.name] = digest(payload)
    save_json(directory/MANIFEST,manifest)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    run(parser.parse_args().snapshot)
