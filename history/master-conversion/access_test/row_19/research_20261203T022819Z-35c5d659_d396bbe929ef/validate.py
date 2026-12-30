"""Validate row 19 provenance, evidence limits, and selected catalog facts."""
from collections import Counter
import datetime
import hashlib
import json
from pathlib import Path
import re

from probe import ARTIFACTS, LIMIT, LOG, REQUEST_LIMIT, screen

RECORD = ARTIFACTS / 'record.md'
CATALOG = ARTIFACTS / 'evidence/catalog-substate.json'
REQUIRED_FIELDS = ('Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
                   'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
                   'Native geography', 'Area covered', 'Native time step',
                   'First and last period', 'Collection period held', 'Release schedule',
                   'Revisions', 'History kept', 'Suppression', 'Definition breaks', 'Size',
                   'Rate limits', 'Needs from Luke', 'Result')
EXPECTED_DATA_IDS = {'rm7a-84gv', 'pvqa-v9a4', 'tzbx-w9xp', 'cv7q-ntie', 'nnik-wabh'}


def validate_requests():
    """Check all saved bodies against logged provenance and rescreen them."""
    records = [json.loads(line) for line in LOG.read_text().splitlines()]
    assert len(records) == REQUEST_LIMIT
    assert len({record['url'] for record in records}) == REQUEST_LIMIT
    logged_paths = set()
    status_counts = Counter()
    for record in records:
        assert record['url'].startswith('https://')
        assert datetime.datetime.fromisoformat(record['utc']).utcoffset() == datetime.timedelta(0)
        status_counts.update([str(record.get('status', 'connection error'))])
        if 'path' not in record:
            assert record.get('error')
            continue
        body_path = ARTIFACTS / record['path']
        body = body_path.read_bytes()
        assert len(body) == record['size'] <= LIMIT
        assert hashlib.sha256(body).hexdigest() == record['sha256']
        screen(body)
        logged_paths.add(body_path)
    assert logged_paths == set((ARTIFACTS / 'evidence').iterdir())
    print(f'{len(records)} request records; {len(logged_paths)} bodies verified. HTTP outcomes: {dict(status_counts)}.')


def validate_catalog():
    """Check completeness of the returned query and the cited metadata types."""
    catalog = json.loads(CATALOG.read_bytes())
    assert len(catalog['results']) == catalog['resultSetSize'] == 217
    resources = {entry['resource']['id']: entry['resource'] for entry in catalog['results']}
    assert EXPECTED_DATA_IDS.issubset(resources)
    for resource_id in EXPECTED_DATA_IDS:
        assert resources[resource_id]['type'] == 'href'
    assert 'no longer available' in resources['cv7q-ntie']['description']
    for resource in resources.values():
        assert not ('substate' in resource['name'].lower() and '2021' in resource['name'])
    print('217 catalog hits verified; five cited edition leads are link records, and the withdrawal statement is present.')


def validate_record():
    """Check the complete record schema, local links and credential screen."""
    markdown = RECORD.read_text()
    table_rows = []
    for line in markdown.splitlines():
        fields = line.split('|')
        if len(fields) == 4 and fields[1].strip() not in ('Field', '---'):
            table_rows.append((fields[1].strip(), fields[2].strip()))
    assert tuple(field for field, finding in table_rows) == REQUIRED_FIELDS
    assert all(finding for field, finding in table_rows)
    for local_link in re.findall(r'\]\(([^)]+)\)', markdown):
        assert (ARTIFACTS / local_link).is_file(), local_link
    for file_path in ARTIFACTS.iterdir():
        if file_path.is_file():
            screen(file_path.read_bytes())
    print('24 fields nonempty; inline local links resolve; no credential-pattern matches.')


if __name__ == '__main__':
    validate_requests()
    validate_catalog()
    validate_record()
