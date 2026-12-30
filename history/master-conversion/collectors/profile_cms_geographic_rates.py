"""Count native geographic records and missing measure strings without interpreting them."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

from cms_geographic_rates import PRODUCTS, SNAPSHOTS, digest, save_json

GEOGRAPHY_FIELDS = {16: ('Prscrbr_Geo_Lvl','Prscrbr_Geo_Cd',7),17: ('Geo_Lvl','Geo_Cd',5)}
PROFILE = 'geographic-coverage.json'


def profile(number,label):
    """Count the whole CSV and check file hashes before reading published fields as text."""
    directory = SNAPSHOTS/label/f'row_{number}'
    manifest = json.loads((directory/'manifest.json').read_bytes())
    source, = directory.glob('*.csv')
    checksum = digest(source.read_bytes())
    assert checksum==manifest['files'][source.name]
    level_field,code_field,first_measure = GEOGRAPHY_FIELDS[number]
    counts = defaultdict(Counter)
    codes = defaultdict(set)
    blanks = Counter()
    with source.open(encoding='utf-8-sig',newline='') as stream:
        reader = csv.DictReader(stream)
        measures = reader.fieldnames[first_measure:]
        for record in reader:
            level, year = record[level_field],record['Year']
            counts[year][level] += 1
            if level=='County':
                codes[year].add(record[code_field])
            for field in measures:
                if not record[field].strip():
                    blanks[field] += 1
    by_year = {year:sum(totals.values()) for year,totals in counts.items()}
    assert by_year==manifest['rows_by_year']
    save_json(directory/PROFILE,dict(original=source.name,sha256=checksum,records_by_year_and_level=counts,
        distinct_published_county_codes={year:len(values) for year,values in codes.items()},empty_or_space_only_measure_counts=blanks,
        note='Blank measures include unavailable changes and may include suppression. No zero or reason assigned.'))
    manifest['files'][PROFILE] = digest((directory/PROFILE).read_bytes())
    save_json(directory/'manifest.json',manifest)
    print(number,sum(by_year.values()),sorted(codes),counts['2024'],sum(blanks.values()))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('row',type=int,choices=PRODUCTS)
    parser.add_argument('snapshot')
    arguments = parser.parse_args()
    profile(arguments.row,arguments.snapshot)
