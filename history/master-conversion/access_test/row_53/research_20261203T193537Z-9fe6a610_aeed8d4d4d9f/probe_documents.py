"""Retrieve only Q-021 documents. Do not persist signed query material."""

from datetime import datetime, timezone
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / 'evidence'
PRIOR_EVIDENCE = HERE.parent / 'research_20261203T022819Z-35c5d659_dd1b5a43bce0' / 'evidence'
PACKAGE_ROBOTS = 'https://data.humdata.org/robots.txt'
PACKAGE = 'https://data.humdata.org/dataset/85ee8e10-0c66-4635-b997-79b6fad44c71/resource/'
DOCUMENTS = {
    'license': ('eea36412-034c-4c86-b85c-9e4171aa580a', 'license.pdf'),
    'readme': ('fbe5b0b9-e81c-41c7-a9f2-3ebf8212cf64', 'data_release_readme_31_07_2022_nomatrix.pdf'),
}
STORAGE = 's3.us-east-1.amazonaws.com'
BUCKET = '/hdx-production-filestore/resources/'
AGENT_TOKEN = 'SubstanceNet-collector'
USER_AGENT = f'{AGENT_TOKEN} (research dataset; University of Missouri-Kansas City)'
LIMIT = 10_000_000
TIMEOUT = 15
MINIMUM_INTERVAL = 2
WITHHELD = '[signed query withheld]'
CREDENTIAL = re.compile(
    rb'(?:\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}'
    rb'|(?:X-Amz-(?:Signature|Security-Token)|AWSAccessKeyId|Signature|access_token|api_key)=[A-Za-z0-9_%+-]{12,}'
    rb'|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|\b(?:gh[pousr]_|github_pat_|AIza)[A-Za-z0-9_-]{20,}'
    rb'|_cf_chl_opt|__cf_chl_tk)', re.IGNORECASE,
)


class NoRedirect(HTTPRedirectHandler):
    """Make each redirect a separate explicit authorization check."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def safe_request(address, receipt):
    """Read a bounded response; keep exceptions and headers with URLs out of evidence."""
    receipt.update(method='GET', retrieved_utc=datetime.now(timezone.utc).isoformat(), status=None)
    request = Request(address, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
    try:
        try:
            response = build_opener(NoRedirect).open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            receipt['status'] = response.status
            content_type = response.headers.get('Content-Type', '').split(';', 1)[0]
            if re.fullmatch(r'[a-zA-Z0-9.+-]+/[a-zA-Z0-9.+-]+', content_type):
                receipt['media_type'] = content_type
            declared = response.headers.get('Content-Length', '')
            location = response.headers.get('Location')
            if declared.isdecimal() and int(declared) > LIMIT:
                receipt.update(error='Advertised size above 10 MB', advertised_bytes=int(declared))
                return None, location
            content = response.read(LIMIT + 1)
            if len(content) > LIMIT:
                receipt['error'] = 'Body exceeds 10 MB'
                return None, location
            receipt.update(bytes=len(content), sha256=sha256(content).hexdigest())
            return content, location
    except (OSError, URLError, ValueError) as error:
        receipt['error'] = type(error).__name__
        return None, None


def save_receipt(name, receipt):
    """Write only the explicitly selected non-secret receipt fields."""
    data = json.dumps(receipt, indent=2) + '\n'
    assert not CREDENTIAL.search(data.encode()), 'Credential pattern in receipt'
    (EVIDENCE / f'{name}.json').write_text(data)
    print(name, receipt.get('status'), receipt.get('bytes'), receipt.get('note', ''), flush=True)


def save_body(name, body, receipt, signed_query=''):
    """Reject any reflected signed authorization or incidental credential before writing."""
    if body is None:
        return
    sensitive = [signed_query] if signed_query else []
    for name_item, value in parse_qsl(signed_query):
        if len(value) >= 12 and name_item.lower() not in {'x-amz-algorithm'}:
            sensitive.extend((value, quote(value, safe=''), escape(value)))
    if CREDENTIAL.search(body) or any(value.encode() in body for value in sensitive):
        receipt['note'] = 'Credential or challenge marker: body withheld; original size and hash only'
        return
    (EVIDENCE / name).write_bytes(body)
    receipt['body'] = name


def storage_rules():
    """Retrieve rules for the verified storage origin before any document request."""
    public_address = f'https://{STORAGE}/robots.txt'
    receipt = {'address': public_address}
    content, _location = safe_request(public_address, receipt)
    save_body('storage-robots.body', content, receipt)
    save_receipt('storage-robots', receipt)
    return receipt['status'], content


def rules_allow(status, content):
    """Allow rule-free replies. Stop for manual review of redirects or actual rule directives."""
    if status is not None and 400 <= status < 500:
        return True
    if status is None or not 200 <= status < 300 or content is None:
        return False
    # A robots body with directives is not assumed to allow these signed targets.
    return not re.search(rb'^\s*(?:user-agent|allow|disallow|crawl-delay|request-rate)\s*:',
                         content, re.MULTILINE | re.IGNORECASE)


def check_document(label, identifier, filename, robots_permit):
    """Follow at most one redirect, to the previously observed document object only."""
    public_address = f'{PACKAGE}{identifier}/download/{filename}'
    receipt = {'address': public_address}
    content, location = safe_request(public_address, receipt)
    target = urlsplit(location or '')
    broker_status = receipt['status']
    follows = (
        broker_status in {301, 302, 303, 307, 308} and target.scheme == 'https'
        and target.netloc == STORAGE and target.path == f'{BUCKET}{identifier}/{filename}'
        and bool(target.query) and not target.fragment
    )
    if follows:
        receipt.update(destination_host=target.netloc, destination_path=target.path, query=WITHHELD)
        receipt['note'] = 'Redirect body not retained; original size and hash only'
    elif broker_status in {301, 302, 303, 307, 308}:
        receipt['note'] = 'Unexpected redirect withheld; destination not followed'
    else:
        save_body(f'{label}-public.body', content, receipt)
    save_receipt(f'{label}-public', receipt)
    if not follows or not robots_permit:
        return
    time.sleep(MINIMUM_INTERVAL)
    receipt = {'public_request': public_address, 'destination_host': target.netloc,
               'destination_path': target.path, 'query': WITHHELD}
    content, _location = safe_request(location, receipt)
    if receipt['status'] == 200 and content is not None and content.startswith(b'%PDF-'):
        save_body(f'{label}.pdf', content, receipt, target.query)
    else:
        receipt['note'] = 'No verified PDF; non-PDF destination body not retained'
    save_receipt(f'{label}-destination', receipt)


def check_package_rules():
    """Reuse the verified empty broker robots response from the same access phase."""
    receipt = json.loads((PRIOR_EVIDENCE / 'hdx-robots.json').read_text())
    assert receipt['address'] == PACKAGE_ROBOTS and receipt['status'] == 202
    content = (PRIOR_EVIDENCE / receipt['body']).read_bytes()
    assert not content and sha256(content).hexdigest() == receipt['sha256']


def main():
    """Perform one robots request and one attempt for each documentation link."""
    check_package_rules()
    EVIDENCE.mkdir(mode=0o755, exist_ok=False)
    status, content = storage_rules()
    robots_permit = rules_allow(status, content)
    print('Storage robots authorizes document attempts:', robots_permit, flush=True)
    for label, document in DOCUMENTS.items():
        time.sleep(MINIMUM_INTERVAL)
        check_document(label, *document, robots_permit)


if __name__ == '__main__':
    main()
