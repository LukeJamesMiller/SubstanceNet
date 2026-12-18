"""Measure workspace use. Release only the disposable verified FCC pilot TAR after both jobs commit."""
from collections import Counter
import hashlib
from itertools import islice
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess

from contextlib import closing
import fcntl
import hmac
import secrets
import sqlite3
import time

from apply_format_support import STATE, TASK
from transport_release import (_exclusive_part, _identity, _plain, _reader_conflict,
                               _registered, _require, _stat, _sync, _write)

TIME_LIMIT = 12
MAX_ROOTS = 2048
GENERATIONS = re.compile(r'[0-9a-f]{32}')


def _small(path, limit=65536):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        raise ValueError('Unexpected metadata file')
    return path.read_bytes()


def report(home, work):
    """Report allocation, not estimated savings. Do not traverse output batches."""
    home, work = Path(home).resolve(), Path(work).resolve()
    volumes = {home.stat().st_dev: 'primary', work.stat().st_dev: 'data'}
    if len(volumes) == 1:
        volumes[home.stat().st_dev] = 'shared'
    output = work/'private-staging/home-output'
    location = volumes.get((output if output.is_dir() else work).stat().st_dev, 'other')
    print(f'Free bytes | primary {shutil.disk_usage(home).free:,} | data {shutil.disk_usage(work).free:,}'
          f' | output on {location}', flush=True)
    roots, seen = {}, set()
    parents, incomplete = [], set()

    def children(path):
        try:
            if path.resolve() != path:
                incomplete.add('linked directory')
                return
            with os.scandir(path) as it:
                for i, child in enumerate(islice(it, MAX_ROOTS+1)):
                    if i == MAX_ROOTS:
                        incomplete.add('directory limit')
                        break
                    yield Path(child.path)
        except FileNotFoundError:
            pass
        except (OSError, RuntimeError):
            incomplete.add('unreadable directory')

    def include(path, label):
        try:
            info = path.lstat()
            dev = info.st_dev
            if stat.S_ISLNK(info.st_mode) or dev not in volumes or path.resolve() != path:
                incomplete.add(label)
                return
            if (dev, info.st_ino) in seen:
                return
            if len(roots) >= MAX_ROOTS or any(path.is_relative_to(p) for p in parents):
                incomplete.add(label)
                return
            seen.add((dev, info.st_ino))
            roots[path] = (dev, label)
        except FileNotFoundError:
            pass
        except (OSError, RuntimeError):
            incomplete.add(label)

    runtime = home/'.substancenet-runtime'
    cache = runtime/('master-cache-'+hashlib.sha256(str(work).encode()).hexdigest()[:20])
    include(cache, 'cache')
    include(work/'inputs/cache', 'cache')
    inputs = ('extract', 'extracted', 'extracts', 'extractions', 'scratch', 'tmp')
    for path in children(work/'inputs'):
        if path.name != 'cache':
            include(path, 'extracts' if path.name in inputs else 'other inputs')
    for path in (work, work/'private-staging'):
        for name in inputs:
            include(path/name, 'extracts')
    try:
        current = json.loads(_small(work/'master-entrypoint.json'))['generation']
        if not isinstance(current, str) or not GENERATIONS.fullmatch(current):
            raise ValueError('Unknown generation')
    except (OSError, ValueError, KeyError, TypeError):
        current = None
    for base in (work/'source-map', home/'.substancenet-private'/('master-'+work.name+'-source-map')):
        for folder in children(base):
            if GENERATIONS.fullmatch(folder.name):
                category = ('active map' if folder.name == current else 'older maps') if current else 'maps'
                include(folder, category)

    repo = home/'SubstanceNet'
    include(repo/'.git/objects', 'Git objects')
    include(repo, 'checkout')
    sessions = runtime/'e9ec1268e482f85d/parquet-master'/work.name/'next-agent/sessions'
    parents.extend([repo, cache, work/'inputs', output])
    for session in children(sessions):
        include(session/'workspace', 'repair workspaces')
    parents.append(sessions)
    for item in children(repo/'.git/worktrees'):
        try:
            pointer = Path(os.fsdecode(_small(item/'gitdir', 4096).rstrip(b'\r\n')))
            tree = pointer.parent
            if (pointer.name != '.git' or not pointer.is_absolute() or tree.resolve() != tree
                    or not any(root in tree.parents for root in (home, work.parent.parent))
                    or tree in work.parents or tree == work or tree in repo.parents
                    or _small(pointer, 4096).strip() != b'gitdir: '+os.fsencode(item)):
                incomplete.add('other worktrees')
                continue
            if not tree.is_relative_to(sessions):
                include(tree, 'other worktrees')
        except (OSError, RuntimeError, ValueError):
            incomplete.add('other worktrees')

    # One process counts multiply linked files once. Never follow symlinks.
    # Exclude nested .git directories because object storage has its own root.
    listing = b''.join(os.fsencode(p)+b'\0' for p in roots)
    command = ['/usr/bin/du', '-sx', '-B1', '--null', '--exclude=.git', '--files0-from=-']
    # Flush each completed root so a time limit still yields useful measurements.
    if os.access('/usr/bin/stdbuf', os.X_OK):
        command = ['/usr/bin/stdbuf', '-o0', *command]
    try:
        result = subprocess.run(command,
                                input=listing, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=TIME_LIMIT, check=False)
        raw = result.stdout
        if result.returncode:
            incomplete.add('du')
    except subprocess.TimeoutExpired as error:
        raw = error.stdout or b''
        incomplete.add('time limit')
    except OSError:
        raw = b''
        incomplete.add('du unavailable')
    totals = {dev: Counter() for dev in volumes}
    for line in raw.split(b'\0')[:-1]:
        count, sep, name = line.partition(b'\t')
        path = Path(os.fsdecode(name))
        if not sep or path not in roots or not count.isdigit():
            incomplete.add('unrecognized measurement')
            continue
        dev, label = roots.pop(path)
        totals[dev][label] += int(count)
    incomplete.update(label for dev, label in roots.values())
    for dev, name in volumes.items():
        details = ' | '.join(f'{label} {count:,}' for label, count in totals[dev].most_common())
        print(f'Allocated bytes on {name} | '+(details or 'no measured directories'), flush=True)
    if incomplete:
        print('Partial measurement | '+', '.join(sorted(incomplete)), flush=True)
    return totals


