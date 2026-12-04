"""Verify the Puerto Rico municipio age and sex files locally, retaining source codes."""
import argparse
import csv
import json
import re
from collections import Counter

from census_population import MANIFEST, ROW, SNAPSHOTS, county_codes, digest, save_json
from census_population_municipio_ages import PRODUCTS, YEARS

PROFILE = 'municipio-age-sex-coverage.json'


def inspect(path, product, year, reference):
    """Check the municipio, date and age grid independently for this source file."""
    encoding = 'latin1' if product == 'agesex' else 'utf-8-sig'
    keys = set()
    identifiers = set()
    dates = set()
    ages = set()
    markers = Counter()
    with path.open(encoding=encoding, newline='') as stream:
        records = csv.DictReader(stream)
        headings = records.fieldnames
        identifier_field = 'COUNTY' if 'COUNTY' in headings else 'MUNICIPIO'
        measures = headings[4:] if product == 'agesex' else headings[7:]
        assert len(set(headings)) == len(headings)
        for record in records:
            assert None not in record and None not in record.values() and record['SUMLEV'] in ('050', '50')
            code = record[identifier_field]
            assert re.fullmatch(r'\d{1,3}', code) and record.get('STATE', '72') == '72'
            identifiers.add('72' + code.zfill(3))  # Roster comparison only; preserve published codes.
            date = int(record['YEAR'])
            age = record.get('AGE', 'grouped columns')
            key = (code, date, age)
            assert key not in keys
            keys.add(key)
            dates.add(date)
            ages.add(age)
            for field in measures:
                if not re.fullmatch(r'\d+(?:\.\d+)?', record[field]):
                    markers[record[field]] += 1
    assert len(identifiers) == 78 and dates == set(range(1, year-2020+3))
    if product == 'syasex':
        assert ages == set(map(str, range(86)))
    assert len(keys) == len(identifiers)*len(dates)*len(ages)
    return dict(records=len(keys), municipalities=len(identifiers), date_codes=sorted(dates),
                distinct_age_codes=len(ages) if product == 'syasex' else 'age groups in columns',
                identifier_field=identifier_field, unmatched_codes=sorted(identifiers-reference),
                units='persons except median ages in years', measure_fields=measures, nonnumeric_cells=markers)


def profile(label):
    """Add the verification evidence to the incomplete source snapshot."""
    directory = SNAPSHOTS/label/ROW
    manifest = directory/MANIFEST
    metadata = json.loads(manifest.read_text())
    results = {}
    for year in YEARS:
        reference = county_codes(SNAPSHOTS/label/'row_01'/f'all-geocodes-v{year}.xlsx')
        for product, first_year in PRODUCTS.items():
            if year >= first_year:
                name = f'cc-est{year}-{product}-72.csv'
                results[name] = inspect(directory/name, product, year, reference)
    save_json(directory/PROFILE, results)
    metadata['files'][PROFILE] = digest((directory/PROFILE).read_bytes())
    save_json(manifest, metadata)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    profile(parser.parse_args().snapshot)
