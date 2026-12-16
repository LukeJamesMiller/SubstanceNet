"""Connect Review 03 to the retained deterministic SubstanceNet engine.

No operation creates a collection, task, spending epoch, or run. The default
probe is read-only. Explicit local conversion uses the existing census, readers,
worker pool, and canonical job journal. The real-source proof writes only an
isolated review table, with read-only existing census access.

This review adapter does not publish to GitHub or initiate paid agent work.
"""
import argparse
from contextlib import contextmanager, nullcontext
import csv
import fcntl
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time

from .retained import FROZEN_REVISION, inspect_existing, readonly, state_directory
from .state import read, write, now, process_identity
from .storage import alternate_cache, relocate, digest_file, GIB
from .reporting import interval, terminal, markdown, disk_sample

PACKAGE = Path(__file__).resolve().parent.parent
SAMPLE = PACKAGE / 'evidence' / '2018_DISTRICTOFCOLUMBIA_COUNTY.csv'
SAMPLE_EVIDENCE = PACKAGE / 'evidence' / 'SOURCE.json'


@contextmanager
def owner_lock(state):
    """Same lock as the deployed master and all prior collection supervisors."""
    path = Path(state) / 'supervisor.lock'
    if path.is_symlink():
        raise ValueError('Shared supervisor lock is not an ordinary file')
    with path.open('a+') as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('The existing supervisor is still running. Use the existing stop command before running this review operation.') from None
        try:
            yield stream
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def locate_tables(catalog, source_path, *, source_row=None, digest=None):
    """Resolve the recorded file identity, then its native tables. No recensus."""
    with readonly(catalog) as db:
        # A full retained path is preferred. A basename is allowed only when
        # the frozen catalog has one matching source-qualified occurrence.
        relative = source_path
        prefix = f'snapshots/first-2025-12/row_{source_row:02d}/' if source_row is not None else ''
        if prefix and source_path.startswith(prefix):
            relative = source_path.removeprefix(prefix)
        query = '''SELECT identity,payload FROM records WHERE catalog='assets'
                   AND (json_extract(payload,'$.evidence_reference')=? OR json_extract(payload,'$.path')=? OR json_extract(payload,'$.path')=?)'''
        args = [source_path, source_path, relative]
        if source_row is not None:
            query += ' AND source_row=?'
            args.append(source_row)
        assets = [(identity, json.loads(payload)) for identity, payload in db.execute(query, args)]
        if digest is not None:
            assets = [(identity, asset) for identity, asset in assets if asset.get('sha256') in (None, digest)]
        if len(assets) != 1:
            raise ValueError(f'Expected one frozen census occurrence for {source_path}; got {len(assets)}. Use a qualified source path/row.')
        asset_id, asset = assets[0]
        tables = [json.loads(payload) for (payload,) in db.execute(
            "SELECT payload FROM records WHERE catalog='tables' AND asset_id=? ORDER BY ordinal", (asset_id,))]
    return asset, tables


def load_paths(repository, runtime, state):
    # Same repository identity/path discovery as the existing owner CLI.
    repository, runtime = Path(repository).resolve(), Path(runtime).resolve()
    state = Path(state).resolve() if state else state_directory(repository, runtime)
    probe = inspect_existing(state)
    work = Path(probe['paths']['work']['path'])
    task = Path(probe['paths']['task_receipt']['path']).parent
    return repository, runtime, state, work, task, probe


def existing_controls(repository, runtime, state):
    sys.path.insert(0, str(repository))
    sys.path.insert(0, str(runtime))
    from substancenet_master_control import requested_controls
    return requested_controls(repository, state)['controls']


