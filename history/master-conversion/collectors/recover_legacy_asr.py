"""Offline, private recovery of an official national FBI Arrest Master File batch."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import shutil
import sys
from time import monotonic
from urllib.parse import urlsplit
import zipfile

SNAPSHOT = 'first-2025-12'
ROW = Path('snapshots') / SNAPSHOT / 'row_46'
CONTROL = Path('collection_records/fbi-crime')
HELP = 'asr-help.zip'
INPUT = 'input-checks.json'
PLAN = 'integration-plan.json'
COVERAGE = 'coverage.json'
RECEIPT_EXTENSION = '.sidecar.json'
DATA_DICTIONARY = 'variable-dictionary.json'
MIN_FREE = 5_000_000_000
YEAR_RANGE = range(2018, 2021)
PROGRAM_NAMES = ('fbi_broker_batch.py', 'derive_fbi_arrest.py', 'fbi_arrest_layout.py', 'derive_fbi_arrest_wide.py')


def load(path):
    """Read saved JSON without changing the original evidence."""
    return json.loads(path.read_bytes())


def atomic_json(path, payload):
    """Publish a complete private receipt atomically."""
    temporary = path.with_suffix('.writing')
    wide.save_json(temporary, payload)
    temporary.replace(path)


def fingerprint(path):
    """Record the exact output fingerprint for coordinator preflight."""
    return {'bytes': path.stat().st_size, 'sha256': wide.sha256(path)}


def configure(year):
    """Bind the historical byte layout without editing the established parser."""
    import fbi_arrest_legacy_layout
    fbi_arrest_legacy_layout.configure(year)


def public_evidence(path, fields):
    """Check exact metadata bytes and reject saved signed URLs before any copy."""
    payload = path.read_bytes()
    wide.require(not broker.SECRET_MARKERS.search(payload), 'Credential marker in input evidence')
    if fields:
        data = json.loads(payload)
        if 'signed_query' in data:
            wide.require(data['signed_query'] == broker.QUERY_LABEL, 'Unexpected signed query field')
        return data
    return payload


def preflight(repository, batch_dir, year, output):
    """Match inventory, old access receipts, whole original, and registered layout."""
    key = f'master_files/asr/asr-{year}.zip'
    choices, inventory_hash = broker.load_choices(repository, [key], False)
    original = batch_dir / 'originals' / key
    entry = public_evidence(original.with_suffix('.json'), True)
    batch = public_evidence(batch_dir / 'batch.json', True)
    wide.require(batch['inventory_sha256'] == entry['inventory_sha256'] == inventory_hash, 'Inventory digest mismatch')
    wide.require(entry in batch['staged_not_published'] and not batch['failures'], 'Batch receipt mismatch')
    wide.require(key in batch['selected_keys'] and entry['path'] == f'originals/{key}', 'Receipt archive path mismatch')
    wide.require(all(entry[name] == value for name, value in choices[0].items() if name != 'size_bytes'), 'Selector mismatch')
    wide.require(entry['authority'] == 'Q-040' and entry['storage_state'] == 'private_staged_not_published', 'Staging or authority mismatch')
    receipt_dir = batch_dir / 'receipts'
    product_receipts = Path(key).with_suffix('')
    for filename, status in (('broker.json', 200), ('size.json', 206), ('transfer.json', 200)):
        data = public_evidence(receipt_dir / product_receipts / filename, True)
        wide.require(data['method'] == 'GET' and data['http_status'] == status, 'Access receipt status mismatch')
        wide.require(data['destination_host'] == entry['destination_host'] == broker.DESTINATION_HOST, 'Destination host mismatch')
        wide.require(data['destination_path'] == entry['destination_path'] == '/' + key, 'Destination path mismatch')
        wide.require(data['signed_query'] == broker.QUERY_LABEL, 'Missing withheld-query label')
        if filename == 'broker.json':
            wide.require(data['unsigned_broker_request'] == entry['unsigned_broker_request'], 'Broker receipt mismatch')
            began = datetime.fromisoformat(data['request_start_utc'])
        elif filename == 'size.json':
            wide.require(data['object_bytes'] == entry['size_bytes'] and data['headers']['Content-Range'] == f'bytes 0-0/{entry["size_bytes"]}', 'Size receipt mismatch')
            ranged = datetime.fromisoformat(data['request_start_utc'])
        else:
            transfer = data
    wide.require(began < ranged < datetime.fromisoformat(transfer['request_start_utc']) < datetime.fromisoformat(transfer['completed_utc']), 'Transfer chronology mismatch')
    wide.require(transfer['request_start_utc'] == entry['publisher_retrieval_start_utc'] and transfer['completed_utc'] == entry['publisher_retrieval_complete_utc'], 'Retrieval timestamps mismatch')
    wide.require(transfer['headers'].get('Last-Modified') == entry['storage_last_modified_not_release'], 'Storage header mismatch')
    wide.require(transfer['headers']['Content-Length'] == str(transfer['bytes']), 'Transfer header size mismatch')
    original_fingerprint = fingerprint(original)
    wide.require(original_fingerprint['bytes'] == transfer['bytes'] == entry['size_bytes'], 'Original size mismatch')
    wide.require(original_fingerprint['sha256'] == transfer['sha256'] == entry['sha256'], 'Original digest mismatch')
    evidence = list((receipt_dir / product_receipts).glob('*.json'))
    for host, action in ((broker.BROKER_HOST, broker.BROKER_PATH), (broker.DESTINATION_HOST, '/' + key)):
        metadata = receipt_dir / f'{host}-robots.json'
        body = metadata.with_suffix('.body')
        receipt = public_evidence(metadata, True)
        public_evidence(body, False)
        wide.require(urlsplit(receipt['public_address']).netloc == host and action in receipt['checked_paths'], 'Robots scope mismatch')
        wide.require(receipt['rules_authority'] == 'Q-002' and receipt['result'] in ('no_robots_rule_for_checked_paths', 'allowed'), 'Robots receipt lacks authorization')
        wide.require(fingerprint(body) == {'bytes': receipt['response_bytes'], 'sha256': receipt['response_sha256']}, 'Robots response mismatch')
        evidence.extend((metadata, body))
    source = repository / ROW
    metadata = source / (HELP + RECEIPT_EXTENSION)
    manifest = load(source / 'manifest.json')['files']
    snapshot = load(source.parent / 'manifest.json')['files']
    wide.require(snapshot['row_46/manifest.json'] == wide.sha256(source / 'manifest.json'), 'Row manifest hash mismatch')
    help_sidecar = load(metadata)
    for name in (HELP, metadata.name):
        wide.require(wide.sha256(source / name) == manifest[name] == snapshot[f'row_46/{name}'], 'Registered layout fingerprint mismatch')
    wide.require(fingerprint(source / HELP) == {'bytes': help_sidecar['file_bytes'], 'sha256': help_sidecar['sha256']}, 'Layout sidecar mismatch')
    for path, expected in help_sidecar['terms_file'].items():
        wide.require(wide.sha256(repository / path) == expected, 'Terms evidence hash mismatch')
    with zipfile.ZipFile(source / HELP) as layouts:
        wide.require(layouts.testzip() is None, 'Layout CRC failure')
        wide.require(all(spec[2] in layouts.namelist() for spec in wide.MEMBERS.values()), 'Missing layout documents')
    programs = {name: wide.sha256(repository / 'collectors' / name) for name in PROGRAM_NAMES}
    programs[Path(__file__).name] = wide.sha256(Path(__file__))
    adapter = Path(__file__).with_name("fbi_arrest_legacy_layout.py")
    programs[adapter.name] = wide.sha256(adapter)
    prior = {path.relative_to(batch_dir).as_posix(): fingerprint(path) for path in evidence + [batch_dir / 'batch.json', original.with_suffix('.json')]}
    provenance = {
        'archive': original_fingerprint,
        'original_entry': entry,
        'layout': {**fingerprint(source / HELP), 'sidecar_sha256': wide.sha256(metadata), 'source_address': help_sidecar['source_address']},
        'access_evidence': prior,
        'programs': programs,
    }
    # Reuse the saved ZIP CRC/credential check if input and code fingerprints are identical.
    if (output / INPUT).exists():
        saved = load(output / INPUT)
        checks = saved['zip_checks']
        wide.require(saved == {**provenance, 'zip_checks': checks}, 'Input or code changed; use a fresh output directory')
    else:
        # The acquisition checked these compressed bytes; the archived SHA-256 above binds that receipt.
        checks = {name: entry[name] for name in ('members_crc_verified', 'member_credential_pattern_scan', 'uncompressed_bytes')}
        wide.require(checks['members_crc_verified'] == 4 and checks['member_credential_pattern_scan'] == 'passed', 'Prior staging checks are incomplete')
        with zipfile.ZipFile(original) as staged:
            wide.require(sum(info.file_size for info in staged.infolist()) == checks['uncompressed_bytes'], 'Uncompressed size mismatch')
        atomic_json(output / INPUT, {**provenance, 'zip_checks': checks})
    return original, help_sidecar, provenance


def process_member(archive, info, inputs, output):
    """Build one Parquet file for a member and verify every reconstructed source line."""
    member = info.filename
    from fbi_arrest_legacy_layout import EXPECTED_LONG
    width = wide.MEMBERS[member][1] + 1
    count, remainder = divmod(info.file_size - (EXPECTED_LONG[wide.YEAR] if member == wide.MONTHLY else 0), width)
    wide.require(count > 0 and remainder == 0, f'Unexpected data member length: {member}')
    parent = output / member
    parent.mkdir(parents=True, exist_ok=True)
    folder = parent / f'{1:08d}-{count:08d}'
    table = folder / wide.TABLE
    if folder.is_dir():
        receipt, _ = wide.candidate_record(folder, member, inputs, inputs['programs'], 1, count)
        wide.require(receipt['member_crc32'] == f'{info.CRC:08x}', 'Persisted member CRC mismatch')
        print(f'{member}: retained {count} verified lines', flush=True)
        return receipt
    pending = parent / '.incomplete'
    wide.require(not pending.exists(), f'Inspect interrupted output before resuming: {pending}')
    pending.mkdir()
    temporary = pending / wide.TABLE
    partition = wide.write_partition(archive, member, 1, None, temporary)
    wide.require(partition['end_line'] == count and partition['next_start_line'] is None, f'Incomplete member: {member}')
    verification = wide.verify_partition(archive, member, 1, None, temporary, partition)
    wide.require(temporary.stat().st_size < wide.MAX_ARTIFACT_BYTES, 'Partition exceeds size bound; subdivide by agency headers')
    if member == wide.MONTHLY:
        expected = {f'{month:02d}' for month in range(1, 13)}
        wide.require(set(partition['monthly_header_months']) == expected, 'National monthly labels incomplete')
    receipt = dict(representation=wide.FORMAT, pyarrow=wide.ARROW_VERSION, member=member,
                   native_product=wide.MEMBERS[member][0], layout_member=wide.MEMBERS[member][2],
                   reporting_year=wide.YEAR, source_release=wide.RELEASE, attribution=wide.SOURCE_ATTRIBUTION,
                   inputs=inputs, programs=inputs['programs'], partition=partition, verification=verification,
                   member_crc32=f'{info.CRC:08x}', member_uncompressed_bytes=info.file_size,
                   outputs={wide.TABLE: fingerprint(temporary)})
    atomic_json(pending / wide.OUTPUT_RECEIPT, receipt)
    pending.rename(folder)
    print(f'{member}: reconstructed {count} lines; {table.stat().st_size} Parquet bytes', flush=True)
    return receipt


def main():
    """Run only offline checks and write private outputs for one candidate year."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--batch', type=Path, required=True)
    parser.add_argument('--year', type=int, choices=YEAR_RANGE, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--member', action='append')
    args = parser.parse_args()
    repository, batch, output = args.repository.resolve(), args.batch.resolve(), args.output.resolve()
    workspace = Path.cwd().resolve()
    if workspace.is_relative_to(repository) or not output.is_relative_to(workspace) or output == workspace or output.is_relative_to(batch) or batch.is_relative_to(output):
        parser.error('Output must be separate from the batch and inside a private working directory')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(repository / 'collectors'))
    global wide, broker
    import derive_fbi_arrest_wide as wide
    import fbi_broker_batch as broker
    wide.require(wide.pa.__version__ == wide.ARROW_VERSION, 'Unexpected PyArrow version')
    configure(args.year)
    selected = args.member or list(wide.MEMBERS)
    wide.require(len(selected) == len(set(selected)) and set(selected) <= set(wide.MEMBERS), 'Unknown or duplicate member')
    wide.require(shutil.disk_usage(workspace).free > MIN_FREE, 'Private disk reserve')
    output.mkdir(exist_ok=True)
    started = monotonic()
    original, _, inputs = preflight(repository, batch, args.year, output)
    with zipfile.ZipFile(original) as archive:
        wide.require(len(archive.namelist()) == len(wide.MEMBERS) and set(archive.namelist()) == set(wide.MEMBERS), 'Undocumented ZIP inventory')
        for member in selected:
            process_member(archive, archive.getinfo(member), inputs, output)
    print(f'Validated {len(selected)} member(s) in {monotonic() - started:.1f}s', flush=True)


if __name__ == '__main__':
    main()
