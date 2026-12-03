"""Validate response provenance, the two distinct route checks, and import safety."""
from datetime import datetime
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from sanitize import QUARANTINE

ROOT = Path(__file__).resolve().parent
LIMIT = 10_000_000
FIELDS = ('Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
          'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
          'Native geography', 'Area covered', 'Native time step',
          'First and last period', 'Collection period held', 'Release schedule',
          'Revisions', 'History kept', 'Suppression', 'Definition breaks', 'Size',
          'Rate limits', 'Needs from Luke', 'Result')
PATTERNS = (
    rb'(?:pk|sk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+',
    rb'(?:AKIA|ASIA)[A-Z0-9]{16}',
    rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',
    rb'(?i)(?:api[_-]?key|x-amz-signature|x-amz-credential)\s*[:=]\s*[\"\x27]?[A-Za-z0-9_/-]{26,}',
    rb'gh[pousr]_[A-Za-z0-9]{25,}',
)


def verify_file(path, bytes_expected, hash_expected):
    """Check the exact stored length and digest."""
    body = path.read_bytes()
    assert len(body) == bytes_expected <= LIMIT
    assert hashlib.sha256(body).hexdigest() == hash_expected
    return body


def validate():
    """Check every local evidence item without network or credential disclosure."""
    record = (ROOT / 'record.md').read_text()
    fields_found = re.findall(r'^\| ([^|]+?) \| (.+) \|$', record, re.M)
    assert tuple(key for key, _ in fields_found[1:]) == FIELDS
    assert all(value.strip() for _, value in fields_found[1:])
    requests = [json.loads(line) for line in (ROOT / 'requests.jsonl').read_text().splitlines()]
    by_label = {item['label']: item for item in requests}
    assert len(requests) == len(by_label)
    redactions = {item['label']: item for item in json.loads((ROOT / 'redactions.json').read_text())}
    sensitive_values = set()
    public_bodies = 0
    for item in requests:
        parsed = urlsplit(item['url'])
        assert parsed.scheme == 'https' and not parsed.username and not parsed.password
        assert datetime.fromisoformat(item['time_utc']).utcoffset() is not None
        if 'path' not in item:
            assert item.get('error')
            continue
        public_bodies += 1
        public = ROOT / item['path']
        label = item['label']
        if label not in redactions:
            verify_file(public, item['bytes'], item['sha256'])
            continue
        entry = redactions[label]
        assert entry['original_sha256'] == item['sha256']
        assert entry['original_bytes'] == item['bytes']
        assert entry['url'] == item['url'] and entry['time_utc'] == item['time_utc']
        assert entry['public_path'] == item['path'] and entry['redactions'] == 1
        sanitized = verify_file(public, entry['public_bytes'], entry['public_sha256'])
        private = QUARANTINE / f'{label}.body'
        assert private.stat().st_mode & 0o077 == 0
        original = verify_file(private, entry['original_bytes'], entry['original_sha256'])
        if label == 'webapp-js':
            secret, = re.findall(rb'(?<=API_KEY=)[A-Za-z0-9_-]{30,}', original)
            sensitive_values.add(secret)
            assert original.replace(secret, b'[REDACTED INCIDENTAL CREDENTIAL]') == sanitized
        else:
            object_key, = parse_qs(parsed.query)['key']
            signed = urlsplit(json.loads(original)[object_key])
            assert signed.hostname == item['storage_host']
            for parameter_value in parse_qs(signed.query).values():
                sensitive_values.update(value.encode() for value in parameter_value if len(value) >= 25)
            sensitive_values.add(signed.query.encode())
            assert original.replace(signed.query.encode(), b'[REDACTED SIGNED URL PARAMETERS]') == sanitized
    assert by_label['arrest-link']['status'] == by_label['nibrs-link']['status'] == 200
    assert by_label['drug-arrest-2019']['status'] == 200
    summary = (ROOT / 'drug-arrest-2019.body').read_text()
    row = re.search(r'<tr[^>]*>(?:(?!</tr>).)*?Drug abuse violations(?:(?!</tr>).)*?</tr>', summary, re.S)[0]
    assert ' '.join(html.unescape(re.sub(r'<[^>]*>', ' ', row)).split()) == 'Drug abuse violations 1,558,862'
    masters = {entry['id']: entry for entry in json.loads((ROOT / 'masters.body').read_text())}
    assert (masters['asr']['minYear'], masters['asr']['maxYear']) == (1985, 2025)
    assert (masters['nibrs']['minYear'], masters['nibrs']['maxYear']) == (1991, 2025)
    assert 'Estimated Drug Quantity' in (ROOT / 'webapp-js.sanitized.js').read_text()
    assert '2021 Expanded Homicide Data includes fewer homicides' in (ROOT / 'pages-js.body').read_text()
    assert 'no-data-years' in (ROOT / 'pages-js.body').read_text()
    assert all(item['method'] == 'GET' for item in requests)
    assert not any(urlsplit(item['url']).path.endswith('.zip') for item in requests)
    for path in ROOT.rglob('*'):
        if path.is_file():
            data = path.read_bytes()
            assert not any(value in data for value in sensitive_values), path.name
            assert not any(re.search(pattern, data) for pattern in PATTERNS), path.name
            assert len(data) <= LIMIT, path.name
    print(f'PASS: {len(FIELDS)} fields; {len(requests)} provenance records; '
          f'{public_bodies} public response files; {len(redactions)} original/sanitized pairs; '
          'no unredacted detected values or configured credential patterns; no archive requests.')


if __name__ == '__main__':
    validate()
