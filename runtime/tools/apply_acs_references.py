"""Preview or install the ACS reference rules while the existing master is stopped."""
import argparse
import ast
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

from apply_drain import PREFIX, backup
from apply_format_support import (AGENT, STATE, TASK, Change, apply_reviewed_edits, checked,
                                  commit, current, destination, digest, load, stopped)

MANIFEST = 'ACS_REFERENCE_MANIFEST.json'
FROZEN = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
COVERAGE = 'runtime/SubstanceNet/substancenet_master_coverage.py'
REFERENCES = 'runtime/SubstanceNet/substancenet_master_acs_references.py'
OUTCOMES = f'runtime/{AGENT}/next_agent/original_outcomes.py'
KEYS = (REFERENCES, COVERAGE, OUTCOMES)


# This controller was edited on the droplet. Only its original digest is
# available here. Never substitute the repository copy for its implementation.
PRIVATE_OUTCOMES = '88727fda5fe4a38f0188b77f15740c6660da15bf1b54968476f8dad7b72e7238'
METHOD = b'    def resolved('
INNER = b'    def _retained_outcomes('


def extend_resolver(original, public, pinned):
    """Retain the installed resolver in place behind the same public entry point."""
    if public.count(METHOD) != 1 or public.count(INNER) != 1:
        raise ValueError('Unexpected ACS resolver implementation')
    extension = public[public.index(METHOD):public.index(INNER)+len(INNER)]
    if original.count(extension) == 1:
        before = original.replace(extension, METHOD, 1)
        if digest(before) == pinned and extend_resolver(before, public, pinned) == original:
            return original
    if digest(original) != pinned:
        raise ValueError(f'Unrecognized version. Kept {OUTCOMES} with SHA-256 {digest(original)}')
    classes = [n for n in ast.parse(original).body
               if isinstance(n, ast.ClassDef) and n.name == 'OriginalReferences']
    if len(classes) != 1 or b'_retained_outcomes' in original:
        raise ValueError('Could not isolate the installed OriginalReferences class')
    methods = [n for n in classes[0].body
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == 'resolved']
    if len(methods) != 1 or methods[0].decorator_list or not isinstance(methods[0], ast.FunctionDef):
        raise ValueError('Could not isolate the installed reference method')
    method = methods[0]
    args = method.args
    positional = args.posonlyargs + args.args
    if (len(positional) != 3 or args.defaults or args.vararg or args.kwarg or args.kwonlyargs
            or method.col_offset != 4):
        raise ValueError('Installed reference method has an incompatible call signature')
    lines = original.splitlines(keepends=True)
    index = method.lineno - 1
    if not lines[index].startswith(METHOD):
        raise ValueError('Unexpected reference method declaration')
    lines[index] = lines[index].replace(METHOD, extension, 1)
    merged = b''.join(lines)
    if merged.count(extension) != 1 or merged.replace(extension, METHOD, 1) != original:
        raise ValueError('Could not preserve the installed outcome implementation')
    compile(merged, OUTCOMES, 'exec')
    return merged


def workspace(home):
    master = home / STATE / 'parquet-master'
    receipt = load(master / 'latest.json')
    work = Path(receipt['work_directory'])
    if (receipt['input_revision'] != FROZEN or receipt['task_key'] != TASK
            or Path(receipt['task_directory']) != master/TASK or work.resolve() != work
            or work.name != TASK or work.parent.name != 'parquet-master'
            or not checked(work/'.parallel-coordinator.lock').is_file()):
        raise ValueError('Unexpected workspace or missing coordinator lock')
    for name in ('inputs/catalog.sqlite3', 'parallel_batches.sqlite3', 'file-coverage.sqlite3'):
        if not checked(work/name).is_file():
            raise ValueError(f'Missing existing master database {name}')
    return work


