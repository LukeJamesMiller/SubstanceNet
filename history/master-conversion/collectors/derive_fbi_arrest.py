"""Parse and reconstruct a bounded partition of the registered 2024 FBI ASR ZIP."""
import argparse
import calendar
from collections import Counter
from contextlib import contextmanager
import csv
import gzip
import hashlib
import io
import itertools
import json
from pathlib import Path
import re
from time import monotonic
import zipfile

from fbi_arrest_layout import (
    ARREST_CODES, DATA_ARCHIVE, EMPTY_SLOT, FIRST_SLOT, LAYOUT_ARCHIVE, MEMBERS,
    MONTHLY, SCHEMAS, SLOT_COUNT, SLOT_WIDTH, ZERO_TAIL_DEFINITION,
    ZERO_TAIL_VARIABLE, Field, dictionary, slot_fields,
)

YEAR = 2024
RELEASE = str(YEAR)
MANIFEST = 'manifest.json'
SIDECAR_SUFFIX = '.sidecar.json'
BUFFER_SIZE = 1024 * 1024
PROGRESS_SECONDS = 30
ORI_PATTERN = re.compile(r'[A-Z0-9]{7}')
OFFENSE_PATTERN = re.compile(r'[0-9]{3}|[0-9]{2} ')
COUNTY_PATTERN = re.compile(r'[0-9]{3}|00 ')
OUTPUT_DICTIONARY = 'variable-dictionary.json'
OUTPUT_RECEIPT = 'checks.json'
OUTPUT_TABLE = 'arrest-native.csv.gz'
SOURCE_ATTRIBUTION = 'Federal Bureau of Investigation, Uniform Crime Reporting Program, Crime Data Explorer. No FBI endorsement is implied.'
COLUMNS = (
    'geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'period_basis',
    'variable', 'value_as_published', 'value', 'value_flag', 'source_release',
    'source_member', 'native_product', 'source_line', 'record_type', 'agency_header_line',
    'monthly_header_line', 'ucr_state_code', 'report_year_code', 'report_month_code',
    'offense_code', 'arrest_slot', 'arrest_code', 'byte_start', 'byte_end',
)


def require(condition, reason):
    """Validate input and saved outputs even if Python optimization is enabled."""
    if not condition:
        raise ValueError(reason)


def sha256(path):
    """Hash a file without loading the complete object into memory."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save_json(path, payload):
    """Save a deterministic JSON document."""
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def approved_inputs(source):
    """Verify both originals once per run against manifest and sidecar metadata."""
    manifest = json.loads((source / MANIFEST).read_bytes())
    evidence = {}
    for archive_name in (DATA_ARCHIVE, LAYOUT_ARCHIVE):
        archive_path = source / archive_name
        sidecar_name = archive_name + SIDECAR_SUFFIX
        sidecar_path = source / sidecar_name
        sidecar_hash = sha256(sidecar_path)
        sidecar = json.loads(sidecar_path.read_bytes())
        archive_hash = sha256(archive_path)
        require(sidecar_hash == manifest['files'][sidecar_name], f'Sidecar hash mismatch: {sidecar_name}')
        require(archive_hash == sidecar['sha256'] == manifest['files'][archive_name], f'Original hash mismatch: {archive_name}')
        require(archive_path.stat().st_size == sidecar['file_bytes'] and sidecar['file_name'] == archive_name,
                f'Incorrect size or filename: {archive_name}')
        require(sidecar['source_row'] == 46, f'Unexpected source row: {sidecar_name}')
        evidence[archive_name] = {
            'sha256': archive_hash, 'bytes': sidecar['file_bytes'], 'sidecar_sha256': sidecar_hash,
            'source_address': sidecar['source_address'], 'retrieved_utc': sidecar['retrieved_utc'],
            'registered_release': sidecar['release'],
        }
    require(evidence[DATA_ARCHIVE]['registered_release'] == RELEASE, 'Unexpected reporting release')
    with zipfile.ZipFile(source / LAYOUT_ARCHIVE) as layout:
        for _, _, layout_member in MEMBERS.values():
            require(layout_member in layout.namelist(), f'Missing layout: {layout_member}')
        require(layout.testzip() is None, 'Layout ZIP CRC check failed')
    return evidence


def identify(record, member):
    """Read record type using the correct layout's own discriminators."""
    if member == MONTHLY:
        if record[13:15] == '00':
            return 'agency_header'
        if record[17:20] == '000':
            return 'monthly_header'
    elif record[22:25] == '000':
        return 'agency_header'
    return 'offense_detail'


