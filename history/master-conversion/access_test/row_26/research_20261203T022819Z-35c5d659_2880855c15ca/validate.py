"""Verify row 26 evidence offline and optionally render its request log table."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit
import zipfile

from pypdf import PdfReader, __version__

from probe import AGENT, BODY_PATTERNS, LIMIT, LOG, OTHER_PATTERN, QUARANTINE, REDACTION, ROOT

EVIDENCE_ROOT = ROOT / 'evidence'
RECORD = ROOT / 'record.md'
TABLE_MARKER = '<!-- REQUEST TABLE -->'
TABLE_END = '<!-- END REQUEST TABLE -->'
REUSED = ROOT.parents[1] / 'row_16'
REUSED_BODIES = {'cms-robots': 'cms-robots.txt', 'hhs-robots': 'hhs-robots.txt', 'cms-privacy': 'cms-privacy.sanitized.txt', 'works-current': 'works-current.txt'}
HEADER_LABELS = {
    'bulk-current-month': (200, 1130479129),
    'bulk-current-week': (200, 9425399),
    'bulk-current-deactivated': (200, 2693475),
    'bulk-dec2025-v1': (404, 10),
    'bulk-dec2025-v2': (404, 10),
    'bulk-oct2026-v2': (404, 10),
}
REDACTED_LABELS = {'cms-dissemination', 'registry-documentation-script'}
AUDIT_SESSION_PATTERN = re.compile(rb'(?i)\b(?:p_sid|csrf_token|jfwid)=[A-Za-z0-9_-]{8,}')
REQUIRED_FIELDS = ('Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files', 'Terms result', 'Automated access', 'Attribution wording', 'Test fetch', 'Native geography', 'Area covered', 'Native time step', 'First and last period', 'Collection period held', 'Release schedule', 'Revisions', 'History kept', 'Suppression', 'Definition breaks', 'Size', 'Rate limits', 'Needs from Luke', 'Result')


def normalize(text):
    """Normalize extracted whitespace for quote checks without modifying saved responses."""
    return ' '.join(text.split())


def check_response_integrity(entries):
    """Verify URLs, UTC timestamps, original and public hashes, and the ten-megabyte cap."""
    assert len(entries) == 23
    assert len({entry['label'] for entry in entries}) == len(entries)
    bodies = set()
    for entry in entries:
        parsed = urlsplit(entry['address'])
        assert parsed.scheme == 'https' and parsed.hostname and parsed.username is None
        assert datetime.fromisoformat(entry['utc']).utcoffset().total_seconds() == 0
        assert entry['user_agent'] == AGENT and 'error' not in entry
        if entry['method'] == 'HEAD':
            assert 'published' not in entry and 'original' not in entry
            continue
        published = entry['published']
        path = ROOT / published['file']
        assert path.parent == EVIDENCE_ROOT and not path.is_symlink()
        content = path.read_bytes()
        assert len(content) == published['bytes'] <= LIMIT
        assert sha256(content).hexdigest() == published['sha256']
        if 'redactions' not in entry:
            assert entry['original'] == {key: published[key] for key in ('sha256', 'bytes')}
            assert '.sanitized.' not in path.name
        else:
            assert entry['label'] in REDACTED_LABELS and entry['private_original_verified']
            assert '.sanitized.' in path.name and sum(entry['redactions'].values()) == 1
            assert entry['original']['bytes'] <= LIMIT and entry['original']['sha256'] != published['sha256']
        bodies.add(path)
    assert len(bodies) == 17 and bodies == set(EVIDENCE_ROOT.iterdir())
    print('Provenance, hashes and size passed: 23 logged requests, 17 saved bodies and 6 header replies.')


def check_private_originals(entries, verify_private):
    """Check optional quarantine originals and compare redactions without printing secrets."""
    assert {entry['label'] for entry in entries if 'redactions' in entry} == REDACTED_LABELS
    if not verify_private:
        return []
    values = []
    assert QUARANTINE.stat().st_mode & 0o077 == 0
    for entry in entries:
        if 'redactions' not in entry:
            continue
        private_path = QUARANTINE / (entry['label'] + '.body')
        assert private_path.stat().st_mode & 0o077 == 0
        private = private_path.read_bytes()
        assert len(private) == entry['original']['bytes'] and sha256(private).hexdigest() == entry['original']['sha256']
        corrected = private
        for key, expected in entry['redactions'].items():
            pattern = BODY_PATTERNS[key]
            values.extend(match.group() for match in pattern.finditer(private))
            corrected, count = pattern.subn(REDACTION, corrected)
            assert count == expected
        assert corrected == (ROOT / entry['published']['file']).read_bytes()
    print('Private comparison passed: two account-only originals and two single-value minimal redactions.')
    return values


def check_disclosure(entries):
    """Verify key statements in the saved product disclosures and the earlier agency policies."""
    assert __version__ == '5.9.0'
    for label, page_count in {'cms-disclosure-notice': 4, 'data-readme': 21, 'foia-elements': 4}.items():
        pdf = PdfReader(ROOT / entries[label]['published']['file'])
        assert len(pdf.pages) == page_count
        extracted = normalize(' '.join(page.extract_text() for page in pdf.pages))
        if label == 'cms-disclosure-notice':
            assert 'There will be no charge to download the files.' in extracted
        if label == 'data-readme':
            assert 'This file will replace the file provided the previous month' in extracted
            for marker in ('$$$$$$$$$', '*********', '========='):
                assert marker in extracted
    text = (ROOT / entries['cms-dissemination']['published']['file']).read_text()
    assert 'In September 2007, CMS began disclosing NPPES' in text
    assert 'Starting June 18, 2018' in text
    assert 'CMS suggests that only the same data be displayed for those deactivated NPIs' in text
    app = (ROOT / entries['registry-documentation-script']['published']['file']).read_text()
    for fragment in ('/api/?version=2.1', 'The API retrieves data from NPPES daily.', 'maximum of 200 results per request', 'up to 1000 records', '1,200 records over six requests'):
        assert fragment in app
    for label, body_name in REUSED_BODIES.items():
        metadata = json.loads((REUSED / 'requests' / (label + '.json')).read_text())
        content = (REUSED / 'evidence' / body_name).read_bytes()
        expected_hash = metadata['sha256']
        if label == 'cms-privacy':
            redactions = json.loads((REUSED / 'redactions.json').read_text())
            sanitized, = [item for item in redactions if item['original_response']['address'] == metadata['address']]
            assert sanitized['original_response']['sha256'] == expected_hash
            expected_hash = sanitized['sanitized_sha256']
            assert expected_hash in RECORD.read_text()
        assert sha256(content).hexdigest() == expected_hash
        for value in ('address', 'utc', 'sha256'):
            assert metadata[value] in RECORD.read_text()
    print('Product and policy citations checked: three readable PDFs, CMS HTML, registry text and four reused policy hashes.')


def check_data(entries):
    """Check the smallest numerical response and distinguish observed headers from index-only links."""
    sample = entries['registry-organization']
    assert sample['status'] == 200 and sample['published']['bytes'] == 1282
    assert sample['headers']['Content-Type'] == 'application/json'
    query = parse_qs(urlsplit(sample['address']).query)
    assert query['limit'] == ['1'] and query['version'] == ['2.1'] and query['enumeration_type'] == ['NPI-2']
    response = json.loads((ROOT / sample['published']['file']).read_text())
    assert set(response) == {'result_count', 'results'}
    assert response['result_count'] == len(response['results']) == 1
    provider, = response['results']
    assert provider['number'] == '1881018208' and provider['enumeration_type'] == 'NPI-2'
    assert provider['basic']['organization_name'] == 'MAYO CLINIC'
    assert provider['basic']['status'] == 'A' and provider['basic']['enumeration_date'] == '2014-02-05'
    assert provider['basic']['last_updated'] == '2021-04-12'
    addresses = {address['address_purpose']: address for address in provider['addresses']}
    assert set(addresses) == {'LOCATION', 'MAILING'}
    assert {address['postal_code'] for address in addresses.values()} == {'559050001'}
    assert {address['state'] for address in addresses.values()} == {'MN'}
    taxonomy, = provider['taxonomies']
    assert taxonomy['code'] == '261QM1300X' and taxonomy['primary'] is True
    assert taxonomy['desc'] == 'Clinic/Center, Multi-Specialty'
    for label, expected in HEADER_LABELS.items():
        entry = entries[label]
        assert entry['method'] == 'HEAD'
        assert (entry['status'], int(entry['headers']['Content-Length'])) == expected
        if entry['status'] == 200:
            assert entry['headers']['Content-Type'] == 'application/zip'
    catalog = json.loads((ROOT / entries['hhs-catalog']['published']['file']).read_text())
    assert catalog['resultSetSize'] == 0 and catalog['results'] == []
    index = (ROOT / entries['bulk-index']['published']['file']).read_text()
    links = re.findall(r'href="?(?:\./)([^\'" >]+\.zip)', index.replace("'", '"'))
    assert len(links) == 6 and sum('_Weekly_' in link for link in links) == 4
    assert 'Effective 03/03/2026' in index
    for label in ('bulk-current-month', 'bulk-current-week', 'bulk-current-deactivated'):
        assert Path(urlsplit(entries[label]['address']).path).name in links
    assert 109 * HEADER_LABELS['bulk-current-month'][1] == 123222225061
    assert not any(zipfile.is_zipfile(path) for path in EVIDENCE_ROOT.iterdir())
    print('One active organization, two text ZIP fields, one primary taxonomy, six bulk header results and six current index links passed.')


def render_requests(entries):
    """Generate the Markdown view directly from the saved request provenance."""
    rows = ['| Request and address | UTC | HTTP | Bytes retained or HEAD Content-Length | Saved response |', '|---|---|---:|---:|---|']
    for entry in entries:
        if entry['method'] == 'HEAD':
            length = entry['headers'].get('Content-Length', 'not stated')
            attachment = '[Recorded headers](requests.jsonl)'
        else:
            body = entry['published']
            length = str(body['bytes'])
            label = 'Sanitized copy' if 'redactions' in entry else 'Original'
            attachment = f"[{label}]({body['file']}); `{body['sha256']}`"
        rows.append(f"| {entry['method']} <{entry['address']}> | {entry['utc']} | {entry['status']} | {length} | {attachment} |")
    record = RECORD.read_text()
    generated = TABLE_MARKER + '\n\n' + '\n'.join(rows) + '\n\n' + TABLE_END
    if TABLE_END in record:
        before, rest = record.split(TABLE_MARKER, 1)
        after = rest.split(TABLE_END, 1)[1]
        RECORD.write_text(before + generated + after)
    else:
        RECORD.write_text(record.replace(TABLE_MARKER, generated))


def check_record_and_credentials(values):
    """Check row fields, request links and candidate-specific files for credentials."""
    text = RECORD.read_text()
    fields = dict(re.findall(r'^\| ([^|]+?) \| ([^|]+?) \|$', text, re.M))
    assert all(field in fields and fields[field].strip() for field in REQUIRED_FIELDS)
    assert TABLE_MARKER in text and TABLE_END in text
    assert len(re.findall(r'^\| (?:GET|HEAD) <https://', text, re.M)) == 23
    for linked_path in re.findall(r'\]\(([^):#]+\.[a-z0-9]+)(?:#[^)]*)?\)', text):
        assert (ROOT / linked_path).exists(), linked_path
    scanned = 0
    for path in sorted(ROOT.rglob('*')):
        if not path.is_file():
            continue
        assert not path.is_symlink()
        content = path.read_bytes()
        assert not any(value in content for value in values), path.relative_to(ROOT)
        assert not BODY_PATTERNS['mapbox-token'].search(content), path.relative_to(ROOT)
        assert not AUDIT_SESSION_PATTERN.search(content), path.relative_to(ROOT)
        assert not OTHER_PATTERN.search(content), path.relative_to(ROOT)
        scanned += 1
    print(f'{len(REQUIRED_FIELDS)} required row fields, local citations and all 23 request links checked. {scanned} files scanned: zero residual detected credentials.')


def main():
    """Run the access checks without new source requests."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-private', action='store_true')
    parser.add_argument('--render-requests', action='store_true')
    options = parser.parse_args()
    entries = [json.loads(line) for line in LOG.read_text().splitlines()]
    entries_by_label = {entry['label']: entry for entry in entries}
    check_response_integrity(entries)
    values = check_private_originals(entries, options.verify_private)
    check_disclosure(entries_by_label)
    check_data(entries_by_label)
    if options.render_requests:
        render_requests(entries)
    check_record_and_credentials(values)


if __name__ == '__main__':
    main()
