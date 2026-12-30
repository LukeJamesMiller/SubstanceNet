"""Release only newly restored FCC TARs after both independent outputs validate.

The caller holds the stopped master locks during begin and finish. One process
can admit several different TARs before starting the conversion subprocess.
A durable record is for audit only. A restarted process cannot reclaim a file
from an earlier session.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import time

from apply_format_support import STATE, TASK
from fcc_space import (ACTIVE, ASSET as PILOT, SOURCE, _brief, _inside, _pilot_paths,
                       _readonly, _small)
from substancenet_master_fcc_bindings import BINDINGS, REV, route_for
from transport_release import (_exclusive_part, _identity, _plain, _reader_conflict,
                               _registered, _require, _stat, _sync, _write)

# The key includes the process ID so a fork cannot use its parent's permit.
_pending = {}


def _paths(home, work, b):
    _require(BINDINGS.get(b.asset_id) == b and b.asset_id != PILOT, 'Not a remaining frozen FCC archive')
    pilot, roots = _pilot_paths(home, work)
    private = pilot.parent/'fcc-batches'
    _require(private.resolve() == private and home.resolve() == home, 'Unexpected cache receipt directory')
    return private, roots


def _catalog(work, b):
    inventory = json.loads(_small(_plain(work/'inputs/input_inventory.json'), 16*1024**2))
    _require(inventory['evidence_revision'] == REV, 'Changed frozen inventory')
    with _readonly(work/'inputs/catalog.sqlite3') as db:
        records = db.execute("SELECT payload FROM records WHERE catalog='assets' AND source_row=50 AND identity=?",
                             (b.asset_id,)).fetchall()
        _require(len(records) == 1, 'Missing or ambiguous FCC archive')
        asset = json.loads(records[0][0])
        _require(asset['asset_id'] == b.asset_id and asset['registered'] is True
                 and asset['role'] == 'original' and asset['format'] == 'tar'
                 and asset['sha256'] == b.archive_sha256 and asset['size_bytes'] == b.archive_size
                 and asset['path'] == b.name and asset['evidence_reference'] == SOURCE+b.name
                 and b.sidecar in asset['evidence']
                 and set(asset['recorded_table_ids']) == {b.pages_id, b.identity_id}
                 and any(url.startswith('https://github.com/LukeJamesMiller/SubstanceNet/releases/download/')
                         and url.endswith('/'+b.name) for url in asset['locations']), 'Changed FCC preservation record')
        tables = db.execute("SELECT identity,payload FROM records WHERE catalog='tables' "
                            "AND source_row=50 AND asset_id=?", (b.asset_id,)).fetchall()
        _require(len(tables) == 2 and {key:route_for(json.loads(raw)) for key,raw in tables} ==
                 {b.pages_id:'fcc_pages', b.identity_id:'fcc_identity'}, 'Changed FCC catalog selectors')


def _jobs(work, b):
    with _readonly(work/'parallel_batches.sqlite3') as db:
        _require(not db.execute("SELECT 1 FROM jobs WHERE state IN (?,?,?) AND "
                 "(task_id LIKE 'row-50-%' OR family LIKE 'row-50-%') LIMIT 1", ACTIVE).fetchone(),
                 'An FCC batch may still need this input')
        jobs = db.execute('SELECT family,task_id,state,rows,bytes,payload FROM jobs WHERE task_id IN (?,?)',
                          (b.pages_id, b.identity_id)).fetchall()
    _require(len(jobs) == len({j[1] for j in jobs}), 'Ambiguous FCC journal records')
    return {j[1]: j for j in jobs}


def _output(work, b, job, path=None, identity=None):
    family, task, state, rows, size, raw = job
    pages = task == b.pages_id
    data = json.loads(raw)
    _require(state == 'validated' and rows == (b.rows if pages else 1)
             and family == 'row-50-native-fcc-'+('pages' if pages else 'identity')
             and data['task_id'] == task and data['source_row'] == 50 and data['state'] == state,
             'Unexpected FCC conversion outcome')
    root = _inside(work, data['output_root'])
    _require(root.name == family+'-batch' and root.parent in
             (work, work/'private-staging', work/'private-staging/home-output'), 'Unexpected output root')
    manifest = _inside(root, data['manifest'])
    raw = _small(manifest, 32*1024**2)
    table = json.loads(raw)
    ready = json.loads(_small(_plain(manifest.with_name('READY.json')), 1024**2))
    _require(manifest.name == 'TABLE.json' and table['row_count'] == rows
             and ready['manifest_sha256'] == hashlib.sha256(raw).hexdigest()
             and ready['build_fingerprint'] == table['build_fingerprint'] == data['build_fingerprint']
             and table['manifest_path'] == ready['manifest_path'] == data['manifest']
             and len(table['data_files']) == len(ready['data_files']) == 1, 'Changed FCC output receipt')
    desc = table['descriptor']
    source, meta = desc['artifact'], desc['metadata']
    sidecar = dict(path=b.sidecar, sha256=b.sidecar_sha256, size_bytes=b.sidecar_size)
    _require(desc['table_id'] == ready['table_id'] == task and desc['source_row'] == 50
             and desc['source_occurrence_id'] == source['asset_id'] == b.asset_id
             and meta['fcc_release_asset_id'] == b.release_id and meta['fcc_sidecar'] == sidecar,
             'Changed release or sidecar binding')
    if pages:
        _require(source['sha256'] == b.archive_sha256 and source['size'] == b.archive_size
                 and source['source_path'] == SOURCE+b.name and ready['input_path'] == str(path)
                 and ready['input_stat'] == identity, 'Converted input differs from the new cache copy')
    else:
        _require(source['source_path'] == b.sidecar and source['sha256'] == b.sidecar_sha256
                 and source['size'] == b.sidecar_size, 'Changed metadata source')
    item, recorded = table['data_files'][0], ready['data_files'][0]
    _require(item.get('relative_path') and not item.get('external_path') and not recorded.get('external_path')
             and item['relative_path'] == recorded['relative_path'] and item['size'] == recorded['size'] == size
             and size > 0 and item['row_count'] == rows and item['sha256'] == recorded['sha256'],
             'External or inconsistent Parquet output')
    output = _inside(root, item['relative_path'])
    actual = _stat(output)
    _require(output.suffix == '.parquet' and actual == recorded['stat_identity'] and actual['size'] == size,
             'Changed Parquet file identity')
    return [actual['device'], actual['inode']]


def _context(work, roots, b, metadata):
    index = _plain(work/'inputs/cache/cache.sqlite3').stat()
    return dict(archive=b.name, sha256=b.archive_sha256, size_bytes=b.archive_size,
                release_asset_id=b.release_id, asset=b.asset_id, revision=REV, task=TASK, work=str(work),
                cache=[str(r) for r in roots], index=[index.st_dev, index.st_ino], source_absent=True,
                observations=b.pages_id, metadata=b.identity_id, metadata_build=json.loads(metadata[5])['build_fingerprint'],
                metadata_output=_output(work,b,metadata))


def begin(home, work, binding):
    """Remember absence of one temporary input. False disables automatic removal."""
    home, work, b = Path(home), Path(work), binding
    try:
        directory, roots = _paths(home, work, b)
        _catalog(work,b)
        jobs = _jobs(work,b)
        _require(set(jobs) == {b.identity_id}, 'Expected one completed sidecar and no previous observation job')
        key = (os.getpid(),home,work,b.archive_sha256)
        digest = b.archive_sha256
        paths = [root/digest for root in roots]
        _require(not any(os.path.lexists(p) or os.path.lexists(p.parent/'relocations'/(digest+'.json'))
                         for p in paths), 'Pre-existing or relocated cache input')
        with _readonly(work/'inputs/cache/cache.sqlite3') as db:
            _require(not db.execute('SELECT 1 FROM cache WHERE sha256=? OR key=? OR path IN (?,?) LIMIT 1',
                        (digest, 'artifact:'+digest, *map(str,paths))).fetchone(), 'Pre-existing FCC cache record')
        context = _context(work,roots,b,jobs[b.identity_id])
        if key in _pending:
            _, record = _pending[key]
            _require(context == record['context'], 'Altered cache context')
            return True
        directory.mkdir(parents=True, mode=0o700, exist_ok=True)
        private = Path(tempfile.mkdtemp(dir=directory, prefix=digest[:12]+'-'))
        record = dict(context=context, started_ns=time.time_ns())
        _write(private/'before.json', record)
        _pending[key] = private, record
        return True
    except Exception as error:
        _pending.pop((os.getpid(),home,work,getattr(b,'archive_sha256',None)),None)
        print('FCC cache | no automatic release |', _brief(error), flush=True)
        return False


def _release(home, work, b, private, record):
    directory, roots = _paths(home, work, b)
    _require(private.parent == directory and private.resolve() == private and private.is_dir()
             and private.stat().st_uid == os.getuid() and not private.stat().st_mode & 0o077,
             'Private batch marker is unavailable')
    _require(not os.path.lexists(private/'release.json') and not os.path.lexists(private/'after.json')
             and json.loads(_small(_plain(private/'before.json'))) == record, 'Changed or reused release record')
    _catalog(work,b)
    digest = b.archive_sha256
    live = [root for root in roots if os.path.lexists(root/digest)]
    _require(len(live) == 1 and not any(os.path.lexists(root/'relocations'/(digest+'.json')) for root in roots),
             'Missing, moved or ambiguous FCC input')
    cache, path = live[0], live[0]/digest
    store = work/'inputs/cache'
    with _plain(store/'locks'/(digest+'.lock')).open('rb') as lock, _readonly(store/'cache.sqlite3') as db:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        identity = _registered(db, cache, dict(sha256=digest, size=b.archive_size), part=True)
        _require(record['started_ns'] < min(identity['mtime_ns'], identity['ctime_ns']) <= time.time_ns(),
                 'FCC cache input predates the batch or has an invalid timestamp')
        jobs = _jobs(work,b)
        _require(set(jobs) == {b.pages_id, b.identity_id}, 'Both FCC selectors must be validated')
        context = _context(work, roots, b, jobs[b.identity_id])
        _require(context == record['context'], 'Changed conversion context or sidecar')
        output = _output(work,b,jobs[b.pages_id],path,identity)
        _require(len({tuple(output),tuple(context['metadata_output']),(identity['device'],identity['inode'])}) == 3,
                 'Outputs must be independent of the cache file and each other')
        before = shutil.disk_usage(cache).free
        with _exclusive_part(path,identity) as guard:
            reason = _reader_conflict(*guard)
            _require(not reason, reason)
            info = path.lstat()
            _require(_identity(info) == identity and info.st_nlink == 1, 'FCC input changed')
            _write(private/'release.json', dict(context=context, path=str(path), identity=identity,
                allocated=info.st_blocks*512, free_before=before, page_output=output,
                page_build=json.loads(jobs[b.pages_id][5])['build_fingerprint']))
            _plain(home/STATE/'parquet-master/stop.json')
            _require(path.resolve() == path and _identity(path.lstat()) == identity
                     and not _reader_conflict(*guard), 'Changed FCC input or another reader')
            path.unlink()
        _sync(cache)
        after = shutil.disk_usage(cache).free
        _write(private/'after.json', dict(removed=digest, free_after=after, free_change=after-before))
        allocated = info.st_blocks*512
        print(f'FCC cache | {b.name} | released {allocated:,} allocated bytes | measured change {after-before:+,}',
              flush=True)
        return allocated


def finish(home, work, binding):
    """Consume one in-memory permit. Return allocated bytes released, or zero."""
    home, work, b = Path(home), Path(work), binding
    try:
        attempt = _pending.pop((os.getpid(),home,work,b.archive_sha256),None)
        if attempt is None:
            return 0
        return _release(home,work,b,*attempt)
    except Exception as error:
        print('FCC cache | no confirmed release |', _brief(error), flush=True)
        return 0
