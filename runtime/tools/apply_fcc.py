"""Install the FCC readers on the existing stopped controller or restore its source backup."""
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

from apply_drain import backup, PREFIX
from apply_format_support import (AGENT, STATE, TASK, Change, checked, commit, current,
                                  destination, digest, load, stopped)

MANIFEST = 'FCC_MANIFEST.json'
FROZEN = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
BASE = 'runtime/SubstanceNet/substancenet_master_'
BATCH, DATA, FORMATS, RECONCILE, BINDINGS, PAGES, DECODE = (
    BASE + name + '.py' for name in ('batch', 'data', 'formats', 'reconcile',
                                    'fcc_bindings', 'fcc_pages', 'fcc_decode'))
ORDER = (BINDINGS, DECODE, PAGES, FORMATS, DATA, RECONCILE, BATCH)
PAIR_MARKER = b'_FORMAT_SIGNATURE_PAIRS = {}'


def workspace(home):
    master = home / STATE / 'parquet-master'
    receipt = load(master / 'latest.json')
    work = Path(receipt['work_directory'])
    if (receipt['input_revision'] != FROZEN or receipt['task_key'] != TASK
            or Path(receipt['task_directory']) != master/TASK or work.resolve() != work
            or work.name != TASK or work.parent.name != 'parquet-master'
            or not checked(work/'.parallel-coordinator.lock').is_file()
            or not checked(work/'inputs/catalog.sqlite3').is_file()):
        raise ValueError('Unexpected workspace or missing coordinator lock or catalog')
    return work


def separate_signatures(key, source):
    """Keep the dynamic signature table intact while matching the reviewed line offsets."""
    if key != DATA:
        return source, None
    start = b'\n_FORMAT_SIGNATURE_PAIRS = '
    end = b'\n\n\ndef _pre_formats_signature('
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError('Unrecognized format signature boundaries')
    i = source.index(start) + 1
    j = source.index(end, i)
    original = source[i:j]
    if not isinstance(ast.literal_eval(original.split(b' = ', 1)[1].decode()), dict):
        raise ValueError('Expected a literal reader signature table')
    return source[:i] + PAIR_MARKER + source[j:], original


def reviewed(source, positions):
    lines = source.splitlines(keepends=True)
    private = []
    for pos in positions:
        if not 1 <= pos <= len(lines):
            raise ValueError('Truncated converter module')
        private.append(lines[pos-1])
        lines[pos-1] = b'# local line\n'
    return digest(b''.join(lines)), private


def apply_merged(key, old, variant):
    original, signatures = separate_signatures(key, old)
    if reviewed(original, variant['after_lines'])[0] == variant['after']:
        return old
    signature, private = reviewed(original, variant['before_lines'])
    if signature != variant['before']:
        raise ValueError(f'Unrecognized installed {key}. Kept SHA-256 {digest(old)}')
    lines = original.splitlines(keepends=True)
    cursor, output = 0, []
    for edit in variant['edits']:
        start, stop = edit['start'], edit['stop']
        if not cursor <= start <= stop <= len(lines) or any(
                start < pos <= stop for pos in variant['before_lines']):
            raise ValueError('Reader changes overlap retained private code')
        output.extend(lines[cursor:start])
        output.append(''.join(edit['insert']).encode())
        cursor = stop
    result = b''.join(output + lines[cursor:])
    if reviewed(result, variant['after_lines']) != (variant['after'], private):
        raise ValueError('Reader edits did not preserve the reviewed implementation')
    if signatures is not None:
        if result.count(PAIR_MARKER) != 1:
            raise ValueError('Could not preserve reader signatures')
        result = result.replace(PAIR_MARKER, signatures)
    return result


def extend_reconciliation(old):
    """Add two literal suffixes to source 50. Keep every other installed byte."""
    module = ast.parse(old)
    tables = [n.value for n in module.body if isinstance(n, ast.Assign)
              and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
              and n.targets[0].id == 'EXPANDED_SCHEMA_SUFFIXES']
    methods = [n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'matches_schema']
    if len(tables) != 1 or not isinstance(tables[0], ast.Dict) or len(methods) != 1:
        raise ValueError('Unrecognized reconciliation implementation')
    entries = [v for k, v in zip(tables[0].keys, tables[0].values)
               if isinstance(k, ast.Constant) and k.value == 50]
    if len(entries) != 1 or not isinstance(entries[0], ast.Set) or not any(
            isinstance(v, ast.Name) and v.id == 'FCC_TERMINAL_SCHEMA_SUFFIX' for v in entries[0].elts):
        raise ValueError('Unrecognized FCC reconciliation rules')
    additions = ('-fcc-pages-v1', '-fcc-sidecar-v1')
    missing = [repr(suffix) for suffix in additions if not any(
        isinstance(v, ast.Constant) and v.value == suffix for v in entries[0].elts)]
    if not missing:
        return old
    entry = entries[0].elts[-1]
    lines = old.splitlines(keepends=True)
    i = sum(map(len, lines[:entry.end_lineno-1])) + entry.end_col_offset
    return old[:i] + (', ' + ', '.join(missing)).encode() + old[i:]


