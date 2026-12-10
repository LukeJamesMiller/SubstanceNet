"""Prepare or verify an offline FBI NIBRS batch; never write to the repository or acquisition workspace."""
import argparse
from collections import Counter
from decimal import Decimal
from itertools import chain, islice
import json
import os
from pathlib import Path
import re
import shutil
from urllib.parse import urlencode
from zipfile import ZipFile

import pyarrow as arrow
import pyarrow.parquet as parquet

from census_gazetteer import save_json
from derive_fbi_suspected_drugs import (
    EXTRA, LEGACY_HEADERS, MEMBER, NATIVE, PUBLISHED_DATE, README, UNIT_CONTEXT, VARIABLE,
    context_indexes, legacy_layout, resolve_members, resolved_rows,
)
from fbi_broker_batch import (
    BROKER_HOST, BROKER_PATH, CITE, DESTINATION_HOST, DISK_RESERVE, FINDINGS, INVENTORY,
    QUERY_LABEL, SECRET_MARKERS, STREAM_CHUNK, load_choices,
)
from register_fbi_archives import GIT_LIMIT, TERMS, digest

FORMAT = 'fbi-nibrs-suspected-drugs-wide-v1'
PYARROW_VERSION = '20.0.0'
ROW = 'row_46'
MANIFEST = 'manifest.json'
PLAN = 'integration-plan.json'
RECORDS = Path('collection_records/fbi-crime')
COLLECTOR = Path('collectors/fbi_broker_batch.py')
PROGRAMS = (Path('collectors/derive_fbi_suspected_drugs.py'), Path('collectors/prepare_fbi_incident_batch.py'), COLLECTOR)
PRODUCT = 'jurisdiction_nibrs_incident_archive'
KEY = re.compile(r'nibrs/incident/(20(?:1[7-9]|2[0-5]))/([A-Z]{2})-\1\.zip')
JOB_NAME = re.compile(r'[a-zA-Z0-9_-]+')
RECEIPTS = ('broker.json', 'size.json', 'transfer.json')
ARCHIVE_CHECKS = ('members_crc_verified', 'uncompressed_bytes', 'member_credential_pattern_scan')
GIT_TOKEN = re.compile(rb'gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,}')
FIELDS = NATIVE + EXTRA
SCHEMA = arrow.schema([arrow.field(name, arrow.string(), nullable=False) for name in FIELDS])
LEGACY_SCHEMA = arrow.schema([arrow.field(name, arrow.string(), nullable=name in UNIT_CONTEXT)
                              for name in (*FIELDS, PUBLISHED_DATE)])
ROWS_PER_PART = 100_000
READ_BATCH = 16_384
TABLE = 'suspected-drugs-wide'
CHECKS = 'checks.json'
DICTIONARY = 'variable-dictionary.json'
COMPRESSION = 'zstd'


def require(condition, message):
    """Fail closed with a label that does not reveal response content."""
    if not condition:
        raise ValueError(message)


def read_json(path):
    """Read saved UTF-8 metadata."""
    return json.loads(path.read_bytes())


def env_secrets():
    """Use credential values only in memory for scanning, never for requests."""
    return tuple(value.encode() for name, value in os.environ.items()
                 if len(value) > 8 and any(marker in name.upper() for marker in ('TOKEN', 'PASSWORD', 'API_KEY')))


def scan(stream, secrets, label):
    """Scan privately before requesting integration, including cross-block matches."""
    tail = b''
    overlap = max(512, *(len(secret) for secret in secrets)) if secrets else 512
    while block := stream.read(STREAM_CHUNK):
        data = tail + block
        require(not SECRET_MARKERS.search(data) and not GIT_TOKEN.search(data)
                and not any(secret in data for secret in secrets), f'Credential pattern in {label}')
        tail = data[-overlap:]


def fingerprint(path, secrets):
    """Hash and scan a Git-sized candidate or provenance file."""
    size = path.stat().st_size
    require(size < GIT_LIMIT, f'Git size requires separate storage or splitting: {path.name}')
    with path.open('rb') as stream:
        scan(stream, secrets, path.name)
    return {'bytes': size, 'sha256': digest(path)}


