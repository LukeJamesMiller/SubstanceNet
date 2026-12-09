"""Build or verify lossless, partitioned CMS Provider of Services address tables offline."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
from itertools import zip_longest
import json
import mmap
import os
from pathlib import Path
import re
import time

FAMILIES = {
    'qies': 'Hospital_and_other.DATA.Q4_2025.csv',
    'iqies': 'POS_File_iQIES_Q4_2025.csv',
    'clia': 'POS_CLIA_Q4_2025.csv',
}
RELEASE = ('2025-10-01', '2025-12-31')
SNAPSHOT = 'first-2025-12'
SNAPSHOT_PATH = Path('snapshots') / SNAPSHOT / 'row_29'
SIDECAR_SUFFIX = '.sidecar.json'
BYTE_LIMIT = 32 * 1024 * 1024
GIT_LIMIT = 50_000_000
COMPRESS_LEVEL = 6
PROGRESS_ROWS = 100_000
SOURCE_ENCODING = 'utf-8-sig'
ADDRESS_FIELDS = ('ST_ADR', 'ADDTNL_ST_ADR', 'CITY_NAME', 'STATE_CD', 'ZIP_CD')
CODE_WIDTHS = {'FIPS_STATE_CD': 2, 'FIPS_CNTY_CD': 3, 'SSA_STATE_CD': 2, 'SSA_CNTY_CD': 3, 'ZIP_CD': 5}
REQUIRED = {'PRVDR_NUM', 'ST_ADR', 'CITY_NAME', 'STATE_CD', 'ZIP_CD', 'FIPS_STATE_CD', 'FIPS_CNTY_CD'}
EXACT_MARKERS = ('', 'Not Applicable', 'Not Available')
SUPPRESSION_CANDIDATE = re.compile(rb'(?im)(?:^|,)(?:"?(?:suppressed(?: by source)?|withheld|redacted)"?)(?=,|\r?$)')
TOKEN_PATTERN = re.compile(rb'(?:pk|sk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_.-]+')
SECRET_SUFFIXES = ('_TOKEN', '_KEY', '_PASSWORD', '_SECRET')
CREDIT = 'Source: Centers for Medicare & Medicaid Services (CMS). Derived by SubstanceNet. CMS does not endorse these outputs.'


def read_json(path):
    """Read saved UTF-8 JSON metadata, without changing it."""
    return json.loads(path.read_bytes())


def save_json(path, record):
    """Write stable UTF-8 JSON metadata to a private output path."""
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def digest(path):
    """Hash existing bytes without materializing a whole original in memory."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def screen(payload):
    """Reject credential indicators without logging matching values."""
    assert TOKEN_PATTERN.search(payload) is None, 'Mapbox-like credential indicator'
    for name, value in os.environ.items():
        if name.endswith(SECRET_SUFFIXES) and len(value) >= 8:
            assert payload.find(value.encode()) == -1, 'Environment credential indicator'


def original_metadata(repository, staging, family):
    """Verify staging originals against their published inventory and sidecars."""
    source_name = FAMILIES[family]
    manifest_path = repository / SNAPSHOT_PATH / 'manifest.json'
    manifest = read_json(manifest_path)
    assert manifest['snapshot'] == SNAPSHOT and set(manifest['external_originals']) == set(FAMILIES.values())
    sidecar_path = manifest_path.with_name(source_name + SIDECAR_SUFFIX)
    sidecar_hash = digest(sidecar_path)
    assert manifest['files'][sidecar_path.name] == sidecar_hash, sidecar_path.name
    sidecar = read_json(sidecar_path)
    assert all(sidecar.values()), sidecar_path.name
    assert sidecar['file_name'] == source_name and sidecar['source_row'] == 29
    assert (sidecar['coverage_start'], sidecar['coverage_end']) == RELEASE
    published = manifest['external_originals'][source_name]
    for field in ('sha256', 'file_bytes', 'source_address'):
        assert published[field] == sidecar[field], field
    original_path = staging / sidecar['staging_path']
    assert original_path.name == source_name and original_path.stat().st_size == published['file_bytes']
    assert digest(original_path) == published['sha256'], source_name
    provenance = {
        **published, 'file_name': source_name, 'retrieved_utc': sidecar['retrieved_utc'],
        'release': sidecar['release'], 'period_start': RELEASE[0], 'period_end': RELEASE[1],
        'sidecar_path': str(sidecar_path.relative_to(repository)), 'sidecar_sha256': sidecar_hash,
        'manifest_path': str(manifest_path.relative_to(repository)), 'manifest_sha256': digest(manifest_path),
        'native_geography': sidecar['native_geography'], 'native_time_step': sidecar['native_time_step'],
    }
    return original_path, sidecar['csv_profile'], provenance


def render_row(writer, text_buffer, row):
    """Serialize one text row, quoting delimiters and line endings correctly."""
    text_buffer.seek(0)
    text_buffer.truncate()
    writer.writerow(row)
    return text_buffer.getvalue().encode('utf-8')


