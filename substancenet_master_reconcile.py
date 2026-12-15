"""Reconcile immutable conversion outputs with frozen native table identities.

This is a private packaging worklist, not release coverage or payload validation.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3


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


def reconcile(work, roots=()):
    if any(Path(root).parts != (root,) or root in (".", "..") for root in roots):
        raise ValueError("Expected immediate output directory names")
    catalog = sqlite3.connect(f'file:{work}/inputs/catalog.sqlite3?mode=ro', uri=True)
    known = {row[0]: row[1:] for row in catalog.execute(
        "SELECT identity, source_row, asset_id, schema_id FROM records WHERE catalog='tables'")}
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

        if roots:
            with output.open(encoding='utf8') as previous:
                for line in previous:
                    record = json.loads(line)
                    if record['state'] == 'no_matching_output' or Path(record['manifest']).parts[0] in roots:
                        continue
                    emit(**record)
                    if record['state'] == 'candidate':
                        seen.add(record['table_id'])
        for root in sorted({work / name for name in roots} if roots else work.iterdir()):
            if not root.is_dir() or not (root / 'tables').is_dir():
                continue
            for manifest in (root / 'tables').glob('*/*/TABLE.json'):
                info = {'manifest': str(manifest.relative_to(work))}
                try:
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
                    emit(**info, state='candidate', census_schema_id=schema, output_schema_id=desc['schema_id'], disposition=meta['disposition'],
                         fingerprint=meta['build_fingerprint'], rows=meta['row_count'])
                    seen.add(table)
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    emit(**info, state='unresolved_output', reason=str(exc))
        for table in sorted(known.keys() - seen):
            emit(table_id=table, source_row=known[table][0], state='no_matching_output')
    pending.replace(output)
    return dict(stats, catalog_tables=len(known), tables_with_candidate=len(seen))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--root', action='append', default=[], help='Refresh only this changed directory against the existing inventory')
    args = parser.parse_args()
    print(json.dumps(reconcile(args.work.resolve(), args.root), sort_keys=True))
