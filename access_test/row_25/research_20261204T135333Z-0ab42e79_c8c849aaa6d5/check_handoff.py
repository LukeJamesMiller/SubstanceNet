"""Verify row 25 receipts and map RAND package leads without fetching data."""
import datetime
import hashlib
import json
import pathlib
import re
import zipfile

from probe import CREDENTIAL_PATTERN, LIMIT, TARGETS, PUBLISHER, read_receipts

DIRECTORY = pathlib.Path(__file__).resolve().parent
REPOSITORY = DIRECTORY.parents[2]
OWNER_ARCHIVE = REPOSITORY / 'SubstanceNet_Deferred_Source_Recovery.zip'
GUIDE_NAME = 'SubstanceNet_Deferred_Source_Recovery.md'
LISTING = REPOSITORY / 'collection_records/drive/visible-files.json'
DRIVE_ROBOTS = DIRECTORY.parent.parent / 'row_19' / (
    'research_20261204T135333Z-0ab42e79_a76374f8f7ee'
) / 'drive-usercontent-robots.txt'
STAGING_BASE = pathlib.Path.home() / '.substancenet-drive'
RAND_PACKAGES = {
    'RAND_EP68090-NAL.zip', 'RAND_EP68218-GSL.zip', 'RAND_EP68218-PDMP.zip',
    'RAND_EP67480-MMPD.zip',
}
ROW_HEADING = '## Row 25 '
FOLLOWING_HEADING = '## Row 34 '
GUIDE_PACKAGE = re.compile(
    r'^\| ([^|]+?) \| \[([^\]]+\.zip)\]\((https://www\.rand\.org/[^)]+)\)'
    r' \| (\d{4}–\d{4}) \|$', re.MULTILINE,
)


def check_requests():
    """Verify receipts, novelty, timing and stored HTML denial integrity."""
    receipts = read_receipts(DIRECTORY / 'requests.jsonl')
    assert len(receipts) == len(TARGETS)
    wanted_urls = {PUBLISHER + path for path in TARGETS.values()}
    assert {receipt['url'] for receipt in receipts} == wanted_urls
    for receipt_path in DIRECTORY.parent.glob('*/requests.jsonl'):
        if receipt_path.parent == DIRECTORY:
            continue
        for receipt in read_receipts(receipt_path):
            assert receipt.get('url', receipt.get('address')) not in wanted_urls
    last_finished = None
    for receipt in receipts:
        started = datetime.datetime.fromisoformat(receipt['started_utc'])
        finished = datetime.datetime.fromisoformat(receipt['finished_utc'])
        assert started.utcoffset() == datetime.timedelta(0) and finished >= started
        if last_finished:
            assert (started - last_finished).total_seconds() >= 10
        last_finished = finished
        assert receipt['status'] == 403 and receipt['content_type'] == 'text/html'
        body = (DIRECTORY / receipt['body']).read_bytes()
        assert 0 < len(body) == receipt['body_bytes'] <= LIMIT
        assert hashlib.sha256(body).hexdigest() == receipt['body_sha256']
        assert b'Request blocked.' in body and not CREDENTIAL_PATTERN.search(body)
    print(f'Checked {len(receipts)} unique new requests and denial bodies.')


def map_handoff():
    """Cross-reference exact guide filenames with Drive IDs and viewer links."""
    with zipfile.ZipFile(OWNER_ARCHIVE) as archive:
        guide = archive.read(GUIDE_NAME)
        checksums = archive.read('SHA256SUMS.txt').decode().splitlines()
    guide_hash = next(line.split()[0] for line in checksums if line.endswith('  ' + GUIDE_NAME))
    assert hashlib.sha256(guide).hexdigest() == guide_hash
    row_section = guide.decode().split(ROW_HEADING, 1)[1].split(FOLLOWING_HEADING, 1)[0]
    leads = GUIDE_PACKAGE.findall(row_section)
    assert len(leads) == len(RAND_PACKAGES)
    assert {lead[1] for lead in leads} == RAND_PACKAGES
    listed = json.loads(LISTING.read_text())
    matched_ids = set()
    entries = []
    for title, filename, publisher_url, reported_period in leads:
        matches = [item for item in listed if item['file_name'] == filename]
        assert len(matches) == 1, filename
        entry = matches[0].copy()
        drive_id = entry['drive_file_id']
        assert drive_id not in matched_ids
        matched_ids.add(drive_id)
        assert entry['view_url'] == f'https://drive.google.com/file/d/{drive_id}/view'
        assert publisher_url.endswith('/' + filename)
        destination = pathlib.Path(drive_id) / filename
        entry.update({'policy': title, 'publisher_url': publisher_url,
                      'owner_guide_observation_years_unverified': reported_period,
                      'private_path_relative_to_staging_base': str(destination),
                      'present_at_private_path_at_check': (STAGING_BASE / destination).is_file(),
                      'verification': 'Filename and ID from listing only; payload unverified.'})
        entries.append(entry)
    destination_robots = json.loads(DRIVE_ROBOTS.with_suffix('.json').read_text())
    robots_body = DRIVE_ROBOTS.read_bytes()
    assert destination_robots['status'] == 200
    assert len(robots_body) == destination_robots['bytes']
    assert hashlib.sha256(robots_body).hexdigest() == destination_robots['sha256']
    assert robots_body.decode().splitlines() == ['User-agent: *', 'Disallow: /']
    result = {'checked_utc': datetime.datetime.now(datetime.UTC).isoformat(),
              'owner_guide_sha256': guide_hash,
              'private_staging_base': '~/.substancenet-drive', 'entries': entries}
    (DIRECTORY / 'handoff-leads.json').write_text(json.dumps(result, indent=2) + '\n')
    staged = sum(entry['present_at_private_path_at_check'] for entry in entries)
    print(f'Checked {len(entries)} exact filename/ID matches and destination robots; '
          f'{staged} copies present at expected private paths.')


if __name__ == '__main__':
    check_requests()
    map_handoff()
