"""Collect the two national Census ZCTA-to-county files for row 4, not postal ZIP ratios."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time

from census_gazetteer import ROOT, SNAPSHOTS, EVIDENCE, POLICIES, digest, download, policy_section, save_json

INVENTORY = ROOT / 'access_test/row_04/file-headers.json'
PRODUCTS = ((2010, b'ZCTA5,STATE,COUNTY,GEOID,'), (2020, b'OID_ZCTA5_20|GEOID_ZCTA5_20|'))
SOURCE = 'HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files'
PROGRAM = 'collectors/census_zcta_relationships.py'
ROW = 'row_04'


def collect(label, end_month):
    """Take a new snapshot from the inventoried editions, including the predecessor."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert end_month == '2025-12', 'Requires verified year-end inventory'
    destination = SNAPSHOTS / label / ROW
    if destination.exists():
        raise FileExistsError(destination)
    update = any(SNAPSHOTS.glob('*/row_04/manifest.json'))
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
        inventory = json.loads(INVENTORY.read_text())
        for (year, heading), receipt in zip(PRODUCTS, inventory, strict=True):
            address = receipt['address']
            name = address.rsplit('/', 1)[1]
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            lines = body.splitlines()
            assert len(lines) > 40000 and lines[0].lstrip(b'\xef\xbb\xbf').startswith(heading), 'Unexpected file or schema'
            (staging / name).write_bytes(body)
            sidecar = staging / (name + '.sidecar.json')
            save_json(sidecar, dict(source_row=4, source_name=SOURCE, source_address=address,
                request='GET; no query or form', retrieved_utc=retrieved, sha256=digest(body), file_name=name,
                file_bytes=len(body), release=str(year), status_in_source='not stated', terms_file=terms,
                native_geography='ZCTA and county relationship', native_time_step='per vintage', coverage_start=str(year),
                coverage_end=str(year), collector=dict(path=PROGRAM, commit=revision), snapshot=label,
                manual_steps='none', notes=f'Source: U.S. Census Bureau, ZCTA to County Relationship File, {year} vintage.'))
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
