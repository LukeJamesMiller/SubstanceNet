"""Reconcile DDL evidence and inventory remaining table gaps; not release coverage."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile

from substancenet_master_ddl_inventory import SCOPE
from substancenet_master_fcc_terminal import load_bindings, selector_for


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
    fcc = load_bindings(work)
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
                if item['state'] == 'non_data_reference' and item.get('reference_kind') == 'schema_reference':
                    key = item['table_id']
                    ref = ddl.pop(key, None)
                    keys = ('source_row', 'asset_id', 'schema_id', 'selector', 'archive_member')
                    if (ref is None or ref['disposition'] != 'schema_reference' or ref['scope'] != SCOPE
                            or any(item[k] != ref[k] for k in keys)):
                        raise ValueError(f'DDL reference mismatch: {key}')
                    counts['indexed_schema_reference'] += 1
                    continue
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
                    (asset_payload,) = db.execute("SELECT payload FROM records WHERE catalog='assets' AND identity=?",
                                                  (asset,)).fetchone()
                    selector_for(table, json.loads(asset_payload), binding)
                    # A source binding is not an output receipt or reference exclusion.
                    counts['fcc_source_bound_conversion_pending'] += 1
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