# Only the second December 2019 FCC TAR qualifies for this one-time pilot.
# Both entry points run inside the installer's three stopped-controller locks.
ASSET = 'row-50-asset-de16fca045de0e45e920cb99'
PAGES = 'row-50-table-26c3052895503f1522e68ce9'
IDENTITY = 'row-50-table-6136ed6fd1770d8b0acd24ee'
ROWS = {PAGES: 17945833, IDENTITY: 1}
RELEASE = 868071264
DIGEST = 'e6abbfd6ef67dbeb9c1278ebe03c13cc26999c0ec81846615410b5034f51e500'
SIZE = 472442880
NAME = 'fcc-whue-6pnt-api-pages-0002.tar'
SOURCE = 'snapshots/first-2025-12/row_50/'
SIDECAR = dict(path=SOURCE+'api-pages/whue-6pnt/'+NAME+'.sidecar.json',
               sha256='8d26057f3c7f74f0d3b8ea4636ba7ad043521ae68418aed2bf212e83bc7b4197',
               size_bytes=1782742)
REVISION = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
ACTIVE = ('planned', 'running', 'output_written')


def _readonly(path):
    db = sqlite3.connect(_plain(path).as_uri()+'?mode=ro', uri=True, timeout=15)
    db.execute('BEGIN')
    return closing(db)


def _pilot_paths(home, work):
    master = home/STATE/'parquet-master'
    _plain(master/'stop.json')
    private = master/TASK/'next-agent/storage/fcc-whue-6pnt-0002'
    primary = home/'.substancenet-runtime'/('master-cache-'+hashlib.sha256(str(work).encode()).hexdigest()[:20])
    roots = (primary, work/'inputs/cache/objects')
    _require(work.name == TASK and work.resolve() == work and private.resolve() == private
             and all(root.resolve() == root for root in roots), 'Unexpected pilot paths')
    return private, roots


