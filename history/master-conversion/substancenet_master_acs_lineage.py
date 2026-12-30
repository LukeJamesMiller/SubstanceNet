"""Verify frozen ACS 2024 county projection dependencies without reopening data."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
PARSER = 'collectors/parse_acs_2024_counties.py'


def build(bindings, output):
    def blob(path):
        return subprocess.check_output(['git', 'show', f'{REV}:{path}'])

    def verify(path, digest):
        raw = blob(path)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'Frozen digest mismatch: {path}')
        return raw

    shared = None
    seen = set()
    with bindings.open() as source, tempfile.NamedTemporaryFile(
        mode='w', dir=output.parent, delete=False, encoding='utf-8'
    ) as target:
        try:
            for line in source:
                row = json.loads(line)
                receipt = row['receipt']
                prov = receipt['provenance']
                if row['revision'] != REV or row['table_id'] in seen:
                    raise ValueError('Unexpected revision or duplicate table identity')
                if shared is None:
                    verify(PARSER, prov['parser_sha256'])
                    verify(prov['row_1_reference'], prov['row_1_reference_sha256'])
                    verify(prov['publication_receipt_path'], prov['publication_receipt_sha256'])
                    for name, item in prov['originals'].items():
                        frozen = json.loads(verify(item['receipt_path'], item['receipt_sha256']))
                        if (frozen['file_name'], frozen['sha256'], frozen['file_bytes']) != (
                            name, item['sha256'], item['bytes']
                        ):
                            raise ValueError(f'Original identity mismatch: {name}')
                    shared = prov
                elif shared != prov:
                    raise ValueError('Inconsistent dependency identities across bindings')
                seen.add(row['table_id'])
                row['transformation'] = dict(path=PARSER, revision=REV, sha256=prov['parser_sha256'],
                                             functions=['geography', 'shells', 'catalog', 'parse_table'],
                                             record_selector='GEO_ID', field_selector='native header name')
                row['state'] = 'dependency_receipts_verified'
                target.write(json.dumps(row, ensure_ascii=False) + '\n')
            if not seen:
                raise ValueError('No ACS bindings')
            target.flush()
            os.fsync(target.fileno())
            os.replace(target.name, output)
        finally:
            Path(target.name).unlink(missing_ok=True)
    return len(seen)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bindings', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(f'ACS tables with verified dependency receipts: {build(args.bindings, args.output)}')
