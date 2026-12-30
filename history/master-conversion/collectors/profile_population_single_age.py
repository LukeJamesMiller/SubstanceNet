"""Verify saved county population estimates by single year of age and sex."""
import argparse
from collections import Counter
import csv
import json
import re
import time

from census_population import MANIFEST, ROW, SNAPSHOTS, county_codes, digest, save_json
from census_population_single_age import INVENTORY

PROFILE = 'single-age-coverage.json'
FIELDS = 'SUMLEV STATE COUNTY STNAME CTYNAME YEAR AGE TOT_POP TOT_MALE TOT_FEMALE'.split()
AGE_CODES = set(map(str, range(86)))


def inspect(path, year, roster):
    """Check the complete date and age grid per county, including the open-ended age code."""
    keys = set()
    markers = Counter()
    empty_lines = 0
    identifiers = set()
    state = path.stem[-2:]
    dates = set(map(str, range(1, year - 2020 + 3)))
    with path.open(encoding='utf-8-sig', newline='') as stream:
        records = csv.reader(stream)
        assert next(records) == FIELDS
        for record in records:
            if not record:  # Some originals end with an empty physical line.
                empty_lines += 1
                continue
            assert len(record) == len(FIELDS) and record[:2] == ['050', state]
            assert re.fullmatch('[0-9]{3}', record[2])
            identifier = state + record[2]
            date, age = record[5:7]
            key = (identifier, date, age)
            assert key not in keys and date in dates and age in AGE_CODES
            keys.add(key)
            identifiers.add(identifier)
            for text in record[7:]:
                if not text.isascii() or not text.isdecimal():
                    markers[text] += 1
    assert identifiers and len(keys) == len(identifiers) * len(dates) * len(AGE_CODES)
    state_reference = {identifier for identifier in roster if identifier.startswith(state)}
    return dict(records=len(keys), empty_lines=empty_lines, counties=len(identifiers), date_codes=sorted(dates),
                age_codes=sorted(AGE_CODES, key=int), units='persons', measures=FIELDS[7:],
                nonnumeric_cells=markers, outside_reference=sorted(identifiers - state_reference),
                reference_counties_not_in_file=sorted(state_reference - identifiers))


def profile(label):
    """Validate and register the three domestic vintages locally."""
    directory = SNAPSHOTS / label / ROW
    results = {}
    started = time.monotonic()
    for listing in json.loads(INVENTORY.read_text()):
        year = listing['year']
        roster = county_codes(directory.parent / 'row_01' / f'all-geocodes-v{year}.xlsx')
        assert len(listing['files']) == 51
        for address in listing['files']:
            name = address.rsplit('/', 1)[1]
            results[name] = inspect(directory / name, year, roster)
        print(f'{time.monotonic()-started:.1f}s: verified Vintage {year}', flush=True)
    save_json(directory / PROFILE, results)
    manifest = directory / MANIFEST
    metadata = json.loads(manifest.read_text())
    metadata['files'][PROFILE] = digest((directory / PROFILE).read_bytes())
    save_json(manifest, metadata)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    profile(parser.parse_args().snapshot)
