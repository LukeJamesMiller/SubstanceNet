"""Stage the exact catalogued CMS iQIES Q2 2025 bulk CSV in a private job."""
import argparse
import csv
from collections import Counter
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
import hashlib
import json
import mmap
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

WORKSPACE = Path.cwd().resolve()
REPOSITORY = Path('/home/substancenet/SubstanceNet').resolve()
BASE = 'd1db3f7ec34940baad1c7e9d8958a92805aba7b2'
SNAPSHOT = 'first-2025-12'
END_MONTH = '2025-12'
FAMILY = 'iqies'
QUARTER = '2025-04-01'
PERIOD = QUARTER + '/2025-06-30'
TAG = f'{SNAPSHOT}-pos-{FAMILY}-{QUARTER}'
TITLE = 'Provider of Services File - Internet Quality Improvement and Evaluation System'
HOST = 'data.cms.gov'
METADATA = f'https://{HOST}/data-api/v1/dataset-resources/1ac9accd-5974-4fad-90eb-f3b8c093de34'
ACCESS = Path('access_test/row_29/research_20261203T193537Z-9fe6a610_33c6f4b00351')
RESOURCE = ACCESS / 'evidence/iqies-2025-04-01.json'
POLICIES = Path('access_test/row_16/evidence')
TERMS_NAMES = ('legacy-catalog.txt', 'api-faq.txt', 'works-current.txt', 'data-robots-final.txt')
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
RELEASE_ROOT = 'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/'
COOLDOWN = Path.home() / 'substancenet-release-staging' / SNAPSHOT / 'provider-of-services/retry-after.txt'
DESTINATION = Path('staging') / SNAPSHOT / 'provider-of-services' / FAMILY / QUARTER
REPORT = Path('receipts') / f'{FAMILY}-{QUARTER}.json'
ATTEMPT = Path('receipts/csv-transfer.json')
TERMS_RECEIPT = Path('receipts/catalog-validation.json')
DERIVED = Path('derived') / FAMILY / QUARTER
RESERVE = 5_000_000_000
BACKOFF_SECONDS = 300
BLOCK = 1024 * 1024
CSV_TYPES = ('text/csv', 'application/octet-stream')
CONTACT_NOTE = 'Source: Centers for Medicare & Medicaid Services. No CMS endorsement is implied.'

sys.dont_write_bytecode = True
sys.path.insert(0, str(REPOSITORY / 'collectors'))
from parse_row29 import (REQUIRED, SOURCE_ENCODING, build_family, digest, read_json,
                         save_json, screen, verify_family)


def now():
    """Return the current UTC timestamp with offset."""
    return datetime.now(UTC).isoformat()


def output(path):
    """Restrict creation, updates and reads of private artifacts to the job directory."""
    target = (WORKSPACE / path).resolve()
    assert target.is_relative_to(WORKSPACE) and target != WORKSPACE
    assert not target.is_relative_to(REPOSITORY)
    return target


def write_receipt(path, payload):
    """Screen generated JSON and atomically replace its private destination."""
    target = output(path)
    temporary = output(path.with_suffix('.tmp'))
    target.parent.mkdir(parents=True, exist_ok=True)
    save_json(temporary, payload)
    screen(temporary.read_bytes())
    temporary.replace(target)


def catalog():
    """Validate saved CMS catalog, terms, dated metadata and direct-original identity."""
    terms = []
    for name in TERMS_NAMES:
        path = POLICIES / name
        metadata = read_json(REPOSITORY / f'{path}.json')
        assert metadata['status'] == 200 and digest(REPOSITORY / path) == metadata['sha256']
        assert (REPOSITORY / path).stat().st_size == metadata['bytes']
        terms.append(dict(path=str(path), address=metadata['address'], sha256=metadata['sha256'],
                          retrieved_utc=metadata['utc'], accepted=False))
    saved = read_json(REPOSITORY / POLICIES / TERMS_NAMES[0])
    product, = [dataset for dataset in saved['dataset'] if dataset['title'] == TITLE]
    assert (product['license'], product['accessLevel'], product['accessRights']) == (
        'https://www.usa.gov/government-works', 'public', 'Open')
    dated, = [item for item in product['distribution'] if
              item['format'] == 'CSV' and item.get('resourcesAPI') == METADATA]
    assert dated['temporal'] == PERIOD
    inventory, = (REPOSITORY / ACCESS).glob('storage-inventory.csv')
    with inventory.open(newline='') as stream:
        row, = [row for row in csv.DictReader(stream) if
                row['family'] == FAMILY and row['quarter_start'] == QUARTER]
    assert row['scope'] == 'in-period observation' and row['observation_interval'] == PERIOD
    assert dated['downloadURL'] == row['csv_url']
    receipt = read_json(REPOSITORY / RESOURCE)
    assert receipt['url'] == METADATA and receipt['status'] == 200
    body = (REPOSITORY / RESOURCE).with_suffix('.body')
    assert digest(body) == receipt['sha256'] and body.stat().st_size == receipt['bytes']
    resources = read_json(body)['data']
    resource, = [item for item in resources if item['downloadURL'] == dated['downloadURL']]
    assert resource['name'] == row['cms_resource_name'] if 'cms_resource_name' in row else resource['name'].endswith('Q2 2025')
    assert resource['fileSize'] == int(row['advertised_bytes'])
    name = unquote(Path(urlsplit(resource['downloadURL']).path).name)
    assert Path(name).name == name and name.endswith('_Q2_2025.csv')
    published = REPOSITORY / 'snapshots' / SNAPSHOT / 'row_29' / 'manifest.json'
    assert name not in read_json(published)['external_originals'], 'Already registered'
    assert not (REPOSITORY / 'collection_records/provider-of-services' / SNAPSHOT / REPORT.name).exists()
    write_receipt(TERMS_RECEIPT, dict(terms=terms, metadata_receipt=str(RESOURCE), metadata=receipt,
                       catalog_distribution=dated, catalog_resource=resource, resource_attachments=resources,
                       reused_evidence=True, license=product['license'], approved_storage='Q-032'))
    return terms, dated, resource, name


