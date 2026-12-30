"""Validate response provenance, extract public metadata, and write evidence indexes."""

import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ElementTree

from probe import EVIDENCE, LIMIT, MAX_REQUESTS, ROOT, credential_matches

SIGNED_QUERY_PATTERN = rb'(?i)[?&](?:X-Amz-Signature|X-Goog-Signature|Signature)=[A-Za-z0-9%_+/=-]{20,}'
EXPECTED_FIELDS = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
    'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
    'Native geography', 'Area covered', 'Native time step', 'First and last period',
    'Collection period held', 'Release schedule', 'Revisions', 'History kept',
    'Suppression', 'Definition breaks', 'Size', 'Rate limits', 'Needs from Luke', 'Result',
)
VERSION_URL = 'https://dataverse.harvard.edu/api/datasets/3239428/versions'


def load_response(name):
    """Read the provider's JSON body, not its local request manifest."""
    return json.loads((EVIDENCE / (name + '.body')).read_bytes())


def verify_requests():
    """Verify saved content and output all observed request results."""
    manifests = list(EVIDENCE.glob('*.json'))
    assert len(manifests) == MAX_REQUESTS
    requests = []
    for manifest in manifests:
        entry = json.loads(manifest.read_text())
        requests.append((entry['retrieved_utc'], manifest.stem, entry))
        assert entry['request'].startswith('https://')
        assert entry['retrieved_utc'].endswith('+00:00')
        if entry['body'] is not None:
            content = (EVIDENCE / entry['body']).read_bytes()
            assert len(content) == entry['bytes'] <= LIMIT
            assert hashlib.sha256(content).hexdigest() == entry['sha256']
        else:
            assert entry['method'] == 'HEAD' and entry['status'] == 400
    assert len(list(EVIDENCE.glob('*.body'))) == 22
    lines = ['# Row 51 request ledger\n',
             'All times are UTC. The linked JSON records contain request addresses, response headers, body paths, and SHA-256 hashes where a body exists.\n',
             '| Request | UTC time | Address | HTTP status | Saved bytes | Body |',
             '|---|---|---|---:|---:|---|']
    for retrieved, name, entry in sorted(requests):
        saved = entry['body']
        body_link = f'[{saved}](evidence/{saved})' if saved else 'Header reply only'
        count = str(entry['bytes']) if saved else '—'
        line = (f'| [{entry["method"]} {name}](evidence/{name}.json) | {retrieved} | '
                f'<{entry["request"]}> | {entry["status"]} | {count} | {body_link} |')
        lines.append(line)
    (ROOT / 'requests.md').write_text('\n'.join(lines) + '\n')
    print(f'Request provenance passed: {len(requests)} records, 22 hashed bodies and 2 header replies.')


def verify_versions():
    """Validate published version metadata and document the advertised release files."""
    version_list = load_response('dv-versions')['data']
    assert [version['versionNumber'] for version in version_list] == list(range(20, 0, -1))
    lines = ['# Row 51 Dataverse release inventory\n',
             f'From the [Dataverse versions API]({VERSION_URL}). Dates are UTC. Version file sizes are advertised, not measured. The table shows the returns file only.\n',
             '| Version | Release time | President returns file | File ID | TSV bytes | Original CSV bytes |',
             '|---|---|---|---:|---:|---:|']
    in_period_files = {}
    in_period_versions = 0
    for version in reversed(version_list):
        assert version['versionState'] == 'RELEASED' and version['license']['rightsIdentifier'] == 'CC0-1.0'
        assert version['guestbookId'] == 458
        time = version['releaseTime']
        files = [entry['dataFile'] for entry in version['files']]
        returns_files = [file for file in files if file['filename'].startswith('countypres_')]
        assert len(returns_files) == 1
        returns = returns_files[0]
        lines.append(f'| {version["versionNumber"]}.{version["versionMinorNumber"]} | {time} | '
                     f'{returns["filename"]} | {returns["id"]} | {returns["filesize"]:,} | {returns["originalFileSize"]:,} |')
        if '2017-01-01' <= time < '2026-01-01':
            in_period_versions += 1
            for file in files:
                in_period_files[file['id']] = file
    original_sizes = [file.get('originalFileSize', file['filesize']) for file in in_period_files.values()]
    dataverse_sizes = [file['filesize'] for file in in_period_files.values()]
    assert in_period_versions == 17 and len(in_period_files) == 22
    assert sum(original_sizes) == 105201177 and max(original_sizes) == 8802642
    assert sum(dataverse_sizes) == 112720895 and max(dataverse_sizes) == 10135590
    (ROOT / 'versions.md').write_text('\n'.join(lines) + '\n')
    print('Release inventory passed: 20 releases, 17 in period, 22 distinct in-period files.')


def verify_license_metadata_and_barrier():
    """Check current license and file facts without misclassifying metadata as returns."""
    latest = load_response('dataset-api')['data']['latestVersion']
    assert latest['versionNumber'] == 20 and latest['license']['name'] == 'CC0 1.0'
    assert b'irrevocably and unconditionally waives' in (EVIDENCE / 'cc0.body').read_bytes()
    assert b'10.7910/DVN/VOQCHQ' in (EVIDENCE / 'mit-index.body').read_bytes()
    assert sum(entry['dataFile'].get('originalFileSize', entry['dataFile']['filesize'])
               for entry in latest['files']) == 10229392
    assert latest['files'][0]['dataFile']['originalFileSize'] == 10222208
    guestbook = load_response('dv-guestbook')['data']
    assert guestbook['id'] == 458 and guestbook['enabled'] is True
    for field in ('emailRequired', 'nameRequired', 'institutionRequired', 'positionRequired'):
        assert guestbook[field] is True
    assert load_response('methodology')['status'] == 'ERROR'
    assert 'guestbookID 458' in load_response('methodology')['message']
    ddi = ElementTree.parse(EVIDENCE / 'file-ddi.body')
    assert ddi.findtext('.//{*}caseQnty') == '94151' and ddi.findtext('.//{*}varQnty') == '12'
    columns = ddi.findall('.//{*}var')
    assert {column.attrib['name'] for column in columns} == {
        'year', 'state', 'state_po', 'county_name', 'county_fips', 'office',
        'candidate', 'party', 'candidatevotes', 'totalvotes', 'version', 'mode'
    }
    print('Current metadata checks passed: publisher DOI, CC0, guestbook requirements, size, and DDI dimensions. No vote or methodology data access succeeded.')


def verify_record_and_scan():
    """Check record structure, linked local evidence, and common secret patterns."""
    record = (ROOT / 'record.md').read_text()
    fields = re.findall(r'^\| ([^|]+?) \| (.+?) \|$', record, re.MULTILINE)[1:]
    assert tuple(field for field, value in fields) == EXPECTED_FIELDS
    for link in re.findall(r'\]\(([^)]+)\)', record):
        if not link.startswith('https://'):
            assert (ROOT / link.split('#', 1)[0]).exists(), link
    scanned = 0
    for path in ROOT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            data = path.read_bytes()
            assert not credential_matches(data), path.relative_to(ROOT)
            assert not re.search(SIGNED_QUERY_PATTERN, data), path.relative_to(ROOT)
            scanned += 1
    print(f'Record check passed: 24 nonempty fields and valid local links. Credential scan passed: {scanned} artifacts, zero configured pattern matches.')


def main():
    """Run all row-specific checks."""
    verify_requests()
    verify_versions()
    verify_license_metadata_and_barrier()
    verify_record_and_scan()


if __name__ == '__main__':
    main()
