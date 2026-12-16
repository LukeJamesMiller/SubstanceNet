"""Manage reproducible restoration-cache storage, not unique source material.

Called with the existing supervisor/coordinator locks and no active cache users.
Uses the cache's existing index. Does not scan/rewrite accepted Parquet, alter
originals, or move its journal. Transport release requires an owner-approved
preview and a verified retained archive. Inspection never hashes payloads.
"""
from contextlib import closing
import hashlib
import json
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


def _transport_routes(repository):
    """Use the same pinned, ordered archive sidecars as the installed reader."""
    import subprocess
    from substancenet_master_acs_sequence import ARCHIVES, ROOT
    from substancenet_master_catalog import require_digest
    from .retained import FROZEN_REVISION

    routes = []
    for year, fmt, digest, size in sorted(ARCHIVES.values()):
        name = f'All_Geographies_Not_Tracts_Block_Groups.{fmt}'
        path = ROOT + f'native-originals/{year}/{name}.sidecar.json'
        blob = subprocess.check_output(
            ['git', '--no-replace-objects', '-C', str(repository), 'cat-file', 'blob',
             FROZEN_REVISION + ':' + path],
            env=dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0'))
        metadata = json.loads(blob)
        if (metadata['year'], metadata['file_name'], metadata['sha256'], metadata['file_bytes']) != (
                year, name, digest, size):
            raise ValueError('Split archive identity differs from frozen reader')
        parts = []
        offset = 0
        for part in metadata['parts']:
            length = part['file_bytes']
            if type(length) is not int or length <= 0 or type(part['release_asset_id']) is not int:
                raise ValueError('Invalid release part identity')
            parts.append(dict(sha256=require_digest(part['sha256']), offset=offset, size=length,
                              release_asset_id=part['release_asset_id']))
            offset += length
        if offset != size or len(parts) < 2 or len({p['sha256'] for p in parts}) != len(parts):
            raise ValueError('Ambiguous split archive membership')
        routes.append(dict(sidecar=path, year=year, sha256=require_digest(digest), size=size, parts=parts))
    return routes


def _transport_object(db, roots, digest, size, *, part):
    """A cache receipt with unchanged identity is the proof of the existing digest."""
    import stat
    key = 'artifact:' + digest
    row = db.execute('SELECT path,identity,sha256,size_bytes FROM cache WHERE key=?', (key,)).fetchone()
    if not row or row[2:] != (digest, size):
        return None
    path = Path(row[0])
    if (path.name != digest or path.parent not in roots or path.resolve() != path
            or not path.is_file() or path.is_symlink()):
        return None
    info = path.stat()
    identity = stat_identity(path)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or identity['size'] != size or identity != json.loads(row[1])):
        return None
    if part:
        if info.st_nlink != 1 or db.execute(
                'SELECT 1 FROM cache WHERE (path=? OR sha256=?) AND key<>? LIMIT 1',
                (str(path), digest, key)).fetchone():
            return None
        if any(os.path.lexists(root / digest) for root in roots if root != path.parent):
            return None
        if (path.parent / 'relocations' / (digest + '.json')).exists():
            return None
        with path.open('rb') as stream:
            if stream.read(4) in (b'PAR1', b'PARE'):
                return None
    return dict(key=key, path=str(path), identity=identity, sha256=digest, size=size,
                allocated=info.st_blocks * 512)


def _transport_references(work, objects):
    """Check live registry inputs and adopted data using metadata only."""
    from substancenet_master_parallel import private_output_mount
    from .retained import readonly
    if not objects:
        return set()
    blocked = set()
    ids = {(v['identity']['device'], v['identity']['inode']): k for k, v in objects.items()}
    # Exact input paths and input inodes both matter, including bind-mount aliases.
    roots = [work, work / 'private-staging']
    mounted = private_output_mount(work)
    if mounted:
        roots.append(mounted)
    for root in roots:
        for directory in root.glob('*-batch'):
            registry = directory / 'provenance.sqlite'
            if not registry.exists():
                if (directory / 'MANIFEST.json').exists():
                    raise ValueError('Missing provenance registry for retained output')
                continue
            with readonly(registry) as index:
                for name, identity in index.execute('SELECT input_path,stat_json FROM materializations'):
                    entry = json.loads(identity)
                    match = ids.get((entry.get('device'), entry.get('inode')))
                    if match:
                        blocked.add(match)
                    if Path(name).name in objects:
                        blocked.add(Path(name).name)
                for (digest,) in index.execute('SELECT sha256 FROM artifacts WHERE sha256 IN (' +
                        ','.join('?' for _ in objects) + ')', tuple(objects)):
                    blocked.add(digest)
    for process in Path('/proc').glob('[0-9]*'):
        try:
            if process.stat().st_uid != os.getuid():
                continue
            for handle in (process / 'fd').iterdir():
                try:
                    info = handle.stat()
                except FileNotFoundError:
                    continue
                digest = ids.get((info.st_dev, info.st_ino))
                if digest:
                    blocked.add(digest)
        except (FileNotFoundError, ProcessLookupError):
            continue
    return blocked


