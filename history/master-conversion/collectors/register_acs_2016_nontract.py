"""Prepare a staged-only row 47 record from the corrected offline profile.

Use existing release parts if supplied, otherwise split privately. No networking.
"""
import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import shutil
import time

WORKSPACE = Path.cwd().resolve()
ARCHIVE = 'All_Geographies_Not_Tracts_Block_Groups.tar.gz'
SIZE = 6_769_619_378
SHA256 = 'd2eb4f8c453823952ff52f8fc9a4fa8c11531ae7ce7684d71d4cc7bad30aec03'
VALIDATOR = 'profile_acs_2016_sequence_private.py'
ROOT = 'data/tab4/sumfile/prod/2012thru2016/group1'
AUXILIARY = ROOT + '/chip9.acs'
AUXILIARY_REFERENCE = ROOT + '/m20165wy0001000.txt'
AUXILIARY_SIZE = 46_543
AUXILIARY_SHA256 = 'e380c5e4a65812e95b1000ac6bbff8b64184bf53b474ab0ca89c969c585b736f'
JURISDICTIONS = (
    'ak al ar az ca co ct dc de fl ga hi ia id il in ks ky la ma md me mi mn '
    'mo ms mt nc nd ne nh nj nm nv ny oh ok or pa pr ri sc sd tn tx us ut va '
    'vt wa wi wv wy'
).split()
SEQUENCE_COUNT = 122
PART_BYTES = 1_900_000_000
BLOCK_BYTES = 4 * 1024 * 1024
DISK_RESERVE = 5_000_000_000
PROGRESS_SECONDS = 15
RELEASE_ROOT = ('https://github.com/LukeJamesMiller/SubstanceNet/releases/download/'
                'first-2025-12-acs-summary-2016/')
RECORD_DIR = Path('collection_records/acs-summary-file/first-2025-12/2016')
NEW_PARTS = Path('staging/first-2025-12/acs-summary-file/2016')
RECEIPT_SUFFIX = '.sidecar.json'
GZIP_MAGIC = b'\x1f\x8b\x08'


def read_json(path):
    """Load a saved receipt or profile without modifying it."""
    return json.loads(path.read_bytes())


def verify_profile(original, validated, validator):
    """Bind the corrected structural evidence to the native transfer and exact checker."""
    assert original.name == ARCHIVE and original.stat().st_size == SIZE
    with original.open('rb') as stream:
        assert stream.read(len(GZIP_MAGIC)) == GZIP_MAGIC
    transfer = read_json(original.with_name(ARCHIVE + RECEIPT_SUFFIX))
    assert transfer['file_name'] == ARCHIVE and transfer['file_bytes'] == SIZE
    assert transfer['sha256'] == SHA256 and transfer['publication_status'] == 'staged only'
    assert (transfer['source_row'], transfer['coverage_start'], transfer['coverage_end']) == (
        47, '2012-01-01', '2016-12-31')
    assert all(validated[key] == value for key, value in transfer.items())
    assert validated['validation_script_sha256'] == hashlib.sha256(validator.read_bytes()).hexdigest()
    profile = validated['profile']
    assert profile['whole_gzip_footer_checked'] and profile['directories'] == [ROOT]
    expected = set()
    for jurisdiction in JURISDICTIONS:
        for sequence in range(1, SEQUENCE_COUNT + 1):
            for kind in ('e', 'm'):
                expected.add(f'{ROOT}/{kind}20165{jurisdiction}{sequence:04d}000.txt')
    assert set(profile['member_bytes']) == expected
    assert all(size > 0 for size in profile['member_bytes'].values())
    assert profile['files_by_jurisdiction'] == dict.fromkeys(JURISDICTIONS, 2 * SEQUENCE_COUNT)
    assert profile['members_screened'] == len(expected) + 1
    assert profile['auxiliary_member_bytes'] == {AUXILIARY: AUXILIARY_SIZE}
    assert profile['auxiliary_member_sha256'] == {AUXILIARY: AUXILIARY_SHA256}
    assert profile['auxiliary_comparison'] == dict(
        canonical_member=AUXILIARY_REFERENCE, canonical_sha256=AUXILIARY_SHA256,
        canonical_bytes=AUXILIARY_SIZE, identical=True)
    sample = profile['native_county_sample']
    assert sample['sequence'] == '0107' and sample['county_count'] == 67
    assert sample['estimate_moe_logical_record_keys_equal']
    for kind in ('estimates', 'margins_of_error'):
        table = sample[kind]
        assert table['native_records'] == 4229 and table['measure_columns'] == 174
        assert table['county_ids'] == [f'01{county:03d}' for county in range(1, 134, 2)]
        cells = Counter(table['sample_county_non_numeric_literals'])
        assert set(cells) == {'', '.'} and cells[''] == 510
        assert table['sample_county_numeric_cells'] + cells.total() == 67 * 174
    print('Matched corrected roster, auxiliary digest, and Alabama sample evidence to transfer', flush=True)


