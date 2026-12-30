"""Summarize the registered QCEW reconstruction receipts and check native area identifiers."""
from collections import Counter
import csv
import gzip
import json
from pathlib import Path

from parse_qcew_area import geography

SNAPSHOT = Path(__file__).resolve().parents[1] / 'snapshots/first-2025-12'
SOURCE = SNAPSHOT / 'row_35'
REFERENCE = SNAPSHOT / 'row_01'
YEARS = range(2017, 2026)


def summarize(year, inventory):
    """Use existing reconstruction checks; do not regenerate or compare data editions."""
    quarters = Counter()
    disclosure = Counter()
    areas = Counter()
    members = set()
    files = sorted(SOURCE.glob(f'{year}-part-*-checks.json'))
    for path in files:
        record = json.loads(path.read_bytes())
        assert not members.intersection(record['members'])
        members.update(record['members'])
        quarters.update(record['quarter_counts'])
        disclosure.update(record['group_codes'])
        areas.update(record['area_counts'])
    assert set(quarters) == set('1234') and len(members) == inventory['csv_members']
    assert sum(quarters.values()) == sum(areas.values())
    if 'group_codes' in inventory:
        assert disclosure == inventory['group_codes'] and quarters == inventory['quarter_counts']
    counties = {code for code in areas if geography(code) == 'county'}
    # Use the observation-year reference for diagnostics only. No BLS vintage is inferred.
    with gzip.open(REFERENCE / f'annual-geographies-{year}.csv.gz', 'rt', newline='') as stream:
        references = {row['geo_code'] for row in csv.DictReader(stream) if row['geo_type'] == 'county'}
    return dict(partitions=len(files), area_csvs=len(members), records=sum(quarters.values()),
                quarter_counts=quarters, group_codes=disclosure, county_format_codes=len(counties),
                county_format_codes_not_in_observation_year_reference=sorted(counties - references))


if __name__ == '__main__':
    archive_checks = json.loads((SOURCE / 'archive-checks.json').read_bytes())
    print(json.dumps({year: summarize(year, archive_checks[str(year)]) for year in YEARS}, indent=2))