def child(root, relative):
    """Read only contained regular files with no symlink component."""
    path = root / relative
    require(path.is_relative_to(root) and path.resolve(strict=True) == path and path.is_file(),
            'Unexpected path or symbolic link')
    return path


def safe_json(root, relative, secrets):
    """Review metadata bytes before they can enter the candidate bundle."""
    path = child(root, relative)
    with path.open('rb') as stream:
        scan(stream, secrets, path.name)
    return read_json(path)


def snapshot_paths(repository, label):
    """Locate repository manifests without creating or changing them."""
    require(re.fullmatch(r'[a-zA-Z0-9_-]+', label), 'Invalid snapshot label')
    return repository / 'snapshots' / label / ROW, repository / 'snapshots' / label


def program_hashes(repository):
    """Bind the local implementation and reviewed collector source to the receipt."""
    installed = Path(__file__).resolve().parent
    return {str(path): digest(repository / path if path == COLLECTOR else installed / path.name)
            for path in PROGRAMS}


def broker_records(acquisition, relative, entry, key, secrets):
    """Tie recorded broker and transfer events to the approved unsigned identity."""
    broker, size, transfer = (safe_json(acquisition, relative / name, secrets) for name in RECEIPTS)
    require((broker['http_status'], size['http_status'], transfer['http_status']) == (200, 206, 200),
            f'Unexpected acquisition status for {key}')
    require(broker['unsigned_broker_request'] == entry['unsigned_broker_request'], f'Broker address mismatch: {key}')
    for record in (broker, size, transfer):
        require((record['destination_host'], record['destination_path'], record['signed_query']) ==
                (DESTINATION_HOST, '/' + key, QUERY_LABEL), f'Destination or credential label mismatch: {key}')
    require(size['request_range'] == 'bytes=0-0' and
            size['headers']['Content-Range'] == f"bytes 0-0/{entry['size_bytes']}", f'Range mismatch: {key}')
    require(size['object_bytes'] == transfer['bytes'] == entry['size_bytes'] and
            transfer['sha256'] == entry['sha256'] and transfer['completed_utc'] == entry['publisher_retrieval_complete_utc']
            and transfer['request_start_utc'] == entry['publisher_retrieval_start_utc'] and
            transfer['headers'].get('Last-Modified') == entry['storage_last_modified_not_release'],
            f'Transfer receipt mismatch: {key}')
    return transfer


def robots_evidence(acquisition, selected, secrets):
    """Verify the two saved robots responses, without making a fresh request."""
    evidence = []
    paths = {BROKER_HOST: [BROKER_PATH], DESTINATION_HOST: ['/' + key for key in selected]}
    for host, checked in paths.items():
        receipt = Path('receipts') / f'{host}-robots.json'
        body = receipt.with_suffix('.body')
        record = safe_json(acquisition, receipt, secrets)
        identity = fingerprint(child(acquisition, body), secrets)
        require(record['checked_paths'] == checked and record['rules_authority'] == 'Q-002' and
                record['public_address'] == f'https://{host}/robots.txt' and
                record['result'] == 'no_robots_rule_for_checked_paths' and
                record['response_bytes'] == identity['bytes'] and record['response_sha256'] == identity['sha256'],
                f'Robots receipt mismatch: {host}')
        evidence.extend((receipt, body))
    return evidence


def check_archive(original, entry, secrets):
    """Check length, one whole-file SHA-256, every member CRC and credential patterns."""
    identity = fingerprint(original, secrets)
    require(identity == dict(bytes=entry['size_bytes'], sha256=entry['sha256']), f'Original mismatch: {original.name}')
    # Streaming each complete member verifies its CRC and scans credentials in one pass.
    with ZipFile(original) as archive:
        members = archive.infolist()
        require(members and len({member.filename for member in members}) == len(members),
                f'Empty ZIP or duplicate members: {original.name}')
        for member in members:
            with archive.open(member) as stream:
                scan(stream, secrets, original.name)
        observed = dict(members_crc_verified=len(members), uncompressed_bytes=sum(member.file_size for member in members),
                        member_credential_pattern_scan='passed')
    require(observed == {name: entry[name] for name in ARCHIVE_CHECKS}, f'ZIP member mismatch: {original.name}')
    return identity


