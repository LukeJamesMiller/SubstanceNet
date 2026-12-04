"""Collect published ACS county-pair total and characteristic migration workbooks and in-, out-, net- and gross-flow tables."""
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

ROW = 'row_58'
SOURCE = 'ACS county-to-county migration flows'
LISTINGS = next((ROOT/'access_test'/ROW).glob('research*/evidence/county-2020.json')).parent
MANIFEST = 'manifest.json'
YEARS = range(2014, 2021)
ROBOTS = 'files-robots.txt'
PAUSE = 1.0
CHUNK = 4 * 1024 * 1024
OVERLAP = 1024

CHARACTERISTICS = {
    2014: ('household-type', 'housing-tenure', 'relationship-to-householder'),
    2015: ('sex', 'age', 'race', 'hispanic-origin'),
}


def workbook_inventory():
    """Locate distinct county-pair tabulations in the saved Census edition listings."""
    for year in YEARS:
        receipt = json.loads((LISTINGS/f'county-{year}.json').read_text())
        yield year, receipt['address']
        listing = LISTINGS/f'edition-{year}.response'
        metadata = json.loads(listing.with_suffix('.json').read_text())
        assert digest(listing.read_bytes()) == metadata['sha256']
        links = re.findall(r'href="(//www2\.census\.gov/[^" ]+)"', listing.read_text())
        suffix = f'/county-to-county-{year-4}-{year}-ins-outs-nets-gross.xlsx'
        net_link, = [link for link in links if link.endswith(suffix)]
        yield year, 'https:'+net_link
        for characteristic in CHARACTERISTICS.get(year, ()):
            suffix = f'/county-to-county-by-{characteristic}-{year-4}-{year}-previous-residence-sort.xlsx'
            link, = [link for link in links if link.endswith(suffix)]
            yield year, 'https:'+link


def collect(label, end_month):
    """Use the verified inventory. Validate each archive before registering its bytes."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert end_month == '2025-12', 'Check the release inventory for this end year.'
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
    for year, address in workbook_inventory():
        assert rules.can_fetch(USER_AGENT,address)
        name = address.rsplit('/',1)[-1]
        assert name.endswith((f'{year-4}-{year}-previous-residence-sort.xlsx', f'{year-4}-{year}-ins-outs-nets-gross.xlsx'))
        path = destination/name
        if name in files:
            assert digest(path.read_bytes()) == files[name]
            continue
        assert not path.exists()
        print(f'{time.monotonic()-started:.1f}s GET {name}',flush=True)
        payload = download(address)
        retrieved = datetime.now(UTC).isoformat()
        screen(payload)
        with ZipFile(io.BytesIO(payload)) as archive:
            assert 'xl/worksheets/sheet1.xml' in archive.namelist()
            # Reading each member through EOF checks CRC without materializing an entire large sheet.
            for member in archive.namelist():
                with archive.open(member) as stream:
                    overlap = b''
                    while chunk := stream.read(CHUNK):
                        screen(overlap + chunk)
                        overlap = chunk[-OVERLAP:]
        path.write_bytes(payload)
        sidecar = destination/(name+'.sidecar.json')
        save_json(sidecar,dict(source_row=58,source_name=SOURCE,source_address=address,request='GET; no query',
            retrieved_utc=retrieved,file_name=name,file_bytes=len(payload),sha256=digest(payload),
            release=f'{year-4}-{year} ACS County-to-County Migration Flows',status_in_source='not stated',terms_file=terms,
            native_geography='previous and current residences; counties, equivalents and noncounty origins',
            native_time_step='five-year pooled survey estimate',coverage_start=f'{year-4}-01-01',coverage_end=f'{year}-12-31',
            collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',
            notes=f'Source: U.S. Census Bureau, {year-4}-{year} American Community Survey, County-to-County Migration Flows.'))
        files[name] = digest(payload)
        files[sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,dict(snapshot=label,snapshot_date=retrieved[:10],end_month=end_month,files=files))
        time.sleep(PAUSE)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
