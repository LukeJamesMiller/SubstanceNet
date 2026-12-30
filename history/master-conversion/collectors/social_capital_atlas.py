"""Collect the single authorized Atlas county release with the license and codebook."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import urlsplit
from tempfile import TemporaryDirectory

from census_gazetteer import ROOT, SNAPSHOTS, digest, save_json
from census_health_insurance import screen

EVIDENCE = ROOT / 'access_test/row_53'
DOCUMENTS = next(EVIDENCE.glob('research*aeed8d4d4d9f'))
COUNTY = next(EVIDENCE.glob('research*82846d8c00d9'))
sys.path.insert(0, str(DOCUMENTS))
import probe_documents as transport

ROW = 'row_53'
RELEASE = 'August 1, 2022 Social Capital Atlas'
NAME = 'Opportunity Insights Social Capital Atlas'
COUNTY_FILE = 'social_capital_county.csv'
FILES = {'license.pdf': (DOCUMENTS, 'license'), 'readme.pdf': (DOCUMENTS, 'readme'),
         COUNTY_FILE: (COUNTY, 'county')}


def retrieve(reference):
    """Follow only the exact previously approved destination; never serialize the signed URL."""
    broker = {}
    _body, location = transport.safe_request(reference['public_request'], broker)
    assert broker['status'] == 302, f"Broker status {broker['status']}"
    target = urlsplit(location)
    assert (target.scheme, target.netloc, target.path) == ('https', reference['destination_host'], reference['destination_path'])
    assert target.query and not target.fragment
    time.sleep(transport.MINIMUM_INTERVAL)
    receipt = {}
    payload, _redirect = transport.safe_request(location, receipt)
    assert receipt['status'] == 200 and payload, f"Storage status {receipt['status']}"
    return payload, receipt['retrieved_utc']


def collect(label, end_month):
    """Register complete publisher originals in the first snapshot; use the approved route on updates."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label) and end_month >= '2022-08'
    destination = SNAPSHOTS / label / ROW
    assert not destination.exists()
    initial = label == 'first-2025-12'
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if not initial:
        for host in (transport.PACKAGE_ROBOTS, f'https://{transport.STORAGE}/robots.txt'):
            receipt = {}
            body, _redirect = transport.safe_request(host, receipt)
            assert transport.rules_allow(receipt['status'], body), 'Review current robots rules'
    with TemporaryDirectory(dir=destination.parent) as scratch:
        stage = Path(scratch) / ROW
        stage.mkdir()
        for filename, (directory, handle) in FILES.items():
            evidence = directory / 'evidence'
            reference = json.loads((evidence / f'{handle}-destination.json').read_text())
            if initial:
                payload = (evidence / filename).read_bytes()
                assert len(payload) == reference['bytes'] and digest(payload) == reference['sha256']
                timestamp = reference['retrieved_utc']
            else:
                payload, timestamp = retrieve(reference)
            if filename == 'license.pdf':
                assert digest(payload) == reference['sha256'], 'License changed; stop before data download'
                terms = dict(path=str((destination / filename).relative_to(ROOT)), sha256=digest(payload), authorization='Q-029')
            if filename.endswith('.pdf'):
                assert payload.startswith(b'%PDF-')
            else:
                assert payload.startswith(b'county,county_name,')
            screen(payload)
            assert not transport.CREDENTIAL.search(payload)
            (stage / filename).write_bytes(payload)
            save_json(stage / (filename + '.sidecar.json'), dict(source_row=53, source_name=NAME,
                source_address=reference['public_request'], request=dict(method='GET', destination_host=reference['destination_host'],
                destination_path=reference['destination_path'], query=transport.WITHHELD), retrieved_utc=timestamp,
                file_name=filename, sha256=digest(payload), file_bytes=len(payload), release=RELEASE, status_in_source='not stated',
                terms_file=terms, native_geography='county', native_time_step='static', coverage_start='not stated',
                coverage_end='not stated', collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=revision), snapshot=label,
                manual_steps='none', notes=('Whole verified publisher response from '+str(evidence.relative_to(ROOT)) if initial else 'Fresh publisher response')))
        citations = (COUNTY / 'citations.md').read_bytes().split(b'```text\n')[1].split(b'```')[0]
        (stage / 'citations.txt').write_bytes(citations)
        files = {path.name: digest(path.read_bytes()) for path in stage.iterdir()}
        save_json(stage / 'manifest.json', dict(snapshot=label, end_month=end_month, snapshot_date=datetime.now(UTC).date().isoformat(), files=files))
        stage.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