def write_parquet(directory, rows, schema):
    """Write bounded all-string parts, preserving row order and empty strings."""
    parts = []
    for number in range(1, 1_000_000):
        records = list(islice(rows, ROWS_PER_PART))
        if not records and parts:
            return parts
        part = directory / f'{TABLE}-{number:05d}.parquet'
        parquet.write_table(arrow.Table.from_pylist(records, schema=schema), part, compression=COMPRESSION)
        parts.append(part)
    raise ValueError('Parquet partition limit reached')


def parquet_rows(path, schema):
    """Read back the saved schema and records in bounded batches."""
    source = parquet.ParquetFile(path)
    require(source.schema_arrow.equals(schema), f'Parquet schema mismatch: {path.name}')
    for batch in source.iter_batches(batch_size=READ_BATCH):
        yield from batch.to_pylist()


def derive_archive(original, entry, directory, programs, secrets):
    """Validate every native cell and joined value by reading the saved parts back."""
    directory.mkdir(parents=True, exist_ok=False)
    state = entry['jurisdiction']
    release = str(entry['reporting_year_selector_label'])
    headers = {}
    agencies = set()
    counts = {name: Counter() for name in ('quantity_flags', 'unit_codes', 'unit_names', 'drug_codes',
                                           'report_date_flags', 'date_years', 'quantity_storage')}
    earliest, latest, records = '', '', 0
    missing_unit_lookup = 0
    with ZipFile(original) as archive:
        members = resolve_members(archive, state, release)
        legacy = legacy_layout(archive, members)
        schema = LEGACY_SCHEMA if legacy else SCHEMA
        indexes = context_indexes(archive, members, headers, legacy=legacy)
        drug_member = members[MEMBER]
        rows = resolved_rows(archive, drug_member, indexes, state, release, headers, legacy=legacy)
        parts = write_parquet(directory, rows, schema)
        native = resolved_rows(archive, drug_member, indexes, state, release, headers, legacy=legacy)
        saved = chain.from_iterable(parquet_rows(part, schema) for part in parts)
        for source_row, saved_row in zip(native, saved, strict=True):
            require(source_row == saved_row, f'Parquet readback differs from native cells or context: {original.name}')
            records += 1
            agencies.add(saved_row['geo_code'])
            counts['quantity_flags'][saved_row['value_flag']] += 1
            if saved_row['drug_measure_code'] is None:
                require(legacy and saved_row['drug_measure_name'] is None and saved_row['drug_measure_type_id'] == '',
                        f'Unexpected missing unit lookup: {original.name}')
                missing_unit_lookup += 1
            else:
                counts['unit_codes'][saved_row['drug_measure_code']] += 1
                counts['unit_names'][saved_row['drug_measure_name']] += 1
            counts['drug_codes'][saved_row['suspected_drug_code']] += 1
            counts['report_date_flags'][saved_row['report_date_flag']] += 1
            date_text = saved_row['period_start']
            counts['date_years'][date_text[:4]] += 1
            earliest = min(earliest or date_text, date_text)
            latest = max(latest, date_text)
            quantity = saved_row[VARIABLE]
            kind = 'blank_in_source' if quantity == '' else ('numeric_zero' if Decimal(quantity) == 0 else 'nonzero')
            counts['quantity_storage'][kind] += 1
    dictionary = directory / DICTIONARY
    definitions = {VARIABLE: {'source_name': VARIABLE, 'definition': 'No separate field definition in archive README.',
              'source_context': 'Up to three types of suspected drugs can be recorded for an incident.',
              'native_fields': NATIVE, 'source_drug_member': drug_member, 'source_readme_member': members[README],
              'unit': 'Native code and label from NIBRS_DRUG_MEASURE_TYPE.csv; not standardized.',
              'notes': 'Agency-reported estimate, not a county total. report_date_flag identifies report dates used as incident dates. '
                       'Blank, zero, and native unit codes remain distinct. No missing values were inferred.'}}
    if legacy:
        definitions[VARIABLE]['notes'] += (' Blank native unit IDs have no lookup; the two derived unit fields are null.')
        definitions[PUBLISHED_DATE] = dict(source_name='INCIDENT_DATE', source_member=members['NIBRS_incident.csv'],
                                          definition='Unchanged DD-MON-YY text. ISO period fields use the native DATA_YEAR '
                                                     'after checking that its last two digits match the date suffix.')
    save_json(dictionary, definitions)
    outputs = {part.name: fingerprint(part, secrets) for part in (*parts, dictionary)}
    receipt = dict(format=FORMAT, pyarrow_version=PYARROW_VERSION, input_sha256=entry['sha256'],
                   state=state, reporting_year=release, reconstructed_fields=NATIVE, records=records,
                   source_order_preserved=True, full_row_readback_equal=True, reporting_agencies=len(agencies),
                   date_bounds=[earliest, latest] if records else [], member_paths=members, csv_headers=headers,
                   archive_checks={name: entry[name] for name in ARCHIVE_CHECKS}, programs=programs, outputs=outputs, **counts)
    if legacy:
        receipt['legacy_layout'] = dict(incident_date_as_published=PUBLISHED_DATE,
                                        nullable_lookup_fields=list(UNIT_CONTEXT), missing_unit_lookup=missing_unit_lookup)
    save_json(directory / CHECKS, receipt)
    return receipt