def select_records(archive, member, first_line, max_blocks, selection):
    """Read complete contiguous agency-header blocks and report the resume line."""
    blocks = 0
    selection.update({'start_line': first_line, 'next_start_line': None, 'block_count': 0})
    width = MEMBERS[member][1]
    with archive.open(member) as stream:
        for line_number, binary in enumerate(stream, 1):
            if line_number < first_line:
                continue
            require(len(binary) == width + 1 and binary.endswith(b'\n'), f'{member}:{line_number}: width or LF')
            record = binary[:-1].decode('ascii')
            record_type = identify(record, member)
            if line_number == first_line:
                require(record_type == 'agency_header', f'{member}:{first_line}: start is not an agency header')
            if record_type == 'agency_header':
                if max_blocks is not None and blocks == max_blocks:
                    selection['next_start_line'] = line_number
                    break
                blocks += 1
            yield line_number, binary, record, record_type
    require(blocks > 0, f'{member}: partition contains no agency blocks')
    selection['block_count'] = blocks


def month_bounds(month):
    """Return calendar bounds for a documented monthly reporting label."""
    number = int(month)
    require(1 <= number <= 12, f'Invalid reporting month {month!r}')
    last_day = calendar.monthrange(YEAR, number)[1]
    return f'{YEAR}-{month}-01', f'{YEAR}-{month}-{last_day:02}', 'publisher_reporting_month'


def monthly_slot_cells(record, profile):
    """Inspect every physical slot; preserve the exact trailing inactive suffix."""
    encoded = record[FIRST_SLOT - 1:]
    require(len(encoded) == SLOT_WIDTH * SLOT_COUNT and encoded.isascii() and encoded.isdigit(), 'Unexpected monthly slot width or non-decimal bytes')
    active_slots = SLOT_COUNT
    while active_slots and encoded[(active_slots - 1) * SLOT_WIDTH:active_slots * SLOT_WIDTH] == EMPTY_SLOT:
        active_slots -= 1
    occurrences = record[20:23]
    require(occurrences.isdigit(), 'Non-decimal occurrence count')
    difference = int(occurrences) - active_slots
    profile['declared_minus_populated'][str(difference)] += 1
    codes = set()
    for slot_number in range(1, active_slots + 1):
        code_field, counter_field = slot_fields(slot_number)
        code = record[code_field.start - 1:code_field.end]
        count = record[counter_field.start - 1:counter_field.end]
        require(code in ARREST_CODES and code not in codes and int(count) > 0,
                f'Unexpected or repeated populated slot: {slot_number}, code {code!r}, count {count!r}')
        codes.add(code)
        profile['monthly_arrest_codes'][code] += 1
        yield code_field, slot_number, code
        yield counter_field, slot_number, code
    if active_slots < SLOT_COUNT:
        suffix_start = FIRST_SLOT + active_slots * SLOT_WIDTH
        yield Field(ZERO_TAIL_VARIABLE, suffix_start, FIRST_SLOT - 1 + len(encoded),
                    'Unused arrest and counter groups', ZERO_TAIL_DEFINITION, 'bytes', 'padding'), '', ''


