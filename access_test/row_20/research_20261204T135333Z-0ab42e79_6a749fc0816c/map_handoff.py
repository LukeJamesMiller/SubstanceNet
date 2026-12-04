"""Match the owner guide and Drive listing without requesting any payloads."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
import zipfile

OUTPUT = Path(__file__).resolve().parent
ROOT = OUTPUT.parents[2]
GUIDE_ZIP = ROOT / 'SubstanceNet_Deferred_Source_Recovery.zip'
GUIDE_MEMBER = 'SubstanceNet_Deferred_Source_Recovery.md'
DRIVE_LIST = ROOT / 'collection_records/drive/visible-files.json'
DRIVE_ROBOTS = ROOT / 'access_test/row_19/research_20261204T135333Z-0ab42e79_a76374f8f7ee/drive-usercontent-robots'
SERIES = 'https://www.samhsa.gov/data/data-we-collect/teds-treatment-episode-data-set/'
FILE_BASE = 'https://www.samhsa.gov/data/system/files/media-puf-file/'
PRIVATE_ROOT = Path.home() / '.substancenet-drive'
FILES = (
    ('TEDS-A-2006_2023-DS0001-bndl-data-csv_v1.zip', 'teds-a-2006-2023', 'episode microdata'),
    ('teds-a-2006_2023-ds0001-info-codebook_v1.pdf', 'teds-a-2006-2023', 'episode codebook'),
    ('TEDS-A-2024-DS0001-bndl-data-csv_v1_0.zip', 'teds-a-2024', 'episode microdata'),
    ('TEDS-A-2024-DS0001-info-codebook_v1_0.pdf', 'teds-a-2024', 'episode codebook'),
)
AGGREGATE_LANDING = SERIES + 'annual-report/2024'
MAX_BYTES = 10_000_000


def digest(body):
    """Return the SHA-256 digest of original bytes."""
    return hashlib.sha256(body).hexdigest()


def map_handoff():
    """Verify lead identities and summarize which private copies are present."""
    with zipfile.ZipFile(GUIDE_ZIP) as archive:
        guide = archive.read(GUIDE_MEMBER)
        guide_hashes = archive.read('SHA256SUMS.txt').decode().splitlines()
    assert f'{digest(guide)}  {GUIDE_MEMBER}' in guide_hashes
    row_guide = guide.decode().split('## Row 20 ', 1)[1].split('\n## Row ', 1)[0]
    assert AGGREGATE_LANDING in row_guide
    listing = json.loads(DRIVE_LIST.read_bytes())
    indexed = {entry['file_name']: entry for entry in listing}
    assert len(indexed) == len(listing) == 50
    matched = []
    for filename, release, product_kind in FILES:
        publisher_page = SERIES + 'datafiles/' + release
        publisher_url = FILE_BASE + filename
        assert publisher_page in row_guide and publisher_url in row_guide
        listing_entry = indexed.get(filename)
        drive_id = listing_entry['drive_file_id'] if listing_entry else None
        viewer = listing_entry['view_url'] if listing_entry else None
        private_directory = drive_id or 'row_20-publisher'
        if viewer:
            assert viewer == f'https://drive.google.com/file/d/{drive_id}/view'
            assert urlsplit(viewer).hostname == 'drive.google.com'
        private_path = PRIVATE_ROOT / private_directory / filename
        matched.append({
            'filename': filename, 'product_kind': product_kind,
            'publisher_landing': publisher_page, 'publisher_url': publisher_url,
            'drive_id': drive_id, 'drive_view_url': viewer,
            'private_destination': '~/' + str(private_path.relative_to(Path.home())),
            'private_copy_present': private_path.is_file(),
        })
    assert sum(entry['drive_id'] is not None for entry in matched) == 3
    return {
        'guide_archive': str(GUIDE_ZIP.relative_to(ROOT)), 'guide_member': GUIDE_MEMBER,
        'guide_member_sha256': digest(guide), 'drive_listing': str(DRIVE_LIST.relative_to(ROOT)),
        'drive_listing_sha256': digest(DRIVE_LIST.read_bytes()),
        'drive_visible_count': len(listing), 'files': matched,
        'aggregate_landing': AGGREGATE_LANDING, 'aggregate_drive_id': None,
        'aggregate_attachment_urls': None,
        'aggregate_private_directory': '~/.substancenet-drive/row_20-publisher/',
    }


def verify_responses():
    """Check stored documentation responses and the reused Drive robots evidence."""
    robots = DRIVE_ROBOTS.with_suffix('.txt').read_bytes()
    receipt = json.loads(DRIVE_ROBOTS.with_suffix('.json').read_bytes())
    assert receipt['status'] == 200 and receipt['url'] == 'https://drive.usercontent.google.com/robots.txt'
    assert receipt['sha256'] == digest(robots) and receipt['bytes'] == len(robots)
    assert robots.decode().splitlines() == ['User-agent: *', 'Disallow: /']
    requests = (OUTPUT / 'requests.jsonl').read_text().splitlines()
    assert len(requests) == 3
    for line in requests:
        entry = json.loads(line)
        assert urlsplit(entry['url']).hostname == 'www.samhsa.gov'
        assert entry['status'] == 403 and entry['content_type'] == 'text/html'
        assert entry['request_started_utc'] < entry['response_finished_utc']
        original = (OUTPUT / entry['path']).read_bytes()
        assert len(original) == entry['bytes'] == 118 < MAX_BYTES
        assert digest(original) == entry['sha256']


if __name__ == '__main__':
    mapping = map_handoff()
    verify_responses()
    (OUTPUT / 'handoff-inventory.json').write_text(json.dumps(mapping, indent=2) + '\n')
    print('Guide SHA-256, 50-name listing, three exact Drive matches, private copy presence, three denial receipts and reused robots receipt verified.')
