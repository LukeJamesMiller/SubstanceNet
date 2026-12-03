"""Fetch only public HHS catalog history, without following redirects."""

import datetime
import hashlib
import json
import pathlib
import re
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidence'
RECEIPTS = ROOT / 'requests.jsonl'
HOST = 'https://healthdata.gov'
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
BYTE_LIMIT = 10_000_000
TIMEOUT = 15
DELAY = 1.2
VIEW_IDS = {'tables': 'x767-vwv2', 'definitions': '4rnq-haht', 'shapes': '5bna-vb8z'}
RESOURCE_TEMPLATE = '/resource/{view_id}.json?$limit=20'
SECRET_PATTERN = re.compile(
    rb'(?:\b(?:sk|pk)\.eyJ[A-Za-z0-9_.-]{18,}|'
    rb'X-Amz-(?:Signature|Credential|Security-Token)=[^&\s"<>]+|'
    rb'X-Goog-(?:Signature|Credential)=[^&\s"<>]+|'
    rb'\b(?:api_key|access_token|api_token|signature)=[^&\s"<>]+)', re.I,
)


class WithoutRedirects(urllib.request.HTTPRedirectHandler):
    """Retain a redirect response without requesting its destination."""

    def redirect_request(self, request, response, status, message, headers, new_url):
        return None


def fetch(label, path):
    """Write canonical evidence only after checking the body for credential patterns."""
    address = HOST + path
    request = urllib.request.Request(address, headers={'User-Agent': USER_AGENT})
    opener = urllib.request.build_opener(WithoutRedirects())
    receipt = {'address': address, 'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
               'method': 'GET', 'user_agent': USER_AGENT}
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            receipt['status'] = response.code
            receipt['content_type'] = response.headers.get('Content-Type')
            receipt['content_length'] = response.headers.get('Content-Length')
            body = response.read(BYTE_LIMIT + 1)
    except (urllib.error.URLError, TimeoutError) as error:
        receipt['error_type'] = type(error).__name__
    else:
        if len(body) > BYTE_LIMIT:
            receipt['failure'] = 'Response exceeded byte cap; body not saved.'
        else:
            receipt['bytes'] = len(body)
            receipt['sha256'] = hashlib.sha256(body).hexdigest()
            matches = len(SECRET_PATTERN.findall(body))
            if matches:
                # The owner permits private quarantine outside repository/worktrees.
                quarantine = pathlib.Path.home() / '.substancenet-row19-private'
                quarantine.mkdir(mode=0o700, exist_ok=True)
                quarantine.chmod(0o700)
                original = quarantine / (receipt['sha256'] + '.body')
                with original.open('xb') as handle:
                    original.chmod(0o600)
                    handle.write(body)
                receipt['failure'] = 'Original quarantined privately; no public copy made.'
                receipt['credential_pattern_matches'] = matches
            else:
                saved = EVIDENCE / (label + '.body')
                with saved.open('xb') as handle:
                    handle.write(body)
                receipt['evidence'] = str(saved.relative_to(ROOT))
    with RECEIPTS.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(receipt) + '\n')
    print(label, receipt.get('status', receipt.get('error_type')), receipt.get('bytes'))
    return receipt


def main():
    """Use only archive views named in the earlier HHS column profiles."""
    EVIDENCE.mkdir(exist_ok=True)
    for label, view_id in VIEW_IDS.items():
        receipt = fetch(label, RESOURCE_TEMPLATE.format(view_id=view_id))
        if 'credential_pattern_matches' in receipt or receipt.get('status', 599) >= 500:
            raise SystemExit('Stop: credential screen or host reachability requires review.')
        time.sleep(DELAY)


if __name__ == '__main__':
    main()
