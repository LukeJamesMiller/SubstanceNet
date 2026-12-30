"""Derive or verify private, lossless wide Parquet partitions of registered FBI ASR."""
import argparse
from collections import Counter
from functools import lru_cache
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
from time import monotonic
import zipfile

import pyarrow as pa
import pyarrow.parquet as pq
import derive_fbi_arrest as original_parser
import fbi_arrest_layout as original_layout

from derive_fbi_arrest import (
    COUNTY_PATTERN, OFFENSE_PATTERN, ORI_PATTERN, OUTPUT_RECEIPT, PROGRESS_SECONDS,
    RELEASE, SOURCE_ATTRIBUTION, YEAR, approved_inputs, month_bounds, require,
    save_json, select_records, sha256,
)
from fbi_arrest_layout import ARREST_CODES, DATA_ARCHIVE, FIRST_SLOT, MEMBERS, MONTHLY, SCHEMAS, SLOT_COUNT, SLOT_WIDTH

FORMAT = 'fbi-asr-wide-parquet-v1'
TABLE = 'arrest-native-wide.parquet'
INDEX = 'arrest-2024'
WIDE_DICTIONARY = 'wide-dictionary.json'
PLAN = 'registration-plan.json'
SLOT_PAYLOAD = 'physical_monthly_slots'
PAYLOAD_WIDTH = SLOT_COUNT * SLOT_WIDTH
SAVED_ROW_GROUP = 8192
MAX_ARTIFACT_BYTES = 90_000_000
ARROW_VERSION = '20.0.0'
PROGRAM = Path(__file__).name
PROGRAMS = {PROGRAM: Path(__file__), 'derive_fbi_arrest.py': Path(original_parser.__file__),
            'fbi_arrest_layout.py': Path(original_layout.__file__)}
CODE_BYTES = frozenset(code.encode('ascii') for code in ARREST_CODES)
ZERO_COUNT = b'00000'
QUALIFIED = 'published_with_reporting_qualifier'
PERIOD_LABEL = (f'{YEAR}-01-01', f'{YEAR}-12-31', 'publisher_reporting_year_label_only')
CONTEXT = (
    ('source_line', pa.int64()), ('record_type', pa.string()),
    ('agency_header_line', pa.int64()), ('monthly_header_line', pa.int64()),
    ('period_start', pa.string()), ('period_end', pa.string()), ('period_basis', pa.string()),
    ('count_reporting_qualified', pa.bool_()),
)


@lru_cache(maxsize=None)
def layout(member):
    """Compile record-specific spans and the union schema without inventing fields."""
    columns = dict(CONTEXT)
    by_kind = {}
    for kind, fields in SCHEMAS['monthly' if member == MONTHLY else 'summary'].items():
        expected = 0
        spans = []
        for field in fields:
            require(field.start == expected + 1, f'Layout gap before {field.variable}')
            expected = field.end
            columns[field.variable] = pa.string()
            spans.append((field.variable, field.start - 1, field.end, field.role))
        if member == MONTHLY and kind == 'offense_detail':
            require(expected == FIRST_SLOT - 1, 'Incorrect initial slot offset')
            expected += PAYLOAD_WIDTH
            columns[SLOT_PAYLOAD] = pa.binary(PAYLOAD_WIDTH)
            spans.append((SLOT_PAYLOAD, FIRST_SLOT - 1, expected, 'slot_payload'))
        require(expected == MEMBERS[member][1], 'Uncovered native bytes')
        by_kind[kind] = spans
    metadata = {
        'representation': FORMAT, 'source_member': member, 'native_product': MEMBERS[member][0],
        'layout_member': MEMBERS[member][2], 'source_release': RELEASE, 'geography': 'agency',
        'geographic_vintage': 'not stated', 'attribution': SOURCE_ATTRIBUTION,
    }
    return pa.schema(list(columns.items()), metadata=metadata), by_kind


@lru_cache(maxsize=12)
def cached_month(month):
    """Validate and label native months using the existing calendar helper."""
    return month_bounds(month)


