"""Expand validated DDL bindings into table/field references, not observations."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile


def run(work):
    db = (work / 'inputs/catalog.sqlite3').resolve()
    target = work / 'ddl-field-references.jsonl'
    tables = occurrences = 0
    identities = set()
    with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as conn, (
        work / 'ddl-catalog-bindings.jsonl'
    ).open(encoding='utf8') as bindings:
        @lru_cache(maxsize=1024)
        def fields(schema):
            rows = conn.execute("SELECT payload FROM records WHERE catalog='schemas' AND source_row=46 AND identity=?", (schema,)).fetchall()
            if len(rows) != 1:
                raise ValueError(f'Ambiguous schema {schema}')
            return json.loads(rows[0][0])['fields']

        with NamedTemporaryFile(mode='w', encoding='utf8', dir=work, delete=False) as out:
            temporary = Path(out.name)
            try:
                for line in bindings:
                    ref = json.loads(line)
                    if ref['state'] != 'catalog_bound' or ref['disposition'] != 'schema_reference':
                        raise ValueError(f"Unbound table {ref['table_id']}")
                    native = fields(ref['schema_id'])
                    if len(native) != ref['field_count'] or len({f['field_id'] for f in native}) != len(native):
                        raise ValueError(f"Inconsistent fields for {ref['schema_id']}")
                    for index, field in enumerate(native):
                        if field['position'] != index:
                            raise ValueError(f"Unexpected position for {field['field_id']}")
                        record = {k: ref[k] for k in ('source_row', 'table_id', 'asset_id', 'schema_id', 'archive_member', 'artifact', 'selector')}
                        record.update(disposition='schema_reference', field_id=field['field_id'],
                                      census_position=index, native_position=index+1,
                                      source_name=field['name'])
                        out.write(json.dumps(record, sort_keys=True) + '\n')
                        identities.add((ref['schema_id'], field['field_id']))
                        occurrences += 1
                    tables += 1
                if not tables:
                    raise ValueError('No DDL table bindings')
                out.flush()
                temporary.replace(target)
            finally:
                temporary.unlink(missing_ok=True)
    return dict(tables=tables, table_field_occurrences=occurrences, distinct_schema_fields=len(identities))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(run(parser.parse_args().work.resolve()), sort_keys=True))
