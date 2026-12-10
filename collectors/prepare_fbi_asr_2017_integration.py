"""Prepare a checked, read-only integration map for a fully reconstructed FBI edition."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import recover_fbi_asr_2017 as recovery


ACQUISITION_BASE = "a50dd5e95f260d99bf86290faf6a44ea628c7293"
ACQUISITION_PATH = "collectors/fbi_broker_batch.py"
ACQUISITION_LABEL = f"{ACQUISITION_PATH} at {ACQUISITION_BASE}"


def main():
    """Verify completed candidates and map each exact file to its intended repository path."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--batch', type=Path, required=True)
    parser.add_argument('--year', type=int, choices=recovery.YEAR_RANGE, required=True)
    parser.add_argument('--validated', type=Path, required=True)
    parser.add_argument('--layout-profile', type=Path, required=True)
    args = parser.parse_args()
    repository, batch, validated = args.repository.resolve(), args.batch.resolve(), args.validated.resolve()
    workspace = Path.cwd().resolve()
    if workspace.is_relative_to(repository) or not validated.is_relative_to(workspace) or validated == workspace or validated.is_relative_to(batch) or batch.is_relative_to(validated):
        parser.error('Validated output must be separate from the batch and inside a private working directory')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(repository / 'collectors'))
    import derive_fbi_arrest_wide as wide
    import fbi_broker_batch as broker
    recovery.wide, recovery.broker = wide, broker
    recovery.configure(args.year)
    from fbi_arrest_2017_layout import EXPECTED_LONG, EXTENDED
    wide.require((validated / recovery.INPUT).is_file(), 'Offline validation must run first')
    original, help_sidecar, inputs = recovery.preflight(repository, batch, args.year, validated)
    import hashlib
    committed = subprocess.check_output(['git', '-C', str(repository), 'show', f'{ACQUISITION_BASE}:{ACQUISITION_PATH}'])
    wide.require(hashlib.sha256(committed).hexdigest() == inputs['programs'][Path(ACQUISITION_PATH).name],
                 'Saved collector identity differs from acquisition base')
    entry = inputs['original_entry']
    native_profile = recovery.load(args.layout_profile)
    row = recovery.ROW
    release_folder = row / f'arrest-{args.year}'
    access_folder = recovery.CONTROL / f'asr-{args.year}-staging'
    additions = {}
    rel = recovery.fingerprint
    existing_row_index = recovery.load(repository / row / 'manifest.json')['files']

    def register(path, destination):
        """Allow identical existing destinations but never plan to overwrite new bytes."""
        destination_name = destination.as_posix()
        fingerprint = rel(path)
        target = repository / destination
        wide.require(destination_name not in additions, f'Duplicate destination: {destination}')
        if target.exists():
            wide.require(rel(target) == fingerprint, f'Repository destination differs: {destination}')
        if destination.is_relative_to(row):
            indexed = existing_row_index.get(destination.relative_to(row).as_posix())
            if indexed is not None:
                wide.require(indexed == fingerprint['sha256'], f'Existing row manifest entry differs: {destination}')
            wide.require(fingerprint['bytes'] < 100_000_000, f'Git-size bound exceeded: {destination}')
        additions[destination_name] = {'private_file': path.resolve().relative_to(workspace).as_posix(), **fingerprint}

    members = {}
    with zipfile.ZipFile(original) as archive:
        wide.require(len(archive.namelist()) == len(wide.MEMBERS) and set(archive.namelist()) == set(wide.MEMBERS), 'Unexpected ZIP member inventory')
        for member, (_, width, _) in wide.MEMBERS.items():
            info = archive.getinfo(member)
            count, remainder = divmod(info.file_size - (EXPECTED_LONG[args.year] if member == wide.MONTHLY else 0), width + 1)
            wide.require(count > 0 and remainder == 0, f'Unexpected member byte length: {member}')
            folder = validated / member / f'{1:08d}-{count:08d}'
            receipt, proofs = wide.candidate_record(folder, member, inputs, inputs['programs'], 1, count)
            partition = receipt['partition']
            wide.require(partition['end_line'] == count and partition['next_start_line'] is None, f'Incomplete member: {member}')
            wide.require(sum(partition['record_types'].values()) == count and partition['record_types']['agency_header'] == partition['block_count'], f'Native count mismatch: {member}')
            wide.require(receipt['member_crc32'] == f'{info.CRC:08x}' and receipt['member_uncompressed_bytes'] == info.file_size, f'ZIP central directory mismatch: {member}')
            wide.require(receipt['reporting_year'] == args.year and receipt['layout_member'] == wide.MEMBERS[member][2], f'Release or layout provenance mismatch: {member}')
            shape = native_profile[member]
            wide.require(sum(shape['lengths'].values()) == count and shape['bytes'] == info.file_size
                         and shape['crc32'] == receipt['member_crc32'] and shape['year_labels'] == {'17': count}
                         and not shape['non_ascii_records']
                         and shape['lengths'].get(f'{width + 1}:LF', 0) == partition['widened_monthly_records'],
                         'Independent native shape profile mismatch')
            for name in proofs:
                register(folder / name, release_folder / member / folder.name / name)
            members[member] = {'native_product': receipt['native_product'], 'native_lines': count,
                               'uncompressed_bytes': info.file_size, 'crc32': receipt['member_crc32'],
                               'reconstructed_sha256': receipt['verification']['reconstructed_sha256'],
                               'record_types': partition['record_types'], 'monthly_header_months': partition['monthly_header_months'],
                               'distinct_state_ori': partition['distinct_state_ori'], 'native_state_codes': partition['observed_state_codes'],
                               'reporting_qualified_by_record_type': partition['qualified_numeric_families'],
                               'declared_minus_populated_arrest_slots': partition['declared_minus_populated'],
                               'source_numeric_suppression_markers': partition['source_numeric_suppression_markers'],
                               'native_numeric_encoding_exceptions': partition['native_numeric_encoding_exceptions'],
                               'monthly_slot_encodings': partition['monthly_slot_encodings'],
                               'widened_monthly_records': partition['widened_monthly_records']}
    metadata = validated / 'metadata'
    metadata.mkdir(exist_ok=True)
    native_dictionary = wide.original_layout.dictionary()
    fields = native_dictionary['fields_by_layout_and_record_type']['monthly']['offense_detail']
    for field in fields:
        if field['variable'] == 'occurrences':
            field['definition'] = 'Publisher-designated count of non-zero arrest and counter groups. Physical slots are preserved separately. Do not use this number as a loop bound.'
    native_dictionary['offense_codes']['published_text'] = (
        'Stored unaltered. Native three-byte offense text includes zero padding and trailing spaces. '
        'No code crosswalk or recoding is applied.'
    )
    native_dictionary['legacy_monthly_extension'] = {
        'column': EXTENDED, 'start': 13, 'end': 14, 'observed_text': '99',
        'only_on': ['monthly_header_extended', 'offense_detail_extended'],
        'interpretation': 'Unresolved native two-byte span; division is inapplicable for these records. Fields after the span shift one position right. The preceding state, ORI and population group retain their native offsets.',
    }
    wide_dictionary = wide.wide_dictionary()
    wide_dictionary['nulls'] = 'Only columns inapplicable to the record type and absent monthly-header links are null. The one-byte division is null on extended records; the two source bytes are in extended_monthly_geography_bytes. Native whitespace is retained.'
    wide_dictionary['representation_extensions'] = native_dictionary['legacy_monthly_extension']
    wide_dictionary['physical_monthly_slots']['long_projection'] = 'Byte offset 24 normally, or 25 on offense_detail_extended. Keep the entire payload. Only nominal arrays passing the documented slot shape have a validated slot projection. Nonstandard arrays remain native bytes; do not assign them count or suppression meanings.'
    wide_dictionary['numeric_units'] = 'Native text is unaltered. Non-decimal exceptions are profiled in coverage.json; no suppression or numeric conversion is inferred.'
    coverage = {
        'reporting_year': args.year, 'exact_original_publication_date': entry['exact_original_publication_date'],
        'publisher_retrieval_utc': entry['publisher_retrieval_complete_utc'], 'geography': 'reporting agency; no county attribution',
        'calendar_scope': 'Summary dates are reporting-year labels, not exact participation intervals. Monthly labels are the native data months.',
        'source_numeric_suppression': 'No marker was identified as documented suppression. Unresolved non-decimal native numeric encodings and nonstandard monthly payloads are preserved exactly. No values were inferred, converted or filled.',
        'scope': 'Four separate products; their records overlap. Do not sum or substitute them.',
        'source': wide.SOURCE_ATTRIBUTION, 'members': members,
        'total_source_lines': sum(member['native_lines'] for member in members.values()),
    }
    for filename, payload in ((recovery.DATA_DICTIONARY, native_dictionary), (wide.WIDE_DICTIONARY, wide_dictionary), (recovery.COVERAGE, coverage)):
        path = metadata / filename
        recovery.atomic_json(path, payload)
        register(path, release_folder / filename)
    overlay = validated / 'original-and-access'
    overlay.mkdir(exist_ok=True)
    staged_original = overlay / original.name
    if not staged_original.exists():
        temporary = staged_original.with_suffix('.copying')
        shutil.copyfile(original, temporary)
        temporary.replace(staged_original)
    wide.require(rel(staged_original) == inputs['archive'], 'Private integration copy did not match prior original')
    register(staged_original, row / original.name)
    for relative, expected in inputs['access_evidence'].items():
        origin = batch / relative
        target = overlay / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, target)
        wide.require(rel(target) == expected, f'Private integration evidence mismatch: {relative}')
        register(target, access_folder / relative)
    sidecar = metadata / (original.name + recovery.RECEIPT_EXTENSION)
    recovery.atomic_json(sidecar, {
        'source_row': 46, 'source_name': 'FBI Crime Data Explorer', 'source_address': entry['unsigned_broker_request'],
        'request': {'method': 'GET', 'key': entry['object_key'], 'destination_host': entry['destination_host'],
                    'destination_path': entry['destination_path'], 'query': broker.QUERY_LABEL},
        'retrieved_utc': entry['publisher_retrieval_complete_utc'], 'file_name': original.name, 'file_bytes': inputs['archive']['bytes'],
        'sha256': inputs['archive']['sha256'], 'release': str(args.year), 'status_in_source': 'not stated',
        'terms_file': help_sidecar['terms_file'], 'terms_acceptance': 'No agreement accepted; Q-040',
        'native_geography': 'reporting agency', 'native_time_step': 'monthly and summarized', 'coverage_start': str(args.year),
        'coverage_end': str(args.year), 'snapshot': recovery.SNAPSHOT, 'collector': ACQUISITION_LABEL, 'manual_steps': 'None',
        'notes': wide.SOURCE_ATTRIBUTION + ' Reporting labels are not publication dates. Storage Last-Modified is not a release date.',
        'provenance': (access_folder / 'receipts' / Path(entry['object_key']).with_suffix('')).as_posix(),
    })
    register(sidecar, row / sidecar.name)
    register(validated / recovery.INPUT, access_folder / recovery.INPUT)
    register(args.layout_profile, access_folder / 'native-layout-profile.json')
    register(Path(__file__).with_name('profile_fbi_asr_2017.py'), access_folder / 'profile_fbi_asr_2017.py')
    for program in (Path(recovery.__file__), Path(__file__), Path(__file__).with_name("fbi_arrest_2017_layout.py")):
        register(program, Path('collectors') / program.name)
    # Parquet native strings reconstruct credential-scanned ZIP bytes. Also scan generated JSON and compressed output bytes.
    for item in additions.values():
        path = workspace / item['private_file']
        if path.suffix != '.zip':
            wide.require(not broker.SECRET_MARKERS.search(path.read_bytes()), f'Credential marker in candidate: {path.name}')
    plan = {'source_row': 46, 'snapshot': recovery.SNAPSHOT, 'reporting_year': args.year,
            'state': 'locally_checked_not_published', 'files': additions,
            'base_commit': ACQUISITION_BASE, 'acquisition_program': ACQUISITION_PATH,
            'row_manifest_additions': {str(Path(destination).relative_to(row)): proof['sha256'] for destination, proof in additions.items() if Path(destination).is_relative_to(row)},
            'validation': {'local_only': True, 'zip_members_crc_verified': len(members), 'record_lines_reconstructed': coverage['total_source_lines'], 'credential_scan': 'passed'}}
    recovery.atomic_json(validated / recovery.PLAN, plan)
    wide.require(not broker.SECRET_MARKERS.search((validated / recovery.PLAN).read_bytes()), 'Credential marker in integration map')
    print(json.dumps({'planned_files': len(additions), 'row_manifest_additions': len(plan['row_manifest_additions']),
                      'bytes': sum(item['bytes'] for item in additions.values()), 'native_lines': coverage['total_source_lines'],
                      'parts': {name: member['native_lines'] for name, member in members.items()}}, indent=2))


if __name__ == '__main__':
    main()
