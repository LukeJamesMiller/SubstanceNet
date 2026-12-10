"""Build offline, resumable county partitions from the published 2020–2024 ACS Summary File."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
import time
from zipfile import ZipFile

import pyarrow as arrow
import pyarrow.parquet as parquet

SNAPSHOT = Path('snapshots/first-2025-12')
SOURCE = SNAPSHOT / 'row_47'
REFERENCE = SNAPSHOT / 'row_01/annual-geographies-2024.csv.gz'
PUBLICATION = SOURCE / 'public-release-verification-2024.json'
INPUTS = {
    '5YRData.zip': '5YRData.zip.reassembly.json',
    'Geos20245YR.txt': 'Geos20245YR.txt.sidecar.json',
    'ACS20245YR_Table_Shells.txt': 'ACS20245YR_Table_Shells.txt.sidecar.json',
}
RELEASE = '2020–2024 ACS 5-Year Estimates'
TAG = 'first-2025-12-acs-summary-2024'
MEMBER = re.compile(r'data/prt01/prod/sumfile_new/output/2024/5YRData/acsdt5y2024-([bc][0-9a-z]+)\.dat')
SHELL_FIELDS = ('Table ID', 'Line', 'Indent', 'Unique ID', 'Label', 'Title', 'Universe', 'Type')
COUNTY_ID = re.compile(r'0500000US([0-9]{5})')
DECIMAL = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z')
REPEATED_NEGATIVE = re.compile(r'-([0-9])\1{8}\Z')
ARROW_VERSION = '20.0.0'
DISK_RESERVE = 5_000_000_000
OUTPUT_PADDING = 50_000_000
MAX_TABLES = 64
RECEIPT = 'receipt.json'


def require(condition, message):
    """Raise an explicit validation error even if Python assertions are disabled."""
    if not condition:
        raise ValueError(message)


def hash_file(path):
    """Hash a file in streaming mode without copying it."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path):
    """Read a saved JSON record without network requests."""
    return json.loads(path.read_bytes())


def save(path, value):
    """Write deterministic UTF-8 JSON into a private pending directory."""
    payload = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
    path.write_text(payload + '\n', encoding='utf-8')


def identity(path):
    """Return the byte identity of a local payload."""
    return {'bytes': path.stat().st_size, 'sha256': hash_file(path)}


def verify_inputs(repository, originals):
    """Reconcile published receipt identities and hash each immutable staged original once per run."""
    snapshot = load(repository / SNAPSHOT / 'manifest.json')['files']
    row_manifest_path = repository / SOURCE / 'manifest.json'
    require(hash_file(row_manifest_path) == snapshot['row_47/manifest.json'], 'Row 47 manifest hash mismatch')
    row_files = load(row_manifest_path)['files']
    publication_path = repository / PUBLICATION
    publication_hash = hash_file(publication_path)
    require(publication_hash == row_files[publication_path.name] == snapshot['row_47/' + publication_path.name],
            'Publication verification receipt hash mismatch')
    publication = load(publication_path)
    require(publication['tag'] == TAG, 'Unexpected publication tag')
    input_records = {}
    expected_assets = set()
    for name, receipt_name in INPUTS.items():
        registered_path = repository / SOURCE / receipt_name
        receipt_hash = hash_file(registered_path)
        require(receipt_hash == row_files[receipt_name] == snapshot['row_47/' + receipt_name], receipt_name)
        receipt = load(registered_path)
        require(receipt['file_name'] == name and receipt['release'] == RELEASE and receipt['source_row'] == 47,
                f'Unexpected source identity: {name}')
        assets = receipt.get('ordered_parts', [receipt])
        require(sum(asset['file_bytes'] for asset in assets) == receipt['file_bytes'], f'Bad asset size sum: {name}')
        for asset in assets:
            asset_name = asset['file_name']
            expected_assets.add(asset_name)
            checked = publication['assets'][asset_name]
            require(checked['digest'] == 'sha256:' + asset['sha256'] and checked['size'] == asset['file_bytes'],
                    f'Published receipt identity mismatch: {asset_name}')
            expected_range = {'status': 206, 'bytes_read': 1, 'content_range': f"bytes 0-0/{asset['file_bytes']}"}
            require(publication['download_range_checks'][asset_name] == expected_range,
                    f'Historic signed-out check missing: {asset_name}')
        local = originals / name
        require(local.stat().st_size == receipt['file_bytes'], f'Local original size mismatch: {name}')
        measured = identity(local)
        require(measured['sha256'] == receipt['sha256'], f'Local original SHA-256 mismatch: {name}')
        input_records[name] = dict(measured, publisher_url=receipt['source_address'],
                                   retrieved_utc=receipt['retrieved_utc'],
                                   receipt_path=str(SOURCE / receipt_name), receipt_sha256=receipt_hash)
        print(f"Verified {name}: {measured['bytes']:,} bytes", flush=True)
    require(expected_assets == set(publication['assets']) == set(publication['download_range_checks']),
            'Unexpected set of checked assets')
    reference_hash = hash_file(repository / REFERENCE)
    require(reference_hash == snapshot['row_01/' + REFERENCE.name], 'Row 1 county reference hash mismatch')
    return {'originals': input_records, 'publication_receipt_sha256': publication_hash,
            'publication_receipt_path': str(PUBLICATION), 'row_1_reference': str(REFERENCE),
            'row_1_reference_sha256': reference_hash, 'release': RELEASE, 'geo_vintage': '2024',
            'period_start': '2020-01-01', 'period_end': '2024-12-31', 'pyarrow_version': arrow.__version__,
            'parser_sha256': hash_file(Path(__file__))}