def derive(archive, member, first_line, max_blocks, writer):
    """Write lossless long cells with source order, context and reporting metadata."""
    variant = 'monthly' if member == MONTHLY else 'summary'
    profile = {name: Counter() for name in ('flags', 'record_types', 'monthly_header_months',
               'monthly_arrest_codes', 'declared_minus_populated', 'offense_codes')}
    selection = {}
    agency = None
    monthly_header = None
    source_digest = hashlib.sha256()
    agency_ids = set()
    states = set()
    next_update = monotonic() + PROGRESS_SECONDS
    for line_number, binary, record, record_type in select_records(archive, member, first_line, max_blocks, selection):
        source_digest.update(binary)
        ori = record[3:10]
        state = record[1:3]
        year_code = record[15:17] if member == MONTHLY else record[13:15]
        require(record[0] == '3' and ORI_PATTERN.fullmatch(ori) and state.isdigit() and year_code == RELEASE[-2:],
                f'{member}:{line_number}: unexpected record ID, geography, or year')
        profile['record_types'][record_type] += 1
        agency_ids.add(ori)
        states.add(state)
        last_line = line_number
        month = record[13:15] if member == MONTHLY else ''
        offense = '' if member == MONTHLY and record_type == 'agency_header' else record[17:20] if member == MONTHLY else record[22:25]
        require(not offense or OFFENSE_PATTERN.fullmatch(offense), f'{member}:{line_number}: malformed offense code')
        if record_type == 'agency_header':
            agency = (record[:13], line_number)
            monthly_header = None
            county = record[20:23] if member == MONTHLY else record[32:35]
            require(COUNTY_PATTERN.fullmatch(county), f'{member}:{line_number}: unexpected county text')
        else:
            require(agency is not None and agency[0] == record[:13], f'{member}:{line_number}: no matching agency header')
        if record_type == 'monthly_header':
            monthly_header = (month, line_number, record[21:22], record[23:24])
            profile['monthly_header_months'][month] += 1
        if record_type == 'offense_detail':
            profile['offense_codes'][offense] += 1
            if member == MONTHLY:
                require(monthly_header is not None and monthly_header[0] == month,
                        f'{member}:{line_number}: no matching monthly header')
        if member == MONTHLY and month != '00':
            periods = month_bounds(month)
        else:
            periods = (f'{YEAR}-01-01', f'{YEAR}-12-31', 'publisher_reporting_year_label_only')
        header_line = monthly_header[1] if member == MONTHLY and monthly_header is not None else ''
        fields = ((field, '', '') for field in SCHEMAS[variant][record_type])
        if member == MONTHLY and record_type == 'offense_detail':
            fields = itertools.chain(fields, monthly_slot_cells(record, profile))
        expected_start = 1
        for field, slot_number, arrest_code in fields:
            require(field.start == expected_start, f'{member}:{line_number}: gap in layout before {field.variable}')
            expected_start = field.end + 1
            raw = record[field.start - 1:field.end]
            value = ''
            if field.role == 'numeric':
                require(raw.isascii() and raw.isdigit(), f'{member}:{line_number}: unknown count encoding or suppression marker {raw!r}')
                value = str(int(raw))
                flag = numeric_flag(member, record_type, record, monthly_header, field)
            elif field.role == 'padding':
                flag = 'layout_padding'
            elif not raw.strip() and not field.blank_is_code:
                flag = 'missing_in_source'
            else:
                flag = 'observed'
            writer.writerow(('agency', ori, 'not stated', *periods, field.variable, raw, value, flag,
                             RELEASE, member, MEMBERS[member][0], line_number, record_type, agency[1],
                             header_line, state, year_code, month, offense, slot_number, arrest_code,
                             field.start, field.end))
            profile['flags'][flag] += 1
        require(expected_start == len(record) + 1, f'{member}:{line_number}: layout omitted bytes')
        if monotonic() >= next_update:
            print(f'{member}: parsed through source line {line_number}', flush=True)
            next_update = monotonic() + PROGRESS_SECONDS
    return dict(profile, **selection, end_line=last_line, source_lines=last_line - first_line + 1,
                observed_ori_text_count=len(agency_ids), observed_state_codes=sorted(states),
                source_partition_sha256=source_digest.hexdigest(), long_rows=sum(profile['flags'].values()),
                source_numeric_suppression_markers=0)


def numeric_flag(member, record_type, record, monthly_header, field):
    """Keep record-level reporting warnings distinct from cell suppression."""
    qualified = False
    if member == MONTHLY and record_type == 'offense_detail' and field.variable == 'arrest_counter':
        qualified = monthly_header[2] in {'2', '3', '4'} or monthly_header[3] == '1'
    elif record_type == 'monthly_header' and field.variable.startswith('juvenile_disposition_'):
        qualified = record[45:46] in {'1', '2', '3'}
    elif member != MONTHLY and record_type == 'offense_detail':
        qualified = record[18:22] != '1110'
    return 'published_with_reporting_qualifier' if qualified else 'observed'


@contextmanager
def deterministic_csv(path):
    """Emit UTF-8/LF CSV with fixed gzip metadata and explicit text serialization."""
    with path.open('xb') as binary:
        with gzip.GzipFile(filename='', mode='wb', fileobj=binary, mtime=0, compresslevel=3) as zipped:
            with io.TextIOWrapper(zipped, encoding='utf-8', newline='') as stream:
                yield csv.writer(stream, lineterminator='\n')