def replacement(archive, key, spec, old):
    incoming = archive.read(key)
    if digest(incoming) != spec['after']:
        raise ValueError('Unexpected package bytes for ' + key)
    if old == incoming or digest(old) == spec['before']:
        return incoming
    if old is not None and key in {DATA, BATCH}:
        return apply_merged(key, old, spec['merged'])
    if old is not None and key == RECONCILE:
        return extend_reconciliation(old)
    raise ValueError(f'Unrecognized installed {key}. Kept SHA-256 {digest(old)}')


def plan(archive, home, raw, rollback=None):
    manifest = json.loads(raw)
    files = manifest['files']
    if manifest['version'] != 1 or set(files) != set(ORDER):
        raise ValueError('Incomplete FCC source update')
    if rollback:
        if rollback.parent != home or not rollback.name.startswith(PREFIX) or rollback.resolve() != rollback:
            raise ValueError('Expected a private backup from this ZIP in the home directory')
        record = load(rollback/'backup.json')
        restore = record['files']
        if not restore or record['manifest_sha256'] != digest(raw) or not restore.keys() <= files.keys():
            raise ValueError('Backup does not match this installation')
    changes = []
    for key in reversed(ORDER) if rollback else ORDER:
        if key not in files or (rollback and key not in restore):
            continue
        path = checked(home / destination(key))
        old = current(path)
        if rollback:
            saved = restore[key]
            new = checked(rollback/key).read_bytes() if saved['before'] else None
            if digest(new) != saved['before'] or digest(replacement(archive,key,files[key],new)) != saved['after']:
                raise ValueError(f'Invalid source backup for {key}')
            if old != new and digest(old) != saved['after']:
                raise ValueError(f'Edited since installation. Kept {path}')
        else:
            new = replacement(archive, key, files[key], old)
        if old == new:
            continue
        if new is not None:
            compile(new, str(path), 'exec')
        mode = stat.S_IMODE(path.stat().st_mode) & 0o777 if old is not None else 0o600
        changes.append(Change(key, path, old, new, mode))
    return changes


PROBE = """
from collections import Counter
import json
from pathlib import Path
import sqlite3
import sys
sys.path[:0] = sys.argv[2:]
import pyarrow.parquet
from substancenet_master_data import _compatible_implementations
from substancenet_master_dispatch import discover_configurations
from substancenet_master_reconcile import matches_schema
from substancenet_master_formats import kind
from substancenet_master_fcc_pages import convert, describe, reservation, route_for
from substancenet_master_fcc_decode import decode
implementations = _compatible_implementations('native_extra')
if (not all(key+'_sha256' in implementations[0] for key in ('fcc_pages','fcc_decode','fcc_bindings'))
        or not any('fcc_pages_sha256' not in old for old in implementations[1:])):
    raise RuntimeError('The native reader transition fingerprint is missing')
for suffix in ('-fcc-pages-v1', '-fcc-sidecar-v1'):
    desc = dict(schema_id='test'+suffix, metadata=dict(census_table=dict(table_id='test', schema_id='original')))
    if not matches_schema(desc, 'test', 50, 'original') or matches_schema(desc, 'test', 49, 'original'):
        raise RuntimeError('The FCC reconciliation rules did not load')
db = sqlite3.connect(Path(sys.argv[1]).as_uri()+'?mode=ro', uri=True)
routes = Counter()
for raw, in db.execute("SELECT payload FROM records WHERE catalog='tables' AND source_row=50 AND json_extract(payload,'$.format')='tar'"):
    item = json.loads(raw)
    route = route_for(item)
    if not route or kind(item) != route:
        raise RuntimeError('Missing FCC reader for ' + item['table_id'])
    routes[route] += 1
if routes != {'fcc_pages':12, 'fcc_identity':12}:
    raise RuntimeError('Unexpected FCC selector counts ' + str(routes))
"""


