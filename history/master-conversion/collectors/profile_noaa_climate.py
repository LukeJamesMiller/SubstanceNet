"""Profile fixed-width NOAA county climate originals without translating the native county IDs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from noaa_county_climate import ELEMENTS, ROW, SNAPSHOTS, digest, save_json, screen

WIDTH = 7
MONTH_OFFSET = 11
ROW_SIZE = 98
DECIMAL = re.compile(rb' *-?[0-9]+\.[0-9]{2}')
PROFILE = 'bulk-coverage.json'


def profile(label, destination=None, product_filter=None):
    """Check every key and month field. Count source missing markers separately from suppression."""
    dest = destination if destination is not None else SNAPSHOTS / label / ROW
    manifest = dest/'manifest.json'
    metadata = json.loads(manifest.read_text())
    first_year = 2017
    end_year = int(metadata['end_month'][:4])
    crosswalk = (dest/'county-to-climdivs.txt').read_text().split('POSTAL_FIPS_ID NCDC_FIPS_ID CLIMDIV_ID')[1]
    mapped = {line.split()[1] for line in crosswalk.splitlines() if line.strip()}
    output = dest/PROFILE
    results = json.loads(output.read_text()) if product_filter and output.exists() else {}
    processed = set()
    for path in sorted(dest.glob('climdiv-*')):
        if path.name.endswith('.json'):
            continue
        product = path.name.split('-')[1]
        if product_filter and product != product_filter:
            continue
        processed.add(product)
        marker = b'-9.99' if product == 'pcpncy' else b'-99.99'
        seen = set()
        counties = set()
        by_year = Counter()
        missing = Counter()
        undocumented = Counter()
        first = None
        last = None
        original = path.read_bytes()
        assert digest(original) == metadata['files'][path.name]
        for line in original.splitlines():
            assert len(line) == ROW_SIZE and line[95:] == b'   ' and line[:11].isdigit()
            assert line[5:7].decode() == ELEMENTS[product]
            county = line[:5].decode()
            year = int(line[7:11])
            assert (county,year) not in seen
            seen.add((county,year))
            counties.add(county)
            by_year[year] += 1
            for month in range(1,13):
                offset = MONTH_OFFSET + WIDTH*(month-1)
                field = line[offset:offset+WIDTH]
                assert DECIMAL.fullmatch(field), (county,year,month,field)
                if field.strip() == marker:
                    missing[year] += 1
                elif product != 'pcpncy' and field.strip() == b'-99.90':
                    undocumented[year] += 1
                else:
                    period = year*100 + month
                    first = period if first is None else min(first,period)
                    last = period if last is None else max(last,period)
        scope = range(first_year,end_year+1)
        assert all(by_year[year] > 0 for year in scope)
        result = dict(sha256=digest(original),county_years=len(seen),distinct_county_codes=len(counties),
            first_nonmarker_month=first,last_nonmarker_month=last,
            undocumented_temperature_minus_99_90_by_year=dict(sorted(undocumented.items())),rows_by_year=dict(sorted(by_year.items())),
            missing_marker=marker.decode(),missing_by_year=dict(sorted(missing.items())),
            in_scope_county_months=sum(by_year[year]*12 for year in scope),
            in_scope_missing=sum(missing[year] for year in scope),explicit_suppression_markers=0,
            native_codes_without_crosswalk=sorted(counties-mapped),crosswalk_codes_absent=sorted(mapped-counties))
        results[path.name] = result
        print(product,len(seen),len(counties),first,last,result['in_scope_county_months'],result['in_scope_missing'],len(counties-mapped),flush=True)
    assert processed and (not product_filter or processed == {product_filter})
    save_json(output,results)
    screen(output.read_bytes())
    metadata['files'][PROFILE] = digest(output.read_bytes())
    save_json(manifest,metadata)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('--destination', type=Path, help='Use a prepared output directory instead of the checkout snapshot.')
    parser.add_argument('--product', choices=ELEMENTS, help='Update only this product in the coverage profile.')
    arguments = parser.parse_args()
    profile(arguments.snapshot, arguments.destination, arguments.product)
