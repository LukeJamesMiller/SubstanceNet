"""Use separate disks for the final FCC TAR and its ordinary Parquet conversion."""
import argparse
from contextlib import closing
from http.client import HTTPException
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from zipfile import BadZipFile, ZipFile

import fcc_batch_cache
import run_fcc_remaining as batch
from apply_format_support import checked, load, stopped
from fcc_space import _pilot_paths, report
from substancenet_master_catalog import ExactArtifactResolver, GitMetadataStore, VerifiedFileCache
from substancenet_master_fcc_bindings import BINDINGS
from transport_release import _plain, _require

LAST = BINDINGS['row-50-asset-5805672da6f28ead838348cf']
MIB = 2**20
MARGIN = 128*MIB


def disk_reserve(work):
    path = checked(work/'parallel_controls.json')
    settings = load(path) if path.exists() else {}
    return max(512*MIB, int(settings.get('disk_reserve_bytes', 512*MIB)))


def fits(home, work, b, reserve, cached):
    # Same full output bound as substancenet_master_fcc_pages._output_budget.
    # Allow for a missing sidecar even though its table already validated.
    primary = 2*b.archive_size + 64*MIB + b.sidecar_size + reserve + MARGIN
    data = (0 if cached else b.archive_size) + reserve + MARGIN
    ok = True
    for volume, path, need in [('primary',home,primary), ('data',work,data)]:
        free = shutil.disk_usage(path).free
        delta = free-need
        print(f'FCC {volume} | free {free:,} | need {need:,} | surplus {delta:+,} bytes', flush=True)
        if delta < 0:
            ok = False
    return ok


def known(cache, roots, b):
    path = cache.lookup('artifact:'+b.archive_sha256, b.archive_sha256, b.archive_size)
    if path is not None:
        _require(path in [root/b.archive_sha256 for root in roots]
                 and _plain(path).stat().st_size == b.archive_size, 'Unexpected FCC cache path or size')
    return path


def stage(home, work, b, reserve, unchanged):
    """Called only with stopped master locks. A prior receipt never grants removal."""
    _, roots = _pilot_paths(home,work)
    objects = roots[1]
    _require(objects.is_dir() and objects.stat().st_dev == work.stat().st_dev,
             'The input cache is not on the data volume')
    directory = objects.parent
    _plain(directory/'cache.sqlite3')
    fcc_batch_cache._catalog(work,b)

    def progress(event):
        unchanged()
        if event.get('operation') == 'restoring':
            print(f"FCC input | {event['bytes_read']:,}/{b.archive_size:,} bytes", flush=True)

    with closing(VerifiedFileCache(directory, minimum_free_bytes=reserve, progress=progress)) as cache:
        path = known(cache,roots,b)
        if not fits(home,work,b,reserve,path is not None):
            raise InsufficientSpace('Not enough space for the full reservations')
        if path is not None:
            print(f'FCC input | reuse verified {path} | retain after conversion', flush=True)
            return False
        unchanged()
        _require(fcc_batch_cache.begin(home,work,b), 'No permission to create a disposable FCC input')
        digest = b.archive_sha256
        key = 'SUBSTANCENET_CACHE_OBJECTS'
        old = os.environ.get(key)
        try:
            os.environ[key] = str(objects)
            receipt = dict(sha256=digest, size_bytes=b.archive_size,
                           destination=dict(kind='github_release',asset_id=b.release_id))
            store = GitMetadataStore(home/'SubstanceNet',cache)
            with cache._content_lock('artifact:'+digest,digest), closing(
                    ExactArtifactResolver(store,None,allow_network=True)) as resolver:
                unchanged()
                _require(not any(os.path.lexists(root/digest) for root in roots),
                         'FCC input appeared before restoration')
                print(f'FCC input | GitHub release {b.release_id} | {b.name} | {b.archive_size:,} bytes on data',
                      flush=True)
                path = resolver.restore(receipt)
                _require(path == objects/digest and known(cache,roots,b) == path,
                         'The controller cannot reuse the verified data-volume input')
        finally:
            if old is None:
                os.environ.pop(key,None)
            else:
                os.environ[key] = old
    print('FCC input | size and SHA-256 verified | one data-volume copy',flush=True)
    return True


