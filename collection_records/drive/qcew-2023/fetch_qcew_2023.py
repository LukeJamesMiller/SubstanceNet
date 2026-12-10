"""Use the repository Drive helper with every mutable path set to the private job."""
import json
import sys
from pathlib import Path

ROOT = Path('/home/substancenet/SubstanceNet')
WORKSPACE = Path(__file__).resolve().parent
IDENTIFIER = '1PvBh24KKUFxm-kT5tgtwtVDcroOOYLy0'
PUBLISHER_FILENAME = '2023_qtrly_by_area.zip'
DRIVE_FILENAME = '2023_qtrly_by_area (1).zip'
PUBLISHER = 'https://data.bls.gov/cew/data/files/2023/csv/2023_qtrly_by_area.zip'
VIEW = 'https://drive.google.com/file/d/' + IDENTIFIER + '/view?usp=drive_link'
OVERRIDE = 'a26deab4be511406346a90eb4bbb4d6be5e04c6c'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'collectors'))
import drive_attachment_headers as headers
import drive_handoff_transfer as downloads


def main():
    """Validate attachment metadata before downloading the original byte stream."""
    downloads.RECORDS = WORKSPACE / 'handoff'
    downloads.PRIVATE = WORKSPACE / 'originals'
    downloads.RECEIPTS = downloads.RECORDS / 'transfers'
    downloads.LISTING = downloads.RECORDS / 'owner-link.json'
    headers.LISTING = downloads.LISTING
    headers.OUTPUT = downloads.RECORDS / 'headers'
    header = json.loads((headers.OUTPUT / (IDENTIFIER + '.json')).read_bytes())
    assert header['drive_file_id'] == IDENTIFIER and header['http_status'] == 206
    assert header['Content-Disposition'] == f'attachment; filename="{DRIVE_FILENAME}"'
    assert header['Content-Range'].startswith('bytes 0-0/')
    expected_bytes = int(header['Content-Range'].rpartition('/')[2])
    assert expected_bytes == 436_584_340
    # The owner-linked Drive attachment has a duplicate-name suffix. Preserve it.
    downloads.SELECTED_ATTACHMENTS = {DRIVE_FILENAME: expected_bytes}
    entry = dict(file_name=DRIVE_FILENAME, publisher_file_name=PUBLISHER_FILENAME,
                 drive_file_id=IDENTIFIER, view_url=VIEW,
                 owner_override_revision=OVERRIDE)
    downloads.LISTING = downloads.RECORDS / 'owner-link-observed.json'
    with downloads.LISTING.open('x') as stream:
        json.dump([entry], stream, indent=2)
        stream.write('\n')
    downloads.transfer(DRIVE_FILENAME, PUBLISHER)


if __name__ == '__main__':
    main()
