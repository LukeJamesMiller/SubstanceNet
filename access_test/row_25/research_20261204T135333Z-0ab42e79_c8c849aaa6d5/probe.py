"""Request only new RAND publisher documentation; never request package bytes."""
import datetime
import hashlib
import json
import pathlib
import re
import time
import urllib.error
import urllib.request

DIRECTORY = pathlib.Path(__file__).resolve().parent
ROW_DIRECTORY = DIRECTORY.parent
PUBLISHER = 'https://www.rand.org'
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
LIMIT = 10_000_000
TIMEOUT = 12
MIN_INTERVAL = 10
ROBOTS_RECEIPTS = ROW_DIRECTORY / 'research_20261203T022819Z-35c5d659_e81f99eafd70/requests.jsonl'
RECEIPTS = DIRECTORY / 'requests.jsonl'
TARGETS = {
    'reuse-permissions': '/pubs/permissions.html',
    'naloxone-publication': '/pubs/external_publications/EP68090.html',
    'gsl-pdmp-publication': '/pubs/external_publications/EP68218.html',
    'medical-marijuana-publication': '/pubs/external_publications/EP67480.html',
}
CREDENTIAL_PATTERN = re.compile(
    rb'\b(?:[ps]k\.eyJ[A-Za-z0-9_.-]+|gh[pousr]_[A-Za-z0-9]{20,}|'
    rb'github_pat_[A-Za-z0-9_]{20,}|AIza[A-Za-z0-9_-]{35})\b'
)


class DoNotRedirect(urllib.request.HTTPRedirectHandler):
    """Record a redirect response without making the next request."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def read_receipts(receipt_path):
    """Read JSON Lines receipts when the file exists."""
    if not receipt_path.is_file():
        return []
    return [json.loads(line) for line in receipt_path.read_text().splitlines()]


def request_document(label, url, opener):
    """Record one bounded publisher metadata response, excluding credential matches."""
    receipt = {'label': label, 'url': url, 'method': 'GET',
               'started_utc': datetime.datetime.now(datetime.UTC).isoformat()}
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT,
                                                  'Accept-Encoding': 'identity'})
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as failure:
            response = failure
        with response:
            receipt['status'] = response.code
            receipt['content_type'] = response.headers.get_content_type()
            receipt['declared_bytes'] = response.headers.get('Content-Length')
            if 300 <= response.code < 400:
                receipt['note'] = 'Redirect not followed; destination not saved.'
            elif not receipt['content_type'].startswith('text/'):
                receipt['note'] = 'Non-text response body not read.'
            elif receipt['declared_bytes'] and int(receipt['declared_bytes']) > LIMIT:
                receipt['note'] = 'Declared body exceeds access-test cap; not read.'
            else:
                body = response.read(LIMIT + 1)
                if len(body) > LIMIT:
                    receipt['note'] = 'Body exceeded access-test cap; not saved.'
                else:
                    receipt['body_bytes'] = len(body)
                    receipt['body_sha256'] = hashlib.sha256(body).hexdigest()
                    matches = len(CREDENTIAL_PATTERN.findall(body))
                    if matches:
                        receipt['note'] = 'Potential infrastructure credential; body not saved.'
                        receipt['credential_pattern_matches'] = matches
                    else:
                        output = DIRECTORY / f'{label}.body'
                        output.write_bytes(body)
                        receipt['body'] = output.name
    except (OSError, urllib.error.URLError) as failure:
        receipt['error_type'] = type(failure).__name__
        reason = getattr(failure, 'reason', None)
        if reason is not None:
            receipt['reason_type'] = type(reason).__name__
    receipt['finished_utc'] = datetime.datetime.now(datetime.UTC).isoformat()
    with RECEIPTS.open('a', encoding='utf-8') as log:
        log.write(json.dumps(receipt) + '\n')
    print(label, receipt.get('status', receipt.get('error_type')), flush=True)


def main():
    """Reuse RAND robots evidence, avoid repeat requests, and space requests."""
    robots = [item for item in read_receipts(ROBOTS_RECEIPTS)
              if item.get('address') == PUBLISHER + '/robots.txt']
    assert len(robots) == 1 and 400 <= robots[0]['status'] < 500, robots
    attempted_urls = set()
    for receipt_path in ROW_DIRECTORY.glob('*/requests.jsonl'):
        for receipt in read_receipts(receipt_path):
            attempted_urls.add(receipt.get('url', receipt.get('address')))
    opener = urllib.request.build_opener(DoNotRedirect())
    for label, path in TARGETS.items():
        url = PUBLISHER + path
        if url not in attempted_urls:
            request_document(label, url, opener)
            if label != next(reversed(TARGETS)):
                time.sleep(MIN_INTERVAL)


if __name__ == '__main__':
    main()
