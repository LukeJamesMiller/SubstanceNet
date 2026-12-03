"""Collect national county reference files from the Census bulk file routes."""
import argparse
from datetime import date, datetime, timezone
import io
import json
from pathlib import Path
import re
import subprocess
import time
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, POLICIES, digest, download, policy_section, save_json

SOURCE = 'Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk'
HOST = 'https://www2.census.gov/'
ANNUAL = 'programs-surveys/popest/geographies/{year}/all-geocodes-v{year}.xlsx'
REFERENCE = 'geo/docs/reference/'
DECENNIAL = {2010: 'codes/files/national_county.txt', 2020: 'codes2020/national_county2020.txt'}
CROSSWALK = 'ct_change/ct_cou_to_cousub_crosswalk.'
EVIDENCE = Path('access_test/row_01/evidence')
MANIFEST = 'manifest.json'
PROGRAM = 'collectors/census_county_geography.py'


def inventory(last_year):
    """Yield the national file products, including the preceding vintages."""
    for year in range(2015, last_year + 1):
        yield HOST + ANNUAL.format(year=year), str(year), 'multiple administrative levels', 'annual vintage', year, year
    for year, suffix in DECENNIAL.items():
        if year <= last_year:
            yield HOST + REFERENCE + suffix, str(year), 'county', 'decennial vintage', year, year
    for start, end in [(2011, 2013), (2014, 2020)] + [(year, year) for year in range(2021, last_year + 1)]:
        release = str(end) if start == end else f'{start}_{end}'
        yield HOST + REFERENCE + f'bndrychange/national_gcn_{release}.txt', release, 'multiple administrative levels', 'dated change', start, end
    if last_year >= 2022:
        for extension in ('txt', 'xlsx'):
            yield HOST + REFERENCE + CROSSWALK + extension, 'Connecticut county transition', 'county subdivision', 'one transition', 2022, 2022


def change_years(body):
    """Read the effective years, which can precede the years in the filename."""
    lines = body.splitlines()
    assert lines[0].split(b'|')[5] in (b'Effective_Year', b'Effective Year')
    years = [int(line.split(b'|')[5]) for line in lines[1:]]
    return min(years), max(years)


def collect(label, end_month):
    """Checkpoint original files individually. A retry verifies and resumes a partial source."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    last = date.fromisoformat(end_month + '-01')
    assert last.month == 12 and 2017 <= last.year <= 2025
    directory = SNAPSHOTS / label / 'row_01'
    manifest_path = directory / MANIFEST
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {'snapshot': label, 'end_month': end_month, 'snapshot_date': datetime.now(timezone.utc).date().isoformat(), 'files': {}}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        assert manifest['end_month'] == end_month and manifest['snapshot'] == label
        for name, checksum in manifest['files'].items():
            assert digest((directory / name).read_bytes()) == checksum
    update = any(path.parent != directory for path in SNAPSHOTS.glob('*/row_01/manifest.json'))
    terms = []
    for name, address in POLICIES.items():
        path = EVIDENCE / name
        original = (ROOT / path).read_bytes()
        if update and policy_section(download(address)) != policy_section(original):
            raise RuntimeError(f'Changed policy at {address}; skipped source.')
        terms.append({'path': str(path), 'sha256': digest(original), 'accepted': False})
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    start_time = time.monotonic()
    for address, release, geography, step, first, last_period in inventory(last.year):
        name = address.rsplit('/', 1)[1]
        if name in manifest['files']:
            continue
        print(f'{time.monotonic()-start_time:.1f}s GET {address}', flush=True)
        body = download(address)
        retrieved = datetime.now(timezone.utc).isoformat()
        if name.endswith('.xlsx'):
            with ZipFile(io.BytesIO(body)) as archive:
                assert archive.testzip() is None and 'xl/workbook.xml' in archive.namelist()
        else:
            assert len(body.splitlines()) > 10 and b'<html' not in body[:4096].lower()
        if name.startswith('national_gcn_'):
            first, last_period = change_years(body)
        metadata = dict(source_row=1, source_name=SOURCE, source_address=address, request='GET; no query or form',
                        retrieved_utc=retrieved, sha256=digest(body), file_name=name, file_bytes=len(body), release=release,
                        status_in_source='not stated', terms_file=terms, native_geography=geography, native_time_step=step,
                        coverage_start=str(first), coverage_end=str(last_period), collector={'path': PROGRAM, 'commit': commit},
                        snapshot=label, manual_steps='none', notes='Source: U.S. Census Bureau. Years are reference periods, not posting dates.')
        (directory / name).write_bytes(body)
        sidecar = directory / (name + '.sidecar.json')
        save_json(sidecar, metadata)
        manifest['files'][name] = digest(body)
        manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest_path, manifest)
        time.sleep(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