class RecordChecks:
    """Validate native identifiers, reporting context, and numeric encodings."""

    def __init__(self, member):
        self.monthly = member == MONTHLY
        self.agency = None
        self.header = None
        self.counts = {name: Counter() for name in (
            'record_types', 'monthly_header_months', 'offense_codes',
            'declared_minus_populated', 'qualified_numeric_families',
        )}
        self.state_ori = set()

    def observe(self, line, record, kind):
        """Return explicit context and retain qualifiers without inferring suppression."""
        state, ori = record[1:3], record[3:10]
        month = record[13:15] if self.monthly else ''
        year = record[15:17] if self.monthly else record[13:15]
        require(record[0] == '3' and ORI_PATTERN.fullmatch(ori) and state.isdigit() and year == RELEASE[-2:],
                f'Invalid record identifier, agency or year at line {line}')
        self.state_ori.add((state, ori))
        self.counts['record_types'][kind] += 1
        qualified = False
        if kind == 'agency_header':
            self.agency = (record[:13], line)
            self.header = None
            county = record[20:23] if self.monthly else record[32:35]
            require(COUNTY_PATTERN.fullmatch(county), f'Unexpected native county code at line {line}')
        else:
            require(self.agency is not None and self.agency[0] == record[:13], f'Incorrect agency context at line {line}')
            if kind == 'monthly_header':
                self.header = (month, line, record[21:22] in {'2', '3', '4'} or record[23:24] == '1')
                self.counts['monthly_header_months'][month] += 1
                qualified = record[45:46] in {'1', '2', '3'}
            else:
                offense = record[17:20] if self.monthly else record[22:25]
                require(OFFENSE_PATTERN.fullmatch(offense), f'Unexpected offense code at line {line}')
                self.counts['offense_codes'][offense] += 1
                if self.monthly:
                    require(self.header is not None and self.header[0] == month, f'Incorrect monthly context at line {line}')
                    qualified = self.header[2]
                else:
                    qualified = record[18:22] != '1110'
        if qualified:
            self.counts['qualified_numeric_families'][kind] += 1
        period = cached_month(month) if month and month != '00' else PERIOD_LABEL
        header_line = self.header[1] if self.header is not None else None
        return (line, kind, self.agency[1], header_line, *period, qualified)

    def slots(self, payload, declared, line):
        """Check populated physical slots; preserve the complete array including its tail."""
        require(len(payload) == PAYLOAD_WIDTH and payload.isdigit(), f'Unexpected monthly slot encoding at line {line}')
        active = (len(payload.rstrip(b'0')) + SLOT_WIDTH - 1) // SLOT_WIDTH
        codes = set()
        for offset in range(0, active * SLOT_WIDTH, SLOT_WIDTH):
            code = payload[offset:offset + 3]
            count = payload[offset + 3:offset + SLOT_WIDTH]
            require(code in CODE_BYTES and code not in codes and count != ZERO_COUNT,
                    f'Unknown/repeated code or invalid active slot at line {line}, offset {offset}')
            codes.add(code)
        self.counts['declared_minus_populated'][str(int(declared) - active)] += 1

    def summary(self):
        """Summarize validation counts, never aggregate arrest values."""
        return dict(self.counts, distinct_state_ori=len(self.state_ori),
                    observed_state_codes=sorted({state for state, _ in self.state_ori}),
                    source_numeric_suppression_markers=0)


def parse_values(spans, record, binary, tracker, line):
    """Extract exact strings; reject unexpected numeric encodings rather than fill them."""
    values = {}
    for name, start, end, role in spans:
        if role == 'slot_payload':
            value = binary[start:end]
            tracker.slots(value, values['occurrences'], line)
        else:
            value = record[start:end]
            if role == 'numeric':
                require(value.isdigit(), f'Unknown numeric encoding or suppression marker: line {line}, {name}')
        values[name] = value
    return values


def write_partition(archive, member, first, blocks, table):
    """Write bounded row groups with one row per record in ZIP member order."""
    schema, by_kind = layout(member)
    selection = {}
    digest = hashlib.sha256()
    tracker = RecordChecks(member)
    columns = {name: [] for name in schema.names}
    deadline = monotonic() + PROGRESS_SECONDS
    with pq.ParquetWriter(table, schema, compression='zstd', compression_level=3) as writer:
        for line, binary, record, kind in select_records(archive, member, first, blocks, selection):
            digest.update(binary)
            context = tracker.observe(line, record, kind)
            values = parse_values(by_kind[kind], record, binary, tracker, line)
            for (name, _), value in zip(CONTEXT, context, strict=True):
                values[name] = value
            for name, buffer in columns.items():
                buffer.append(values.get(name))
            if len(columns['source_line']) == SAVED_ROW_GROUP:
                writer.write_table(pa.Table.from_pydict(columns, schema=schema))
                for buffer in columns.values():
                    buffer.clear()
            if monotonic() >= deadline:
                print(f'{member}: wrote through line {line}', flush=True)
                deadline = monotonic() + PROGRESS_SECONDS
        if columns['source_line']:
            writer.write_table(pa.Table.from_pydict(columns, schema=schema))
    return dict(tracker.summary(), **selection, end_line=line, source_lines=line - first + 1,
                source_partition_sha256=digest.hexdigest())


