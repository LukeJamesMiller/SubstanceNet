"""Reshape CBP's two monthly measures without pooling releases or assigning counties."""
import argparse
import calendar
from collections import Counter
import csv
from decimal import Decimal
import gzip
import io
import json
from itertools import pairwise

from cbp_seizures import SNAPSHOTS, ROW, digest, periods, save_json

DIMENSIONS = ['FY', 'Month (abbv)', 'Component', 'Region', 'Land Filter', 'Area of Responsibility', 'Drug Type']
MEASURES = {'Count of Event': 'events', 'Sum Qty (lbs)': 'pounds'}
FIELDS = ['geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable',
          'value_as_published', 'value', 'value_flag', 'source_release', 'source_file', 'source_row'] + DIMENSIONS
TABLE = 'monthly-measures.csv.gz'
ISSUES = 'issues.json'
DICTIONARY = 'variable-dictionary.json'
TYPES = {'Office of Field Operations': 'field_office', 'U.S. Border Patrol': 'sector'}


def derive(label):
    """Retain the exact dimensional labels, measure text and row order in each edition."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / 'manifest.json').read_text())
    inputs = {}
    flags = Counter()
    summary = {}
    values_by_file = {}
    with (directory / TABLE).open('wb') as binary, gzip.GzipFile(filename='', fileobj=binary, mode='wb', mtime=0) as zipped, io.TextIOWrapper(zipped, newline='', encoding='utf-8') as text:
        writer = csv.writer(text)
        writer.writerow(FIELDS)
        for path in sorted(directory.glob('*.csv')):
            inputs[path.name] = digest(path.read_bytes())
            assert inputs[path.name] == manifest['files'][path.name]
            sidecar = json.loads(path.with_suffix('.csv.sidecar.json').read_text())
            distinct = set()
            monthly = set()
            records = {}
            with path.open(encoding='utf-8-sig', newline='') as stream:
                reader = csv.DictReader(stream)
                assert reader.fieldnames == DIMENSIONS + list(MEASURES)
                for position, row in enumerate(reader, 1):
                    dimensions = tuple(row[name] for name in DIMENSIONS)
                    assert dimensions not in records
                    records[dimensions] = tuple(row[name] for name in MEASURES)
                    sector = TYPES[row['Component']]
                    name = row['Area of Responsibility']
                    distinct.add((sector, name))
                    month, = periods([row])
                    monthly.add(month)
                    year_number, month_number = map(int, month.split('-'))
                    last_day = calendar.monthrange(year_number, month_number)[1]
                    for measure in MEASURES:
                        raw = row[measure]
                        assert Decimal(raw).is_finite(), 'Unexpected missing or nonnumeric measure; review before flagging'
                        flags['observed'] += 1
                        writer.writerow([sector, name, 'not stated', month+'-01', f'{month}-{last_day}', measure,
                            raw, raw, 'observed', sidecar['release'], path.name, position, *dimensions])
            summary[path.name] = dict(areas=len(distinct), months=len(monthly), records=len(records),
                start=min(monthly), end=max(monthly))
            values_by_file[path.name] = records
    # Compare each ordered pair of measures to the next original CSV record.
    with gzip.open(directory / TABLE, 'rt', encoding='utf-8', newline='') as text:
        cells = csv.DictReader(text)
        for filename in inputs:
            with (directory / filename).open(encoding='utf-8-sig', newline='') as stream:
                for position, row in enumerate(csv.DictReader(stream), 1):
                    recovered = {}
                    for measure in MEASURES:
                        cell = next(cells)
                        assert cell['source_file'] == filename and int(cell['source_row']) == position
                        assert cell['variable'] == measure and cell['geo_code'] == row['Area of Responsibility']
                        for dimension in DIMENSIONS:
                            assert row[dimension] == cell[dimension]
                            recovered[dimension] = cell[dimension]
                        recovered[measure] = cell['value_as_published']
                    assert recovered == row
        assert next(cells, None) is None
    overlaps = []
    for older, newer in pairwise(values_by_file):
        earlier = values_by_file[older]
        later = values_by_file[newer]
        common = earlier.keys() & later.keys()
        changed = sum(earlier[key] != later[key] for key in common)
        overlaps.append(dict(older=older, newer=newer, identical_dimensions=len(common), different_measure_text=changed))
    dictionary = {}
    for measure, unit in MEASURES.items():
        dictionary[measure] = dict(source_name=measure, definition=measure, unit=unit,
            note='Published column heading. Detailed definition awaits the December 2022 dictionary.')
    save_json(directory / DICTIONARY, dictionary)
    save_json(directory / ISSUES, dict(inputs=inputs, editions=summary, consecutive_editions=overlaps, flags=flags,
        markers='All measures numeric; no printed suppression. Absent combinations are not zero.',
        geography='Area names identify offices and sectors. No county attribution or boundary vintage assigned.',
        calendar='Source months are nested in October–September fiscal years. FYTD is preserved. Release dates differ from observations.',
        definitions='Counting across drug categories and the Other Drugs** footnote remain unverified. No aggregation.'))
    for name in (TABLE, ISSUES, DICTIONARY):
        manifest['files'][name] = digest((directory / name).read_bytes())
    save_json(directory / 'manifest.json', manifest)
    print('Verified reconstructed records:', summary, flags, overlaps)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
