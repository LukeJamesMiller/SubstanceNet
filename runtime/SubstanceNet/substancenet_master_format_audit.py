"""Match outstanding tables against the actual dispatcher without fetching any data."""
import argparse
from collections import defaultdict, Counter
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from substancenet_master_dispatch import discover_configurations
from substancenet_master_batch import selected_table


def next_step(table):
    """Return a binding task, not a disposition. Keep every source occurrence."""
    if not table.get('schema_complete'):
        return 'Check the profile or dictionary against its data file. Bind the schema or document reference evidence.'
    fmt = table.get('format')
    if fmt == 'pdf':
        return 'Inspect PDF pages and the matching HTTP sidecar. Never convert receipt headers into observations.'
    if table.get('row') == 61 and table.get('name') == 'request':
        return 'Bind the request to its sidecar. Do not create a second climate series.'
    if table.get('row') == 47 and fmt == 'unknown':
        return 'Compare the geography dictionary to the actual gzip header, record count and competing selectors.'
    if table.get('row') == 50 and fmt == 'tar':
        return 'List the TAR pages. Match the sidecar to accepted page IDs before binding any uncovered data.'
    if table.get('row') == 46 and fmt == 'zip':
        return 'Match the archive and collection receipts to the suspected-drug Parquet parts. Resolve their source map.'
    if fmt in ('zip', 'tar', 'tar.gz') and not table.get('archive_member'):
        return 'Match the archive summary to native members and prior receipts. Bind only uncovered records.'
    return 'Inspect a sample. Add the missing reader or correct the selector, then run the original table ID.'


def classify(tables, work):
    """Use the ordinary planning functions with only the requested metadata."""
    if not tables:
        return {}
    with closing(sqlite3.connect(':memory:')) as catalog:
        catalog.execute('CREATE TABLE records(catalog,identity,source_row,asset_id,payload)')
        catalog.executemany("INSERT INTO records VALUES('tables',?,?,?,?)",
            ((t['table_id'], t['row'], t['asset_id'], json.dumps(t)) for t in tables))
        rows = sorted({t['row'] for t in tables})
        configs = discover_configurations(catalog, Path('.'), work, source_rows=rows)
        return {t['table_id']: [c['family'] for c in configs
                if c['source_row'] == t['row'] and selected_table(t, c)] for t in tables}


def audit(work):
    groups = defaultdict(list)
    states = Counter()
    def open_db(path):
        return sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    with closing(open_db(work / 'file-coverage.sqlite3')) as db, closing(
            open_db(work / 'inputs' / 'catalog.sqlite3')) as catalog:
        db.execute('BEGIN')
        catalog.execute('BEGIN')
        records = db.execute("""
            SELECT t.table_id, t.asset_id, a.source_row, t.identity_conflict, j.failed, j.held
            FROM tables t LEFT JOIN assets a USING(asset_id)
            LEFT JOIN journal_tables j USING(table_id) LEFT JOIN linked_tables l USING(table_id)
            WHERE NOT COALESCE(j.complete,0) AND NOT COALESCE(l.complete,0)
              AND NOT COALESCE(l.reference,0) ORDER BY a.source_row,t.table_id""")
        while True:
            batch = records.fetchmany(500)
            if not batch:
                break
            tables, status = [], {}
            for identity, asset, source, conflict, failed, held in batch:
                payloads = catalog.execute(
                    "SELECT payload FROM records WHERE catalog='tables' AND identity=? LIMIT 2", (identity,)).fetchall()
                record = json.loads(payloads[0][0]) if len(payloads)==1 else {}
                if (conflict or not source or not asset or record.get('row')!=source
                        or record.get('asset_id')!=asset or record.get('table_id')!=identity):
                    groups[(source,'missing binding','repair','Check table and source identity.')].append(identity)
                    states['repair'] += 1
                    continue
                status[identity] = 'retry-failed' if failed else 'retry-held' if held else 'ordinary'
                tables.append(record)
            routes = classify(tables, work)
            for table in tables:
                identity = table['table_id']
                families = routes[identity]
                if len(families)==1:
                    state, action = status[identity], families[0]
                elif families:
                    state, action = 'repair', 'Resolve ambiguous readers ' + ', '.join(families)
                else:
                    state, action = 'repair', next_step(table)
                states[state] += 1
                groups[(table['row'],table.get('format'),state,action)].append(identity)
        for asset, source in db.execute("""SELECT asset_id,source_row FROM assets
                WHERE table_count=0 AND NOT reference_without_tables AND state!='non_data_reference'"""):
            groups[(source,'unknown','asset','Identify native tables or link supporting documentation.')].append(asset)
            states['asset'] += 1
    return dict(scope='Current retained coverage. A planned route does not prove conversion.',
                counts=dict(states), group_count=len(groups), groups=[
                    dict(source_row=k[0],format=k[1],status=k[2],action=k[3],count=len(ids),examples=ids[:2])
                    for k, ids in sorted(groups.items(),key=lambda pair:-len(pair[1]))])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(audit(parser.parse_args().work)))