def saved_records(parquet):
    """Read persisted values in file order, not from the writer's buffers."""
    for batch in parquet.iter_batches(batch_size=SAVED_ROW_GROUP, use_threads=False):
        columns = [column.to_pylist() for column in batch.columns]
        yield from zip(*columns, strict=True)


def verify_partition(archive, member, first, blocks, table, partition):
    """Reconstruct every byte; validate column applicability and saved context."""
    schema, by_kind = layout(member)
    parquet = pq.ParquetFile(table)
    require(parquet.schema_arrow.equals(schema, check_metadata=True), 'Unexpected wide Parquet schema or provenance')
    index = {name: number for number, name in enumerate(schema.names)}
    plans = {}
    for kind, spans in by_kind.items():
        active = tuple((index[name], end - start) for name, start, end, _ in spans)
        active_indices = {number for number, _ in active}
        inactive = tuple(number for number in range(len(CONTEXT), len(index)) if number not in active_indices)
        plans[kind] = (active, inactive)
    tracker = RecordChecks(member)
    selection = {}
    digest = hashlib.sha256()
    rows = 0
    deadline = monotonic() + PROGRESS_SECONDS
    native = select_records(archive, member, first, blocks, selection)
    for source, saved in zip_longest(native, saved_records(parquet)):
        require(source is not None and saved is not None, 'Unequal native and saved record counts')
        line, binary, record, kind = source
        active, inactive = plans[kind]
        require(all(saved[number] is None for number in inactive), f'Unexpected inapplicable value at line {line}')
        pieces = []
        for number, width in active:
            value = saved[number]
            require(value is not None and len(value) == width, f'Unexpected null or field width at line {line}')
            pieces.append(value.encode('ascii') if isinstance(value, str) else value)
        rebuilt = b''.join(pieces) + b'\n'
        require(rebuilt == binary, f'Parquet byte reconstruction failed at line {line}')
        require(saved[:len(CONTEXT)] == tracker.observe(line, record, kind), f'Saved context mismatch at line {line}')
        parse_values(by_kind[kind], rebuilt[:-1].decode('ascii'), rebuilt, tracker, line)
        digest.update(rebuilt)
        rows += 1
        if monotonic() >= deadline:
            print(f'{member}: reconstructed through line {line}', flush=True)
            deadline = monotonic() + PROGRESS_SECONDS
    require(rows == parquet.metadata.num_rows == partition['source_lines'] == partition['end_line'] - first + 1,
            'Parquet row count mismatch')
    require(all(partition[key] == value for key, value in selection.items()), 'Partition bounds mismatch')
    require(digest.hexdigest() == partition['source_partition_sha256'], 'Reconstruction digest mismatch')
    for key, value in tracker.summary().items():
        require(partition[key] == value, f'Context profile mismatch: {key}')
    return {'byte_equal': True, 'reconstructed_sha256': digest.hexdigest(), 'saved_wide_rows': rows,
            'saved_text_identifiers_match': True, 'saved_context_matches': True,
            'suppressed_by_source_flags': 0}


def registered_state(source):
    """Check receipt hashes and derive contiguous cursors without reparsing pilots."""
    row_manifest = json.loads((source / 'manifest.json').read_bytes())['files']
    snapshot = json.loads((source.parent / 'manifest.json').read_bytes())['files']
    require(snapshot[f'{source.name}/manifest.json'] == sha256(source / 'manifest.json'), 'Row manifest digest mismatch')
    profiles = json.loads((source / INDEX / 'coverage.json').read_bytes())['members']
    totals = {member: sum(profile['counts']['record_types'].values()) for member, profile in profiles.items()}
    cursors = dict.fromkeys(MEMBERS, 1)
    records = []
    for path in sorted((source / INDEX).glob('*/*/checks.json')):
        checksum = sha256(path)
        relative = path.relative_to(source).as_posix()
        require(row_manifest[relative] == snapshot[f'{source.name}/{relative}'] == checksum, 'Registered receipt mismatch')
        receipt = json.loads(path.read_bytes())
        member = receipt['member']
        part = receipt['partition']
        require(part['start_line'] == cursors[member], 'Noncontiguous registered partition')
        next_line = part['end_line'] + 1
        require(part['next_start_line'] == (next_line if next_line <= totals[member] else None), 'Invalid registered cursor')
        cursors[member] = next_line
        records.append({'path': relative, 'sha256': checksum})
    coverage = f'{INDEX}/coverage.json'
    require(sha256(source / coverage) == row_manifest[coverage] == snapshot[f'{source.name}/{coverage}'], 'Coverage receipt mismatch')
    return cursors, totals, records


