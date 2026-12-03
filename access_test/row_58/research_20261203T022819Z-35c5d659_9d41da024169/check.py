"""Verify this row's receipts and reused policies, without requesting files again."""
from collections import Counter
import datetime
import hashlib
import json
import re

from probe import MAX_BYTES, ROOT, SECRET, USER_AGENT

EVIDENCE = ROOT / 'evidence'
RECORD = ROOT / 'record.md'
ACCESS_ROOT = ROOT.parents[1]
EXPECTED_COUNTS = Counter({'GET': 16, 'HEAD': 8})
OUTFLOW_BYTES = 323_750_055
POLICY_PATTERN = re.compile(r'\| \[([^\]]+)\]\((\.\./\.\./row_0[24]/evidence/[^)]+)\) \| \[[^\]]+\]\[([^\]]+)\] \| ([0-9T:+-]+) \| `([0-9a-f]{64})`')


def check_receipts():
    """Rehash saved bytes, validate each receipt, and check named data headers."""
    method_counts = Counter()
    saved_names = set()
    outflow_size = 0
    for path in sorted(EVIDENCE.glob('*.json')):
        receipt = json.loads(path.read_text())
        method = receipt['method']
        method_counts[method] += 1
        assert receipt['user_agent'] == USER_AGENT and receipt['status'] == 200 and 'error' not in receipt
        assert datetime.datetime.fromisoformat(receipt['utc']).tzinfo == datetime.timezone.utc
        if method == 'HEAD':
            assert 'saved' not in receipt and int(receipt['headers']['Content-Length']) > MAX_BYTES
            if path.stem.startswith('county-'):
                survey_year = int(path.stem.split('-')[-1])
                edition = (EVIDENCE / f'edition-{survey_year}.response').read_text()
                assert receipt['address'].removeprefix('https:') in edition
                assert 'spreadsheetml' in receipt['headers']['Content-Type']
                if survey_year > 2014:
                    outflow_size += int(receipt['headers']['Content-Length'])
            continue
        stored = EVIDENCE / receipt['saved']
        body = stored.read_bytes()
        assert 0 < len(body) == receipt['bytes'] <= MAX_BYTES
        assert hashlib.sha256(body).hexdigest() == receipt['sha256']
        if 'application/pdf' == receipt['headers']['Content-Type']:
            assert body.startswith(b'%PDF-')
        saved_names.add(stored.name)
    assert method_counts == EXPECTED_COUNTS
    assert saved_names == {item.name for item in EVIDENCE.glob('*.response')}
    assert outflow_size == OUTFLOW_BYTES
    print('24 HTTP 200 receipts: 16 documentation GETs and eight HEADs; all 16 saved hashes and applicable size limits checked.')
    print('Seven official edition links match the workbook headers. Six in-period workbook sizes sum to 323,750,055 bytes.')


def check_policy_and_fields():
    """Check the exact earlier policy bytes and the populated record fields."""
    record = RECORD.read_text()
    entries = POLICY_PATTERN.findall(record)
    assert len(entries) == 8
    assert (ROOT / 'break-in-series.txt').read_text().find('2017-2021') != -1
    assert (ROOT / 'methods-2020.txt').read_text().find('Flow counts and mover counts') != -1
    for name, relative_path, source_key, timestamp, digest in entries:
        path = ROOT / relative_path
        assert path.name == name and path.resolve().is_relative_to(ACCESS_ROOT)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        assert datetime.datetime.fromisoformat(timestamp).tzinfo == datetime.timezone.utc
        assert f'[{source_key}]: https://' in record
    fields = record.split('| Field | Finding |\n|---|---|\n', 1)[1].split('\n\n', 1)[0].splitlines()
    assert len(fields) == 24
    for field in fields:
        name, value = field.strip('|').split('|')
        assert name.strip() and value.strip()
    print('Eight reused policy hashes match; source addresses and UTC times present. Both PDFs have extracted text.')
    print('All 24 row-specific specification fields are populated. No numerical body was saved.')


def check_artifacts():
    """Fail if a proposed artifact contains a detected credential pattern."""
    for path in ROOT.rglob('*'):
        if path.is_file() and path.name not in ('probe.py', 'check.py', 'checks.txt'):
            assert not SECRET.search(path.read_bytes()), path.name
    print('Credential-pattern scan found zero matches in responses, receipts, and text and record artifacts.')


if __name__ == '__main__':
    check_receipts()
    check_policy_and_fields()
    check_artifacts()
