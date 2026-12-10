"""Assemble the FY 2018 private integration package from saved delivery evidence."""
import ast
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
import json
from pathlib import Path
from shutil import copyfile

from recover_fmr import REPOSITORY, policy
from hud_fmr_archived_workbooks import digest, dump, screen
from hud_fmr_fy2018_xls import APPLICABILITY_DATE, FILENAME, FISCAL_END, FISCAL_START, SHEET, make_table

ROOT = Path(__file__).resolve().parent
PACKAGE = ROOT / 'package'
RECORD = PACKAGE / 'collection_records/hud-fair-market-rents/archive-recovery/fy2018'
OUTPUT = PACKAGE / 'snapshots/first-2025-12/row_40'
SELECTOR_JOB = ROOT.parent / '20261210T035626Z-e35f6cf5-582c7266e064'
NOTICE = Path('access_test/row_40/research_20261203T022819Z-35c5d659_592b2e656b75/evidence/fy2018-notice.html')
NOTICE_ADDRESS = 'https://www.govinfo.gov/content/pkg/FR-2017-09-01/html/2017-18431.htm'
PUBLISHER = f'https://www.huduser.gov/portal/datasets/fmr/fmr2018/{FILENAME}'
SELECTOR_LINK = f'<li><a href="/portal/datasets/fmr/fmr2018/{FILENAME}">County Level Data File</a> (*.xlsx, 2914 KB)</li>'
SELECTOR_DATE = '<p>[Effective October 2, 2017]</p>'
EFFECTIVE = 'Applicability Date: October 2, 2017 unless HUD receives a request for reevaluation of specific area FMRs as described below.'
UNIT = 'gross rent (shelter rent plus utilities)'
JOB = '20261210T035626Z-e35f6cf5-b2a2d616cfaa'
BASE_HEAD = '6c9346f641a508832ffda1c58a3e42955725f599'
SCRIPTS = ('recover_fmr.py', 'replay_fy2018.py', 'prepare_fy2018.py')


class NoticeText(HTMLParser):
    """Read printable notice text without rewriting its original bytes."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        """Retain text in publisher order."""
        self.parts.append(data)


def read(path):
    """Load a saved JSON object."""
    return json.loads(path.read_bytes())


def public_path(path):
    """Resolve a package file's proposed repository-relative path."""
    return str(path.relative_to(PACKAGE))


def receipt(directory, name):
    """Bind a saved original body to its existing delivery receipt."""
    path = directory / 'receipts' / (name + '.json')
    record = read(path)
    body = (directory / record['body']).read_bytes()
    assert record['body'] == f'private-bodies/{name}.body'
    assert (record['bytes'], record['sha256'], record['complete']) == (len(body), digest(body), True)
    assert record['method'] == 'GET' and record['credential_pattern_hits'] == 0
    for header in ('Content-Length', 'X-Archive-Orig-Content-Length'):
        if header in record['headers']:
            assert len(body) == int(record['headers'][header])
    metadata = {key: value for key, value in record.items() if key != 'body'}
    metadata['private_receipt_sha256'] = digest(path.read_bytes())
    return metadata, body


def notice_record():
    """Verify the existing GovInfo notice and preserve literal date and unit language."""
    path = REPOSITORY / NOTICE
    receipt_path = path.with_suffix('.html.json')
    saved_notice = read(receipt_path)
    body = path.read_bytes()
    screen(body, path.name)
    assert (saved_notice['status'], saved_notice['bytes'], saved_notice['sha256'], saved_notice['address']) == (
        200, len(body), digest(body), NOTICE_ADDRESS)
    reader = NoticeText()
    reader.feed(body.decode('utf-8'))
    text = ' '.join(''.join(reader.parts).split())
    for passage in (EFFECTIVE, UNIT, 'Notice of Fiscal Year (FY) 2018 Fair Market Rents', 'FR Doc No: 2017-18431'):
        assert passage in text, passage
    return dict(path=str(NOTICE), receipt=str(receipt_path.relative_to(REPOSITORY)), path_bytes=len(body),
                sha256=digest(body), retrieval_utc=saved_notice['utc'], reused=True,
                publisher_address=NOTICE_ADDRESS, effective_date_passage=EFFECTIVE, unit_passage=UNIT,
                publication_date='2017-09-01')


