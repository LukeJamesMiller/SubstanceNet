"""Reconcile immutable conversion outputs with frozen native table identities.

This is a private packaging worklist, not release coverage or payload validation.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3

from substancenet_master_outcomes import (associate_existing_output, original_task_counts,
                                         verify_original_outcomes)


EXPANDED_SCHEMA_SUFFIXES = {
    1: {'-historical-unpivot-schema-v1'},
    55: {'-commuting-unpivot-schema-v1', '-physical-worksheet-v1'},
}


def matches_schema(desc, table, source, schema):
    if desc['schema_id'] == schema:
        return True
    original = desc.get('metadata', {}).get('census_table', {})
    return (original.get('table_id') == table
            and original.get('schema_id') == schema
            and desc['schema_id'] in {table + suffix for suffix in EXPANDED_SCHEMA_SUFFIXES.get(source, ())})


def reconcile(work, roots=(), *, references_only=False):
    work = Path(work).resolve()
    selected = set()
    for root in roots:
        path = Path(root)
        if (path.is_absolute() or '..' in path.parts or not path.parts
                or not (work / path).resolve().is_relative_to(work)):
            raise ValueError("Output roots must remain inside the established work directory")
        resolved = (work / path).resolve()
        if not (resolved / 'tables').is_dir():
            raise ValueError("Explicit output root has no tables directory: " + root)
        selected.add(resolved)
    catalog = sqlite3.connect((work / 'inputs/catalog.sqlite3').as_uri() + '?mode=ro', uri=True)
    try:
        known = {row[0]: row[1:] for row in catalog.execute(
            "SELECT identity, source_row, asset_id, schema_id FROM records WHERE catalog='tables'")}
    finally:
        catalog.close()
    if references_only and (roots or not (work / 'output-reconciliation.jsonl').is_file()):
        raise ValueError('Reference refresh requires an existing inventory and no output roots')
    if not known:
        raise ValueError('Empty frozen table inventory')
    seen = set()
    stats = Counter()
    output = work / 'output-reconciliation.jsonl'
    pending = output.with_suffix('.tmp')
    with pending.open('w', encoding='utf8') as stream:
        def emit(**record):
            stats[record['state']] += 1
            stream.write(json.dumps(record, sort_keys=True) + '\n')

        if (roots or references_only) and output.exists():
            with output.open(encoding='utf8') as previous:
                for line in previous:
                    record = json.loads(line)
                    if (record['state'] in {'no_matching_output', 'archive_metadata_reference'}
                            or any((work / record['manifest']).resolve().is_relative_to(root) for root in selected)):
                        continue
                    emit(**record)
                    if record['state'] == 'candidate':
                        seen.add(record['table_id'])
        if not roots and not references_only:
            selected = {path for path in work.iterdir() if path.is_dir() and (path / 'tables').is_dir()}
            private = work / 'private-staging'
            if private.is_dir():
                selected.update(path for path in private.iterdir() if path.is_dir() and (path / 'tables').is_dir())
        for root in sorted(selected):
            if not root.resolve().is_relative_to(work):
                raise ValueError('Output directory symlink escapes the work directory')
            if not root.is_dir() or not (root / 'tables').is_dir():
                continue
            for manifest in (root / 'tables').glob('*/*/TABLE.json'):
                info = {'manifest': str(manifest.relative_to(work))}
                try:
                    if not manifest.resolve().is_relative_to(root.resolve()):
                        raise ValueError('Manifest symlink escapes output root')
                    meta = json.loads(manifest.read_text(encoding='utf8'))
                    desc = meta['descriptor']
                    table = info['table_id'] = desc['table_id']
                    if table not in known:
                        emit(**info, state='outside_catalog_identity')
                        continue
                    source, asset, schema = known[table]
                    if ((desc['source_row'], desc['artifact']['asset_id']) != (source, asset)
                            or not matches_schema(desc, table, source, schema)):
                        raise ValueError('source/asset/schema binding differs from catalog')
                    files = meta['data_files']
                    if not files:
                        raise ValueError('missing data files')
                    for item in files:
                        relative = item.get('relative_path')
                        target = (root / relative).resolve() if relative else Path(item['external_path'])
                        if relative and not target.is_relative_to(root.resolve()):
                            raise ValueError('data path escapes output root')
                        if not target.is_file() or target.stat().st_size != item['size']:
                            raise ValueError('missing or truncated data file')
                    private = (root.is_relative_to(work / 'private-staging')
                               or desc.get('metadata', {}).get('private_input_review_pending', False))
                    emit(**info, state='candidate', source_row=source, output_root=str(root.relative_to(work)),
                         census_schema_id=schema, output_schema_id=desc['schema_id'], disposition=meta['disposition'],
                         fingerprint=meta['build_fingerprint'], rows=meta['row_count'],
                         physical_status='retained_output_candidate', provenance_status='not_reconciled',
                         lineage_gaps=meta.get('lineage_gaps', []),
                         release_disposition='private' if private else 'pending_package_review', release_ready=False)
                    seen.add(table)
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    emit(**info, state='unresolved_output', reason=str(exc))
        references = set()
        evidence = work / 'fbi-archive-reference-evidence.jsonl'
        if evidence.is_file():
            with evidence.open(encoding='utf8') as records:
                for line in records:
                    item = json.loads(line)
                    table = item['table']
                    identity = table['table_id']
                    if (item['disposition'] != 'archive_metadata_reference'
                            or known.get(identity) != (46, table['asset_id'], table['schema_id'])
                            or identity in references):
                        raise ValueError(f'Invalid archive reference binding: {identity}')
                    references.add(identity)
                    if identity not in seen:
                        emit(table_id=identity, source_row=46, state='archive_metadata_reference',
                             evidence=evidence.name)
        evidence = work / 'eviction-request-reference-evidence.jsonl'
        if evidence.is_file():
            with evidence.open(encoding='utf8') as records:
                for line in records:
                    item = json.loads(line)
                    table = item['table']
                    identity = table['table_id']
                    if (item['disposition'] != 'request_metadata_reference'
                            or item['revision'] != '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
                            or item['pointer'] != '/request'
                            or item['release_disposition'] != 'private_review'
                            or known.get(identity) != (45, table['asset_id'], table['schema_id'])
                            or identity in references or identity in seen):
                        raise ValueError(f'Invalid private request reference binding: {identity}')
                    references.add(identity)
                    emit(table_id=identity, source_row=45, state='request_metadata_reference',
                         release_disposition='private_review', evidence=evidence.name)
        for table in sorted(known.keys() - seen - references):
            emit(table_id=table, source_row=known[table][0], state='no_matching_output')
    pending.replace(output)
    return dict(stats, catalog_tables=len(known), tables_with_candidate=len(seen))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--root', action='append', default=[], help='Refresh a changed work-relative directory, including private-staging/<family>')
    parser.add_argument('--associate-family', help='Associate one retained output with this existing original job family')
    parser.add_argument('--references-only', action='store_true')
    parser.add_argument('--task-id')
    parser.add_argument('--manifest', help='TABLE.json path relative to the single --root')
    args = parser.parse_args()
    if args.associate_family:
        if args.references_only or len(args.root) != 1 or not args.task_id or not args.manifest:
            parser.error('Association requires one --root, --task-id and --manifest')
        result = associate_existing_output(args.work, family=args.associate_family, task_id=args.task_id,
                                           output_root=args.root[0], manifest=args.manifest)
    else:
        if args.task_id or args.manifest:
            parser.error('--task-id and --manifest require --associate-family')
        result = reconcile(args.work.resolve(), args.root, references_only=args.references_only)
    print(json.dumps(result, sort_keys=True))
