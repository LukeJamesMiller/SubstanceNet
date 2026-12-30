"""Read the retained row 50 catalog, journal and cache receipts. No data transfers."""
from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3

CSV = 'row-50-table-683096e96b1c4a5bfad00a36'


def database(path):
    db = sqlite3.connect(path.resolve(strict=True).as_uri() + '?mode=ro', uri=True, timeout=15)
    db.execute('BEGIN')
    return closing(db)


def resident(cache, digest, size):
    for name, raw in cache.execute('SELECT path,identity FROM cache WHERE sha256=? AND size_bytes=?',
                                   (digest, size)):
        try:
            path = Path(name)
            item = path.lstat()
            if (item.st_size == size and not path.is_symlink() and path.is_file()
                    and json.loads(raw) == dict(device=item.st_dev, inode=item.st_ino, size=item.st_size,
                                               mtime_ns=item.st_mtime_ns, ctime_ns=item.st_ctime_ns)):
                return True
        except (OSError, ValueError, TypeError):
            continue
    return False


def report(work):
    work = Path(work)
    with database(work/'inputs/catalog.sqlite3') as catalog:
        tables = catalog.execute("""SELECT identity, asset_id, json_extract(payload,'$.format'),
            json_extract(payload,'$.name'), json_extract(payload,'$.row_count')
            FROM records WHERE catalog='tables' AND source_row=50""").fetchall()
        archives = {k:(d,s,n) for k,d,s,n in catalog.execute("""SELECT identity,
            json_extract(payload,'$.sha256'), json_extract(payload,'$.size_bytes'), json_extract(payload,'$.path')
            FROM records WHERE catalog='assets' AND source_row=50 AND json_extract(payload,'$.format')='tar'""")}
    tar = {t for t,a,f,n,r in tables if f == 'tar'}
    meta = {t for t,a,f,n,r in tables if f == 'json'}
    observations = sum(r for t,a,f,n,r in tables if f == 'tar' and n != 'metadata_identity')
    matched = (len(tables) == len({t for t,*_ in tables}) == 3356 and len(meta) == 3331
               and len(tar) == 24 and len(archives) == 12 and observations == 583627489
               and any(t == CSV and f == 'csv.gz' and r == 70340694 for t,a,f,n,r in tables)
               and all(sorted(n for t,a,f,n,r in tables if f == 'tar' and a == k) == [name,'metadata_identity']
                       for k,(_,_,name) in archives.items()))
    validated, active = {}, set()
    with database(work/'parallel_batches.sqlite3') as journal:
        for t,*_ in tables:
            for state, rows in journal.execute("""SELECT state,rows FROM jobs WHERE task_id=?
                    AND family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved'""", (t,)):
                if state == 'validated':
                    matched &= validated.setdefault(t, rows) == rows
                if t in tar and state in ('planned','running','output_written'):
                    active.add(t)
    with database(work/'file-coverage.sqlite3') as coverage:
        linked = {t for t in tar if coverage.execute(
            'SELECT 1 FROM linked_tables WHERE table_id=? AND (complete OR reference)', (t,)).fetchone()}
    matched &= validated == {CSV:70340694, **dict.fromkeys(meta,1)} and not active and not linked
    sizes = [s for d,s,n in archives.values()]
    with database(work/'inputs/cache/cache.sqlite3') as cache:
        cached = [s for d,s,n in archives.values() if resident(cache,d,s)]
    print('FCC', 'MATCH' if matched else 'REVIEW', f'| {len(validated):,} validated tasks | December 2017 CSV '
          f'{validated.get(CSV,0):,} rows | JSON metadata {sum(validated.get(t,0) for t in meta):,} rows')
    print(f'FCC | {len(archives)} TARs | {observations:,} listed observations | {len(tar)} selectors | '
          f'{len(tar.intersection(validated))} validated, {len(linked)} linked, {len(active)} active')
    print(f'FCC input cache | {len(cached)}/{len(sizes)} current receipts | {sum(cached):,}/{sum(sizes):,} bytes')
    print(f'Free bytes | primary {shutil.disk_usage(Path.home()).free:,} | data {shutil.disk_usage(work).free:,}')
    return matched
