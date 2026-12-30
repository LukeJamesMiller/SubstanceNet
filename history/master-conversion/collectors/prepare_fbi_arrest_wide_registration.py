"""Preflight an FBI ASR wide batch and write a private manifest patch; do not install it."""
import argparse
from collections import Counter
import json
from pathlib import Path

from derive_fbi_arrest_wide import (
    DATA_ARCHIVE, FORMAT, INDEX, MEMBERS, OUTPUT_RECEIPT, PLAN, PROGRAMS, TABLE,
    WIDE_DICTIONARY, candidate_record, registered_state, require, save_json, sha256,
)
from fbi_arrest_layout import LAYOUT_ARCHIVE

MANIFEST = 'manifest.json'
PATCH = 'manifest-additions.json'
NATIONAL_COUNTERS = ('record_types', 'offense_codes', 'monthly_header_months', 'declared_minus_populated')
SIZE_LIMIT = 90_000_000


def read_json(path):
    """Read the metadata file without altering it."""
    return json.loads(path.read_bytes())


def check_file(path, expected):
    """Reject mismatched or oversized artifacts and symbolic links."""
    require(path.is_file() and not path.is_symlink(), f'Missing or symbolic file: {path}')
    require(path.stat().st_size == expected['bytes'] < SIZE_LIMIT and sha256(path) == expected['sha256'],
            f'Invalid size or digest: {path}')


def combined_counts(path, counters):
    """Accumulate only structural counts, not arrest observations."""
    receipt = read_json(path)
    part = receipt['partition']
    member = receipt['member']
    for name in NATIONAL_COUNTERS:
        counters[member][name].update(part.get(name, {}))
    return receipt


