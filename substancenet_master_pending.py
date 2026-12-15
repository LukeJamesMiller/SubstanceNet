"""Reconcile DDL evidence and inventory remaining table gaps; not release coverage."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile

from substancenet_master_ddl_inventory import SCOPE


def lines(path):
    with path.open(encoding='utf8') as stream:
        yield from map(json.loads, stream)


def run(work):
    ddl = {}
    for item in lines(work / 'fbi-ddl-references.jsonl'):
        key = item['table_id']
        if key in ddl:
            raise ValueError(f'Duplicate DDL reference: {key}')
        ddl[key] = item
    fcc_path = work / 'fcc-terminal-bindings.jsonl'
    fcc = {}
    if fcc_path.exists():
        for item in lines(fcc_path):
            if item['state'] != 'terminal_metadata_bound':
                continue
            key = item['table_id']
            if key in fcc:
                raise ValueError(f'Duplicate FCC binding: {key}')
            fcc[key] = item
    inputs = (work / 'inputs/catalog.sqlite3').resolve()
    target = work / 'remaining-table-work.jsonl'
    groups = Counter()
    counts = Counter()
    with sqlite3.connect(inputs.as_uri() + '?mode=ro', uri=True) as db, NamedTemporaryFile(
        mode='w', encoding='utf8', dir=work, delete=False
    ) as out:
        pending = Path(out.name)
        try:
            for item in lines(work / 'output-reconciliation.jsonl'):
                if item['state'] != 'no_matching_output':
                    continue
                key = item['table_id']
                source, asset, schema, payload = db.execute(
                    "SELECT source_row,asset_id,schema_id,payload FROM records WHERE catalog='tables' AND identity=?", (key,)
                ).fetchone()
                table = json.loads(payload)
                ref = ddl.pop(key, None)
                if ref is not None:
                    if (source, asset, schema, table['name'], table['archive_member']) != (
                        ref['source_row'], ref['asset_id'], ref['schema_id'], ref['selector'], ref['archive_member']
                    ) or table['native_structure']['scope'] != SCOPE:
                        raise ValueError(f'DDL binding mismatch: {key}')
                    counts['schema_reference_candidate'] += 1
                    continue
                binding = fcc.get(key)
                if binding is not None:
                    from substancenet_master_fcc_terminal import REV, SELECTOR
                    match = SELECTOR.fullmatch(table.get('name') or '')
                    if (source != 50 or not match or binding['revision'] != REV or
                            (asset, schema) != (binding['asset_id'], binding['schema_id']) or
                            binding['json_pointer'] != f'/partitions/{match[1]}/terminal/{match[2]}'):
                        raise ValueError(f'FCC binding mismatch: {key}')
                    # Still work remaining: this receipt binds the source, not a Parquet output.
                    counts['fcc_source_bound_reader_pending'] += 1
                state = 'needs_disposition'
                fmt = table.get('format')
                groups[source, str(fmt)] += 1
                counts[state] += 1
                out.write(json.dumps(dict(item, state=state, asset_id=asset, schema_id=schema,
                                          format=fmt, name=table.get('name'),
                                          archive_member=table.get('archive_member'))) + '\n')
            if ddl:
                raise ValueError(f'{len(ddl)} DDL references did not match the gap inventory')
            out.flush()
            os.replace(pending, target)
        finally:
            pending.unlink(missing_ok=True)
    return dict(counts=dict(counts), groups=[dict(source_row=s, format=f, tables=n)
                                            for (s, f), n in groups.most_common()])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(run(parser.parse_args().work)))
