"""Install the registry and archive-reader repairs, or release verified ACS transport copies."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
from zipfile import BadZipFile, ZipFile

from apply_format_support import (STATE, TASK, Change, checked, commit, current, destination,
                                  digest, load, stopped, apply_reviewed_edits)
from apply_drain import backup, preflight, PREFIX
from transport_release import release


MANIFEST = 'ACS_REPAIR_MANIFEST.json'
BASE = 'runtime/SubstanceNet/substancenet_master_'
DISPATCH = BASE + 'dispatch.py'
BATCH = BASE + 'batch.py'
HELPER = BASE + 'archive_variants.py'
FROZEN = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'


def reviewed_digest(source, variant):
    """Check the public portion of the merged file without exporting private lines."""
    lines = source.splitlines(keepends=True)
    for number in variant.get('preserve_lines', []):
        if not 1 <= number <= len(lines):
            raise ValueError('Merged file is shorter than the reviewed source')
        lines[number-1] = b'# local line\n'
    return digest(b''.join(lines))


def replacement(archive, key, spec, old):
    public = archive.read(key)
    if digest(public) != spec['after']:
        raise ValueError('Unexpected source bytes for ' + key)
    if old == public:
        return old
    if digest(old) == spec['before']:
        return public
    variant = spec.get('merged')
    if old is not None and variant:
        signature = reviewed_digest(old, variant)
        if signature == variant['after']:
            return old
        if signature == variant['before']:
            edits = variant['edits']
            if any(edit['start'] < max(variant.get('preserve_lines', [0])) for edit in edits):
                raise ValueError('Patch overlaps preserved local code')
            result = apply_reviewed_edits(key, old, dict(sha256=digest(old), edits=edits))
            if reviewed_digest(result, variant) != variant['after']:
                raise ValueError('Merged code differs from the expected result')
            return result
    raise ValueError(f'Unrecognized version. Kept {key} with SHA-256 {digest(old)}')


def plan(archive, home, raw, rollback=None):
    spec = json.loads(raw)['files']
    if set(spec) != {DISPATCH, BATCH, HELPER}:
        raise ValueError('Incomplete repair package')
    restore = None
    if rollback:
        if rollback.parent != home or not rollback.name.startswith(PREFIX) or rollback.resolve()!=rollback:
            raise ValueError('Expected the private backup produced by this ZIP')
        record = load(rollback/'backup.json')
        restore = record['files']
        if not restore or record['manifest_sha256'] != digest(raw) or not restore.keys() <= spec.keys():
            raise ValueError('Backup belongs to a different package')
    changes = []
    for key in (HELPER, BATCH, DISPATCH):
        path = checked(home / destination(key))
        old = current(path)
        if not restore:
            new = replacement(archive, key, spec[key], old)
        else:
            if key not in restore:
                continue
            saved = restore[key]
            new = checked(rollback/key).read_bytes() if saved['before'] else None
            if digest(new) != saved['before'] or digest(replacement(archive,key,spec[key],new)) != saved['after']:
                raise ValueError('Invalid source backup')
            if old != new and digest(old) != saved['after']:
                raise ValueError('Edited after installation. Kept ' + str(path))
        if old == new:
            continue
        if new is not None:
            compile(new, str(path), 'exec')
        mode = stat.S_IMODE(path.stat().st_mode) & 0o777 if old is not None else 0o600
        changes.append(Change(key, path, old, new, mode))
    return changes


def install(archive, home, marker, raw, args):
    rollback = args.rollback.expanduser().absolute() if args.rollback else None
    changes = plan(archive, home, raw, rollback)
    if not rollback:
        preflight(home, changes)
    if args.sync_reports:
        from reconcile_reporting import reconcile
        reconcile(home)
        if changes != plan(archive, home, raw):
            raise ValueError('Source changed during Git synchronization')
    if not args.apply or not changes:
        print(f'{len(changes)} pending source changes. No installed code changed.')
        return
    if not rollback:
        backup(home, raw, changes)
    done = []
    try:
        for item in changes:
            if not checked(marker).is_file():
                raise ValueError('Stop marker withdrawn')
            commit(item)
            done.append(item)
        if any(current(item.path) != item.new for item in changes):
            raise ValueError('Source verification failed')
    except BaseException:
        for item in reversed(done):
            commit(item.reverse())
        raise
    print(f"Verified {len(done)} source changes. Controller remains stopped.")


def storage(home, marker, raw, apply):
    master = home / STATE / 'parquet-master'
    receipt = load(master/'latest.json')
    task = master/TASK
    work = Path(receipt['work_directory'])
    if (receipt['input_revision'] != FROZEN or receipt['task_key'] != TASK or
            Path(receipt['task_directory']) != task or work.resolve() != work or
            work.name != TASK or work.parent.name != 'parquet-master' or
            not checked(work/'.parallel-coordinator.lock').is_file()):
        raise ValueError('Unexpected workspace or missing coordinator lock')
    mount = work/'private-staging/home-output'
    if not mount.is_mount() or mount.resolve()!=mount or mount.stat().st_dev==work.stat().st_dev:
        raise ValueError('Expected the existing private output mount. Nothing released.')
    return release(home, work, task, json.loads(raw)['routes'], marker, apply=apply)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--check', action='store_true', help='preview code changes (default)')
    group.add_argument('--apply', action='store_true', help='install code changes or apply a rollback')
    group.add_argument('--preview-parts', action='store_true', help='inspect cache dependencies only')
    group.add_argument('--release-parts', action='store_true',
                       help='verify and remove only redundant 2017 and 2018 ACS transport parts')
    parser.add_argument('--sync-reports', action='store_true')
    parser.add_argument('--rollback', type=Path, metavar='BACKUP')
    args = parser.parse_args()
    if (args.sync_reports and (args.rollback or not args.apply)) or (args.rollback and (args.preview_parts or args.release_parts)):
        parser.error('Use --sync-reports with --apply for installation only. Keep cache operations separate.')
    os.umask(0o077)
    home = Path.home().resolve()
    try:
        with ZipFile(sys.argv[0]) as archive, stopped(home) as marker:
            raw = archive.read(MANIFEST)
            if args.preview_parts or args.release_parts:
                storage(home, marker, raw, args.release_parts)
            else:
                install(archive, home, marker, raw, args)
    except (BadZipFile, OSError, ValueError, KeyError, SyntaxError, TypeError,
            sqlite3.Error, subprocess.SubprocessError) as error:
        sys.exit(f'Operation stopped: {error}')


if __name__ == '__main__':
    main()
