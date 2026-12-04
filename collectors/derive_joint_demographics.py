"""Reshape saved Census county demographic estimates using the release-specific layout."""
import argparse
import csv
from datetime import datetime
import gzip
import io
import json
from itertools import islice
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from time import monotonic

from pypdf import PdfReader
from census_population_joint import KEYS, PROFILE, ROW, SNAPSHOTS, MANIFEST, digest, save_json, screen
from census_population_joint_historical import PROFILE as HISTORICAL_PROFILE
from census_population import county_codes
from derive_population_municipio_archives import FIELDS
from derive_municipio_age_series import DATE_LINE, BOUNDARY
from split_original import GIT_LIMIT, verify_parts

PART_RECORDS = 25000
HEADER = FIELDS[:-1]+KEYS
PRINTED_LAYOUTS = {f'cc-est{year}-alldata.pdf' for year in range(2017, 2020)}
POST_CENSUS_FLAG = 'area_formed_after_census'
VINTAGE_2020_LAYOUTS = {'cc-est2020-alldata.pdf', 'cc-est2020-alldata6.pdf'}
INTERCENSAL_LAYOUT = 'cc-est2020int-alldata.pdf'
PRINTED_DATE = re.compile(r'^\s*(\d+) = (\d/\d/\d(?: *\d){3}) ([^\n]+)', re.M)


def layout_metadata(path, fields):
    """Join wrapped PDF definitions, retaining the edition's age and date keys."""
    receipt = json.loads(path.with_suffix('.pdf.json').read_text())
    assert digest(path.read_bytes()) == receipt['sha256']
    pages = PdfReader(path).pages
    lines = []
    for number, page in enumerate(pages, 1):
        for line in page.extract_text(extraction_mode='layout').splitlines():
            if line.strip() and line.strip() != str(number):
                lines.append(line.strip())
    text = '\n'.join(lines)
    section = re.split(r'VARIABLE\s+DESCRIPTION', text, maxsplit=1)[1].split('The key for SUMLEV')[0]
    definitions = {}
    for line in section.splitlines():
        if not line:
            continue
        # The 2017 PDF inserts whitespace inside the HAAC_MALE heading.
        if path.name == 'cc-est2017-alldata.pdf':
            line = re.sub(r'^HAAC_M\s+ALE\b', 'HAAC_MALE', line)
        word, remainder = line.split(maxsplit=1) if ' ' in line else (line, '')
        if word in fields:
            assert word not in definitions
            current = word
            definitions[current] = remainder.strip()
        else:
            definitions[current] += ' '+line
    assert list(definitions) == fields
    variables = {}
    for field in fields[len(KEYS):]:
        description = ' '.join(definitions[field].split())
        if path.name == 'cc-est2020-alldata.pdf':
            for split, word in [('pop ulation', 'population'), ('fe male', 'female'), ('Nati ve', 'Native'), ('o r', 'or')]:
                description = description.replace(split, word)
        assert description.endswith('population')
        variables[field] = dict(source_name=field, definition=description, unit='persons')
    plain = '\n'.join(page.extract_text() for page in pages)
    dates = {}
    date_rows = DATE_LINE.findall(plain)
    if path.name in PRINTED_LAYOUTS | VINTAGE_2020_LAYOUTS | {INTERCENSAL_LAYOUT}:
        date_text = '\n'.join(' '.join(line.split()) for line in lines)
        date_rows = PRINTED_DATE.findall(date_text)
    for code, date, meaning in date_rows:
        assert code not in dates
        dates[code] = dict(date=datetime.strptime(date.replace(' ', ''), '%m/%d/%Y').date().isoformat(), meaning=' '.join(meaning.split()).replace('est imate', 'estimate'))
    boundaries = BOUNDARY.findall(' '.join(plain.split()))
    assert len(boundaries) <= 1
    boundary = boundaries[0] if boundaries else ''
    age_text = plain if boundaries else text
    if path.name in VINTAGE_2020_LAYOUTS:
        boundary = BOUNDARY.search(' '.join(text.split()))[1]
        assert boundary == '2020' and 'formed after the 2010 Census' in text
        age_text = text
    if path.name == INTERCENSAL_LAYOUT:
        assert 'All geographic boundaries for the 2010-2020 Intercensal estimates series are as 2020.' in ' '.join(text.split())
        boundary = '2020'
        age_text = text
        assert dates['1']['meaning'] == 'population estimates base' and dates['12']['meaning'] == 'Census population'
    ages = dict(re.findall(r'^\s*(\d+)\s*= (Total|Age [^\n]+?)\s*$', age_text, re.M))
    assert len(ages) == 19 and ages['18'] == 'Age 85 years or older'
    return dict(variables=variables, dates=dates, ages=ages, boundary_year=boundary,
                layout_address=receipt['address'], layout_sha256=receipt['sha256'])


