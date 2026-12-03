"""Run a bounded, signed-out IRS county migration access test with retained provenance."""

from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import ZipFile, is_zipfile

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
HOSTS = {'www.irs.gov', 'irs.gov', 'www.eitc.irs.gov', 'catalog.data.gov', 'www.usa.gov'}
ROBOTS_REDIRECTS = {}
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
AGENT_TOKEN = 'SubstanceNet-collector'
CAP = 10_000_000
REQUEST_CAP = 24
PATTERNS = [rb'\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}',
            rb'\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}',
            rb'\b(?:AKIA|ASIA)[0-9A-Z]{16}\b',
            rb'\b(?:gh[pousr]_|github_pat_|AIza)[A-Za-z0-9_-]{20,}',
            rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',
            rb'(?:X-Amz-(?:Signature|Security-Token)|access_token|api_key)=[A-Za-z0-9_%-]{20,}']
CHALLENGE_MARKERS = (b'_cf_chl_opt', b'__cf_chl_tk')
HEADERS = ('Content-Type', 'Content-Length', 'Last-Modified', 'Location', 'Retry-After')


class NoRedirect(HTTPRedirectHandler):
    """Leave redirects as evidence until the target independently passes robots."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def count_credentials(content):
    """Count credential signatures without emitting matched values."""
    return sum(len(re.findall(pattern, content, re.I)) for pattern in PATTERNS)


def scan_response(content):
    """Check response bytes and logical ZIP members before any public write."""
    matches = count_credentials(content)
    archive_buffer = io.BytesIO(content)
    if is_zipfile(archive_buffer):
        with ZipFile(archive_buffer) as archive:
            assert sum(member.file_size for member in archive.infolist()) <= CAP
            for member in archive.infolist():
                matches += count_credentials(archive.read(member))
    return matches


def request_metadata():
    """Read safe request logs to enforce the request and robots limits."""
    return [json.loads(path.read_text()) for path in EVIDENCE.glob('*.json')]


def host_delay(address, logs):
    """Require a completed robots check and honor the stated crawl delay."""
    parts = urlsplit(address)
    robots_address = f'https://{parts.hostname}/robots.txt'
    robots_logs = [entry for entry in logs if entry['address'] == robots_address]
    if address == robots_address or address == ROBOTS_REDIRECTS.get(parts.hostname):
        return 1
    assert len(robots_logs) == 1, f'Robots not checked for {parts.hostname}'
    robots_log = robots_logs[0]
    if robots_log['status'] in {301, 302, 303, 307, 308}:
        target = ROBOTS_REDIRECTS.get(parts.hostname)
        assert target and robots_log['response_headers'].get('Location') == target
        redirect_logs = [entry for entry in logs if entry['address'] == target]
        assert len(redirect_logs) == 1, 'Complete the recorded robots redirect'
        robots_log = redirect_logs[0]
    status = robots_log['status']
    assert status is not None and 200 <= status < 500 and not robots_log.get('error'), 'Robots unavailable'
    if 400 <= status < 500:
        return 1
    assert 200 <= status < 300, 'Record and check the robots redirect before use'
    robots_file = EVIDENCE / robots_log['body']
    # The retrieved IRS file has only the wildcard agent group and no delay.
    robots_lines = robots_file.read_text().splitlines()
    agents = [line for line in robots_lines if line.lower().startswith('user-agent:')]
    assert agents == ['User-agent: *'], 'Review changed agent groups before proceeding'
    matching_rules = []
    for line in robots_lines:
        clean_line = line.split('#', 1)[0].strip()
        directive, separator, pattern = clean_line.partition(':')
        assert not clean_line or separator
        directive = directive.lower()
        assert directive not in {'crawl-delay', 'request-rate'}, 'Review the documented request delay'
        pattern = pattern.strip()
        if directive not in {'allow', 'disallow'} or not pattern:
            continue
        regex = re.escape(pattern).replace(r'\*', '.*')
        if regex.endswith(r'\$'):
            regex = regex[:-2] + '$'
        assert not parts.query and '%' not in parts.path, 'Review percent and query matching'
        if re.match(regex, parts.path):
            matching_rules.append((len(pattern), directive == 'allow'))
    assert not matching_rules or max(matching_rules)[1], 'Robots disallows the request'
    return 1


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
                    matches = scan_response(content)
                    if matches:
                        metadata.update(bytes=len(content), sha256=hashlib.sha256(content).hexdigest(), credential_signatures=matches)
                        raise ValueError('Incidental credential signature(s); no public body retained')
                    body_path = EVIDENCE / f'{name}.body'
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
