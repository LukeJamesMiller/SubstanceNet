"""Fetch the two approved HRSA notice workbooks and save separate receipts."""
from datetime import UTC, datetime
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / 'research_20261203T022819Z-35c5d659_5e9d2f028225'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
PRODUCT_AGENT = 'SubstanceNet-collector'
ROBOTS_RECEIPT = PRIOR / 'requests/robots-data.hrsa.gov.json'
FILES = {
    'primary-care': 'https://data.hrsa.gov/DataDownload/FRN/D_BCD_HPSA_H1_FederalRegister.xlsx',
    'mental-health': 'https://data.hrsa.gov/DataDownload/FRN/F_BCD_HPSA_H7_FederalRegister.xlsx',
}
LIMIT = 10_000_000
MEMBER_LIMIT = 50_000_000
TIMEOUT = 15
CREDENTIAL = re.compile(rb'\b(?:[ps]k|tk)\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{8,}|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----')
ASSIGNMENT = re.compile(rb'''(?i)["']?(?:api[_-]?key|access[_-]?token|password|client[_-]?secret)["']?\s*[:=]\s*["']([A-Za-z0-9_+/.-]{24,})["']''')


class NoRedirect(HTTPRedirectHandler):
    """Leave redirects for independent robots and credential review."""

    def redirect_request(self, request, file_pointer, code, message, headers, target):
        """Do not follow redirect replies."""
        return None


def indicator_count(data):
    """Count credential indicators without reporting their values."""
    return len(CREDENTIAL.findall(data)) + len(ASSIGNMENT.findall(data))


def check_robots(address):
    """Verify and reuse the provenance and bytes of the host rules."""
    receipt = json.loads(ROBOTS_RECEIPT.read_bytes())
    assert receipt['status'] == 200 and receipt['user_agent'] == AGENT
    assert receipt['address'] == urljoin(address, '/robots.txt')
    raw_rules = (PRIOR / receipt['body_path']).read_bytes()
    assert len(raw_rules) == receipt['bytes']
    assert sha256(raw_rules).hexdigest() == receipt['sha256']
    rules = RobotFileParser()
    rules.parse(raw_rules.decode().splitlines())
    assert rules.can_fetch(PRODUCT_AGENT, address)
    assert not rules.crawl_delay(PRODUCT_AGENT)
    assert not rules.request_rate(PRODUCT_AGENT)
    return receipt


def screen_body(body):
    """Screen the payload and all archive member names and contents."""
    count = indicator_count(body)
    if not body.startswith(b'PK'):
        return count
    try:
        with ZipFile(BytesIO(body)) as archive:
            assert sum(member.file_size for member in archive.infolist()) < MEMBER_LIMIT
            for member in archive.infolist():
                count += indicator_count(member.filename.encode())
                count += indicator_count(archive.read(member))
    except (BadZipFile, NotImplementedError, RuntimeError, AssertionError):
        return None
    return count


def fetch(label, address):
    """Make one unauthenticated GET and record the response before validation."""
    robots = check_robots(address)
    receipt_path = ROOT / f'{label}-receipt.json'
    assert not receipt_path.exists()
    request = Request(address, headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity'})
    receipt = {
        'address': address,
        'method': 'GET',
        'utc': datetime.now(UTC).isoformat(timespec='seconds'),
        'user_agent': AGENT,
        'robots_receipt': str(Path('..') / PRIOR.name / 'requests' / ROBOTS_RECEIPT.name),
        'robots_sha256': robots['sha256'],
        'owner_authority': 'Q-016; HRSA Data Warehouse Open Database License 1.0 applies where applicable',
    }
    try:
        try:
            response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            receipt['status'] = response.status
            for name in ('Content-Type', 'Content-Length', 'Content-Encoding', 'Last-Modified', 'Retry-After'):
                value = response.headers.get(name)
                if value and not indicator_count(value.encode()):
                    receipt[name] = value
            location = response.headers.get('Location')
            if location:
                target = urlsplit(urljoin(address, location))
                if target.query or target.fragment or target.username or indicator_count(location.encode()):
                    receipt['location'] = '[Redirect withheld pending credential review]'
                else:
                    receipt['location'] = target.geturl()
            length = receipt.get('Content-Length', '')
            if length.isdecimal() and int(length) > LIMIT:
                receipt['body_note'] = 'Advertised size exceeds limit; headers only.'
            else:
                body = response.read(LIMIT + 1)
                if len(body) > LIMIT:
                    receipt['body_note'] = 'Body exceeded limit; nothing saved.'
                else:
                    receipt['bytes'] = len(body)
                    receipt['sha256'] = sha256(body).hexdigest()
                    count = screen_body(body)
                    receipt['credential_indicator_count'] = count
                    if count != 0:
                        receipt['body_note'] = 'Screening failed or found credential indicators; public artifact not saved.'
                    else:
                        suffix = '.xlsx' if response.status == 200 and body.startswith(b'PK') else '.body'
                        body_path = ROOT / (label + suffix)
                        with body_path.open('xb') as stream:
                            stream.write(body)
                        receipt['body_path'] = body_path.name
    except (URLError, OSError) as error:
        receipt['error_type'] = type(error).__name__
        receipt['error_note'] = 'HTTP transport or local I/O failed; no unsanitized exception details retained.'
    encoded = (json.dumps(receipt, indent=2) + '\n').encode()
    assert not indicator_count(encoded)
    with receipt_path.open('xb') as stream:
        stream.write(encoded)
    print(label, receipt.get('status'), receipt.get('bytes'), receipt.get('body_note', ''), flush=True)


if __name__ == '__main__':
    for label, address in FILES.items():
        fetch(label, address)
