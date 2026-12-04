"""Collect the inventoried annual Census Small Area Health Insurance Estimates archives."""
import argparse
from datetime import UTC, datetime
import io
import json
import os
from pathlib import Path
import re
import subprocess
import time
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, digest, download, policy_section, save_json

SOURCE = 'Census Small Area Health Insurance Estimates'
ROW = 'row_33'
DIRECTORY = 'https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/'
EVIDENCE = ROOT / 'access_test/row_01/evidence'
INVENTORY = next((ROOT / 'access_test/row_33').glob('research*/evidence/acs-index.html'))
POLICIES = ('open-gov.html', 'citation.html', 'open-data.html')
YEARS = range(2014, 2025)
SUPPLEMENT = ('sahie-2023-sup-csv.zip', 'sahie_2023_sup_txt.zip')
TOKEN = re.compile(rb'(?:pk|sk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_.-]+')
CREDIT = 'Source: Small Area Health Insurance Estimates Program, U.S. Census Bureau.'


def screen(payload):
    """Reject credential indicators without printing matched bytes."""
    assert not TOKEN.search(payload), 'Credential pattern detected'
    for name, value in os.environ.items():
        if name.endswith(('_TOKEN', '_API_KEY', '_PASSWORD')) and len(value) >= 8:
            assert value.encode() not in payload, 'Environment credential detected'


def inventory():
    """Keep the listed format and supplement names, including the different TXT spelling."""
    listing = INVENTORY.read_text()
    for year in YEARS:
        names = [f'sahie-{year}-{kind}.zip' for kind in ('csv', 'txt')]
        if year == 2023:
            names.extend(SUPPLEMENT)
        for name in names:
            assert f'href="{name}"' in listing, name
            yield year, name


def collect(label, end_month):
    """Checkpoint each validated original. A restart verifies retained files before proceeding."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label) and end_month == '2025-12'
    destination = SNAPSHOTS / label / ROW
    manifest = destination / 'manifest.json'
    update = any(path.parent != destination for path in SNAPSHOTS.glob(f'*/{ROW}/manifest.json'))
    terms = []
    for filename in POLICIES:
        path = EVIDENCE / filename
        receipt = json.loads(Path(str(path) + '.json').read_text())
        saved = path.read_bytes()
        assert digest(saved) == receipt['sha256']
        if update and policy_section(download(receipt['address'])) != policy_section(saved):
            raise RuntimeError('Changed Census policy. Skipped data requests.')
        terms.append(dict(path=str(path.relative_to(ROOT)), sha256=receipt['sha256'], accepted=False))
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    destination.mkdir(parents=True, exist_ok=True)
    files = json.loads(manifest.read_text())['files'] if manifest.exists() else {}
    for filename, checksum in files.items():
        assert digest((destination / filename).read_bytes()) == checksum, filename
    start = time.monotonic()
    for year, name in inventory():
        if name in files:
            continue
        address = DIRECTORY + name
        payload = download(address)
        retrieved = datetime.now(UTC).isoformat()
        screen(payload)
        with ZipFile(io.BytesIO(payload)) as archive:
            assert archive.testzip() is None
            members = archive.namelist()
            assert members and any(str(year) in member for member in members), members
            for member in members:
                screen(archive.read(member))
        sidecar = destination / (name + '.sidecar.json')
        assert not (destination / name).exists() and not sidecar.exists()
        (destination / name).write_bytes(payload)
        release = f'{year} SAHIE' + (' Supplement' if name in SUPPLEMENT else '')
        save_json(sidecar, dict(source_row=33, source_name=SOURCE, source_address=address,
            request='GET; no query', retrieved_utc=retrieved, sha256=digest(payload), file_name=name,
            file_bytes=len(payload), release=release, status_in_source='not stated', terms_file=terms,
            native_geography='state and county', native_time_step='annual', coverage_start=str(year),
            coverage_end=str(year), collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=revision),
            snapshot=label, manual_steps='none', notes=CREDIT))
        files[name] = digest(payload)
        files[sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest, dict(snapshot=label, end_month=end_month, snapshot_date=retrieved[:10], files=files))
        print(f'{time.monotonic()-start:.1f}s: {name}: {len(payload)} bytes; {members}', flush=True)
        time.sleep(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
