"""Reshape Census intersection records without attributing any value to a county."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_decennial_codes import parse as read_counties
from derive_gazetteer import LONG_HEADER

LAYOUT = Path(__file__).with_name('zcta-layouts.json')
PRODUCTS = {'2010': ('zcta_county_rel_10.txt', ',', 'ZCTA5', 'GEOID', 44410),
            '2020': ('tab20_zcta520_county20_natl.txt', '|', 'GEOID_ZCTA5_20', 'GEOID_COUNTY_20', 47863)}
ROW = 'row_04'
NUMBER = re.compile(r'\d+(?:\.\d+)?')
FLAG = 'no_zcta_in_source'


def records(path, delimiter, variables):
    """Read codes, decimal strings and empty fields without type inference."""
    with path.open(encoding='utf-8-sig', newline='') as original:
        reader = csv.DictReader(original, delimiter=delimiter)
        assert reader.fieldnames == list(variables)
        for record in reader:
            assert None not in record and None not in record.values()
            yield record


def build(directory, staging, year, variables, roster):
    """Write a table and compare its inverse with every row of the original file."""
    filename, delimiter, zcta_field, county_field, expected = PRODUCTS[year]
    path = directory / filename
    table = staging / f'zcta-county-{year}.csv.gz'
    counties = set()
    zctas = Counter()
    flags = Counter()
    pairs = set()
    with table.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as zipped:
        with io.TextIOWrapper(zipped, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(LONG_HEADER)
            for record in records(path, delimiter, variables):
                county, zcta = record[county_field], record[zcta_field]
                assert re.fullmatch(r'[0-9]{5}', county)
                assert re.fullmatch(r'[0-9]{5}', zcta) or (not zcta and year == '2020')
                if year == '2010':
                    assert county == record['STATE'] + record['COUNTY']
                code = zcta + '_' + county
                assert code not in pairs
                pairs.add(code)
                counties.add(county)
                zctas[zcta] += 1
                for variable, published in record.items():
                    numeric = variables[variable]['unit'] != 'text'
                    if numeric and published:
                        assert NUMBER.fullmatch(published), (variable, published)
                    if not published:
                        assert not zcta and variable.endswith('_ZCTA5_20')
                    flag = 'observed' if published else FLAG
                    flags[flag] += 1
                    writer.writerow(('zcta_county', code, year, year+'-01-01', year+'-12-31', variable,
                                     published, published if numeric else '', flag, year))
    with gzip.open(table, 'rt', newline='') as stream:
        reader = csv.DictReader(stream)
        for record in records(path, delimiter, variables):
            for variable, published in record.items():
                cell = next(reader)
                assert cell['variable'] == variable and cell['value_as_published'] == published
                assert cell['geo_code'] == record[zcta_field] + '_' + record[county_field]
                assert cell['value_flag'] == ('observed' if published else FLAG)
        assert next(reader, None) is None
    assert len(pairs) == expected
    unmatched = zctas.pop('', 0)
    return dict(records=expected, counties=len(counties), zctas=len(zctas), without_zcta=unmatched,
                zctas_intersecting_multiple_counties=sum(count > 1 for count in zctas.values()),
                county_codes_outside_decennial_roster=sorted(counties - roster), flags=flags,
                input_sha256={filename: digest(path.read_bytes())}, table=table.name)


def derive(label):
    """Check both vintages against their contemporary decennial county lists."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / 'manifest.json').read_text())
    layouts = json.loads(LAYOUT.read_text())
    issues = {'geography': 'Polygon intersections, not postal address ratios. No values allocated.',
              'time': 'Date bounds label the decennial vintage; they do not assert an effective interval.',
              FLAG: 'Area of a county outside any ZCTA. In 2020 the eight ZCTA attributes are blank. In 2010 such records are omitted.',
              'suppression': 'No suppression marker documented or identified.', 'editions': {}}
    with TemporaryDirectory() as temporary:
        staging = Path(temporary)
        for year, layout in layouts.items():
            roster = {record[1]+record[2] for record in read_counties(directory.parent / 'row_01', year)}
            profile = build(directory, staging, year, layout['variables'], roster)
            for filename, checksum in profile['input_sha256'].items():
                assert checksum == manifest['files'][filename]
            issues['editions'][year] = profile
            print(year, profile, flush=True)
        save_json(staging / 'zcta-issues.json', issues)
        save_json(staging / 'zcta-variables.json', layouts)
        for path in staging.iterdir():
            target = directory / path.name
            body = path.read_bytes()
            if target.exists():
                assert digest(target.read_bytes()) == digest(body)
            else:
                target.write_bytes(body)
            manifest['files'][path.name] = digest(body)
        save_json(directory / 'manifest.json', manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
