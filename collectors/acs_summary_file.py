"""Stage complete table-based ACS files under Q-031. Start with the verified 2024 edition."""
import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.request import Request, build_opener
from urllib.robotparser import RobotFileParser
from zipfile import ZipFile

from census_gazetteer import ROOT, DirectOnly, USER_AGENT, save_json
from census_health_insurance import screen
from cms_provider_of_services import STAGING, RELEASE_ROOT

EVIDENCE = next((ROOT/'access_test/row_47').glob('*/evidence/table2024.body')).parent
POLICY = ROOT/'access_test/row_01/evidence'
NOTICES = ('open-gov.html','open-data.html','citation.html','policies.html','files-robots.txt')
BASE = 'https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/'
PATHS = ('documentation/ACS20245YR_Table_Shells.txt','documentation/Geos20245YR.txt','data/5YRData/5YRData.zip')
REPORTS = ROOT/'collection_records/acs-summary-file'
PROGRAM = 'collectors/acs_summary_file.py'
CHUNK = 4*1024*1024
PART_BYTES = 1900_000_000


def file_hash(path):
    """Return a streaming SHA-256 of a staged original or part."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def notices():
    """Verify the previously reviewed agency notices and file-host rules."""
    documents = []
    for name in NOTICES:
        path = POLICY/name
        receipt = json.loads(Path(str(path)+'.json').read_bytes())
        assert file_hash(path) == receipt['sha256']
        documents.append(dict(path=str(path.relative_to(ROOT)),sha256=receipt['sha256'],address=receipt['address'],accepted=False))
    return documents


def parts(path, asset_root):
    """Write lossless parts, then read them back in order and verify the whole."""
    ordered = []
    reconstructed = hashlib.sha256()
    with path.open('rb') as source:
        while source.tell() < path.stat().st_size:
            part = path.with_name(f'{path.name}.part{len(ordered)+1:03}')
            remaining = PART_BYTES
            with part.open('wb') as target:
                while remaining and (block := source.read(min(remaining, CHUNK))):
                    target.write(block)
                    remaining -= len(block)
            checksum = hashlib.sha256()
            with part.open('rb') as saved:
                while block := saved.read(CHUNK):
                    reconstructed.update(block)
                    checksum.update(block)
            ordered.append(dict(file_name=part.name,file_bytes=part.stat().st_size,sha256=checksum.hexdigest(),planned_asset_url=asset_root+part.name))
    assert reconstructed.hexdigest() == file_hash(path)
    return ordered


def profile(path):
    """Check ZIP members and CRCs. Profile one native table without imputing markers."""
    if path.suffix != '.zip':
        with path.open('rb') as stream:
            header = stream.readline().decode('utf-8-sig').strip()
            records = sum(1 for line in stream)
        assert records > 1000 and len(header) > 10
        return dict(header=header,following_lines=records)
    with ZipFile(path) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names)) and archive.testzip() is None
        sample, = [name for name in names if Path(name).name.lower() == 'acsdt5y2024-b08503.dat']
        counties = set()
        markers = Counter()
        with archive.open(sample) as stream:
            header = stream.readline().strip().split(b'|')
            assert header[0] == b'GEO_ID' and len(header) == 15
            records = 0
            for line in stream:
                cells = line.rstrip(b'\r\n').split(b'|')
                assert len(cells) == len(header)
                records += 1
                if cells[0].startswith(b'0500000US'):
                    assert re.fullmatch(rb'0500000US[0-9]{5}', cells[0]) and cells[0] not in counties
                    counties.add(cells[0])
                    for cell in cells[1:]:
                        if cell in (b'-666666666',b'-222222222'):
                            markers[cell.decode()] += 1
        assert counties and markers
    return dict(members=names,crc_checked=len(names),sample=sample,geographic_rows=records,county_ids=len(counties),sample_county_markers=markers)


def stage(label, end_month):
    """Download the published products; checkpoint receipts outside Git before parsing."""
    assert (label,end_month) == ('first-2025-12','2025-12'), 'Review inventory and terms before a later snapshot.'
    terms = notices()
    rules = RobotFileParser()
    rules.parse((POLICY/'files-robots.txt').read_text().splitlines())
    revision = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    directory = STAGING/label/'acs-summary-file'/'2024'
    reports = REPORTS/label/'2024'
    for folder in (directory,reports):
        folder.mkdir(parents=True,exist_ok=True)
    assets = f'{RELEASE_ROOT}{label}-acs-summary-2024/'
    advert = json.loads((EVIDENCE/'archive.json').read_bytes())
    for relative in PATHS:
        address = BASE+relative
        path = directory/Path(relative).name
        report = reports/(path.name+'.json')
        if report.exists():
            continue
        assert rules.can_fetch(USER_AGENT,address)
        if path.suffix == '.zip':
            assert advert['request'] == address
        else:
            assert address.encode() in (EVIDENCE/'table2024.body').read_bytes()
        sidecar = Path(str(path)+'.sidecar.json')
        if not sidecar.exists():
            assert not path.exists()
            temporary = Path(str(path)+'.partial')
            request = Request(address,headers={'User-Agent':USER_AGENT})
            started = time.monotonic()
            print('GET',address,flush=True)
            with build_opener(DirectOnly()).open(request,timeout=120) as response, temporary.open('wb') as stream:
                assert response.status == 200
                length = response.headers.get('Content-Length')
                checksum = hashlib.sha256()
                overlap = b''
                while block := response.read(CHUNK):
                    if path.suffix != '.zip':
                        screen(overlap+block)
                        overlap = block[-8192:]
                    stream.write(block)
                    checksum.update(block)
                    if stream.tell() % (128*CHUNK) == 0:
                        print(path.name,stream.tell(),round(time.monotonic()-started),'seconds',flush=True)
            size = temporary.stat().st_size
            assert size and (not length or size == int(length))
            if path.suffix == '.zip':
                assert size == int(advert['headers']['Content-Length'])
            receipt = dict(source_row=47,source_name='ACS 5-year county tables',source_address=address,request='GET; no query',retrieved_utc=datetime.now(UTC).isoformat(),sha256=checksum.hexdigest(),file_name=path.name,file_bytes=size,release='2020–2024 ACS 5-Year Estimates',status_in_source='not stated',terms_file=terms,native_geography='multiple published ACS geographies, including counties',native_time_step='five-year estimate',coverage_start='2020-01-01',coverage_end='2024-12-31',collector=dict(path=PROGRAM,commit=revision),snapshot=label,manual_steps='none',notes='U.S. Census Bureau, American Community Survey 2020–2024 Five-Year Estimates. Released January 29, 2026.',publication_status='staged only')
            temporary.rename(path)
            save_json(sidecar,receipt)
        receipt = json.loads(sidecar.read_bytes())
        assert file_hash(path) == receipt['sha256'] and path.stat().st_size == receipt['file_bytes']
        checks = profile(path)
        if path.stat().st_size > PART_BYTES:
            receipt['ordered_parts'] = parts(path,assets)
        else:
            receipt['planned_asset_url'] = assets+path.name
        save_json(report,{**receipt,'profile':checks})
        print('Verified',path.name,receipt['file_bytes'],flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    stage(arguments.snapshot,arguments.end_month)
