"""Reshape and independently reconstruct the annual national SAIPE fixed-width records."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import re

from census_gazetteer import ROOT, SNAPSHOTS, digest, save_json
from check_gazetteer_codes import county_codes

LAYOUT = next((ROOT / 'access_test/row_37').glob('research*/evidence/layout-2024.txt'))
ROW = 'row_37'
TABLE = 'national-text.long.csv.gz'
ISSUES = 'national-text.issues.json'
DICTIONARY = 'national-text.variables.json'
COLUMNS = ('geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published',
           'value','value_flag','source_release','state_field','county_field','name_field','postal_field','file_tag')
WIDTH = 264
MEASURE_COUNT = 27


def measures():
    """Read the field offsets and join the wrapped definitions in the publisher layout."""
    section = LAYOUT.read_text().split('8- 15', 1)[1].split('194-238', 1)[0]
    section = '8- 15' + re.sub(r'NOTE:.*?state-level\.', '', section, flags=re.S)
    pieces = re.split(r'(?m)^\s*(\d+)-\s*(\d+)\s+', section)
    fields = {}
    for position in range(1, len(pieces), 3):
        start, stop, definition = pieces[position:position+3]
        name = 'field_' + start + '_' + stop
        description = ' '.join(definition.split())
        unit = 'percent' if 'percent' in description else 'persons'
        if 'income' in description:
            unit = 'dollars'
        fields[name] = dict(start=int(start), stop=int(stop), source_definition=description, unit=unit)
    assert len(fields) == MEASURE_COUNT
    return fields


def parse_file(path, fields, writer, reference_dir):
    """Emit fixed-width measure tokens unchanged, including blank and dot markers."""
    year = '20' + path.name[3:5]
    counts = Counter()
    codes = set()
    for line in path.read_text(encoding='ascii').splitlines():
        assert len(line) == WIDTH
        state, county = line[:2], line[3:6]
        assert state.strip().isdigit() and county.strip().isdigit()
        if int(county):
            geo_type, code = 'county', state.strip().zfill(2) + county.strip().zfill(3)
            codes.add(code)
        elif int(state):
            geo_type, code = 'state', state.strip().zfill(2)
        else:
            geo_type, code = 'nation', '00'
        counts[geo_type + '_records'] += 1
        for name, field in fields.items():
            token = line[field['start']-1:field['stop']]
            number = token.strip()
            if number == '.':
                number, flag = '', 'dot_in_source'
            elif not number:
                flag = 'missing_in_source'
            else:
                assert re.fullmatch(r'\d+(?:\.\d+)?',number), (path.name, name, token)
                flag = 'modeled_by_source'
            counts[flag] += 1
            writer.writerow((geo_type,code,'not stated',year+'-01-01',year+'-12-31',name,token,number,flag,year,
                             state,county,line[193:238],line[239:241],line[242:]))
    reference = reference_dir / f'all-geocodes-v{year}.xlsx'
    return dict(counts=counts, outside_estimate_year_reference=sorted(codes-county_codes(reference)))


def reconstruct(table, sources, fields):
    """Rebuild all 264 positions of each record from the saved table, including padding."""
    records = 0
    with gzip.open(table,'rt',newline='') as stream:
        reader = csv.DictReader(stream)
        for source in sources:
            for original in source.read_text(encoding='ascii').splitlines():
                rebuilt = [' '] * WIDTH
                for name, field in fields.items():
                    item = next(reader)
                    assert item['variable'] == name and item['source_release'] == '20'+source.name[3:5]
                    rebuilt[field['start']-1:field['stop']] = item['value_as_published']
                    rebuilt[:2], rebuilt[3:6] = item['state_field'], item['county_field']
                    rebuilt[193:238], rebuilt[239:241], rebuilt[242:] = item['name_field'], item['postal_field'], item['file_tag']
                assert ''.join(rebuilt) == original
                records += 1
        assert next(reader,None) is None
    return records


def derive(label):
    """Verify source hashes, derive the tables, check the inverse, and register outputs."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / 'manifest.json').read_text())
    sources = sorted(directory.glob('*.txt'))
    fields = measures()
    hashes = {}
    results = {}
    with gzip.GzipFile(directory/TABLE,'wb',mtime=0) as archive, io.TextIOWrapper(archive, newline='') as text:
        writer = csv.writer(text)
        writer.writerow(COLUMNS)
        for source in sources:
            checksum = digest(source.read_bytes())
            assert checksum == manifest['files'][source.name]
            hashes[source.name] = checksum
            results[source.name] = parse_file(source, fields, writer, directory.parent/'row_01')
    count = reconstruct(directory/TABLE, sources, fields)
    save_json(directory/DICTIONARY, fields)
    save_json(directory/ISSUES,dict(source_sha256=hashes, reconstructed_records=count, releases=results,
        dot_in_source='Literal dot in a measure position. Cause not established; not interpreted as suppression.',
        blanks='County-level under-five estimates and limits are not published.',
        geography='Comparisons use estimate-year county lists, not an assertion of a boundary vintage.',
        layout=str(LAYOUT.relative_to(ROOT))))
    for name in (TABLE,ISSUES,DICTIONARY):
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/'manifest.json',manifest)
    print(f'{label}: reconstructed {count} records with {len(fields)} measures each')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