def source_rows(path):
    """Read every pipe-delimited record as text, using no type or NA inference."""
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for line in stream:
            yield tuple(line.rstrip('\r\n').split('|'))


def geography(source, reference):
    """Select exact Census 050/00 records and validate the five-character native county codes."""
    rows = source_rows(source)
    fields = next(rows)
    require(len(fields) == len(set(fields)) == 45, 'Unexpected geography header')
    positions = {field: fields.index(field) for field in ('GEO_ID', 'SUMLEVEL', 'COMPONENT', 'STATE', 'COUNTY', 'STUSAB')}
    county_rows = []
    county_codes = set()
    geo_ids = set()
    counties = set()
    levels = Counter()
    jurisdictions = Counter()
    for row in rows:
        require(len(row) == len(fields), 'Bad geography row width')
        geoid = row[positions['GEO_ID']]
        level = row[positions['SUMLEVEL']]
        component = row[positions['COMPONENT']]
        require(geoid and geoid not in geo_ids, f'Duplicate or blank geography GEO_ID: {geoid!r}')
        geo_ids.add(geoid)
        levels[level] += 1
        if (level, component) != ('050', '00'):
            require(not COUNTY_ID.fullmatch(geoid), f'County-prefix geography outside 050/00: {geoid}')
            continue
        county = row[positions['STATE']] + row[positions['COUNTY']]
        require(geoid == '0500000US' + county and COUNTY_ID.fullmatch(geoid) and county not in county_codes,
                f'Invalid or duplicate county identifier: {geoid}')
        county_rows.append(row)
        county_codes.add(county)
        counties.add(geoid.encode('ascii'))
        jurisdictions[row[positions['STUSAB']]] += 1
    with gzip.open(reference, 'rt', encoding='utf-8', newline='') as stream:
        reference_codes = {row['geo_code'] for row in csv.DictReader(stream) if row['geo_type'] == 'county'}
    require(county_codes == reference_codes and len(counties) == 3222 and jurisdictions['PR'] == 78,
            f'County roster mismatch; ACS-only={sorted(county_codes - reference_codes)}; '
            f'row-1-only={sorted(reference_codes - county_codes)}')
    return fields, county_rows, counties, {
        'native_county_rule': {'SUMLEVEL': '050', 'COMPONENT': '00'}, 'county_roster_rows': len(counties),
        'jurisdictions': dict(jurisdictions), 'geography_rows_by_SUMLEVEL': dict(levels),
        'county_codes_absent_from_row_1': [], 'row_1_county_codes_absent_from_ACS': [],
    }