def candidate_record(folder, member, inputs, programs, first, total):
    """Check private candidate bytes and metadata before resuming or handing off."""
    receipt_path = folder / OUTPUT_RECEIPT
    receipt = json.loads(receipt_path.read_bytes())
    part = receipt['partition']
    verification = receipt['verification']
    require(receipt['member'] == member and receipt['inputs'] == inputs and receipt['programs'] == programs
            and receipt['representation'] == FORMAT and receipt['pyarrow'] == ARROW_VERSION, 'Candidate provenance mismatch')
    end = part['end_line']
    require(part['start_line'] == first and first <= end <= total and folder.name == f'{first:08d}-{end:08d}',
            'Candidate overlap, gap, or destination mismatch')
    require(part['source_lines'] == end - first + 1 == verification['saved_wide_rows'], 'Candidate row count mismatch')
    require(part['next_start_line'] == (end + 1 if end < total else None), 'Candidate resume cursor mismatch')
    require(verification['byte_equal'] and verification['saved_context_matches'] and verification['saved_text_identifiers_match']
            and verification['reconstructed_sha256'] == part['source_partition_sha256']
            and verification['suppressed_by_source_flags'] == part['source_numeric_suppression_markers'] == 0,
            'Candidate reconstruction or suppression receipt mismatch')
    table = folder / TABLE
    fingerprint = receipt['outputs'][TABLE]
    require(table.stat().st_size == fingerprint['bytes'] < MAX_ARTIFACT_BYTES and sha256(table) == fingerprint['sha256'],
            'Candidate Parquet fingerprint or size mismatch')
    return receipt, {TABLE: fingerprint, OUTPUT_RECEIPT: {'bytes': receipt_path.stat().st_size, 'sha256': sha256(receipt_path)}}


def wide_dictionary():
    """Document the wide representation alongside the unchanged native dictionary."""
    return {'representation': FORMAT, 'source': SOURCE_ATTRIBUTION,
            'native_field_dictionary': 'variable-dictionary.json',
            'native_field_types': 'Exact ASCII strings, except the explicitly binary physical_monthly_slots array.',
            'nulls': 'Only columns inapplicable to the record type and absent monthly-header links are null. Native whitespace is retained.',
            'record_key': ['source_member (Parquet metadata)', 'source_line'],
            'links': 'Header links are source line numbers in the same member, not ORI-only joins.',
            'agency_geography': 'Native ORI and UCR state code. Native county text on header is not FIPS. No county attribution.',
            'period_basis': 'Monthly record labels or reporting-year labels only. The summarized products overlap and are not interchangeable.',
            'numeric_units': 'See variable-dictionary.json. Numeric text is exact, including leading zeros. No recognized suppression markers were present; unknown numeric encodings fail the batch.',
            'count_reporting_qualified': f'True projects the existing {QUALIFIED} flag for active monthly arrest counters, monthly juvenile disposition counts, or summarized offense counts, according to record type. It never implies suppression or identifies individual missing cells.',
            SLOT_PAYLOAD: {'record_type': 'monthly offense_detail', 'byte_start': FIRST_SLOT,
                           'slot_count': SLOT_COUNT, 'slot_width': SLOT_WIDTH, 'code_width': 3, 'counter_width': 5,
                           'long_projection': 'Parse successive 3-byte code/5-byte counter pairs. Preserve the trailing all-zero slots as one verbatim inactive_arrest_slots_as_published padding span as in the existing parser. Never use Occurrences to bound physical slots.'}}


