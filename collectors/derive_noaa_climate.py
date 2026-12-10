"""Reshape NOAA's fixed-width county series and reconstruct each original from its monthly table."""
import argparse
from calendar import monthrange
from collections import Counter
from functools import cache
import gzip
import hashlib
import json
from pathlib import Path
from time import monotonic

from noaa_county_climate import ELEMENTS, ROW, SNAPSHOTS, digest, save_json, screen
from profile_noaa_climate import DECIMAL, MONTH_OFFSET, PROFILE, ROW_SIZE, WIDTH

NAMES = {'pcpncy': 'Precipitation', 'tmaxcy': 'Maximum Temperature',
         'tmincy': 'Minimum Temperature', 'tmpccy': 'Average Temperature'}
HEADER = b'geo_type\tgeo_code\tgeo_vintage\tperiod_start\tperiod_end\tvariable\tvalue_as_published\tvalue\tvalue_flag\tsource_release\n'
METHOD = 'County values in nClimDiv were derived from area-weighted averages of grid-point estimates interpolated from station data.'
MANIFEST = 'manifest.json'
DICTIONARY = 'variables.json'
ISSUES = 'monthly-table-issues.json'
MONTHS = range(1, 13)
INTERVAL = 100000


@cache
def period(year, month):
    """Get inclusive calendar boundaries for one source month."""
    prefix = b'%04d-%02d-' % (year, month)
    return prefix+b'01', prefix+b'%02d' % monthrange(year, month)[1]


def classify(cell, product):
    """Keep both documented and unexplained markers out of the numeric climate measures."""
    number = cell.strip()
    if number == (b'-9.99' if product == 'pcpncy' else b'-99.99'):
        return b'', b'missing_in_source'
    if product != 'pcpncy' and number == b'-99.90':
        return b'', b'undocumented_temperature_marker'
    return number, b'modeled_by_source'


def write_months(original, table, product, release):
    """Write all months, including padded fields and markers outside the study period."""
    element = ELEMENTS[product].encode()
    started = monotonic()
    with original.open('rb') as source, table.open('wb') as raw, gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0,compresslevel=5) as output:
        output.write(HEADER)
        for position, line in enumerate(source,1):
            assert len(line) == ROW_SIZE+1 and line.endswith(b'   \n') and line[5:7] == element
            year = int(line[7:11])
            for month in MONTHS:
                offset = MONTH_OFFSET+(month-1)*WIDTH
                cell = line[offset:offset+WIDTH]
                assert DECIMAL.fullmatch(cell)
                number, flag = classify(cell,product)
                first,last = period(year,month)
                output.write(b'\t'.join((b'county',line[:5],b'not stated',first,last,product.encode(),cell,number,flag,release))+b'\n')
            if position % INTERVAL == 0:
                print(product, position, 'county-years written;', int(monotonic()-started), 'seconds',flush=True)


def reconstruct(table, product, release, expected):
    """Read the stored long table; rebuild the annual lines and compare the full byte hash."""
    rebuilt = hashlib.sha256()
    flags = Counter()
    with gzip.open(table,'rb') as source:
        assert next(source) == HEADER
        for position, record in enumerate(source):
            month = position % 12 + 1
            kind,county,vintage,first,last,variable,cell,number,flag,edition = record.rstrip(b'\n').split(b'\t')
            year = int(first[:4])
            assert (first,last) == period(year,month)
            assert kind == b'county' and county.isdigit() and len(county) == 5 and vintage == b'not stated'
            assert variable == product.encode() and edition == release and (number,flag) == classify(cell,product)
            key = county + ELEMENTS[variable.decode()].encode() + first[:4]
            if month == 1:
                annual_key = key
                rebuilt.update(key)
            assert key == annual_key
            rebuilt.update(cell)
            flags[flag.decode()] += 1
            if month == 12:
                rebuilt.update(b'   \n')
    assert month == 12 and rebuilt.hexdigest() == expected
    return flags


def derive(label, destination=None, product_filter=None):
    """Register checked tables, dictionary, flags and input checksums in the source manifest."""
    dest = destination if destination is not None else SNAPSHOTS/label/ROW
    manifest = json.loads((dest/MANIFEST).read_text())
    files = manifest['files']
    profile = json.loads((dest/PROFILE).read_text())
    dictionary = {}
    issues = {'geography':'NOAA identifiers are not Census county GEOIDs. See bulk-coverage.json for crosswalk exceptions.',
              'undocumented_temperature_marker':'Literal -99.90. Not documented as missing. No numeric temperature assigned.',
              'modeled_by_source': METHOD, 'tables':{}}
    if product_filter:
        if (dest/DICTIONARY).exists():
            dictionary = json.loads((dest/DICTIONARY).read_text())
        if (dest/ISSUES).exists():
            issues = json.loads((dest/ISSUES).read_text())
    processed = set()
    for name, evidence in profile.items():
        product = name.split('-')[1]
        if product_filter and product != product_filter:
            continue
        processed.add(product)
        original = dest/name
        sidecar = json.loads((dest/(name+'.sidecar.json')).read_text())
        expected = files[name]
        assert digest(original.read_bytes()) == expected == sidecar['sha256'] == evidence['sha256']
        table = dest/(product+'.tsv.gz')
        release = sidecar['release'].encode()
        write_months(original,table,product,release)
        counts = reconstruct(table,product,release,expected)
        assert sum(counts.values()) == evidence['county_years']*12
        assert counts['suppressed_by_source'] == evidence['explicit_suppression_markers']
        assert counts['missing_in_source'] == sum(evidence['missing_by_year'].values())
        assert counts['undocumented_temperature_marker'] == sum(evidence['undocumented_temperature_minus_99_90_by_year'].values())
        files[table.name] = digest(table.read_bytes())
        screen(table.read_bytes())
        dictionary[product] = dict(source_name=NAMES[product], definition=METHOD, element_code=ELEMENTS[product],
                                   unit='inches' if product=='pcpncy' else 'degrees Fahrenheit',documentation='county-readme.txt')
        issues['tables'][table.name] = dict(source=name, source_sha256=expected, table_sha256=files[table.name], flags=counts,
                                            citation=sidecar['notes'],in_scope_county_months=evidence['in_scope_county_months'])
        print(table.name,table.stat().st_size,counts,flush=True)
    assert processed and (not product_filter or processed == {product_filter})
    for name,content in ((DICTIONARY,dictionary),(ISSUES,issues)):
        save_json(dest/name,content)
        screen((dest/name).read_bytes())
        files[name] = digest((dest/name).read_bytes())
    save_json(dest/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('--destination', type=Path, help='Use a prepared output directory instead of the checkout snapshot.')
    parser.add_argument('--product', choices=ELEMENTS, help='Build only this product and retain other dictionary entries.')
    arguments = parser.parse_args()
    derive(arguments.snapshot, arguments.destination, arguments.product)