def shells(path):
    """Preserve all shell rows and index nonblank source IDs for field-to-label validation."""
    source = source_rows(path)
    fields = next(source)
    require(fields == SHELL_FIELDS, 'Unexpected table shell columns')
    rows = []
    tables = defaultdict(dict)
    for row in source:
        require(len(row) == len(fields), 'Bad table shell row width')
        table_id, _, _, unique_id, label, title, universe, native_type = row
        lookup = tables[table_id]
        require(label and title and universe and native_type, f'Empty shell description: {table_id}')
        if unique_id:
            require(re.fullmatch(table_id + r'_[0-9]+', unique_id) and unique_id not in lookup,
                    f'Invalid shell identifier: {unique_id}')
            lookup[unique_id] = len(rows) + 1
        rows.append(row)
    require(len(rows) == 28626 and len(tables) == 1199, 'Unexpected table shell counts')
    return fields, rows, tables


def catalog(archive, table_shells):
    """Check every archive header and record the exact ordered fields and their shell row links."""
    entries = {}
    for member in archive.infolist():
        if member.is_dir():
            continue
        match = MEMBER.fullmatch(member.filename)
        require(match, f'Unexpected archive member: {member.filename}')
        table_id = match.group(1).upper()
        require(table_id not in entries and table_id in table_shells, f'Unexpected table: {table_id}')
        with archive.open(member) as stream:
            fields = stream.readline().decode('utf-8-sig').rstrip('\r\n').split('|')
        require(fields[0] == 'GEO_ID' and len(fields) == len(set(fields)), f'Invalid {table_id} header')
        pattern = re.compile(table_id + r'_([EM])([0-9]+)')
        field_map = {}
        published = defaultdict(set)
        for field in fields[1:]:
            field_match = pattern.fullmatch(field)
            require(field_match, f'Unknown native field: {field}')
            measure, suffix = field_match.groups()
            unique_id = f'{table_id}_{suffix}'
            require(unique_id in table_shells[table_id], f'Field missing from table shell: {field}')
            field_map[field] = {'shell_id': unique_id, 'shell_row_1_based': table_shells[table_id][unique_id],
                                'measure': 'estimate' if measure == 'E' else 'margin_of_error'}
            published[unique_id].add(measure)
        require(published.keys() == table_shells[table_id].keys(), f'Shell data fields absent: {table_id}')
        require(all('E' in measures for measures in published.values()), f'MOE has no estimate: {table_id}')
        entries[table_id] = {'member': member.filename, 'member_bytes': member.file_size,
                             'member_zip_crc32': f'{member.CRC:08x}', 'fields_in_source_order': fields,
                             'field_map': field_map, 'estimates': len(published),
                             'margins_of_error': sum('M' in measures for measures in published.values()),
                             'shell_ids_without_published_MOE': sorted(key for key, measures in published.items()
                                                                       if 'M' not in measures)}
    require(entries.keys() == table_shells.keys(), 'Archive and table shell inventory differ')
    return entries


def row_bytes(row):
    """Encode exact parsed fields with canonical LF line endings for reconstruction checks."""
    return ('|'.join(row) + '\n').encode('utf-8')


def digest_rows(fields, rows):
    """Hash source field order, blanks, precision, markers and record order."""
    digest = hashlib.sha256(row_bytes(fields))
    for row in rows:
        digest.update(row_bytes(row))
    return digest.hexdigest()


def write_checked(path, fields, rows, expected_digest):
    """Write native wide strings and reconstruct every field from the Parquet readback."""
    field_columns = zip(*rows, strict=True) if rows else [()] * len(fields)
    columns = [arrow.array(values, type=arrow.string()) for values in field_columns]
    table = arrow.Table.from_arrays(columns, names=fields)
    parquet.write_table(table, path, compression='zstd', write_statistics=False)
    restored = parquet.read_table(path, use_threads=False)
    require(restored.column_names == list(fields) and restored.num_rows == len(rows), f'Round-trip shape: {path.name}')
    require(all(field.type == arrow.string() for field in restored.schema), f'Round-trip types: {path.name}')
    restored_rows = zip(*(column.to_pylist() for column in restored.columns), strict=True)
    require(digest_rows(fields, restored_rows) == expected_digest, f'Round-trip values: {path.name}')
    return dict(identity(path), rows=len(rows), columns=len(fields), canonical_fields_sha256=expected_digest)