class NoRedirect(HTTPRedirectHandler):
    """Refuse redirects rather than fetching any unreviewed location."""

    def redirect_request(self, request, stream, status, message, headers, address):
        """Leave the HTTP redirect visible as an unsuccessful response."""
        return None


def fetch(resource, name):
    """Perform one paced full GET; retain safe receipts and do not auto-retry failures."""
    address = resource['downloadURL']
    parsed = urlsplit(address)
    assert parsed.scheme == 'https' and parsed.netloc == HOST and not parsed.query and not parsed.fragment
    rules = RobotFileParser()
    rules.parse((REPOSITORY / POLICIES / TERMS_NAMES[-1]).read_text().splitlines())
    assert rules.can_fetch(USER_AGENT, address) and rules.crawl_delay(USER_AGENT) == 10
    if COOLDOWN.exists():
        assert float(COOLDOWN.read_text()) <= time.time(), 'Shared CMS cooldown is still active'
    original = output(DESTINATION / name)
    partial = output(DESTINATION / f'{name}.partial')
    original.parent.mkdir(parents=True, exist_ok=True)
    assert not original.exists() and not partial.exists() and not output(ATTEMPT).exists(), 'Do not repeat a prior GET'
    assert shutil.disk_usage(original.parent).free - 3 * resource['fileSize'] > RESERVE
    time.sleep(rules.crawl_delay(USER_AGENT))
    request = Request(address, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
    receipt = dict(address=address, method='GET', request_started_utc=now(),
                   advertised_bytes=resource['fileSize'], user_agent=USER_AGENT)
    write_receipt(ATTEMPT, {**receipt, 'outcome': 'started'})
    sha256 = hashlib.sha256()
    byte_count = 0
    try:
        with build_opener(NoRedirect()).open(request, timeout=60) as response:
            receipt.update(http_status=response.status, content_type=response.headers.get('Content-Type') or 'not sent',
                           content_length=response.headers.get('Content-Length') or 'not sent',
                           content_encoding=response.headers.get('Content-Encoding') or 'not sent')
            assert response.status == 200 and not response.headers.get('Content-Range')
            assert response.headers.get_content_type() in CSV_TYPES, 'Unexpected media type'
            assert receipt['content_encoding'] in ('identity', 'not sent')
            if receipt['content_length'] != 'not sent':
                assert int(receipt['content_length']) == resource['fileSize']
            with partial.open('xb') as stream:
                for chunk in iter(lambda: response.read(BLOCK), b''):
                    byte_count += len(chunk)
                    assert byte_count <= resource['fileSize'], 'Size exceeds CMS metadata'
                    sha256.update(chunk)
                    stream.write(chunk)
            assert byte_count == resource['fileSize'], 'Response size differs from CMS metadata'
            with partial.open('rb') as stream:
                assert not stream.read(BLOCK).lstrip().startswith(b'<'), 'Unexpected HTML'
                with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as payload:
                    screen(payload)
            partial.replace(original)
    except HTTPError as error:
        receipt['http_status'] = error.code
        receipt['content_type'] = error.headers.get('Content-Type') or 'not sent'
        if error.code == 429:
            header = error.headers.get('Retry-After')
            deadline = time.time() + BACKOFF_SECONDS
            if header:
                try:
                    prescribed = time.time() + int(header) if header.isdigit() else parsedate_to_datetime(header).timestamp()
                    deadline = max(deadline, prescribed)
                    receipt['retry_after'] = header
                except (ValueError, OverflowError, TypeError):
                    receipt['retry_after'] = 'unparseable; minimum fallback applied'
            receipt['cooldown_until_utc'] = datetime.fromtimestamp(deadline, UTC).isoformat()
        write_receipt(ATTEMPT, {**receipt, 'finished_utc': now(), 'outcome': 'failed HTTP request'})
        error.close()
        raise SystemExit(f'CMS HTTP {error.code}; evidence in {ATTEMPT}') from None
    except (AssertionError, URLError, OSError) as error:
        write_receipt(ATTEMPT, {**receipt, 'finished_utc': now(), 'bytes_received': byte_count,
                                     'outcome': 'failed transfer or transport validation', 'error': str(error)})
        raise
    write_receipt(ATTEMPT, {**receipt, 'finished_utc': now(), 'outcome': 'whole CSV staged',
                           'bytes_received': byte_count, 'sha256': sha256.hexdigest()})


def process(terms, dated, resource, name):
    """Profile as CSV, write a release-ready receipt, and reconstruct the derived table."""
    transfer = read_json(output(ATTEMPT))
    original = output(DESTINATION / name)
    assert transfer['address'] == resource['downloadURL'] and transfer['outcome'] == 'whole CSV staged'
    assert original.stat().st_size == transfer['bytes_received'] == resource['fileSize']
    assert digest(original) == transfer['sha256']
    states = Counter()
    categories = Counter()
    blank_identifiers = 0
    with original.open(encoding=SOURCE_ENCODING, newline='') as stream:
        reader = csv.reader(stream, strict=True)
        fields = next(reader)
        positions = {field.upper(): index for index, field in enumerate(fields)}
        assert len(fields) == len(positions) and REQUIRED | {'PGM_PRTCPTN_CD'} <= positions.keys()
        for row in reader:
            assert len(row) == len(fields), f'CSV width at physical line {reader.line_num}'
            states[row[positions['STATE_CD']]] += 1
            categories[row[positions['PGM_PRTCPTN_CD']]] += 1
            blank_identifiers += not row[positions['PRVDR_NUM']]
    assert states and categories
    profile = dict(fields=fields, records=sum(states.values()), records_by_state_label=states,
                   blank_provider_identifiers=blank_identifiers, records_by_program_participation_code=categories)
    first_day, last_day = PERIOD.split('/')
    collector = dict(path=Path(__file__).name, commit=BASE, script_sha256=digest(Path(__file__)),
                     execution='private worker script; not part of base commit',
                     parser_path='collectors/parse_row29.py', parser_sha256=digest(REPOSITORY / 'collectors/parse_row29.py'))
    record = dict(source_row=29, source_name='CMS Provider of Services file', source_address=transfer['address'],
                  request='GET; no query', retrieved_utc=transfer['finished_utc'], file_name=name,
                  file_bytes=transfer['bytes_received'], sha256=transfer['sha256'], release=f'{FAMILY} {QUARTER}',
                  cms_resource_title=resource['name'], cms_catalog_modified=dated['modified'],
                  publisher_release_date='not verified', status_in_source='not stated', terms_file=terms,
                  native_geography='provider address', native_time_step='quarterly extract',
                  coverage_start=first_day, coverage_end=last_day, collector=collector, snapshot=SNAPSHOT,
                  manual_steps='none', notes=CONTACT_NOTE + ' Catalog interval is not a facility operating date. '
                  'This iQIES product is labeled for home health agencies, ambulatory surgical centers, and hospice providers.',
                  publication_status='staged only', planned_asset_url=f'{RELEASE_ROOT}{TAG}/{name}',
                  transfer_receipt=str(ATTEMPT), catalog_evidence=str(RESOURCE), csv_profile=profile)
    write_receipt(DESTINATION / (name + '.sidecar.json'), record)
    directory = output(DERIVED)
    directory.parent.mkdir(parents=True, exist_ok=True)
    provenance = {key: record[key] for key in ('file_name', 'file_bytes', 'sha256', 'source_address', 'release',
                                                'coverage_start', 'coverage_end', 'cms_resource_title')}
    if not directory.exists():
        build_family(original, profile, provenance, directory, FAMILY)
    verification = verify_family(original, profile, provenance, directory)
    write_receipt(DERIVED / 'verification.json', verification)
    write_receipt(REPORT, record)
    print(json.dumps(verification, sort_keys=True), flush=True)


def main():
    """Run one approved partition or validate its saved original without networking."""
    assert __debug__, 'Run without Python optimization'
    assert not WORKSPACE.is_relative_to(REPOSITORY)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', choices=(SNAPSHOT,))
    parser.add_argument('end_month', choices=(END_MONTH,))
    parser.add_argument('--local', action='store_true', help='Verify and build locally; never request the CSV')
    options = parser.parse_args()
    subprocess.run(['git', '-C', str(REPOSITORY), 'diff', '--exit-code', BASE, '--',
                    'collectors/parse_row29.py', str(ACCESS), str(POLICIES)], check=True, stdout=subprocess.DEVNULL)
    terms, dated, resource, name = catalog()
    if not options.local:
        fetch(resource, name)
    process(terms, dated, resource, name)


if __name__ == '__main__':
    main()
