"""Collect the congressional reports and the 2025 announcement on the approved federal routes."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
from urllib.robotparser import RobotFileParser

from hidta_designations import EVIDENCE, MANIFEST, POLICIES, ROOT, ROW, SNAPSHOTS, USER_AGENT, digest, download, save_json, screen

WHITE_HOUSE = ROOT/'access_test/row_03/evidence'
WHITE_HOUSE_POLICIES = ('whitehouse-robots.txt','wh-copyright.html','wh-privacy.html')
HELD = {'wh-report21.pdf': '2021 report to Congress', 'wh-release25.html': 'September 22, 2025 designation announcement'}
DEPOSITS = {'2023': ('CMR-PREX26-00185055',2404654), '2024': ('CMR-PREX26-00186115',2405181)}
ADDRESS = 'https://www.govinfo.gov/content/pkg/{identifier}/pdf/{identifier}.pdf'
FIRST = 'first-2025-12'
COUNTIES = (b'St. Joseph County, Indiana (Indiana HIDTA)', b'Rogers County, Oklahoma (Texoma HIDTA)')


def policies(directory,names,update):
    """Verify the applicable previously read notices and check for changes on update."""
    notices = []
    rules = RobotFileParser()
    for name in names:
        path = directory/name
        record = json.loads(path.with_name(name+'.json').read_text())
        body = path.read_bytes()
        assert digest(body) == record['sha256']
        if update:
            assert download(record['address']) == body, 'Changed publisher notices'
        if name == names[0]:
            rules.parse(body.decode().splitlines())
        notices.append(dict(path=str(path.relative_to(ROOT)),sha256=digest(body),accepted=False))
    return notices,rules


def collect(label,end_month):
    """Keep whole publications. Reuse the actual full White House responses for the first snapshot."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',label) and end_month == '2025-12'
    directory = SNAPSHOTS/label/ROW
    manifest = directory/MANIFEST
    metadata = json.loads(manifest.read_text())  # Run the Federal Register collector first.
    assert metadata['end_month'] == end_month and metadata['snapshot'] == label
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    inventory = []
    for name,release in HELD.items():
        record = json.loads((EVIDENCE/(name+'.json')).read_text())
        inventory.append((name,release,record['address'],record))
    for year,(identifier,size) in DEPOSITS.items():
        inventory.append((identifier+'.pdf',year+' report to Congress',ADDRESS.format(identifier=identifier),None))
    for name,release,address,held in inventory:
        if name in metadata['files']:
            assert digest((directory/name).read_bytes()) == metadata['files'][name]
            continue
        if held:
            notices,rules = policies(WHITE_HOUSE,WHITE_HOUSE_POLICIES,label != FIRST)
        else:
            notices,rules = policies(EVIDENCE,POLICIES,label != FIRST)
        assert rules.can_fetch(USER_AGENT,address) and not (directory/name).exists()
        if held and label == FIRST:
            body = (EVIDENCE/name).read_bytes()
            assert digest(body) == held['sha256'] and len(body) == held['bytes'] and held['status'] == 200
            retrieved = held['utc']
            provenance = 'Full original GET by access_test/row_08/probe.py; registered without a repeat request.'
        else:
            body = download(address)
            retrieved = datetime.now(UTC).isoformat()
            provenance = 'Full direct GET.'
        screen(body)
        if name.endswith('.pdf'):
            assert body.startswith(b'%PDF-') and b'%%EOF' in body[-1024:]
            if not held:
                assert len(body) == DEPOSITS[release[:4]][1]
            period = 'mixed reference dates within annual report'
            step = 'annual report; retrospective regional descriptions'
        else:
            assert all(body.count(b'<li>'+county+b'</li>') == 1 for county in COUNTIES)
            period = '2025-09-22'
            step = 'announcement date; effective day not stated'
        receipt = dict(source_row=8,source_name='HIDTA county designations',source_address=address,request='GET; no query',retrieved_utc=retrieved,sha256=digest(body),file_name=name,file_bytes=len(body),release=release,status_in_source='published',terms_file=notices,native_geography='named areas and regional HIDTAs',native_time_step=step,coverage_start=period,coverage_end=period,collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',notes=provenance+' Source: Office of National Drug Control Policy. Do not treat a report year as the effective date of a county designation.')
        (directory/name).write_bytes(body)
        sidecar = directory/(name+'.sidecar.json')
        save_json(sidecar,receipt)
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
