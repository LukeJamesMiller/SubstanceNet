"""Collect the owner-supplied BLS quarterly By Area ZIP archives, keeping originals on Drive."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile

from census_gazetteer import SNAPSHOTS, save_json
from drive_handoff_transfer import PRIVATE, RECEIPTS, transfer
from index_changed_source import index

ROOT = SNAPSHOTS.parent
INVENTORY = ROOT / 'access_test/row_35/research_20261204T135333Z-0ab42e79_c3589372b803/inventory.json'
TERMS = ROOT / 'access_test/row_35/research_20261203T022819Z-35c5d659_1089209081ad/evidence/catalog-bls.sanitized.body'
PREVIOUS = ROOT / 'collection_records/drive/checks/bls-recovered.json'
SOURCE = 'BLS Quarterly Census of Employment and Wages'
ROW = 'row_35'
LAYOUT = 'naics-based-quarterly-layout-csv.csv'
LAYOUT_PAGE = 'https://www.bls.gov/cew/about-data/downloadable-file-layouts/quarterly/naics-based-quarterly-layout.htm'
TRANSFER_2018_ONWARD_SHA256 = '75b8e39f77dc9f0ab1f2f03c8bff66de5a1de51c876797e31351944fd47aacbb'


def digest(path):
    """Hash a file without loading it into memory."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def check_archive(path, year):
    """Read every member for CRC and validate actual observations in one county per edition."""
    if year == '2017':
        return json.loads(PREVIOUS.read_bytes())['qcew']
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        members = [name for name in archive.namelist() if name.endswith('.csv')]
        sample, = [name for name in members if ' 01001 ' in name]
        counts = Counter()
        disclosure = Counter()
        industries = set()
        with archive.open(sample) as stream:
            reader = csv.DictReader(io.TextIOWrapper(stream, encoding='latin1'))
            assert {'month1_emplvl','total_qtrly_wages','industry_code','disclosure_code'} <= set(reader.fieldnames)
            for row in reader:
                assert None not in row and None not in row.values()
                assert row['year'] == year and row['area_fips'] == '01001'
                counts[row['qtr']] += 1
                disclosure[row['disclosure_code']] += 1
                industries.add(row['industry_code'])
    assert set(counts) == set('1234')
    return dict(csv_members=len(members), sample=sample, sample_quarter_counts=counts,
                sample_disclosure_codes=disclosure, sample_industries=len(industries))


def register_layout(directory, manifest):
    """Register the publisher field layout separately from the annual observations."""
    transfer(LAYOUT, 'Direct CSV address not established. Publisher layout page: '+LAYOUT_PAGE)
    local, = PRIVATE.glob('*/'+LAYOUT)
    identifier = local.parent.name
    receipt = json.loads((RECEIPTS/(identifier+'.json')).read_bytes())
    sidecar = dict(source_row=35, source_name=SOURCE, source_address=receipt['download_url'],
        drive_file_id=identifier, publisher_documentation=LAYOUT_PAGE, request='Drive attachment GET',
        retrieved_utc=receipt['agent_download_utc'], publisher_retrieved_utc='unknown; owner downloaded moments before upload',
        file_name=LAYOUT,file_bytes=receipt['file_bytes'],sha256=receipt['sha256'],release=LAYOUT,status_in_source='not stated',
        terms_file=dict(path=str(TERMS.relative_to(ROOT)),sha256=digest(TERMS),accepted=False),
        native_geography='field layout',native_time_step='field layout',coverage_start='not applicable',coverage_end='not applicable',
        collector=dict(program='collectors/drive_handoff_transfer.py',commit='495b97bf'),snapshot=manifest['snapshot'],
        manual_steps='Owner transferred original to Drive.',notes='Direct publisher CSV address not established. The documentation page is not the direct attachment.')
    save_json(directory/(LAYOUT+'.sidecar.json'),sidecar)
    manifest['external_originals'][LAYOUT] = {key:sidecar[key] for key in ('drive_file_id','file_bytes','sha256','source_address')}


def collect(label, end_month):
    """Retrieve missing originals and register sidecars and integrity checks for the snapshot."""
    root = SNAPSHOTS / label
    snapshot = json.loads((root / 'manifest.json').read_bytes())
    assert snapshot['end_month'] == end_month
    directory = root / ROW
    directory.mkdir(exist_ok=True)
    manifest = dict(snapshot=label, end_month=end_month, snapshot_date=snapshot['snapshot_date'], external_originals={}, files={})
    checks = {}
    for entry in json.loads(INVENTORY.read_bytes()):
        name = entry['file_name']
        year = name[:4]
        if year > end_month[:4]:
            continue
        transfer(name, entry['publisher_url'])
        identifier = entry['drive_file_id']
        receipt = json.loads((RECEIPTS / (identifier+'.json')).read_bytes())
        checks[year] = check_archive(PRIVATE / identifier / name, year)
        # The first transfer used the helper committed in the previous unit. Later transfers
        # used the new helper in this batch. Preserve that distinction from registration time.
        if year == '2017':
            helper_hash = hashlib.sha256(subprocess.check_output(['git','show','64d71070:collectors/drive_handoff_transfer.py'])).hexdigest()
            revision = '659a7b5f; working copy recorded in 64d71070'
        else:
            helper_hash = TRANSFER_2018_ONWARD_SHA256
            revision = '0141dcf4; working copy identified by script SHA-256'
        sidecar = dict(source_row=35, source_name=SOURCE, source_address=receipt['download_url'],
                       drive_file_id=identifier, publisher_address=entry['publisher_url'], request='Drive attachment GET',
                       retrieved_utc=receipt['agent_download_utc'], publisher_retrieved_utc='unknown; owner downloaded moments before upload',
                       file_name=name, file_bytes=receipt['file_bytes'], sha256=receipt['sha256'], release=name,
                       status_in_source='not stated',terms_file=dict(path=str(TERMS.relative_to(ROOT)),sha256=digest(TERMS),accepted=False),
                       native_geography='BLS area; includes counties and statewide records', native_time_step='quarter',
                       coverage_start=year+'-01-01', coverage_end=year+'-12-31', collector=dict(program='collectors/drive_handoff_transfer.py',commit=revision,sha256=helper_hash),
                       snapshot=label, manual_steps='Owner downloaded the publisher original and uploaded it to the shared folder.',
                       notes='Original stored on Drive, not in Git. Four quarters checked for Autauga County; not a nationwide coverage check.')
        save_json(directory / (name+'.sidecar.json'),sidecar)
        manifest['external_originals'][name] = {key: sidecar[key] for key in ('drive_file_id','file_bytes','sha256','source_address')}
        print(year, checks[year]['csv_members'], flush=True)
    register_layout(directory,manifest)
    save_json(directory/'archive-checks.json',checks)
    manifest['files'] = {path.name:digest(path) for path in sorted(directory.iterdir()) if path.name != 'manifest.json'}
    save_json(directory/'manifest.json',manifest)
    index(label, ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
