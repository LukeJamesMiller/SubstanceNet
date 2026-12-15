"""Index exact LEHD wide-to-original positional lineage without expanding rows."""
import argparse
import json
import os
import sqlite3
from pathlib import Path

from substancenet_master_catalog import atomic_json, stat_identity


def trace(db, table_id, part_row, field_position):
    """Resolve one-based part row and field to the original logical CSV selector."""
    row = db.execute('SELECT binding FROM offsets WHERE table_id=?', (table_id,)).fetchone()
    if row is None:
        raise KeyError(table_id)
    binding = json.loads(row[0])
    fields = binding['ordered_source_fields']
    if type(part_row) is not int or not 1 <= part_row <= binding['records']:
        raise ValueError('Part row is outside the native partition')
    if type(field_position) is not int or not 1 <= field_position <= len(fields):
        raise ValueError('Field position is outside the native schema')
    return {key: binding[key] for key in ('input_asset_id', 'input_table_id', 'input_schema_id',
                                         'input_sha256', 'recipe', 'recipe_sha256', 'receipt', 'receipt_sha256')} | {
        'convention': 'csv_logical_record_1based_including_header',
        'native_record_ordinal': binding['input_first_data_record_1based'] + part_row,
        'native_field_position': field_position,
        'native_field_name': fields[field_position - 1],
    }


def build(work):
    out = work / 'lehd-wide-offsets.sqlite3'
    tmp = out.with_suffix('.building.sqlite3')
    tmp.unlink(missing_ok=True)
    records = parts = 0
    offset_check = None
    with sqlite3.connect(work / 'lehd-wide-verification.sqlite3') as verified, sqlite3.connect(tmp) as db:
        db.execute('CREATE TABLE offsets(table_id TEXT PRIMARY KEY, binding TEXT NOT NULL)')
        for line in (work / 'lehd-wide-bindings.jsonl').open():
            binding = json.loads(line)
            row = verified.execute('SELECT receipt FROM parts WHERE id=?', (binding['asset_id'],)).fetchone()
            receipt = json.loads(row[0]) if row else {}
            if any(receipt.get(key) != value for key, value in binding.items()) or not receipt:
                raise ValueError(f"Missing matching verification: {binding['table_id']}")
            if receipt['verification'] != {'sha256': binding['sha256'],
                                           'stat_identity': stat_identity(Path(receipt['materialization']))}:
                raise ValueError(f"Stale payload identity: {binding['table_id']}")
            db.execute('INSERT INTO offsets VALUES (?,?)', (binding['table_id'], json.dumps(binding)))
            parts += 1
            records += binding['records']
            if parts == 1 or binding['input_first_data_record_1based'] > 1 and offset_check is None:
                first = trace(db, binding['table_id'], 1, 1)
                last = trace(db, binding['table_id'], binding['records'], len(binding['ordered_source_fields']))
                assert last['native_record_ordinal'] - first['native_record_ordinal'] == binding['records'] - 1
                if binding['input_first_data_record_1based'] > 1:
                    offset_check = {'part_table_id': binding['table_id'], 'first': first, 'last': last}
    os.replace(tmp, out)
    evidence = dict(parts=parts, records=records, offset_check=offset_check,
                    package_members_resolved=False, release_adopted=False)
    atomic_json(work / 'lehd-wide-offset-check.json', evidence)
    progress = json.loads((work / 'progress.json').read_text())
    progress['lehd_wide_offsets'] = evidence
    progress['activity'] = 'Indexed verified LEHD original CSV logical record offsets'
    atomic_json(work / 'progress.json', progress)
    print(parts, records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    build(parser.parse_args().work)
