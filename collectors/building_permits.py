"""Collect the inventoried annual Census Building Permits Survey flat files."""
import argparse
from datetime import date, datetime, timezone
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time

from building_permit_notes import attach
from census_gazetteer import ROOT, SNAPSHOTS, EVIDENCE, POLICIES, digest, download, policy_section, save_json

YEARS = range(2015, 2026)
ISLAND = 'https://www2.census.gov/econ/bps/Island%20Areas/{}islandareas.txt'
METRO = 'https://www2.census.gov/econ/bps/Island%20Areas/2024puertoricoCBSA.txt'
ADDRESS = 'https://www2.census.gov/econ/bps/County/co{}a.txt'
SOURCE = 'Census Building Permits Survey'
PROGRAM = 'collectors/building_permits.py'
ROW = 'row_42'


def collect(label, end_month):
    """Take a new snapshot from the inventoried editions, including the predecessor."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label)
    end = date.fromisoformat(end_month + '-01')
    assert 2017 <= end.year <= max(YEARS) and end.month == 12, 'Requires verified year-end inventory'
    destination = SNAPSHOTS / label / ROW
    if destination.exists():
        raise FileExistsError(destination)
    update = any(SNAPSHOTS.glob('*/row_42/manifest.json'))
    terms = []
    for name, address in POLICIES.items():
        path = EVIDENCE / name
        saved = (ROOT / path).read_bytes()
        if update and policy_section(download(address)) != policy_section(saved):
            raise RuntimeError(f'Changed terms at {address}; skipped before downloading data.')
        terms.append(dict(path=str(path), sha256=digest(saved), accepted=False))
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    destination.parent.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staging = Path(temporary) / ROW
        staging.mkdir()
        manifest = {}
        inventory = [(year, ADDRESS.format(year), 'county') for year in YEARS]
        inventory.extend((year, ISLAND.format(year), 'Island Areas; see native area fields') for year in YEARS if year >= 2022)
        inventory.append((2024, METRO, 'Puerto Rico core based statistical area'))
        for year, address, geography in inventory:
            if year > end.year:
                continue
            name = address.rsplit('/', 1)[1]
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            lines = body.splitlines()
            assert len(lines) >= 4 and b'<html' not in body.lower() and str(year).encode() in body
            if geography == 'county':
                assert len(lines) > 2900 and b'Autauga' in body[:1000]
            (staging / name).write_bytes(body)
            sidecar = staging / (name + '.sidecar.json')
            save_json(sidecar, dict(source_row=42, source_name=SOURCE, source_address=address,
                request='GET; no query or form', retrieved_utc=retrieved, sha256=digest(body), file_name=name,
                file_bytes=len(body), release=str(year), status_in_source='final annual' if geography == 'county' else 'annual; status not stated', terms_file=terms,
                native_geography=geography, native_time_step='annual', coverage_start=str(year),
                coverage_end=str(year), collector=dict(path=PROGRAM, commit=revision), snapshot=label,
                manual_steps='none', notes=f'Source: U.S. Census Bureau, Building Permits Survey, {year} annual file. No endorsement implied.'))
            manifest[name] = digest(body)
            manifest[sidecar.name] = digest(sidecar.read_bytes())
            print(f'{time.monotonic()-start:.1f}s: {year}, {len(body)} bytes', flush=True)
            time.sleep(1)
        save_json(staging / 'manifest.json', dict(snapshot=label, end_month=end_month,
            snapshot_date=datetime.now(timezone.utc).date().isoformat(), files=manifest))
        staging.rename(destination)
    attach(label, end_month)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
