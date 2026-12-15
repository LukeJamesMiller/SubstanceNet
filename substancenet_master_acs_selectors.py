"""Index exact ACS county derivative inputs, without claiming package resolution."""
import argparse
import json
from pathlib import Path
import tempfile


REVISION = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'


def selectors(binding):
    receipt = binding['receipt']
    provenance = receipt['provenance']
    recipe = binding['transformation']
    if (binding['state'] != 'dependency_receipts_verified' or
            binding['revision'] != REVISION or recipe['revision'] != REVISION or
            recipe['sha256'] != provenance['parser_sha256']):
        raise ValueError(f"Unverified dependency chain: {binding['table_id']}")
    originals = provenance['originals']
    roles = (
        ('5YRData.zip', 'native_estimate_and_moe_rows',
         {'member': receipt['member'], 'zip_crc32': receipt['member_zip_crc32'],
          'record_key': 'GEO_ID', 'field_key': 'native header name'}),
        ('Geos20245YR.txt', 'county_roster',
         {'SUMLEVEL': '050', 'COMPONENT': '00'}),
        ('ACS20245YR_Table_Shells.txt', 'table_and_field_labels',
         {'table': receipt['table_id']}),
    )
    return {**{k: binding[k] for k in ('table_id', 'asset_id', 'schema_id')},
            'state': 'selectors_indexed_package_resolution_pending',
            'transformation': recipe, 'inputs': [
                {'original_name': name, 'role': role, 'selector': selector,
                 **{k: originals[name][k] for k in ('sha256', 'bytes', 'receipt_path', 'receipt_sha256')}}
                for name, role, selector in roles
            ] + [{'role': 'county_roster_validation', 'source_path': provenance['row_1_reference'],
                  'sha256': provenance['row_1_reference_sha256']}],
            'observation_period': [provenance['period_start'], provenance['period_end']],
            'geography_vintage': provenance['geo_vintage'],
            'output': receipt['outputs'][binding['member_key']]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve() or args.output.exists():
        parser.error('Output must be a new file')
    seen = set()
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=args.output.parent) as staging:
        with args.source.open(encoding='utf-8') as source:
            for line in source:
                record = selectors(json.loads(line))
                key = record['table_id']
                if key in seen:
                    raise ValueError(f'Duplicate binding: {key}')
                seen.add(key)
                staging.write(json.dumps(record, sort_keys=True) + '\n')
        if not seen:
            raise ValueError('Empty selector index')
        staging.flush()
        import os
        os.link(staging.name, args.output)
    print(f'{len(seen)} exact ACS derivative selector records')


if __name__ == '__main__':
    main()
