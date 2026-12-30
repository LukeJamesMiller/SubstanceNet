"""Stage approved CMS Part D annual provider originals in a private production batch."""
import argparse
import csv
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

ROOT = Path(os.environ['SUBSTANCENET_REPO']).resolve(strict=True)
WORKSPACE = Path(os.environ['SUBSTANCENET_JOB_DIR']).resolve(strict=True)
PROGRAM = 'collectors/stage_part_d_years.py'
BASE = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
YEARS = ('2019', '2021', '2022', '2023', '2024')
SNAPSHOT = 'first-2025-12'
PRODUCT = 'part-d-prescribers'
HOLD_PATH = Path.home() / 'substancenet-release-staging' / SNAPSHOT / 'provider-of-services/retry-after.txt'
REASON = 'Distinct annual file from saved CMS dated resources metadata; not the 2019 URL that returned HTTP 429.'
RETRY_YEAR = '2019'
RETRY_AUTHORITY = '3fccf4ef'
RETRY_REASON = 'Owner-authorized single retry of the 2019 original after the December 4 cooldown.'
RETRY_RECEIPT = '2019-transfer.json'
PRODUCTION_ROOT = Path('/mnt/substancenet_data/production-jobs')
RESERVE = 5_000_000_000
BLOCK_SIZE = 1024 * 1024
OVERLAP = 8192


sys.path.insert(0, str(ROOT / 'collectors'))
from cms_part_d_prescribers import INVENTORY, SOURCE
from cms_geographic_rates import CMSFiles, DELAY, HOST
from cms_provider_of_services import RELEASE_ROOT, notices
from census_gazetteer import DirectOnly, USER_AGENT
from parse_cms_part_d_2018 import FLAG_FIELDS, Profile, input_secrets, screen


def now():
    """Return UTC timestamps for transfer receipts."""
    return datetime.now(UTC).isoformat()


def write_json(path, value):
    """Write a screened provenance record only inside this private workspace."""
    assert path.parent == WORKSPACE
    payload = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    screen(payload, input_secrets())
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_bytes(payload)
    temporary.replace(path)


def load_route(year):
    """Require the pinned checkout, annual inventory, resource receipt, and saved terms."""
    subprocess.run(['git', 'merge-base', '--is-ancestor', BASE, 'HEAD'], cwd=ROOT, check=True)
    inputs = ['access_test/row_18', 'access_test/row_16', 'collectors/evidence',
              'OVERRIDES.md', PROGRAM]
    for name in ('cms_part_d_prescribers', 'cms_geographic_rates', 'cms_provider_of_services',
                 'parse_cms_part_d_2018', 'census_gazetteer', 'census_health_insurance', 'cdc_county_overdose'):
        inputs.append(f'collectors/{name}.py')
    subprocess.run(['git', 'diff', '--quiet', BASE, '--', *inputs], cwd=ROOT, check=True)
    pinned_questions = subprocess.check_output(['git', 'show', f'{BASE}:QUESTIONS.md'], cwd=ROOT, text=True)
    current_questions = (ROOT / 'QUESTIONS.md').read_text()
    ruling = re.compile(r'^## Q-030 \(ruled\)\n.*?(?=^## Q-|\Z)', re.MULTILINE | re.DOTALL)
    assert ruling.search(current_questions).group() == ruling.search(pinned_questions).group()
    with INVENTORY.open(newline='') as stream:
        row, = [item for item in csv.DictReader(stream) if item['data_year'] == year]
    assert row['scope_note'] == 'in-period data year'
    receipt_path = ROOT / row['receipt_path']
    receipt = json.loads(receipt_path.read_bytes())
    resource_body = receipt_path.with_suffix('.body').read_bytes()
    resource_hash = hashlib.sha256(resource_body).hexdigest()
    assert resource_hash == row['receipt_body_sha256'] == receipt['sha256']
    assert receipt['url'] == row['resources_address'] and receipt['status'] == 200
    address = row['csv_address']
    assert address.startswith(HOST + '/') and CMSFiles().rules.can_fetch(USER_AGENT, address)
    assert not urlsplit(address).query
    resource, = [item for item in json.loads(resource_body)['data'] if item['downloadURL'] == address]
    assert resource['name'] == f'Medicare Part D Prescribers - by Provider {year}'
    assert resource['fileSize'] == int(row['advertised_csv_bytes'])
    terms = notices()
    return row, resource, terms