def configure_environment(repository, runtime, work, overlay, cache, control_path, operation):
    """Pass only actual restoration grants to deterministic conversion.

    The inherited credential loader uses private runtime configuration. No
    OpenAI model/Admin keys are exported to worker commands.
    """
    import re
    env = {k: v for k, v in os.environ.items() if not re.search('KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|ASKPASS', k, re.I)}
    token = next((os.environ[k] for k in ('SUBSTANCENET_RELEASE_TOKEN', 'GITHUB_TOKEN', 'GH_TOKEN', 'GITHUB_API_TOKEN') if os.environ.get(k)), None)
    if token:
        env['SUBSTANCENET_RELEASE_TOKEN'] = token
    for name in ('RCLONE_CONFIG', 'RCLONE_CONFIG_PASS'):
        if os.environ.get(name): env[name] = os.environ[name]
    env.update(PYTHONPATH=os.pathsep.join(dict.fromkeys(map(str, (repository, runtime, PACKAGE)))),
               PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1', GIT_TERMINAL_PROMPT='0',
               SUBSTANCENET_CACHE_OBJECTS=str(cache), SUBSTANCENET_MASTER_PARALLEL_CONTROLS=str(control_path),
               SUBSTANCENET_MASTER_OPERATION_ID=operation)
    # Avoid nested BLAS/Arrow oversubscription; this is an adjustable default,
    # not one process per CPU or a reader admission restriction.
    for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'ARROW_NUM_THREADS'):
        env.setdefault(name, '1')
    return env


def coverage_receipt(measured):
    """Keep table and file totals together with their actual measurement time."""
    return {k: measured[k] for k in ('state', 'completed_percent', 'as_of', 'files', 'tables',
            'journal', 'basis', 'worklist_path', 'evidence_paths') if k in measured}


def local_status(work, task, probe, *, state, operation=None, issue=None, emit=True):
    """Use current metadata; don't claim that a stale PID is still running."""
    progress = read(work / 'progress.json', {})
    data = {'observed_utc': now(), 'run_id': probe['run_id'], 'task_key': probe['task_key'],
            'input_revision': probe['input_revision'], 'state': state, 'operation_id': operation,
            'issue': issue, 'saved_file_coverage': probe.get('last_file_coverage', {}),
            'saved_source_map': probe.get('last_source_map', {}), 'spending': probe.get('spending', {}),
            'spending_as_of': probe.get('observed_utc'),
            'disk': {str(path): shutil.disk_usage(path).free for path in (Path.home(), work)},
            'worker_checkpoint': progress if progress.get('operation_id') == operation else {}}
    status_path = task / 'next-review03' / 'STATUS.json'
    data['disk_free_bytes'] = disk_sample(work)
    data['interval'] = interval(data, read(status_path, {}), baseline_label='previous conversion report')
    write(status_path, data)
    r = data['worker_checkpoint'].get('resources', {})
    coverage = data['saved_file_coverage']
    counts = data['worker_checkpoint'].get('counts', {})
    report_markdown = ('# SubstanceNet deterministic conversion status\n\n'
                + f"Observed UTC: {data['observed_utc']} | State: {state}\n\n"
                + f"Existing run: {probe['run_id']}\n\n"
                + f"Saved census file coverage: {coverage.get('completed_percent', 'unknown')}%; measured {coverage.get('as_of', 'unknown')} (not a live percentage).\n\n"
                + f"Conversion workers: {r.get('active_workers', 0)} active of {r.get('requested_workers', 'unknown')} requested. Resource deferrals: {r.get('resource_deferred', 0)}.\n\n"
                + f"Activity: {progress.get('activity', '')}. {issue or ''} {r.get('throttling_reason') or ''}\n\n"
                + f"Canonical/batch checkpoint counts: {json.dumps(counts)}\n\n"
                + markdown(data['interval']) + '\n\n'
                + f"Existing spending: {json.dumps({k:v for k,v in data['spending'].items() if k.endswith('_usd')})}\n\n"
                + 'No paid inference or GitHub publication performed by this deterministic review command. See STATUS.json for detailed evidence.\n')
    (task / 'next-review03' / 'STATUS.md').write_text(report_markdown)
    if emit:
        print(f"MASTER {state} | {r.get('active_workers', 0)} active conversion workers | {data['observed_utc']} | {issue or progress.get('activity', '')}", flush=True)
        print(terminal(data['interval']), flush=True)
    return data


