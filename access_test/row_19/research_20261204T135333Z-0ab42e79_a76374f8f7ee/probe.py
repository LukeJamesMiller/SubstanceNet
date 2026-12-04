"""Make bounded, credential-free SAMHSA documentation and handoff probes."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib import error, parse, request, robotparser
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
REPOSITORY = ROOT.parents[2]
DRIVE_HOST = 'https://drive.usercontent.google.com'
LISTING = REPOSITORY / 'collection_records/drive/visible-files.json'
GUIDE = REPOSITORY / 'SubstanceNet_Deferred_Source_Recovery.zip'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
LIMIT = 10_000_000
METHODS = '2023-sae-sub-methodology.pdf'
PUBLISHER = 'https://www.samhsa.gov/data/sites/default/files/reports/rpt56946/2023-sae-sub-methodology/2023-sae-sub-methodology.htm'
DRIVE_VIEW_ROBOTS = REPOSITORY / 'collection_records/drive/robots.txt'
DRIVE_VIEW_ROBOTS_RECEIPT = REPOSITORY / 'collection_records/drive/robots.txt.json'
POLICY = 'https://www.samhsa.gov/about/digital-accessibility/website-policies'
DEFINITIONS = '2021\u20112023 National Survey on Drug Use and Health Substate Region Definitions, SAMHSA, CBHSQ.html'
SHAPE_DUPLICATE = '2023-substate-shapefile-metadata (1).zip'
GUIDE_NAME = 'SubstanceNet_Deferred_Source_Recovery.md'
GUIDE_ROW_START = '## Row 19'
GUIDE_ROW_END = '## Row 30'


class NoRedirect(request.HTTPRedirectHandler):
    """Stop at an unreviewed redirect; do not record redirect query values."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url, label, limit=LIMIT, method='GET'):
    """Record results without retaining error pages or signed addresses."""
    receipt = {'url': url, 'request_started_utc': datetime.now(timezone.utc).isoformat(), 'method': method, 'label': label}
    opener = request.build_opener(NoRedirect)
    try:
        try:
            reply = opener.open(request.Request(url, method=method, headers={'User-Agent': AGENT}), timeout=15)
        except error.HTTPError as failure:
            reply = failure
        with reply:
            receipt.update(status=reply.status, content_type=reply.headers.get_content_type(), content_length=reply.headers.get('Content-Length'))
            if 300 <= reply.status < 400 and reply.headers.get('Location'):
                destination = parse.urlsplit(parse.urljoin(url, reply.headers['Location']))
                receipt['redirect_target'] = destination.scheme + '://' + destination.netloc + destination.path
                receipt['redirect_query_withheld'] = bool(destination.query)
            body = b''
            if method != 'HEAD':
                if receipt['content_length'] and int(receipt['content_length']) > limit:
                    receipt['error'] = 'Advertised body exceeds test limit'
                else:
                    body = reply.read(limit + 1)
                    if len(body) > limit:
                        receipt['error'] = 'Stream exceeds test limit; nothing saved'
                        body = b''
                receipt.update(bytes=len(body), sha256=sha256(body).hexdigest())
            if reply.status != 200:
                body = b''
    except (error.URLError, TimeoutError) as failure:
        receipt['error'] = type(failure).__name__
        if isinstance(failure, error.URLError):
            receipt['underlying_error'] = type(failure.reason).__name__
        body = b''
    receipt['response_finished_utc'] = datetime.now(timezone.utc).isoformat()
    with (ROOT / 'requests.jsonl').open('a') as stream:
        stream.write(json.dumps(receipt) + '\n')
    print(label, receipt.get('status'), receipt.get('bytes'), receipt.get('error', ''))
    return receipt, body


def robots_allow(source, robots, status):
    """Implement Q-002 handling for denied or unavailable robots replies."""
    if status and 400 <= status < 500:
        return True
    if status != 200:
        return False
    rules = robotparser.RobotFileParser()
    rules.parse(robots.decode().splitlines())
    return rules.can_fetch(AGENT, source)


