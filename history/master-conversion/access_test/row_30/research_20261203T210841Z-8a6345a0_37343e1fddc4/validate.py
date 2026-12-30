"""Verify recovery provenance and catalog evidence without network requests."""

import hashlib
import json
import re

from probe import BYTE_LIMIT, HOST, PAGES, RECEIPTS, ROOT, SECRET_PATTERN, USER_AGENT

PRIOR_ARTIFACTS = ROOT.parent / 'research_20261203T022819Z-35c5d659_9645a24ca7ae'
PRIOR_HISTORY = ROOT.parent / 'research_20261203T193537Z-9fe6a610_77fc8dbccffc'
CATALOG_EVIDENCE = PRIOR_ARTIFACTS / 'evidence' / 'catalog-directory.json'
LATEST_SEARCH = PRIOR_ARTIFACTS / 'evidence' / 'catalog-2025.json'
EDITION_SURVEYS = {
    'wtri-ceqa': (2016, 2015, 'NSSATS'),
    'mbah-sf2h': (2016, 2015, 'N-SSATS'),
    '8c5r-et7h': (2016, 2015, 'N-MHSS'),
    'imky-7e98': (2017, 2016, 'N-SSATS'),
    '8pqk-7wt7': (2017, 2016, 'N-MHSS'),
    '3uqn-u879': (2018, 2017, 'N-SSATS'),
    'mxmm-vz2c': (2018, None, None),
    'stvm-9k3q': (2019, 2018, 'N-SSATS'),
    'mj9n-24tu': (2019, 2018, 'N-MHSS'),
    'gcih-8ja6': (2020, 2019, 'N-SSATS'),
    'sbxr-dd7f': (2020, 2019, 'N-MHSS'),
    'b57x-hkvq': (2021, 2020, 'N-SSATS'),
    '9uyx-aqen': (2021, 2020, 'N-MHSS'),
    'fyvz-fdsf': (2022, 2021, 'N-SUMHSS'),
    'vyhi-q9v4': (2022, 2021, 'N-SUMHSS'),
    'j5g5-ydt3': (2023, 2022, 'N-SUMHSS'),
    'e2vu-6y6k': (2023, 2022, 'N-SUMHSS'),
    '4p2u-z9ym': (2024, 2023, 'N-SUMHSS'),
    'xy4t-vs86': (2024, 2023, 'N-SUMHSS'),
}


def load_receipts(path):
    """Read each recorded request without changing its evidence."""
    return [json.loads(line) for line in path.read_text().splitlines()]


def validate_request():
    """Verify the only new request, its response, and absence of repeats."""
    receipts = load_receipts(RECEIPTS)
    assert len(receipts) == 1
    receipt = receipts[0]
    assert receipt['address'] == HOST + PAGES['directory-2024-migrated']
    for directory in (PRIOR_ARTIFACTS, PRIOR_HISTORY):
        for prior_receipt in load_receipts(directory / 'requests.jsonl'):
            assert receipt['address'] not in (prior_receipt.get('address'), prior_receipt.get('url'))
    assert receipt['method'] == 'GET' and receipt['user_agent'] == USER_AGENT
    assert receipt['status'] == 403 and receipt['content_type'] == 'text/html'
    assert receipt['utc'].endswith('+00:00')
    body = (ROOT / receipt['evidence']).read_bytes()
    assert len(body) == receipt['bytes'] == int(receipt['content_length']) == 118 < BYTE_LIMIT
    assert hashlib.sha256(body).hexdigest() == receipt['sha256']
    assert b'403 Forbidden' in body and not SECRET_PATTERN.search(body)
    print('PASS: one distinct request; valid UTC receipt, denial, bytes, hash, and credential screen')


def validate_catalog():
    """Check edition titles and explicitly reported survey years independently."""
    catalog = json.loads(CATALOG_EVIDENCE.read_bytes())
    newest = json.loads(LATEST_SEARCH.read_bytes())
    assert catalog['resultSetSize'] == len(catalog['results']) == 68
    assert newest['resultSetSize'] == len(newest['results']) == 56
    for search in (catalog, newest):
        for item in search['results']:
            assert not re.search(r'2025.*\bdirectory\b|\bdirectory\b.*2025', item['resource']['name'], re.I)
    resources = {item['resource']['id']: item['resource'] for item in catalog['results']}
    for identifier, (edition, survey, survey_name) in EDITION_SURVEYS.items():
        metadata = resources[identifier]
        description = metadata['description']
        assert str(edition) in metadata['name'] or str(edition) in description
        if survey is None:
            assert not re.search(r'\b(?:19|20)\d\d\b', description)
        else:
            assert f'responded to the {survey} ' in description and survey_name in description
    for identifier in ('4p2u-z9ym', 'xy4t-vs86'):
        description = resources[identifier]['description']
        assert 'PDF and Excel' in description and 'separate tab on the Excel version' in description
    print('PASS: 19 catalog records checked against the inventory; no 2025 directory title in 68 and 56 results')


if __name__ == '__main__':
    validate_request()
    validate_catalog()