def partition(path, records, fields, metadata, release, offset):
    """Put each measure on its own line; recover every input field from the stored lines."""
    measures = fields[len(KEYS):]
    inapplicable = 0
    with path.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', compresslevel=4, mtime=0) as compressed, io.TextIOWrapper(compressed, encoding='utf-8') as stream:
        stream.write('\t'.join(HEADER)+'\n')
        for position, record in enumerate(records, offset+1):
            context = record[:len(KEYS)]
            assert all(not re.search(r'[\t\n\r]', field) for field in context)
            level, state, county, _, _, date_code, age = context
            assert level == '050' and re.fullmatch('[0-9]{2}', state) and re.fullmatch('[0-9]{3}', county)
            date = metadata['dates'][date_code]['date']
            assert age in metadata['ages']
            prefix = '\t'.join(('county', state+county, metadata['boundary_year'], date, date, ''))
            suffix = '\t'.join(('', 'observed', release, str(position), *context))+'\n'
            for field, value in zip(measures, record[len(KEYS):], strict=True):
                if value == 'X':
                    assert release.startswith('Vintage 2020') and state+county in {'02063','02066'} and date_code == '1'
                    stream.write(prefix+field+'\tX\t'+suffix.replace('observed', POST_CENSUS_FLAG, 1))
                    inapplicable += 1
                    continue
                assert value.isascii() and value.isdigit()
                stream.write(prefix+field+'\t'+value+'\t'+value+suffix)
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        assert stream.readline().rstrip('\n').split('\t') == HEADER
        for position, original in enumerate(records, offset+1):
            rebuilt = []
            for field in measures:
                cell = stream.readline().rstrip('\n').split('\t')
                if not rebuilt:
                    rebuilt.extend(cell[11:])
                assert cell[11:] == original[:len(KEYS)] and cell[5] == field
                flag = POST_CENSUS_FLAG if cell[6] == 'X' else 'observed'
                assert cell[7] == ('' if cell[6] == 'X' else cell[6])
                assert cell[8:11] == [flag, release, str(position)]
                rebuilt.append(cell[6])
            assert rebuilt == original
        assert not stream.readline()
    return inapplicable


def derive(label, name, layout, encoding):
    """Check the saved source and profile, then register only fully reconstructed partitions."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    files = manifest['files']
    receipt = json.loads((directory/(name+'.sidecar.json')).read_text())
    profile_name = HISTORICAL_PROFILE if HISTORICAL_PROFILE in files and name in json.loads((directory/HISTORICAL_PROFILE).read_text()) else PROFILE
    profile_bytes = (directory/profile_name).read_bytes()
    assert digest(profile_bytes) == files[profile_name]
    facts = json.loads(profile_bytes)[name]
    markers = facts['nonnumeric_population_cells']
    assert not set(markers)-{'X'}
    inapplicable = 0
    stem = Path(name).stem
    started = monotonic()
    with TemporaryDirectory() as scratch:
        staging = Path(scratch)
        original = directory/name
        if 'ordered_parts' in receipt:
            original = staging/name
            with original.open('xb') as target:
                verify_parts(directory, receipt, manifest, target)
        else:
            assert digest(original.read_bytes()) == receipt['sha256'] == files[name]
        offset = 0
        with original.open(encoding=encoding, newline='') as source:
            reader = csv.reader(source)
            fields = next(reader)
            assert fields == KEYS+facts['population_fields']
            metadata = layout_metadata(layout, fields)
            assert set(metadata['dates']) == set(facts['date_codes']) and set(metadata['ages']) == set(facts['age_codes'])
            boundary_year = metadata['boundary_year']
            roster_year = boundary_year or receipt['release'].removeprefix('Vintage ')
            roster = county_codes(directory.parent/'row_01'/f'all-geocodes-v{roster_year}.xlsx')
            identifiers = set()
            assert not facts['outside_vintage_roster']
            while records := list(islice(reader, PART_RECORDS)):
                path = staging/f'{stem}-from-{offset+1:07}.tsv.gz'
                inapplicable += partition(path, records, fields, metadata, receipt['release'], offset)
                identifiers.update(record[1]+record[2] for record in records)
                offset += len(records)
                print(f'{monotonic()-started:.1f}s: reconstructed {offset} records', flush=True)
        assert offset == facts['records'] and len(identifiers) == facts['counties']
        metadata.update(fields=fields, source_sha256=receipt['sha256'], encoding=encoding)
        save_json(staging/(stem+'-definitions.json'), metadata)
        issues = dict(source_sha256=receipt['sha256'], records=offset,
            measures=offset*len(facts['population_fields']), suppressed_cells=0, missing_cells=0,
            county_identifiers=facts['counties'], jurisdictions=facts['jurisdiction_count'], 
            interpretation='AGEGRP includes a total. Race alone or in combination categories overlap. Hispanic origin is not a race. Do not sum across these groups.')
        assert inapplicable == markers.get('X', 0)
        if inapplicable:
            issues.update(area_formed_after_census=inapplicable, flag_definition='X: no April 2010 enumeration for areas formed after the 2010 Census. Not suppression.')
        if 'six-race-group' in receipt['release']:
            issues['interpretation'] = 'AGEGRP includes a total. Five race-alone groups and Two or More Races are reported. Hispanic origin is not a race.'
        if boundary_year:
            issues['outside_boundary_year_roster'] = sorted(identifiers-roster)
        else:
            issues.update(roster_reference_year=roster_year, outside_reference_roster=sorted(identifiers-roster))
        save_json(staging/(stem+'-issues.json'), issues)
        for path in sorted(staging.iterdir()):
            if path == original:
                continue
            payload = path.read_bytes()
            assert len(payload) < GIT_LIMIT
            screen(payload)
            files[path.name] = digest(payload)
            (directory/path.name).write_bytes(payload)
    save_json(directory/MANIFEST, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('source_file')
    parser.add_argument('layout', type=Path)
    parser.add_argument('encoding')
    args = parser.parse_args()
    derive(args.snapshot, args.source_file, args.layout, args.encoding)
