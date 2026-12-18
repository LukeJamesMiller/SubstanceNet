"""Release verified ACS transport parts under the stopped master locks.

Keep both originals, the entire index, all receipts and all Parquet files.
The package pins the ordered ranges from the frozen 2017 and 2018 sidecars.
"""
from contextlib import closing, contextmanager, ExitStack
from datetime import datetime, timezone
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import stat
import tempfile

GIB = 1024**3


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _plain(path):
    _require(path.resolve() == path and not path.is_symlink() and path.is_file(),
             'Expected an ordinary local file: ' + str(path))
    return path


def _stat(path):
    info = _plain(path).stat()
    _require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid(),
             'Unexpected file owner or type: ' + str(path))
    return _identity(info)


def _identity(info):
    return dict(device=info.st_dev, inode=info.st_ino, size=info.st_size,
                mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)


@contextmanager
def _exclusive_part(path, expected):
    """Briefly ask the kernel for exclusive access to this exact, read-only handle."""
    if not all(hasattr(fcntl, name) for name in ('F_SETLEASE', 'F_GETLEASE')):
        yield None, 'file leases unavailable in this Python build'
        return
    with ExitStack() as stack:
        # This single-threaded utility checks pending lease breaks with F_GETLEASE.
        # Close the descriptor (and its lease) before restoring the SIGIO handler.
        previous = signal.signal(signal.SIGIO, signal.SIG_IGN)
        stack.callback(signal.signal, signal.SIGIO, previous)
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
            stack.callback(os.close, fd)
            info = os.fstat(fd)
            _require(_identity(info) == expected and info.st_nlink == 1
                     and stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid(),
                     'Transport identity changed before reader check')
            fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_WRLCK)
        except OSError as error:
            reason = ('file busy or lease refused' if error.errno in (errno.EAGAIN, errno.EBUSY)
                      else 'exclusive file check unavailable')
            yield None, f"{reason} ({errno.errorcode.get(error.errno, error.errno)})"
        else:
            yield fd, None


def _reader_conflict(fd, reason):
    if reason:
        return reason
    try:
        if fcntl.fcntl(fd, fcntl.F_GETLEASE) != fcntl.F_WRLCK:
            return 'another process requested access'
    except OSError as error:
        return f"cannot confirm exclusive access ({errno.errorcode.get(error.errno, error.errno)})"
    return None


def _validate(routes):
    _require(len(routes) == 2 and {r['year'] for r in routes} == {2017, 2018},
             'Expected the two ACS originals')
    ids = set()
    for route in routes:
        _require(len(route['parts']) == 4, 'Expected four parts per original')
        for item in [route, *route['parts']]:
            key = item['sha256']
            _require(re.fullmatch('[0-9a-f]{64}', key) and key not in ids
                     and type(item['size']) is int and item['size'] > 0,
                     'Invalid or repeated cache identity')
            ids.add(key)
        offset = 0
        for part in route['parts']:
            _require(part['offset'] == offset, 'Invalid transport offsets')
            offset += part['size']
        _require(offset == route['size'], 'Transport sizes disagree')


def _registered(db, cache, item, *, part):
    digest = item['sha256']
    path = cache / digest
    identity = _stat(path)
    record = db.execute('SELECT path,identity,sha256,size_bytes FROM cache WHERE key=?',
                        ('artifact:' + digest,)).fetchone()
    _require(record and record[0] == str(path) and record[2:] == (digest, item['size'])
             and identity['size'] == item['size'] and json.loads(record[1]) == identity,
             'Cache entry is missing, stale or moved: ' + digest[:12])
    if part:
        _require(path.stat().st_nlink == 1 and not os.path.lexists(cache/'relocations'/(digest+'.json')),
                 'Linked or relocated part: ' + digest[:12])
        _require(not db.execute('SELECT 1 FROM cache WHERE (path=? OR sha256=?) AND key<>? LIMIT 1',
                    (str(path), digest, 'artifact:'+digest)).fetchone(), 'Shared cache key: ' + digest[:12])
        with path.open('rb') as handle:
            _require(handle.read(4) not in (b'PAR1', b'PARE'), 'Parquet input is protected')
    return identity


def _older_input(path, saved, current):
    """An old inode number alone is inconclusive. Require independent differences."""
    return (os.path.isabs(path)
            and all(type(saved.get(k)) is int for k in ('size', 'mtime_ns', 'ctime_ns'))
            and 0 <= saved['size'] != current['size']
            and 0 < saved['mtime_ns'] < current['mtime_ns']
            and 0 < saved['ctime_ns'] < current['ctime_ns'])