def replacement(archive, key, spec, old):
    source = archive.read(key)
    if digest(source) != spec['after']:
        raise ValueError(f'Unexpected package bytes for {key}')
    versions = spec.get('variants', [])
    if versions and (key != COVERAGE or len(versions) != 1):
        raise ValueError(f'Unexpected variants for {key}')
    installed = digest(old)
    if old is not None and installed in {v['after'] for v in [spec, *versions]}:
        return old
    if installed == spec['before'] and (old is not None or key == REFERENCES):
        return source
    if key == OUTCOMES and old is not None and spec.get('preserve_before') == PRIVATE_OUTCOMES:
        merged = extend_resolver(old, source, PRIVATE_OUTCOMES)
        print('Verified retained outcome resolver. ACS checks run after existing rules.', flush=True)
        return merged
    if versions and old is not None and installed == versions[0]['before']:
        new = apply_reviewed_edits(key, old, dict(sha256=installed, edits=versions[0]['edits']))
        if digest(new) == versions[0]['after']:
            return new
    raise ValueError(f'Unrecognized version. Kept {key} with SHA-256 {installed}')


def plan(archive, home, raw, rollback=None):
    manifest = json.loads(raw)
    files = manifest['files']
    if manifest['version'] != 1 or set(files) != set(KEYS):
        raise ValueError('Expected exactly the three ACS reference modules')
    if rollback:
        if rollback.parent != home or not rollback.name.startswith(PREFIX) or rollback.resolve() != rollback:
            raise ValueError('Expected a private backup from this ZIP in the home directory')
        record = load(rollback/'backup.json')
        restore = record['files']
        if not restore or record['manifest_sha256'] != digest(raw) or not restore.keys() <= files.keys():
            raise ValueError('Backup does not match the ACS reference update')
    changes = []
    for key in reversed(KEYS) if rollback else KEYS:
        path = checked(home / destination(key))
        old = current(path)
        if rollback:
            if key not in restore:
                continue
            saved = restore[key]
            new = checked(rollback/key).read_bytes() if saved['before'] else None
            if digest(new) != saved['before'] or digest(replacement(archive,key,files[key],new)) != saved['after']:
                raise ValueError(f'Invalid source backup for {key}')
            if old != new and digest(old) != saved['after']:
                raise ValueError(f'Edited since installation. Kept {path}')
        else:
            new = replacement(archive, key, files[key], old)
        if new == old:
            continue
        if new is not None:
            compile(new, str(path), 'exec')
        mode = stat.S_IMODE(path.stat().st_mode) & 0o777 if old is not None else 0o600
        changes.append(Change(key, path, old, new, mode))
    return changes


PROBE = """
import sys
from pathlib import Path
stage, home, agent, work = map(Path, sys.argv[1:5])
sys.path[:0] = [str(stage/'SubstanceNet'), str(home/'SubstanceNet'),
                str(home/agent), str(home/'substancenet-runtime')]
sys.path.insert(1, sys.argv[6])
import next_agent
next_agent.__path__.insert(0, str(stage/agent/'next_agent'))
from next_agent.original_outcomes import OriginalReferences
from substancenet_master_coverage import collect_file_coverage, _readonly, _metadata
if sys.argv[5] in ('preview', 'apply'):
    from substancenet_master_acs_references import bind_subset, NATIVE, CATALOG, ALIASES
    from inspect_remaining import check_geography
if sys.argv[5] == 'apply':
    if bind_subset(work, check_geography) is False:
        print('ACS partial. No applicable accepted geography job. Alaska remains open.')
if sys.argv[5] != 'preview':
    result = collect_file_coverage(work, force=True)
    if result.get('state') != 'measured':
        raise ValueError(result.get('issue') or 'Coverage refresh did not yield measured counts')
    files, tables = result['files'], result['tables']
    if sys.argv[5] == 'apply':
        with _readonly(work/'file-coverage.sqlite3') as db:
            refs = _metadata(db, 'acs_references', {})
        reviewed = set(refs.get('tables', {}))
        if reviewed:
            retained = OriginalReferences(work)
            resolved = retained.resolved(reviewed, lambda identity: identity == NATIVE)
            if not reviewed.issubset(resolved) or not reviewed.issubset({CATALOG, *ALIASES}):
                raise ValueError('Controller could not resolve the measured ACS reference IDs')
        print('ACS references |', len(refs.get('templates', {})), 'templates,',
              len(refs.get('tables', {})), 'table IDs')
    print(f"Files | {files['completed']:,}/{files['total']:,} complete, "
          f"{files['pending']} pending, {files['partial']} partial, {files['blocked']} blocked")
    print(f"Tables | {tables['with_output_evidence']:,} with evidence, "
          f"{tables['pending']} pending, {tables['blocked']} blocked")
"""


