"""Extract frozen DDL-only schema references, without implying data coverage."""
import argparse
import json
from pathlib import Path
import sqlite3
import tempfile


SCOPE = 'DDL only; observation rows are not counted here'


def inventory(db, target):
    count = 0
    with sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True) as catalog:
        rows = catalog.execute('''SELECT identity, source_row, asset_id, schema_id, payload
            FROM records WHERE catalog='tables' AND source_row=46
            AND json_extract(payload, '$.native_structure.scope')=? ORDER BY ordinal''', (SCOPE,))
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf8', dir=target.parent,
                                         delete=False) as stream:
            pending = Path(stream.name)
            try:
                for table, source, asset, schema, payload in rows:
                    record = json.loads(payload)
                    member = record.get('archive_member') or ''
                    if not (asset and schema and member.rsplit('/', 1)[-1] == 'postgres_setup.sql'
                            and record.get('row_count') is None and record.get('schema_complete')
                            and record['name'].startswith(member + '#')):
                        raise ValueError(f'Unexpected DDL reference: {table}')
                    result = dict(table_id=table, source_row=source, asset_id=asset,
                                  schema_id=schema, archive_member=member, selector=record['name'],
                                  disposition='schema_reference', scope=SCOPE,
                                  native_structure=record['native_structure'])
                    stream.write(json.dumps(result, sort_keys=True) + '\n')
                    count += 1
                if not count:
                    raise ValueError('No frozen FBI DDL references found')
                stream.flush()
                pending.replace(target)
            finally:
                pending.unlink(missing_ok=True)
    return count


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(json.dumps({'schema_references': inventory(args.catalog, args.output)}))