def _dependencies(work, parts):
    """Identify individual dependencies. Registry errors still stop the operation."""
    inodes = {(v['device'], v['inode']): key for key, v in parts.items()}
    protected, older, resolved = {}, {}, {}

    def keep(key, reason):
        protected.setdefault(key, set()).add(reason)

    def live_target(path):
        if path not in resolved:
            try:
                item = os.stat(path)
            except FileNotFoundError:
                resolved[path] = None
            else:
                resolved[path] = inodes.get((item.st_dev, item.st_ino))
        return resolved[path]

    for root in (work, work/'private-staging', work/'private-staging/home-output'):
        if not root.exists():
            continue
        _require(root.resolve() == root, 'Linked output directory')
        for directory in root.iterdir():
            if not directory.name.endswith('-batch') or not directory.is_dir():
                continue
            registry = directory / 'provenance.sqlite'
            if not os.path.lexists(registry):
                _require(not (directory/'MANIFEST.json').exists(), 'Missing active output registry')
                continue
            uri = _plain(registry).as_uri() + '?mode=ro'
            family = directory.name
            with closing(sqlite3.connect(uri, uri=True, timeout=30)) as conn:
                for path, raw in conn.execute('SELECT input_path,stat_json FROM materializations'):
                    info = json.loads(raw)
                    _require(path and isinstance(info, dict), 'Invalid input record in ' + family)
                    name = os.path.basename(path)
                    if name in parts:
                        keep(name, 'saved input name in ' + family)
                    live = live_target(path)
                    if live:
                        keep(live, 'live input in ' + family)
                    key = inodes.get((info.get('device'), info.get('inode')))
                    if key and key not in (name, live):
                        if _older_input(path, info, parts[key]):
                            older[key] = older.get(key, 0) + 1
                        else:
                            keep(key, 'matching or uncertain input identity in ' + family)
                tokens = ','.join('?' for _ in parts)
                for key, in conn.execute('SELECT DISTINCT sha256 FROM artifacts WHERE sha256 IN (' +
                                         tokens + ')', tuple(parts)):
                    keep(key, 'registered artifact in ' + family)
    return protected, older


def _select(work, cache, groups, parts, report):
    """Later checks can narrow the selection, never add a part back."""
    protected, older = _dependencies(work, parts)
    reasons = report['protection_reasons']
    for key, why in protected.items():
        reasons[key] = sorted(set(reasons.get(key, ())) | why)
    report['older_input_matches'] = older
    selected = []
    for route, original, members in groups:
        available = []
        for part in members:
            key = part['sha256']
            label = f"{route['year']} {key[:12]}"
            if key not in reasons:
                with _exclusive_part(cache/key, parts[key]) as guard:
                    conflict = _reader_conflict(*guard)
                    if conflict:
                        reasons[key] = [conflict]
            if key in reasons:
                print('Keep', label, '-', ', '.join(reasons[key]), flush=True)
            else:
                available.append(part)
                if key in older:
                    print(label, '-', older[key], 'older input records with a different path, size and times.',
                          flush=True)
        if available:
            selected.append((route, original, available))
    report['protected_parts'] = len(reasons)
    count = len(parts) - len(reasons)
    print(f"{count} eligible, {len(reasons)} protected.", flush=True)
    if not count:
        print('All remaining parts are protected. No files removed.', flush=True)
    return selected


def _verify(cache, route, members, marker):
    """Compare existing parts directly with their archive ranges in a single pass."""
    print(f"Checking {route['year']} archive and {len(members)} cached parts...", flush=True)
    full = hashlib.sha256()
    with (cache / route['sha256']).open('rb') as source:
        for part in route['parts']:
            digest, left = part['sha256'], part['size']
            segment = hashlib.sha256()
            with ExitStack() as stack:
                other = stack.enter_context((cache/digest).open('rb')) if digest in members else None
                while left:
                    _require(marker.is_file(), 'Stop marker withdrawn')
                    data = source.read(min(left, 4 * 1024**2))
                    _require(data, 'Short archive')
                    if other:
                        _require(other.read(len(data)) == data, 'Transport bytes differ from archive')
                    segment.update(data)
                    full.update(data)
                    left -= len(data)
                _require(not other or not other.read(1), 'Unexpected extra transport bytes')
            _require(segment.hexdigest() == digest, 'Archive segment differs from sidecar')
            print(f"  {route['year']} range {digest[:12]} verified", flush=True)
        _require(not source.read(1) and full.hexdigest() == route['sha256'], 'Archive SHA-256 differs')