def write_part(directory, parts, packed, row_count, cumulative):
    """Write one complete row-bounded, independently readable CSV gzip part."""
    assert row_count and len(packed) <= BYTE_LIMIT
    name = f'part-{len(parts) + 1:03d}.csv.gz'
    path = directory / name
    screen(packed)
    with path.open('xb') as stream:
        with gzip.GzipFile(fileobj=stream, filename='', mode='wb', mtime=0, compresslevel=COMPRESS_LEVEL) as compressed:
            compressed.write(packed)
    compressed_size = path.stat().st_size
    assert compressed_size < GIT_LIMIT, name
    parts.append({'file': name, 'rows': row_count, 'first_source_record': cumulative - row_count + 1,
                  'last_source_record': cumulative, 'bytes': compressed_size, 'sha256': digest(path),
                  'csv_bytes': len(packed), 'csv_sha256': hashlib.sha256(packed).hexdigest()})


def profile_row(row, positions, profile, identifiers, state_labels):
    """Count exact literals and describe native address data without repairing anything."""
    for marker in EXACT_MARKERS:
        profile['exact_cell_counts'][marker] += row.count(marker)
    provider = row[positions['PRVDR_NUM']]
    identifiers[provider] += 1
    state_labels[row[positions['STATE_CD']]] += 1
    profile['leading_zero_provider_ids'] += provider.startswith('0')
    for field in ADDRESS_FIELDS:
        if field in positions:
            value = row[positions[field]]
            profile['blank_address_fields'][field] += value == ''
            profile['whitespace_only_address_fields'][field] += bool(value) and not value.strip()
    for field, width in CODE_WIDTHS.items():
        if field in positions:
            value = row[positions[field]]
            profile['blank_code_fields'][field] += value == ''
            profile['nonblank_codes_outside_expected_digit_shape'][field] += bool(value) and not (
                len(value) == width and value.isascii() and value.isdecimal())
            profile['leading_zero_code_fields'][field] += value.startswith('0')
    state_code = row[positions['FIPS_STATE_CD']]
    county_code = row[positions['FIPS_CNTY_CD']]
    profile['both_published_fips_components_blank'] += not (state_code or county_code)
    profile['exactly_one_published_fips_component_blank'] += bool(state_code) != bool(county_code)
    profile['all_primary_address_fields_blank'] += not any(
        row[positions[field]] for field in ('ST_ADR', 'CITY_NAME', 'STATE_CD', 'ZIP_CD'))


def build_family(original, expected, provenance, directory, family):
    """Build one family without unions, deduplication, geocoding or recoding."""
    start_time = time.monotonic()
    directory.mkdir()
    parts = []
    identifiers = Counter()
    state_labels = Counter()
    profile = {'exact_cell_counts': Counter(), 'blank_address_fields': Counter(),
               'whitespace_only_address_fields': Counter(), 'blank_code_fields': Counter(),
               'nonblank_codes_outside_expected_digit_shape': Counter(), 'leading_zero_code_fields': Counter(),
               'leading_zero_provider_ids': 0, 'both_published_fips_components_blank': 0,
               'exactly_one_published_fips_component_blank': 0, 'all_primary_address_fields_blank': 0}
    with original.open('rb') as stream:
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as original_bytes:
            screen(original_bytes)
            profile['suppression_candidate_text_matches'] = sum(1 for match in SUPPRESSION_CANDIDATE.finditer(original_bytes))
    with original.open(encoding=SOURCE_ENCODING, newline='') as stream:
        source = csv.reader(stream, strict=True)
        header = next(source)
        positions = {field.upper(): ordinal for ordinal, field in enumerate(header)}
        assert len(positions) == len(header) and REQUIRED <= positions.keys(), family
        assert header == expected['fields'], family
        buffer = io.StringIO(newline='')
        writer = csv.writer(buffer, lineterminator='\r\n')
        header_bytes = render_row(writer, buffer, header)
        canonical = hashlib.sha256(header_bytes)
        packed = bytearray(header_bytes)
        row_count = 0
        for cumulative, row in enumerate(source, 1):
            assert len(row) == len(header), f'{family}: source record {cumulative} width'
            profile_row(row, positions, profile, identifiers, state_labels)
            row_bytes = render_row(writer, buffer, row)
            if len(packed) + len(row_bytes) > BYTE_LIMIT:
                write_part(directory, parts, packed, row_count, cumulative - 1)
                packed = bytearray(header_bytes)
                row_count = 0
            packed.extend(row_bytes)
            canonical.update(row_bytes)
            row_count += 1
            if cumulative % PROGRESS_ROWS == 0:
                print(f'{family}: {cumulative} source records, {time.monotonic() - start_time:.1f}s', flush=True)
        assert row_count and cumulative == expected['records'], family
        write_part(directory, parts, packed, row_count, cumulative)
    profile['blank_provider_ids'] = identifiers.pop('', 0)
    profile['distinct_nonblank_provider_ids'] = len(identifiers)
    profile['nonblank_provider_ids_with_multiple_rows'] = sum(count > 1 for count in identifiers.values())
    profile['records_with_repeated_nonblank_provider_id'] = sum(count for count in identifiers.values() if count > 1)
    profile['records_by_state_label'] = state_labels
    assert profile['blank_provider_ids'] == expected['blank_provider_identifiers']
    assert state_labels == expected['records_by_state_label']
    save_json(directory / 'manifest.json', {
        'source': provenance, 'family': family, 'credit': CREDIT, 'fields': header, 'records': cumulative,
        'cells': cumulative * len(header), 'parts': parts, 'canonical_csv_sha256': canonical.hexdigest(),
        'serialization': 'UTF-8 CSV, CRLF record delimiters, header in every gzip part; all cells text',
        'partition_rule': 'Source order, greedy by UTF-8 CSV byte length with header, 32 MiB uncompressed cap',
        'profile': profile,
    })