def _catalog(work):
    inventory = json.loads(_small(_plain(work/'inputs/input_inventory.json'), 16*1024**2))
    _require(inventory['evidence_revision'] == REVISION, 'Different frozen inventory')
    with _readonly(work/'inputs/catalog.sqlite3') as db:
        records = db.execute("SELECT payload FROM records WHERE catalog='assets' AND source_row=50 AND identity=?",
                             (ASSET,)).fetchall()
        _require(len(records) == 1, 'Missing or ambiguous FCC archive')
        asset = json.loads(records[0][0])
        _require(asset['asset_id'] == ASSET and asset['registered'] is True and asset['role'] == 'original'
                 and asset['sha256'] == DIGEST and asset['size_bytes'] == SIZE
                 and asset['path'] == NAME and asset['evidence_reference'] == SOURCE+NAME
                 and SIDECAR['path'] in asset['evidence'] and set(asset['recorded_table_ids']) == ROWS.keys()
                 and any(url.startswith('https://github.com/LukeJamesMiller/SubstanceNet/releases/download/')
                         and url.endswith('/'+NAME) for url in asset['locations']), 'FCC preservation record changed')
        tables = db.execute("SELECT identity FROM records WHERE catalog='tables' AND source_row=50 AND asset_id=?",
                            (ASSET,)).fetchall()
        _require(len(tables) == 2 and {row[0] for row in tables} == ROWS.keys(), 'FCC selectors changed')


def _jobs(work):
    with _readonly(work/'parallel_batches.sqlite3') as db:
        return db.execute('SELECT family,task_id,state,rows,bytes,payload FROM jobs WHERE task_id IN (?,?)',
                          (PAGES, IDENTITY)).fetchall()


def _baseline(work, roots):
    db = _plain(work/'inputs/cache/cache.sqlite3').stat()
    return dict(sha256=DIGEST, size_bytes=SIZE, source=ASSET, work=str(work), revision=REVISION,
                cache=[str(root) for root in roots], index=[db.st_dev, db.st_ino],
                release_asset_id=RELEASE, selectors=ROWS, absent=True)


def _sign(key, record):
    return hmac.digest(key, json.dumps(record, sort_keys=True, separators=(',', ':')).encode(), 'sha256').hex()


def _brief(error):
    return str(error)[:120] if type(error) is ValueError else type(error).__name__


def before_pilot(home, work):
    """Record absence once. Never grant eviction for an existing or uncertain input."""
    try:
        home, work = Path(home), Path(work)
        private, roots = _pilot_paths(home, work)
        _require(not os.path.lexists(private), 'Earlier pilot receipt retained')
        _catalog(work)
        _require(not _jobs(work), 'An earlier FCC pilot job exists')
        _require(not any(os.path.lexists(root/DIGEST) or os.path.lexists(root/'relocations'/(DIGEST+'.json'))
                         for root in roots), 'A cached or relocated FCC input exists')
        with _readonly(work/'inputs/cache/cache.sqlite3') as db:
            _require(not db.execute('SELECT 1 FROM cache WHERE sha256=? OR key=? OR path IN (?,?) LIMIT 1',
                        (DIGEST, 'artifact:'+DIGEST, *(str(root/DIGEST) for root in roots))).fetchone(),
                     'An earlier FCC cache record exists')
        private.mkdir(parents=True, mode=0o700)
        key = secrets.token_bytes(32)
        with os.fdopen(os.open(private/'key', os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600), 'wb') as f:
            f.write(key)
            f.flush()
            os.fsync(f.fileno())
        record = dict(_baseline(work, roots), started_ns=time.time_ns())
        _write(private/'before.json', dict(record=record, mac=_sign(key, record)))
        print('FCC pilot | recorded new input eligibility for', NAME, flush=True)
        return True
    except Exception as error:
        print('FCC pilot | automatic input release unavailable |', _brief(error), flush=True)
        return False


