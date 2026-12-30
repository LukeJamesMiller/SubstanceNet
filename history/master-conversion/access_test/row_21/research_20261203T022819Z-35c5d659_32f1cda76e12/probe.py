"""Save bounded official source responses and their provenance for row 21."""
import argparse
import hashlib
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser
import zipfile

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidence'
LEDGER = ROOT / 'requests.json'
QUARANTINE = Path.home() / '.substancenet-private-website-evidence' / ROOT.name
REDACTION = b'[REDACTED]'
SESSION_PATTERNS = {
    'session_id': re.compile(rb'(jsessionid=)(?!\[REDACTED\])([^"\'\s<>&?;]+)', re.I),
    'window_id': re.compile(rb'(jfwid=)(?!\[REDACTED\])([^"\'\s<>&?;]+)', re.I),
    'jsf_client_window': re.compile(rb'(name="(?:javax|jakarta)\.faces\.ClientWindow"[^>]*?\bvalue=")(?!\[REDACTED\])([^"]+)', re.I),
    'jsf_partial_view_state': re.compile(rb'(<update\b[^>]*id="[^"]*(?:javax|jakarta)\.faces\.ViewState[^"]*"[^>]*>\s*<!\[CDATA\[)(?!\[REDACTED\])(.+?)(?=\]\]>)', re.I | re.S),
    'jsf_view_state': re.compile(rb'(name="(?:javax|jakarta)\.faces\.ViewState"[^>]*?\bvalue=")(?!\[REDACTED\])([^"]+)', re.I),
}

USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
HOSTS = {'www.nflis.deadiversion.usdoj.gov', 'www.dea.gov', 'www.justice.gov', 'www.deadiversion.usdoj.gov', 'nflis.deadiversion.usdoj.gov'}
CAP = 10_000_000
PENDING_PUBLICATION_PATH = '/nflisdata/docs/publications/'
REQUEST_LIMIT = 24
TIMEOUT = 15
PATTERNS = [re.compile(pattern, re.I) for pattern in (
    rb'(?:sk|pk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{8,}',
    rb'AKIA[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}',
    rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',
    rb'(?:[?&](?:access_token|api_key|token|client_secret)=)[A-Za-z0-9_.%+-]{12,}',
    rb'eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}',
)]
HEADER_NAMES = ('Content-Type', 'Content-Length', 'Last-Modified', 'Accept-Ranges', 'Content-Disposition', 'Retry-After')


class NoRedirect(HTTPRedirectHandler):
    """Require that each redirect be checked against the next host's rules."""
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def guard(content):
    """Stop before persisting a response carrying a detected credential pattern."""
    return any(pattern.search(content) for pattern in PATTERNS) or session_fields_found(content)


def session_fields_found(content):
    """Detect active session references without matching redaction placeholders."""
    return any(pattern.search(content) for pattern in SESSION_PATTERNS.values())


def redact_session_fields(content):
    """Replace only the values of named session fields."""
    public = content
    counts = {}
    for name, pattern in SESSION_PATTERNS.items():
        public, count = pattern.subn(lambda match: match.group(1) + REDACTION, public)
        if count:
            counts[name] = count
    return public, counts


def public_website_copy(content, label, entry):
    """Quarantine original website content and record minimal redactions."""
    public, counts = redact_session_fields(content)
    if counts or guard(public):
        QUARANTINE.parent.mkdir(mode=0o700, exist_ok=True)
        assert QUARANTINE.parent.stat().st_mode & 0o077 == 0, 'Unsafe quarantine permissions'
        QUARANTINE.mkdir(mode=0o700, exist_ok=True)
        assert QUARANTINE.stat().st_mode & 0o077 == 0, 'Unsafe quarantine permissions'
        original = QUARANTINE / (label + '.body')
        with open(original, 'xb', opener=opener_private) as saved:
            saved.write(content)
        entry.update(original_bytes=len(content), original_sha256=hashlib.sha256(content).hexdigest())
    if guard(public):
        raise ValueError('Credential pattern detected; body not saved to repository')
    if counts:
        entry['redactions'] = counts
    return public


def opener_private(path, flags):
    """Create the quarantined original with owner-only file permissions."""
    import os
    return os.open(path, flags, 0o600)


def repair_initial_html():
    """Apply the expanded session guard to the initial unpublished HTML files."""
    records = history()
    for entry in records:
        if 'file' not in entry:
            continue
        original_path = ROOT / entry['file']
        content = original_path.read_bytes()
        if not guard(content):
            continue
        public = public_website_copy(content, entry['label'], entry)
        public_path = EVIDENCE / (entry['label'] + '.sanitized.body')
        public_path.write_bytes(public)
        original_path.unlink()
        entry.update(file=str(public_path.relative_to(ROOT)), bytes=len(public), sha256=hashlib.sha256(public).hexdigest())
    LEDGER.write_text(json.dumps(records, indent=2) + '\n')


