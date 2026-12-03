"""Verify the bounded National Highway System metadata investigation."""
import datetime
import hashlib
import html
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).parent
RECEIPTS = ROOT / 'requests.json'
RECORD = ROOT / 'record.md'
LIMIT_BYTES = 10_000_000
REQUEST_COUNT = 24
ROW_FIELDS = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
    'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
    'Native geography', 'Area covered', 'Native time step',
    'First and last period', 'Collection period held', 'Release schedule',
    'Revisions', 'History kept', 'Suppression', 'Definition breaks', 'Size',
    'Rate limits', 'Needs from Luke', 'Result',
)
SENSITIVE_PATTERNS = {
    'Mapbox-token': r'\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+',
    'JWT': r'\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}',
    'cloud-key': r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bAIza[A-Za-z0-9_-]{35}\b',
    'GitHub-token': r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b',
    'private-key': r'-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----',
    'credential-query': r'[?&](?:X-Amz-Signature|X-Goog-Signature|sig|token|access_token|api_key|apikey)=[A-Za-z0-9_.+/-]{12,}',
    'credential-assignment': r'''["']?(?:client_secret|access_token|api_key|apiKey|accessToken)["']?\s*[:=]\s*["'][A-Za-z0-9_.+/-]{20,}["']''',
}


def check_record():
    """Check all 24 field labels, values and relative evidence links."""
    text = RECORD.read_text()
    fields = re.findall(r'^\| ([^|]+?) \| (.+) \|$', text, re.M)
    assert fields[0] == ('Field', 'Finding')
    assert tuple(label for label, description in fields[1:]) == ROW_FIELDS
    assert all(description.strip() for label, description in fields[1:])
    links = re.findall(r'\]\(([^)]+)\)', text)
    for link in links:
        if not urlsplit(link).scheme:
            assert (ROOT / link).is_file(), link
    # Verify that each factual record field names an address or saved source reference.
    fields_with_receipt_references = {'Area covered', 'Terms files', 'Native time step'}
    not_factual_without_source = {'Needs from Luke', 'Result'}
    for label, description in fields[1:]:
        if label not in not_factual_without_source:
            assert '](' in description or label in fields_with_receipt_references, label
    print(f'Record: {len(ROW_FIELDS)} nonempty fields; {len(links)} evidence links checked for references and local targets.')


def check_receipts():
    """Validate receipt integrity, robots order, and the absence of data fetches."""
    records = json.loads(RECEIPTS.read_text())
    assert len(records) == REQUEST_COUNT
    assert len({entry['name'] for entry in records}) == REQUEST_COUNT
    robot_replies = {}
    for entry in records:
        hostname = urlsplit(entry['url']).hostname
        assert hostname and urlsplit(entry['url']).scheme == 'https'
        time_utc = datetime.datetime.fromisoformat(entry['time_utc'])
        assert time_utc.utcoffset() == datetime.timedelta(0)
        if entry['role'] == 'robots':
            assert urlsplit(entry['url']).path == '/robots.txt'
            robot_replies[hostname] = (time_utc, entry['status'])
        else:
            robots_time, robots_status = robot_replies[hostname]
            assert robots_time < time_utc
            assert 200 <= robots_status < 300 or 400 <= robots_status < 500
        assert entry['role'] != 'data'
        assert entry['method'] == 'GET'
        assert not urlsplit(entry['url']).path.lower().endswith('/query')
        assert 'status' in entry
        content = (ROOT / entry['body']).read_bytes()
        assert len(content) == entry['bytes'] <= LIMIT_BYTES
        assert hashlib.sha256(content).hexdigest() == entry['sha256']
    assert {entry['body'] for entry in records} == {path.name for path in ROOT.glob('*.response')}
    print(f'Receipts: {REQUEST_COUNT} unique documentation, terms and robots requests with address, UTC time, status and verified SHA-256; zero feature or bulk requests.')
    print(f'Size cap: all {REQUEST_COUNT} bodies at most {LIMIT_BYTES:,} bytes; largest {max(entry["bytes"] for entry in records):,} bytes.')
    return {entry['name']: entry for entry in records}


def check_source_facts(records):
    """Cross-check specific claims against the service and publication receipts."""
    ntad_item = json.loads((ROOT / 'ntad-item.response').read_text())
    old_item = json.loads((ROOT / 'fhwa-item.response').read_text())
    ntad_layer = json.loads((ROOT / 'ntad-layer.response').read_text())
    old_service = json.loads((ROOT / 'fhwa-service.response').read_text())
    xml = ElementTree.parse(ROOT / 'ntad-iso.response')
    clause = 'The original metadata entry cannot be modified or deleted from any data transfer.'
    assert ntad_item['owner'] == 'USDOT_BTS'
    assert '2025.08.08' in ntad_item['licenseInfo'] and clause in ntad_item['licenseInfo']
    assert '2024.05.01' in old_item['licenseInfo'] and clause in old_item['licenseInfo']
    assert ntad_item['licenseInfo'] == ntad_layer['copyrightText']
    assert 'As needed' in [node.text for node in xml.iter()]
    assert [node.text for node in xml.iter('ptvctcnt')] == ['491781']
    assert ntad_layer['geometryType'] == old_service['layers'][0]['geometryType'] == 'esriGeometryPolyline'
    assert old_service['layers'][0]['id'] == 16
    assert ntad_layer['objectIdField'] == 'OBJECTID'
    assert ntad_layer['extent']['spatialReference']['wkid'] == 4326
    assert ntad_layer['maxRecordCount'] == 2000
    assert {'STFIPS', 'CTFIPS', 'NHS', 'STATUS', 'YEAR', 'VERSION'} <= {field['name'] for field in ntad_layer['fields']}
    assert records['bts-archive']['status'] == 403
    for requested, robots, delay in [('ntad-portal', 'geodata-robots', 60), ('data-gov-search', 'data-gov-robots', 10)]:
        request_time = datetime.datetime.fromisoformat(records[requested]['time_utc'])
        robots_time = datetime.datetime.fromisoformat(records[robots]['time_utc'])
        assert (request_time - robots_time).total_seconds() >= delay
    print('Release and schema: version labels, exact metadata clause, geometry type, spatial reference, feature identifier, advertised object and response counts, local robots timing and archive failure cross-checked.')
    print('Outstanding: released features, geographic coverage, actual archive sizes, earlier edition inventory and owner approval; not verified by these checks.')


def scan_credentials():
    """Scan artifacts for credentials without returning any matching values."""
    counts = {}
    scanned = 0
    for candidate in sorted(ROOT.iterdir()):
        assert not candidate.is_symlink()
        if not candidate.is_file() or candidate.name in {'check_evidence.py', 'probe.py'}:
            continue
        text = candidate.read_bytes().decode('utf-8', errors='replace')
        variants = {text, html.unescape(unquote(unquote(text))).replace('\\"', '"')}
        for label, pattern in SENSITIVE_PATTERNS.items():
            count = max(len(re.findall(pattern, variant, re.I)) for variant in variants)
            if count:
                counts[(candidate.name, label)] = count
        scanned += 1
    assert not counts, f'Sensitive pattern matches by path and type: {counts}'
    print(f'Credential scan: {scanned} evidence/report files, zero detected matches in raw and decoded text. No quarantine or redactions needed.')


if __name__ == '__main__':
    scan_credentials()
    check_record()
    check_source_facts(check_receipts())
