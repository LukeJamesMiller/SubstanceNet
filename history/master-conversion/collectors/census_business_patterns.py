"""Collect whole annual Census County Business Patterns county and island county files."""
import argparse
from datetime import UTC, datetime
import io
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.robotparser import RobotFileParser
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, USER_AGENT, digest, download, policy_section, save_json
from census_health_insurance import EVIDENCE, POLICIES, screen

ROW = 'row_38'
SOURCE = 'Census County Business Patterns'
LISTINGS = next((ROOT/'access_test'/ROW).glob('research*/evidence/current.html')).parent
MANIFEST = 'manifest.json'
PREDECESSOR_YEAR = 2014
LAST_YEAR = 2023
SUFFIXES = ('co', 'pr_ia_co')
ROBOTS = 'files-robots.txt'
PAUSE = 1.0
DISCLOSURE_2023 = ('The Census Bureau has reviewed this data product to ensure appropriate access, use, '
    'and disclosure avoidance protection of the confidential source data (Project No. 7503949, '
    'Disclosure Review Board (DRB) approval number: CBDRB-FY25-0158).')


def collect(label, end_month):
    """Use the verified inventory. Validate each archive before registering its bytes."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    end = datetime.strptime(end_month,'%Y-%m')
    assert 2017 <= end.year <= 2025, 'Check the release inventory for this end year.'
    destination = SNAPSHOTS/label/ROW
    destination.mkdir(parents=True, exist_ok=True)
    update = any(path.parent != destination for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}'))
    terms = []
    for name in (*POLICIES, ROBOTS):
        path = EVIDENCE/name
        receipt = json.loads(path.with_suffix(path.suffix+'.json').read_text())
        body = path.read_bytes()
        assert digest(body) == receipt['sha256']
        if update:
            current = download(receipt['address'])
            if name == ROBOTS:
                assert current == body, 'Changed Census file host rules'
            else:
                assert policy_section(current) == policy_section(body), 'Changed Census terms'
        terms.append(dict(path=str(path.relative_to(ROOT)), sha256=receipt['sha256'], accepted=False))
    rules = RobotFileParser()
    rules.parse((EVIDENCE/ROBOTS).read_text().splitlines())
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    manifest = destination/MANIFEST
    files = json.loads(manifest.read_text())['files'] if manifest.exists() else {}
    started = time.monotonic()
    for year in range(PREDECESSOR_YEAR, min(end.year,LAST_YEAR)+1):
        listing = LISTINGS/f'{year}-directory.html'
        inventory = json.loads(listing.with_suffix('.html.json').read_text())
        assert digest(listing.read_bytes()) == inventory['sha256']
        for suffix in SUFFIXES:
            name = f'cbp{year%100:02}{suffix}.zip'
            assert 'href="'+name+'"' in listing.read_text()
            address = inventory['url']+name
            assert rules.can_fetch(USER_AGENT,address)
            path = destination/name
            if name in files:
                assert digest(path.read_bytes()) == files[name]
                continue
            assert not path.exists()
            time.sleep(PAUSE)
            payload = download(address)
            retrieved = datetime.now(UTC).isoformat()
            screen(payload)
            with ZipFile(io.BytesIO(payload)) as archive:
                assert archive.testzip() is None
                members = archive.namelist()
                for member in members:
                    screen(archive.read(member))
                assert any(member.lower().endswith('.txt') for member in members), members
            path.write_bytes(payload)
            sidecar = path.with_suffix('.zip.sidecar.json')
            credit = f'Source: U.S. Census Bureau, {year} County Business Patterns, {name}.'
            if year == 2023:
                credit += ' '+DISCLOSURE_2023
            save_json(sidecar,dict(source_row=38,source_name=SOURCE,source_address=address,request='GET; no query',
                retrieved_utc=retrieved,file_name=name,file_bytes=len(payload),sha256=digest(payload),
                release=f'County Business Patterns: {year}',status_in_source='not stated',terms_file=terms,
                native_geography='county and county equivalent; includes county unspecified categories',native_time_step='annual',
                coverage_start=str(year),coverage_end=str(year),collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),
                snapshot=label,manual_steps='none',notes=credit,members=members))
            files[name] = digest(payload)
            files[sidecar.name] = digest(sidecar.read_bytes())
            save_json(manifest,dict(snapshot=label,snapshot_date=retrieved[:10],end_month=end_month,files=files))
            print(f'{time.monotonic()-started:.1f}s: {name} {len(payload)} bytes; {members}',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
