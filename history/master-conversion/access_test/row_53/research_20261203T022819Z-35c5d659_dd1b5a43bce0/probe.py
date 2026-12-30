"""Run a bounded, signed-out Opportunity Insights access test with retained provenance."""

from datetime import datetime, timezone
import hashlib
import json
import os
import stat
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
HOSTS = {'opportunityinsights.org', 'www.opportunityinsights.org', 'www.socialcapital.org',
         'socialcapital.org', 'www.nature.com', 'data.humdata.org', 'dataforgood.facebook.com', 'ai.meta.com'}
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
AGENT_TOKEN = 'SubstanceNet-collector'
CAP = 10_000_000
REQUEST_CAP = 24
PATTERNS = [rb'(?<="LSD",\[\],{"token":")[A-Za-z0-9_-]{10,}',
            rb'(?<="ServerNonce":")[A-Za-z0-9_+/=.-]{10,}',
            rb'(?<=Signature=)[A-Za-z0-9_+/%=.-]{16,}',
            rb'(?<=AWSAccessKeyId=)[A-Za-z0-9]{16,}',rb'\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}',
            rb'\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}',
            rb'\b(?:AKIA|ASIA)[0-9A-Z]{16}\b',
            rb'\b(?:gh[pousr]_|github_pat_|AIza)[A-Za-z0-9_-]{20,}',
            rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',
            rb'(?:X-Amz-(?:Signature|Security-Token)|access_token|api_key)=[A-Za-z0-9_%-]{20,}']
CHALLENGE_MARKERS = (b'_cf_chl_opt', b'__cf_chl_tk')
QUARANTINE = Path.home() / '.substancenet-private-quarantine' / 'row53_20261203T022819Z_dd1b5a43bce0'
HEADERS = ('Content-Type', 'Content-Length', 'Last-Modified', 'Location', 'Retry-After')