def candidate_add(files, base, source, target, source_root, secrets, *, identity=None):
    """Register one byte-identical candidate and reject duplicate destinations."""
    require(str(target) not in files, f'Duplicate candidate target: {target}')
    verified = identity if identity is not None else fingerprint(source, secrets)
    files[str(target)] = dict(verified, origin=source_root, path=source.relative_to(base).as_posix())


def make_plan(repository, acquisition, output, label):
    """Validate broker provenance and prepare complete candidates outside the checkout."""
    row, snapshot = snapshot_paths(repository, label)
    require(shutil.disk_usage(output.parent).free > DISK_RESERVE, 'Private disk reserve reached')
    require(arrow.__version__ == PYARROW_VERSION, 'Unpinned PyArrow version')
    require(JOB_NAME.fullmatch(acquisition.name), 'Unexpected acquisition job name')
    secrets = env_secrets()
    batch = safe_json(acquisition, 'batch.json', secrets)
    require(batch['inventory'] == str(INVENTORY) and digest(repository / INVENTORY) == batch['inventory_sha256'],
            'Acquisition inventory mismatch')
    entries = batch['staged_not_published']
    selected = batch['selected_keys']
    inventory, inventory_hash = load_choices(repository, selected, False)
    require(inventory_hash == batch['inventory_sha256'], 'Acquisition inventory mismatch')
    approved = {item['object_key']: item for item in inventory}
    keys = [entry['object_key'] for entry in entries]
    require(bool(keys) and len(set(selected)) == len(selected) and keys == selected[:len(keys)]
            and all(KEY.fullmatch(key) and key in approved for key in selected), 'Unexpected incident selection')
    require(len(keys) == len(selected) or bool(batch['failures']), 'Incomplete acquisition without a failure receipt')
    require(batch['staged_bytes'] == sum(item['size_bytes'] for item in entries), 'Acquisition byte total mismatch')
    terms = {name: digest(repository / name) for name in (*TERMS, str(FINDINGS))}
    programs = program_hashes(repository)
    row_target = row.relative_to(repository)
    output.mkdir(mode=0o700, exist_ok=False)
    evidence_target = RECORDS / 'incident-batches' / acquisition.name
    files = {}
    rows = {}
    evidence = [Path('batch.json'), *robots_evidence(acquisition, selected, secrets)]
    for entry in entries:
        key = entry['object_key']
        release, state = KEY.fullmatch(key).groups()
        name = Path(key).name
        address = f'https://{BROKER_HOST}{BROKER_PATH}?' + urlencode({'key': key})
        # The broker replaces the selector's unknown size with the measured object size.
        require(all(entry[field] == value for field, value in approved[key].items()
                    if field != 'size_bytes' or value is not None) and
                entry['product'] == PRODUCT and entry['authority'] == 'Q-040' and entry['jurisdiction'] == state and
                entry['reporting_year_selector_label'] == int(release) and entry['original_filename'] == name and
                entry['unsigned_broker_request'] == address and entry['signed_query'] == QUERY_LABEL and
                entry['inventory_sha256'] == batch['inventory_sha256'] and entry['source_terms_record'] == str(FINDINGS) and
                entry['citation'] == CITE and entry['release_date_is_not_storage_last_modified'],
                f'Incident inventory/provenance mismatch: {name}')
        original_relative = Path('originals') / key
        require(entry['path'] == original_relative.as_posix(), f'Original path mismatch: {name}')
        stage_sidecar = original_relative.with_suffix('.json')
        require(safe_json(acquisition, stage_sidecar, secrets) == entry, f'Staged sidecar mismatch: {name}')
        receipt_dir = Path('receipts') / Path(key).with_suffix('')
        transfer = broker_records(acquisition, receipt_dir, entry, key, secrets)
        evidence.extend((stage_sidecar, *(receipt_dir / receipt for receipt in RECEIPTS)))
        original = child(acquisition, original_relative)
        identity = check_archive(original, entry, secrets)
        candidate_add(files, acquisition, original, row_target / name, 'acquisition', secrets, identity=identity)
        sidecar = dict(source_row=46, source_name='FBI Crime Data Explorer', source_address=address,
                       request={'method': 'GET', 'key': key, 'destination_host': DESTINATION_HOST,
                                'destination_path': '/' + key, 'query': QUERY_LABEL},
                       retrieved_utc=transfer['completed_utc'], file_name=name, file_bytes=identity['bytes'],
                       sha256=identity['sha256'], release=release, status_in_source='not stated', terms_file=terms,
                       terms_acceptance='No agreement accepted; Q-040', native_geography='reporting agency',
                       native_time_step='incident and reporting month', coverage_start=release, coverage_end=release,
                       snapshot=label, collector=f'{COLLECTOR.as_posix()}; acquisition job {acquisition.name}',
                       manual_steps='None', notes=CITE + '. No FBI endorsement. Reporting labels are not publication dates.',
                       provenance=(evidence_target / receipt_dir).as_posix())
        sidecar_path = output / f'{name}.sidecar.json'
        save_json(sidecar_path, sidecar)
        candidate_add(files, output, sidecar_path, row_target / sidecar_path.name, 'output', secrets)
        directory = output / original.stem
        receipt = derive_archive(original, entry, directory, programs, secrets)
        for derived, fingerprint_value in receipt['outputs'].items():
            candidate_add(files, output, directory / derived, row_target / original.stem / derived, 'output',
                          secrets, identity=fingerprint_value)
        candidate_add(files, output, directory / CHECKS, row_target / original.stem / CHECKS, 'output', secrets)
        rows[name] = {'records': receipt['records'], 'date_bounds': receipt['date_bounds'],
                      'reporting_agencies': receipt['reporting_agencies'], 'quantity_storage': receipt['quantity_storage'],
                      'drug_member': receipt['member_paths'][MEMBER]}
        print(f"Verified {name}: {identity['bytes']:,} original bytes, {receipt['records']:,} native drug rows", flush=True)
    for relative in evidence:
        source = child(acquisition, relative)
        candidate_add(files, acquisition, source, evidence_target / relative, 'acquisition', secrets)
    additions = {str(Path(target).relative_to(row_target)): identity['sha256'] for target, identity in files.items()
                 if Path(target).is_relative_to(row_target)}
    plan = dict(format=FORMAT, snapshot=label, row=ROW, acquisition_job=acquisition.name, programs=programs,
                base_row_manifest_sha256=digest(row / MANIFEST), base_snapshot_manifest_sha256=digest(snapshot / MANIFEST),
                row_manifest_additions=additions, files=files, checked_originals=rows,
                staged_original_bytes=batch['staged_bytes'], records=sum(row['records'] for row in rows.values()),
                acquisition_failures=batch['failures'], unprocessed_selected_keys=selected[len(keys):])
    verify_plan(repository, acquisition, output, plan, secrets, verified=files)
    save_json(output / PLAN, plan)