def _load_baseline(private, work, roots):
    _require(private.is_dir() and private.stat().st_uid == os.getuid()
             and not private.stat().st_mode & 0o077, 'Private record unavailable')
    for name in ('key', 'before.json'):
        s = _plain(private/name).stat()
        _require(s.st_uid == os.getuid() and s.st_nlink == 1 and not s.st_mode & 0o077, 'Unsafe pilot record')
    _require(not os.path.lexists(private/'release.json'), 'Pilot release already attempted')
    key, signed = _small(private/'key', 32), json.loads(_small(private/'before.json'))
    record = signed['record']
    _require(len(key) == 32 and hmac.compare_digest(signed['mac'], _sign(key, record)),
             'Pilot record authentication failed')
    started = record.pop('started_ns')
    _require(record == _baseline(work, roots) and type(started) is int and 0 < started < time.time_ns(),
             'Pilot context changed')
    return started


def _inside(root, name):
    path = root/name
    _require(not Path(name).is_absolute() and path.resolve() == path and path.is_relative_to(root),
             'Unexpected output path')
    return path


def _output(work, job, path, identity):
    family, task, state, rows, size, raw = job
    data = json.loads(raw)
    _require(state == 'validated' and rows == ROWS[task] and data['task_id'] == task
             and data['source_row'] == 50 and data['state'] == state, 'Unexpected job outcome')
    root = _inside(work, data['output_root'])
    _require(root.name == family+'-batch' and root.parent in (work, work/'private-staging',
             work/'private-staging/home-output'), 'Unexpected output family')
    table_path = _inside(root, data['manifest'])
    raw = _small(table_path, 32*1024**2)
    table = json.loads(raw)
    ready = json.loads(_small(_plain(table_path.with_name('READY.json')), 1024**2))
    _require(table_path.name == 'TABLE.json' and table['row_count'] == rows
             and ready['manifest_sha256'] == hashlib.sha256(raw).hexdigest()
             and ready['build_fingerprint'] == table['build_fingerprint'] == data['build_fingerprint']
             and table['manifest_path'] == ready['manifest_path'] == data['manifest']
             and len(table['data_files']) == len(ready['data_files']) == 1, 'Output receipt changed')
    desc = table['descriptor']
    source, meta = desc['artifact'], desc['metadata']
    _require(desc['table_id'] == task and desc['source_row'] == 50
             and desc['source_occurrence_id'] == source['asset_id'] == ASSET
             and meta['fcc_release_asset_id'] == RELEASE and meta['fcc_sidecar'] == SIDECAR,
             'Release asset or sidecar binding differs')
    if task == PAGES:
        _require(source['sha256'] == DIGEST and source['size'] == SIZE and source['source_path'] == SOURCE+NAME
                 and ready['input_path'] == str(path) and ready['input_stat'] == identity,
                 'The converted input is not the new cached TAR')
    else:
        _require(source['source_path'] == SIDECAR['path'] and source['sha256'] == SIDECAR['sha256']
                 and source['size'] == SIDECAR['size_bytes'], 'Unexpected metadata source')
    item, recorded = table['data_files'][0], ready['data_files'][0]
    _require(item.get('relative_path') and not item.get('external_path') and not recorded.get('external_path')
             and item['relative_path'] == recorded['relative_path'] and item['size'] == recorded['size'] == size
             and size > 0 and item['row_count'] == rows, 'External or inconsistent output')
    output = _inside(root, item['relative_path'])
    actual = _stat(output)
    _require(output.suffix == '.parquet' and actual == recorded['stat_identity'] and actual['size'] == size
             and (actual['device'], actual['inode']) != (identity['device'], identity['inode']),
             'Output is missing, changed or shares the input')
    return actual['device'], actual['inode']


