"""Reshape CBP's two monthly measures without pooling releases or assigning counties."""
import argparse
import calendar
from collections import Counter
import csv
from decimal import Decimal
import gzip
import io
import json

from cbp_seizures import SNAPSHOTS, ROW, digest, periods, save_json

DIMENSIONS = ['FY', 'Month (abbv)', 'Component', 'Region', 'Land Filter', 'Area of Responsibility', 'Drug Type']
MEASURES = {'Count of Event': 'events', 'Sum Qty (lbs)': 'pounds'}
FIELDS = ['geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable',
          'value_as_published', 'value', 'value_flag', 'source_release', 'source_file', 'source_row'] + DIMENSIONS
TABLE = 'monthly-measures.csv.gz'
ISSUES = 'issues.json'
DICTIONARY = 'variable-dictionary.json'
HISTORICAL_TABLE = 'historical-monthly-measures.csv.gz'
HISTORICAL_ISSUES = 'historical-issues.json'
HISTORICAL = ('nationwide-drugs-fy19-fy22.csv', 'nationwide-drugs-fy20-fy23.csv')
PDF = 'nationwide-drug-seizures-data-dictionary.pdf'
DEFINITIONS = {'Count of Event': 'The number of seizure events by drug type',
               'Sum Qty (lbs)': 'The amount of drugs seized in pounds (lbs)'}
TYPES = {'Office of Field Operations': 'field_office', 'U.S. Border Patrol': 'sector'}


def derive(label, historical=False):
    """Retain the exact dimensional labels, measure text and row order in each edition."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / 'manifest.json').read_text())
    inputs = {}
    flags = Counter()
    summary = {}
    table = HISTORICAL_TABLE if historical else TABLE
    issues = HISTORICAL_ISSUES if historical else ISSUES
    with (directory / table).open('wb') as binary, gzip.GzipFile(filename='', fileobj=binary, mode='wb', mtime=0) as zipped, io.TextIOWrapper(zipped, newline='', encoding='utf-8') as text:
        writer = csv.writer(text)
        writer.writerow(FIELDS)
        for path in sorted(directory.glob('*.csv')):
            if (path.name in HISTORICAL) != historical:
                continue
            inputs[path.name] = digest(path.read_bytes())
            assert inputs[path.name] == manifest['files'][path.name]
            sidecar = json.loads(path.with_suffix('.csv.sidecar.json').read_text())
            distinct = set()
            monthly = set()
            records = set()
            with path.open(encoding='utf-8-sig', newline='') as stream:
                reader = csv.DictReader(stream)
                assert reader.fieldnames == DIMENSIONS + list(MEASURES)
                for position, row in enumerate(reader, 1):
                    dimensions = tuple(row[name] for name in DIMENSIONS)
                    assert dimensions not in records
                    records.add(dimensions)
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

    # Compare each ordered pair of measures to the next original CSV record.
    with gzip.open(directory / table, 'rt', encoding='utf-8', newline='') as text:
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
    if historical:
        assert set(inputs) == set(HISTORICAL)
        assert [summary[name]['records'] for name in HISTORICAL] == [10092, 9924]
        assert all(summary[name]['months'] == 48 for name in HISTORICAL)
    assert inputs
    dictionary = {}
    for measure, unit in MEASURES.items():
        dictionary[measure] = dict(source_name=measure, definition=DEFINITIONS[measure], unit=unit,
            note='Definition from the CBP Nationwide Drug Seizures Data Dictionary, page 2.')
    save_json(directory / DICTIONARY, dictionary)
    save_json(directory / issues, dict(inputs=inputs, editions=summary, flags=flags,
        markers='All measures numeric; no printed suppression. Absent combinations are not zero.',
        geography='Area names identify offices and sectors. No county attribution or boundary vintage assigned.',
        calendar='Source months are nested in October–September fiscal years. FYTD is preserved. Release dates differ from observations.',
        definitions='Counting across drug categories and the Other Drugs** footnote remain unverified. No aggregation.'))
    for name in (table, issues, DICTIONARY):
        manifest['files'][name] = digest((directory / name).read_bytes())
    save_json(directory / 'manifest.json', manifest)
    print('Verified reconstructed records:', summary, flags)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('--historical', action='store_true', help='Parse the two Q-014 handoff CSVs only.')
    arguments = parser.parse_args()
    derive(arguments.snapshot, arguments.historical)
