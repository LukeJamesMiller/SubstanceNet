"""Register consecutive verified FBI partitions, without replacing prior outputs."""
import argparse
import json
import shutil
from collections import Counter
from pathlib import Path

from derive_fbi_arrest import (OUTPUT_DICTIONARY, OUTPUT_RECEIPT, OUTPUT_TABLE,
                               approved_inputs, require, save_json, sha256)
from fbi_arrest_layout import MEMBERS

ROOT = Path(__file__).resolve().parents[1]
PROGRAMS = ('derive_fbi_arrest.py', 'fbi_arrest_layout.py')
METADATA = ('coverage.json', 'ISSUES.md')


def register(source, candidates):
    """Check provenance and gap-free offsets before installing any candidates."""
    inputs = approved_inputs(source)
    manifest_path = source / 'manifest.json'
    manifest = json.loads(manifest_path.read_bytes())
    destination = source / 'arrest-2024'
    programs = {name: sha256(ROOT / 'collectors' / name) for name in PROGRAMS}
    next_line = Counter()
    planned = {}
    # The receipt is created only after reconstruction from the saved table.
    candidates = [folder / OUTPUT_RECEIPT for folder in candidates]
    existing = list(destination.glob('*/*/checks.json'))
    entries = [(path, json.loads(path.read_bytes())) for path in existing + candidates]
    entries.sort(key=lambda entry: (entry[1]['member'], entry[1]['partition']['start_line']))
    for path, receipt in entries:
        member = receipt['member']
        partition = receipt['partition']
        start = partition['start_line']
        require(member in MEMBERS and start == next_line[member] + 1, 'Unknown member, overlap or gap')
        end = partition['end_line']
        require(end - start + 1 == partition['source_lines'], 'Partition width mismatch')
        next_line[member] = end
        if path in existing:
            require(manifest['files'][str(path.relative_to(source))] == sha256(path), 'Existing receipt mismatch')
            continue
        checks = receipt['verification']
        require(receipt['inputs'] == inputs and receipt['programs'] == programs, 'Provenance differs')
        require(checks['byte_equal'] and checks['saved_text_identifiers_match'], 'Unverified partition')
        require(checks['reconstructed_sha256'] == partition['source_partition_sha256'], 'Reconstruction differs')
        require(checks['suppressed_by_source_flags'] == partition['source_numeric_suppression_markers'], 'Flag count differs')
        require(checks['saved_long_rows'] == partition['long_rows'], 'Long row count differs')
        target = destination / member / f'{start:08d}-{end:08d}'
        require(not target.exists(), 'Partition destination exists')
        planned[target / OUTPUT_RECEIPT] = path
        for name in (OUTPUT_DICTIONARY, OUTPUT_TABLE):
            original = path.parent / name
            record = receipt['outputs'][name]
            require(original.stat().st_size == record['bytes'] and sha256(original) == record['sha256'], 'Output mismatch')
            output = (destination if name == OUTPUT_DICTIONARY else target) / name
            if output.exists() or output in planned:
                require(sha256(planned.get(output, output)) == record['sha256'], 'Dictionary changed')
            else:
                planned[output] = original
    for output, original in planned.items():
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, output)
    for output in list(planned) + [destination / name for name in METADATA]:
        manifest['files'][str(output.relative_to(source))] = sha256(output)
    save_json(manifest_path, manifest)
    print('Last registered source line per member:', dict(next_line))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('candidates', type=Path, nargs='+')
    arguments = parser.parse_args()
    register(arguments.source, arguments.candidates)