def checked_receipt(directory, provenance, table=None):
    """Reuse completed partitions only when hashes, provenance and expected table identity match."""
    require(directory.is_dir() and not directory.is_symlink(), f'Not a regular partition directory: {directory}')
    receipt = load(directory / RECEIPT)
    require(receipt['provenance'] == provenance and receipt.get('table_id') == table, f'Resume identity: {directory.name}')
    require({path.name for path in directory.iterdir()} == {RECEIPT, *receipt['outputs']},
            f'Resume unexpected partition contents: {directory.name}')
    for name, expected in receipt['outputs'].items():
        path = directory / name
        require(path.parent == directory and not path.is_symlink(), f'Unsafe receipt path: {name}')
        observed = identity(path)
        require(all(expected[key] == value for key, value in observed.items()), f'Resume output hash: {path}')
    return receipt


def publish_candidate(output, name, writer):
    """Make a partition visible only after its readback, hashes and receipt are written."""
    with tempfile.TemporaryDirectory(prefix='.pending-', dir=output) as temporary:
        work = Path(temporary) / name
        work.mkdir()
        receipt = writer(work)
        save(work / RECEIPT, receipt)
        work.rename(output / name)
    return receipt


def shared_outputs(output, provenance, native, metadata, entries):
    """Create the shared county geography, table-shell labels and all-table field inventory once."""
    target = output / 'shared'
    if target.exists():
        return checked_receipt(target, provenance)
    geo_fields, geo_rows, _, geo_counts = native
    shell_fields, shell_rows, _ = metadata
    def write(work):
        """Persist the original shell cells and all native county geography fields."""
        outputs = {}
        for name, fields, rows in (('county-geography.parquet', geo_fields, geo_rows),
                                   ('table-shells.parquet', shell_fields, shell_rows)):
            outputs[name] = write_checked(work / name, fields, rows, digest_rows(fields, rows))
        name = 'table-catalog.json'
        save(work / name, entries)
        outputs[name] = identity(work / name)
        return {'provenance': provenance, 'native_geography': geo_counts, 'outputs': outputs,
                'archive_tables': len(entries), 'archive_estimate_fields': sum(row['estimates'] for row in entries.values()),
                'archive_moe_fields': sum(row['margins_of_error'] for row in entries.values())}
    return publish_candidate(output, 'shared', write)


def marker_token(value):
    """Classify spellings for audit only; do not interpret or replace any value."""
    if not value or REPEATED_NEGATIVE.fullmatch(value) or not DECIMAL.fullmatch(value):
        return value
    return None


def parse_table(archive, entry, table_id, counties, output, provenance):
    """Stream the whole member through its ZIP CRC and retain only original 050/00 rows."""
    fields = entry['fields_in_source_order']
    measures = tuple(entry['field_map'][field]['measure'] for field in fields[1:])
    source_digest = hashlib.sha256(row_bytes(fields))
    rows = []
    observed = set()
    markers = {'estimate': Counter(), 'margin_of_error': Counter()}
    total_rows = 0
    member = entry['member']
    require(shutil.disk_usage(output).free >= DISK_RESERVE + entry['member_bytes'] + OUTPUT_PADDING,
            f'Disk reserve for {table_id}')
    with archive.open(member) as stream:
        header = stream.readline().decode('utf-8-sig').rstrip('\r\n').split('|')
        require(header == fields, f'Header changed during parse: {member}')
        for line in stream:
            total_rows += 1
            geoid, separator, _ = line.partition(b'|')
            if not separator or not geoid.startswith(b'0500000US'):
                require(separator and geoid and line.count(b'|') == len(fields) - 1,
                        f'Noncounty field width mismatch: {member}:{total_rows + 1}')
                continue
            require(geoid in counties and geoid not in observed,
                    f'Unknown or duplicate county in {member}: {geoid!r}')
            observed.add(geoid)
            raw = line.rstrip(b'\r\n')
            row = tuple(raw.decode('utf-8').split('|'))
            require(len(row) == len(fields), f'County field width mismatch: {member}:{total_rows + 1}')
            source_digest.update(raw + b'\n')
            rows.append(row)
            for measure, value in zip(measures, row[1:], strict=True):
                token = marker_token(value)
                if token is not None:
                    markers[measure][token] += 1
    def write(work):
        """Save a lossless county partition, retaining absence metadata without synthesizing rows."""
        name = 'county.parquet'
        verified = write_checked(work / name, fields, rows, source_digest.hexdigest())
        return {'provenance': provenance, 'table_id': table_id, 'member': member,
                'member_zip_crc32': entry['member_zip_crc32'], 'source_member_rows': total_rows,
                'county_rows': len(rows), 'noncounty_rows_retained_only_in_original': total_rows - len(rows),
                'roster_counties_without_published_rows': sorted(key.decode('ascii') for key in counties - observed),
                'estimate_cells': len(rows) * entry['estimates'], 'moe_cells': len(rows) * entry['margins_of_error'],
                'marker_spellings': markers, 'outputs': {name: verified}}
    return publish_candidate(output, table_id, write)


