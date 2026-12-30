"""Check the federal catalog for HUD's quarterly release metadata. No data or sign-in."""

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, build_opener

from access_test.row_09.probe import AGENT, HEADERS, LIMIT, NoRedirect, TIMEOUT
from access_test.row_10.probe import check_robots, sensitive, write_new

ROW = Path(__file__).resolve().parent
ROBOTS_DIRECTORY = ROW.parent / 'row_10'
CATALOG = 'https://catalog.data.gov/'
ADDRESSES = {'search': CATALOG + '?q=%22ZIP+Code+Crosswalk%22'}
PUBLIC_PATHS = ('/dataset/', '/harvest_record/')
PUBLIC_TEXT = re.compile(r'(?:datasets? matching|no (?:results|datasets)|^\d+$|HUD.USPS|ZIP Code Crosswalk)', re.I)
EXCLUDED_TAGS = {'script', 'style'}
FILENAME = 'q006-catalog-{}.json'


class CatalogReader(HTMLParser):
    """Inspect visible search findings and public dataset links, not forms or sessions."""

    def __init__(self):
        """Keep only a small number of public result fields."""
        super().__init__()
        self.excluded = False
        self.findings = []

    def handle_starttag(self, tag, attrs):
        """Limit links to public metadata pages on the catalog host."""
        if tag in EXCLUDED_TAGS:
            self.excluded = True
        if tag == 'a':
            target = urlsplit(urljoin(CATALOG, dict(attrs).get('href') or ''))
            if (target.netloc == urlsplit(CATALOG).netloc and target.path.startswith(PUBLIC_PATHS)
                    and not target.query and not target.fragment):
                self.findings.append(target.path)

    def handle_endtag(self, tag):
        """Skip all inline JavaScript and CSS."""
        if tag in EXCLUDED_TAGS:
            self.excluded = False

    def handle_data(self, data):
        """Keep text about the catalog search or the crosswalk."""
        if not self.excluded and PUBLIC_TEXT.search(data.strip()):
            self.findings.append(data.strip())


def main():
    """Keep request facts and selected catalog findings, never the search form body."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=ADDRESSES)
    parser.add_argument('directory', type=Path)
    arguments = parser.parse_args()
    path = arguments.directory / FILENAME.format(arguments.resource)
    if path.exists():
        raise FileExistsError('Use a fresh directory to repeat this inspection.')
    address = ADDRESSES[arguments.resource]
    check_robots(ROBOTS_DIRECTORY, address)
    try:
        reply = build_opener(NoRedirect()).open(Request(address, headers=HEADERS), timeout=TIMEOUT)
    except HTTPError as error:
        reply = error
    with reply:
        length = reply.headers.get('Content-Length')
        if length is not None and int(length) > LIMIT:
            raise ValueError('Public catalog response exceeds the access-test size limit.')
        body = reply.read(LIMIT + 1)
        assert len(body) <= LIMIT and (length is None or int(length) == len(body))
        reader = CatalogReader()
        if reply.status == 200 and reply.headers.get_content_type() == 'text/html':
            reader.feed(body.decode('utf-8'))
        record = dict(address=address, method='GET', user_agent=AGENT, status=reply.status,
                      utc=datetime.now(UTC).isoformat(timespec='seconds'), bytes=len(body),
                      content_type=reply.headers.get('Content-Type'), content_length=length,
                      sha256=hashlib.sha256(body).hexdigest(), body_saved=False,
                      findings=list(dict.fromkeys(reader.findings)))
    encoded = (json.dumps(record, indent=2) + '\n').encode()
    if sensitive(encoded):
        raise ValueError('Sensitive content in catalog extract. Nothing written.')
    write_new(path, encoded)
    print(record['status'], len(record['findings']), 'distinct findings')
    if record['status'] != 200:
        raise SystemExit('Catalog request failed.')


if __name__ == '__main__':
    main()