def probe(home, work, changes):
    repo = home / 'SubstanceNet'
    with tempfile.TemporaryDirectory(prefix='.sn-fcc-', dir=home) as tmp:
        stage = Path(tmp)
        for item in changes:
            (stage/item.path.name).write_bytes(item.new)
        for path in repo.glob('substancenet_master_*.py'):
            if not (stage/path.name).exists():
                (stage/path.name).symlink_to(path)
        result = subprocess.run([sys.executable, '-IB', '-X', f'pycache_prefix={tmp}/bytecode',
                                 '-c', PROBE, work/'inputs/catalog.sqlite3', stage, repo,
                                 home/AGENT, home/'substancenet-runtime'], cwd=stage,
                                stdin=subprocess.DEVNULL, text=True, capture_output=True, timeout=90)
        if result.returncode:
            raise ValueError('FCC import check failed. ' + result.stderr[-1100:])


def deploy(archive, home, apply=False, rollback=None):
    raw = archive.read(MANIFEST)
    with stopped(home, wait_seconds=45) as marker:
        work = workspace(home)
        if apply and not rollback:
            from fcc_space import report
            report(home, work)
        changes = plan(archive, home, raw, rollback)
        if not rollback:
            probe(home, work, changes)
            print('Reader check passed | 12 FCC page archives and 12 sidecar identities', flush=True)
        if not apply:
            print('Preview only. Pending changes', len(changes))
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
        except BaseException:
            for item in reversed(done):
                try:
                    commit(item.reverse())
                except (OSError, ValueError) as error:
                    print(f'Check backup for {item.path}. {error}', file=sys.stderr)
            raise
        if not rollback:
            from fcc_space import before_pilot
            before_pilot(home, work)
        print('FCC source files', 'restored' if rollback else 'installed', len(done),
              '| controller stopped | no conversion requested')


def run_pilot(home):
    """Use the installed deterministic controller with an explicit list of 13 IDs."""
    from fcc_space import finish, PAGES, IDENTITY
    repo = home/'SubstanceNet'
    sys.path.insert(0,str(repo))
    from substancenet_master_fcc_bindings import BINDINGS
    metadata = sorted({b.identity_id for b in BINDINGS.values()})
    smallest = min(BINDINGS.values(),key=lambda b:b.archive_size)
    if (len(metadata) != 12 or smallest.pages_id != PAGES or smallest.identity_id != IDENTITY
            or PAGES in metadata):
        raise ValueError('Unexpected FCC pilot selection')
    controller = str(repo/'substancenet')
    command = [controller,'convert','--workers','3','--target-free-gib','2','--source-row','50']
    for task in [PAGES, *metadata]:
        command.extend(['--table-id',task])
    print('FCC | 12 metadata objects and one archive |', smallest.name, flush=True)
    code = subprocess.run(command, cwd=home).returncode
    subprocess.run([controller,'stop'], cwd=home, check=True)
    with stopped(home,wait_seconds=45):
        work = workspace(home)
        finish(home,work)
        uri = (work/'parallel_batches.sqlite3').resolve(strict=True).as_uri()+'?mode=ro'
        db = sqlite3.connect(uri,uri=True,timeout=15)
        try:
            done = {task for task, in db.execute(
                "SELECT DISTINCT task_id FROM jobs WHERE state='validated' AND rows=1 "
                "AND family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved' "
                "AND task_id IN (" + ','.join('?' for _ in metadata) + ")", metadata)}
        finally:
            db.close()
        print('FCC metadata |', str(len(done))+'/12 validated | controller stopped',flush=True)
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--apply', action='store_true')
    mode.add_argument('--pilot', action='store_true',
                      help='install and convert 12 FCC sidecars plus the smallest TAR with the local controller')
    mode.add_argument('--check', action='store_true', help='preview changes (default)')
    mode.add_argument('--finish-pilot', action='store_true', help='report the stopped FCC pilot and release its eligible temporary cache copy')
    parser.add_argument('--rollback', type=Path, metavar='BACKUP')
    args = parser.parse_args()
    if (args.finish_pilot or args.pilot) and args.rollback:
        parser.error('Keep pilot cleanup separate from rollback')
    os.umask(0o077)
    try:
        if args.finish_pilot:
            from fcc_space import finish
            home = Path.home().resolve()
            with stopped(home, wait_seconds=45):
                finish(home, workspace(home))
            return
        with ZipFile(sys.argv[0]) as archive:
            rollback = args.rollback.expanduser().absolute() if args.rollback else None
            deploy(archive, Path.home().resolve(), args.apply or args.pilot, rollback)
        if args.pilot:
            sys.exit(run_pilot(Path.home().resolve()))
    except (BadZipFile, OSError, ValueError, TypeError, KeyError, SyntaxError, RuntimeError, sqlite3.Error,
            subprocess.SubprocessError) as error:
        sys.exit(f'FCC update stopped. {error}')


if __name__ == '__main__':
    main()
