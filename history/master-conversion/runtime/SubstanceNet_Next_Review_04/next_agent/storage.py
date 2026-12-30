"""Manage reproducible restoration-cache storage, not unique source material.

Called with the existing supervisor/coordinator locks and no active cache users.
Uses the cache's existing index. Does not scan/rewrite accepted Parquet, alter
originals, or move its journal. Only the bytes actually relocated are hashed.
"""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile

from .state import write, now

MIB = 2**20
GIB = 2**30


def digest_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * MIB), b''):
            digest.update(block)
    return digest.hexdigest()


def stat_identity(path):
    stat = Path(path).stat()
    return dict(device=stat.st_dev, inode=stat.st_ino, size=stat.st_size,
                mtime_ns=stat.st_mtime_ns, ctime_ns=stat.st_ctime_ns)


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def alternate_cache(work, primary):
    """Stable per-task path; no symlinking the whole master across volumes."""
    work, primary = Path(work).resolve(), Path(primary).resolve()
    alternate = primary / ('master-cache-' + hashlib.sha256(str(work).encode()).hexdigest()[:20])
    alternate.mkdir(parents=True, exist_ok=True, mode=0o700)
    if alternate.is_symlink() or alternate.resolve() != alternate or alternate.stat().st_uid != os.getuid():
        raise ValueError('Alternate cache location is not an owned ordinary directory')
    return alternate


def relocate(work, destination, target_free_bytes, *, reserve_bytes=512*MIB, progress=print):
    """Copy identified restorable non-Parquet objects, verify, redirect cache.

    Return partial results if capacity is exhausted. Old locators continue to
    resolve via aliases; accepted Parquet/reference-adopted objects stay put.
    This is a cache operation and must not be run with active conversion jobs.
    """
    import json
    work, destination = Path(work).resolve(), Path(destination).resolve()
    cache = work / 'inputs' / 'cache'
    database = cache / 'cache.sqlite3'
    objects = cache / 'objects'
    if not database.is_file():
        return {'state': 'no_existing_cache', 'moved_bytes': 0}
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    if cache.stat().st_dev == destination.stat().st_dev:
        return {'state': 'same_filesystem', 'moved_bytes': 0, 'free_bytes': shutil.disk_usage(cache).free}
    moved, issues = 0, []
    skipped = {}
    def skip(reason):
        skipped[reason] = skipped.get(reason, 0) + 1
    with closing(sqlite3.connect(database, timeout=60)) as db:
        rows = db.execute('SELECT path,sha256,size_bytes,identity FROM cache GROUP BY path ORDER BY size_bytes DESC').fetchall()
        for name, checksum, size, identity in rows:
            if shutil.disk_usage(cache).free >= target_free_bytes:
                break
            source = Path(name)
            if not source.is_relative_to(objects) or source.is_symlink() or not source.is_file():
                skip("not an ordinary object in the old cache")
                continue
            if not isinstance(checksum, str) or len(checksum) != 64 or any(c not in '0123456789abcdef' for c in checksum):
                skip('invalid digest')
                continue
            before = stat_identity(source)
            if source.stat().st_nlink != 1 or before['size'] != size or before != json.loads(identity):
                skip('hardlink or stale cache identity')
                continue
            with source.open('rb') as stream:
                # Reference adoption uses existing Parquet paths/stat identities.
                if stream.read(4) in (b'PAR1', b'PARE'):
                    skip('reference Parquet')
                    continue
            if shutil.disk_usage(destination).free < size + reserve_bytes:
                skip("alternate capacity")
                continue
            target = destination / checksum
            fd, temporary = tempfile.mkstemp(prefix='.copy-', dir=destination)
            temp = Path(temporary)
            alias = source.with_name('.relocated-' + checksum)
            try:
                digest = hashlib.sha256()
                with os.fdopen(fd, 'wb') as output, source.open('rb') as incoming:
                    for block in iter(lambda: incoming.read(4*MIB), b''):
                        output.write(block)
                        digest.update(block)
                    output.flush()
                    os.fsync(output.fileno())
                if digest.hexdigest() != checksum or stat_identity(source) != before:
                    raise ValueError('Cache source does not match its retained receipt')
                if target.exists():
                    # Never replace an existing inode that may have references.
                    if target.is_symlink() or target.stat().st_size != size or digest_file(target) != checksum:
                        raise ValueError('Conflicting alternate cache object')
                else:
                    os.replace(temp, target)
                    sync_dir(destination)
                # The new object is durable before any old path is changed.
                receipt_path = destination / 'relocations' / (checksum + '.json')
                write(receipt_path, {'source': str(source), 'destination': str(target), 'sha256': checksum,
                                     'bytes': size, 'state': 'copied', 'recorded_utc': now()})
                with db:
                    db.execute('UPDATE cache SET path=?,identity=? WHERE path=? AND sha256=? AND size_bytes=?',
                               (str(target), json.dumps(stat_identity(target), sort_keys=True, separators=(',', ':')), name, checksum, size))
                # No deletion of a unique source: atomically replace a verified
                # cache copy with an alias only after the durable verified copy.
                alias.unlink(missing_ok=True)
                alias.symlink_to(target)
                os.replace(alias, source)
                sync_dir(source.parent)
                moved += size
                write(receipt_path, {'source': str(source), 'destination': str(target), 'sha256': checksum,
                                     'bytes': size, 'state': 'relocated', 'recorded_utc': now()})
                progress(f'Storage: relocated {size:,} bytes; {moved:,} total; free {shutil.disk_usage(cache).free:,}')
            except (OSError, ValueError, sqlite3.Error) as error:
                issues.append({'path': str(source), 'error': f'{type(error).__name__}: {error}'})
            finally:
                temp.unlink(missing_ok=True)
                alias.unlink(missing_ok=True)
    free = shutil.disk_usage(cache).free
    return {'state': 'target_met' if free >= target_free_bytes else 'partial', 'moved_bytes': moved,
            'free_bytes': free, 'alternate_free_bytes': shutil.disk_usage(destination).free,
            'alternate': str(destination), 'issues': issues, 'skipped_by_reason': skipped}