def mapped_entries():
    """Match row 19 files to the guide; filenames alone do not verify bytes."""
    entries = json.loads(LISTING.read_text())
    with ZipFile(GUIDE) as archive:
        row_guide = archive.read(GUIDE_NAME).decode().split(GUIDE_ROW_START)[1].split(GUIDE_ROW_END)[0]
    urls = re.findall(r'\]\((https://www\.samhsa\.gov/[^ )]+)\)', row_guide)
    by_name = {parse.unquote(url.rsplit('/', 1)[1]): url for url in urls}
    results = []
    for entry in entries:
        name = entry['file_name']
        guide_name = name
        if name == DEFINITIONS:
            guide_name = '2023-nsduh-sae-sub-region-defs.htm'
        if name == SHAPE_DUPLICATE:
            guide_name = '2023-substate-shapefile-metadata.zip'
        if guide_name not in by_name:
            continue
        drive_id = entry['drive_file_id']
        assert re.fullmatch(r'[A-Za-z0-9_-]+', drive_id)
        assert Path(name).name == name
        candidate_url = f'{DRIVE_HOST}/download?id={drive_id}&export=download'
        results.append(dict(entry, publisher_url_lead=by_name[guide_name], candidate_download_url=candidate_url,
                            local_processing_path=f'~/.substancenet-drive/{drive_id}/{name}', original_verified=False,
                            publisher_retrieval_utc=None, drive_download_utc=None, bytes=None, sha256=None))
    return results


def drive_entry(name):
    """Select the requested visible handoff entry from the guide crosswalk."""
    matches = [entry for entry in mapped_entries() if entry['file_name'] == name]
    assert len(matches) == 1
    return matches[0]


def record_route_checks():
    """Record pending files and robots restrictions without contacting payload URLs."""
    entries = mapped_entries()
    assert len(entries) == 12
    assert len({entry['drive_file_id'] for entry in entries}) == len(entries)
    robots = (ROOT / 'drive-usercontent-robots.txt').read_bytes()
    receipt = json.loads((ROOT / 'drive-usercontent-robots.json').read_text())
    assert len(robots) == receipt['bytes'] and sha256(robots).hexdigest() == receipt['sha256']
    for entry in entries:
        entry['candidate_download_allowed_by_robots'] = robots_allow(entry['candidate_download_url'], robots, receipt['status'])
        assert not entry['candidate_download_allowed_by_robots']
    (ROOT / 'handoff-leads.json').write_text(json.dumps(entries, indent=2, ensure_ascii=False) + '\n')
    print('Visible file IDs mapped to guide:', len(entries), 'Payload routes disallowed by robots:', len(entries))


def documentation_view():
    """Check the public Drive file view without requesting its download payload."""
    entry = drive_entry(METHODS)
    url = entry['view_url']
    robots = DRIVE_VIEW_ROBOTS.read_bytes()
    receipt = json.loads(DRIVE_VIEW_ROBOTS_RECEIPT.read_text())
    assert sha256(robots).hexdigest() == receipt['sha256']
    assert robots_allow(url, robots, receipt['status'])
    response, body = fetch(url, 'drive-methodology-view', 2_000_000)
    if response.get('status') == 200 and response['content_type'] == 'text/html' and body:
        # Record only whether the view names the expected file or destination.
        facts = {
            'url': url,
            'names_methodology_pdf': METHODS.encode() in body,
            'mentions_download_host': DRIVE_HOST.encode() in body,
            'binary_requested': False,
            'original_verified': False,
        }
        (ROOT / 'drive-view-findings.json').write_text(json.dumps(facts, indent=2) + '\n')


def main():
    """Separate documentation, estimate and destination robots probes."""
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=('robots', 'publisher-doc', 'publisher-pdf', 'drive-view', 'route-checks'))
    args = parser.parse_args()
    if args.stage == 'robots':
        receipt, body = fetch(DRIVE_HOST + '/robots.txt', 'drive-usercontent-robots', 512_000)
        (ROOT / 'drive-usercontent-robots.json').write_text(json.dumps(receipt, indent=2) + '\n')
        if body:
            (ROOT / 'drive-usercontent-robots.txt').write_bytes(body)
    elif args.stage == 'publisher-doc':
        fetch(POLICY, 'samhsa-policy-new-path', 1_000_000)
        time.sleep(1)
        fetch(PUBLISHER, 'samhsa-methodology-html', 2_000_000)
    elif args.stage == 'publisher-pdf':
        receipt, body = fetch(drive_entry(METHODS)['publisher_url_lead'], 'samhsa-methodology-pdf', 2_000_000)
        if receipt.get('status') == 200 and body.startswith(b'%PDF-'):
            (ROOT / METHODS).write_bytes(body)
    elif args.stage == 'drive-view':
        documentation_view()
    else:
        record_route_checks()


if __name__ == '__main__':
    main()
