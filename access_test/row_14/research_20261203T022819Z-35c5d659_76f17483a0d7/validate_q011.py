"""Verify the Q-011 request evidence without downloading or rewriting any source value."""

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

from .probe_q011 import ARTIFACTS, ADDRESSES, LIMIT, guard

TABLE_TITLE = 'US County Prescribing Rates'
CAPTION = 'U.S. County Prescribing Rates, 2018'
COLUMNS = ['County', 'State', 'County FIPS Code', 'Opioid Dispensing Rate per 100']
ARCHIVE_NOTICE = b'This page is archived for historical purposes and is no longer being updated.'
REVIEW_DATE = b'<span id="last-reviewed-date">December 7, 2020</span>'
EXPECTED_STATUS = {'current': 403, 'archive-2018': 200, 'archive-2016': 200,
                   'archive-2017': 200, 'archive-2020': 200, 'geography-note': 200}
EXPECTED_OBSERVATIONS = 2881
COUNTY_PATTERN = re.compile(r'[0-9]{4,5}')
STATE_PATTERN = re.compile(r'[A-Z]{2}')
RATE_PATTERN = re.compile(r'[0-9]+(?:\.[0-9]+)?')


class CountyTable(HTMLParser):
    """Read the identified table's caption, headers, and cells as text only."""

    def __init__(self):
        """Start outside the desired table."""
        super().__init__()
        self.table_count = 0
        self.inside = False
        self.cell = None
        self.cell_text = []
        self.caption = ''
        self.rows = []

    def handle_starttag(self, tag, attributes):
        """Recognize the requested table and open one cell or caption."""
        if tag == 'table' and dict(attributes).get('title') == TABLE_TITLE:
            assert not self.inside
            self.inside = True
            self.table_count += 1
        if self.inside and tag == 'tr':
            self.rows.append([])
        if self.inside and tag in {'th', 'td', 'caption'}:
            assert self.cell is None
            self.cell = tag
            self.cell_text = []

    def handle_data(self, data):
        """Append text from the current title or cell without changing its value."""
        if self.inside and self.cell:
            self.cell_text.append(data)

    def handle_endtag(self, tag):
        """Close the cell or table when the matching end tag is reached."""
        if self.inside and tag == self.cell:
            cell_value = ''.join(self.cell_text).strip()
            if tag == 'caption':
                self.caption = cell_value
            else:
                self.rows[-1].append(cell_value)
            self.cell = None
        if self.inside and tag == 'table':
            assert self.cell is None
            self.inside = False


def validate_request(identifier, status):
    """Verify request metadata and the size, hash and guard of any retained body."""
    matches = list((ARTIFACTS / 'requests').glob(identifier + '-*.json'))
    assert len(matches) == 1, identifier
    raw_metadata = matches[0].read_bytes()
    assert not guard(raw_metadata), identifier
    metadata = json.loads(raw_metadata)
    assert metadata['address'] == ADDRESSES[identifier] and metadata['utc'] and metadata['status'] == status
    assert metadata['authorization'] == 'Q-011'
    if metadata['method'] == 'HEAD':
        assert not metadata['body_saved'] and metadata['content_type'] == 'text/html'
        print(identifier, 'HTTP', status, 'HEAD: Content-Length', metadata['content_length'])
        return None
    assert metadata['method'] == 'GET' and metadata['body_saved']
    content = Path(metadata['body_path']).read_bytes()
    assert not guard(content), identifier
    assert 0 < len(content) <= LIMIT and metadata['bytes'] == len(content)
    assert hashlib.sha256(content).hexdigest() == metadata['sha256']
    print(identifier, 'HTTP', status, 'GET:', len(content), 'bytes, matching SHA-256; guard passed')
    return content


def validate_county_table(content):
    """Check the archive notice, table structure, identifier strings and rate values."""
    assert ARCHIVE_NOTICE in content and REVIEW_DATE in content
    table = CountyTable()
    table.feed(content.decode('utf-8'))
    table.close()
    assert table.table_count == 1 and table.caption == CAPTION and table.rows[0] == COLUMNS
    observations = table.rows[1:]
    assert len(observations) == EXPECTED_OBSERVATIONS and all(len(row) == len(COLUMNS) for row in observations)
    states = set()
    identifiers = set()
    identifier_lengths = set()
    nonnumeric = set()
    for county, state, identifier, rate in observations:
        assert county and STATE_PATTERN.fullmatch(state) and COUNTY_PATTERN.fullmatch(identifier)
        assert identifier not in identifiers and rate
        identifiers.add(identifier)
        identifier_lengths.add(len(identifier))
        states.add(state)
        if not RATE_PATTERN.fullmatch(rate):
            nonnumeric.add(rate)
    assert len(states) == 51 and "DC" in states and identifier_lengths == {4, 5} and not nonnumeric
    assert ['AUTAUGA', 'AL', '1001', '96.7'] in observations
    print('2018 observations:', len(observations), '; unique identifiers:', len(identifiers))
    print('2018 state or territory codes:', len(states), ', '.join(sorted(states)))
    print('Original identifier lengths:', sorted(identifier_lengths), '; nonnumeric rate markers:', sorted(nonnumeric))


def main():
    """Run the request, archive and search validations."""
    responses = {}
    for identifier, status in EXPECTED_STATUS.items():
        responses[identifier] = validate_request(identifier, status)
    assert b'<TITLE>Access Denied</TITLE>' in responses['current']
    validate_county_table(responses['archive-2018'])
    search = json.loads(responses['geography-note'])['response']
    assert isinstance(search['docs'], list) and len(search['docs']) <= search['numFound']
    print('Geography query:', search['numFound'], 'matches;', len(search['docs']), 'inspected')
    assert not list((ARTIFACTS / 'requests').glob('*2019*'))


if __name__ == '__main__':
    main()
