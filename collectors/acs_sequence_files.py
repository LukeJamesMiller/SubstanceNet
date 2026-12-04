"""Stage early five-year Summary Files with their Census geography and sequence layouts."""
import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from urllib.robotparser import RobotFileParser
import subprocess
import tarfile
import time
from urllib.request import Request, build_opener
from zipfile import ZipFile

from acs_summary_file import POLICY, CHUNK, PART_BYTES, REPORTS, STAGING, RELEASE_ROOT, notices, file_hash, parts
from acs_edition_inventory import BASE, listing
from census_gazetteer import DirectOnly, ROOT, USER_AGENT, save_json
from census_health_insurance import screen

YEARS = (2015,)
PROGRAM = 'collectors/acs_sequence_files.py'


def inventory(year):
    """Take both national geography groups plus the templates and release-specific layout files."""
    group = f'{year}/data/5_year_entire_sf/'
    directories = {
        f'{year}/data/':[f'{year}_5yr_Summary_FileTemplates.zip'],
        f'{year}/documentation/tech_docs/':[f'{year}_SummaryFile_Tech_Doc.pdf',f'ACS_{year}_SF_5YR_Appendices.xls'],
        f'{year}/documentation/user_tools/':['ACS_5yr_Seq_Table_Number_Lookup.txt',f'ACS{year}_Table_Shells.xlsx'],
        group:listing(group),
    }
    for directory, names in directories.items():
        children = listing(directory)
        for name in names:
            assert name in children and '/' not in name
            yield directory+name


def profile(path):
    """Read archive directories without extracting paths. Check ZIP CRCs or the full outer tar stream."""
    if path.name.endswith('.tar.gz') or path.suffix == '.tar':
        members = {}
        with tarfile.open(path, 'r|*') as archive:
            for member in archive:
                if member.isfile():
                    assert member.name not in members and member.size > 0
                    members[member.name] = member.size
        assert members
        return dict(member_bytes=members)
    if path.suffix in ('.zip','.xlsx'):
        with ZipFile(path) as archive:
            assert archive.testzip() is None
            return dict(members=archive.namelist())
    if path.suffix == '.txt':
        body = path.read_bytes()
        screen(body)
        return dict(header=body.splitlines()[0].decode('latin-1'),lines=len(body.splitlines()))
    with path.open('rb') as stream:
        magic = stream.read(8)
    assert (path.suffix == '.pdf' and magic.startswith(b'%PDF-')) or (path.suffix == '.xls' and magic == bytes.fromhex('d0cf11e0a1b11ae1'))
    return dict(magic_hex=magic.hex())


def stage(label,end_month):
    """Keep complete native inputs. Require a separate inventory and terms check for updates."""
    assert (label,end_month) == ('first-2025-12','2025-12')
    terms = notices()
    revision = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    for year in YEARS:
        directory = STAGING/label/'acs-summary-file'/str(year)
        reports = REPORTS/label/str(year)
        for folder in (directory,reports):
            folder.mkdir(exist_ok=True,parents=True)
        assets = f'{RELEASE_ROOT}{label}-acs-summary-{year}/'
        for relative in inventory(year):
            address = BASE+relative
            path = directory/Path(relative).name
            report = reports/(path.name+'.json')
            if report.exists():
                continue
            sidecar = Path(str(path)+'.sidecar.json')
            if not sidecar.exists():
                rules = RobotFileParser()
                rules.parse((POLICY/'files-robots.txt').read_text().splitlines())
                assert rules.can_fetch(USER_AGENT,address) and not path.exists()
                partial = Path(str(path)+'.partial')
                print('GET',address,flush=True)
                started = time.monotonic()
                request = Request(address,headers={'User-Agent':USER_AGENT})
                with build_opener(DirectOnly()).open(request,timeout=120) as response, partial.open('wb') as stream:
                    assert response.status == 200
                    length = int(response.headers['Content-Length'])
                    checksum = hashlib.sha256()
                    while block := response.read(CHUNK):
                        stream.write(block)
                        checksum.update(block)
                        if stream.tell() % (128*CHUNK) == 0:
                            print(stream.tell(),round(time.monotonic()-started),'seconds',flush=True)
                assert partial.stat().st_size == length > 0
                receipt = dict(source_row=47,source_name='ACS 5-year county tables',source_address=address,request='GET; no query',retrieved_utc=datetime.now(UTC).isoformat(),sha256=checksum.hexdigest(),file_name=path.name,file_bytes=length,release=f'{year-4}–{year} ACS 5-Year Estimates',status_in_source='not stated',terms_file=terms,native_geography='multiple published ACS geographies; see file group',native_time_step='five-year estimate',coverage_start=f'{year-4}-01-01',coverage_end=f'{year}-12-31',collector=dict(path=PROGRAM,commit=revision),snapshot=label,manual_steps='none',notes='United States Census Bureau, American Community Survey five-year Summary File; sequence-based distribution.',publication_status='staged only')
                partial.rename(path)
                save_json(sidecar,receipt)
            receipt = json.loads(sidecar.read_bytes())
            assert file_hash(path) == receipt['sha256'] and path.stat().st_size == receipt['file_bytes']
            checks = profile(path)
            if receipt['file_bytes'] > PART_BYTES:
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
