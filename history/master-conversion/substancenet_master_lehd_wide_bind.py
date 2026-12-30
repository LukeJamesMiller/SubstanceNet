"""Bind frozen LEHD wide partitions to original logical CSV records."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys


def run(work):
    plan = json.loads((work/'lehd-wide-recipe.json').read_text())
    revision = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
    def frozen(path):
        return subprocess.check_output(['git','show',f'{revision}:{path}'])
    def digest(data):
        return hashlib.sha256(data).hexdigest()
    if plan['revision'] != revision or digest(frozen(plan['recipe'])) != plan['recipe_sha256']:
        raise ValueError('Recipe mismatch')
    index = {}
    with sqlite3.connect((work/'inputs/catalog.sqlite3').as_uri()+'?mode=ro', uri=True) as db:
        for a,t in db.execute("SELECT a.payload,t.payload FROM records t JOIN records a ON a.catalog='assets' AND a.identity=t.asset_id WHERE t.catalog='tables' AND t.source_row=56"):
            a,t = json.loads(a),json.loads(t)
            if a.get('path') == t.get('name'):
                index.setdefault(a['path'], []).append((a,t))
    target = work/'lehd-wide-bindings.jsonl'
    temp = target.with_suffix('.tmp')
    count = records = 0
    seen = set()
    with temp.open('w') as out:
        for entry in plan['receipts']:
            raw = frozen(entry['path'])
            receipt = json.loads(raw)
            if digest(raw) != entry['sha256'] or receipt['parser_sha256'] != plan['recipe_sha256']:
                raise ValueError(entry['path'])
            prefix = Path(entry['path']).parent.relative_to('snapshots/first-2025-12/row_56')
            (a,t), = [(a,t) for a,t in index[receipt['original']] if a.get('sha256') == receipt['source_sha256'] and t['format'] == 'csv.gz']
            offset = 0
            for part in receipt['parts']:
                (asset,table), = index[str(prefix/part['file'])]
                if (asset['sha256'],asset['size_bytes'],table['row_count'], ) != (part['sha256'],part['bytes'],part['records'], ) or table['table_id'] in seen:
                    raise ValueError((entry['path'], part, asset['sha256'], asset['size_bytes'], table['row_count'], table['schema_id'], t['schema_id'], table['evidence']))
                seen.add(table['table_id'])
                out.write(json.dumps(dict(table_id=table['table_id'],asset_id=asset['asset_id'],sha256=asset['sha256'],size_bytes=asset['size_bytes'],records=part['records'],schema_id=table['schema_id'],input_schema_id=t['schema_id'],input_table_id=t['table_id'],input_asset_id=a['asset_id'],input_sha256=a['sha256'],input_first_data_record_1based=offset+1,ordered_source_fields=receipt['fields'],recipe=plan['recipe'],recipe_sha256=plan['recipe_sha256'],receipt=entry['path'],receipt_sha256=entry['sha256']))+'\n')
                offset += part['records']
                count += 1
            if offset != receipt['records'] or offset != t['row_count']:
                raise ValueError(t['table_id'])
            records += offset
    temp.replace(target)
    print(json.dumps(dict(bound_parts=count, bound_records=records, state='metadata_bound_only')))


if __name__ == '__main__':
    run(Path(sys.argv[1]).resolve())
