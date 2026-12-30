"""Check the record, source metadata, saved response provenance, and artifact screen."""
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re

from probe import ARTIFACTS, LIMIT, REQUEST_LIMIT, screen

RECORD = 'record.md'
LOG = 'requests.jsonl'
EVIDENCE = 'evidence'
CATALOG = 'teds-short.json'
BROAD_CATALOG = 'catalog-teds.json'
METRO_QUERY = 'teds-msa-catalog.json'
ARCHIVE_PROFILE = 'report-archive-profile.json'
EXPECTED_FIELDS = ('Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
                   'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
                   'Native geography', 'Area covered', 'Native time step', 'First and last period',
                   'Collection period held', 'Release schedule', 'Revisions', 'History kept',
                   'Suppression', 'Definition breaks', 'Size', 'Rate limits', 'Needs from Luke', 'Result')
EXACT_DENIAL_LABELS = ('series-samhsa.html', 'latest-confirmed-report.html', 'teds-detailed-2021.html',
                       'legacy-2004-current.html', 'terms-data.html', 'library-terms.html',
                       'searchable-teds-library.html', 'teds-puf-lead.html', 'teds-annual-2023-lead.html')
ARCHIVE_FIELDS = ('Update Date', 'Metadata Updates', 'Archive Link')
EDITION_IDS = {
    '2016': 'j5yp-8d4c', '2017': '8sc2-zngt', '2018': 'atxd-669z', '2019': 'n7fy-qrjg',
    '2020': '7pdz-5es7', '2021': 'gsvn-yyy3', '2022': 'jqdg-y95v',
}


def check_record():
    """Check required fields plus local, inline, and named citation targets."""
    text = (ARTIFACTS / RECORD).read_text()
    rows = re.findall(r'^\| ([^|]+?) \| ([^|]+?) \|$', text, re.M)
    assert rows.pop(0) == ('Field', 'Finding')
    assert tuple(name for name, value in rows) == EXPECTED_FIELDS
    assert all(value.strip() for name, value in rows)
    targets = dict(re.findall(r'^\[([^\]]+)\]: (\S+)$', text, re.M))
    assert set(re.findall(r'\]\[([^\]]+)\]', text)) <= set(targets)
    for target in list(targets.values()) + re.findall(r'\]\(([^)]+)\)', text):
        if not target.startswith('https://'):
            assert (ARTIFACTS / target).is_file(), target
    return len(rows)


def check_response_provenance():
    """Recalculate hashes and sizes and confirm the documented redirect and failures."""
    records_by_label = {}
    saved_paths = set()
    largest = 0
    for line in (ARTIFACTS / LOG).read_text().splitlines():
        request = json.loads(line)
        assert request['url'].startswith('https://')
        assert datetime.fromisoformat(request['utc']).utcoffset() == timedelta(0)
        assert request['label'] not in records_by_label
        records_by_label[request['label']] = request
        body_path = ARTIFACTS / request['path']
        original_bytes = body_path.read_bytes()
        assert len(original_bytes) == request['size'] <= LIMIT
        assert hashlib.sha256(original_bytes).hexdigest() == request['sha256']
        largest = max(largest, len(original_bytes))
        saved_paths.add(body_path)
    for label in EXACT_DENIAL_LABELS:
        assert records_by_label[label]['status'] == 403
        assert records_by_label[label]['size'] == 118
    assert records_by_label['legacy-2004-study.html']['status'] == 301
    assert records_by_label['legacy-2004-www.html']['status'] == 301
    assert records_by_label['legacy-2004-www.html']['headers']['Location'] == records_by_label['legacy-2004-current.html']['url']
    assert saved_paths == set((ARTIFACTS / EVIDENCE).iterdir())
    assert len(records_by_label) <= REQUEST_LIMIT
    return len(records_by_label), largest


def check_catalog():
    """Cross-check reported edition labels and distinguish the metadata archive from data."""
    evidence = ARTIFACTS / EVIDENCE
    catalog = json.loads((evidence / CATALOG).read_text())
    broad_catalog = json.loads((evidence / BROAD_CATALOG).read_text())
    metro_catalog = json.loads((evidence / METRO_QUERY).read_text())
    archive_profile = json.loads((evidence / ARCHIVE_PROFILE).read_text())
    assert len(catalog['results']) == catalog['resultSetSize'] == 114
    assert len(broad_catalog['results']) == 250 and broad_catalog['resultSetSize'] == 2345
    assert metro_catalog['resultSetSize'] == len(metro_catalog['results']) == 0
    resources = {}
    for item in catalog['results']:
        resource = item['resource']
        resources[resource['id']] = resource
    for year, identifier in EDITION_IDS.items():
        resource = resources[identifier]
        assert year in resource['name'] and resource['type'] == 'href'
        assert 'Admission' in resource['name']
    assert 'Detailed Tables' in resources['fr5x-k794']['name']
    assert '1992' in resources['a8q5-8qe6']['description']
    assert all(field in [column['name'] for column in archive_profile['columns']] for field in ARCHIVE_FIELDS)


def check_artifact_screen():
    """Scan every importable file, including logs, source records, and scripts."""
    artifact_count = 0
    for artifact in ARTIFACTS.rglob('*'):
        if artifact.is_file():
            screen(artifact.read_bytes())
            artifact_count += 1
    return artifact_count


if __name__ == '__main__':
    count_fields = check_record()
    count_responses, maximum_bytes = check_response_provenance()
    check_catalog()
    count_artifacts = check_artifact_screen()
    print(f'{count_fields} nonempty fields with valid Markdown link targets')
    print(f'{count_responses} logged requests and response bodies verified; largest {maximum_bytes} bytes')
    print('Seven report-edition labels (2016–2022), 2021 tables entry, 1992 lead, and metadata-only archive fields checked')
    print(f'{count_artifacts} artifacts screened without a credential-pattern match')
