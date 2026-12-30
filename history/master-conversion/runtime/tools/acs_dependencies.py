"""Check whether a completed 2017/2018 ACS archive has any live output dependency.

Caller owns the stopped supervisor and coordinator locks. Read retained coverage,
journals, registries and output receipts without touching payloads or updating state.
"""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3

from transport_release import _older_input, _plain, _require, _stat


ARCHIVES = {
    2017: ('row-47-asset-39e5fc8152191dfb1dae8da4',
           'ac982a853aeb48a464320e132abe039447245cedab5162538363732bde9a63e8', 6913402880),
    2018: ('row-47-asset-06e92a1af307f783ce77cee2',
           '300cd29148ef64ea0246c0ca2acfd4606427ee9182cce6bf76b0ab35228bc487', 6947554778),
}
FAMILY = 'row-47-acs-native-sequence'


def _db(path):
    db = sqlite3.connect(_plain(path).as_uri() + '?mode=ro', uri=True, timeout=30)
    db.execute('PRAGMA query_only=ON')
    db.execute('BEGIN')
    return closing(db)


def _coverage(work, asset, route):
    with _db(work/'inputs/catalog.sqlite3') as db:
        rows = db.execute("""SELECT payload FROM records WHERE catalog='assets'
            AND identity=? AND source_row=47 LIMIT 2""", (asset,)).fetchall()
        _require(len(rows) == 1, 'Missing or ambiguous ACS asset')
        original = json.loads(rows[0][0])
        _require(original['sha256'] == route['sha256'] and original['size_bytes'] == route['size']
                 and original['asset_id'] == asset and original['evidence_reference'] == route['sidecar'].removesuffix('.sidecar.json'),
                 'ACS archive does not match the frozen census')
        ids = [key for key, in db.execute("""SELECT identity FROM records WHERE catalog='tables'
            AND source_row=47 AND asset_id=?""", (asset,))]
    tasks = set(ids)
    _require(tasks and len(tasks) == len(ids) and all(isinstance(t,str) and t.startswith('row-47-table-') for t in tasks),
             'Missing or ambiguous ACS table identities')
    with _db(work/'file-coverage.sqlite3') as db:
        counts = db.execute("""SELECT state,table_count,required_tables,completed_tables,
            pending_tables,blocked_tables FROM assets WHERE source_row=47 AND asset_id=?""", (asset,)).fetchone()
        _require(counts == ('completed', len(tasks), len(tasks), len(tasks), 0, 0),
                 'ACS archive coverage is incomplete')
        current = db.execute("""SELECT table_id,schema_complete,identity_conflict,complete FROM tables
            LEFT JOIN journal_tables USING(table_id) WHERE asset_id=?""", (asset,)).fetchall()
        _require({(t,1,0,1) for t in tasks} == set(current) and not db.execute(
            'SELECT 1 FROM ambiguous_tables WHERE asset_id=? LIMIT 1', (asset,)).fetchone(),
            'ACS coverage and original table identities disagree')
    return tasks


def _outputs(work, tasks):
    result = {}
    with _db(work/'parallel_batches.sqlite3') as db:
        _require(not db.execute("""SELECT 1 FROM jobs WHERE state IN ('running','planned','output_written')
            AND (family LIKE 'row-47-%' OR task_id LIKE 'row-47-%') LIMIT 1""").fetchone(),
            'An ACS reader may still require this input')
        for task in tasks:
            row = db.execute("""SELECT rows,bytes,disposition,payload FROM jobs
                WHERE task_id=? AND family=? AND state='validated'""", (task, FAMILY)).fetchone()
            _require(row is not None, 'No validated native ACS output for '+task)
            count, size, disposition, raw = row
            job = json.loads(raw)
            _require(isinstance(job,dict) and job['rows'] == count and job['bytes_written'] == size
                     and job.get('source_row',47) == 47 and job.get('disposition','converted') == 'converted',
                     'ACS journal metadata differs for '+task)
            private = work/'private-staging'/(FAMILY+'-batch')
            fallback = private if private.is_dir() else work/(FAMILY+'-batch')
            root = work/(job.get('output_root') or fallback)
            _require(root.name == FAMILY+'-batch' and root == root.resolve(strict=True)
                     and root.parent in (work,work/'private-staging',work/'private-staging/home-output')
                     and job['task_id'] == task and job['state'] == 'validated' and count > 0 and size > 0
                     and disposition == 'converted', 'Unexpected ACS job or output root')
            key = root, job['manifest']
            _require(key not in result, 'Repeated ACS output manifest')
            result[key] = task, count, size, job.get('build_fingerprint')
    return result


