"""Collect five historical Puerto Rico municipio age and sex tables."""
import argparse
import csv
from datetime import UTC, datetime
import io
import json
from pathlib import Path
import re
import subprocess
import time
from zipfile import ZipFile

from census_population import CREDIT, MANIFEST, ROOT, ROW, SNAPSHOTS, SOURCE, USER_AGENT
from census_population import digest, download, policies, save_json, screen

from census_population_supplement import profile
from inventory_municipio_characteristics import DIRECTORY, LINK
from urllib.parse import urljoin

PROFILE = 'historical-municipio-characteristic-contents.json'
YEARS = range(2015, 2020)


def addresses():
    """Use verified links from the Census table listings; the 2020 product is already collected."""
    for year in YEARS:
        listing = DIRECTORY/f'tables-{year}-asrh.html'
        metadata = json.loads(listing.with_suffix('.html.json').read_text())
        body = listing.read_bytes()
        assert digest(body) == metadata['sha256']
        name, = [link.decode() for link in LINK.findall(body) if b'agesex' in link.lower() and link.lower().endswith((b'.csv',b'.zip'))]
        yield urljoin(metadata['address'],name)


def collect(label, end_month):
    """Register each complete response and retain its publisher vintage separately."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',label) and end_month == '2025-12'
    directory = SNAPSHOTS/label/ROW
    manifest = directory/MANIFEST
    metadata = json.loads(manifest.read_text())
    notices, rules = policies(any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}')))
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    checks = {}
    started = time.monotonic()
    for address in addresses():
        assert rules.can_fetch(USER_AGENT,address)
        name = address.rsplit('/',1)[1]
        path = directory/name
        base, year = re.search(r'/(20\d\d)-(20\d\d)/',address).groups()
        release = '2010–2020 intercensal estimates' if '/intercensal/' in address else f'Vintage {year}'
        if name in metadata['files']:
            body = path.read_bytes()
            assert digest(body) == metadata['files'][name]
        else:
            assert not path.exists()
            body = download(address)
            retrieved = datetime.now(UTC).isoformat()
            checks[name] = profile(body,name)
            path.write_bytes(body)
            sidecar = directory/(name+'.sidecar.json')
            save_json(sidecar,dict(source_row=2,source_name=SOURCE,source_address=address,request='GET; no query',
                retrieved_utc=retrieved,sha256=digest(body),file_name=name,file_bytes=len(body),release=release,
                status_in_source='not stated',terms_file=notices,native_geography='county and higher summaries' if name.startswith('co-') else 'Puerto Rico municipio and any published summaries',
                native_time_step='population at reference date; see table headings',coverage_start='not yet verified from table',
                coverage_end='not yet verified from table',collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),
                snapshot=label,manual_steps='none',notes=CREDIT+' Directory period '+base+'–'+year+' is not necessarily the interval of the table.'))
            metadata['files'][name] = digest(body)
            metadata['files'][sidecar.name] = digest(sidecar.read_bytes())
            save_json(manifest,metadata)
        if name not in checks:
            checks[name] = profile(body,name)
        print(f'{time.monotonic()-started:.1f}s {name}: {len(body)} bytes',flush=True)
    save_json(directory/PROFILE,checks)
    metadata['files'][PROFILE] = digest((directory/PROFILE).read_bytes())
    save_json(manifest,metadata)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
