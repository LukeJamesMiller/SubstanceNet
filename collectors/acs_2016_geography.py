"""Stage and validate the original 2012–2016 ACS five-year geography ZIP privately."""
import argparse
from collections import Counter
import csv
from datetime import UTC, datetime
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser
from zipfile import BadZipFile, ZipFile

BASE = 'https://www2.census.gov/programs-surveys/acs/summary_file/'
DIRECTORY = '2016/data/5_year_entire_sf/'
FILENAME = '2016_ACS_Geography_Files.zip'
ADDRESS = BASE + DIRECTORY + FILENAME
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
PROGRAM = 'collectors/acs_2016_geography.py'
SNAPSHOT = 'first-2025-12'
YEAR = '2016'
POLICY = Path('access_test/row_01/evidence')
NOTICES = ('open-gov.html', 'open-data.html', 'citation.html', 'policies.html', 'files-robots.txt')
REPORT_ROOT = Path('collection_records/acs-summary-file')
STAGING = Path('staging') / SNAPSHOT / 'acs-summary-file' / YEAR
ASSET_ROOT = 'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/'
ASSET_TAG = 'first-2025-12-acs-summary-2016'
BUDGET_BYTES = 3_000_000_000
METADATA_ALLOWANCE = 1_000_000
DISK_RESERVE = 5_000_000_000
CHUNK = 1024 * 1024
PROGRESS_BYTES = 8 * CHUNK
TIMEOUT = 45
MAX_MEMBER = 128 * CHUNK
TOKEN_PATTERN = re.compile(rb'(?:pk|sk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_.-]+')
CREDENTIAL_SUFFIXES = ('_TOKEN', '_API_KEY', '_PASSWORD')
MEMBER_PATTERN = re.compile(r'geo/g20165([a-z]{2})\.(csv|txt)')
WORKBOOK_PATTERN = re.compile(r'geo/([A-Z]{2})\.xlsx')
JURISDICTIONS = set('AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC ND NE NH NJ NM NV NY OH OK OR PA PR RI SC SD TN TX UT VA VT WA WI WV WY'.split())


class DirectOnly(HTTPRedirectHandler):
    """Reject redirects; the destination host and path have not been reviewed."""

    def redirect_request(self, request, stream, status, message, headers, address):
        """Stop without following the destination."""
        raise RuntimeError(f'Census redirected the request (HTTP {status}); review destination before continuing.')


