"""Check the retained CDC opioid dispensing rate documentation without a network request."""

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

from access_test.row_09.probe import AGENT, LIMIT
from access_test.row_14.probe import DOCUMENT_KINDS, HOST_RULES, RESOURCES, ROOT

REQUESTS = ROOT / 'requests'
EVIDENCE = ROOT / 'evidence'
RECORD = ROOT / 'record.md'
ARCHIVE_NAME = 'archive-sitemap'
CURRENT_DESCRIPTION = 'search-current'
POLICY_DESCRIPTION = 'notice-rights'
MAP_ADDRESS = RESOURCES['current-maps'][1]
POLICY_ADDRESS = RESOURCES['cdc-materials'][1]
SITEMAP_TAG = '{http://www.sitemaps.org/schemas/sitemap/0.9}loc'
COUNTY_PAGE = re.compile(r'https://archive\.cdc\.gov/www_cdc_gov/drugoverdose/rxrate-maps/county(\d{4})\.html')
STATE_PAGE = re.compile(COUNTY_PAGE.pattern.replace('/county', '/state'))
ARCHIVE_YEARS = list(range(2006, 2021))
WITHHELD = {'federal-dispensing', 'federal-prescribing', 'federal-phrase'}
EXPECTED_STATUS = {200: 30, 403: 7, 404: 2}
ZERO_MATCHES = ('portal-search', 'hhs-search', 'portal-prescribing', 'portal-dispensing')
MAP_STATEMENTS = ('retail pharmacy dispensed opioid prescriptions', 'approximately 98% of U.S. counties',
                  'represented in the IQVIA data for a given year from 2019-2024.',
                  'Note: Data are subject to change with future updates.')
POLICY_STATEMENTS = ('or have been licensed by a third party.', 'You may not change the substantive content',
                     'You must state that the material is otherwise available on the agency website for no charge.')


def read_excerpt(name, address):
    """Read the publisher's search snippet for one exact address, not a page or a rate table."""
    result = json.loads((EVIDENCE / (name + '.txt')).read_bytes())
    assert any(item['url'] == address for item in result['response']['docs'])
    snippets = result['highlighting'][address]['strippedContent']
    return ' '.join(snippets).replace('<b>', '').replace('</b>', '')


def check_requests():
    """Match the allowlist to the ledger, the saved evidence, and the published record."""
    assert {path.stem for path in REQUESTS.glob('*.json')} == RESOURCES.keys()
    record = RECORD.read_text()
    status_counts = Counter()
    expected_files = set()
    for name, (kind, address) in RESOURCES.items():
        request = json.loads((REQUESTS / (name + '.json')).read_bytes())
        assert request['kind'] == kind and kind in DOCUMENT_KINDS
        assert request['address'] == address and request['method'] == 'GET' and request['user_agent'] == AGENT
        assert '<' + address + '>' in record and request['utc'] in record and request['sha256'] in record
        assert '(requests/' + name + '.json)' in record and 0 <= request['bytes'] <= LIMIT
        observed_at = datetime.fromisoformat(request['utc'])
        assert observed_at.utcoffset() == timedelta(0)
        if kind != 'robots':
            robots_name = HOST_RULES[urlsplit(address).hostname]
            robots = json.loads((REQUESTS / (robots_name + '.json')).read_bytes())
            assert datetime.fromisoformat(robots['utc']) < observed_at
            if robots['status'] == 200:
                rules = RobotFileParser()
                rules.parse((EVIDENCE / (robots_name + '.txt')).read_text().splitlines())
                assert rules.can_fetch(AGENT, address)
            else:
                assert 400 <= robots['status'] < 500
        status_counts[request['status']] += 1
        assert request['body_saved'] == (name not in WITHHELD)
        if request['body_saved']:
            body = EVIDENCE / (name + '.txt')
            sidecar = EVIDENCE / (name + '.txt.json')
            expected_files.update((body, sidecar))
            content = body.read_bytes()
            assert json.loads(sidecar.read_bytes()) == request and request['bytes'] == len(content)
            assert hashlib.sha256(content).hexdigest() == request['sha256']
            assert request['content_length'] is None or int(request['content_length']) == len(content)
            assert '(evidence/' + body.name + ')' in record
    assert set(EVIDENCE.iterdir()) == expected_files and dict(status_counts) == EXPECTED_STATUS
    print('Documentation requests:', dict(status_counts), 'Bodies verified:', len(expected_files) // 2)


def main():
    """Reproduce the coverage and policy findings without treating search results as data."""
    check_requests()
    map_text = read_excerpt(CURRENT_DESCRIPTION, MAP_ADDRESS)
    policy_text = read_excerpt(POLICY_DESCRIPTION, POLICY_ADDRESS)
    assert all(statement in map_text for statement in MAP_STATEMENTS)
    assert all(statement in policy_text for statement in POLICY_STATEMENTS)
    for catalog_name in ZERO_MATCHES:
        result = json.loads((EVIDENCE / (catalog_name + '.txt')).read_bytes())
        assert result['resultSetSize'] == 0 and result['results'] == []
    sitemap = ElementTree.parse(EVIDENCE / (ARCHIVE_NAME + '.txt'))
    for pattern in (COUNTY_PAGE, STATE_PAGE):
        years = []
        for location in sitemap.iter(SITEMAP_TAG):
            match = pattern.fullmatch(location.text)
            if match:
                years.append(int(match.group(1)))
        assert sorted(years) == ARCHIVE_YEARS
    print('Current 2019–2024 map description and policy clauses verified. '
          'Sitemap lists 15 county and 15 state pages, 2006–2020. No rate table fetched.')


if __name__ == '__main__':
    main()
