#!/usr/bin/env python3
"""Build or verify private, lossless address-table parts from saved 2019–2024 CMS CSVs."""

import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import time
import zlib

SNAPSHOT_NAME = 'first-2025-12'
EVIDENCE = Path('access_test/row_18/research_20261203T022819Z-35c5d659_70da8b8920f1')
DICTIONARY_TEXT = EVIDENCE / 'dictionary-pdf-derived.txt'
DICTIONARY_RECEIPT = EVIDENCE / 'evidence/dictionary-pdf.json'
MANIFEST = 'manifest.json'
VERIFICATION = 'verification.json'
PART_TEMPLATE = 'part-{number:03d}.jsonl.gz'
YEARS = ('2020', '2021', '2022', '2023', '2024', '2019')
WIDTH = 84
ROWS_PER_PART = 125_000
MAX_PART_BYTES = 95_000_000
COMPRESSION_LEVEL = 3
METHODOLOGY_RECEIPT = EVIDENCE / 'evidence/methodology.json'
METHODOLOGY_TEXT = EVIDENCE / 'methodology-derived.txt'
ORIGINAL_JOB = '20261209T232920Z-5be5a609-16ed25c35af6'
PARSER_BASIS = 'collectors/parse_cms_part_d_2018.py at be8caef80f9b5574e597c8c313394b575a161a58'
FLAG_FIELDS = {
    'GE65_Sprsn_Flag': ('GE65_Tot_Clms', 'GE65_Tot_30day_Fills', 'GE65_Tot_Drug_Cst', 'GE65_Tot_Day_Suply'),
    'GE65_Bene_Sprsn_Flag': ('GE65_Tot_Benes',),
    'Brnd_Sprsn_Flag': ('Brnd_Tot_Clms', 'Brnd_Tot_Drug_Cst'),
    'Gnrc_Sprsn_Flag': ('Gnrc_Tot_Clms', 'Gnrc_Tot_Drug_Cst'),
    'Othr_Sprsn_Flag': ('Othr_Tot_Clms', 'Othr_Tot_Drug_Cst'),
    'MAPD_Sprsn_Flag': ('MAPD_Tot_Clms', 'MAPD_Tot_Drug_Cst'),
    'PDP_Sprsn_Flag': ('PDP_Tot_Clms', 'PDP_Tot_Drug_Cst'),
    'LIS_Sprsn_Flag': ('LIS_Tot_Clms', 'LIS_Drug_Cst'),
    'NonLIS_Sprsn_Flag': ('NonLIS_Tot_Clms', 'NonLIS_Drug_Cst'),
    'Antpsyct_GE65_Sprsn_Flag': ('Antpsyct_GE65_Tot_Clms', 'Antpsyct_GE65_Tot_Drug_Cst'),
    'Antpsyct_GE65_Bene_Suprsn_Flag': ('Antpsyct_GE65_Tot_Benes',),
}
FLAG_SUFFIXES = ('_Sprsn_Flag', '_Suprsn_Flag')
FLAG_SYMBOLS = ('', '#', '*')
IDENTIFIER_WIDTHS = {'Prscrbr_NPI': 10, 'Prscrbr_State_FIPS': 2, 'Prscrbr_Zip5': 5}
STATE = 'Prscrbr_State_Abrvtn'
COUNTRY = 'Prscrbr_Cntry'
ZIP = 'Prscrbr_Zip5'
NPI = 'Prscrbr_NPI'
CLAIMS = ('Opioid_Tot_Clms', 'Opioid_LA_Tot_Clms')
ZERO = re.compile(r'0+(?:\.0+)?')
CREDENTIAL_PATTERN = re.compile(rb'(?:pk|sk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_.-]+|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}')
CREDENTIAL_NAMES = ('GH_TOKEN', 'GITHUB_TOKEN')
CREDENTIAL_SUFFIXES = ('_TOKEN', '_API_KEY', '_PASSWORD')
GIT_SNAPSHOT_FORMAT = 'UTF-8 JSON Lines; ordered string header array in each gzip part, then ordered string record arrays'


