"""Reshape each adjacency edition and verify it against the publisher's parsed records."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from census_adjacency import ROW
from census_gazetteer import SNAPSHOTS, digest, save_json
from check_gazetteer_codes import county_codes
from derive_gazetteer import LONG_HEADER

FIELDS = ('County Name', 'County GEOID', 'Neighbor Name', 'Neighbor GEOID', 'Length')
COUNTS = {2010: 22200, 2023: 22197, 2024: 22196, 2025: 18968}
LAYOUT = 'https://www.census.gov/geographies/reference-files/{}/geo/county-adjacency.html'
OLD = ('{} state and county name', '{} state and county FIPS codes',
       '{} state and county name of each neighboring county or county equivalent',
       '{} state and county FIPS codes of each neighboring county or county equivalent')
NEW = ('2025 county name and state abbreviation', 'Concatenation of the 2025 two-digit state FIPS and three-digit county FIPS codes',
       '2025 county name and state abbreviation of the neighboring county or county equivalent',
       'Concatenation of the 2025 two-digit state FIPS and three-digit county FIPS codes of the neighboring county or county equivalent',
       'Length, in meters, of shared boundary edges of the neighboring counties')
UNITS = ('text', 'code', 'text', 'code', 'meters')
NOTES = ('Vintage-year dates label an edition, not a measured duration. No edge is inferred in another year. '
         'group_label_omitted means the original 2010 row continues the preceding county group. '
         'no_adjacent_county means the 2025 file explicitly lists no neighbor. Neither flag means suppression. '
         'The group key is decoded only for geo_code. Each original blank remains blank. A record without a neighbor '
         'has geo_type county and its originating code; it is not a self-pair. No edges were removed or symmetrized.')


def parse(path, year, columns):
    """Read the headerless grouped 2010 file or a newer self-describing file."""
    with path.open(encoding='latin-1' if year == 2010 else 'utf-8', newline='') as stream:
        reader = csv.reader(stream, delimiter='\t' if year == 2010 else '|', strict=True)
        if year != 2010:
            assert next(reader) == list(columns)
        rows = list(reader)
    assert len(rows) == COUNTS[year] and all(len(row) == len(columns) for row in rows)
    return rows


def derive_edition(directory, stage, path, year):
    """Write every cell, retaining the order and spelling of the two county roles."""
    columns = FIELDS if year == 2025 else FIELDS[:4]
    definitions = NEW if year == 2025 else tuple(item.format(year) for item in OLD)
    variables = [dict(variable=name, source_name=name, definition=definition, unit=unit, reference=LAYOUT.format(year),
                      release=year) for name, definition, unit in zip(columns, definitions, UNITS, strict=False)]
    rows = parse(path, year, columns)
    output = stage / f'adjacency-{year}.csv.gz'
    flags = Counter()
    pairs = Counter()
    identifiers = set()
    isolated = zero = 0
    origin = None
    with output.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
        with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(LONG_HEADER)
            for row in rows:
                if row[1]:
                    origin = row[1]
                else:
                    assert year == 2010 and not row[0]
                assert re.fullmatch('[0-9]{5}', origin)
                neighbor = row[3]
                identifiers.add(origin)
                if neighbor:
                    assert re.fullmatch('[0-9]{5}', neighbor)
                    identifiers.add(neighbor)
                    pairs[(origin, neighbor)] += 1
                    key, level = origin + '_' + neighbor, 'county_pair'
                else:
                    assert year == 2025 and not any(row[2:])
                    isolated += 1
                    key, level = origin, 'county'
                for name, cell in zip(columns, row, strict=True):
                    flag = 'observed'
                    if not cell:
                        flag = 'no_adjacent_county' if not neighbor else 'group_label_omitted'
                        if row[1] and name == FIELDS[0]:
                            flag = "missing_in_source"
                        assert (not neighbor and name in FIELDS[2:]) or (year == 2010 and name in FIELDS[:2])
                    number = cell if name == 'Length' else ''
                    assert not number or number.isdecimal()
                    zero += number == '0'
                    flags[flag] += 1
                    writer.writerow((level, key, year, f'{year}-01-01', f'{year}-12-31', name, cell, number, flag, year))
    # Restore the publisher's parsed cells from the stored table in their original order.
    with gzip.open(output, 'rt', encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        for original in rows:
            rebuilt = []
            for name in columns:
                cell = next(reader)
                assert cell['variable'] == name and cell['value_flag'] != 'suppressed_by_source'
                rebuilt.append(cell['value_as_published'])
            assert rebuilt == original
        assert next(reader, None) is None
    reference = directory.parent / 'row_01'
    if year == 2010:
        with (reference / 'national_county.txt').open(encoding='latin-1', newline='') as stream:
            roster = {row[1] + row[2] for row in csv.reader(stream)}
    else:
        roster = county_codes(reference / f'all-geocodes-v{year}.xlsx')
    issues = dict(year=year, records=len(rows), distinct_codes=len(identifiers), codes_outside_row_1=sorted(identifiers-roster),
                  self_pairs=sum(count for (left, right), count in pairs.items() if left == right), no_neighbor=isolated,
                  repeated_pairs=sum(count-1 for count in pairs.values()), zero_lengths=zero, flags=dict(flags),
                  pairs_without_reverse=sum((right,left) not in pairs for left,right in pairs))
    print(issues, flush=True)
    return output, variables, issues


def derive(label):
    """Hash inputs, verify each original, then register checked derived products."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / 'manifest.json').read_text())
    inputs = {}
    dictionary = []
    issues = []
    with TemporaryDirectory(dir=directory.parent) as temporary:
        stage = Path(temporary)
        for path in sorted(directory.glob('county_adjacency*.txt')):
            checksum = digest(path.read_bytes())
            assert checksum == manifest['files'][path.name] == json.loads(Path(str(path)+'.sidecar.json').read_text())['sha256']
            output, variables, counts = derive_edition(directory, stage, path, int(path.stem[-4:]))
            dictionary.extend(variables)
            issues.append(counts)
            inputs[output.name] = {path.name: checksum}
        assert inputs
        save_json(stage / 'inputs.json', inputs)
        save_json(stage / 'variables.json', dictionary)
        save_json(stage / 'issues.json', dict(notes=NOTES, editions=issues))
        for path in stage.iterdir():
            checksum = digest(path.read_bytes())
            target = directory / path.name
            if target.exists():
                assert digest(target.read_bytes()) == checksum
            else:
                path.rename(target)
            manifest['files'][target.name] = checksum
        save_json(directory / 'manifest.json', manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
