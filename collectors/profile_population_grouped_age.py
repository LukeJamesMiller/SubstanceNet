"""Check the saved Census county and municipio grouped-age series locally."""
import argparse
from collections import Counter
import csv
import json
import re

from census_population import MANIFEST, ROW, SNAPSHOTS, county_codes, digest, save_json
from census_population_grouped_age import INVENTORY

PROFILE = 'grouped-age-coverage.json'
NUMERIC = re.compile(r'\d+(?:\.\d+)?')


def inspect(path, year, roster):
    """Count source keys, date codes and nonnumeric cells; never change an identifier in storage."""
    markers = Counter()
    observed = set()
    codes = set()
    dates = set()
    municipio = path.name.startswith('PRM')
    with path.open(encoding='latin1', newline='') as stream:
        records = csv.reader(stream)
        columns = next(records)
        offset = columns.index('POPESTIMATE')
        assert columns[offset-1] == 'YEAR' and len(set(columns)) == len(columns) == offset+90
        assert columns[-3:] == ['MEDIAN_AGE_TOT','MEDIAN_AGE_MALE','MEDIAN_AGE_FEM']
        for record in records:
            assert len(record) == len(columns) and record[0] in ('050','50')
            state,county = ('72',record[1]) if municipio else record[1:3]
            assert re.fullmatch(r'\d{1,2}',state) and re.fullmatch(r'\d{1,3}',county)
            identifier = state.zfill(2)+county.zfill(3)  # Roster lookup only.
            date = int(record[offset-1])
            key = (identifier,date)
            assert key not in observed
            observed.add(key)
            codes.add(identifier)
            dates.add(date)
            for text in record[offset:]:
                if not NUMERIC.fullmatch(text):
                    markers[text] += 1
    assert dates == set(range(1,max(dates)+1)) and len(observed) == len(codes)*len(dates)
    states = sorted({identifier[:2] for identifier in codes})
    if year > 2020:
        assert len(states) == 51 and max(dates) == year-2020+2
    elif municipio:
        assert len(codes) == 78 and max(dates) == 13
    else:
        assert states == [path.stem[-2:]] and max(dates) == (12 if year == 2019 else 14)
    return dict(records=len(observed),counties_or_municipios=len(codes),state_codes=states,date_codes=sorted(dates),
                nonnumeric_cells=markers,unmatched_codes=sorted(codes-roster),units='87 counts in persons and 3 median ages in years')


def profile(label):
    """Validate each grouped-age file and index the results without contacting the publisher."""
    directory = SNAPSHOTS/label/ROW
    results = {}
    for listing in json.loads(INVENTORY.read_text()):
        year = listing['year']
        roster = county_codes(SNAPSHOTS/label/'row_01'/f'all-geocodes-v{year}.xlsx')
        for address in listing['files']:
            name = address.rsplit('/',1)[1]
            results[name] = inspect(directory/name,year,roster)
    save_json(directory/PROFILE,results)
    metadata = json.loads((directory/MANIFEST).read_text())
    metadata['files'][PROFILE] = digest((directory/PROFILE).read_bytes())
    save_json(directory/MANIFEST,metadata)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    profile(parser.parse_args().snapshot)