def require(condition, message):
    """Raise an explicit error even when the interpreter runs with optimization."""
    if not condition:
        raise ValueError(message)


def sha256(path):
    """Hash a local file without reading it all into memory."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load_json(path):
    """Read a saved JSON record without modifying it."""
    return json.loads(path.read_bytes())


def write_json(path, record):
    """Write a deterministic JSON record without overwriting an earlier result."""
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(record, stream, ensure_ascii=False, sort_keys=True, indent=2)
        stream.write('\n')


def encoded_record(record):
    """Encode an ordered array of unmodified text fields."""
    return (json.dumps(record, ensure_ascii=False) + '\n').encode('utf-8')


def load_provenance(receipt_directory, source, year, job):
    """Match the staged sidecar, collection receipt, transfer receipt and local original."""
    sidecar_path = receipt_directory / (source.name + '.sidecar.json')
    collection_path = receipt_directory / f'{year}.json'
    transfer_path = receipt_directory / f'{year}-transfer.json'
    sidecar = load_json(sidecar_path)
    collection = load_json(collection_path)
    transfer = load_json(transfer_path)
    require({key: value for key, value in collection.items() if key != 'csv_profile'} == sidecar,
            'Staged sidecar and collection receipt disagree')
    require(sidecar['file_name'] == source.name and sidecar['source_row'] == 18,
            'Wrong original or source row')
    require(sidecar['snapshot'] == SNAPSHOT_NAME and sidecar['publication_status'] == 'staged only',
            'Unexpected snapshot or status at collection')
    require(sidecar['coverage_start'] == f'{year}-01-01' and sidecar['coverage_end'] == f'{year}-12-31',
            'Wrong observation year')
    require(transfer['outcome'] == 'downloaded' and transfer['http_status'] == 200, 'Transfer did not succeed')
    require(transfer['finished_utc'] == sidecar['retrieved_utc'] and transfer['url'] == sidecar['source_address'],
            'Transfer time or address differs from staged sidecar')
    size = sidecar['file_bytes']
    require(source.stat().st_size == size == transfer['file_bytes'] == transfer['expected_bytes']
            == int(transfer['content_length']), 'Original byte counts differ')
    require(sha256(source) == sidecar['sha256'] == transfer['sha256'], 'Original SHA-256 digests differ')
    record = {'snapshot': SNAPSHOT_NAME, 'original_at_collection': sidecar, 'collection_job': job}
    for path, field in ((sidecar_path, 'original_sidecar'), (collection_path, 'collection_receipt'),
                        (transfer_path, 'transfer_receipt')):
        record[field] = {'filename': path.name, 'sha256': sha256(path)}
    return record, collection['csv_profile']


def saved_response(repository, receipt_path):
    """Validate saved access-test bytes against the publisher request receipt."""
    absolute_receipt_path = repository / receipt_path
    receipt = load_json(absolute_receipt_path)
    body = absolute_receipt_path.with_name(receipt['saved_body'])
    require(receipt['status'] == 200 and body.stat().st_size == receipt['bytes']
            and sha256(body) == receipt['sha256'], f'Saved CMS response differs from receipt: {receipt_path}')
    return body, {'saved_path': body.relative_to(repository).as_posix(),
                  'sha256': receipt['sha256'], 'bytes': receipt['bytes'],
                  'publisher_url': receipt['url'], 'retrieved_utc': receipt['retrieved_utc'],
                  'receipt_path': receipt_path.as_posix(), 'receipt_sha256': sha256(absolute_receipt_path)}


def inspect_dictionary(repository, columns, provenance, year):
    """Verify the dictionary and methodology linked by the saved annual catalog."""
    dictionary_path, dictionary = saved_response(repository, DICTIONARY_RECEIPT)
    methodology_path, methodology = saved_response(repository, METHODOLOGY_RECEIPT)
    resources_path, resources = saved_response(repository, EVIDENCE / f'evidence/resources-{year}.json')
    for path in (dictionary_path, methodology_path):
        with path.open('rb') as stream:
            require(stream.read(5) == b'%PDF-', f'Not a PDF: {path.name}')
    catalog = load_json(resources_path)
    require(catalog['meta']['success'] is True, 'CMS annual catalog reports a failure')
    asset = provenance['original_at_collection']
    metadata = asset['dated_metadata']
    require(metadata['address'] == resources['publisher_url']
            and metadata['sha256'] == resources['sha256']
            and metadata['retrieved_utc'] == resources['retrieved_utc']
            and metadata['receipt_path'] == resources['receipt_path'], 'Catalog differs from collection metadata')
    for address, size in ((asset['source_address'], asset['file_bytes']),
                          (dictionary['publisher_url'], dictionary['bytes']),
                          (methodology['publisher_url'], methodology['bytes'])):
        matches = [item for item in catalog['data'] if item['downloadURL'] == address]
        require(len(matches) == 1 and matches[0]['fileSize'] == size,
                'CMS annual catalog does not link the expected resource')
    text = (repository / DICTIONARY_TEXT).read_text(encoding='utf-8')
    missing = [column for column in columns if not re.search(rf'\b{re.escape(column)}\b', text)]
    require(not missing, f'{year} field names missing from saved CMS dictionary extract: {missing}')
    return {'status': 'saved CMS catalog, dictionary and methodology hashes checked; all field names checked',
            'checked_field_names': len(columns), 'field_names_not_found': missing,
            'catalog': resources, 'dictionary': dictionary, 'methodology': methodology,
            'saved_dictionary_text_path': DICTIONARY_TEXT.as_posix(),
            'saved_dictionary_text_sha256': sha256(repository / DICTIONARY_TEXT),
            'saved_methodology_text_path': METHODOLOGY_TEXT.as_posix(),
            'saved_methodology_text_sha256': sha256(repository / METHODOLOGY_TEXT),
            'scope_note': f'The saved {year} CMS catalog links the April 2025 RY25 dictionary and April 2026 '
                          f'RY26 current methodology. No contemporaneous {year} dictionary was verified.'}


def build_parts(source, output, expected):
    """Stream fixed record ranges to reproducible gzip files with no timestamp or name."""
    started = time.monotonic()
    parts = []
    count = 0
    with source.open(encoding='utf-8', newline='') as original_stream:
        reader = csv.reader(original_stream, strict=True)
        columns = next(reader)
        require(columns == expected['fields'] and len(set(columns)) == WIDTH, 'Unexpected source header')
        record = next(reader, None)
        while record is not None:
            first = count + 1
            part_path = output / PART_TEMPLATE.format(number=len(parts) + 1)
            with part_path.open('xb') as file_stream:
                with gzip.GzipFile(filename='', fileobj=file_stream, mode='wb', mtime=0,
                                   compresslevel=COMPRESSION_LEVEL) as gzip_stream:
                    gzip_stream.write(encoded_record(columns))
                    while record is not None and count - first + 1 < ROWS_PER_PART:
                        require(len(record) == WIDTH, f'Wrong width at record {count + 1}')
                        gzip_stream.write(encoded_record(record))
                        count += 1
                        record = next(reader, None)
            size = part_path.stat().st_size
            require(0 < size <= MAX_PART_BYTES, f'Part {part_path.name} exceeds its Git size ceiling')
            parts.append({'path': part_path.name, 'first_data_record': first, 'last_data_record': count,
                          'records': count - first + 1, 'bytes': size, 'sha256': sha256(part_path)})
            print(f'Built {part_path.name}: through record {count:,}; {time.monotonic() - started:.1f} seconds', flush=True)
    require(count == expected['records'], 'Source record count differs from collection record')
    return parts


class Profile:
    """Count textual geography and suppression patterns without changing source cells."""

    def __init__(self, columns):
        """Resolve field offsets and initialize streaming counters."""
        self.columns = columns
        self.positions = {column: position for position, column in enumerate(columns)}
        require({column for column in columns if column.endswith(FLAG_SUFFIXES)} == set(FLAG_FIELDS),
                'Unexpected suppression flag fields')
        self.identifiers = {}
        for column, width in IDENTIFIER_WIDTHS.items():
            self.identifiers[column] = (set(), Counter(), re.compile(rf'[0-9]{{{width}}}'))
        self.flags = {}
        for flag, dependents in FLAG_FIELDS.items():
            positions = tuple(self.positions[dependent] for dependent in dependents)
            self.flags[flag] = (self.positions[flag], positions, Counter())
        self.blanks = [0] * WIDTH
        self.claims = {column: Counter() for column in CLAIMS}
        self.states = Counter()
        self.countries = Counter()
        self.zip_lengths = Counter()

    def add(self, record, number):
        """Check NPI keys, count other identifier shapes, and tally flag/blank combinations."""
        for column, (distinct, counts, pattern) in self.identifiers.items():
            value = record[self.positions[column]]
            if column == NPI:
                require(pattern.fullmatch(value) and value not in distinct, f'Invalid or duplicate NPI at record {number}')
            if value:
                distinct.add(value)
                if not pattern.fullmatch(value):
                    counts['nonblank_wrong_shape'] += 1
                if value.startswith('0'):
                    counts['leading_zero'] += 1
            else:
                counts['blank'] += 1
        for flag, (position, dependents, patterns) in self.flags.items():
            text = record[position]
            require(text in FLAG_SYMBOLS, f'Unexpected flag in {flag} at record {number}')
            mask = 0
            for offset, dependent in enumerate(dependents):
                if not record[dependent]:
                    mask |= 1 << offset
            patterns[(text, mask)] += 1
        for position, value in enumerate(record):
            if not value:
                self.blanks[position] += 1
        for column, counts in self.claims.items():
            value = record[self.positions[column]]
            if not value or ZERO.fullmatch(value):
                counts[value] += 1
        self.states[record[self.positions[STATE]]] += 1
        self.countries[record[self.positions[COUNTRY]]] += 1
        self.zip_lengths[str(len(record[self.positions[ZIP]]))] += 1

    def report(self):
        """Expose aggregate counts, retaining blank or nonstandard source geography as stored."""
        identifiers = {}
        for column, (distinct, counts, _) in self.identifiers.items():
            identifiers[column] = {'distinct_nonblank': len(distinct), 'blank': counts['blank'],
                                   'leading_zero': counts['leading_zero'], 'nonblank_wrong_shape': counts['nonblank_wrong_shape'],
                                   'expected_ascii_digit_width': IDENTIFIER_WIDTHS[column]}
        flags = {}
        for flag, (_, _, patterns) in self.flags.items():
            dependents = FLAG_FIELDS[flag]
            records = []
            marker_counts = Counter()
            for (text, mask), count in sorted(patterns.items()):
                marker_counts[text] += count
                blanks = [field for offset, field in enumerate(dependents) if mask & (1 << offset)]
                records.append({'flag_text': text, 'blank_dependent_fields': blanks, 'records': count})
            flags[flag] = {'dependent_fields': list(dependents), 'flag_text_counts': dict(marker_counts), 'patterns': records}
        return {'identifier_shapes': identifiers, 'suppression_flag_patterns': flags, 'blanks_by_field': dict(zip(self.columns, self.blanks)),
                'records_by_state_label': dict(self.states), 'records_by_country_label': dict(self.countries),
                'zip_field_lengths': dict(self.zip_lengths), 'opioid_claim_blank_and_zero_by_field': self.claims}


def input_secrets():
    """Collect only environment values needed to reject accidental credential copies."""
    secrets = set()
    for name, value in os.environ.items():
        if len(value) >= 8 and (name in CREDENTIAL_NAMES or name.endswith(CREDENTIAL_SUFFIXES)):
            secrets.add(value.encode('utf-8'))
    return secrets


def screen(payload, secrets):
    """Reject any detected credential indicator without including matched bytes in the error."""
    require(not CREDENTIAL_PATTERN.search(payload), 'Credential pattern detected in output')
    require(not any(secret in payload for secret in secrets), 'Environment credential detected in output')


def add_csv_hash(record, writer, character_stream, checksum, output_stream):
    """Serialize one publisher CSV row and optionally write its reconstructed bytes."""
    writer.writerow(record)
    payload = character_stream.getvalue().encode('utf-8')
    checksum.update(payload)
    if output_stream is not None:
        output_stream.write(payload)
    character_stream.seek(0)
    character_stream.truncate(0)


def compare_collection(report, expected):
    """Match geography, suppression, and opioid zero/blank counts to the saved profile."""
    fields = ('records_by_state_label', 'records_by_country_label', 'zip_field_lengths', 'identifier_shapes',
              'blanks_by_field', 'suppression_flag_patterns', 'opioid_claim_blank_and_zero_by_field')
    for field in fields:
        require(report[field] == expected[field], f'Saved collection profile mismatch: {field}')
    require(report['opioid_claim_blank_and_zero_by_field'][CLAIMS[0]] == expected['opioid_claim_blank_and_zero'],
            'Saved opioid claims blank and zero counts differ')
    require(set(expected['suppression_flag_values']) == set(FLAG_FIELDS), 'Incomplete saved suppression flags')
    for flag, counts in expected['suppression_flag_values'].items():
        require(report['suppression_flag_patterns'][flag]['flag_text_counts'] == counts, f'Saved flag counts differ: {flag}')


def verify_parts(source, output, manifest, expected, output_stream):
    """Read every persisted record back and check field equality and complete byte reconstruction."""
    started = time.monotonic()
    checksum = hashlib.sha256()
    character_stream = io.StringIO(newline='')
    writer = csv.writer(character_stream, lineterminator='\n')
    secrets = input_secrets()
    count = 0
    parts = manifest['parts']
    require(sorted(path.name for path in output.glob('part-*.jsonl.gz')) == [part['path'] for part in parts],
            'Missing or unlisted gzip parts')
    require(len(parts) == (expected['records'] + ROWS_PER_PART - 1) // ROWS_PER_PART, 'Wrong part count')
    with source.open(encoding='utf-8', newline='') as original_stream:
        originals = csv.reader(original_stream, strict=True)
        columns = next(originals)
        require(columns == manifest['fields'] == expected['fields'], 'Manifest header differs from original')
        profile = Profile(columns)
        add_csv_hash(columns, writer, character_stream, checksum, output_stream)
        for number, part in enumerate(parts, start=1):
            require(part['path'] == PART_TEMPLATE.format(number=number), 'Wrong part filename or order')
            part_path = output / part['path']
            require(part_path.stat().st_size == part['bytes'] <= MAX_PART_BYTES, 'Wrong part size')
            require(sha256(part_path) == part['sha256'], 'Compressed part checksum mismatch')
            require(part['first_data_record'] == count + 1, 'Part start is not contiguous')
            with gzip.open(part_path, 'rb') as stream:
                raw_header = next(stream)
                screen(raw_header, secrets)
                require(json.loads(raw_header) == columns, 'Part header differs from original')
                for raw_line in stream:
                    count += 1
                    screen(raw_line, secrets)
                    record = json.loads(raw_line)
                    require(len(record) == WIDTH and record == next(originals, None), f'Field mismatch at record {count}')
                    profile.add(record, count)
                    add_csv_hash(record, writer, character_stream, checksum, output_stream)
            require(count == part['last_data_record'], 'Part end differs from manifest')
            require(count - part['first_data_record'] + 1 == part['records'], 'Part record count differs from manifest')
            require(part['records'] == min(ROWS_PER_PART, expected['records'] - part['first_data_record'] + 1),
                    'Unexpected part size in records')
            print(f'Verified {part_path.name}: through record {count:,}; {time.monotonic() - started:.1f} seconds', flush=True)
        require(next(originals, None) is None and count == expected['records'], 'Missing original records')
    report = profile.report()
    compare_collection(report, expected)
    original_digest = manifest['source']['original_at_collection']['sha256']
    require(checksum.hexdigest() == original_digest, 'Full reconstructed CSV hash differs from original')
    return {'records': count, 'fields': WIDTH, 'cells': count * WIDTH,
            'original_sha256': original_digest, 'reconstructed_csv_sha256': checksum.hexdigest(),
            'byte_reconstruction_matches_original': checksum.hexdigest() == original_digest,
            'all_logical_fields_equal_original': True, 'original_provenance_and_hash_match': True,
            'all_gzip_part_hashes_and_ranges_match': True, 'saved_collection_profile_matches': True,
            'credential_screen_passed': True, 'profile': report}


def main():
    """Build a new bundle or reverify an existing one. All inputs are local and read-only."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('build', 'verify'))
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='New directory for build; existing bundle for verify')
    parser.add_argument('--reconstructed-csv', type=Path, help='Optional new private CSV file written from the gzip parts')
    parser.add_argument('--receipts', type=Path, required=True, help='Directory containing staged source receipts')
    parser.add_argument('--year', choices=YEARS, default=YEARS[0])
    parser.add_argument('--collection-job', help='Private transfer job ID for the staged original')
    args = parser.parse_args()
    if args.year != YEARS[0] and not args.collection_job:
        parser.error('A year other than 2020 requires its transfer job ID')
    provenance, expected = load_provenance(args.receipts, args.original, args.year, args.collection_job or ORIGINAL_JOB)
    dictionary = inspect_dictionary(args.repository, expected['fields'], provenance, args.year)
    if args.command == 'build':
        args.output.mkdir(mode=0o700)
        parts = build_parts(args.original, args.output, expected)
        manifest = {'format': GIT_SNAPSHOT_FORMAT, 'source': provenance, 'fields': expected['fields'], 'parts': parts,
                    'records': expected['records'], 'cms_dictionary_check': dictionary, 'parser_basis': PARSER_BASIS,
                    'source_credit': 'Centers for Medicare & Medicaid Services (CMS). No endorsement implied.',
                    'table_note': 'SubstanceNet-derived address table. Blank strings and literal flag markers are preserved. '
                                  'No numeric conversion, reconstruction of withheld values, or county attribution.',
                    'flag_to_dependent_fields': FLAG_FIELDS, 'maximum_compressed_part_bytes': MAX_PART_BYTES,
                    'compression': {'level': COMPRESSION_LEVEL, 'mtime': 0, 'embedded_filename': '',
                                    'python': sys.version.split()[0], 'zlib': zlib.ZLIB_RUNTIME_VERSION},
                    'program_sha256': sha256(Path(__file__))}
    else:
        manifest = load_json(args.output / MANIFEST)
        require(manifest['source'] == provenance, 'Bundle source provenance differs from saved records')
        require(manifest['cms_dictionary_check'] == dictionary, 'Bundle dictionary provenance differs from checked evidence')
    if args.reconstructed_csv is None:
        result = verify_parts(args.original, args.output, manifest, expected, None)
    else:
        with args.reconstructed_csv.open('xb') as output_stream:
            result = verify_parts(args.original, args.output, manifest, expected, output_stream)
        asset = provenance['original_at_collection']
        written_bytes = args.reconstructed_csv.stat().st_size
        written_digest = sha256(args.reconstructed_csv)
        require(written_bytes == asset['file_bytes'] and written_digest == asset['sha256'],
                'Written reconstruction differs from original')
        print(f'Private reconstructed file readback: {written_bytes:,} bytes; SHA-256 {written_digest}', flush=True)
    secrets = input_secrets()
    screen(json.dumps(manifest).encode('utf-8'), secrets)
    screen(json.dumps(result).encode('utf-8'), secrets)
    if args.command == 'build':
        write_json(args.output / VERIFICATION, result)
        write_json(args.output / MANIFEST, manifest)
    else:
        previous = load_json(args.output / VERIFICATION)
        require(result == previous, 'Bundle verification differs from saved receipt')
    print(f"Checked {result['records']:,} records, {result['fields']} fields; "
          f"full byte reconstruction: {result['byte_reconstruction_matches_original']}", flush=True)


if __name__ == '__main__':
    main()