def probe(home, work, mode, package, changes=()):
    """Load fresh imports for each staged, applied or restored source set."""
    with tempfile.TemporaryDirectory(prefix='.sn-reference-', dir=home) as tmp:
        for item in changes:
            path = Path(tmp) / item.path.relative_to(home)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(item.new)
        result = subprocess.run([sys.executable, '-IB', '-X', f'pycache_prefix={tmp}/bytecode',
                                 '-c', PROBE, tmp, home, AGENT, work, mode, package], cwd=tmp,
                                stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if result.returncode:
            raise ValueError(f'{mode} check failed. ' + result.stderr[-1600:])
        if result.stdout:
            print(result.stdout.rstrip(), flush=True)


def deploy(archive, home, apply=False, rollback=None):
    raw = archive.read(MANIFEST)
    package = Path(archive.filename).resolve(strict=True)
    with stopped(home, wait_seconds=45) as marker:
        work = workspace(home)
        if apply and not rollback:
            try:
                import fcc_inventory
                fcc_inventory.report(work)
            except Exception as error:
                print('FCC inventory unavailable.', str(error)[:200])
            sys.stdout.flush()
        changes = plan(archive, home, raw, rollback)
        if not rollback:
            probe(home, work, 'preview', package, changes)
        print('Files to restore' if rollback else 'Files to install', len(changes), flush=True)
        if not apply:
            print('Preview only. No source or coverage changes.')
            return
        if changes and not rollback:
            backup(home, raw, changes)
        done = []
        try:
            for item in changes:
                if not checked(marker).is_file():
                    raise ValueError('Stop marker withdrawn')
                commit(item)
                done.append(item)
            if any(current(item.path) != item.new for item in changes):
                raise ValueError('Installed source verification failed')
            if not checked(marker).is_file():
                raise ValueError('Stop marker withdrawn')
            print('Refreshing retained coverage. No source archive downloads.', flush=True)
            probe(home, work, 'rollback' if rollback else 'apply', package)
        except BaseException:
            for item in reversed(done):
                try:
                    commit(item.reverse())
                except (OSError, ValueError) as error:
                    print(f'Check backup for {item.path}. {error}', file=sys.stderr)
            if done and marker.is_file():
                try:
                    probe(home, work, 'restore', package)
                except (OSError, ValueError, subprocess.SubprocessError) as error:
                    print('Restored coverage refresh failed.', error, file=sys.stderr)
            raise
        print('Controller remains stopped. No conversion requested.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--apply', action='store_true', help='install or restore and refresh coverage')
    mode.add_argument('--check', action='store_true', help='preview changes (default)')
    parser.add_argument('--rollback', type=Path, metavar='BACKUP')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        with ZipFile(sys.argv[0]) as archive:
            rollback = args.rollback.expanduser().absolute() if args.rollback else None
            deploy(archive, Path.home().resolve(), args.apply, rollback)
    except (BadZipFile, OSError, ValueError, TypeError, KeyError, SyntaxError, sqlite3.Error,
            subprocess.SubprocessError) as error:
        sys.exit(f'Update stopped. {error}')


if __name__ == '__main__':
    main()