def _transport_plan(db, work, repository, primary, run_id):
    """Select only unshared, recorded transport objects of retained complete originals."""
    from .retained import FROZEN_REVISION
    alternate = primary / ('master-cache-' + hashlib.sha256(str(work).encode()).hexdigest()[:20])
    roots = (work / 'inputs/cache/objects', alternate)
    groups, objects = [], {}
    routes = _transport_routes(repository)
    originals = {route['sha256'] for route in routes}
    for route in routes:
        archive = _transport_object(db, roots, route['sha256'], route['size'], part=False)
        if not archive:
            continue
        members = []
        for part in route['parts']:
            digest = part['sha256']
            candidate = _transport_object(db, roots, digest, part['size'], part=True)
            if candidate:
                if digest in objects or digest in originals:
                    raise ValueError('Shared transport membership is ambiguous')
                objects[digest] = candidate
                members.append(digest)
        if members:
            groups.append(dict(route=route, archive=archive, members=members))
    blocked = _transport_references(work, objects)
    for group in groups:
        group['members'] = [objects[d] for d in group['members'] if d not in blocked]
    return dict(run_id=run_id, revision=FROZEN_REVISION, work=str(work),
                groups=[g for g in groups if g['members']])


def _verify_assembly(group, allowed):
    """One sequential pass over the kept object proves exact recovery by byte range."""
    archive, route = group['archive'], group['route']
    path = Path(archive['path'])
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for part in route['parts']:
            length = part['size']
            segment = hashlib.sha256()
            while length:
                if not allowed():
                    raise RuntimeError('Owner control changed during verification')
                block = stream.read(min(4 * MIB, length))
                if not block:
                    raise ValueError('Incomplete retained archive')
                segment.update(block)
                digest.update(block)
                length -= len(block)
            if segment.hexdigest() != part['sha256']:
                raise ValueError('Frozen transport segment does not match the retained archive')
        if stream.read(1) or digest.hexdigest() != archive['sha256'] or stat_identity(path) != archive['identity']:
            raise ValueError('Changed or unverified archive')


def transport_storage(repository, work, task, primary, run_id, *, release=None, allowed=lambda: False):
    """Under supervisor and coordinator locks. A preview never authorizes a removal."""
    from .retained import readonly
    database = work / 'inputs/cache/cache.sqlite3'
    if database.is_symlink() or database.resolve() != database:
        raise ValueError('Unexpected cache index path')
    with readonly(database) as db:
        plan = _transport_plan(db, work, repository, primary, run_id)
    token = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    parts = [part for group in plan['groups'] for part in group['members']]
    volumes = {root.stat().st_dev: label for label, root in (('journal', work), ('primary', primary))}
    candidates = [dict(year=group['route']['year'],
                       volume=volumes.get(part['identity']['device'], 'other'),
                       part_sha256=part['sha256'], allocated_bytes=part['allocated'])
                  for group in plan['groups'] for part in group['members']]
    report = dict(state='preview', run_id=run_id, preview_sha256=token if parts else None,
                  candidates=candidates,
                  candidate_parts=len(parts), candidate_allocated_bytes=sum(p['allocated'] for p in parts),
                  candidate_gib=round(sum(p['allocated'] for p in parts) / GIB, 3),
                  removed_parts=0, released_allocated_bytes=0,
                  retained='Assembled originals, outputs, source maps and recovery records')
    if release is None:
        return report
    if not parts or release != token or not allowed():
        raise ValueError('A matching current transport preview and owner authorization are required')
    for group in plan['groups']:
        _verify_assembly(group, allowed)
    # Keep proof of every recovery range even if interrupted between removals.
    receipt = task / 'next-agent/storage' / (token + '.json')
    before = [shutil.disk_usage(p).free for p in (primary, work)]
    with closing(sqlite3.connect(database.as_uri() + '?mode=rw', uri=True, timeout=60)) as db:
        db.execute('BEGIN IMMEDIATE')
        if _transport_plan(db, work, repository, primary, run_id) != plan:
            raise ValueError('Cache or live references changed after preview')
        proof = dict(plan=plan, verified_utc=now(), removed=[], preview_sha256=token)
        write(receipt, proof)
        for group in plan['groups']:
            archive = group['archive']
            for member in group['members']:
                path = Path(member['path'])
                if (not allowed() or path.resolve() != path or path.stat().st_nlink != 1
                        or stat_identity(path) != member['identity']
                        or stat_identity(archive['path']) != archive['identity']):
                    raise ValueError('Owner controls or cache identities changed during release')
                # Cache lookup already treats an absent file as a miss. Keep the
                # original digest, cache key, size and stat receipt for recovery.
                path.unlink()
                sync_dir(path.parent)
                proof['removed'].append(member['sha256'])
                write(receipt, proof)
                report['removed_parts'] += 1
                report['released_allocated_bytes'] += member['allocated']
    after = [shutil.disk_usage(p).free for p in (primary, work)]
    report.update(state='released', receipt=str(receipt), primary_free_delta_bytes=after[0]-before[0],
                  journal_free_delta_bytes=after[1]-before[1])
    write(receipt, dict(proof, result=report, finished_utc=now()))
    return report
