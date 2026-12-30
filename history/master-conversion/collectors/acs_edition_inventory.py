"""Read Census Summary File directory listings. Cache original listing bytes and receipts."""
import argparse
from datetime import UTC, datetime
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.robotparser import RobotFileParser

from acs_summary_file import EVIDENCE, POLICY, REPORTS, notices
from census_gazetteer import USER_AGENT, download, digest, save_json
from census_health_insurance import screen

BASE = 'https://www2.census.gov/programs-surveys/acs/summary_file/'
LISTINGS = REPORTS/'listings'
FIRST = 2015
LAST = 2024


class Links(HTMLParser):
    """Read only links to direct children of this Census index."""
    def __init__(self):
        super().__init__()
        self.children = []

    def handle_starttag(self, tag, attrs):
        address = dict(attrs).get('href','')
        parsed = urlsplit(address)
        path = unquote(parsed.path).rstrip('/')
        if tag == 'a' and not parsed.netloc and not parsed.scheme and not parsed.query and not parsed.fragment and path not in ('','.','..') and '/' not in path:
            self.children.append(address)


def listing(relative):
    """Traverse only inventoried children. Reuse the verified earlier access evidence."""
    assert relative.endswith('/') and FIRST <= int(relative.split('/')[0]) <= LAST
    parent = relative.rstrip('/').rpartition('/')[0]
    if parent:
        assert relative[len(parent)+1:] in listing(parent+'/'), relative
    address = BASE+relative
    cache = LISTINGS/relative/'index.html'
    if relative == '2015/':
        body = (EVIDENCE/'old-directory.body').read_bytes()
        assert digest(body) == json.loads((EVIDENCE/'old-directory.json').read_bytes())['sha256']
    elif cache.exists():
        body = cache.read_bytes()
        receipt = json.loads(cache.with_suffix('.json').read_bytes())
        assert receipt['url'] == address and digest(body) == receipt['sha256']
    else:
        rules = RobotFileParser()
        rules.parse((POLICY/'files-robots.txt').read_text().splitlines())
        assert rules.can_fetch(USER_AGENT,address)
        notices()
        body = download(address)
        screen(body)
        assert b'Index of ' in body
        cache.parent.mkdir(parents=True,exist_ok=True)
        cache.write_bytes(body)
        save_json(cache.with_suffix('.json'),dict(url=address,retrieved_utc=datetime.now(UTC).isoformat(),bytes=len(body),sha256=digest(body)))
    parser = Links()
    parser.feed(body.decode('latin-1'))
    assert len(parser.children) == len(set(parser.children)) and parser.children
    return parser.children


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',nargs='+')
    for directory in parser.parse_args().directory:
        print(directory, listing(directory))