def derived_records(directory, manifest):
    """Open parts in manifest order and independently verify both byte representations."""
    header = manifest['fields']
    text_buffer = io.StringIO(newline='')
    writer = csv.writer(text_buffer, lineterminator='\r\n')
    header_bytes = render_row(writer, text_buffer, header)
    canonical = hashlib.sha256(header_bytes)
    cumulative = 0
    for part in manifest['parts']:
        path = directory / part['file']
        assert path.stat().st_size == part['bytes'] < GIT_LIMIT and digest(path) == part['sha256'], path.name
        packed = gzip.decompress(path.read_bytes())
        assert len(packed) == part['csv_bytes'] <= BYTE_LIMIT and packed.startswith(header_bytes), path.name
        assert hashlib.sha256(packed).hexdigest() == part['csv_sha256'], path.name
        canonical.update(memoryview(packed)[len(header_bytes):])
        assert part['first_source_record'] == cumulative + 1, path.name
        with io.TextIOWrapper(io.BytesIO(packed), encoding='utf-8', newline='') as stream:
            reader = csv.reader(stream, strict=True)
            assert next(reader) == header, path.name
            first_record = cumulative + 1
            for row in reader:
                cumulative += 1
                yield row
        assert (cumulative, cumulative - first_record + 1) == (part['last_source_record'], part['rows']), path.name
    assert cumulative == manifest['records'] and canonical.hexdigest() == manifest['canonical_csv_sha256']


def verify_family(original, expected, provenance, directory):
    """Reconstruct each parsed source table and compare every header/cell/record in order."""
    manifest = read_json(directory / 'manifest.json')
    assert manifest['source'] == provenance
    assert manifest['fields'] == expected['fields'] and manifest['records'] == expected['records']
    assert {path.name for path in directory.glob('*.csv.gz')} == {part['file'] for part in manifest['parts']}
    with original.open(encoding=SOURCE_ENCODING, newline='') as stream:
        source = csv.reader(stream, strict=True)
        assert next(source) == manifest['fields']
        records = derived_records(directory, manifest)
        for row_number, (source_row, reconstructed_row) in enumerate(zip_longest(source, records), 1):
            assert source_row == reconstructed_row, f'{directory.name}: reconstruction mismatch at {row_number}'
        assert row_number == manifest['records']
    return {'records': row_number, 'fields': len(manifest['fields']), 'cells': manifest['cells'],
            'parts': len(manifest['parts']), 'part_bytes': sum(part['bytes'] for part in manifest['parts']),
            'max_part_bytes': max(part['bytes'] for part in manifest['parts']),
            'source_sha256': provenance['sha256'], 'canonical_csv_sha256': manifest['canonical_csv_sha256']}


def main():
    """Execute strictly local reads and restrict all destinations to the current workspace."""
    assert __debug__, 'Run without Python optimization so checks cannot be disabled.'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('build', 'verify'))
    parser.add_argument('repository', type=Path)
    parser.add_argument('release_staging', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--family', choices=FAMILIES)
    args = parser.parse_args()
    assert args.output.resolve().is_relative_to(Path.cwd()) and args.output.resolve() != Path.cwd()
    for input_root in (args.repository, args.release_staging):
        assert not args.output.resolve().is_relative_to(input_root.resolve())
    if args.mode == 'build':
        args.output.mkdir(exist_ok=True)
    for family in ([args.family] if args.family else FAMILIES):
        original, expected, provenance = original_metadata(args.repository, args.release_staging, family)
        directory = args.output / family
        assert directory.resolve().parent == args.output.resolve(), 'Family path escapes private output root'
        if args.mode == 'build':
            build_family(original, expected, provenance, directory, family)
        summary = verify_family(original, expected, provenance, directory)
        if args.mode == 'build':
            save_json(directory / 'verification.json', summary)
        print(f'{family} reconstructed all values: {summary}', flush=True)


if __name__ == '__main__':
    main()