def main():
    """Run or verify a finite private batch and generate a read-only registration plan."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--member', choices=MEMBERS, action='append')
    parser.add_argument('--agency-blocks', type=int, required=True)
    parser.add_argument('--partitions-per-member', type=int, required=True)
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    require(pa.__version__ == ARROW_VERSION, 'Unexpected PyArrow version')
    require(args.agency_blocks > 0 and args.partitions_per_member > 0, 'Invalid batch bounds')
    output, source = args.out.resolve(), args.source.resolve()
    require(Path.cwd() in output.parents and source not in output.parents, 'Output must be inside the private working directory')
    inputs = approved_inputs(source)
    cursors, totals, registered = registered_state(source)
    original_cursors = cursors.copy()
    with zipfile.ZipFile(source / DATA_ARCHIVE) as archive:
        require(len(archive.namelist()) == len(MEMBERS) and set(archive.namelist()) == set(MEMBERS), 'Unexpected data ZIP inventory')
        output.mkdir(exist_ok=True)
        programs = {name: sha256(path) for name, path in PROGRAMS.items()}
        started = monotonic()
        candidates = []
        verified = 0
        for member in MEMBERS:
            member_dir = output / member
            folders = sorted(member_dir.glob('[0-9]*-[0-9]*'))
            for folder in folders:
                receipt, fingerprints = candidate_record(folder, member, inputs, programs, cursors[member], totals[member])
                part = receipt['partition']
                if args.verify_only and (not args.member or member in args.member):
                    checks = verify_partition(archive, member, part['start_line'], part['block_count'], folder / TABLE, part)
                    require(checks == receipt['verification'], 'Independent verification receipt mismatch')
                    verified += 1
                candidates.append({'path': folder.relative_to(output).as_posix(), 'files': fingerprints})
                cursors[member] = part['end_line'] + 1
            if args.verify_only or (args.member and member not in args.member):
                continue
            for _ in range(args.partitions_per_member):
                first = cursors[member]
                if first > totals[member]:
                    break
                member_dir.mkdir(exist_ok=True)
                pending = member_dir / f'.incomplete-{first:08d}'
                pending.mkdir()
                table = pending / TABLE
                part = write_partition(archive, member, first, args.agency_blocks, table)
                checks = verify_partition(archive, member, first, args.agency_blocks, table, part)
                require(table.stat().st_size < MAX_ARTIFACT_BYTES, 'Partition too large; reduce agency block batch size')
                receipt = {'representation': FORMAT, 'pyarrow': ARROW_VERSION, 'member': member,
                           'native_product': MEMBERS[member][0], 'layout_member': MEMBERS[member][2],
                           'reporting_year': YEAR, 'source_release': RELEASE, 'attribution': SOURCE_ATTRIBUTION,
                           'inputs': inputs, 'partition': part, 'verification': checks, 'programs': programs,
                           'outputs': {TABLE: {'bytes': table.stat().st_size, 'sha256': sha256(table)}}}
                save_json(pending / OUTPUT_RECEIPT, receipt)
                final = member_dir / f'{first:08d}-{part["end_line"]:08d}'
                pending.rename(final)
                _, fingerprints = candidate_record(final, member, inputs, programs, first, totals[member])
                candidates.append({'path': final.relative_to(output).as_posix(), 'files': fingerprints})
                cursors[member] = part['end_line'] + 1
                print(f'{member}: reconstructed {first}–{part["end_line"]}; {table.name} {fingerprints[TABLE]["bytes"]} bytes', flush=True)
    if args.verify_only:
        require(verified > 0, 'No candidate partitions were verified')
        print(f'Verified {verified} persisted partitions in {monotonic() - started:.1f}s', flush=True)
        return
    dictionary_path = output / WIDE_DICTIONARY
    save_json(dictionary_path, wide_dictionary())
    save_json(output / PLAN, {'representation': FORMAT, 'destination_within_row': INDEX,
                              'registered_receipts': registered, 'programs': programs,
                              'dictionary': {'path': WIDE_DICTIONARY, 'sha256': sha256(dictionary_path)},
                              'candidates': candidates,
                              'coverage': {member: {'registered_lines': original_cursors[member] - 1,
                                                    'last_candidate_line': cursors[member] - 1, 'member_lines': totals[member],
                                                    'remaining_lines': totals[member] - cursors[member] + 1}
                                           for member in MEMBERS}})
    print(f'Prepared {len(candidates)} candidate partitions in {monotonic() - started:.1f}s', flush=True)


if __name__ == '__main__':
    main()
