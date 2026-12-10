"""Validate row 14 closure evidence and saved observations without modifying them."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import csv
import json
import os
import re
import sys

REPO = Path('/home/substancenet/SubstanceNet')
WORKSPACE = Path(__file__).resolve().parent
SOURCE = REPO / 'snapshots/first-2025-12/row_14'
VALIDATOR = 'access_test.row_14.research_20261203T022819Z-35c5d659_76f17483a0d7.validate_q011'
RATE = 'opioid_dispensing_rate'
LEGEND = 'Opioid Dispensing Rate (per 100 persons)'
NAMES = ('FullGeoName', 'STATE_NAME', 'STATE_ABBREV', 'COUNTY_NAME')


def check_archive(path, year, derived=None):
    """Check the public table structure and reconstruct an existing derived output when supplied."""
    body = path.read_bytes()
    assert not validation.guard(body) and validation.ARCHIVE_NOTICE in body
    text = body.decode()
    assert f'U.S. County Opioid Dispensing Rates, {year}' in text
    table = validation.CountyTable()
    table.feed(text)
    table.close()
    assert table.table_count == 1 and (not table.caption or table.caption.endswith(str(year)))
    headings, *records = table.rows
    assert sorted(headings) == sorted(validation.COLUMNS)
    identifiers = set()
    states = set()
    markers = Counter()
    for row in records:
        record = dict(zip(headings, row, strict=True))
        county, state, code, rate = (record[heading] for heading in validation.COLUMNS)
        assert county and validation.STATE_PATTERN.fullmatch(state) and validation.COUNTY_PATTERN.fullmatch(code) and code not in identifiers
        identifiers.add(code)
        states.add(state)
        if not validation.RATE_PATTERN.fullmatch(rate):
            markers[rate] += 1
    assert len(states) == 51 and len(identifiers) > 2800
    if derived is not None:
        with derived.open(newline='') as stream:
            for source, row in zip(records, csv.DictReader(stream), strict=True):
                rebuilt = dict(zip(validation.COLUMNS, [row['county_name'], row['state'], row['geo_code'], row['value_as_published']], strict=True))
                assert source == [rebuilt[heading] for heading in headings]
                assert row['period_start'] == f'{year}-01-01' and row['period_end'] == f'{year}-12-31'
                assert row['value'] == row['value_as_published'] and row['value_flag'] == 'observed'
    metadata = dict(re.findall(r'<meta (?:name|property)="(cdc:last_(?:updated|reviewed|published)|DC.date)" content="([^"]+)', text))
    return {'observations': len(records), 'states_including_dc': len(states), 'identifier_lengths': dict(Counter(map(len, identifiers))),
            'nonnumeric_markers': dict(markers), 'caption': table.caption, 'page_metadata': metadata}


def check_current():
    """Rebuild current county-year source cells and count markers in the checked outputs."""
    records = json.loads((SOURCE / 'county-opioid-dispensing.original.json').read_bytes())['data']
    counts = Counter()
    missing = Counter()
    identifiers = set()
    with (SOURCE / 'county-map-2019-2024.csv').open(newline='') as stream:
        cells = csv.DictReader(stream)
        for source in records:
            assert all(isinstance(value, str) for value in source.values())
            year = source['YEAR']
            code = source['STATE_COUNTY_FIP_U']
            assert re.fullmatch('[0-9]{5}', code) and (code, year) not in identifiers
            identifiers.add((code, year))
            counts[year] += 1
            for variable in (RATE, LEGEND):
                cell = next(cells)
                assert cell['geo_code'] == code and cell['geo_type'] == 'county'
                assert cell['period_start'] == f'{year}-01-01' and cell['period_end'] == f'{year}-12-31'
                assert all(cell[name] == source[name] for name in NAMES) and cell['variable'] == variable
                assert cell['value_as_published'] == source[variable]
                if source[variable] == 'Data unavailable':
                    assert cell['value_flag'] == 'unavailable_by_source' and cell['value'] == ''
                    missing[variable] += 1
                else:
                    assert cell['value_flag'] == 'observed'
                    assert cell['value'] == (source[variable] if variable == RATE else '')
        assert next(cells, None) is None
    assert counts == {str(year): 3144 for year in range(2019, 2025)}
    assert missing == {RATE: 356, LEGEND: 356}
    return {'county_years': dict(counts), 'unavailable': dict(missing), 'derived_cells': 2 * len(records)}


def check():
    """Check scoped integrity plus candidate evidence; do not compare editions."""
    manifest = json.loads((SOURCE / 'manifest.json').read_bytes())['files']
    assert manifest.keys() == {path.name for path in SOURCE.iterdir() if path.name != 'manifest.json'}
    for name, expected_hash in manifest.items():
        assert sha256((SOURCE / name).read_bytes()).hexdigest() == expected_hash
    for receipt_path in sorted(WORKSPACE.glob('*.html.probe.json')):
        receipt = json.loads(receipt_path.read_bytes())
        candidate = receipt_path.with_suffix('').with_suffix('')
        if receipt.get('status') == 200 and not receipt.get('error'):
            body = candidate.read_bytes()
            assert not validation.guard(body)
            assert sha256(body).hexdigest() == receipt['sha256'] and len(body) == receipt['bytes']
    for receipt_path in sorted(SOURCE.glob('*.sidecar.json')):
        receipt = json.loads(receipt_path.read_bytes())
        assert manifest[receipt['file_name']] == receipt['sha256']
        assert (SOURCE / receipt['file_name']).stat().st_size == receipt['file_bytes']
        terms = receipt['terms_file']
        assert sha256((REPO / terms['path']).read_bytes()).hexdigest() == terms['sha256']
    findings = {'manifest_files': len(manifest), 'snapshot_sidecars': len(list(SOURCE.glob('*.sidecar.json'))), 'archives': {}, 'predecessor_candidates': {}}
    for year in (2017, 2018):
        findings['archives'][year] = check_archive(SOURCE / f'county{year}.html', year, SOURCE / f'county{year}.csv')
    for year in (2014, 2015, 2016):
        findings['predecessor_candidates'][year] = check_archive(WORKSPACE / f'county{year}.html', year)
    findings['current'] = check_current()
    print(json.dumps(findings, indent=2))


if __name__ == '__main__':
    os.chdir(REPO)
    sys.path.insert(0, str(REPO))
    validation = import_module(VALIDATOR)
    check()
