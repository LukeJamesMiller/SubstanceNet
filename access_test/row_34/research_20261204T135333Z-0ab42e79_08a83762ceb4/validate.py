"""Validate row 34 handoff evidence and inventory without a new request."""
from hashlib import sha256
from zipfile import ZipFile
import json
from urllib import parse, robotparser

from probe import AGENT, ARTIFACTS, DRIVE_RECORDS, MAX_BYTES, PUBLISHER_DIRECTORY, ROOT, original_name

GUIDE_ARCHIVE = ROOT / 'SubstanceNet_Deferred_Source_Recovery.zip'
GUIDE_FILE = 'SubstanceNet_Deferred_Source_Recovery.md'
NAMES = ('la.area_type.txt', 'la.area.txt', 'la.data.64.County.txt', 'la.footnote.txt',
         'la.measure.txt', 'la.period', 'la.seasonal', 'la.series.txt',
         'la.state_region_division.txt', 'la.txt')
OWNER_ADVERTISED_COUNTY_BYTES = 338_548_716
COUNTY_BULK = 'la.data.64.County'


def validate():
    """Confirm integrity, allowed routes and status distinctions in recorded evidence."""
    with ZipFile(GUIDE_ARCHIVE) as archive:
        checksums = dict(line.split()[::-1] for line in archive.read('SHA256SUMS.txt').decode().splitlines())
        guide = archive.read(GUIDE_FILE)
        assert sha256(guide).hexdigest() == checksums[GUIDE_FILE]
    assert f'{OWNER_ADVERTISED_COUNTY_BYTES:,}'.encode() in guide
    assert OWNER_ADVERTISED_COUNTY_BYTES > MAX_BYTES
    inventory = json.loads((DRIVE_RECORDS / 'visible-files.json').read_text())
    handoff = []
    for entry in inventory:
        if entry['file_name'] not in NAMES:
            continue
        item = dict(entry)
        item['publisher_filename'] = original_name(item['file_name'])
        item['publisher_url'] = PUBLISHER_DIRECTORY + item['publisher_filename']
        assert item['publisher_url'].encode() in guide
        if item['publisher_filename'] == COUNTY_BULK:
            item['owner_reported_publisher_header_bytes'] = OWNER_ADVERTISED_COUNTY_BYTES
        item['publisher_retrieval_utc'] = None
        item['publisher_retrieval_note'] = 'Owner reports publisher retrieval moments before upload. No verified upload time.'
        item['agent_download_utc'] = None
        item['bytes'] = None
        item['sha256'] = None
        item['status'] = 'Listed, not downloaded or verified'
        handoff.append(item)
    assert len(handoff) == len(NAMES)
    assert len({entry['drive_file_id'] for entry in handoff}) == len(NAMES)
    views = json.loads((ARTIFACTS / 'probe.json').read_text())
    assert len(views) == 2
    for view in views:
        assert view['status'] == 200 and 'text/html' in view['type']
        assert 0 < view['body_bytes_read'] < MAX_BYTES
        assert view['drive_preview_body_not_retained']
        assert not view['public_download_urls']
    downloads = json.loads((ARTIFACTS / 'download-probe.json').read_text())
    body = (ARTIFACTS / 'attachment-robots.txt').read_bytes()
    assert downloads['robots']['status'] == 200
    assert len(body) == downloads['robots']['body_bytes_read']
    assert sha256(body).hexdigest() == downloads['robots']['body_sha256']
    rules = robotparser.RobotFileParser()
    rules.parse(body.decode().splitlines())
    assert len(downloads['files']) == 2
    for entry in downloads['files']:
        assert 'head' not in entry and 'get' not in entry
        assert not rules.can_fetch(AGENT, entry['download_url'])
        query = parse.parse_qs(parse.urlsplit(entry['download_url']).query)
        assert query == {'id': [entry['drive_file_id']], 'export': ['download']}
    (ARTIFACTS / 'laus-drive-leads.json').write_text(json.dumps(handoff, indent=2) + '\n')
    print('Verified guide hash, ten distinct matching Drive leads, two HTML viewer results and attachment robots hash and denials. No original was downloaded.')


if __name__ == '__main__':
    validate()
