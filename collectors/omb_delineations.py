"""Collect the county delineation workbooks and their complete OMB bulletins."""
import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import time
from zipfile import ZipFile
from io import BytesIO

from census_gazetteer import ROOT, SNAPSHOTS, POLICIES, digest, download, policy_section, save_json

EVIDENCE = Path('access_test/row_03/evidence')
INVENTORY = ROOT / EVIDENCE.parent / 'file-headers.json'
RELEASES = {'15-01': '2015-07', '17-01': '2017-08', '18-03': '2018-04', '18-04': '2018-09',
            '20-01': '2020-03', '23-01': '2023-07'}
COPYRIGHT = {'wh-copyright.html': 'https://www.whitehouse.gov/copyright/'}
SOURCE = 'OMB metropolitan and micropolitan delineation files'
ROW = 'row_03'
MANIFEST = 'manifest.json'
PROGRAM = 'collectors/omb_delineations.py'


def release_month(address):
    """Identify separate April and September 2018 editions on both routes."""
    if address.endswith('.pdf'):
        matches = [month for bulletin, month in RELEASES.items() if bulletin in address.rsplit('/', 1)[1]]
    else:
        matches = [month for month in RELEASES.values() if '/' + month[:4] + '/' in address]
        if len(matches) == 2:
            return '2018-09' if '_Sep_' in address else '2018-04'
    assert len(matches) == 1
    return matches[0]


def terms(policies, update):
    """Compare publisher policy bodies before making any update data request."""
    references = []
    for name, address in policies.items():
        path = EVIDENCE / name
        saved = (ROOT / path).read_bytes()
        if update:
            current = download(address)
            if policies == COPYRIGHT:
                assert b'<main ' in saved and b'</main>' in saved and b'<main ' in current and b'</main>' in current
                changed = saved.split(b'<main ', 1)[1].split(b'</main>', 1)[0] != current.split(b'<main ', 1)[1].split(b'</main>', 1)[0]
            else:
                changed = policy_section(current) != policy_section(saved)
            if changed:
                raise RuntimeError(f'Changed policy at {address}; skipped source.')
        references.append(dict(path=str(path), sha256=digest(saved), accepted=False))
    return references


def collect(label, end_month):
    """Save each whole edition with its own sidecar and verified source inventory."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    date.fromisoformat(end_month + '-01')
    assert '2017-01' <= end_month <= '2025-12'
    directory = SNAPSHOTS / label / ROW
    if directory.exists():
        raise FileExistsError(directory)
    update = any(SNAPSHOTS.glob('*/' + ROW + '/manifest.json'))
    policies = {False: terms(POLICIES, update), True: terms(COPYRIGHT, update)}
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    inventory = json.loads(INVENTORY.read_text())
    assert len(inventory) == 12 and len({entry['address'] for entry in inventory}) == 12
    directory.mkdir(parents=True)
    start = time.monotonic()
    manifest = dict(snapshot=label, end_month=end_month, snapshot_date=datetime.now(timezone.utc).date().isoformat(), files={})
    for receipt in inventory:
        address = receipt['address']
        release = release_month(address)
        if release > end_month:
            continue
        name = release + '_' + address.rsplit('/', 1)[1]
        print(f'{time.monotonic()-start:.1f}s GET {address}', flush=True)
        body = download(address)
        retrieved = datetime.now(timezone.utc).isoformat()
        bulletin = name.endswith('.pdf')
        if bulletin:
            assert body.startswith(b'%PDF-') and b'%%EOF' in body[-2048:]
        elif name.endswith('.xlsx'):
            with ZipFile(BytesIO(body)) as archive:
                assert archive.testzip() is None and 'xl/workbook.xml' in archive.namelist()
        else:
            assert body.startswith(bytes.fromhex('d0cf11e0a1b11ae1'))
        metadata = dict(source_row=3, source_name=SOURCE, source_address=address, request='GET; no query or form',
            retrieved_utc=retrieved, sha256=digest(body), file_name=name, file_bytes=len(body), release=release,
            status_in_source='not stated', terms_file=policies[bulletin], native_geography='multiple statistical areas and components' if bulletin else 'county',
            native_time_step='dated delineation', coverage_start=release, coverage_end=release,
            collector=dict(path=PROGRAM, commit=commit), snapshot=label, manual_steps='none',
            notes='Release month, not a period of validity. Source: Office of Management and Budget; workbook prepared by U.S. Census Bureau, Population Division.')
        (directory / name).write_bytes(body)
        sidecar = directory / (name + '.sidecar.json')
        save_json(sidecar, metadata)
        manifest['files'][name] = digest(body)
        manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
        save_json(directory / MANIFEST, manifest)
        time.sleep(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