def build_patch(source, batch):
    """Bind candidates and unchanged pilot partitions to current source indexes."""
    row_manifest = source / MANIFEST
    snapshot_manifest = source.parent / MANIFEST
    row_files = read_json(row_manifest)['files']
    snapshot_files = read_json(snapshot_manifest)['files']
    plan = read_json(batch / PLAN)
    cursors, totals, existing = registered_state(source)
    require(plan['representation'] == FORMAT and plan['destination_within_row'] == INDEX
            and plan['registered_receipts'] == existing, 'Registered baseline changed since the batch')
    programs = {name: sha256(path) for name, path in PROGRAMS.items()}
    require(plan['programs'] == programs, 'Parser or layout transcription changed')
    profiles = read_json(source / INDEX / 'coverage.json')['members']
    checked_counts = {member: {name: Counter() for name in NATIONAL_COUNTERS} for member in MEMBERS}
    transfers = []
    archive_inputs = None
    baseline = cursors.copy()
    for entry in existing:
        receipt_path = source / entry['path']
        receipt = combined_counts(receipt_path, checked_counts)
        archive_inputs = receipt['inputs'] if archive_inputs is None else archive_inputs
        require(receipt['inputs'] == archive_inputs, 'Existing receipts disagree on originals')
        require(receipt['verification']['byte_equal'], 'Existing receipt is not verified')
        for name, expected in receipt['outputs'].items():
            local = source / INDEX / name if name == 'variable-dictionary.json' else receipt_path.parent / name
            relative = local.relative_to(source).as_posix()
            require(row_files[relative] == snapshot_files[f'{source.name}/{relative}'] == expected['sha256'],
                    f'Existing output index mismatch: {relative}')
            check_file(local, expected)
    require(archive_inputs is not None, 'No previously verified archive provenance to match')
    for name in (DATA_ARCHIVE, LAYOUT_ARCHIVE):
        expected = archive_inputs[name]
        sidecar = f'{name}.sidecar.json'
        require(row_files[name] == snapshot_files[f'{source.name}/{name}'] == expected['sha256']
                and row_files[sidecar] == snapshot_files[f'{source.name}/{sidecar}'] == expected['sidecar_sha256'],
                'Original provenance mismatch')
    for entry in plan['candidates']:
        relative = Path(entry['path'])
        require(len(relative.parts) == 2 and relative.parts[0] in MEMBERS and '..' not in relative.parts,
                'Unexpected candidate path')
        member = relative.parts[0]
        directory = batch / relative
        require(not directory.is_symlink() and not directory.parent.is_symlink(), 'Symbolic candidate directory')
        receipt, fingerprints = candidate_record(directory, member, archive_inputs, programs, cursors[member], totals[member])
        require(fingerprints == entry['files'] and set(fingerprints) == {TABLE, OUTPUT_RECEIPT}, 'Candidate plan fingerprint mismatch')
        cursors[member] = receipt['partition']['end_line'] + 1
        combined_counts(directory / OUTPUT_RECEIPT, checked_counts)
        for name, fingerprint in fingerprints.items():
            original = directory / name
            require(not original.is_symlink(), 'Symbolic candidate file')
            destination = (Path(INDEX) / relative / name).as_posix()
            transfers.append(dict(fingerprint, candidate=original.relative_to(batch).as_posix(), row_path=destination))
    dictionary = plan['dictionary']
    require(dictionary['path'] == WIDE_DICTIONARY, 'Unexpected wide dictionary path')
    dictionary_path = batch / WIDE_DICTIONARY
    dictionary_fingerprint = {'sha256': dictionary['sha256'], 'bytes': dictionary_path.stat().st_size}
    check_file(dictionary_path, dictionary_fingerprint)
    transfers.append(dict(dictionary_fingerprint, candidate=WIDE_DICTIONARY, row_path=f'{INDEX}/{WIDE_DICTIONARY}'))
    require(len({entry['row_path'] for entry in transfers}) == len(transfers), 'Duplicate destination')
    for entry in transfers:
        relative = entry['row_path']
        require(not (source / relative).exists() and relative not in row_files
                and f'{source.name}/{relative}' not in snapshot_files, f'Existing destination: {relative}')
    national_validation = {}
    for member, end in cursors.items():
        require(plan['coverage'][member] == {'registered_lines': baseline[member] - 1, 'last_candidate_line': end - 1,
                'member_lines': totals[member], 'remaining_lines': totals[member] - end + 1}, 'Coverage plan mismatch')
        if end == totals[member] + 1:
            for name in NATIONAL_COUNTERS:
                require(checked_counts[member][name] == Counter(profiles[member]['counts'].get(name, {})),
                        f'National structural profile mismatch: {member} {name}')
            national_validation[member] = dict(checked_counts[member])
    additions = {entry['row_path']: entry['sha256'] for entry in transfers}
    return {'representation': FORMAT, 'row': source.name, 'coverage': plan['coverage'], 'files_to_copy_relative_to_batch': transfers,
            'base_row_manifest_sha256': sha256(row_manifest), 'base_snapshot_manifest_sha256': sha256(snapshot_manifest),
            'row_manifest_additions': additions, 'snapshot_manifest_additions': {
                f'{source.name}/{name}': digest for name, digest in additions.items()},
            'snapshot_row_manifest_entry_to_recompute': f'{source.name}/{MANIFEST}',
            'existing_receipts_preserved': existing, 'national_structural_counters_matched': national_validation}


def main():
    """Write the patch and verification summary only to the private directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--batch', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    output = args.out.resolve()
    require(Path.cwd() in output.parents and not output.exists() and output.name == PATCH,
            'Patch must be a new file in the private working directory')
    patch = build_patch(args.source.resolve(), args.batch.resolve())
    save_json(output, patch)
    print(f'Preflight verified {len(patch["files_to_copy_relative_to_batch"])} additions and '
          f'{len(patch["existing_receipts_preserved"])} preserved receipt entries. National structural profiles matched '
          f'{len(patch["national_structural_counters_matched"])} members.')


if __name__ == '__main__':
    main()
