"""Summarize pinned table layouts for reader planning, not coverage claims."""
import argparse
import json
import sqlite3
from pathlib import Path

from substancenet_master_data import _write_json


def summarize(database):
    with sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True) as conn:
        registered = dict(conn.execute('SELECT catalog, records FROM completed_catalogs'))
        groups = [dict(zip(('source_row', 'table_format', 'profile_method',
                           'schema_complete', 'catalog_tables', 'example_ordinal'), row))
                  for row in conn.execute('''SELECT source_row,
                      json_extract(payload,'$.format'), json_extract(payload,'$.profile_method'),
                      json_extract(payload,'$.schema_complete'), count(*), min(ordinal)
                      FROM records WHERE catalog='tables' GROUP BY 1,2,3,4 ORDER BY 1,2,3,4''')]
    if sum(g['catalog_tables'] for g in groups) != registered['tables']:
        raise ValueError('Reader map does not reconcile with indexed table catalog')
    return {'catalog_counts': registered, 'layout_groups': groups,
            'scope': 'Indexed census layouts only; usability and conversion are not inferred'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    _write_json(args.output, summarize(args.database))