def _independent(root, name, job, path, identity, asset, route, active):
    task, count, size, fingerprint = job
    table_path = _plain(root/name)
    _require(table_path.is_relative_to(root/'tables') and table_path.name == 'TABLE.json',
             'Unexpected ACS table path')
    raw = table_path.read_bytes()
    doc = json.loads(raw)
    ready = json.loads(_plain(table_path.with_name('READY.json')).read_bytes())
    desc = doc['descriptor']
    source = desc['artifact']
    _require(doc['manifest_path'] == ready['manifest_path'] == active['manifest'] == name
             and doc['master_table_id'] == ready['master_table_id'] == active['master_table_id']
             and ready['manifest_sha256'] == active['manifest_sha256'] == hashlib.sha256(raw).hexdigest()
             and doc['build_fingerprint'] == ready['build_fingerprint'] == active['build_fingerprint']
             and doc['build_fingerprint'] == (fingerprint or doc['build_fingerprint'])
             and ready['state'] == 'output_written' and doc['portable_data'] is True
             and ready['input_path'] == str(path) and ready['input_stat'] == identity
             and ready['table_id'] == desc['table_id'] == active['table_id'] == task
             and desc['source_row'] == active['source_row'] == 47
             and desc['source_occurrence_id'] == source['asset_id'] == source['artifact_id'] == active['artifact_id'] == asset
             and source['sha256'] == route['sha256'] and source['size'] == route['size']
             and source['source_path'] == route['sidecar'].removesuffix('.sidecar.json')
             and desc['reader']['format'] == 'acs_sequence'
             and doc['disposition'] == active['disposition'] == 'converted' and doc['row_count'] == active['row_count'] == count
             and len(doc['data_files']) == len(ready['data_files']) == 1,
             'ACS materialization differs from its accepted receipt for '+task)
    data, saved = doc['data_files'][0], ready['data_files'][0]
    _require(not data.get('external_path') and not saved.get('external_path')
             and data['relative_path'] == saved['relative_path']
             and data['sha256'] == saved['sha256'] and data['size'] == saved['size'] == size
             and data['row_count'] == count, 'ACS output is external or changed for '+task)
    output = root/data['relative_path']
    _require(output == table_path.with_name('data.parquet') and not Path(data['relative_path']).is_absolute(),
             'Unexpected ACS Parquet location')
    result = _stat(output)
    _require(result == saved['stat_identity'] and result['size'] == size
             and (result['device'],result['inode']) != (identity['device'],identity['inode']),
             'ACS output is not independent for '+task)
    return result['device'],result['inode']


def _dependencies(work, path, identity, asset, expected):
    seen, actual, active = set(), {}, {}
    inode = identity['device'], identity['inode']
    for base in (work, work/'private-staging', work/'private-staging/home-output'):
        if not os.path.lexists(base):
            continue
        _require(base.resolve(strict=True) == base and base.is_dir(), 'Linked output directory')
        for root in base.iterdir():
            if not root.name.endswith('-batch'):
                continue
            _require(root.resolve(strict=True) == root and root.is_dir(), 'Unexpected batch directory')
            registry = root/'provenance.sqlite'
            if not os.path.lexists(registry):
                _require(not (root/'MANIFEST.json').exists(), 'Missing batch registry')
                continue
            with _db(registry) as db:
                used = False
                for saved_path, raw, name in db.execute('SELECT input_path,stat_json,table_manifest FROM materializations'):
                    saved = json.loads(raw)
                    _require(saved_path and isinstance(saved,dict), 'Invalid input record in '+root.name)
                    if saved_path == str(path):
                        _require((root,name) in expected and saved == identity,
                                 'Unexpected or stale ACS materialization in '+root.name)
                        used = True
                        seen.add((root,name))
                        continue
                    if saved_path not in actual:
                        try:
                            info = os.stat(saved_path)
                            actual[saved_path] = (info.st_dev,info.st_ino)
                        except FileNotFoundError:
                            actual[saved_path] = None
                    _require(os.path.basename(saved_path) != path.name and actual[saved_path] != inode,
                             'Another registry uses this ACS input in '+root.name)
                    if (saved.get('device'), saved.get('inode')) == inode:
                        _require(actual[saved_path] is None and _older_input(saved_path, saved, identity),
                                 'Another possible input dependency in '+root.name)
                registered = db.execute('SELECT artifact_id FROM artifacts WHERE sha256=?', (path.name,)).fetchall()
                _require(registered == ([(asset,)] if used else []), 'Unexpected artifact registration in '+root.name)
                if used:
                    for master, build, name, raw in db.execute("""SELECT master_table_id,build_fingerprint,
                            table_manifest,entry_json FROM active_table_builds JOIN table_builds
                            USING(master_table_id,build_fingerprint) WHERE json_extract(entry_json,'$.artifact_id')=?""",
                            (asset,)):
                        entry = json.loads(raw)
                        _require((root,name) in expected and (root,name) not in active
                                 and entry['master_table_id'] == master and entry['build_fingerprint'] == build,
                                 'Unexpected active ACS output in '+root.name)
                        active[root,name] = entry
    _require(seen == set(expected) == set(active), 'An accepted ACS output is absent from the materialization registry')
    return active


def verify(work, route, path, identity):
    """Count distinct, complete native outputs. Any uncertainty protects the cached archive."""
    work, path = Path(work), Path(path)
    asset, digest, size = ARCHIVES[route['year']]
    _require(work.resolve(strict=True) == work and route['sha256'] == path.name == digest
             and route['size'] == size == identity['size'] and _stat(path) == identity
             and path.stat().st_nlink == 1, 'ACS cache identity changed')
    expected = _outputs(work, _coverage(work, asset, route))
    active = _dependencies(work, path, identity, asset, expected)
    files = {_independent(root, name, job, path, identity, asset, route, active[root,name])
             for (root,name), job in expected.items()}
    _require(files and len(files) == len(expected) and _stat(path) == identity,
             'Incomplete, shared or changed ACS output')
    return len(files)
