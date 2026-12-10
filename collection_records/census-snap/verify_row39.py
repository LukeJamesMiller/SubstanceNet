"""Verify saved row 39 coverage and bounded discovery evidence without fetching data."""

import csv
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from probe_row39 import SECRET_PATTERN

WORKSPACE = Path(__file__).resolve().parent
EVIDENCE = WORKSPACE / 'evidence'
REPOSITORY = WORKSPACE.parents[1]
BASE_COMMIT = 'ac84fee5d1795017289522e52dc8952f9883e979'
SNAPSHOT = 'snapshots/first-2025-12/row_39'
STUDY_YEARS = range(2017, 2026)
MISSING_ASSET_STATUSES = {'treemap-2024-head': 404, 'treemap-2025-head': 404}
CREDENTIAL_NAMES = ('GITHUB_TOKEN', 'GH_TOKEN', 'SUBSTANCENET_RELEASE_TOKEN', 'HUD_API_TOKEN', 'OPENAI_API_KEY')


def published_bytes(name):
    """Read immutable snapshot files at the assigned Git revision."""
    return subprocess.check_output(['git', '-C', str(REPOSITORY), 'show', f'{BASE_COMMIT}:{SNAPSHOT}/{name}'])


def verify_snapshot():
    """Verify tracked hashes and count study-period coverage in one native representation."""
    manifest = json.loads(published_bytes('manifest.json'))
    for name, expected in manifest['files'].items():
        assert sha256(published_bytes(name)).hexdigest() == expected, name
    csv_bytes = published_bytes('cntysnap.csv')
    workbook_bytes = published_bytes('cntysnap.xls')
    with_county = []
    records = list(csv.reader(csv_bytes.decode('ascii').splitlines(keepends=True)))
    header = records[3]
    assert header[:3] == ['State FIPS code', 'County FIPS code', 'Name']
    assert len(records) == 3218 and len(header) == 33
    geographic_keys = set()
    for record in records[4:]:
        assert len(record) == len(header)
        assert re.fullmatch(r'\d{1,2}', record[0]) and re.fullmatch(r'\d{1,3}', record[1])
        key = (record[0].zfill(2), record[1].zfill(3))
        assert key not in geographic_keys
        geographic_keys.add(key)
        if key[1] != '000':
            with_county.append(record)
    assert len(with_county) == 3163 and len(geographic_keys) - len(with_county) == 51
    coverage = {}
    for year in STUDY_YEARS:
        period = f'Jul-{year}'
        if period not in header:
            coverage[period] = {'period_column': 'absent'}
            continue
        column = header.index(period)
        flags = Counter()
        for record in with_county:
            cell = record[column]
            if cell == '':
                flags['blank'] += 1
            elif cell == ' -   ':
                flags['literal_dash'] += 1
            else:
                assert re.fullmatch(r'[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+', cell), repr(cell)
                flags['numeric'] += 1
                if cell == '0':
                    flags['numeric_zero_subset'] += 1
        coverage[period] = flags
    return dict(manifest_payloads_ok=len(manifest['files']), original_sizes={'cntysnap.csv': len(csv_bytes),
        'cntysnap.xls': len(workbook_bytes)}, county_template_rows=len(with_county), state_rows=51,
        july_coverage=coverage)


def verify_evidence():
    """Validate receipts, latest published years, and expected non-SNAP routes."""
    statuses = {}
    for receipt_path in sorted(EVIDENCE.glob('*.json')):
        receipt = json.loads(receipt_path.read_text())
        receipt_name = receipt_path.stem
        statuses[receipt_name] = receipt['status']
        assert receipt['status'] == MISSING_ASSET_STATUSES.get(receipt_name, 200)
        if receipt['method'] == 'GET':
            content = (EVIDENCE / receipt['saved']).read_bytes()
            assert len(content) == receipt['bytes'], receipt_name
            assert sha256(content).hexdigest() == receipt['sha256'], receipt_name
        else:
            assert 'saved' not in receipt
    successful_gets = {'model-tables.html', 'file-directory.html', 'treemap.html', 'datasets.html',
        'saipe-2024.html', 'county-layout.txt', 'snap-guidance.html', 'saipe-2024-layout.txt',
        'model-2024-method.html', 'saipe-2024-directory.html', 'saipe-2024-county-directory.html'}
    assert statuses.keys() == successful_gets | MISSING_ASSET_STATUSES.keys()
    layout = (EVIDENCE / 'county-layout.txt').read_text()
    layout_years = list(map(int, re.findall(r'Estimated SNAP recipients by county, July (\d{4})', layout)))
    assert len(layout_years) == 30 and max(layout_years) == 2023
    treemap = (EVIDENCE / 'treemap.html').read_text()
    treemap_years = list(map(int, re.findall(r'<option value="(\d{4})"', treemap)))
    assert sorted(treemap_years) == list(range(2000, 2024))
    directory = (EVIDENCE / 'file-directory.html').read_text(encoding='iso-8859-1')
    same_listed_uploads = re.findall(r'<a href="(cntysnap\.[A-Za-z]+)">[^<]+</a></td><td[^>]*>([^<]+)</td>', directory)
    assert [(name, stamp.strip()) for name, stamp in same_listed_uploads] == [
        ('cntysnap.csv', '2026-01-27 10:47'), ('cntysnap.xls', '2026-01-27 10:47')]
    poverty_layout = (EVIDENCE / 'saipe-2024-layout.txt').read_text()
    assert 'estimates of poverty and income' in poverty_layout and 'SNAP' not in poverty_layout
    county_directory = (EVIDENCE / 'saipe-2024-county-directory.html').read_text(encoding='iso-8859-1')
    assert not re.search(r'<a href="[^"/]*(?:snap|input)[^"/]*"', county_directory, re.I)
    return dict(request_statuses=statuses, latest_layout_july=max(layout_years), latest_treemap_year=max(treemap_years))


def scan_outputs():
    """Check evidence and text work products without disclosing credential strings."""
    candidate_values = []
    for name in CREDENTIAL_NAMES:
        value = os.environ.get(name, '')
        if len(value) >= 8:
            candidate_values.append(value.encode())
    paths = list(EVIDENCE.iterdir())
    paths.extend(path for path in WORKSPACE.iterdir() if path.suffix in ('.py', '.md', '.sh', '.json'))
    for path in paths:
        payload = path.read_bytes()
        assert not SECRET_PATTERN.search(payload), path.name
        assert not any(value in payload for value in candidate_values), path.name
    return len(paths)


if __name__ == '__main__':
    print(json.dumps(dict(snapshot=verify_snapshot(), evidence=verify_evidence(), scanned_files=scan_outputs()), indent=2))