class NoRedirect(HTTPRedirectHandler):
    """Leave redirects as evidence until the target independently passes robots."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def count_credentials(content):
    """Count credential signatures without emitting matched values."""
    return sum(len(re.findall(pattern, content, re.I)) for pattern in PATTERNS)


def request_metadata():
    """Read safe request logs to enforce the request and robots limits."""
    return [json.loads(path.read_text()) for path in EVIDENCE.glob('*.json')]


def host_delay(address, logs):
    """Require a completed robots check and honor the stated crawl delay."""
    parts = urlsplit(address)
    robots_address = f'https://{parts.hostname}/robots.txt'
    robots_logs = [entry for entry in logs if entry['address'] == robots_address]
    if address == robots_address:
        return 1
    assert len(robots_logs) == 1, f'Robots not checked for {parts.hostname}'
    robots_log = robots_logs[0]
    status = robots_log['status']
    assert status is not None and 200 <= status < 500 and not robots_log.get('error'), 'Robots unavailable'
    if 400 <= status < 500:
        return 1
    assert 200 <= status < 300, 'Record and check the robots redirect before use'
    parser = RobotFileParser()
    robots_file = EVIDENCE / robots_log['body']
    parser.parse(robots_file.read_text(errors='replace').splitlines())
    assert parser.can_fetch(AGENT_TOKEN, address), 'Robots disallows the request'
    delay = parser.crawl_delay(AGENT_TOKEN) or 1
    rate = parser.request_rate(AGENT_TOKEN)
    if rate is not None:
        delay = max(delay, rate.seconds / rate.requests)
    return delay


def fetch(name, method, address):
    """Save a small scanned response or a recorded header reply, without redirects."""
    parts = urlsplit(address)
    assert parts.scheme == 'https' and parts.netloc in HOSTS and not parts.fragment
    assert not count_credentials(address.encode())
    assert re.fullmatch(r'[a-z0-9_-]+', name) and method in {'GET', 'HEAD'}
    log_path = EVIDENCE / f'{name}.json'
    assert not log_path.exists()
    logs = request_metadata()
    assert len(logs) < REQUEST_CAP
    assert not any(entry['address'] == address and entry['method'] == method for entry in logs)
    delay = host_delay(address, logs)
    host_logs = [entry for entry in logs if urlsplit(entry['address']).hostname == parts.hostname]
    if host_logs:
        last_request = max(datetime.fromisoformat(entry['retrieved_utc']) for entry in host_logs)
        elapsed = (datetime.now(timezone.utc) - last_request).total_seconds()
        time.sleep(max(0, delay - elapsed))
    metadata = {'address': address, 'method': method,
                'retrieved_utc': datetime.now(timezone.utc).isoformat(), 'status': None,
                'response_headers': {}, 'body': None, 'bytes': None, 'sha256': None}
    request = Request(address, method=method, headers={'User-Agent': AGENT})
    try:
        try:
            response = build_opener(NoRedirect).open(request, timeout=12)
        except HTTPError as error:
            response = error
        with response:
            metadata['status'] = response.status
            for name_header in HEADERS:
                value = response.headers.get(name_header)
                if value is not None and not count_credentials(value.encode()):
                    if name_header != 'Location' or not urlsplit(value).query:
                        metadata['response_headers'][name_header] = value
            if method == 'GET':
                declared = response.headers.get('Content-Length', '')
                if declared.isdecimal() and int(declared) > CAP:
                    raise ValueError('Advertised length above cap; no body read')
                content = response.read(CAP + 1)
                if len(content) > CAP:
                    raise ValueError('Response exceeded cap; no body saved')
                # Keep a denial's hash but not its ephemeral browser challenge payload.
                challenge = any(marker in content for marker in CHALLENGE_MARKERS)
                if challenge:
                    metadata.update(
                        bytes=len(content), sha256=hashlib.sha256(content).hexdigest(),
                        note='Browser challenge response not retained; original size and hash only',
                    )
                else:
                    matches = count_credentials(content)
                    body_path = EVIDENCE / f'{name}.body'
                    if matches:
                        # Keep credential-bearing originals private and do not transform data.
                        for directory in (QUARANTINE.parent, QUARANTINE):
                            directory.mkdir(mode=0o700, exist_ok=True)
                            details = directory.lstat()
                            assert stat.S_ISDIR(details.st_mode)
                            assert details.st_uid == os.getuid() and details.st_mode & 0o077 == 0
                        descriptor = os.open(QUARANTINE / body_path.name,
                                             os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                        with os.fdopen(descriptor, 'wb') as original:
                            original.write(content)
                        metadata.update(original_bytes=len(content),
                                        original_sha256=hashlib.sha256(content).hexdigest(),
                                        redaction_count=matches)
                        if name.endswith('-data'):
                            raise ValueError('Credential-pattern match in data; original quarantined')
                        metadata['redaction_method'] = 'Matched token replaced with [REDACTED INCIDENTAL CREDENTIAL]'
                        for pattern in PATTERNS:
                            content = re.sub(pattern, b'[REDACTED INCIDENTAL CREDENTIAL]', content, flags=re.I)
                        assert not count_credentials(content)
                        body_path = EVIDENCE / f'{name}.sanitized.body'
                    body_path.write_bytes(content)
                    metadata.update(body=body_path.name, bytes=len(content), sha256=hashlib.sha256(content).hexdigest())
    except (OSError, ValueError) as error:
        metadata['error'] = type(error).__name__
        if isinstance(error, ValueError):
            metadata['error_detail'] = str(error)
    log_path.write_text(json.dumps(metadata, indent=2) + '\n')
    print(name, metadata['status'], metadata['bytes'], metadata.get('error', ''), flush=True)


def main():
    """Execute successive named requests after checking host rules."""
    EVIDENCE.mkdir(exist_ok=True)
    arguments = iter(sys.argv[1:])
    for name, method, address in zip(arguments, arguments, arguments, strict=True):
        fetch(name, method, address)


if __name__ == '__main__':
    main()
