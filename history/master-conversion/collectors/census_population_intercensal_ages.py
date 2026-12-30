"""Collect national and Puerto Rico grouped-age intercensal population estimates."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urljoin

from census_population import CREDIT, MANIFEST, ROOT, ROW, SNAPSHOTS, SOURCE, USER_AGENT
from census_population import digest, download, policies, save_json, screen
from intercensal_age_inventory import DATA, inventory

NAMES = ('cc-est2020int-agesex-all.csv','cc-est2020int-agesex-72.csv')


def collect(label,end_month):
    """Keep whole original files. The national file covers the states and DC."""
    assert re.fullmatch(r'[A-Za-z0-9_-]+',label) and end_month == '2025-12'
    directory = SNAPSHOTS/label/ROW
    manifest = directory/MANIFEST
    metadata = json.loads(manifest.read_text())
    names = inventory()
    notices,rules = policies(any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}')))
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    for name in NAMES:
        path = directory/name
        assert name in names
        if name in metadata['files']:
            assert digest(path.read_bytes()) == metadata['files'][name]
            continue
        address = urljoin(DATA,name)
        assert not path.exists() and rules.can_fetch(USER_AGENT,address)
        body = download(address)
        retrieved = datetime.now(UTC).isoformat()
        screen(body)
        heading = body.splitlines()[0].removeprefix(b'\xef\xbb\xbf').upper()
        assert b'SUMLEV' in heading and b'YEAR' in heading and b'MEDIAN_AGE' in heading, repr(heading[:100])
        path.write_bytes(body)
        sidecar = directory/(name+'.sidecar.json')
        save_json(sidecar,dict(source_row=2,source_name=SOURCE,source_address=address,request='GET; no query',
            retrieved_utc=retrieved,sha256=digest(body),file_name=name,file_bytes=len(body),release='September 2025 intercensal estimates',
            status_in_source='not stated',terms_file=notices,native_geography='Puerto Rico municipio' if '-72' in name else 'county or equivalent',
            native_time_step='April 2010 estimates base, annual July estimates and April 2020 modified age and race Census population',
            coverage_start='2010-04-01',coverage_end='2020-04-01',collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),
            snapshot=label,manual_steps='none',notes=CREDIT+' Population in persons; median age in years.'))
        metadata['files'][name] = digest(body)
        metadata['files'][sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,metadata)
        print(name,len(body),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
