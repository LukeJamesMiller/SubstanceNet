"""Fetch whole Census county adjacency editions. Leave all edge choices to the class."""
import argparse
from datetime import date, datetime, timezone
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time

from census_gazetteer import ROOT, SNAPSHOTS, EVIDENCE, POLICIES, digest, download, policy_section, save_json

YEARS = (2010, 2023, 2024, 2025)
ADDRESS = 'https://www2.census.gov/geo/docs/reference/county_adjacency/county_adjacency{}.txt'
SOURCE = 'Census county adjacency file'
PROGRAM = 'collectors/census_adjacency.py'
ROW = 'row_54'


def collect(label, end_month):
    """Take a new snapshot from the inventoried editions, including the predecessor."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label)
    end = date.fromisoformat(end_month + '-01')
    assert 2017 <= end.year <= max(YEARS) and end.month == 12, 'Requires verified year-end inventory'
    destination = SNAPSHOTS / label / ROW
    if destination.exists():
        raise FileExistsError(destination)
    update = any(SNAPSHOTS.glob('*/row_54/manifest.json'))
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
        for year in YEARS:
            if year > end.year:
                continue
            address = ADDRESS.format(year)
            name = address.rsplit('/', 1)[1]
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            lines = body.splitlines()
            assert len(lines) > 18000 and b'Autauga' in body[:1000] and b'01001' in body[:1000]
            (staging / name).write_bytes(body)
            sidecar = staging / (name + '.sidecar.json')
            save_json(sidecar, dict(source_row=54, source_name=SOURCE, source_address=address,
                request='GET; no query or form', retrieved_utc=retrieved, sha256=digest(body), file_name=name,
                file_bytes=len(body), release=str(year), status_in_source='not stated', terms_file=terms,
                native_geography='county pair', native_time_step='per vintage', coverage_start=str(year),
                coverage_end=str(year), collector=dict(path=PROGRAM, commit=revision), snapshot=label,
                manual_steps='none', notes=f'Source: U.S. Census Bureau, County Adjacency File, {year} vintage.'))
            manifest[name] = digest(body)
            manifest[sidecar.name] = digest(sidecar.read_bytes())
            print(f'{time.monotonic()-start:.1f}s: {year}, {len(body)} bytes', flush=True)
            time.sleep(1)
        save_json(staging / 'manifest.json', dict(snapshot=label, end_month=end_month,
            snapshot_date=datetime.now(timezone.utc).date().isoformat(), files=manifest))
        staging.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
