"""Locate the release-specific record layouts for the national population and components files."""
from datetime import UTC, datetime
from html.parser import HTMLParser
import json
from urllib.parse import urljoin

from census_population import ROOT, USER_AGENT, YEARS, digest, download, policies, save_json, screen

DOCUMENTS = ROOT / 'collectors/evidence/population/components'
BASE = 'https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/'
EXISTING = ROOT / 'access_test/row_02/evidence/CO-EST2025-ALLDATA.pdf'


class Links(HTMLParser):
    """Extract directory index links."""
    def handle_starttag(self, tag, attrs):
        """Keep only county totals PDF layout links."""
        name = dict(attrs).get('href', '')
        if tag == 'a' and name.lower().startswith('co-est') and 'alldata' in name.lower() and name.lower().endswith('.pdf'):
            self.matches.append(name)


def retrieve(address, destination, rules):
    """Cache a checked documentation file and record its origin."""
    receipt = destination.with_suffix(destination.suffix+'.json')
    assert rules.can_fetch(USER_AGENT, address)
    if destination.exists():
        metadata = json.loads(receipt.read_text())
        body = destination.read_bytes()
        assert metadata['address'] == address and digest(body) == metadata['sha256']
        return body
    body = download(address)
    screen(body)
    if destination.suffix == '.pdf':
        assert body.startswith(b'%PDF-'), address
    destination.write_bytes(body)
    save_json(receipt,dict(address=address,utc=datetime.now(UTC).isoformat(),sha256=digest(body),bytes=len(body)))
    return body


def collect():
    """Use the recorded 2025 layout and resolve the earlier layouts from publisher directories."""
    _, rules = policies(False)
    DOCUMENTS.mkdir(parents=True,exist_ok=True)
    for year in YEARS:
        if year == 2025:
            continue
        base = 2010 if year <= 2020 else 2020
        index = f'{BASE}{base}-{year}/'
        body = retrieve(index,DOCUMENTS/f'index-{year}.html',rules)
        parser = Links()
        parser.matches = []
        parser.feed(body.decode('utf-8'))
        print(year,parser.matches,flush=True)
        assert len(parser.matches) == 1, index
        retrieve(urljoin(index,parser.matches[0]),DOCUMENTS/f'{year}.pdf',rules)


if __name__ == '__main__':
    collect()
