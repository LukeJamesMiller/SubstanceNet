"""Check, install or roll back the deterministic scheduler on the stopped droplet."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

from apply_format_support import (AGENT, Change, apply_reviewed_edits, checked,
                                  commit, current, destination, digest, load, stopped)


MANIFEST = 'DRAIN_MANIFEST.json'
PREFIX = 'substancenet-drain-backup-'
DISPATCH = 'runtime/SubstanceNet/substancenet_master_dispatch.py'
SUPERVISOR = f'runtime/{AGENT}/next_agent/supervisor.py'


def versions(key, spec):
    """Only the dispatcher has an overlay for the previously merged reader code."""
    variants = spec.get('variants', [])
    if variants and key != DISPATCH:
        raise ValueError(f'Unexpected source variant for {key}')
    by_digest = {}
    for version in [spec, *variants]:
        old, new = version['before'], version['after']
        if old is None and (key in (DISPATCH, SUPERVISOR) or version is not spec):
            raise ValueError(f'The previous installation is required for {key}')
        if old in by_digest or (old is not None and not re.fullmatch('[a-f0-9]{64}', old)) or not re.fullmatch('[a-f0-9]{64}', new):
            raise ValueError(f'Invalid source hashes for {key}')
        by_digest[old] = version
    return by_digest


def plan(archive, home, raw, rollback=None):
    manifest = json.loads(raw)
    files = manifest['files']
    if manifest['version'] != 1 or not {DISPATCH, SUPERVISOR} <= files.keys():
        raise ValueError('Incomplete or incompatible scheduler manifest.')
    restore = {}
    if rollback:
        if rollback.parent != home or not rollback.name.startswith(PREFIX) or rollback.is_symlink():
            raise ValueError('Choose a scheduler backup in the home directory.')
        record = load(rollback / 'backup.json')
        restore = record['files']
        if not restore or record['manifest_sha256'] != digest(raw) or not restore.keys() <= files.keys():
            raise ValueError('Backup does not match this scheduler update.')
    changes = []
    for key in sorted(restore or files):
        if not key.startswith('runtime/'):
            raise ValueError(f'Unexpected install key: {key}')
        path = checked(home / destination(key))
        if not path.parent.is_dir():
            raise ValueError(f'Missing installation directory: {path.parent}')
        spec = files[key]
        allowed = versions(key, spec)
        old = current(path)
        installed = digest(old)
        if rollback:
            before, after = restore[key]['before'], restore[key]['after']
            if before not in allowed or allowed[before]['after'] != after:
                raise ValueError(f'Invalid backup entry for {key}')
            new = checked(rollback / key).read_bytes() if before else None
            if digest(new) != before:
                raise ValueError(f'Corrupt backup for {key}')
            if installed == before:
                continue
            if installed != after:
                raise ValueError(f'Edited since installation. Kept {path}.')
        else:
            new = archive.read(key)
            if digest(new) != spec['after']:
                raise ValueError(f'Unexpected package bytes for {key}')
            if any(installed == v['after'] for v in allowed.values()):
                continue
            if installed not in allowed:
                raise ValueError(f'Unrecognized version. Kept {path}. SHA-256 {installed}')
            variant = allowed[installed]
            if variant is not spec:
                new = apply_reviewed_edits(key, old, dict(sha256=installed, edits=variant['edits']))
                if digest(new) != variant['after']:
                    raise ValueError(f'Unexpected merged result for {key}')
                print('Verified dispatcher edits against the installed reader version.')
        if new is not None and path.suffix == '.py':
            compile(new, str(path), 'exec')
        mode = stat.S_IMODE(path.stat().st_mode) & 0o777 if old is not None else 0o600
        changes.append(Change(key, path, old, new, mode))
    return changes


PROBE = """
import sys
sys.path[:0] = sys.argv[1:]
import pyarrow.parquet
from substancenet_master_dispatch import run, discover_configurations
from substancenet_master_ready_index import ReadyIndex
from substancenet_master_receipt_map import open_map
from substancenet_master_drain import drain_families
from substancenet_master_data import _FORMAT_READER_DEFINITIONS
from next_agent.supervisor import launch
if 'native_extra' not in _FORMAT_READER_DEFINITIONS:
    raise RuntimeError('Install the previous reader merge first.')
