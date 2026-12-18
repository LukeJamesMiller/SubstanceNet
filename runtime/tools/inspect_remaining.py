"""Read retained file counts and compare the 2016 Alaska projection with accepted ACS data.

Use the installed Parquet Python. No network, model requests, controller changes,
coverage edits or new data files. Run between conversion passes.
"""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

import pyarrow.parquet as parquet


WORK = Path('/mnt/substancenet_data/parquet-master/517bfebe48b5ebafe1c6')
TABLE = 'row-47-table-9a73ff8345148b1a61c14b42'
ARCHIVE = '7f6509ff865ae7e82ccfce479b9ed6dc449a3231fd4db6b37de14a10400226f8'
DERIVED = 'row-47-asset-5097b6d7dc5b76308c7fb527'
ORDINAL = '__substancenet_native_record_ordinal'
MEMBER = 'geo/g20165ak.csv'

# Reproduce with row_47/2012-2016/ak/geography.csv.gz at frozen commit
# 6dd302787fbf6995ac15d32c2b5fc8e37192d8e3. The gzip SHA-256 is
# dc5cc7dd85a19a200e3b50eb1447a454320fd93bfab784c77d4cb616d71003e6.
# Read as UTF-8 CSV. Normalize only BLANK_032 etc. in the header to BLANK_32.
# Hash the ordered names and the sorted list of rows independently. Keep every
# field as text, including empty strings, and preserve duplicate rows.
HEADER = '5fd0dd52e4d16ec40138b48de3b61f7a5145d382bea028ee76c660f40bc72dc2'
COUNTIES = '8f686847d130578398913d3559024c967e5bf7d93b7bf79c51684124718cca81'


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def database(path):
    return closing(sqlite3.connect(path.resolve(strict=True).as_uri() + '?mode=ro',
                                   uri=True, timeout=15))


def inside(root, name):
    path = (root / name).resolve(strict=True)
    require(path.is_relative_to(root), 'Receipt path is outside its output directory')
    return path


def report(work):
    with database(work/'file-coverage.sqlite3') as db:
        db.execute('BEGIN')
        print('Source | pending / partial / blocked files | pending / blocked tables | no table ID')
        for row in db.execute("""
            SELECT source_row, SUM(state='pending'), SUM(state='partial'), SUM(state='blocked'),
                SUM(pending_tables), SUM(blocked_tables), SUM(table_count=0)
            FROM assets WHERE state IN ('pending','partial','blocked')
            GROUP BY source_row ORDER BY source_row"""):
            print('  {:02d}   | {:2d} / {:2d} / {:2d}                     | {:2d} / {:2d}                   | {:2d}'.format(*row))
        ids = [r[0] for r in db.execute("""
            SELECT t.table_id FROM tables t LEFT JOIN journal_tables j USING(table_id)
            LEFT JOIN linked_tables l USING(table_id) WHERE t.asset_id=?
            AND NOT COALESCE(j.complete,0) AND NOT COALESCE(l.complete,0)
            AND NOT COALESCE(l.reference,0) ORDER BY t.table_id""", (DERIVED,))]
        print('Open Alaska geography IDs', ', '.join(ids) or 'none')
    with database(work/'parallel_batches.sqlite3') as journal:
        count, rows = journal.execute("""
            SELECT COUNT(*), COALESCE(SUM(n),0) FROM (
                SELECT task_id, MAX(rows) AS n FROM jobs
                WHERE state='validated' AND (task_id LIKE 'row-50-table-%' OR family LIKE 'row-50-%')
                AND family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved'
                GROUP BY task_id)""").fetchone()
        print(f'FCC validated journal tasks {count:,}, reported rows {rows:,} including metadata')
    entry = work/'master-entrypoint.json'
    if entry.is_file():
        manifest = json.loads(entry.read_bytes())
        print('Source map', manifest.get('created_utc'), 'tables', manifest['counts']['tables'])


def check_geography(work):
    work = work.resolve(strict=True)
    with database(work/'parallel_batches.sqlite3') as journal:
        receipts = journal.execute("""
            SELECT family,payload FROM jobs WHERE task_id=? AND state='validated'
            AND family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved'""",
            (TABLE,)).fetchall()
    require(len(receipts) == 1, f'Expected one accepted 2016 geography job, found {len(receipts)}')
    family, payload = receipts[0]
    job = json.loads(payload)
    private = work/'private-staging'/(family + '-batch')
    default_root = private if private.is_dir() else work/(family + '-batch')
    root = inside(work, job.get('output_root') or default_root)
    table = json.loads(inside(root, job['manifest']).read_bytes())
    desc = table['descriptor']
    require(desc['table_id'] == TABLE and desc['artifact']['sha256'] == ARCHIVE,
            'Accepted geography source differs from the frozen 2016 ZIP')
    fields = sorted(desc['fields'], key=lambda f: f['native_position'])
    require([f['native_position'] for f in fields] == list(range(1,54)) and
            digest([f['native_name'] for f in fields]) == HEADER,
            'Native field positions or names differ from the 2016 template')
    cols = [ORDINAL] + [f.get('physical_column') or f['master_column'] for f in fields]
    runs = [(a,b) for a,b,outer,name in table['record_identity']['nested_member_runs']
            if outer is None and name == MEMBER]
    require(len(runs) == 1 and runs[0][0] > 0 and runs[0][1]-runs[0][0]+1 == 3634,
            'Expected one 3,634-record Alaska native member')
    first, last = runs[0]
    require(len(table['data_files']) == 1, 'Expected one retained geography Parquet file')
    data = inside(root, table['data_files'][0]['relative_path'])
    counties, locators = [], {}
    with parquet.ParquetFile(data) as source:
        require(source.schema_arrow.names == cols, 'Physical columns differ from the accepted manifest')
        offset = 0
        for i in range(source.num_row_groups):
            length = source.metadata.row_group(i).num_rows
            if offset >= last:
                break
            if offset + length >= first:
                start = max(first-1-offset, 0)
                stop = min(last-offset, length)
                block = source.read_row_group(i, use_threads=False).slice(start, stop-start)
                values = zip(*(c.to_pylist() for c in block.columns))
                for expected, row in enumerate(values, offset+start+1):
                    require(row[0] == expected and row[1:3] == ('ACSSF','AK'),
                            'Native ordinal or jurisdiction does not match the Alaska member')
                    if row[3:5] == ('050','00'):
                        counties.append(row[1:])
                        locators[row[5]] = expected
            offset += length
        require(offset >= last, 'Truncated geography Parquet')
    require(len(counties) == 29 and all(isinstance(v,str) for r in counties for v in r)
            and digest(sorted(counties)) == COUNTIES,
            f'Alaska content differs from the 29-row derived file. Found {len(counties)} county records.')
    print(f'AK MATCH | 29 county rows x 53 fields | {MEMBER} | complete member ordinals {first} through {last}')
    # The frozen CSV is ordered by LOGRECNO from 0000013 to 0000041.
    # Use the actual native ordinal, which need not equal LOGRECNO.
    return [locators[f'{code:07d}'] for code in range(13,42)]


if __name__ == '__main__':
    try:
        report(WORK)
        check_geography(WORK)
    except (ValueError, KeyError, IndexError, TypeError, OSError, sqlite3.Error) as error:
        sys.exit(f'Inspection incomplete. No coverage changed. {error}')