def real_source_review(repository, runtime, state, work, task, probe, output):
    """Run the existing reader on actual frozen bytes; verify every sample value.

    This is deliberately a separate review output, not another pilot row in
    the canonical production journal. It does not reconvert accepted production
    tables or pretend the review output increased canonical file coverage.
    """
    evidence = read(SAMPLE_EVIDENCE)
    if digest_file(SAMPLE) != evidence['sha256']:
        raise ValueError('The review source differs from the frozen manifest digest')
    sys.path.insert(0, str(repository))
    import pyarrow  # Real conversion dependency, not a custom writer or fake.
    from substancenet_master_batch import census_text_reader
    from substancenet_master_data import build_table, MasterInterface
    output = Path(output).resolve()
    # The review's exact source is already materialized. The actual census
    # record, not a new profiler or a guessed identity, provides the descriptor.
    # No need to invoke restoration or write to a production cache.
    if output.is_relative_to(work):
        raise ValueError('Choose a separate review output directory on the primary filesystem')
    catalog = work / 'inputs/catalog.sqlite3'
    asset, tables = locate_tables(catalog, evidence['source_path'], source_row=48, digest=evidence['sha256'])
    if len(tables) != 1:
        raise ValueError('The frozen sample must have one recorded native table')
    table = tables[0]
    with readonly(catalog) as db:
        records = db.execute("SELECT payload FROM records WHERE catalog='schemas' AND identity=?", (table['schema_id'],)).fetchall()
    if len(records) != 1:
        raise ValueError('The frozen sample schema is missing or ambiguous')
    schema = json.loads(records[0][0])
    if (table['format'] != 'csv' or table.get('archive_member')
            or table['name'] not in (asset['path'], 'csv_profile')
            or asset.get('size_bytes') != evidence['bytes']):
        raise ValueError('This proof is for the selected recorded whole-file CSV; no replacement source was selected')
    source = asset.get('evidence_reference')
    if not source:
        raise ValueError('The existing census does not identify the sample source document')
    reader = census_text_reader(table)
    # An actual UTF-8 BOM is encoding evidence, not an unrecorded value change.
    if SAMPLE.read_bytes().startswith(b'\xef\xbb\xbf') and reader['encoding'].lower().replace('_','-') in ('utf-8', 'utf8'):
        reader.update(encoding='utf-8-sig', encoding_evidence='Observed UTF-8 BOM in the verified retained file')
    fields = [dict(f, native_name=f['name'], native_position=f['position'] + 1,
                   census_native_position=f['position'], census_position_convention='zero_based')
              for f in schema['fields']]
    role = asset.get('role', 'unclassified')
    gaps = [] if role == 'original' and asset.get('logical_original') is not False else [
        'Publisher-original status or upstream derivation remains unresolved; direct file mapping is exact.']
    descriptor = dict(source_row=48, source_occurrence_id=asset['asset_id'], table_id=table['table_id'],
        schema_id=table['schema_id'], artifact=dict(asset_id=asset['asset_id'], path=str(SAMPLE),
        source_path=source, sha256=evidence['sha256'], identity_basis='verified_sha256'), fields=fields,
        reader=reader, native_table=dict(kind='whole_file', name=table['name']),
        lineage=dict(level='direct_record_field'), metadata=dict(census_table=table,
        source_role=role, logical_original=asset.get('logical_original'), upstream_lineage_gaps=gaps,
        source_provenance=dict(census_asset=asset,census_table_id=table['table_id'],retained_source_reference=source,
            retained_sha256=evidence['sha256'],retained_size_bytes=evidence['bytes']),release_eligible=False))
    # The existing master writer and native namespace/field identifiers are
    # reused. This independent review output does not touch the master journal.
    result = build_table(descriptor, output)
    interface = MasterInterface(output)
    native_fields = [f['native_name'] for f in result['descriptor']['fields']]
    master_columns = [f['master_column'] for f in result['descriptor']['fields']]
    with SAMPLE.open(encoding='utf-8-sig', newline='') as stream:
        header, *rows = csv.reader(stream)
    if native_fields != header:
        raise ValueError('Reader field mapping does not preserve the native header')
    batches = list(interface.scan(table['table_id'], columns=master_columns))
    actual = [[row[col] for col in master_columns] for batch in batches for row in batch.to_pylist()]
    if actual != rows:
        raise ValueError('Parquet read-back differs from exact native lexical records')
    identity = result['record_identity']
    record_id = f"snmr-v1:{identity['namespace']}:{identity['first_native_ordinal']}"
    trace = interface.trace(record_id, 'FIPS')
    if trace['artifact']['sha256'] != evidence['sha256'] or trace['native_selector']['native_field_name'] != 'FIPS':
        raise ValueError('Native row/field provenance lookup disagrees with the retained source')
    report = {'state': 'verified_real_source_parquet', 'observed_utc': now(), 'source': evidence,
              'asset_id': asset['asset_id'], 'table_id': table['table_id'], 'native_fields': len(header),
              'rows': len(rows), 'output_root': str(output), 'parquet_files': result['data_files'],
              'manifest': result['manifest_path'], 'record_id': record_id, 'trace': trace,
              'pyarrow_version': pyarrow.__version__, 'canonical_production_advancement': 0,
              'paid_model_requests': 0, 'note': 'Isolated review conversion; existing canonical output and ledger unchanged.'}
    write(output / 'REVIEW_RESULT.json', report)
    return report


