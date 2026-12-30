"""Convert remaining FCC observation archives with the stopped pilot installation."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from zipfile import BadZipFile, ZipFile

from apply_format_support import STATE, TASK, checked, digest, load, stopped
from fcc_space import PAGES, _readonly, report
import fcc_batch_cache
import fcc_reclaim
import fcc_reporting
from substancenet_master_fcc_bindings import BINDINGS, REV
from transport_release import _require

RUN = '20261215T192551Z-parquet-master-118f5e67'
MIB = 2**20
BUNDLES = sorted(BINDINGS.values(), key=lambda b: -b.archive_size)
PILOT = BUNDLES[-1]


def workspace(home, hashes):
    master = home/STATE/'parquet-master'
    receipt = load(master/'latest.json')
    work = Path(receipt['work_directory'])
    _require(receipt['run_id'] == RUN and receipt['input_revision'] == REV
             and receipt['task_key'] == TASK and Path(receipt['task_directory']) == master/TASK
             and work.resolve() == work and work.name == TASK and work.parent.name == 'parquet-master'
             and checked(work/'.parallel-coordinator.lock').is_file()
             and checked(work/'inputs/catalog.sqlite3').is_file(), 'Expected the existing FCC pilot workspace')
    mount = work/'private-staging/home-output'
    _require(mount.resolve() == mount and mount.is_dir() and mount.is_mount()
             and mount.stat().st_dev == home.stat().st_dev != work.stat().st_dev,
             'Primary output volume is not mounted as in the pilot')
    for name, sha in hashes.items():
        _require(digest(checked(home/'SubstanceNet'/name).read_bytes()) == sha,
                 'Installed FCC reader differs from pilot. Kept '+name)
    return work


def status(work):
    _require(len(BUNDLES) == 12 and PILOT.pages_id == PAGES and PILOT.rows == 17945833
             and sum(b.rows for b in BUNDLES) == 583627489, 'Unexpected FCC bindings')
    ids = [key for b in BUNDLES for key in (b.pages_id, b.identity_id)]
    slots = ','.join('?' for _ in ids)
    with _readonly(work/'parallel_batches.sqlite3') as db:
        rows = db.execute(f"""SELECT task_id,state,rows,bytes FROM jobs
             WHERE task_id IN ({slots}) AND family NOT LIKE '%-private-pilot'
             AND family NOT LIKE '%-private-unresolved'""", ids).fetchall()
    jobs = {task:(state,count,size) for task,state,count,size in rows}
    _require(len(jobs) == len(rows) and len(set(ids)) == 24, 'Ambiguous FCC journal')
    with _readonly(work/'file-coverage.sqlite3') as db:
        _require(not db.execute(f"""SELECT 1 FROM linked_tables WHERE table_id IN ({slots})
             AND (complete OR reference) LIMIT 1""", ids).fetchone(), 'Existing FCC direct link needs review')
    todo, done = [], {}
    for b in BUNDLES:
        _require(jobs.get(b.identity_id,())[:2] == ('validated',1), 'Missing validated metadata for '+b.name)
        job = jobs.get(b.pages_id)
        if job is None:
            _require(b != PILOT, 'Missing FCC pilot result')
            todo.append(b)
        else:
            state,count,size = job
            _require(state == 'validated' and count == b.rows and size > 0,
                     f'{b.name} has state {state} and rows {count}. No retry requested.')
            done[b] = size
    return todo, done


def capacity(home, work):
    path = checked(work/'parallel_controls.json')
    reserve = int(load(path).get('disk_reserve_bytes',512*MIB)) if path.is_file() else 512*MIB
    reserve = max(reserve,512*MIB)
    data, primary = shutil.disk_usage(work).free, shutil.disk_usage(home).free
    print(f'Free bytes | primary {primary:,} | data {data:,}', flush=True)
    if data < max(1024*MIB, reserve+32*MIB) or primary <= data:
        return 0
    return max(0, primary - reserve - 128*MIB)


def cost(b):
    # Both the restoration cache and the writer use the primary device.
    return b.archive_size + b.sidecar_size + 2*b.archive_size + 64*MIB


def select(todo, space):
    group = []
    for b in todo:
        if cost(b) <= space:
            group.append(b)
            space -= cost(b)
        if len(group) == 4:
            break
    return group


def fingerprint(path):
    if not os.path.lexists(path):
        return None
    info = checked(path).stat()
    return info.st_dev, info.st_ino, info.st_mtime_ns, digest(path.read_bytes())


def checkpoint(home,marker):
    controls = marker.with_name('owner-controls.json')
    paths = (marker, controls, marker.with_name('latest.json'), home/'SubstanceNet/OVERRIDES.md')
    before = tuple(map(fingerprint,paths))
    _require(before[0] and action(home) != 'pause','Stop marker missing or owner pause in effect')

    def unchanged():
        if tuple(map(fingerprint,paths)) != before:
            raise RuntimeError('Owner controls, stop request or run changed. No further work started.')
    return unchanged


def action(home):
    path = checked(home/STATE/'parquet-master/owner-controls.json')
    return load(path)['settings'].get('action') if path.is_file() else None


def summary(home, work, done):
    print(f'FCC total | {len(done)}/12 archives | {sum(b.rows for b in done):,} observations '
          f'| {sum(done.values()):,} Parquet bytes | 12/12 metadata',flush=True)
    with _readonly(work/'file-coverage.sqlite3') as db:
        counts = json.loads(db.execute("SELECT value FROM metadata WHERE key='summary'").fetchone()[0])
    f, t = counts['files'], counts['tables']
    print(f"Files | {f['completed']:,}/{f['total']:,} complete | {f['pending']} pending "
          f"| {f['partial']} partial | {f['blocked']} blocked",flush=True)
    print(f"Tables | {t['with_output_evidence']:,} with evidence | {t['pending']} pending "
          f"| {t['blocked']} blocked",flush=True)
    capacity(home,work)


def run(home, hashes, routes, apply):
    controller = str(home/'SubstanceNet/substancenet')
    started = set()
    with stopped(home,wait_seconds=45) as marker:
        work = workspace(home, hashes)
        unchanged = checkpoint(home,marker)
        todo, done = status(work)
        summary(home,work,done)
        print(f'FCC remaining | {len(todo)} archives | {sum(b.rows for b in todo):,} observations '
              f'| {sum(b.archive_size for b in todo):,} input bytes',flush=True)
        if not apply or not todo:
            return 0
        unchanged()
        synced = fcc_reporting.sync(home)
        report(home,work)
        unchanged()
        space = capacity(home,work)
        # Estimate only to decide whether to check for redundant cache copies.
        # Every launch separately uses actual available bytes and full reservations.
        estimate = sum(b.rows for b in todo)*sum(done.values())//sum(b.rows for b in done)
        if space < estimate + max(map(cost,todo)):
            fcc_reclaim.reclaim(home,work,marker,routes,unchanged)
        unchanged()
    while todo:
        with stopped(home,wait_seconds=45) as marker:
            unchanged()
            _require(workspace(home,hashes) == work and status(work) == (todo,done),
                     'Workspace or FCC journal changed between groups')
            space = capacity(home, work)
            group = select(todo,space)
            if not group:
                summary(home,work,done)
                print(f'FCC deferred | {len(todo)} left | primary budget {space:,} bytes '
                      f'| smallest reservation {min(map(cost,todo)):,} bytes | controller stopped',flush=True)
                return 3
            _require(not started.intersection(group), 'Duplicate dispatch refused')
            command = [controller,'convert','--workers',str(len(group)),'--target-free-gib','1','--source-row','50']
            permits = []
            for b in group:
                command.extend(['--table-id',b.pages_id])
                if fcc_batch_cache.begin(home,work,b):
                    permits.append(b)
            print('FCC group |',', '.join(b.name for b in group),flush=True)
            started.update(group)
            overrides = fingerprint(home/'SubstanceNet/OVERRIDES.md')
            unchanged()
        unchanged()
        code = subprocess.run(command,cwd=home).returncode
        if os.path.lexists(marker) or action(home) in ('pause','stop'):
            raise RuntimeError('Stop or pause received. No automatic restart or cleanup.')
        subprocess.run([controller,'stop'],cwd=home,check=True)
        with stopped(home,wait_seconds=45) as marker:
            _require(workspace(home, hashes) == work, 'New workspace after conversion')
            _require(fingerprint(home/'SubstanceNet/OVERRIDES.md') == overrides,
                     'Owner instructions changed. No further work started.')
            unchanged = checkpoint(home,marker)
            released = 0
            for b in permits:
                unchanged()
                released += fcc_batch_cache.finish(home,work,b)
            previous = done
            todo, done = status(work)
            accepted = set(done)-set(previous)
            print(f'FCC group | {len(accepted)}/{len(group)} validated '
                  f'| {sum(b.rows for b in accepted):,} observations | {released:,} input bytes released',flush=True)
            summary(home,work,done)
            if code or accepted != set(group):
                print(f'FCC attention | controller exit {code} | no automatic retry | controller stopped',flush=True)
                return code or 2
    print('FCC complete | controller stopped | GitHub history '+('integrated' if synced else 'pending'),flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--run', action='store_true', help='check redundant cache copies and convert remaining FCC tables')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        with ZipFile(sys.argv[0]) as archive:
            manifest = json.loads(archive.read('FCC_MANIFEST.json'))['files']
            hashes = {f'substancenet_master_{name}.py':manifest[f'runtime/SubstanceNet/substancenet_master_{name}.py']['after']
                      for name in ('fcc_bindings','fcc_decode','fcc_pages','formats')}
            routes = json.loads(archive.read('ACS_REPAIR_MANIFEST.json'))['routes']
        return run(Path.home().resolve(),hashes,routes,args.run)
    except (OSError,ValueError,TypeError,KeyError,IndexError,sqlite3.Error,RuntimeError,
            subprocess.SubprocessError,BadZipFile) as error:
        sys.exit('FCC stopped. '+str(error))


if __name__ == '__main__':
    sys.exit(main())
