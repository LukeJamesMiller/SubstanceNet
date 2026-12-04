"""Collect grouped age and sex population estimates by county and municipio."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
import time

from census_population import CREDIT, MANIFEST, ROOT, ROW, SNAPSHOTS, SOURCE, USER_AGENT
from census_population import digest, download, policies, save_json, screen

INVENTORY = ROOT/'collectors/evidence/population/grouped-age.json'
START_YEAR = 2019
LAST_YEAR = 2025


def collect(label, end_month):
    """Collect national originals where available and the listed state files for 2019."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert re.fullmatch(r'20\d{2}-(0[1-9]|1[0-2])', end_month) and int(end_month[:4]) <= LAST_YEAR
    directory = SNAPSHOTS/label/ROW
    manifest = directory/MANIFEST
    inventory = json.loads(manifest.read_text())
    notices, rules = policies(any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}')))
    revision = subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip()
    started = time.monotonic()
    for listing in json.loads(INVENTORY.read_text()):
        year = listing['year']
        if year > int(end_month[:4]):
            continue
        assert START_YEAR <= year <= LAST_YEAR
        for address in listing['files']:
            name = address.rsplit('/',1)[1]
            path = directory/name
            if name in inventory['files']:
                assert digest(path.read_bytes()) == inventory['files'][name]
                continue
            assert rules.can_fetch(USER_AGENT,address) and not path.exists()
            body = download(address)
            retrieved = datetime.now(UTC).isoformat()
            screen(body)
            heading = body.split(b'\n',1)[0].upper()
            assert b'SUMLEV' in heading and b'YEAR' in heading and b'AGE' in heading, heading[:200]
            path.write_bytes(body)
            sidecar = directory/(name+'.sidecar.json')
            save_json(sidecar,dict(source_row=2,source_name=SOURCE,source_address=address,
                request='GET; no query',retrieved_utc=retrieved,sha256=digest(body),file_name=name,
                file_bytes=len(body),release=f'Vintage {year}',status_in_source='not stated',
                terms_file=notices,native_geography='Puerto Rico municipio' if name.startswith('PRM') else 'county or equivalent',
                native_time_step='annual and estimates base',coverage_start=f'{2010 if year <= 2020 else 2020}-04-01',
                coverage_end=f'{year}-07-01',collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),
                snapshot=label,manual_steps='none',notes=CREDIT+' Age-group population in persons; median ages in years.'))
            inventory['files'][name] = digest(body)
            inventory['files'][sidecar.name] = digest(sidecar.read_bytes())
            save_json(manifest, inventory)
            print(f'{time.monotonic()-started:.1f}s {name}: {len(body)} bytes',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