"""


def preflight(home, changes):
    """Import the staged scheduler and installed dependencies without starting work."""
    with tempfile.TemporaryDirectory(prefix='.sn-drain-check-', dir=home) as tmp:
        stage = Path(tmp)
        for item in changes:
            path = stage / item.path.relative_to(home)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(item.new)
        package = stage / AGENT / 'next_agent'
        package.mkdir(parents=True, exist_ok=True)
        for module in (home / AGENT / 'next_agent').glob('*.py'):
            target = package / module.name
            if not target.exists():
                target.symlink_to(module)
        result = subprocess.run([home / 'substancenet-parquet/bin/python', '-IB', '-c', PROBE,
                                 stage / 'SubstanceNet', home / 'SubstanceNet', stage / AGENT,
                                 home / AGENT, home / 'substancenet-runtime'],
                                stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                cwd=tmp, timeout=60)
        if result.returncode:
            raise ValueError('Staged import check failed. ' + result.stderr[-1500:])
    print('Verified scheduler, dispatcher, recovery, map and reader imports.')


def backup(home, raw, changes):
    """Publish a private backup in one rename, before changing any live source."""
    with tempfile.TemporaryDirectory(prefix='.' + PREFIX, dir=home) as tmp:
        root = Path(tmp)
        files = {}
        for item in changes:
            if item.old is not None:
                path = root / item.key
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(item.old)
                if path.read_bytes() != item.old:
                    raise OSError(f'Backup verification failed for {item.path}')
            files[item.key] = dict(before=digest(item.old), after=digest(item.new))
        receipt = dict(manifest_sha256=digest(raw), files=files)
        index = root / 'backup.json'
        index.write_text(json.dumps(receipt, indent=2) + '\n')
        if load(index) != receipt:
            raise OSError('Backup receipt verification failed.')
        final = home / root.name[1:]
        if final.exists() or final.is_symlink():
            raise ValueError('Backup path already exists.')
        root.rename(final)
    print(f'Backup: {final}', flush=True)
    return final


def deploy(archive, home, apply=False, rollback=None, sync_reports=False):
    if sync_reports and (not apply or rollback):
        raise ValueError('Use --sync-reports with --apply during installation only.')
    raw = archive.read(MANIFEST)
    with stopped(home) as marker:
        changes = plan(archive, home, raw, rollback)
        if not rollback:
            preflight(home, changes)
        if sync_reports:
            from reconcile_reporting import reconcile
            reconcile(home)
            if changes != plan(archive, home, raw):
                raise ValueError('Installed files changed during report synchronization.')
        print('Files to', 'restore:' if rollback else 'install:', len(changes))
        if not apply or not changes:
            print('No source changes. Controller remains stopped.')
            return
        if not rollback:
            backup(home, raw, changes)
        done = []
        try:
            for item in changes:
                if not checked(marker).is_file():
                    raise ValueError('Owner stop was withdrawn.')
                commit(item)
                done.append(item)
            for item in done:
                if current(item.path) != item.new:
                    raise ValueError(f'Verification failed for {item.path}')
        except BaseException:
            for item in reversed(done):
                try:
                    commit(item.reverse())
                except (OSError, ValueError) as error:
                    print(f'Manual recovery needed for {item.path}: {error}', file=sys.stderr)
            raise
        print(f'Verified {len(done)} source changes. Controller remains stopped.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--apply', action='store_true', help='write source changes')
    mode.add_argument('--check', action='store_true', help='dry run (default)')
    parser.add_argument('--rollback', type=Path, metavar='BACKUP')
    parser.add_argument('--sync-reports', action='store_true', help='also integrate GitHub main before installation')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        with ZipFile(sys.argv[0]) as archive:
            rollback = args.rollback.expanduser().absolute() if args.rollback else None
            deploy(archive, Path.home().resolve(), args.apply, rollback, args.sync_reports)
    except (BadZipFile, OSError, ValueError, TypeError, KeyError, SyntaxError,
            subprocess.SubprocessError) as error:
        sys.exit(f'Update stopped: {error}')


if __name__ == '__main__':
    main()