class InsufficientSpace(RuntimeError):
    pass


def run(home, hashes, apply):
    controller = str(home/'SubstanceNet/substancenet')
    b = LAST
    with stopped(home,wait_seconds=45) as marker:
        work = batch.workspace(home,hashes)
        unchanged = batch.checkpoint(home,marker)
        todo, done = batch.status(work)
        batch.summary(home,work,done)
        if not todo:
            print('FCC complete | no action needed',flush=True)
            return 0
        print('FCC remaining | '+', '.join(item.name for item in todo),flush=True)
        _require(todo == [b] and len(done) == 11, 'Expected only '+b.name+' to be pending')
        reserve = disk_reserve(work)
        if not apply:
            print('Inspection only. No transfer or conversion requested.',flush=True)
            return 0
        report(home,work)
        unchanged()
        try:
            new = stage(home,work,b,reserve,unchanged)
        except InsufficientSpace as error:
            print(f'FCC deferred | {error} | controller stopped', flush=True)
            return 3
        unchanged()
        _require(batch.status(work) == (todo,done) and batch.workspace(home,hashes) == work,
                 'FCC workspace or journal changed during staging')
        if not fits(home,work,b,disk_reserve(work),True):
            print('FCC deferred | space changed | retained verified input | controller stopped',flush=True)
            return 3
        overrides = batch.fingerprint(home/'SubstanceNet/OVERRIDES.md')
        # Zero suppresses cache relocation for this call. Worker disk reserves are independent.
        command = [controller,'convert','--workers','1','--target-free-gib','0',
                   '--source-row','50','--table-id',b.pages_id]
        print(f'FCC conversion | {b.pages_id} | {b.rows:,} observations | one worker',flush=True)
    unchanged()
    code = subprocess.run(command,cwd=home).returncode
    if os.path.lexists(marker) or batch.action(home) in ('pause','stop'):
        raise RuntimeError('Stop or pause received. No automatic restart or cleanup.')
    subprocess.run([controller,'stop'],cwd=home,check=True)
    with stopped(home,wait_seconds=45) as marker:
        _require(batch.workspace(home,hashes) == work and
                 batch.fingerprint(home/'SubstanceNet/OVERRIDES.md') == overrides,
                 'Workspace or owner instructions changed. Retained the input.')
        unchanged = batch.checkpoint(home,marker)
        remaining, final = batch.status(work)
        if remaining or set(final)-set(done) != {b}:
            batch.summary(home,work,final)
            print(f'FCC deferred | no validated result | exit {code} | no automatic retry | controller stopped',
                  flush=True)
            return code or 3
        unchanged()
        if new and not fcc_batch_cache.finish(home,work,b):
            print('FCC input release unconfirmed. Check the cache message above.',flush=True)
        batch.summary(home,work,final)
        print(f'FCC validated | {b.name} | {b.rows:,} observations | {final[b]:,} Parquet bytes '
              f'| controller stopped | exit {code}',flush=True)
        return code


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--run',action='store_true',help='stage and convert only the final FCC observation table')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        with ZipFile(sys.argv[0]) as archive:
            manifest = json.loads(archive.read('FCC_MANIFEST.json'))['files']
            hashes = {f'substancenet_master_{name}.py':manifest[f'runtime/SubstanceNet/substancenet_master_{name}.py']['after']
                      for name in ('fcc_bindings','fcc_decode','fcc_pages','formats')}
        return run(Path.home().resolve(),hashes,args.run)
    except (OSError,ValueError,TypeError,KeyError,IndexError,sqlite3.Error,RuntimeError,
            subprocess.SubprocessError,BadZipFile,HTTPException) as error:
        sys.exit('FCC stopped. '+str(error))


if __name__ == '__main__':
    sys.exit(main())