def main():
    """Run a finite offline batch and leave each finished table independently integrable."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--originals', type=Path, required=True, help='Directory containing the three whole originals')
    parser.add_argument('--output', type=Path, required=True, help='Directory inside the private current workspace')
    parser.add_argument('--tables', nargs='+', default=[], help='Optional ordered Detailed Table IDs')
    parser.add_argument('--limit', type=int, default=24, help='Maximum new tables in this invocation (1–64)')
    options = parser.parse_args()
    started = time.monotonic()
    repository = options.repository.resolve(strict=True)
    originals = options.originals.resolve(strict=True)
    output = options.output.resolve()
    require(arrow.__version__ == ARROW_VERSION, f'Use PyArrow {ARROW_VERSION}')
    require(output.is_relative_to(Path.cwd()) and output != Path.cwd() and not output.is_relative_to(repository),
            'Output must be a subdirectory of the private working directory, not the repository')
    require(not output.is_relative_to(originals) and not originals.is_relative_to(output), 'Output overlaps originals')
    require(1 <= options.limit <= MAX_TABLES and len(set(options.tables)) == len(options.tables), 'Invalid batch bounds')
    provenance = verify_inputs(repository, originals)
    output.mkdir(parents=True, exist_ok=True)
    require(shutil.disk_usage(output).free >= DISK_RESERVE + OUTPUT_PADDING, 'Insufficient free staging capacity')
    native = geography(originals / 'Geos20245YR.txt', repository / REFERENCE)
    metadata = shells(originals / 'ACS20245YR_Table_Shells.txt')
    with ZipFile(originals / '5YRData.zip') as archive:
        entries = catalog(archive, metadata[2])
        desired = options.tables or sorted(entries)
        require(set(desired) <= set(entries), f'Unknown tables: {sorted(set(desired) - set(entries))}')
        shared = shared_outputs(output, provenance, native, metadata, entries)
        print(f"Checked {len(entries):,} archive headers; {shared['native_geography']['county_roster_rows']:,} native counties", flush=True)
        finished = []
        reused = []
        for table_id in desired:
            if len(finished) == options.limit:
                break
            target = output / table_id
            if target.exists():
                checked_receipt(target, provenance, table_id)
                reused.append(table_id)
                continue
            receipt = parse_table(archive, entries[table_id], table_id, native[2], output, provenance)
            finished.append(table_id)
            print(f"{time.monotonic() - started:.1f}s: {table_id}, {receipt['county_rows']:,} county rows; "
                  f"{len(finished)} new tables", flush=True)
    summary = {'created_utc': datetime.now(timezone.utc).isoformat(), 'invocation_completed': finished,
               'invocation_verified_existing': reused, 'archive_tables': len(entries),
               'elapsed_seconds': round(time.monotonic() - started, 2)}
    with tempfile.TemporaryDirectory(prefix='.summary-', dir=output) as temporary:
        pending = Path(temporary) / 'last-invocation.json'
        save(pending, summary)
        pending.replace(output / pending.name)
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
