"""Collect the two Puerto Rico age-and-sex products listed for 2020-based vintages."""
import argparse
import csv
from datetime import UTC, datetime
import io
import json
from pathlib import Path
import re
import subprocess
import time

from census_population import BASE, CREDIT, MANIFEST, ROOT, ROW, SNAPSHOTS, SOURCE, USER_AGENT
from census_population import digest, download, policies, save_json, screen

YEARS = range(2021, 2026)
PRODUCTS = {'agesex': 2021, 'syasex': 2023}


def collect(label, end_month):
    """Preserve both distinct age products, rather than deriving one from the other."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label) and end_month == '2025-12'
    directory = SNAPSHOTS / label / ROW
    manifest = directory / MANIFEST
    inventory = json.loads(manifest.read_text())
    notices, rules = policies(any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}')))
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    started = time.monotonic()
    for year in YEARS:
        for product, first_year in PRODUCTS.items():
            if year < first_year:
                continue
            name = f'cc-est{year}-{product}-72.csv'
            path = directory / name
            if name in inventory['files']:
                assert digest(path.read_bytes()) == inventory['files'][name]
                continue
            assert not path.exists()
            address = f'{BASE}2020-{year}/counties/asrh/{name}'
            assert rules.can_fetch(USER_AGENT, address)
            body = download(address)
            retrieved = datetime.now(UTC).isoformat()
            screen(body)
            records = csv.reader(io.StringIO(body.decode('latin1'), newline=''))
            headings = next(records)
            assert len({'MUNICIPIO', 'COUNTY'}.intersection(headings)) == 1 and 'YEAR' in headings, headings[:10]
            path.write_bytes(body)
            sidecar = directory / (name + '.sidecar.json')
            save_json(sidecar, dict(source_row=2, source_name=SOURCE, source_address=address,
                request='GET; no query', retrieved_utc=retrieved, sha256=digest(body), file_name=name,
                file_bytes=len(body), release=f'Vintage {year}', status_in_source='not stated',
                terms_file=notices, native_geography='Puerto Rico municipio', native_time_step='annual and estimates base',
                coverage_start='2020-04-01', coverage_end=f'{year}-07-01',
                collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=revision), snapshot=label,
                manual_steps='none', notes=CREDIT+' Estimates by age and sex. No race attribution.'))
            inventory['files'][name] = digest(body)
            inventory['files'][sidecar.name] = digest(sidecar.read_bytes())
            save_json(manifest, inventory)
            print(f'{time.monotonic()-started:.1f}s {name}: {len(body)} bytes', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
