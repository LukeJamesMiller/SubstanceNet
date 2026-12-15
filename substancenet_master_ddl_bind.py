"""Bind DDL-only selectors to frozen archive inventories and schemas (no payload reads)."""
import argparse
import json
from pathlib import Path
import sqlite3
from collections import Counter
from functools import lru_cache


def bind(work):
    db = sqlite3.connect((work / 'inputs/catalog.sqlite3').as_uri() + '?mode=ro', uri=True)

    @lru_cache(maxsize=1024)
    def lookup(catalog, identity):
        rows = db.execute('SELECT source_row,payload FROM records WHERE catalog=? AND identity=?',
                          (catalog, identity)).fetchall()
        if len(rows) != 1 or rows[0][0] != 46:
            raise ValueError('Missing, ambiguous or cross-source catalog reference')
        return json.loads(rows[0][1])

    @lru_cache(maxsize=1024)
    def archive(identity):
        value = lookup('assets', identity)
        inventory = value['archive_inventory']
        if not inventory['complete_member_inventory'] or not value['acquired']:
            raise ValueError('Archive acquisition/member inventory incomplete')
        return {k: value[k] for k in ('sha256', 'size_bytes')}, Counter(
            member['name'] for member in inventory['members'])

    counts = Counter()
    target = work / 'ddl-catalog-bindings.jsonl'
    temp = target.with_suffix('.tmp')
    with temp.open('w', encoding='utf8') as out, (work / 'fbi-ddl-references.jsonl').open() as refs:
        for line in refs:
            ref = json.loads(line)
            try:
                artifact, members = archive(ref['asset_id'])
                schema = lookup('schemas', ref['schema_id'])
                if members[ref['archive_member']] != 1 or not schema['fields']:
                    raise ValueError('Missing or ambiguous archive member or empty schema')
                ref.update(artifact=artifact, state='catalog_bound', field_count=len(schema['fields']))
            except (ValueError, KeyError, TypeError) as exc:
                ref.update(state='unresolved', reason=str(exc))
            counts[ref['state']] += 1
            out.write(json.dumps(ref, sort_keys=True) + '\n')
    temp.replace(target)
    return dict(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(bind(parser.parse_args().work.resolve())))