def main():
    """Verify evidence, derive three files, and hash every file proposed for integration."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    delivery = RECORD / 'delivery'
    delivery.mkdir(parents=True, exist_ok=True)
    selector, selector_body = receipt(SELECTOR_JOB, 'selector-capture')
    assert selector['status'] == 200
    section = selector_body.split(b'id="data_2018"', 1)[1].split(b'id="data_2017"', 1)[0]
    snippet = (SELECTOR_DATE + '\r\n<ul>\r\n\t' + SELECTOR_LINK).encode()
    assert selector_body.count(snippet) == 1 and snippet in section
    dump(RECORD / 'selector-evidence.json', dict(**selector, exact_excerpt=snippet.decode(),
                                                note='Excerpt only. Recorded body hash and size identify the private original. The adjacent revised attachment was not requested.'))
    lookup, lookup_body = receipt(ROOT, 'fy2018-lookup')
    capture, workbook = receipt(ROOT, 'fy2018-capture')
    assert lookup['status'] == 302 and not lookup_body and lookup['reviewable_redirect'] == capture['url']
    assert capture['status'] == 200 and capture['headers']['Content-Type'] == 'application/vnd.ms-excel'
    policy_evidence = policy()
    assert capture['policies'] == lookup['policies'] == policy_evidence
    stamp, key = capture['url'].split('/web/', 1)[1].split('id_/', 1)
    assert key == PUBLISHER and parsedate_to_datetime(capture['headers']['Memento-Datetime']) == datetime.strptime(stamp, '%Y%m%d%H%M%S').replace(tzinfo=UTC)
    notice = notice_record()
    script_hashes = {}
    for name in SCRIPTS:
        source = ROOT / name
        script_hashes[name] = digest(source.read_bytes())
        copyfile(source, delivery / name)
    dump(RECORD / 'fy2018-lookup.json', lookup)
    dump(RECORD / 'fy2018-capture.json', dict(**capture, original_path=public_path(OUTPUT / FILENAME)))
    sidecar = dict(source_row=40, source_name='HUD Fair Market Rents', source_address=capture['url'], publisher_address=PUBLISHER,
                   request='GET raw Wayback id_ replay; no query, API key or form', retrieved_utc=capture['finished_utc'],
                   retrieval_method='Internet Archive Wayback Machine raw replay under Q-044; not direct publisher retrieval',
                   capture_memento_datetime=capture['headers']['Memento-Datetime'], publisher_capture_key=key,
                   selector_capture=selector['url'], selector_sha256=selector['sha256'], sha256=digest(workbook),
                   selector_evidence=public_path(RECORD / 'selector-evidence.json'), file_name=FILENAME, file_bytes=len(workbook),
                   release='FY 2018 base county-level workbook', status_in_source=EFFECTIVE, terms_file=policy_evidence,
                   native_geography='HUD FMR areas and native county, county subdivision or territorial listings',
                   native_time_step='Federal fiscal year schedule', coverage_start=FISCAL_START, coverage_end=FISCAL_END,
                   base_schedule_applicability_date=APPLICABILITY_DATE,
                   collector=dict(name='replay_fy2018.py using recover_fmr.py', commit=f'Not committed at execution; private worker {JOB}',
                                  assigned_base_commit=BASE_HEAD, delivery_script_sha256=script_hashes),
                   snapshot='first-2025-12', manual_steps='None',
                   notes='Standard fiscal bounds, not local implementation dates. The national base applicability starts October 2, 2017 subject to official exceptions. Neither capture nor retrieval is first publication.',
                   citation='U.S. Department of Housing and Urban Development, FY 2018 base county-level Fair Market Rents workbook',
                   source_notice=NOTICE_ADDRESS, effective_date_evidence=NOTICE_ADDRESS, source_notice_record=notice,
                   fiscal_label_validation=f'BIFF8 sheet and defined name: {SHEET}',
                   delivery_receipt=public_path(RECORD / 'fy2018-capture.json'), lookup_receipt=public_path(RECORD / 'fy2018-lookup.json'))
    (OUTPUT / FILENAME).write_bytes(workbook)
    dump(OUTPUT / (FILENAME + '.sidecar.json'), sidecar)
    results = make_table(OUTPUT, OUTPUT)
    fragment = {path.name: digest(path.read_bytes()) for path in sorted(OUTPUT.iterdir()) if path.is_file()}
    assert len(fragment) == 5
    dump(RECORD / 'manifest-fragment.json', dict(snapshot='first-2025-12', source_row=40, files=fragment))
    dump(RECORD / 'offline-checks.json', dict(release=results, source_notice=notice, selector_excerpt_verified=True,
                                              archive_policy_evidence=policy_evidence, network_requests=2,
                                              replay_response_verified=True, no_revisions_requested_or_compared=True,
                                              scope='FY 2018 changed batch only. No collection-wide checks.'))
    checksums = {}
    for path in sorted(PACKAGE.rglob('*')):
        if path.is_file():
            body = path.read_bytes()
            screen(body, public_path(path))
            if path.suffix == '.py':
                ast.parse(body, filename=path.name)
            checksums[public_path(path)] = digest(body)
    dump(ROOT / 'package-checksums.json', dict(files=checksums))
    print(f'Checked {len(checksums)} integration files; FY 2018: {len(workbook)} original bytes; {results["all_physical_cells_reconstructed"]} physical cells')


if __name__ == '__main__':
    main()
