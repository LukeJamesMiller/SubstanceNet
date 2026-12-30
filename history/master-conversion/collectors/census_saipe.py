"""Collect national all-geography SAIPE text and workbook editions."""
import argparse
from datetime import date, datetime, timezone
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time

from census_gazetteer import ROOT, SNAPSHOTS, EVIDENCE, POLICIES, digest, download, policy_section, save_json

YEARS = range(2015, 2025)
LAST_END_YEAR = 2025
DIRECTORY = 'https://www2.census.gov/programs-surveys/saipe/datasets/{year}/{year}-state-and-county/'
METHOD = next((ROOT / 'access_test/row_37').glob('research*/evidence/method.html'))
SOURCE = 'Census Small Area Income and Poverty Estimates'
PROGRAM = 'collectors/census_saipe.py'
ROW = 'row_37'
WORKBOOK_SIGNATURE = bytes.fromhex('d0cf11e0a1b11ae1')


def national_inventory(year):
    """Use the annual directory to preserve the exact national filenames."""
    directory = DIRECTORY.format(year=year)
    listing = download(directory).decode('latin1')
    pattern = rf'href="(est{year % 100:02d}all\.(?:txt|xls))"'
    names = re.findall(pattern, listing, re.IGNORECASE)
    assert len(names) == len(set(names)) == 2, (directory, names)
    citation = re.findall(rf'<li>({year} SAIPE: [^<]+)</li>', METHOD.read_text())
    assert len(citation) == 1
    for name in names:
        yield year, directory + name, citation[0]


def collect(label, end_month):
    """Take a new snapshot from the inventoried editions, including the predecessor."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label)
    end = date.fromisoformat(end_month + '-01')
    assert 2017 <= end.year <= LAST_END_YEAR and end.month == 12, 'Requires verified year-end inventory'
    destination = SNAPSHOTS / label / ROW
    if destination.exists():
        raise FileExistsError(destination)
    update = any(SNAPSHOTS.glob(f'*/{ROW}/manifest.json'))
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
        inventory = []
        for year in YEARS:
            if year <= end.year:
                inventory.extend(national_inventory(year))
                time.sleep(1)
        for year, address, citation in inventory:
            name = address.rsplit('/', 1)[1]
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            if name.lower().endswith('.txt'):
                lines = body.splitlines()
                assert len(lines) > 3100 and b'Autauga' in body and b'United States' in body
            else:
                assert body.startswith(WORKBOOK_SIGNATURE), address
            (staging / name).write_bytes(body)
            sidecar = staging / (name + '.sidecar.json')
            save_json(sidecar, dict(source_row=37, source_name=SOURCE, source_address=address,
                request='GET; no query or form', retrieved_utc=retrieved, sha256=digest(body), file_name=name,
                file_bytes=len(body), release=str(year), status_in_source='not stated', terms_file=terms,
                native_geography='United States, state and county', native_time_step='annual', coverage_start=str(year),
                coverage_end=str(year), collector=dict(path=PROGRAM, commit=revision), snapshot=label,
                manual_steps='none', notes=citation))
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