def verify_plan(repository, acquisition, output, plan, secrets, *, verified=None):
    """Preflight files and proposed manifest entries. Independently rehash on --verify-only."""
    row, snapshot = snapshot_paths(repository, plan['snapshot'])
    require(plan['format'] == FORMAT and plan['row'] == ROW and plan['acquisition_job'] == acquisition.name and
            plan['programs'] == program_hashes(repository), 'Candidate implementation or acquisition mismatch')
    row_target = row.relative_to(repository)
    row_files = read_json(row / MANIFEST)['files']
    snapshot_files = read_json(snapshot / MANIFEST)['files']
    records_target = RECORDS / 'incident-batches' / acquisition.name
    roots = {'acquisition': acquisition, 'output': output}
    additions = {}
    for name, record in plan['files'].items():
        target = Path(name)
        destination = repository / target
        require(not target.is_absolute() and '..' not in target.parts and destination.resolve() == destination and
                (target.is_relative_to(row_target) or target.is_relative_to(records_target)), 'Unsafe integration target')
        source = child(roots[record['origin']], record['path'])
        expected = {field: record[field] for field in ('bytes', 'sha256')}
        if verified is None:
            require(fingerprint(source, secrets) == expected, f'Candidate changed: {source.name}')
        require(not destination.exists() or digest(destination) == expected['sha256'], f'Existing destination differs: {name}')
        if target.is_relative_to(row_target):
            relative = str(target.relative_to(row_target))
            checksum = expected['sha256']
            require(row_files.get(relative, checksum) == snapshot_files.get(f'{ROW}/{relative}', checksum) == checksum,
                    f'Conflicting manifest entry: {relative}')
            additions[relative] = checksum
    require(additions == plan['row_manifest_additions'], 'Manifest patch differs from file map')
    records = 0
    original_bytes = 0
    for name, summary in plan['checked_originals'].items():
        directory = Path(name).stem
        check = safe_json(output, Path(directory) / CHECKS, secrets)
        sidecar = safe_json(output, f'{name}.sidecar.json', secrets)
        require(check['format'] == FORMAT and check['programs'] == plan['programs'] and
                check['reconstructed_fields'] == list(NATIVE) and check['source_order_preserved'] and
                check['full_row_readback_equal'] and check['records'] == summary['records'] and
                check['input_sha256'] == sidecar['sha256'] == additions[name] and
                sidecar['release'] == check['reporting_year'], f'Invalid native validation receipt: {name}')
        if tuple(check['csv_headers'][check['member_paths'][MEMBER]]) == LEGACY_HEADERS[MEMBER]:
            legacy = check['legacy_layout']
            require(legacy['incident_date_as_published'] == PUBLISHED_DATE and
                    legacy['nullable_lookup_fields'] == list(UNIT_CONTEXT) and
                    sum(check['unit_codes'].values()) == sum(check['unit_names'].values()) ==
                    check['records'] - legacy['missing_unit_lookup'], f'Legacy context checks do not reconcile: {name}')
        require(all(digest(repository / path) == checksum for path, checksum in sidecar['terms_file'].items()),
                f'Underlying terms evidence changed: {name}')
        require(sidecar['file_bytes'] == plan['files'][str(row_target / name)]['bytes'], f'Archive size mismatch: {name}')
        for filename, identity in check['outputs'].items():
            artifact = plan['files'][str(row_target / directory / filename)]
            require(all(artifact[field] == identity[field] for field in ('sha256', 'bytes')),
                    f'Derived artifact identity mismatch: {name}')
        records += check['records']
        original_bytes += sidecar['file_bytes']
    require(records == plan['records'] and original_bytes == plan['staged_original_bytes'], 'Batch totals do not reconcile')
    print(f'Preflight: {len(plan["files"])} files, {len(additions)} row manifest additions, {records:,} drug rows.', flush=True)


def main():
    """Constrain creation to the current private job workspace."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('acquisition', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--snapshot', default='first-2025-12')
    parser.add_argument('--verify-only', action='store_true')
    arguments = parser.parse_args()
    repository = arguments.repository.resolve(strict=True)
    acquisition = arguments.acquisition.resolve(strict=True)
    output = arguments.output.resolve()
    if arguments.verify_only:
        secrets = env_secrets()
        verify_plan(repository, acquisition, output, safe_json(output, PLAN, secrets), secrets)
        return
    cwd = Path.cwd()
    require(cwd in output.parents and not output.is_relative_to(repository) and not output.is_relative_to(acquisition),
            'Output must be a fresh directory within the current private job workspace')
    make_plan(repository, acquisition, output, arguments.snapshot)


if __name__ == '__main__':
    main()