def run_conversion(repository, runtime, state, work, task, probe, source_rows, table_ids, *, target_gib, primary, workers=None, retry=None, lock_held=False, control_reader=None, status_hook=None, deferred_tables_path=None):
    """Reuse the canonical production worklist; run local conversion only."""
    from .state import key
    review = task / 'next-review03'
    review.mkdir(parents=True, exist_ok=True, mode=0o700)
    interpreter = Path.home() / 'substancenet-parquet/bin/python'
    if not interpreter.is_file():
        raise RuntimeError('Use the existing installed SubstanceNet Parquet interpreter; it is missing at ' + str(interpreter))
    with (nullcontext() if lock_held else owner_lock(state)):
        # Run the current native engine in a fresh worker interpreter.
        overlay = repository
        sys.path.insert(0, str(repository))
        sys.path.insert(0, str(runtime))
        from substancenet_master_parallel import coordinator_lock, private_output_mount
        from substancenet_master_resume_parallel import load_private_runtime_credentials
        # Read owner settings and existing private restoration grants, without
        # changing run identity, owner budgets or starting a paid request.
        load_private_runtime_credentials(repository, state)
        controls = (control_reader or (lambda: existing_controls(repository, runtime, state)))()
        if controls.get('action') != 'run' or (state / 'parquet-master/stop.json').exists():
            raise RuntimeError('Owner pause/stop is in effect. No deterministic work was started.')
        # Use the primary filesystem for new restoration objects when it is a
        # distinct filesystem with useful capacity. Preserve existing outputs.
        alternate = alternate_cache(work, primary)
        production_cache = work / 'inputs/cache/objects'
        production_cache.mkdir(parents=True, exist_ok=True, mode=0o700)
        cache = alternate if shutil.disk_usage(alternate).free > shutil.disk_usage(production_cache).free else production_cache
        with coordinator_lock(work):
            output_mount = private_output_mount(work)
            # When payloads use the primary volume, only metadata/journal space
            # is needed here. Avoid moving another 12 GiB for a small retry.
            if output_mount is not None:
                target_gib = min(target_gib, 2)
            free = shutil.disk_usage(work).free
            # Scoped repairs need only their requested working space. Avoid
            # scanning the cache index at all if the target is already met.
            storage = ({'state':'target_met','moved_bytes':0,'free_bytes':free} if free >= int(target_gib*GIB)
                       else relocate(work, alternate, int(target_gib * GIB)) if cache == alternate
                       else {'state': 'primary_not_roomier', 'moved_bytes': 0,'free_bytes':free})
        storage.update(output_path=str(output_mount or work), cache_path=str(cache), target_free_gib=target_gib)
        print('Storage placement: output '+storage['output_path']+'; cache '+storage['cache_path']+f'; journal-volume free {shutil.disk_usage(work).free / GIB:.2f} GiB', flush=True)
        write(review / 'STORAGE.json', storage)
        ceiling = int(controls.get('max_workers', 8))
        requested = min(workers or int(controls.get('requested_workers', ceiling)), ceiling)
        control_path = review / 'parallel_controls.json'
        old = read(work / 'parallel_controls.json', {})
        # Preserve explicit operator reserve preferences if present. The review
        # route chooses a modest default for the dedicated research machine.
        reserve = int(old.get('disk_reserve_bytes', 512 * 2**20))
        memory = int(old.get('memory_reserve_bytes', 512 * 2**20))
        operation = key(now())
        env = configure_environment(repository, runtime, work, overlay, cache, control_path, operation)
        if deferred_tables_path is not None:
            env['SUBSTANCENET_DEFERRED_TABLES'] = str(deferred_tables_path)
        env['SUBSTANCENET_MASTER_MAX_WORKERS'] = str(ceiling)
        env['SUBSTANCENET_MASTER_REQUESTED_WORKERS'] = str(requested)
        env['SUBSTANCENET_MASTER_SUPERVISOR_PID'] = str(os.getpid())
        env['SUBSTANCENET_MASTER_SUPERVISOR_START'] = process_identity(os.getpid()) or ''
        command = [str(interpreter), str(overlay / 'substancenet_master_dispatch.py'), '--repo', str(repository), '--work', str(work)]
        for row in source_rows:
            command += ['--source-row', str(row)]
        for identity in table_ids:
            command += ['--table-id', identity]
        if retry:
            command += [retry]
        def control(action, requested_workers):
            write(control_path, {'version': 1, 'action': action, 'requested_workers': requested_workers,
                                 'max_workers': ceiling, 'disk_reserve_bytes': reserve, 'memory_reserve_bytes': memory})
        control('run', requested)
        log_path = review / f'conversion-{operation}.log'
        with log_path.open('wb') as log:
            process = subprocess.Popen(command, cwd=repository, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            write(review / 'active-conversion.json', {'operation_id': operation, 'pid': process.pid,
                  'log': str(log_path), 'control_path': str(control_path), 'started_utc': now(), 'run_id': probe['run_id'],
                  'start_identity': process_identity(process.pid), 'monitor_pid': os.getpid(),
                  'monitor_start_identity': process_identity(os.getpid())})
            try:
                while process.poll() is None:
                    try:
                        current = (control_reader or (lambda: existing_controls(repository, runtime, state)))()
                        action = 'stop' if (state / 'parquet-master/stop.json').exists() else current.get('action', 'run')
                        control(action, min(int(current.get('requested_workers', requested)), ceiling))
                    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                        print('Owner control observation failed; retaining last applied controls: ' + str(error), flush=True)
                    try:
                        checkpoint = local_status(work, task, probe, state='running', operation=operation, emit=status_hook is None)
                        if status_hook:
                            status_hook(checkpoint)
                    except Exception as error:
                        # Auxiliary reporting must never stop an active coordinator.
                        print('Conversion reporting pending: '+str(error), flush=True)
                    try:
                        process.wait(timeout=2 if status_hook else 10)  # Observation interval only.
                    except subprocess.TimeoutExpired:
                        pass
            except KeyboardInterrupt:
                control('stop', requested)
                process.wait()
            finally:
                if process.poll() is None:
                    control('stop', requested)
                    process.wait()
        refreshed = inspect_existing(state)
        print('Refreshing retained metadata coverage (no source payload scan)', flush=True)
        # One metadata-only refresh after the completed dispatch; not a new
        # census or a full rehash. A reporting fault must not discard work.
        try:
            command = [str(interpreter), '-c', 'import json,sys; from substancenet_master_coverage import collect_file_coverage; print(json.dumps(collect_file_coverage(sys.argv[1],force=True)))', str(work)]
            measured = json.loads(subprocess.check_output(command, env=env, text=True))
            refreshed['last_file_coverage'] = coverage_receipt(measured)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print('Coverage refresh unavailable; retained work is not affected: ' + str(error), flush=True)
        try:
            result = local_status(work, task, refreshed, state='conversion_returned', operation=operation,
                                  issue=f'Coordinator exit {process.returncode}; inspect the retained original-task outcomes, not the exit code alone.', emit=status_hook is None)
        except Exception as error:
            result = {'state':'conversion_returned','operation_id':operation,'worker_checkpoint':read(work/'progress.json',{}),'reporting_issue':str(error),'saved_file_coverage':refreshed.get('last_file_coverage',{})}
        result.update(storage=storage, log=str(log_path), returncode=process.returncode, paid_model_requests=0)
        try:
            write(review / 'CONVERSION_RESULT.json', result)
            if status_hook:
                status_hook(result)
        except Exception as error:
            print('Final conversion report pending: '+str(error), flush=True)
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path.home() / 'SubstanceNet')
    parser.add_argument('--runtime', type=Path, default=Path.home() / 'substancenet-runtime')
    parser.add_argument('--state-dir', type=Path)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('probe', help='Read current retained work; no mutation or paid call')
    proof = sub.add_parser('review-source', help='Convert the real frozen sample and verify all fields and native provenance in an isolated review output')
    proof.add_argument('--output', type=Path, default=Path.home() / 'substancenet-review03-source')
    convert = sub.add_parser('convert', help='Run the existing deterministic production pool with multi-volume restoration storage; no model calls')
    convert.add_argument('--source-row', type=int, action='append', default=[])
    convert.add_argument('--table-id', action='append', default=[])
    convert.add_argument('--source-path')
    convert.add_argument('--workers', type=int)
    convert.add_argument('--primary', type=Path, default=Path.home() / '.substancenet-runtime')
    convert.add_argument('--target-free-gib', type=float, default=12, help='Adjustable desired production-volume free capacity; moves only verified restorable cache copies')
    selection = convert.add_mutually_exclusive_group()
    selection.add_argument('--retry-failed', action='store_true')
    selection.add_argument('--retry-held', action='store_true')
    sub.add_parser('status', help='Read the latest Review 03 deterministic checkpoint')
    sub.add_parser('stop', help='Stop a Review 03 deterministic coordinator through its existing local control file')
    sub.add_parser('assemble', help='Refresh the existing sibling source-document map from retained canonical receipts; no model calls')
    args = parser.parse_args(argv)
    repository, runtime, state, work, task, probe = load_paths(args.repo, args.runtime, args.state_dir)
    if args.command == 'probe':
        result = probe
    elif args.command == 'status':
        result = read(task / 'next-review03/STATUS.json', {'state': 'no_review_run'})
    elif args.command == 'stop':
        control_path = task / 'next-review03/parallel_controls.json'
        controls = read(control_path, {})
        if controls:
            write(control_path, {**controls, 'action': 'stop'})
        # Also write the established owner stop marker so no running monitor
        # changes the command back to run. Existing substancenet stop works too.
        from .state import write as save_stop
        save_stop(state / 'parquet-master/stop.json', {'requested_utc': now(), 'source': 'review03_stop'})
        result = {'state': 'stop_requested', 'retained_outputs': True}
    elif args.command == 'assemble':
        sys.path.insert(0, str(repository))
        from substancenet_master_parallel import coordinator_lock
        from substancenet_master_sources import build_source_document_map
        with owner_lock(state), coordinator_lock(work):
            result = build_source_document_map(work)
    elif args.command == 'review-source':
        result = real_source_review(repository, runtime, state, work, task, probe, args.output)
    else:
        if args.source_path:
            _, tables = locate_tables(work / 'inputs/catalog.sqlite3', args.source_path, source_row=args.source_row[0] if len(args.source_row) == 1 else None)
            args.table_id.extend(table['table_id'] for table in tables)
            if not args.table_id:
                raise ValueError('The source has no native table mappings; do not accidentally dispatch the entire collection')
        result = run_conversion(repository, runtime, state, work, task, probe, args.source_row, args.table_id,
                                target_gib=args.target_free_gib, primary=args.primary, workers=args.workers,
                                retry='--retry-failed' if args.retry_failed else '--retry-held' if args.retry_held else None)
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
