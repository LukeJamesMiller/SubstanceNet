"""Compare coded endpoints with available Census lists for the survey end year, not an assumed vintage."""
import argparse
from collections import Counter
import csv
import gzip
import json

from acs_commuting import ROW
from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_commuting import MANIFEST, SCHEMAS

ROSTERS = 'row_01'
OUTPUT = 'endpoint-comparison.json'


def compare(label):
    """List exceptions by endpoint without changing identifiers or excluding flows."""
    directory = SNAPSHOTS / label / ROW
    reference = directory.parent / ROSTERS
    manifest = json.loads((directory / MANIFEST).read_text())
    results = {}
    for path in sorted(directory.glob('*_table1.csv.gz')) + sorted(directory.glob('*_table2.csv.gz')):
        year = path.name[:4]
        roster = set()
        lookup = reference / f'annual-geographies-{year}.csv.gz'
        if year == '2010':
            lookup = reference / 'national_county.txt'
            with lookup.open(encoding='latin1', newline='') as stream:
                for record in csv.reader(stream):
                    roster.add(record[1]+record[2])
        elif lookup.exists():
            with gzip.open(lookup, 'rt', newline='') as stream:
                for record in csv.DictReader(stream):
                    if record['geo_type'] == 'county':
                        roster.add(record['geo_code'])
        else:
            results[path.name] = 'No matching reference for survey end year.'
            continue
        assert len(roster) > 3100
        exceptions = {'residence': Counter(), 'workplace': Counter()}
        with gzip.open(path, 'rt', newline='') as stream:
            for record in csv.DictReader(stream):
                if record['variable'] != 'workers':
                    continue
                home = record['A'] + record['B']
                if home not in roster:
                    exceptions['residence'][home] += 1
                if record['geo_type'] == 'county_pair':
                    state, county = SCHEMAS[year][1]
                    # The workplace field is three characters. Map only for the diagnostic comparison.
                    assert len(record[state]) == 3 and record[state].startswith('0')
                    work = record[state][1:] + record[county]
                    if work not in roster:
                        exceptions['workplace'][work] += 1
        results[path.name] = dict(reference=lookup.name, reference_sha256=digest(lookup.read_bytes()),
            long_table_sha256=manifest['files'][path.name], exception_record_counts=exceptions)
    save_json(directory / OUTPUT, results)
    manifest['files'][OUTPUT] = digest((directory / OUTPUT).read_bytes())
    save_json(directory / MANIFEST, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    compare(parser.parse_args().snapshot)