def _sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    _require(path.resolve() == path and not path.is_symlink(), 'Unexpected proof location')
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as handle:
            json.dump(data, handle, sort_keys=True, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
        _sync(path.parent)
    finally:
        Path(temp).unlink(missing_ok=True)


def release(home, work, task, routes, marker, *, apply=False):
    """Caller holds the owner, controller and conversion coordinator locks."""
    _validate(routes)
    _plain(marker)
    cache = home/'.substancenet-runtime'/('master-cache-' + hashlib.sha256(str(work).encode()).hexdigest()[:20])
    _require(cache.resolve() == cache and cache.is_dir(), 'Primary cache is missing or linked')
    store = work/'inputs/cache'
    database = _plain(store/'cache.sqlite3')
    before = shutil.disk_usage(cache).free
    report = dict(candidate_parts=0, removed_parts=0, protected_parts=0, protection_reasons={},
                  candidate_allocated_bytes=0,
                  released_allocated_bytes=0, primary_free_before=before, primary_free_after=before)
    groups, parts = [], {}
    with ExitStack() as stack:
        db = stack.enter_context(closing(sqlite3.connect(
            database.as_uri() + ('?mode=rw' if apply else '?mode=ro'), timeout=30, uri=True)))
        for route in routes:
            members = [p for p in route['parts'] if os.path.lexists(cache / p['sha256'])]
            if not members:
                continue
            for obj in [route, *members]:
                lock = store/'locks'/(obj['sha256']+'.lock')
                if os.path.lexists(lock):
                    stream = stack.enter_context(_plain(lock).open('rb'))
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            original = _registered(db, cache, route, part=False)
            for part in members:
                digest = part['sha256']
                _require(not os.path.lexists(store/'objects'/digest), 'Additional cache location for part')
                parts[digest] = _registered(db, cache, part, part=True)
                report['candidate_allocated_bytes'] += (cache/digest).stat().st_blocks * 512
            groups.append((route, original, members))
        report['candidate_parts'] = len(parts)
        if not parts:
            print('No matching split parts remain on the primary volume.')
            return report
        print(f"Found {len(parts)} candidate parts ({report['candidate_allocated_bytes']/GIB:.3f} GiB allocated).",
              flush=True)
        groups = _select(work, cache, groups, parts, report)
        if not groups:
            return report
        if not apply:
            print('Preview only. Content checks run before removal.')
            return report
        for route, _, members in groups:
            _verify(cache, route, {p['sha256'] for p in members}, marker)
        db.execute('BEGIN IMMEDIATE')
        groups = _select(work, cache, groups, parts, report)
        if not groups:
            return report
        for route, original, members in groups:
            _require(_registered(db, cache, route, part=False) == original, 'Retained archive changed')
            for part in members:
                _require(_registered(db, cache, part, part=True) == parts[part['sha256']], 'Transport part changed')
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        receipt = task/'next-agent/storage'/('acs-parts-'+timestamp+'.json')
        evidence = dict(verified_utc=timestamp, cache=str(cache), routes=routes, identities=parts,
                        protection_reasons=report['protection_reasons'],
                        older_input_matches=report['older_input_matches'],
                        originals={r['sha256']:o for r,o,_ in groups}, removed=[])
        _write(receipt, evidence)
        print('Verified both source and transport identities. Local receipt:', receipt, flush=True)
        for route, original, members in groups:
            for part in members:
                digest = part['sha256']
                path = cache / digest
                _plain(marker)
                _require(_stat(cache/route['sha256']) == original and _stat(path) == parts[digest]
                         and path.stat().st_nlink == 1 and not os.path.lexists(store/'objects'/digest)
                         and not os.path.lexists(cache/'relocations'/(digest+'.json')),
                         'Cache identity changed during cleanup')
                with _exclusive_part(path, parts[digest]) as guard:
                    info = path.stat(follow_symlinks=False)
                    _require(_identity(info) == parts[digest] and info.st_nlink == 1,
                             'Cache identity changed during reader check')
                    _plain(marker)
                    conflict = _reader_conflict(*guard)
                    if conflict:
                        report['protection_reasons'][digest] = [conflict]
                        report['protected_parts'] += 1
                        print('Keep', route['year'], digest[:12], '-', conflict, flush=True)
                        continue
                    path.unlink()
                allocated = info.st_blocks * 512
                _sync(cache)
                report['removed_parts'] += 1
                report['released_allocated_bytes'] += allocated
                evidence['removed'].append(digest)
                _write(receipt, evidence)
        db.rollback()  # This lock protects the lookup. No cache entry was edited.
    after = shutil.disk_usage(cache).free
    report.update(primary_free_after=after, primary_free_delta_bytes=after-before, receipt=str(receipt))
    _write(receipt, dict(evidence, result=report))
    print(f"Released {report['removed_parts']} verified split parts. Primary free {before/GIB:.3f} -> {after/GIB:.3f} GiB "
          f"(measured change {(after-before)/GIB:+.3f} GiB). Retained both assembled archives.", flush=True)
    return report