def verify(archive, member, first_line, max_blocks, table, record):
    """Read saved cells back, assemble exact byte spans, and compare with source."""
    selection = {}
    rebuilt_digest = hashlib.sha256()
    observed_rows = 0
    suppressed_rows = 0
    verified_flags = Counter()
    next_update = monotonic() + PROGRESS_SECONDS
    with gzip.open(table, 'rt', encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == COLUMNS, 'Unexpected saved CSV columns')
        grouped = itertools.groupby(reader, key=lambda row: row['source_line'])
        sources = select_records(archive, member, first_line, max_blocks, selection)
        for source_item, saved_item in itertools.zip_longest(sources, grouped):
            require(source_item is not None and saved_item is not None, 'Unequal native and reconstructed record counts')
            line_number, original, source, record_type = source_item
            csv_line, rows = saved_item
            require(str(line_number) == csv_line, f'Saved line number mismatch at {line_number}')
            expected_start = 1
            pieces = []
            for row in rows:
                require(None not in row and None not in row.values(), 'CSV field count mismatch')
                require(row['geo_code'] == source[3:10] and row['ucr_state_code'] == source[1:3]
                        and row['source_member'] == member and row['record_type'] == record_type,
                        f'{member}:{line_number}: saved text identifiers or record type differ')
                start = int(row['byte_start'])
                end = int(row['byte_end'])
                published = row['value_as_published']
                require(start == expected_start and len(published) == end - start + 1, f'{member}:{line_number}: incorrect saved byte span')
                if row['value']:
                    require(published.isascii() and published.isdigit() and int(row['value']) == int(published),
                            f'{member}:{line_number}: incorrect saved numeric projection')
                pieces.append(published)
                expected_start = end + 1
                observed_rows += 1
                suppressed_rows += row['value_flag'] == 'suppressed_by_source'
                verified_flags[row['value_flag']] += 1
            reconstructed = (''.join(pieces) + '\n').encode('ascii')
            require(reconstructed == original, f'{member}:{line_number}: source byte reconstruction failed')
            rebuilt_digest.update(reconstructed)
            if monotonic() >= next_update:
                print(f'{member}: reconstructed through source line {line_number}', flush=True)
                next_update = monotonic() + PROGRESS_SECONDS
    require(suppressed_rows == record['source_numeric_suppression_markers'], 'Suppression flag count mismatch')
    require(verified_flags == record['flags'] and observed_rows == record['long_rows'], 'Saved flag or row count mismatch')
    require(rebuilt_digest.hexdigest() == record['source_partition_sha256'], 'Reconstructed partition hash mismatch')
    require(all(record[key] == value for key, value in selection.items()), 'Partition boundaries differ')
    return {'byte_equal': True, 'reconstructed_sha256': rebuilt_digest.hexdigest(),
            'saved_text_identifiers_match': True, 'suppressed_by_source_flags': suppressed_rows,
            'saved_long_rows': observed_rows}


def main():
    """Run a private parse and verification with a final, hash-bearing receipt."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True, help='Registered row_46 directory (read-only).')
    parser.add_argument('--out', type=Path, required=True, help='New directory under the current workspace.')
    parser.add_argument('--member', required=True, choices=MEMBERS)
    parser.add_argument('--start-line', type=int, required=True, help='1-based agency-header resume line.')
    size = parser.add_mutually_exclusive_group(required=True)
    size.add_argument('--agency-blocks', type=int, help='Maximum number of complete native agency-header blocks.')
    size.add_argument('--to-eof', action='store_true', help='Parse the entire remaining member.')
    arguments = parser.parse_args()
    output = arguments.out.resolve()
    require(Path.cwd() in output.parents, 'Output must be strictly inside the current directory')
    require(arguments.start_line >= 1 and (arguments.agency_blocks is None or arguments.agency_blocks > 0), 'Invalid partition bounds')
    source = arguments.source.resolve()
    require(source != output and source not in output.parents, 'Output must not be inside the registered source directory')
    inputs = approved_inputs(source)
    output.mkdir()
    dictionary_path = output / OUTPUT_DICTIONARY
    save_json(dictionary_path, dictionary())
    table = output / OUTPUT_TABLE
    with zipfile.ZipFile(source / DATA_ARCHIVE) as archive:
        require(set(archive.namelist()) == set(MEMBERS) and len(archive.namelist()) == len(MEMBERS), 'Unexpected data member inventory')
        with deterministic_csv(table) as writer:
            writer.writerow(COLUMNS)
            results = derive(archive, arguments.member, arguments.start_line, arguments.agency_blocks, writer)
        checks = verify(archive, arguments.member, arguments.start_line, arguments.agency_blocks, table, results)
    receipt = {
        'attribution': SOURCE_ATTRIBUTION, 'member': arguments.member, 'native_product': MEMBERS[arguments.member][0],
        'layout_member': MEMBERS[arguments.member][2], 'reporting_year': YEAR, 'source_release': RELEASE,
        'inputs': inputs, 'partition': results, 'verification': checks,
        'outputs': {path.name: {'bytes': path.stat().st_size, 'sha256': sha256(path)} for path in (table, dictionary_path)},
        'programs': {name: sha256(Path(__file__).with_name(name)) for name in ('derive_fbi_arrest.py', 'fbi_arrest_layout.py')},
    }
    save_json(output / OUTPUT_RECEIPT, receipt)
    print(f'{arguments.member}: verified {results["source_lines"]} records / {results["long_rows"]} long rows; next line {results["next_start_line"]}')


if __name__ == '__main__':
    main()