def part_layout():
    """Yield contiguous part names and sizes below the GitHub Release asset limit."""
    for number, offset in enumerate(range(0, SIZE, PART_BYTES), 1):
        yield f'{ARCHIVE}.part{number:03d}', min(PART_BYTES, SIZE - offset)


def split(original, directory):
    """Split raw compressed bytes only into a fresh private directory."""
    directory.mkdir(parents=True, exist_ok=False)
    assert shutil.disk_usage(directory).free >= DISK_RESERVE + SIZE
    with original.open('rb') as archive:
        for name, remaining in part_layout():
            with (directory / name).open('xb') as part:
                while remaining:
                    chunk = archive.read(min(BLOCK_BYTES, remaining))
                    assert chunk, 'Unexpected end of original while splitting'
                    part.write(chunk)
                    remaining -= len(chunk)
            print('Prepared', name, flush=True)
        assert not archive.read(1), 'Trailing original bytes'


def verify_parts(original, directory):
    """Read each split once, checking bytes against the original and computing all hashes."""
    manifest = []
    whole = hashlib.sha256()
    total = 0
    started = time.monotonic()
    last_progress = started
    with original.open('rb') as archive:
        for name, size in part_layout():
            part_path = directory / name
            assert part_path.stat().st_size == size, name
            checksum = hashlib.sha256()
            count = 0
            with part_path.open('rb') as part:
                while chunk := part.read(BLOCK_BYTES):
                    assert archive.read(len(chunk)) == chunk, (name, count)
                    checksum.update(chunk)
                    whole.update(chunk)
                    count += len(chunk)
                    total += len(chunk)
                    now = time.monotonic()
                    if now - last_progress >= PROGRESS_SECONDS:
                        print(f'Compared {total:,} bytes in {now - started:.1f}s', flush=True)
                        last_progress = now
            assert count == size, name
            manifest.append(dict(file_name=name, file_bytes=count, sha256=checksum.hexdigest(),
                                 planned_asset_url=RELEASE_ROOT + name))
            print('Verified', name, count, 'bytes', flush=True)
        assert not archive.read(1), 'Trailing original bytes'
    assert total == SIZE and whole.hexdigest() == SHA256
    return manifest


def main():
    """Use workspaces as read-only inputs and write only this job's staged record."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('profile', type=Path)
    parser.add_argument('--existing-parts', type=Path)
    parser.add_argument('--existing-record', type=Path)
    arguments = parser.parse_args()
    assert WORKSPACE == Path(__file__).resolve().parent.parent, 'Run from the private job root'
    output = WORKSPACE / RECORD_DIR / (ARCHIVE + '.json')
    assert output.resolve() == output and not output.exists()
    original = arguments.original.resolve(strict=True)
    validated = read_json(arguments.profile)
    validator = Path(__file__).resolve().with_name(VALIDATOR)
    verify_profile(original, validated, validator)
    if arguments.existing_parts:
        directory = arguments.existing_parts.resolve(strict=True)
    else:
        directory = WORKSPACE / NEW_PARTS
        assert directory.resolve() == directory
        split(original, directory)
    ordered_parts = verify_parts(original, directory)
    if arguments.existing_record:
        previous = read_json(arguments.existing_record)
        assert previous['ordered_parts'] == ordered_parts and previous['sha256'] == SHA256
    # Keep the original transfer and structural validation provenance unchanged.
    record = dict(validated, ordered_parts=ordered_parts, split_verification=dict(
        verified_utc=datetime.now(UTC).isoformat(), verification='Byte-for-byte comparison against the staged original; verified per-part and concatenated SHA-256',
        reused_existing_parts=bool(arguments.existing_parts)))
    output.parent.mkdir(parents=True, exist_ok=True)
    pending = output.with_suffix('.json.tmp')
    with pending.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
        stream.write('\n')
    pending.replace(output)
    print('Wrote staged-only record', output.relative_to(WORKSPACE), flush=True)


if __name__ == '__main__':
    main()
