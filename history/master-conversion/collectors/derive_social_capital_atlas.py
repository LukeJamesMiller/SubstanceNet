"""Reshape the static county release without treating the release date as a survey period."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from itertools import zip_longest
from pathlib import Path
import re

from check_gazetteer_codes import county_codes
from social_capital_atlas import COUNTY_FILE, DOCUMENTS, RELEASE, ROW, SNAPSHOTS, digest, save_json

HEADINGS = ('geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published','value','value_flag','source_release')
TABLE = 'county-long.csv.gz'
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")
DEFINITIONS = DOCUMENTS / 'evidence/readme.extract.txt'
UNITS = {'county':'identifier','county_name':'name','num_below_p50':'children','pop2018':'persons',
         'clustering_county':'fraction','support_ratio_county':'proportion','volunteering_rate_county':'published rate, unscaled',
         'civic_organizations_county':'qualifying pages per 1,000 users'}


def dictionary(fields):
    """Read the county entries of the original codebook transcription, in table order."""
    section = DEFINITIONS.read_text().split('County Identifiers and Population Variables\n')[1].split('\f2.2\n')[0]
    result = {}
    for field in fields:
        label = field.replace('_',' ')
        match = re.search(r'(?:^|[\n\f])'+label+r'\n\n(.+?)(?:\n\n|\Z)', section, re.S)
        assert match, field
        result[field] = dict(source_name=field, definition=' '.join(match[1].split()), unit=UNITS.get(field,'dimensionless'), source='readme.pdf, section 2.1')
    return result


def derive(label):
    """Write one cell per measure and retain the published county name and identifier as dimensions."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / 'manifest.json').read_text())
    original = (directory / COUNTY_FILE).read_bytes()
    assert digest(original) == manifest['files'][COUNTY_FILE]
    source = csv.reader(io.StringIO(original.decode(), newline=''))
    fields = next(source)
    assert len(fields) == len(set(fields)) == 26 and fields[:2] == ['county','county_name']
    definitions = dictionary(fields)
    blanks = Counter()
    codes = set()
    buffer = io.StringIO(newline='')
    writer = csv.writer(buffer)
    writer.writerow((*HEADINGS,'county_name'))
    for row in source:
        code, name = row[:2]
        assert len(row) == len(fields) and re.fullmatch(r'\d{4,5}',code) and name and code not in codes
        codes.add(code)
        for field, cell in zip(fields[2:], row[2:], strict=True):
            assert not cell or NUMBER.fullmatch(cell)
            if not cell:
                blanks[field] += 1
            start, end = ('2018-01-01','2018-12-31') if field == 'pop2018' else ('','')
            writer.writerow(('county',code,'',start,end,field,cell,cell,'observed' if cell else 'missing_in_source',RELEASE,name))
    (directory / TABLE).write_bytes(gzip.compress(buffer.getvalue().encode(),mtime=0))
    # Independently rebuild the wide table from its serialized long rows, including row order.
    with gzip.open(directory / TABLE,'rt',newline='') as stream:
        reader = csv.DictReader(stream)
        rebuilt = []
        for cell in reader:
            if cell['variable'] == fields[2]:
                rebuilt.append([cell['geo_code'],cell['county_name']])
            current = rebuilt[-1]
            assert current[:2] == [cell['geo_code'],cell['county_name']] and fields[len(current)] == cell['variable']
            assert cell['variable'] in definitions and cell['value'] == cell['value_as_published']
            assert cell['value_flag'] == ('observed' if cell['value'] else 'missing_in_source')
            current.append(cell['value_as_published'])
    for actual, expected in zip_longest([fields]+rebuilt,csv.reader(io.StringIO(original.decode(),newline=''))):
        assert actual == expected
    reference = county_codes(directory.parent / 'row_01/all-geocodes-v2022.xlsx')
    outside = sorted(code for code in codes if code.zfill(5) not in reference)
    inputs = {name:manifest['files'][name] for name in (COUNTY_FILE,'readme.pdf')}
    save_json(directory / 'dictionary.json',dict(input_sha256=inputs,variables=definitions))
    save_json(directory / 'issues.json',dict(input_sha256=inputs,counties=len(codes),blank_by_variable=blanks,explicit_suppression_markers=0,
        blank_meaning='No cell-specific reason is published. Do not infer suppressed counts. The codebook reports seven excluded counties.',
        geography='County vintage unstated. Check only: compare left-padded identifiers to release-year Census roster. Preserve the published identifiers.',
        unmatched_published_codes=outside, period='Static release; only pop2018 has a stated observation year. High school county and residential county are distinct definitions.',
        privacy='The codebook documents minimum cell sizes and noise. Include license.pdf and citations.txt with any distribution.'))
    for name in (TABLE,'dictionary.json','issues.json'):
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/'manifest.json',manifest)
    print(len(rebuilt),'rows;',len(codes)*(len(fields)-2),'measures;',sum(blanks.values()),'blank;',len(outside),'unmatched')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
