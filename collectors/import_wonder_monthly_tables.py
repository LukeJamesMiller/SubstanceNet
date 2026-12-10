"""Register completed private monthly Parquet tables and their reconstruction receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from index_changed_source import index
from parse_wonder_annual import MANIFEST, ROW, SNAPSHOTS, save

NAME = re.compile(r'D176-20[0-9]{2}-[a-z-]+-monthly-[0-9]{2}')
TARGET = 'monthly-tables'


def integrate(label, private):
    """Join each receipt to a registered original and verify hashes before copying."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / MANIFEST).read_text())
    destination = directory / TARGET
    destination.mkdir(exist_ok=True)
    imported = 0
    for receipt_path in sorted(private.glob('*.json')):
        assert NAME.fullmatch(receipt_path.stem)
        receipt = json.loads(receipt_path.read_text())
        assert receipt['original'] == receipt_path.with_suffix('.tsv').name
        assert receipt['sha256'] == manifest['files'][receipt['original']]
        table = receipt_path.with_suffix('.parquet')
        assert hashlib.sha256(table.read_bytes()).hexdigest() == receipt['table_sha256']
        for path in (table, receipt_path):
            target = destination / path.name
            key = str(target.relative_to(directory))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if target.exists():
                assert hashlib.sha256(target.read_bytes()).hexdigest() == digest
            else:
                shutil.copyfile(path, target)
            if key in manifest['files']:
                assert digest == manifest['files'][key]
            manifest['files'][key] = digest
        imported += 1
    assert imported
    save(directory / MANIFEST, manifest)
    index(label, ROW)
    print(f'Checked {imported} table and receipt pairs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('private', type=Path)
    arguments = parser.parse_args()
    integrate(arguments.snapshot, arguments.private)
