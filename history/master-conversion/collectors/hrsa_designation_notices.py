"""Collect the inventoried HRSA shortage area listing notices as documentation of historical releases."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
from time import monotonic
from urllib.robotparser import RobotFileParser

from census_population import ROOT, SNAPSHOTS, USER_AGENT, digest, download, save_json, screen

ROW = 'row_27'
EVIDENCE = ROOT/'access_test/row_08/evidence'
FR_INDEX = ROOT/'access_test/row_27/research_20261203T022819Z-35c5d659_5e9d2f028225/evidence/fr-inventory.body'
TITLE = 'Lists of Designated Primary Medical Care, Mental Health, and Dental Health Professional Shortage Areas'
ADDRESS = 'https://www.govinfo.gov/content/pkg/FR-{date}/html/{number}.htm'
POLICIES = ('govinfo-robots.txt','govinfo-policy.html')
MANIFEST = 'manifest.json'


def collect(label,end_month):
    """Preserve one whole official HTML rendition per published notice, including the predecessor."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',label) and end_month == '2025-12'
    directory = SNAPSHOTS/label/ROW
    directory.mkdir(parents=True,exist_ok=True)
    manifest = directory/MANIFEST
    update = any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}'))
    policies = []
    rules = RobotFileParser()
    for name in POLICIES:
        path = EVIDENCE/name
        body = path.read_bytes()
        receipt = json.loads((EVIDENCE/(name+'.json')).read_text())
        assert digest(body) == receipt['sha256']
        if update:
            assert body == download(receipt['address']), 'Changed GovInfo policy or robots file'
        if name == POLICIES[0]:
            rules.parse(body.decode().splitlines())
        policies.append(dict(path=str(path.relative_to(ROOT)),sha256=digest(body),accepted=False))
    notices = sorted((entry['publication_date'],entry['document_number']) for entry in json.loads(FR_INDEX.read_text())['results'] if entry['title'] == TITLE)
    predecessor = max(pair for pair in notices if pair[0] < '2017')
    inventory = [pair for pair in notices if predecessor <= pair and pair[0][:7] <= end_month]
    assert len(inventory) == len(set(inventory)) == 11
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    metadata = json.loads(manifest.read_text()) if manifest.exists() else dict(snapshot=label,end_month=end_month,snapshot_date=datetime.now(UTC).date().isoformat(),files={})
    started = monotonic()
    for date,number in inventory:
        address = ADDRESS.format(date=date,number=number)
        name = number+'.htm'
        if name in metadata['files']:
            assert digest((directory/name).read_bytes()) == metadata['files'][name]
            continue
        assert rules.can_fetch(USER_AGENT,address) and not (directory/name).exists()
        body = download(address)
        retrieved = datetime.now(UTC).isoformat()
        assert ('FR Doc No: '+number).encode() in body and b'Shortage Areas' in body and b'</pre>' in body
        screen(body)
        receipt = dict(source_row=27,source_name='HRSA shortage area designations',source_address=address,request='GET; no query',retrieved_utc=retrieved,sha256=digest(body),file_name=name,file_bytes=len(body),release='Federal Register '+date+', '+number,status_in_source='published notice',terms_file=policies,native_geography='national designation listing notice',native_time_step='dated notice',coverage_start=date,coverage_end=date,collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',notes='Source: HRSA. Dates identify notice publication, not the as-of date of the underlying designation list. The notice is not a historical workbook.')
        (directory/name).write_bytes(body)
        sidecar = directory/(name+'.sidecar.json')
        save_json(sidecar,receipt)
        metadata['files'][name] = digest(body)
        metadata['files'][sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,metadata)
        print(f'{monotonic()-started:.1f}s {name}: {len(body)} bytes',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
