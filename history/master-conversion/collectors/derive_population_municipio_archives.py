"""Parse the Census FactFinder Puerto Rico population and change tables from their saved ZIPs."""
import argparse
from collections import Counter
import csv
import io
import json
import re
from zipfile import ZipFile

from census_population import MANIFEST, ROW, SNAPSHOTS, county_codes, digest, save_json, screen
from profile_population_supplement import NUMBER

FIELDS = ['geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published',
          'value','value_flag','source_release','source_record','geographic_fields_json']
DICTIONARY = 'municipio-archive-dictionaries.json'
ISSUES = 'municipio-archive-issues.json'
YEARS = range(2015,2019)
PRODUCTS = ('PEPANNRES','PEPANNCHG.ST05','PEPCUMCHG.ST05')


def definition(name, label, start, end):
    """Use printed column labels, not the sometimes contradictory machine identifiers, for time."""
    if 'Change,' in label:
        first, last = re.search(r'Change, (\d{4}) to (\d{4})',label).groups()
        assert (first,last) == (start[:4],end[:4])
    else:
        year, = re.findall(r'\d{4}',label)
        assert ('July 1' in label) != ('April 1' in label)
        start = end = year+('-07-01' if 'July 1' in label else '-04-01')
    unit = 'rank' if label.startswith('Rankings') else 'percent' if 'Percent' in label else 'persons'
    return dict(source_name=name,definition=label,unit=unit,period_start=start,period_end=end)


def derive(path, files, roster):
    """Retain both repeated geography columns and compare every rebuilt row to the publisher table."""
    receipt = json.loads(path.with_suffix('.zip.sidecar.json').read_text())
    assert digest(path.read_bytes()) == files[path.name] == receipt['sha256']
    with ZipFile(path) as archive:
        member, = [name for name in archive.namelist() if name.endswith('_with_ann.csv')]
        note, = [name for name in archive.namelist() if name.startswith('PEP') and name.endswith('.txt')]
        notes = ' '.join(archive.read(note).decode('latin1').split())
        header, labels, *records = csv.reader(io.StringIO(archive.read(member).decode('latin1'),newline=''))
    vintage = re.search(r'geographic boundaries.{0,160}as of January 1, (\d{4})',notes,re.I)[1]
    assert receipt['release'] == 'Vintage '+vintage
    changes = 'CHG' in path.name
    offset = 7 if changes else 3
    variables = header[offset:]
    assert len(set(variables)) == len(variables) and len(labels) == len(header)
    definitions = {}
    for name,label in zip(variables,labels[offset:],strict=True):
        definitions[name] = definition(name,label,receipt['coverage_start'],receipt['coverage_end'])
    table = path.with_suffix('.long.csv')
    flags = Counter()
    identifiers = set()
    with table.open('w',encoding='utf-8',newline='') as destination:
        writer = csv.writer(destination)
        writer.writerow(FIELDS)
        for position, record in enumerate(records,1):
            identifier = record[4 if changes else 1]
            assert identifier not in identifiers and re.fullmatch(r'72(?:\d{3})?',identifier)
            identifiers.add(identifier)
            geography = 'territory' if identifier == '72' else 'county'
            descriptors = json.dumps(record[:offset],ensure_ascii=False)
            for name,text in zip(variables,record[offset:],strict=True):
                entry = definitions[name]
                if text == '(X)':
                    assert '(X) Not applicable.' in notes and identifier == '72' and entry['unit'] == 'rank'
                    number,flag = '', 'not_applicable'
                else:
                    assert NUMBER.fullmatch(text),text
                    number,flag = text,'observed'
                flags[flag] += 1
                writer.writerow((geography,identifier,vintage,entry['period_start'],entry['period_end'],name,text,
                    number,flag,receipt['release'],position,descriptors))
    assert len(identifiers) == 78+changes and (('72' in identifiers) == changes)
    exceptions = sorted(identifiers-{'72'}-roster)
    with table.open(encoding='utf-8',newline='') as stream:
        cells = csv.DictReader(stream)
        assert cells.fieldnames == FIELDS
        for position,original in enumerate(records,1):
            rebuilt = []
            for name in variables:
                cell = next(cells)
                descriptors = json.loads(cell['geographic_fields_json'])
                if not rebuilt:
                    rebuilt.extend(descriptors)
                assert descriptors == rebuilt[:offset] and cell['variable'] == name and cell['source_record'] == str(position)
                assert cell['geo_code'] == descriptors[4 if changes else 1] and cell['geo_vintage'] == vintage
                rebuilt.append(cell['value_as_published'])
            assert rebuilt == original
        assert next(cells,None) is None
    assert flags['not_applicable'] == (4 if changes else 0)
    dictionary = dict(member=member,source_sha256=receipt['sha256'],field_names=header,field_labels=labels,variables=definitions)
    return table,dictionary,dict(records=len(records),flags=flags,county_codes_outside_roster=exceptions)


def run(label):
    """Register verified outputs in the existing incomplete snapshot without network access."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    dictionaries = {}
    reports = {}
    outputs = []
    for year in YEARS:
        roster = county_codes(directory.parent/'row_01'/f'all-geocodes-v{year}.xlsx')
        for product in PRODUCTS:
            name = f'PEP_{year}_{product}.zip'
            table,dictionaries[name],reports[name] = derive(directory/name,manifest['files'],roster)
            outputs.append(table)
    save_json(directory/DICTIONARY,dictionaries)
    save_json(directory/ISSUES,dict(tables=reports,not_applicable='(X) marks territory ranks as not applicable; no value is suppressed.',
        time='In the 2017 annual change table four field identifiers contain 20152017. The title and printed column labels say 2016 to 2017. The table preserves the identifiers and follows the printed dates.',
        rounding='The change-table footnote says: Some values are zero due to rounding.'))
    for path in [*outputs,directory/DICTIONARY,directory/ISSUES]:
        payload = path.read_bytes()
        screen(payload)
        manifest['files'][path.name] = digest(payload)
    save_json(directory/MANIFEST,manifest)
    print(json.dumps(reports,indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    run(parser.parse_args().snapshot)
