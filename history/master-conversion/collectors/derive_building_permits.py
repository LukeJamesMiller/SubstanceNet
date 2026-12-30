"""Reshape and verify the Census Building Permits Survey annual files."""
import argparse
import csv
import gzip
import io
import json
import re
from collections import Counter
from pathlib import Path

from census_gazetteer import digest, save_json, SNAPSHOTS
from check_gazetteer_codes import county_codes
from derive_gazetteer import LONG_HEADER

ROW = 'row_42'
TABLE = 'permits.csv.gz'
DICTIONARY = 'variables.json'
ISSUES = 'issues.json'
LAYOUT = 'https://www2.census.gov/econ/bps/Documentation/cntyasc.pdf'
COUNTY = ('Survey Date', 'FIPS State code', 'FIPS County Code', 'Census region code (1-4)', 'Census division code (1-9)', 'Alpha Geographic (County) Name')
CBSA = ('Survey Date', 'CSA Code', 'CBSA Code', 'HHEADER', 'CBSA Name')
MEASURES = ('Bldgs', 'Units', 'Value')
GROUPS = ('1-unit', '2-units', '3-4 units', '5+ units')
BLOCKS = ('Estimates with Imputation', 'Reported Only')


def parse(path):
    """Read source labels and untrimmed cells. Ignore only physical spacer lines."""
    with path.open(newline='', encoding='utf-8') as stream:
        reader = csv.reader(stream)
        first, second = next(reader), next(reader)
        records = [record for record in reader if record and record != [' ']]
    metro = 'CBSA' in path.name
    labels = CBSA if metro else COUNTY
    columns = list(labels)
    assert first[:3] == (['Survey', 'CSA', 'CBSA'] if metro else ['Survey', 'FIPS', 'FIPS'])
    assert len(records) >= 10 and len(second) == len(labels) + 24
    definitions = {name: dict(definition=name, unit='identifier or label') for name in labels}
    for block in BLOCKS:
        for group in GROUPS:
            for measure in MEASURES:
                position = len(columns)
                assert second[position].strip() == measure
                if measure == 'Bldgs':
                    # Some headings sit one column to the right of the first measurement.
                    assert group.replace(' ', '') in ''.join(first[position:position + 2]).replace(' ', '')
                name = f'{block}: {group}: {measure}'
                columns.append(name)
                description = 'includes only reported data for respondents.' if block == 'Reported Only' else 'includes reported data for monthly respondents and imputed data for nonrespondents.'
                unit = {'Bldgs':'buildings', 'Units':'housing units', 'Value':'valuation; scale not stated in layout'}[measure]
                definitions[name] = dict(definition=description, unit=unit)
    return metro, columns, definitions, records


def derive(label):
    """Record all cells, compare a reverse pivot and check codes against same-year rosters."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / 'manifest.json').read_text())
    inputs = sorted(directory.glob('*.txt'))
    issue_list = {}
    variables = {}
    hashes = {}
    with (directory / TABLE).open('wb') as output, gzip.GzipFile(filename='', fileobj=output, mode='wb', mtime=0) as zipped, io.TextIOWrapper(zipped, newline='', encoding='utf-8') as text:
        writer = csv.writer(text)
        writer.writerow((*LONG_HEADER, 'input_file', 'source_record'))
        for path in inputs:
            metro, columns, definitions, records = parse(path)
            variables.update(definitions)
            hashes[path.name] = digest(path.read_bytes())
            assert hashes[path.name] == manifest['files'][path.name]
            year = json.loads((directory / (path.name + '.sidecar.json')).read_text())['release']
            roster = county_codes(directory.parent / 'row_01' / f'all-geocodes-v{year}.xlsx')
            exceptions = []
            flags = Counter()
            seen = Counter()
            differing_blocks = 0
            for position, record in enumerate(records, 1):
                assert len(record) == len(columns) and record[0] == (year + '99' if metro else year)
                identifier = record[2] if metro else record[1] + record[2]
                assert re.fullmatch(r'\d{5}', identifier)
                seen[identifier] += 1
                geography = 'core based statistical area' if metro else 'county'
                if not metro and (record[2] == '000' or record[1] == '78'):
                    geography = 'permit reporting area'
                if not metro and identifier not in roster:
                    exceptions.append(identifier)
                differing_blocks += record[-24:-12] != record[-12:]
                for index, (name, value) in enumerate(zip(columns, record, strict=True)):
                    numeric = index >= len(columns) - 24
                    assert not numeric or value.isdigit()
                    flag = 'observed' if value.strip() else 'missing_in_source'
                    flags[flag] += 1
                    writer.writerow((geography, identifier, 'not stated', year+'-01-01', year+'-12-31', name, value, value if numeric else '', flag, year, path.name, position))
            issue_list[path.name] = dict(records=len(records), repeated_identifiers={code: count for code, count in seen.items() if count > 1}, flags=flags, outside_observation_year_roster=exceptions, differing_imputation_and_reported_blocks=differing_blocks)
    with gzip.open(directory / TABLE, 'rt', newline='', encoding='utf-8') as text:
        reader = csv.DictReader(text)
        for path in inputs:
            metro, columns, definitions, records = parse(path)
            for position, record in enumerate(records, 1):
                reconstructed = []
                for name in columns:
                    cell = next(reader)
                    assert cell['variable'] == name and name in variables and cell['input_file'] == path.name and cell['source_record'] == str(position)
                    reconstructed.append(cell['value_as_published'])
                assert reconstructed == record
        assert next(reader, None) is None
    save_json(directory / DICTIONARY, dict(county_layout=LAYOUT, variables=variables, notes='CBSA identification fields are named by the file header. Valuation scales have not been harmonized.'))
    save_json(directory / ISSUES, dict(files=issue_list, input_sha256=hashes, notes='The comparison uses the observation-year roster, not a verified boundary vintage. Some codes name balances of states, combined islands or a whole territory. No coverage was inferred for absent counties. The estimates and reported-only blocks are separate measures.'))
    for filename in (DICTIONARY, ISSUES, TABLE):
        manifest['files'][filename] = digest((directory / filename).read_bytes())
    save_json(directory / 'manifest.json', manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