def check_retry_eligibility():
    """Refuse a second attempt even when a fresh job workspace is supplied."""
    assert __debug__ and WORKSPACE.is_relative_to(PRODUCTION_ROOT)
    subprocess.run(['git', 'merge-base', '--is-ancestor', RETRY_AUTHORITY, BASE], cwd=ROOT, check=True)
    # The supervisor reserves the row and CMS host. The attempt receipt is
    # written before the GET, so interruption cannot silently permit a replay.
    published = ROOT / 'collection_records' / PRODUCT
    assert not list(published.rglob(RETRY_RECEIPT)), 'Retry already recorded in the repository'
    assert not list(WORKSPACE.parents[1].glob(f'*/*/{RETRY_RECEIPT}')), 'A prior production job recorded the retry'


def fetch(row, resource, path, year):
    """Make one paced GET, retaining the request outcome and any interrupted download."""
    attempt = WORKSPACE / f'{year}-transfer.json'
    assert not attempt.exists() and not path.exists(), 'Do not repeat the same transfer'
    hold = None
    if HOLD_PATH.exists():
        deadline = float(HOLD_PATH.read_text())
        hold = datetime.fromtimestamp(deadline, UTC).isoformat()
        assert time.time() >= deadline, 'Saved CMS cooldown is still active'
    address = row['csv_address']
    required_size = resource['fileSize']
    free = shutil.disk_usage(WORKSPACE).free
    assert free >= RESERVE + required_size, 'Insufficient space above reserve'
    receipt = dict(url=address, method='GET', user_agent=USER_AGENT, retry_reason=REASON,
                   prior_2019_failure='HTTP 429 on 2026-12-04 at approximately 16:20 UTC; no retry made',
                   prior_failure_record='results/20261204T135333Z-0ab42e79.md',
                   known_provider_of_services_hold_until_utc=hold, checked_utc=now(),
                   disk_free_bytes_before=free, expected_bytes=required_size, host_wait_seconds=DELAY)
    if year == RETRY_YEAR:
        check_retry_eligibility()
        receipt.update(retry_reason=RETRY_REASON, owner_revision=RETRY_AUTHORITY,
                       prior_2019_failure='HTTP 429 on December 4 at approximately 16:20 UTC')
    time.sleep(DELAY)
    receipt['started_utc'] = now()
    write_json(attempt, receipt)
    checksum = hashlib.sha256()
    secrets = input_secrets()
    previous = b''
    part = path.with_suffix('.csv.partial')
    started = time.monotonic()
    try:
        request = Request(address, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
        with build_opener(DirectOnly()).open(request, timeout=60) as response:
            receipt.update(http_status=response.status, content_type=response.headers.get_content_type(),
                           content_length=response.headers.get('Content-Length'),
                           content_encoding=response.headers.get('Content-Encoding'))
            assert response.status == 200 and response.geturl() == address
            assert receipt['content_encoding'] in (None, 'identity')
            assert receipt['content_type'] not in ('text/html', 'application/json')
            if receipt['content_length'] is not None:
                assert int(receipt['content_length']) == required_size
            with part.open('xb') as stream:
                while data := response.read(BLOCK_SIZE):
                    screen(previous + data, secrets)
                    previous = data[-OVERLAP:]
                    checksum.update(data)
                    stream.write(data)
                    assert stream.tell() <= required_size
                    if stream.tell() % (100 * BLOCK_SIZE) == 0:
                        print(f'{stream.tell():,} bytes; {time.monotonic() - started:.0f}s', flush=True)
        assert part.stat().st_size == required_size
        part.rename(path)
        receipt.update(outcome='downloaded', sha256=checksum.hexdigest(), file_bytes=required_size)
    except HTTPError as error:
        receipt.update(outcome='HTTP failure', http_status=error.code)
        retry_after = error.headers.get('Retry-After')
        if retry_after:
            try:
                deadline = time.time() + int(retry_after) if retry_after.isascii() and retry_after.isdecimal() else parsedate_to_datetime(retry_after).timestamp()
                receipt['retry_after_utc'] = datetime.fromtimestamp(deadline, UTC).isoformat()
            except (ValueError, TypeError, OverflowError):
                receipt['retry_after_unparsed'] = True
        error_body = error.read(8192)
        receipt['error_body_prefix_bytes'] = len(error_body)
        receipt['error_body_prefix_sha256'] = hashlib.sha256(error_body).hexdigest()
        screen(error_body, secrets)
        (WORKSPACE / f'{year}-http-error.body-prefix').write_bytes(error_body)
        raise
    except Exception as error:
        receipt.update(outcome='transfer failed', error_type=type(error).__name__,
                       partial_bytes=part.stat().st_size if part.exists() else 0)
        raise
    finally:
        receipt['finished_utc'] = now()
        write_json(attempt, receipt)
    return receipt


def verify(row, resource, terms, path, transfer, year):
    """Hash and parse the complete original without changing its byte or cell representation."""
    assert transfer['outcome'] == 'downloaded'
    with path.open('rb') as stream:
        checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
    assert checksum == transfer['sha256']
    assert path.stat().st_size == transfer['file_bytes'] == resource['fileSize']
    prior_manifest = json.loads((ROOT / 'snapshots' / SNAPSHOT / 'row_18/manifest.json').read_bytes())
    assert checksum not in json.dumps(prior_manifest) and path.name not in json.dumps(prior_manifest)
    started = time.monotonic()
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        columns = next(reader)
        assert len(columns) == 84 and len(columns) == len(set(columns))
        for field in ('Prscrbr_First_Name', 'Prscrbr_Last_Org_Name', 'Prscrbr_St1', 'Prscrbr_City', 'Tot_Clms'):
            assert field in columns, field
        profile = Profile(columns)
        count = 0
        for count, record in enumerate(reader, 1):
            assert len(record) == len(columns), f'Wrong column count at record {count}'
            profile.add(record, count)
            if count % 250_000 == 0:
                print(f'{count:,} verified records; {time.monotonic() - started:.0f}s', flush=True)
    assert count > 0
    report = profile.report()
    assert report['identifier_shapes']['Prscrbr_NPI']['distinct_nonblank'] == count
    assert set(report['suppression_flag_patterns']) == set(FLAG_FIELDS)
    report['records'] = count
    report['fields'] = columns
    report['opioid_claim_blank_and_zero'] = report['opioid_claim_blank_and_zero_by_field']['Opioid_Tot_Clms']
    report['suppression_flag_values'] = {name: details['flag_text_counts'] for name, details in report['suppression_flag_patterns'].items()}
    sidecar = dict(source_row=18, source_name=SOURCE, source_address=row['csv_address'], request='GET; no query; identity encoding',
                   retrieved_utc=transfer['finished_utc'], sha256=checksum, file_name=path.name, file_bytes=path.stat().st_size,
                   release=resource['name'], status_in_source='not stated', terms_file=terms, native_geography='prescriber address',
                   native_time_step='annual', coverage_start=f'{year}-01-01', coverage_end=f'{year}-12-31',
                   collector=dict(path=PROGRAM, commit=BASE, path_scope='committed repository program',
                                  sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
                   snapshot=SNAPSHOT, manual_steps='none', notes='Source: Centers for Medicare & Medicaid Services. No endorsement implied. Data year is not publication year. Coverage follows the dated CMS distribution; the CSV has no independent row-level time field. Native address, blanks, flags and zeros are unchanged.',
                   publication_status='staged only', planned_asset_url=f'{RELEASE_ROOT}{SNAPSHOT}-{PRODUCT}/{path.name}',
                   dated_metadata=dict(address=row['resources_address'], retrieved_utc=row['receipt_retrieved_utc'],
                                       receipt_path=row['receipt_path'], sha256=row['receipt_body_sha256'],
                                       catalog_modified=row['catalog_modified']),
                   validation='CMS advertised byte count, streaming and readback SHA-256 equality, distinct original, full strict CSV parse, unique ten-digit NPIs, text geography and suppression profiles, credential screening during GET')
    write_json(path.with_suffix('.csv.sidecar.json'), sidecar)
    write_json(WORKSPACE / f'{year}.json', {**sidecar, 'csv_profile': report})
    print(f'{count:,} records, {len(columns)} columns, {path.stat().st_size:,} bytes, SHA-256 {checksum}', flush=True)


def main():
    """Recover once, or revalidate the already saved original without a request."""
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--verify-only', action='store_true')
    mode.add_argument('--preflight-only', action='store_true')
    parser.add_argument('years', nargs='+', choices=YEARS)
    args = parser.parse_args()
    assert Path.cwd().resolve() == WORKSPACE and not WORKSPACE.is_relative_to(ROOT)
    assert not WORKSPACE.stat().st_mode & 0o077
    assert len(args.years) == len(set(args.years))
    for year in args.years:
        row, resource, terms = load_route(year)
        path = WORKSPACE / Path(urlsplit(row['csv_address']).path).name
        receipt = ROOT / 'collection_records' / PRODUCT / SNAPSHOT / f'{year}.json'
        assert not receipt.exists(), 'Annual original already registered for staging'
        if args.preflight_only:
            if year == RETRY_YEAR:
                check_retry_eligibility()
            print(year, resource['fileSize'], 'bytes; offline route and eligibility checks passed')
            continue
        attempt = WORKSPACE / f'{year}-transfer.json'
        transfer = json.loads(attempt.read_bytes()) if args.verify_only else fetch(row, resource, path, year)
        verify(row, resource, terms, path, transfer, year)


if __name__ == '__main__':
    main()