def file_hash(path):
    """Compute an independent SHA-256 on a saved file."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save_json(path, document):
    """Atomically checkpoint a private receipt."""
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(document, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    temporary.replace(path)


def verify_evidence(repository):
    """Verify the reviewed policy bytes and the exact publisher directory listing."""
    terms = []
    for name in NOTICES:
        relative = POLICY / name
        path = repository / relative
        receipt = json.loads(path.with_suffix(path.suffix + '.json').read_bytes())
        assert file_hash(path) == receipt['sha256'], relative
        terms.append(dict(path=str(relative), sha256=receipt['sha256'], address=receipt['address'],
                          retrieved_utc=receipt['utc'], accepted=False))
    rules = RobotFileParser()
    rules.parse((repository / POLICY / 'files-robots.txt').read_text().splitlines())
    assert rules.can_fetch(USER_AGENT, ADDRESS), 'Census robots rules prohibit this URL.'
    relative = REPORT_ROOT / 'listings' / DIRECTORY / 'index.html'
    listing = repository / relative
    inventory = json.loads(listing.with_suffix('.json').read_bytes())
    body = listing.read_bytes()
    assert inventory['url'] == BASE + DIRECTORY
    assert len(body) == inventory['bytes'] and hashlib.sha256(body).hexdigest() == inventory['sha256']
    assert body.count(f'href="{FILENAME}"'.encode()) == 1
    return terms, dict(path=str(relative), **inventory)


def fetch(partial, request_record):
    """Stream exactly one unencoded full HTTP response within the reservation."""
    started = time.monotonic()
    checksum = hashlib.sha256()
    request = Request(ADDRESS, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
    request_record.update(requested_utc=datetime.now(UTC).isoformat(), source_address=ADDRESS)
    print('GET', ADDRESS, flush=True)
    with build_opener(DirectOnly()).open(request, timeout=TIMEOUT) as response:
        length = int(response.headers['Content-Length'])
        request_record.update(http_status=response.status, content_length=length,
                              content_type=response.headers.get('Content-Type'),
                              last_modified=response.headers.get('Last-Modified'))
        assert response.status == 200 and response.geturl() == ADDRESS
        assert response.headers.get('Content-Encoding', 'identity') == 'identity'
        assert response.headers.get('Content-Range') is None
        assert 0 < length <= BUDGET_BYTES - METADATA_ALLOWANCE
        assert shutil.disk_usage(partial.parent).free >= DISK_RESERVE + length + METADATA_ALLOWANCE
        with partial.open('xb') as stream:
            progress = PROGRESS_BYTES
            while block := response.read(CHUNK):
                assert stream.tell() + len(block) <= length
                stream.write(block)
                checksum.update(block)
                if stream.tell() >= progress:
                    print(stream.tell(), 'bytes after', round(time.monotonic() - started), 'seconds', flush=True)
                    progress += PROGRESS_BYTES
        assert partial.stat().st_size == length
    request_record['retrieved_utc'] = datetime.now(UTC).isoformat()
    assert file_hash(partial) == checksum.hexdigest(), 'Saved bytes differ from download stream.'
    return length, checksum.hexdigest()


def screen_member(payload, credentials):
    """Reject credential matches without revealing the matched material."""
    assert not TOKEN_PATTERN.search(payload), 'Incidental token pattern detected; quarantine required.'
    for credential in credentials:
        assert credential not in payload, 'Environment credential detected; quarantine required.'


def profile(path):
    """Check every member CRC and validate native county fields without extracting or recoding."""
    county_identifiers = set()
    county_counts = Counter()
    levels = Counter()
    jurisdiction_layouts = {}
    nested_member_count = 0
    credentials = [value.encode() for name, value in os.environ.items()
                   if name.endswith(CREDENTIAL_SUFFIXES) and len(value) >= 8]
    with ZipFile(path) as archive:
        members = archive.infolist()
        names = [member.filename for member in members]
        assert len(names) == len(set(names)) and names
        screen_member(archive.comment, credentials)
        for member in members:
            screen_member(member.filename.encode(), credentials)
            screen_member(member.comment, credentials)
            screen_member(member.extra, credentials)
            if member.is_dir():
                assert member.filename == 'geo/' and archive.read(member) == b''
                continue
            match = MEMBER_PATTERN.fullmatch(member.filename)
            workbook = WORKBOOK_PATTERN.fullmatch(member.filename)
            assert (match or workbook) and 0 < member.file_size <= MAX_MEMBER, member.filename
            # A full read verifies this member's stored CRC without creating another copy on disk.
            payload = archive.read(member)
            assert len(payload) == member.file_size
            screen_member(payload, credentials)
            if workbook:
                jurisdiction, = workbook.groups()
                layout = 'xlsx'
                # Scan decompressed Office XML as well, without comparing parallel presentations.
                with ZipFile(io.BytesIO(payload)) as office:
                    screen_member(office.comment, credentials)
                    nested_names = office.namelist()
                    assert len(nested_names) == len(set(nested_names)) and 'xl/workbook.xml' in nested_names
                    for nested in office.infolist():
                        assert nested.file_size <= MAX_MEMBER
                        screen_member(nested.filename.encode(), credentials)
                        screen_member(nested.comment, credentials)
                        screen_member(nested.extra, credentials)
                        screen_member(office.read(nested), credentials)
                        nested_member_count += 1
            else:
                jurisdiction, layout = match.groups()
                jurisdiction = jurisdiction.upper()
            jurisdiction_layouts.setdefault(jurisdiction, set()).add(layout)
            if layout != 'csv':
                continue
            logical_records = set()
            table = csv.reader(io.TextIOWrapper(io.BytesIO(payload), encoding='latin-1', newline=''), strict=True)
            for row in table:
                assert len(row) == 53 and row[:2] == ['ACSSF', jurisdiction], member.filename
                summary_level, component, logical_record = row[2:5]
                assert re.fullmatch(r'[0-9]{3}', summary_level) and re.fullmatch(r'[A-Z0-9]{2}', component)
                assert re.fullmatch(r'[0-9]{7}', logical_record) and logical_record not in logical_records
                logical_records.add(logical_record)
                levels[summary_level] += 1
                if (summary_level, component) != ('050', '00'):
                    continue
                state, county = row[9:11]
                identifier = state + county
                assert re.fullmatch(r'[0-9]{2}', state) and re.fullmatch(r'[0-9]{3}', county)
                assert row[48] == '05000US' + identifier and identifier not in county_identifiers
                county_identifiers.add(identifier)
                county_counts[jurisdiction] += 1
    assert county_counts.keys() == JURISDICTIONS and jurisdiction_layouts.keys() == JURISDICTIONS | {'US'}
    assert all(layouts == {'csv', 'txt', 'xlsx'} for layouts in jurisdiction_layouts.values())
    assert '01001' in county_identifiers and county_counts['PR'] == 78
    return dict(members=names, crc_checked=len(names), nested_workbook_members_checked=nested_member_count, csv_rows=sum(levels.values()),
                csv_columns=53, rows_by_native_summary_level=dict(levels),
                county_ids=len(county_identifiers), counties_by_jurisdiction=dict(county_counts),
                county_scope='Native summary level 050, component 00; includes Puerto Rico.',
                identifier_fields='STATE (10), COUNTY (11), GEOID (49), LOGRECNO (5); 1-based CSV positions.',
                check_scope='CSV geography structure checked; TXT and XLSX members checked for CRC and credential patterns only. No estimates or margins of error in this geography original.')


def retained_download(partial, failure, expected_hash):
    """Recover locally from a parser defect only after a complete transfer and hash check."""
    assert re.fullmatch(r'[0-9a-f]{64}', expected_hash)
    attempt = json.loads(failure.read_text())
    request_fields = ('requested_utc', 'source_address', 'http_status', 'content_length',
                      'content_type', 'last_modified', 'retrieved_utc')
    record = {name: attempt[name] for name in request_fields}
    assert record['source_address'] == ADDRESS and record['http_status'] == 200
    length = record['content_length']
    assert 0 < length == partial.stat().st_size == attempt['retained_partial_bytes'] <= BUDGET_BYTES - METADATA_ALLOWANCE
    assert file_hash(partial) == expected_hash
    return record, length, expected_hash


def run(repository, workspace, verify_only, recover_sha256):
    """Read project evidence only, and write solely below the explicitly supplied workspace."""
    assert workspace == Path.cwd().resolve() and not workspace.is_relative_to(repository)
    assert not repository.is_relative_to(workspace)
    stage = workspace / STAGING
    records = workspace / REPORT_ROOT / SNAPSHOT / YEAR
    for folder in (stage, records):
        assert folder.resolve().is_relative_to(workspace)
        folder.mkdir(parents=True, exist_ok=True)
    original = stage / FILENAME
    partial = stage / (FILENAME + '.partial')
    sidecar = stage / (FILENAME + '.sidecar.json')
    report = records / (FILENAME + '.json')
    failure = stage / (FILENAME + '.failure.json')
    for path in (original, partial, sidecar, report, failure):
        assert not path.is_symlink(), path
    terms, inventory = verify_evidence(repository)
    if sidecar.exists():
        receipt = json.loads(sidecar.read_bytes())
        assert receipt['source_address'] == ADDRESS and receipt['file_name'] == FILENAME
        assert receipt['file_bytes'] == original.stat().st_size and receipt['sha256'] == file_hash(original)
        checks = profile(original)
    else:
        assert not verify_only, 'No saved original and sidecar to verify.'
        assert not original.exists(), 'Original without a sidecar needs review.'
        if recover_sha256:
            request_record, file_bytes, sha256 = retained_download(partial, failure, recover_sha256)
            checks = profile(partial)
        else:
            assert not partial.exists() and not failure.exists(), 'Retained attempt needs review; no automatic retry.'
            request_record = {}
            try:
                file_bytes, sha256 = fetch(partial, request_record)
                checks = profile(partial)
            except (HTTPError, URLError, OSError, BadZipFile, ValueError, RuntimeError, AssertionError) as error:
                save_json(failure, dict(**request_record, failed_utc=datetime.now(UTC).isoformat(),
                                        error_kind=type(error).__name__, error=str(error),
                                        retained_partial_bytes=partial.stat().st_size if partial.exists() else 0))
                raise
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repository, text=True).strip()
        receipt = dict(source_row=47, source_name='ACS 5-year county tables', **request_record,
                       request='GET; no query; no redirect', sha256=sha256, file_name=FILENAME,
                       file_bytes=file_bytes, release='2012–2016 ACS 5-Year Estimates', status_in_source='not stated',
                       terms_file=terms, listing=inventory, robots_result='Allowed by saved file-host rules.',
                       native_geography='Multiple ACS geographies; native 2016 geography lookup, including Puerto Rico.',
                       native_time_step='five-year estimate geography', coverage_start='2012-01-01',
                       coverage_end='2016-12-31', snapshot=SNAPSHOT, manual_steps='none',
                       collector=dict(path=PROGRAM, commit=None, base_commit=revision,
                                      executed_script_sha256=file_hash(Path(__file__))),
                       notes='U.S. Census Bureau, 2012–2016 American Community Survey 5-Year Estimates, Summary File Geography Files.',
                       publication_status='staged privately only',
                       planned_asset_url=f'{ASSET_ROOT}{ASSET_TAG}/{FILENAME}')
        partial.rename(original)
        save_json(sidecar, receipt)
    save_json(report, dict(**receipt, profile=checks))
    print(f"Verified {original.name}: {receipt['file_bytes']} bytes; {checks['crc_checked']} CRCs; {checks['county_ids']} native county identifiers.", flush=True)


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--verify-only', action='store_true')
    mode.add_argument('--recover-sha256', help='Validate a fully retained download locally using an independently recorded SHA-256.')
    arguments = parser.parse_args()
    run(arguments.repository.resolve(), arguments.workspace.resolve(), arguments.verify_only, arguments.recover_sha256)