def history():
    """Read recorded requests, preserving prior runs."""
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else []


def allowed(target, records):
    """Use a recorded robots result and the owner-approved HTTP status rule."""
    address = urlsplit(target)
    if address.path == '/robots.txt':
        return True
    for entry in reversed(records):
        if urlsplit(entry['url']).netloc != address.netloc or urlsplit(entry['url']).path != '/robots.txt':
            continue
        status = entry.get('status', 0)
        if 400 <= status < 500:
            return True
        if 200 <= status < 300 and 'file' in entry:
            policy = RobotFileParser()
            text = (ROOT / entry['file']).read_text(errors='replace')
            policy.parse(text.splitlines())
            return policy.can_fetch(USER_AGENT, target)
        return False
    return False


def probe(label, method, target, archive):
    """Make one request, validate the cap, and preserve the original bytes."""
    records = history()
    address = urlsplit(target)
    # Added after the 2022 ZIP request. Q-013 must be settled before any further data GET.
    if method == 'GET' and (archive or address.path.startswith(PENDING_PUBLICATION_PATH)):
        raise PermissionError('Public archive downloads are on hold pending the row 21 ruling.')
    assert len(records) < REQUEST_LIMIT, 'Request budget exhausted'
    assert re.fullmatch(r'[a-zA-Z0-9_-]+', label), 'Invalid local label'
    assert all(entry['label'] != label for entry in records), 'Label already used'
    assert address.scheme == 'https' and address.netloc in HOSTS and not address.query and not address.fragment, 'Unexpected URL'
    assert allowed(target, records), 'No usable robots permission recorded'
    entry = {'label': label, 'method': method, 'url': target, 'started_utc': datetime.now(timezone.utc).isoformat()}
    request = Request(target, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'}, method=method)
    try:
        try:
            response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
        except HTTPError as http_error:
            response = http_error
        with response:
            entry['status'] = response.code
            entry['headers'] = {
                name: response.headers[name] for name in HEADER_NAMES
                if name in response.headers and not guard(response.headers[name].encode())
            }
            if response.headers.get('Location'):
                destination = urljoin(target, response.headers['Location'])
                if not guard(destination.encode()):
                    entry['redirect'] = destination
            if method == 'GET' and not 300 <= response.code < 400:
                advertised = response.headers.get('Content-Length')
                if advertised and int(advertised) > CAP:
                    raise ValueError('Advertised response exceeds cap')
                content = response.read(CAP + 1)
                if len(content) > CAP:
                    raise ValueError('Response exceeded cap')
                website_html = 'html' in response.headers.get('Content-Type', '')
                if website_html:
                    content = public_website_copy(content, label, entry)
                elif guard(content):
                    raise ValueError('Credential pattern detected; body not saved')
                if archive and response.code == 200:
                    with zipfile.ZipFile(io.BytesIO(content)) as package:
                        if sum(member.file_size for member in package.infolist()) > 100_000_000:
                            raise ValueError('ZIP content exceeds integrity-check budget')
                        for member in package.infolist():
                            if guard(member.filename.encode()) or guard(package.read(member)):
                                raise ValueError('Credential pattern detected in ZIP; body not saved')
                suffix = '.zip' if archive and response.code == 200 else '.body'
                if 'redactions' in entry:
                    suffix = '.sanitized.body'
                saved = EVIDENCE / (label + suffix)
                saved.write_bytes(content)
                entry.update(file=str(saved.relative_to(ROOT)), bytes=len(content), sha256=hashlib.sha256(content).hexdigest())
    except (URLError, OSError, ValueError, zipfile.BadZipFile) as error:
        # Log the class without dumping possibly credential-bearing network messages.
        entry['error'] = type(error).__name__
        if isinstance(error, ValueError) and not guard(str(error).encode()):
            entry['error_detail'] = str(error)
        if isinstance(error, URLError):
            entry['network_reason_type'] = type(error.reason).__name__
    finally:
        records.append(entry)
        LEDGER.write_text(json.dumps(records, indent=2) + '\n')
        print(json.dumps(entry))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    parser.add_argument('method', choices=['GET', 'HEAD'])
    parser.add_argument('url')
    parser.add_argument('--archive', action='store_true')
    arguments = parser.parse_args()
    probe(arguments.label, arguments.method, arguments.url, arguments.archive)
