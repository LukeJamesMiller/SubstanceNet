"""Register the three Q-014 attachments without revisiting CBP's browser-only paths."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess

from cbp_seizures import ROOT, SNAPSHOTS, ROW, SOURCE, EVIDENCE, POLICIES, digest, periods, save_json
from derive_cbp_seizures import HISTORICAL, PDF, derive
from index_changed_source import index

REGISTER = ROOT / 'manual/packages/collection-20261204/registration.json'
MANIFEST = 'manifest.json'
PROGRAM = 'collectors/cbp_handoff.py'


def integrate(label, end_month):
    """Match the owner's pinned originals to the pending attachments by public address."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    directory = SNAPSHOTS / label / ROW
    index(label, ROW)
    manifest = json.loads((directory / MANIFEST).read_text())
    assert manifest['end_month'] == end_month
    releases = {record['address']: record['release'] for record in manifest['pending_manual']}
    items = [item for item in json.loads(REGISTER.read_text()) if item['row'] == 23]
    assert {item['source_address'] for item in items} == set(releases)
    assert {Path(item['path']).name for item in items} == {*HISTORICAL, PDF}
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    policies = []
    for filename in POLICIES:
        path = EVIDENCE / filename
        policies.append(dict(path=str(path), sha256=digest((ROOT / path).read_bytes()), accepted=False))
    for item in items:
        path = ROOT / item['path']
        body = path.read_bytes()
        assert digest(body) == item['sha256'] and len(body) == item['file_bytes']
        if path.name in HISTORICAL:
            with path.open(encoding='utf-8-sig', newline='') as stream:
                months = periods(csv.DictReader(stream))
            start, end = months[0], months[-1]
            assert any('2017-01' <= month <= end_month for month in months)
        else:
            assert body.startswith(b'%PDF-')
            start = end = 'not applicable; documentation'
        destination = directory / path.name
        assert not destination.exists()
        destination.write_bytes(body)
        side = directory / (path.name + '.sidecar.json')
        save_json(side, dict(source_row=23, source_name=SOURCE, file_name=path.name, file_bytes=len(body),
            sha256=item['sha256'], source_address=item['source_address'], retrieved_utc=item['retrieved_utc'],
            release=releases[item['source_address']], request='Public attachment; exact manual request not supplied.',
            manual_steps='Owner supplied unchanged CBP attachments under Q-014.', terms_file=policies,
            status_in_source='not stated' if path.name == PDF else 'subject to change; no row-level final status assigned',
            native_geography='CBP area of responsibility', native_time_step='month in fiscal year',
            coverage_start=start, coverage_end=end, collector=dict(path=PROGRAM, commit=revision), snapshot=label,
            notes='Source: U.S. Customs and Border Protection, Nationwide Drug Seizures.'))
        manifest['files'][path.name] = item['sha256']
        manifest['files'][side.name] = digest(side.read_bytes())
    manifest['pending_manual'] = []
    save_json(directory / MANIFEST, manifest)
    derive(label, historical=True)
    index(label, ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    integrate(arguments.snapshot, arguments.end_month)
