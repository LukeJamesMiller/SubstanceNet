"""One finite Q-043 replay pass; capture dates never become observation dates."""
import argparse
import base64
import hashlib
import io
import json
from datetime import UTC, datetime
from pathlib import Path
import re
import shutil
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import BadZipFile, ZipFile
from xml.etree.ElementTree import ParseError

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / 'collection_records/hrsa-shortage-areas/archive-recovery'
DEST = RECORD / 'final-pass'
PAGE = 'https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn'
PREFIX = 'https://web.archive.org/web/'
REUSED = {'20240929000210', '20240929062104', '20240303095511', '20240303095514'}
LIMIT = 10_000_000


class Exact(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def targets():
    entries = json.loads((RECORD / 'replay-candidates.json').read_text())
    assert REUSED <= {e['timestamp'] for e in entries}
    yield from (e for e in entries if e['timestamp'] not in REUSED)
    stamp = '20250824063641'
    yield dict(timestamp=stamp, original=PAGE, replay_url=f'{PREFIX}{stamp}id_/{PAGE}', mimetype='text/html')


def inspect(body, kind):
    if kind == 'application/pdf':
        from pypdf import PdfReader
        if not body.startswith(b'%PDF-') or not body.rstrip().endswith(b'%%EOF'):
            raise ValueError('Invalid PDF framing')
        reader = PdfReader(io.BytesIO(body), strict=True)
        text = '\n'.join(page.extract_text() for page in reader.pages)
        if not reader.pages or not re.search(r'county', text, re.I) or 'HPSA' not in text:
            raise ValueError('Missing county-label HPSA report content')
        detail = dict(pages=len(reader.pages), geography='Printed county/equivalent labels, not county FIPS or whole-county designations')
    elif kind == 'text/html':
        text = body.decode('utf-8', errors='replace')
        if not re.search(r'<html\b', text, re.I) or not re.search(r'shortage', text, re.I):
            raise ValueError('Not an HRSA shortage-area listing page')
        detail = dict(role='Documentation only; no observation coverage established')
    else:
        from xml.etree import ElementTree
        with ZipFile(io.BytesIO(body)) as archive:
            files = archive.infolist()
            if sum(f.file_size for f in files) > 100_000_000:
                raise ValueError('Workbook exceeds inspection budget')
            sheets = [f for f in archive.namelist() if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', f)]
            if 'xl/workbook.xml' not in archive.namelist() or not sheets or archive.testzip():
                raise ValueError('Invalid workbook structure')
            text = '\n'.join(' '.join(ElementTree.fromstring(archive.read(f)).itertext()) for f in sheets + (['xl/sharedStrings.xml'] if 'xl/sharedStrings.xml' in archive.namelist() else []))
            if not re.search(r'county', text, re.I) or 'HPSA' not in text:
                raise ValueError('Missing county-label HPSA workbook content')
            detail = dict(sheets=len(sheets), geography='Native listing labels; no geographic mapping applied')
    detail['explicit_date_text'] = sorted(set(re.findall(r'\bas\s+of\s+(?:[A-Z][a-z]+\s+\d{1,2},?\s+20\d{2}|20\d{2}-\d{2}-\d{2})\b', text, re.I)))[:30]
    return detail


def save(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, indent=2) + '\n')
    tmp.replace(path)


def acquire(entry, directory):
    receipt = dict(target=entry, authorization='Q-043 (Wayback), Q-016 (HRSA ODbL)', requested_utc=datetime.now(UTC).isoformat(), observation_as_of=None)
    url = f"{PREFIX}{entry['timestamp']}id_/{entry['original']}"
    assert url == entry['replay_url'] and entry['original'].startswith('https://data.hrsa.gov/')
    try:
        request = Request(url, headers={'User-Agent': 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)', 'Accept-Encoding': 'identity'})
        with build_opener(Exact()).open(request, timeout=30) as response:
            receipt.update(status=response.code, retrieved_utc=datetime.now(UTC).isoformat(), retry_after=response.headers.get('Retry-After'), warc=response.headers.get('X-Archive-Src'))
            if response.code != 200 or response.geturl() != url:
                raise ValueError('Not an exact successful replay')
            body = response.read(LIMIT + 1)
            length = response.headers.get('X-Archive-Orig-Content-Length')
        if len(body) > LIMIT or (length is not None and length != str(len(body))):
            raise ValueError('Replay exceeds byte cap or does not match archived length')
        if entry.get('digest') and base64.b32encode(hashlib.sha1(body).digest()).decode() != entry['digest']:
            raise ValueError('Replay fails CDX digest check')
        if re.search(rb'\bsk\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+', body):
            (directory / 'private-response.body').write_bytes(body)
            raise ValueError('Potential incidental Mapbox credential; privately quarantined')
        from pypdf.errors import PdfReadError
        try:
            detail = inspect(body, entry['mimetype'])
        except PdfReadError as error:
            raise ValueError(f'PDF reader rejected replay: {error}') from error
        name = entry['original'].rsplit('/', 1)[-1] if entry['original'] != PAGE else 'listing-page.html'
        (directory / name).write_bytes(body)
        receipt.update(detail, file=name, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
    except HTTPError as error:
        with error:
            receipt.update(status=error.code, retry_after=error.headers.get('Retry-After'), error=f'HTTP {error.code}')
    except (URLError, OSError, ValueError, BadZipFile, ParseError) as error:
        receipt['error'] = f'{type(error).__name__}: {error}'[:500]
    return receipt


def run(work):
    assert json.loads((RECORD / 'evidence/wayback-robots.json').read_text())['status'] == 404
    work.mkdir(parents=True, exist_ok=True)
    results = []
    paced_stop = False
    for entry in targets():
        directory = work / entry['timestamp']
        directory.mkdir(exist_ok=True)
        path = directory / 'receipt.json'
        if path.exists():
            receipt = json.loads(path.read_text())
        else:
            receipt = dict(target=entry, observation_as_of=None, error='Not requested after publisher throttling') if paced_stop else acquire(entry, directory)
            save(path, receipt)
            if not paced_stop and receipt.get('status') not in (429, 503) and not receipt.get('retry_after'):
                sleep(3)
        paced_stop |= receipt.get('status') in (429, 503) or bool(receipt.get('retry_after'))
        results.append(receipt)
    save(work / 'report.json', dict(row=27, existing_verified_as_of='2024-10-15', reused_capture_timestamps=sorted(REUSED), results=results,
        historical_disposition=('review dated evidence' if any(r.get('explicit_date_text') for r in results) else 'closed with limitations' if not paced_stop else 'incomplete: archive throttled'),
        limitations='Undated captures and listing pages are not dated observations. County labels do not imply whole-county designations. No further historical search is queued.',
        next_action='Review only explicit date evidence or throttled targets; otherwise retain existing dated coverage and close historical recovery with limitations.'))


def integrate(work):
    report = json.loads((work / 'report.json').read_text())
    assert {r['target']['timestamp'] for r in report['results']} == {e['timestamp'] for e in targets()}
    DEST.mkdir(parents=True, exist_ok=True)
    for receipt in report['results']:
        if 'file' not in receipt:
            continue
        stamp = receipt['target']['timestamp']
        name = receipt['file']
        assert Path(name).name == name
        source = work / stamp / name
        assert hashlib.sha256(source.read_bytes()).hexdigest() == receipt['sha256']
        directory = DEST / stamp
        directory.mkdir(exist_ok=True)
        shutil.copyfile(source, directory / name)
    save(DEST / 'report.json', report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['acquire', 'integrate'])
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    (run if args.action == 'acquire' else integrate)(args.work)


if __name__ == '__main__':
    main()
