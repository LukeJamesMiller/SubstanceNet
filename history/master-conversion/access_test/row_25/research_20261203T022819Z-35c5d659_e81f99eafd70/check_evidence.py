"""Verify the bounded request evidence and render its provenance index."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

from probe import LOG, MAX_BYTES, ROOT, SECRET_PATTERN

EXPECTED_REQUESTS = 24
EXPECTED_BODIES = 22
EXPECTED_ERRORS = 2
INDEX = ROOT / 'request-evidence.md'
REQUEST_LABELS_WITHOUT_BODIES = {'schaeffer-search', 'usc-optic-robots'}
REQUIRED_SECTIONS = ('Official pages, routes, barriers', 'terms, automated access and attribution',
                     'Collection period held', 'Result:', 'Reason:', 'Next action:', 'Needs from Luke')


def validate_rows(rows):
    """Check each provenance record and every original saved response."""
    assert len(rows) == EXPECTED_REQUESTS
    assert len({row['address'] for row in rows}) == EXPECTED_REQUESTS
    assert {row['label'] for row in rows if 'error' in row} == REQUEST_LABELS_WITHOUT_BODIES
    saved_paths = set()
    for row in rows:
        assert row['address'].startswith('https://')
        parsed_time = datetime.fromisoformat(row['time_utc'])
        assert parsed_time.utcoffset().total_seconds() == 0
        assert row['method'] == 'GET'
        if 'body' not in row:
            assert row['error']
            continue
        path = ROOT / row['body']
        body = path.read_bytes()
        assert 0 < len(body) == row['bytes'] <= MAX_BYTES
        assert hashlib.sha256(body).hexdigest() == row['sha256']
        assert 'redaction_count' not in row
        saved_paths.add(path)
    assert len(saved_paths) == EXPECTED_BODIES
    assert saved_paths == set(ROOT.glob('*.body'))
    schaeffer_times = []
    for row in rows:
        if row['address'].startswith('https://schaeffer.usc.edu/'):
            schaeffer_times.append(datetime.fromisoformat(row['time_utc']))
    short_intervals = []
    for earlier, later in zip(schaeffer_times, schaeffer_times[1:]):
        interval = (later - earlier).total_seconds()
        if interval < 10:
            short_intervals.append(interval)
    return short_intervals


def write_index(rows):
    """Render exact addresses, times and content hashes from the request log."""
    lines = ['# Row 25 request evidence', '',
             'See [requests.jsonl](requests.jsonl) for methods, headers and connection errors.',
             'Every saved body is an original documentation or error response. No body contains a policy observations file.', '',
             '| Address | Time (UTC) | HTTP status or error | Saved body | Bytes | SHA-256 |',
             '|---|---|---|---|---:|---|']
    for row in rows:
        file_cell = 'None'
        if 'body' in row:
            file_cell = f"[{row['body']}]({row['body']})"
        status_or_error = row.get('status', row.get('error', ''))
        lines.append(f"| <{row['address']}> | {row['time_utc']} | `{status_or_error}` | "
                     f"{file_cell} | {row.get('bytes', '—')} | `{row.get('sha256', '—')}` |")
    INDEX.write_text('\n'.join(lines) + '\n')


def scan_artifacts():
    """Check all new files and check the record's required groupings."""
    record = (ROOT / 'record.md').read_text()
    for section in REQUIRED_SECTIONS:
        assert section in record
    assert 'Not tested' not in record
    assert not re.search(r'^\|[^\n]*\|[ \t]*\|', record, re.MULTILINE)
    for path in ROOT.iterdir():
        assert path.is_file() and not path.is_symlink()
        assert not SECRET_PATTERN.search(path.read_bytes()), path.name
        if path.suffix == '.py':
            compile(path.read_bytes(), path.name, 'exec')


if __name__ == '__main__':
    rows = [json.loads(line) for line in LOG.read_text().splitlines()]
    short_intervals = validate_rows(rows)
    write_index(rows)
    scan_artifacts()
    print(f'PASS: {EXPECTED_REQUESTS} unique official documentation requests; '
          f'{EXPECTED_BODIES} original bodies matched hashes and sizes; '
          f'{EXPECTED_ERRORS} connection errors have no body; '
          'no empty record table cells; '
          'Python syntax and artifact credential-pattern scan passed.')
    if short_intervals:
        print('FAIL: USC Schaeffer 10-second crawl delay: ' + repr(short_intervals))
        raise SystemExit(1)