def _release(home, work, jobs):
    _require(len(jobs) == 2 and {j[1] for j in jobs} == ROWS.keys()
             and all(j[2] == 'validated' and not j[0].endswith(('-private-unresolved','-private-pilot'))
                     for j in jobs), 'Both original selectors must be validated')
    private, roots = _pilot_paths(home, work)
    started = _load_baseline(private, work, roots)
    _catalog(work)
    store = work/'inputs/cache'
    live = [root for root in roots if os.path.lexists(root/DIGEST)]
    _require(len(live) == 1 and not any(os.path.lexists(root/'relocations'/(DIGEST+'.json')) for root in roots),
             'Missing, relocated or ambiguous cached input')
    cache, path = live[0], live[0]/DIGEST
    with _plain(store/'locks'/(DIGEST+'.lock')).open('rb') as lock, _readonly(store/'cache.sqlite3') as db:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        identity = _registered(db, cache, dict(sha256=DIGEST, size=SIZE), part=True)
        _require(identity['mtime_ns'] > started and identity['ctime_ns'] > started, 'Input predates pilot')
        _require(len({_output(work, job, path, identity) for job in jobs}) == 2,
                 'The two outputs are not distinct')
        with _readonly(work/'parallel_batches.sqlite3') as journal:
            _require(not journal.execute("SELECT 1 FROM jobs WHERE state IN (?,?,?) AND "
                         "(task_id LIKE 'row-50-%' OR family LIKE 'row-50-%') LIMIT 1", ACTIVE).fetchone(),
                     'An FCC batch may still need this input')
        before = shutil.disk_usage(cache).free
        with _exclusive_part(path, identity) as guard:
            reason = _reader_conflict(*guard)
            _require(not reason, reason)
            info = path.lstat()
            _require(_identity(info) == identity and info.st_nlink == 1, 'Input changed during release')
            _write(private/'release.json', dict(sha256=DIGEST, source=ASSET, release_asset_id=RELEASE,
                   path=str(path), identity=identity, allocated=info.st_blocks*512, selectors=ROWS,
                   free_before=before))
            _plain(home/STATE/'parquet-master/stop.json')
            _require(path.resolve() == path and _identity(path.lstat()) == identity
                     and not _reader_conflict(*guard), 'Reader or input changed during release')
            path.unlink()
        _sync(cache)
        after = shutil.disk_usage(cache).free
        _write(private/'after.json', dict(removed=DIGEST, free_after=after, free_change=after-before))
        print(f'FCC cache | released {info.st_blocks*512:,} allocated bytes | measured change {after-before:+,}', flush=True)


def finish(home, work):
    """Show both pilot results. Release only the proven disposable copy, if any."""
    home, work = Path(home), Path(work)
    shown = False
    try:
        jobs = _jobs(work)
        states, issues = [], []
        for task, label in ((PAGES, 'observations'), (IDENTITY, 'metadata')):
            matches = [j for j in jobs if j[1] == task]
            state = matches[0][2] if len(matches) == 1 else ('ambiguous' if matches else 'absent')
            count = matches[0][3] if state == 'validated' else 0
            states.append(f'{label} {state} {count:,}')
            if state in ('failed', 'held', 'interrupted'):
                try:
                    payload = json.loads(matches[0][5])
                    message = ' '.join(str(payload.get('message') or payload.get('hold_kind') or '').split())
                    if message and not re.search(r'(?i)://|authorization|token|credential|secret|password|key=|bearer', message):
                        issues.append(f'{label} {message[:140]}')
                except (TypeError, ValueError, AttributeError):
                    pass
        size = sum((job[4] or 0) for job in jobs if job[2] == 'validated')
        print('FCC pilot | '+' | '.join(states)+f' | reported Parquet {size:,} bytes', flush=True)
        shown = True
        for issue in issues:
            print('Pilot issue |', issue, flush=True)
        _release(home, work, jobs)
    except Exception as error:
        if not shown:
            print('FCC pilot | journal status and Parquet size unavailable', flush=True)
        print('FCC cache | no confirmed release |', _brief(error), flush=True)
    finally:
        print(f'Free bytes | primary {shutil.disk_usage(home).free:,} | data {shutil.disk_usage(work).free:,}', flush=True)
