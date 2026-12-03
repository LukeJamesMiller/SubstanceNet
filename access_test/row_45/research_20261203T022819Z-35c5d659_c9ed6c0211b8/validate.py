"""Verify the completeness and integrity of the documentation-only investigation."""
import base64
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from probe import LIMIT, SECRET

ROOT = Path(__file__).resolve().parent
FIELDS = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
    'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
    'Native geography', 'Area covered', 'Native time step', 'First and last period',
    'Collection period held', 'Release schedule', 'Revisions', 'History kept',
    'Suppression', 'Definition breaks', 'Size', 'Rate limits', 'Needs from Luke', 'Result',
)
MAIN = 'evictionlab.org'
ROBOTS_ONLY = {
    'api.github.com': False,
    'data.evictionlab.org': True,
    'data-downloads.evictionlab.org': True,
    'eviction-lab-data-downloads.s3.amazonaws.com': True,
    'research.princeton.edu': True,
}
MAIN_PATHS = {'/robots.txt', '/get-the-data/', '/methods/', '/terms-of-use/', '/eviction-tracking/'}
EXCLUSION = b'User-Agent: *\nDisallow: /'
KEY_PASSAGES = {
    'v2-release': ['2022-07-11', 'from 2016 to 2018', 'missing reliable data for counties that were home to 33% of renting households', '95% credible intervals'],
    'national': ['2023)', '2018-05-11', '2016'],
    'legacy-downloads': ['You can perform statistical analysis on the court data and the proprietary data but NOT on the modeled estimates.'],
    'legacy-imputation': ['download non-imputed data'],
    'download-template': ['type="email"', 'required'],
    'tracking-downloads': ['Version 4.0.', '"sealed"', 'August 2024'],
}


def validate():
    """Check record fields and citations, and verify retained bytes and key evidence."""
    report = (ROOT / 'record.md').read_text()
    fields = re.findall(r'^\| ([^|]+) \| (.+) \|$', report, flags=re.MULTILINE)[1:]
    assert tuple(field for field, finding in fields) == FIELDS
    for field, finding in fields:
        assert re.search(r'\]\[|\]\(', finding), field
    references = set(re.findall(r'\]\[([^\]]+)\]', report))
    definitions = set(re.findall(r'^\[([^\]]+)\]: https://', report, flags=re.MULTILINE))
    assert references <= definitions
    requests = [json.loads(line) for line in (ROOT / 'requests.jsonl').read_text().splitlines()]
    assert len(requests) == len({event['url'] for event in requests}) == 24
    assert len(requests) == len({event['label'] for event in requests})
    retained = set()
    for event in requests:
        assert event['method'] == 'GET'
        assert datetime.fromisoformat(event['time_utc']).utcoffset().total_seconds() == 0
        parsed = urlsplit(event['url'])
        assert parsed.scheme == 'https'
        if parsed.netloc == MAIN:
            assert parsed.path in MAIN_PATHS and event['status'] == 403
        else:
            assert parsed.netloc in ROBOTS_ONLY
            if ROBOTS_ONLY[parsed.netloc]:
                assert parsed.path == '/robots.txt'
            else:
                assert parsed.path.startswith(('/robots.txt', '/orgs/EvictionLab', '/repos/EvictionLab/eviction-lab-website/'))
        if 'path' not in event:
            assert event['label'] == 'data-robots' and event['status'] is None and event['error']
            continue
        document = (ROOT / event['path']).read_bytes()
        retained.add(event['path'])
        assert len(document) == event['bytes'] <= LIMIT
        assert hashlib.sha256(document).hexdigest() == event['sha256']
        assert not SECRET.search(document), event['path']
        if '/contents/' in parsed.path:
            encoding = json.loads(document)
            assert event['status'] == 200 and encoding['encoding'] == 'base64'
            decoded = base64.b64decode(encoding['content'])
            assert not SECRET.search(decoded), event['path']
            for passage in KEY_PASSAGES.get(event['label'], []):
                assert passage in decoded.decode('utf-8'), (event['label'], passage)
    assert retained == {path.name for path in ROOT.glob('*.body')}
    for label in ('downloads-robots', 's3-robots'):
        event = next(item for item in requests if item['label'] == label)
        assert event['status'] == 200 and (ROOT / event['path']).read_bytes() == EXCLUSION
    for path in ROOT.iterdir():
        if path.is_file():
            assert not SECRET.search(path.read_bytes()), path.name
    print(f'PASS: {len(fields)} cited fields, {len(requests)} documentation or robots requests, {len(retained)} saved responses, two exclusions, key passages, no data requests and no matching credential patterns.')


if __name__ == '__main__':
    validate()
