"""Collect a dated HUD national Fair Market Rent workbook into a private workspace."""
import argparse
from datetime import UTC, datetime
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from zipfile import ZipFile

USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
HOSTS = {'hud-user': 'www.huduser.gov', 'hud-documents': 'docs.huduser.gov'}
SCHEDULES = {
    2025: ('/portal/datasets/fmr/fmr2025/FY25_FMRs.xlsx', '2024-08-14', '2024-10-01', '2024-18002'),
    2026: ('/portal/datasets/fmr/fmr2026/FY26_FMRs.xlsx', '2025-08-22', '2025-10-01', '2025-16060'),
}
POLICIES = (
    'access_test/row_05/evidence/hud-pub.pdf',
    'access_test/row_05/evidence/hud-govern.pdf',
    'access_test/row_04/evidence/q002-hud-robots.txt',
)
DOCUMENTS_ROBOTS = ('access_test/row_40/research_20261203T022819Z-35c5d659_592b2e656b75/'
                    'evidence/docs-huduser-robots.txt')
MAX_BYTES = 32 * 1024 * 1024
MAX_EXPANDED_BYTES = 128 * 1024 * 1024
REQUIRED_PACKAGE_MEMBERS = {'[Content_Types].xml', 'xl/workbook.xml', 'xl/_rels/workbook.xml.rels'}
TOKEN_PATTERNS = (
    rb'\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{8,}',
    rb'\b(?:ghp_|github_pat_|AIza|AKIA)[A-Za-z0-9_-]{16,}',
    rb'(?:X-Amz-Signature|X-Goog-Signature)=[0-9a-fA-F]{16,}',
)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not follow or persist redirect locations or signed URLs."""

    def redirect_request(self, request, response, code, message, headers, address):
        """Leave the redirect as a status-only technical result."""
        return None


def digest(body):
    """Return the SHA-256 of the original bytes."""
    return hashlib.sha256(body).hexdigest()


def write_json(path, document):
    """Write metadata atomically under the current job directory."""
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(document, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    temporary.replace(path)


def approved_evidence(repository, route):
    """Verify reused HUD policy receipts and apply Q-002 to the saved robots reply."""
    evidence = []
    robots = RobotFileParser()
    policies = POLICIES
    if route == 'hud-documents':
        policies = POLICIES[:-1] + (DOCUMENTS_ROBOTS,)
    for relative in policies:
        policy_path = repository / relative
        receipt = json.loads(Path(str(policy_path) + '.json').read_text())
        data = policy_path.read_bytes()
        if digest(data) != receipt['sha256']:
            raise ValueError(f'Policy hash mismatch: {relative}')
        if relative.endswith('robots.txt'):
            if receipt['status'] >= 500:
                raise ValueError('Q-002 blocks this host following server failure')
            if 200 <= receipt['status'] < 300 and data:
                robots.parse(data.decode().splitlines())
            else:
                robots.parse([])
        evidence.append({
            'path': relative, 'sha256': digest(data), 'source_address': receipt['address'],
            'accepted': False,
        })
    return evidence, robots


def screen(body):
    """Check for incidental credentials without emitting matching text."""
    hits = sum(len(re.findall(pattern, body)) for pattern in TOKEN_PATTERNS)
    if hits:
        raise ValueError(f'Credential screen returned {hits} hits; no matched text was retained')


def fetch(address, robots):
    """Make an unauthenticated GET on the approved host; return safe metadata and raw bytes."""
    parts = urlsplit(address)
    if parts.scheme != 'https' or parts.netloc not in HOSTS.values() or parts.query or parts.fragment:
        raise ValueError('Expected a canonical public HUD User address with no query')
    if not robots.can_fetch(USER_AGENT, address):
        raise ValueError('Path excluded by saved HUD User robots rules')
    request = urllib.request.Request(address, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
    opener = urllib.request.build_opener(NoRedirect())
    try:
        response = opener.open(request, timeout=35)
    except urllib.error.HTTPError as error:
        response = error
    except (urllib.error.URLError, TimeoutError) as error:
        return {'source_address': address, 'retrieved_utc': datetime.now(UTC).isoformat(),
                'error_type': type(getattr(error, 'reason', error)).__name__}, b''
    with response:
        body = response.read(MAX_BYTES + 1)
        metadata = {'source_address': address, 'retrieved_utc': datetime.now(UTC).isoformat(),
                    'request': 'GET; no query or authorization; no redirect followed',
                    'status': response.code, 'content_type': response.headers.get_content_type(),
                    'file_bytes': len(body), 'response_sha256': digest(body)}
    if len(body) > MAX_BYTES:
        raise ValueError('Response exceeded the workbook size guard')
    return metadata, body


def collect(repository, year, route):
    """Try the dated public bulk path, retaining a safe receipt even if no workbook downloads."""
    evidence, robots = approved_evidence(repository, route)
    relative, publication, effective, document = SCHEDULES[year]
    address = f'https://{HOSTS[route]}{relative}'
    suffix = '' if route == 'hud-user' else f'-{route}'
    attempt = Path(f'fy{year}{suffix}-attempt.json')
    if attempt.exists():
        raise FileExistsError('Existing attempt; do not repeat an unchanged request')
    metadata, body = fetch(address, robots)
    metadata.update({'terms_file': evidence, 'fiscal_year': year, 'notice_publication_date': publication,
                     'standard_effective_date': effective,
                     'notice_address': f'https://www.govinfo.gov/content/pkg/FR-{publication}/html/{document}.htm'})
    write_json(attempt, metadata)
    print(json.dumps({key: metadata.get(key) for key in ('source_address', 'status', 'content_type', 'file_bytes', 'error_type')}))
    if metadata.get('status') != 200 or not body.startswith(b'PK\x03\x04'):
        raise SystemExit(2)
    # A readable package is only a candidate. Data, coverage, and file notices still need review.
    screen(body)
    with ZipFile(BytesIO(body)) as archive:
        members = archive.infolist()
        names = {member.filename for member in members}
        if not REQUIRED_PACKAGE_MEMBERS <= names or len(names) != len(members):
            raise ValueError('Invalid XLSX package members')
        if sum(member.file_size for member in members) > MAX_EXPANDED_BYTES:
            raise ValueError('XLSX package exceeds the expanded size guard')
        if archive.testzip() is not None:
            raise ValueError('XLSX CRC check failed')
        for member in members:
            screen(archive.read(member))
    original = Path(Path(relative).name)
    with original.open('xb') as handle:
        handle.write(body)
    if digest(original.read_bytes()) != metadata['response_sha256']:
        raise ValueError('Saved workbook hash does not match the response')
    write_json(Path(str(original) + '.sidecar.json'), {
        **metadata, 'sha256': metadata['response_sha256'], 'file_name': original.name,
        'source_row': 40, 'source_name': 'HUD Fair Market Rents',
        'status_in_source': 'Candidate XLSX; all schedule-data and file-specific notice checks pending',
        'collector_sha256': digest(Path(__file__).read_bytes()),
    })


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--year', type=int, required=True, choices=SCHEDULES)
    parser.add_argument('--route', choices=HOSTS, default='hud-user')
    arguments = parser.parse_args()
    collect(arguments.repository, arguments.year, arguments.route)
