"""Preserve and screen bounded official HRSA HTTP evidence."""
import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import re
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parent
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
HOSTS = {'data.hrsa.gov', 'www.hrsa.gov', 'bhw.hrsa.gov', 'gisportal.hrsa.gov', 'data.hhs.gov', 'healthdata.gov', 'catalog.data.gov', 'www.hhs.gov', 'services1.arcgis.com', 'www.arcgis.com', 'hrsa-dw.maps.arcgis.com', 'www.federalregister.gov', 'www.govinfo.gov', 'findahealthcenter.hrsa.gov', 'geocarenavigator.hrsa.gov', 'bphc.hrsa.gov'}
LIMIT = 10_000_000
TIMEOUT = 13
CREDENTIAL = re.compile(rb'\b(?:[ps]k|tk)\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{8,}|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----')
ASSIGNED_CREDENTIAL = re.compile(rb'''(?i)["']?(?:api[_-]?key|access[_-]?token|password|client[_-]?secret)["']?\s*[:=]\s*["']([A-Za-z0-9_+/.-]{24,})["']''')
FORM_TOKEN = re.compile(rb'<input[^>]*?name="(?:__RequestVerificationToken|csrf_token)"[^>]*?value="([A-Za-z0-9_-]{24,})"', re.I)
MARKER = b'[REDACTED INCIDENTAL WEBSITE CREDENTIAL]'


class NoRedirect(HTTPRedirectHandler):
    """Record redirects before making another independently reviewed request."""
    def redirect_request(self, request, file_pointer, code, message, headers, target):
        """Do not follow redirects implicitly."""
        return None


def scan(content):
    """Count credential indicators without printing or storing matched values."""
    return len(CREDENTIAL.findall(content)) + len(ASSIGNED_CREDENTIAL.findall(content)) + len(FORM_TOKEN.findall(content))


def check_robot(address):
    """Check the previously saved robots reply and honor any crawl delay."""
    target = urlsplit(address)
    if target.path == '/robots.txt':
        return
    prior = ROOT / 'requests' / f'robots-{target.hostname}.json'
    if not prior.exists():
        # Reuse the published HRSA investigation's host-wide robots evidence.
        access_root = ROOT.parents[1]
        existing = sorted((access_root / 'row_27').glob(f'research_*/requests/{prior.name}'))
        assert len(existing) == 1, 'No uniquely identified robots evidence'
        prior = existing[0]
    rules = json.loads(prior.read_bytes())
    status = rules['status']
    if 400 <= status < 500:
        return
    assert 200 <= status < 300, 'Robots reply unresolved'
    body = (prior.parents[1] / rules['body_path']).read_text(errors='replace')
    parser = RobotFileParser()
    parser.parse(body.splitlines())
    assert parser.can_fetch('SubstanceNet-collector', address), 'Disallowed URL'
    delay = parser.crawl_delay('SubstanceNet-collector') or 0
    if delay:
        time.sleep(delay)


def preserve(label, content, details, existing_quarantine=None):
    """Preserve original bytes unless incident response requires quarantine and redaction."""
    details.update(bytes=len(content), sha256=hashlib.sha256(content).hexdigest())
    count = scan(content)
    suffix = '.body'
    if count:
        private = existing_quarantine
        if private is None:
            private = Path(tempfile.mkdtemp(prefix='substancenet-row28-quarantine-', dir=Path.home()))
            (private / f'{label}.original').write_bytes(content)
        # Redact all copies, including repeats outside a credential assignment.
        sanitized = content
        values = {match[0] for match in CREDENTIAL.finditer(content)}
        values.update(match[1] for match in ASSIGNED_CREDENTIAL.finditer(content))
        values.update(match[1] for match in FORM_TOKEN.finditer(content))
        redaction_count = 0
        for value in sorted(values, key=len, reverse=True):
            redaction_count += sanitized.count(value)
            sanitized = sanitized.replace(value, MARKER)
        assert scan(sanitized) == 0
        details.update(quarantine=private.name, redaction_count=redaction_count,
                       sanitized_sha256=hashlib.sha256(sanitized).hexdigest(), sanitized_bytes=len(sanitized),
                       redaction_method='Replace matched incidental credential values only.')
        content = sanitized
        suffix = '.sanitized.body'
    body_path = ROOT / 'evidence' / (label + suffix)
    with body_path.open('xb') as file_handle:
        file_handle.write(content)
    details['body_path'] = str(body_path.relative_to(ROOT))


def probe(label, method, address):
    """Issue a single reviewed address with a bounded, separately logged response."""
    target = urlsplit(address)
    assert target.scheme == 'https' and target.netloc in HOSTS
    assert scan(address.encode()) == 0
    assert not re.search(r'[?&](?:token|access_token|key|api[_-]?key|sig)=', address, re.I)
    output = ROOT / 'requests' / f'{label}.json'
    assert not output.exists()
    check_robot(address)
    request = Request(address, headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity'}, method=method)
    details = dict(address=address, method=method, utc=datetime.now(UTC).isoformat(timespec='seconds'), user_agent=AGENT)
    try:
        try:
            response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            details['status'] = response.status
            for header in ('Content-Length', 'Content-Type', 'Last-Modified', 'Retry-After', 'Location'):
                value = response.headers.get(header)
                if value and not scan(value.encode()):
                    if header == 'Location' and urlsplit(urljoin(address, value)).query:
                        details['Location'] = '[Query-bearing redirect withheld pending review]'
                    else:
                        details[header] = value
            if method == 'GET':
                length = details.get('Content-Length')
                if length and length.isdigit() and int(length) > LIMIT:
                    details['error'] = 'Advertised length exceeds limit; body not read.'
                else:
                    body = response.read(LIMIT + 1)
                    if len(body) > LIMIT:
                        details['error'] = 'Body exceeds limit; not saved.'
                    else:
                        preserve(label, body, details)
    except (URLError, OSError) as error:
        details['error'] = str(error)
    encoded = json.dumps(details, indent=2).encode() + b'\n'
    assert scan(encoded) == 0
    with output.open('xb') as file_handle:
        file_handle.write(encoded)
    print(label, details.get('status'), details.get('bytes'), details.get('error', ''), flush=True)


if __name__ == '__main__':
    # Receive only a reviewed label, HTTP method, and address.
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument('label')
    arguments.add_argument('method', choices=('GET', 'HEAD'))
    arguments.add_argument('address')
    parsed = arguments.parse_args()
    assert re.fullmatch(r'[a-z0-9.-]+', parsed.label)
    for directory in ('requests', 'evidence'):
        (ROOT / directory).mkdir(exist_ok=True)
    probe(parsed.label, parsed.method, parsed.address)
