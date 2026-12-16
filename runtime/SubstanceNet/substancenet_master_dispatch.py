"""Dispatch retained census tables across source families in one bounded pool."""

import argparse
from collections import deque
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

from substancenet_master_batch import (CENSUS_CONVERSION_CAPABILITY, batch_family,
    close_batch_worker, execute_table_chunk, initialize_batch_worker, plan_table_chunks)
from substancenet_master_catalog import VerifiedFileCache
from substancenet_master_data import (MasterCommitCoordinator, REGISTRY_FILENAME,
    _digest, _files_present, _stat_identity, _validate_manifest_metadata, _write_json)
from substancenet_master_parallel import (BatchJournal, ParallelControls,
    coordinator_lock, private_output_mount, run_process_pool, sample_resources, utc_now)
from substancenet_master_reconcile import matches_schema
import substancenet_master_acs_2024_native as acs_native
import substancenet_master_acs_sequence as acs_sequence
import substancenet_master_fcc_terminal as fcc_terminal
import substancenet_master_asr as asr
import substancenet_master_cms_qies_pages as qies_pages
import substancenet_master_irs_xls as irs_xls


def discover_configurations(catalog, repo, work, *, source_rows=(), table_ids=()):
    """Read census serialization classes; retain the established family roots."""
    source_rows, table_ids = tuple(sorted(set(source_rows))), tuple(sorted(set(table_ids)))
    if any(type(row) is not int or row <= 0 for row in source_rows):
        raise ValueError('source_rows must contain positive census row numbers')
    if any(not isinstance(task, str) or not task for task in table_ids):
        raise ValueError('table_ids must contain exact nonempty census identities')
    conditions, parameters = ["catalog='tables'", "json_extract(payload,'$.schema_complete')=1"], []
    for column, values in (('source_row', source_rows), ('identity', table_ids)):
        if values:
            conditions.append(column + ' IN (' + ','.join('?' for _ in values) + ')')
            parameters.extend(values)
    rows = catalog.execute("""SELECT source_row, json_extract(payload,'$.format') AS format,
        CASE WHEN lower(json_extract(payload,'$.archive_member')) LIKE '%.xlsx' THEN 'xlsx'
             WHEN source_row=57 AND lower(json_extract(payload,'$.archive_member')) LIKE '%.xls' THEN 'xls'
             WHEN lower(json_extract(payload,'$.archive_member')) LIKE '%.csv' THEN 'csv'
             WHEN lower(json_extract(payload,'$.archive_member')) LIKE '%.tsv' THEN 'tsv'
             WHEN json_extract(payload,'$.name')='features' AND source_row=59 THEN 'features'
             ELSE '' END AS member_kind
        FROM records WHERE """ + ' AND '.join(conditions) +
        ' GROUP BY source_row,format,member_kind ORDER BY source_row,format,member_kind', parameters)
    configurations = {}
    for source_row, fmt, member_kind in rows:
        if fmt not in {'csv', 'tsv', 'csv.gz', 'tsv.gz', 'jsonl.gz', 'txt', 'xlsx', 'json', 'zip', 'parquet'}:
            continue
        if fmt == 'zip' and member_kind not in {'csv', 'tsv', 'xlsx', 'xls', 'features'}:
            continue
        if fmt == 'jsonl.gz' and source_row != 18:
            continue  # Other JSONL layouts need an explicit census reader contract.
        workbook = (fmt == 'xlsx' and source_row != 1) or (fmt == 'zip' and member_kind in {'xlsx', 'xls'})
        json_only = fmt == 'json' or member_kind == 'features'
        gzip_only = fmt in {'csv.gz', 'tsv.gz'} and source_row not in {1, 55}
        zip_csv = fmt == 'zip' and member_kind in {'csv', 'tsv'}
        family = batch_family(source_row, workbook, json_only, gzip_only, zip_csv)
        if fmt == 'zip' and member_kind == 'xls':
            family = irs_xls.FAMILY
        if fmt == 'parquet':
            family = f'row-{source_row:02d}-parquet'
        if source_row == 1 and fmt == 'zip' and workbook:
            family = 'geography-zip-xlsx'
        configuration = configurations.get(family)
        if configuration is None:
            output = ((work / 'private-staging') if source_row == 29 and gzip_only else work) / (family + '-batch')
            configuration = dict(repo=str(repo), work=str(work), output=str(output),
                family=family, source_row=source_row, crosswalk_only=False,
                workbook_only=workbook, json_only=json_only, gzip_only=gzip_only,
                zip_csv_only=zip_csv, census_dispatch=True, native_formats=[],
                table_ids=table_ids, arcos_private_pilot=False, fbi_private_pilot=False,
                private_unresolved_table=None)
            configurations[family] = configuration
        if fmt not in configuration['native_formats']:
            configuration['native_formats'].append(fmt)
    if not source_rows or qies_pages.SOURCE_ROW in source_rows:
        candidates = catalog.execute("SELECT payload FROM records WHERE " + ' AND '.join(conditions)
            + " AND source_row=29 AND asset_id=?", [*parameters, qies_pages.ASSET_ID])
        if any(qies_pages.selects(json.loads(payload)) for payload, in candidates):
            family = qies_pages.FAMILY
            configurations[family] = dict(repo=str(repo), work=str(work),
                output=str(work / 'private-staging' / (family + '-batch')), family=family, source_row=29,
                crosswalk_only=False, workbook_only=False, json_only=False, gzip_only=False,
                zip_csv_only=False, census_dispatch=True, native_formats=['zip'], table_ids=table_ids)
    if not source_rows or 46 in source_rows:
        candidates = catalog.execute("SELECT payload FROM records WHERE " + ' AND '.join(conditions)
            + " AND source_row=46 AND json_extract(payload,'$.format')='zip'"
            + " AND json_extract(payload,'$.archive_member') IS NOT NULL", parameters)
        if any(asr.table_layout(json.loads(payload)) for payload, in candidates):
            family = asr.FAMILY
            configurations[family] = dict(repo=str(repo), work=str(work),
                output=str(work / (family + '-batch')), family=family, source_row=46,
                crosswalk_only=False, workbook_only=False, json_only=False, gzip_only=False,
                zip_csv_only=False, census_dispatch=True, native_formats=['zip'],
                table_ids=table_ids)
    if not source_rows or 47 in source_rows:
        candidates = catalog.execute("SELECT payload FROM records WHERE " + ' AND '.join(conditions)
            + " AND source_row=47 AND json_extract(payload,'$.asset_id')=?", [*parameters, acs_native.ASSET_ID])
        if any(acs_native.selects(json.loads(payload)) for payload, in candidates):
            family = acs_native.FAMILY
            configurations[family] = dict(repo=str(repo), work=str(work),
                output=str(work / (family + '-batch')), family=family, source_row=47,
                crosswalk_only=False, workbook_only=False, json_only=False, gzip_only=False,
                zip_csv_only=False, census_dispatch=True, native_formats=['zip'], table_ids=table_ids)
    if not source_rows or 47 in source_rows:
        placeholders = ','.join('?' for _ in acs_sequence.ARCHIVES)
        candidates = catalog.execute("SELECT payload FROM records WHERE " + ' AND '.join(conditions)
            + f" AND source_row=47 AND asset_id IN ({placeholders})", [*parameters, *acs_sequence.ARCHIVES])
        if any(acs_sequence.selects(json.loads(payload)) for payload, in candidates):
            family = acs_sequence.FAMILY
            configurations[family] = dict(repo=str(repo), work=str(work),
                output=str(work / (family + '-batch')), family=family, source_row=47,
                crosswalk_only=False, workbook_only=False, json_only=False, gzip_only=False,
                zip_csv_only=False, census_dispatch=True, native_formats=['tar', 'zip'], table_ids=table_ids)
    if not source_rows or 50 in source_rows:
        bound = frozenset(fcc_terminal.load_bindings(work))
        if table_ids:
            bound = bound.intersection(table_ids)
        if bound:
            generic = configurations.get('row-50-json')
            if generic is not None:
                generic['fcc_terminal_ids'] = bound
            family = fcc_terminal.FAMILY
            output = work / 'private-staging' / (family + '-batch')
            configurations[family] = dict(repo=str(repo), work=str(work), output=str(output),
                family=family, source_row=50, crosswalk_only=False, workbook_only=False,
                json_only=True, gzip_only=False, zip_csv_only=False, census_dispatch=True,
                native_formats=['json'], table_ids=(), fcc_terminal_ids=bound)
    return [configurations[key] for key in sorted(configurations,
        key=lambda key: (configurations[key]['source_row'], key))]


def round_robin_chunks(planners, *, limit=None):
    """Keep independent families ready without materializing the whole census."""
    pending = deque((configuration, iter(planner)) for configuration, planner in planners)
    selected = 0
    while pending and (limit is None or selected < limit):
        configuration, planner = pending.popleft()
        try:
            chunk = next(planner)
        except StopIteration:
            continue
        pending.append((configuration, planner))
        if limit is not None and selected + len(chunk['jobs']) > limit:
            count = limit - selected
            chunk = dict(chunk, jobs=chunk['jobs'][:count],
                disk_bytes=(chunk['disk_bytes'] * count + len(chunk['jobs']) - 1) // len(chunk['jobs']))
        selected += len(chunk['jobs'])
        yield dict(chunk, configuration=configuration, family=configuration['family'],
                   source_row=configuration['source_row'])


def _workspace_root(work, value):
    root = (work / value).resolve()
    if not root.is_relative_to(work):
        raise ValueError('Retained output root escapes its workspace')
    return root


def _receipt_root(work, family, receipt):
    if receipt.get('output_root'):
        return _workspace_root(work, receipt['output_root'])
    private = work / 'private-staging' / (family + '-batch')
    return private if private.is_dir() else work / (family + '-batch')


def _output_roots(work, output_volume):
    patterns = ['*-batch', 'private-staging/*-batch']
    if output_volume is not None:
        patterns.append(output_volume.relative_to(work).as_posix() + '/*-batch')
    return sorted({_workspace_root(work, path) for pattern in patterns
                   for path in work.glob(pattern) if path.is_dir()})


def _recovery_state(work, roots):
    """Detect changes under the workspace lock. This cannot validate output.

    The worker atomically replaces every pointer in _ready. A new pointer
    changes its directory even before journal commit. A nonempty SQLite
    sidecar means that checking only the database file would be unsafe.
    """
    paths = list(work.glob('*-jobs.jsonl'))
    databases = [work / 'parallel_batches.sqlite3']
    for root in roots:
        paths.extend((root / '_ready', root / 'MANIFEST.json'))
        databases.append(root / REGISTRY_FILENAME)
    try:
        for db in databases:
            for suffix in ('-wal', '-journal'):
                sidecar = db.with_name(db.name + suffix)
                if sidecar.exists() and sidecar.stat().st_size:
                    return None
        return {str(path): _stat_identity(path) if path.exists() else None for path in paths + databases}
    except OSError:
        return None


def _ready_names(directory):
    # Only for directories receiving chunks. No stat or open per pointer.
    try:
        return set(os.listdir(directory))
    except FileNotFoundError:
        return set()


def _clean_stamp(work, roots, coordinators, before, expected):
    if not before:
        return None
    after = _recovery_state(work, set(roots) | {c.root for c in coordinators.values()})
    if not after:
        return None
    for root in roots:
        if str(root) not in coordinators:
            # A standalone writer can change an unrelated registry.
            if any(before.get(str(path)) != after.get(str(path))
                   for path in (root / REGISTRY_FILENAME, root / 'MANIFEST.json', root / '_ready')):
                return None
    for coordinator in coordinators.values():
        directory = coordinator.root / '_ready'
        if before.get(str(directory)) != after.get(str(directory)):
            # Even a standalone writer waiting for our coordinator lock
            # may have already published an unjournalled pointer.
            if directory not in expected or _ready_names(directory) != expected[directory]:
                return None
    return _digest(after)


def _source_mapping(manifest):
    descriptor = manifest['descriptor']
    return dict(source_row=descriptor['source_row'], source_occurrence_id=descriptor['source_occurrence_id'],
        source_path=descriptor['artifact'].get('source_path'),
        artifact_sha256=descriptor['artifact']['sha256'],
        record_namespace=manifest['record_identity']['namespace'],
        native_locator_convention=manifest['record_identity']['locator_convention'])


def run(repo, work, *, source_rows=(), table_ids=(), workers=None, max_workers=None,
        chunk_tables=1, limit=None, retry_failed=False, retry_held=False, pending_only=False,
        resource_sampler=None, progress_observer=None, heartbeat_seconds=1.0, stop_grace_seconds=10.0):
    """Drain eligible census work with shared admission and coordinator writes.

    Eligibility preserves completed table identities, automatically retries only
    the known metadata/role gates repaired by this capability, and leaves
    unchanged parsing failures for a concrete repair. This is a conversion run,
    not an assertion that unsupported schemas or upstream lineage are complete.
    """
    if type(chunk_tables) is not int or not 1 <= chunk_tables <= 64:
        raise ValueError('chunk_tables must be between 1 and 64')
    if limit is not None and (type(limit) is not int or limit < 0):
        raise ValueError('limit must be a nonnegative integer')
    if sum(bool(value) for value in (retry_failed, retry_held, pending_only)) > 1:
        raise ValueError('Choose only one explicit retry selection')
    repo, work = Path(repo).resolve(), Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    sample = resource_sampler or sample_resources
    controls = ParallelControls(work, workers, max_workers)
    operation_id = os.environ.get('SUBSTANCENET_MASTER_OPERATION_ID')
    journal = None
    configurations, current_workers, recovery_issues = [], [], []
    current_resources = {}
    last_progress = 0.0
    invocation = dict(validated_tables=0, resumed_tables=0, adopted_tables=0,
        failed_tables=0, held_tables=0, interrupted_tables=0, recovered_tables=0)

    def progress_report(resources, active_workers, activity=None):
        nonlocal current_resources, current_workers
        current_resources, current_workers = dict(resources), list(active_workers)
        return dict(stage=3, activity=activity or 'Converting eligible retained census tables across source families',
            updated_utc=utc_now(), operation_id=operation_id, coordinator_pid=os.getpid(),
            family='census-dispatch', source_rows=sorted({item['source_row'] for item in configurations}),
            families=[item['family'] for item in configurations],
            counts=dict(journal.totals() if journal is not None else {},
                usable_structured_tables=None, reader_work_remaining=None, concrete_conversion_exceptions=0),
            invocation=dict(invocation), workers=current_workers, resources=current_resources,
            issues=(journal.issues() if journal is not None else []) + recovery_issues[:10],
            conversion_capability=CENSUS_CONVERSION_CAPABILITY,
            publication_preparation='Retained physical conversion; provenance and release dispositions remain separate')

    def publish_progress(report):
        nonlocal last_progress
        _write_json(work / 'progress.json', report)
        last_progress = time.monotonic()
        if progress_observer is not None:
            progress_observer(report)

    def write_progress(resources, active_workers, activity=None):
        publish_progress(progress_report(resources, active_workers, activity))

    def startup_progress(activity, force=False):
        if not force and time.monotonic() - last_progress < heartbeat_seconds:
            return
        limits = controls.read()
        write_progress(dict(sample(work, []), **limits, parallel_capable=True,
            active_workers=0, admitted_workers=0, runnable_tasks=0, idle_eligible_workers=0,
            process_pool_workers=0, throttling_reason=activity), [], activity)

    with coordinator_lock(work), ExitStack() as stack:
        output_volume = private_output_mount(work)
        if output_volume is not None:
            # Pin the mount for the duration of coordinated worker writes.
            volume_fd = os.open(output_volume, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            stack.callback(os.close, volume_fd)
            if os.fstat(volume_fd).st_dev == work.stat().st_dev:
                raise ValueError(f'Output volume disappeared before dispatch: {output_volume}')
        roots = _output_roots(work, output_volume)
        prior = None
        if table_ids:
            try:
                prior = json.loads((work / 'progress.json').read_bytes()).get('recovery_stamp')
            except (OSError, ValueError, AttributeError):
                pass
        before = _recovery_state(work, roots)
        unchanged = bool(prior and before and prior == _digest(before))
        # Invalidate any clean checkpoint before writing journal or output state.
        # Crash, changed inputs to recovery, absent checkpoint or broad invocation
        # all retain full recovery, including unjournalled and pilot outputs.
        startup_progress('Importing retained conversion receipts', force=True)
        journal = BatchJournal(work)
        journal_stack = stack.enter_context(ExitStack())
        journal_stack.callback(journal.close)
        journal.import_existing(lambda name, count: startup_progress('Importing retained receipts: ' + name))
        inputs = work / 'inputs'
        cache = VerifiedFileCache(inputs / 'cache')
        stack.callback(cache.close)
        catalog = sqlite3.connect(f'file:{inputs / "catalog.sqlite3"}?mode=ro', uri=True)
        stack.callback(catalog.close)
        configurations = discover_configurations(catalog, repo, work,
            source_rows=source_rows, table_ids=table_ids)
        if output_volume is not None:
            for item in configurations:
                output = output_volume / (item['family'] + '-batch')
                if output.resolve() != output or output.is_symlink() or (
                        output.exists() and output.stat().st_dev != os.fstat(volume_fd).st_dev):
                    raise ValueError(f'Batch output does not belong to the mounted volume: {output}')
                item['output'] = str(output)
        configurations_by_family = {item['family']: item for item in configurations}
        coordinators = {}

        def coordinator_for(output):
            output = _workspace_root(work, output)
            key = str(output)
            if key not in coordinators:
                coordinators[key] = stack.enter_context(MasterCommitCoordinator(output))
            return coordinators[key]

        pending_promotion = False

        def recovery_progress(event):
            nonlocal pending_promotion
            if event.get('state') == 'pending_promotion':
                pending_promotion = True
            startup_progress('Recovering completed receipts: ' + family)

        resolved_roots = {}

        def retained_root(family, receipt):
            key = (family, receipt.get('output_root'))
            if key not in resolved_roots:
                resolved_roots[key] = _receipt_root(work, family, receipt).resolve()
            return resolved_roots[key]

        validated_by_root = {}
        validated = () if unchanged else journal.connection.execute("SELECT family,payload FROM jobs WHERE state='validated'")
        for row in validated:
            receipt = json.loads(row['payload'])
            if receipt.get('manifest'):
                output = retained_root(row['family'], receipt)
                validated_by_root.setdefault(str(output), set()).add(receipt['manifest'])
            startup_progress('Indexing retained validated output references')
        for output in (() if unchanged else roots):
            family = output.name.removesuffix('-batch')
            startup_progress('Recovering completed receipts: ' + family)
            coordinator = coordinator_for(output)
            recovered = coordinator.recover_ready(progress=recovery_progress,
                validated_manifests=validated_by_root.get(str(output)))
            for record in recovered:
                task = record['table_id']
                old = journal.get(family, task) or {}
                if old.get('state') == 'validated':
                    continue
                journal.record(family, task, 'validated', manifest=record['manifest_path'],
                    output_root=str(output.relative_to(work)), ready_receipt=record['ready_receipt'],
                    rows=record['row_count'], bytes_written=record['bytes_written'],
                    disposition=record['disposition'], request_fingerprint=record['request_fingerprint'],
                    source_row=record['source_row'], build_fingerprint=record['build_fingerprint'],
                    packaging='private_review_pending' if output.is_relative_to(work / 'private-staging') else 'pending',
                    resumed=True, message=None, hold_kind=None)
                invocation['recovered_tables'] += 1
            recovery_issues.extend(dict(issue, family=family, disposition='recovery_review_pending')
                                   for issue in coordinator.recovery_errors)

        if unchanged:
            # Full recovery already locks existing destinations. Retain that
            # exclusion before workers can write to a selected root.
            for item in configurations:
                if Path(item['output']).is_dir():
                    coordinator_for(item['output'])

        def reuse_existing(family, table):
            candidates = journal.connection.execute(
                "SELECT family,payload FROM jobs WHERE task_id=? AND state='validated' AND family<>? ORDER BY updated_utc DESC,family",
                (table['table_id'], family)).fetchall()
            if not candidates:
                return False
            asset_records = catalog.execute("SELECT payload FROM records WHERE catalog='assets' AND identity=? LIMIT 2",
                                            (table['asset_id'],)).fetchall()
            if len(asset_records) != 1:
                return False
            asset = json.loads(asset_records[0][0])
            errors = []
            for candidate in candidates:
                receipt = json.loads(candidate['payload'])
                try:
                    output = _receipt_root(work, candidate['family'], receipt)
                    manifest_path = (output / receipt['manifest']).resolve()
                    if not manifest_path.is_relative_to(output):
                        raise ValueError('Retained TABLE manifest escapes its output root')
                    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
                    _validate_manifest_metadata(manifest)
                    descriptor = manifest['descriptor']
                    if (descriptor['table_id'] != table['table_id'] or
                            descriptor['source_occurrence_id'] != table['asset_id'] or
                            descriptor['source_row'] != configurations_by_family[family]['source_row'] or
                            not matches_schema(descriptor, table['table_id'], descriptor['source_row'], table['schema_id']) or
                            (asset.get('sha256') and descriptor['artifact']['sha256'] != asset['sha256'])):
                        raise ValueError('Completed receipt is not this literal census table occurrence')
                    if not _files_present(output, manifest):
                        raise ValueError('Completed receipt has missing or truncated retained data')
                    private = (output.is_relative_to(work / 'private-staging') or
                               descriptor.get('metadata', {}).get('private_input_review_pending'))
                    journal.record(family, table['table_id'], 'validated',
                        manifest=receipt['manifest'], output_root=str(output.relative_to(work)),
                        ready_receipt=receipt.get('ready_receipt'), rows=manifest['row_count'],
                        bytes_written=sum(item['size'] for item in manifest['data_files']),
                        disposition=manifest['disposition'], request_fingerprint=manifest['request_fingerprint'],
                        build_fingerprint=manifest['build_fingerprint'], **_source_mapping(manifest),
                        adopted_from_family=candidate['family'], adopted_from_output_root=str(output.relative_to(work)),
                        adoption_reason='Exact retained completed table identity; no payload rewrite',
                        packaging='private_review_pending' if private else receipt.get('packaging', 'pending'),
                        resumed=True, message=None, hold_kind=None)
                    invocation['adopted_tables'] += 1
                    return True
                except (ValueError, KeyError, TypeError, OSError) as error:
                    errors.append(str(error))
            journal.record(family, table['table_id'], 'held', hold_kind='output_reconciliation',
                source_row=configurations_by_family[family]['source_row'],
                message='Retained completed output requires reconciliation: ' + '; '.join(dict.fromkeys(errors)))
            invocation['held_tables'] += 1
            return True

        def planning_progress(scanned):
            resources = dict(current_resources)
            resources['throttling_reason'] = 'Planning eligible census tables; retained completed outputs are reused'
            write_progress(resources, current_workers)

        task_families = {}
        expected = {}
        planners = [(configuration, plan_table_chunks(catalog, cache, journal, configuration['family'], configuration,
            chunk_tables=chunk_tables, retry_failed=retry_failed, retry_held=retry_held,
            pending_only=pending_only, planning_progress=planning_progress, reuse_existing=reuse_existing))
            for configuration in configurations]

        def planned_chunks():
            nonlocal before
            for chunk in round_robin_chunks(planners, limit=limit):
                directory = Path(chunk['configuration']['output']) / '_ready'
                if table_ids and before and directory not in expected:
                    expected[directory] = _ready_names(directory)
                    identity = _stat_identity(directory) if directory.exists() else None
                    if identity != before.get(str(directory)):
                        before = None  # Changed during discovery or recovery.
                for job in chunk['jobs']:
                    task = job['task_id']
                    if task in task_families:
                        raise ValueError('Census table selected more than once in this dispatch: ' + task)
                    task_families[task] = chunk['family']
                yield chunk

        def event_received(event):
            kind = event['event']
            if kind == 'chunk_admitted':
                for task in event['tasks']:
                    journal.record(task_families[task], task, 'planned', pid=event['pid'], chunk_id=event['chunk_id'])
            elif kind == 'task_started':
                task = event['task_id']
                journal.record(task_families[task], task, 'running', pid=event['pid'], chunk_id=event['chunk_id'])
            elif kind == 'task_result':
                state, task = event['state'], event['task_id']
                family = task_families[task]
                configuration = configurations_by_family[family]
                details = {key: value for key, value in event.items()
                           if key not in {'event', 'state', 'task_id', 'monotonic'}}
                old = journal.get(family, task) or {}
                if old.get('state') == 'validated' and state != 'output_written':
                    return
                journal.record(family, task, state, **details)
                if state == 'output_written':
                    output = Path(configuration['output'])
                    committed = coordinator_for(output).commit(event['ready_receipt'])
                    if output / '_ready' in expected:
                        expected[output / '_ready'].add(Path(committed['ready_receipt']).name)
                    journal.record(family, task, 'validated', **details,
                        output_root=str(output.relative_to(work)), source_row=configuration['source_row'],
                        build_fingerprint=committed['build_fingerprint'],
                        packaging='private_review_pending' if output.is_relative_to(work / 'private-staging') else 'pending',
                        message=None, hold_kind=None)
                    invocation['validated_tables'] += 1
                    invocation['resumed_tables'] += int(event.get('resumed', False))
                elif state in {'failed', 'held', 'interrupted'}:
                    invocation[state + '_tables'] += 1

        def checkpoint():
            for coordinator in coordinators.values():
                coordinator.checkpoint()

        startup_progress('Dispatching independent census source families', force=True)
        stats = run_process_pool(planned_chunks(), work=work, initializer=initialize_batch_worker,
            worker=execute_table_chunk, finalizer=close_batch_worker,
            configuration=dict(repo=str(repo), work=str(work)), on_event=event_received,
            on_progress=write_progress, workers=workers, max_workers=max_workers,
            resource_sampler=resource_sampler, idle_callback=checkpoint, output_disk_path=output_volume,
            heartbeat_seconds=heartbeat_seconds, stop_grace_seconds=stop_grace_seconds)
        for coordinator in coordinators.values():
            coordinator.checkpoint(force=True)
        # TABLE.json already contains the immutable namespace, native row
        # convention, every field locator and exact artifact reference. This
        # sibling index links those existing maps; it does not invent new rows.
        mappings = {}
        resolved_roots.clear()
        for row in journal.connection.execute("SELECT family,task_id,payload FROM jobs WHERE state='validated' ORDER BY updated_utc,family"):
            if row['family'].endswith(('-private-pilot', '-private-unresolved')):
                continue
            receipt = json.loads(row['payload'])
            if not receipt.get('manifest'):
                continue
            output = retained_root(row['family'], receipt)
            mappings[row['task_id']] = dict(table_id=row['task_id'], family=row['family'],
                output_root=str(output.relative_to(work)), manifest=receipt['manifest'],
                source_row=receipt.get('source_row'), source_occurrence_id=receipt.get('source_occurrence_id'),
                retained_source_reference=receipt.get('source_path'), record_namespace=receipt.get('record_namespace'),
                native_locator_convention=receipt.get('native_locator_convention'),
                row_mapping='TABLE.json: record_identity and descriptor.artifact',
                field_mapping='TABLE.json: descriptor.fields', adopted_from_family=receipt.get('adopted_from_family'))
        _write_json(work / 'conversion-source-map.json', dict(
            schema_version='substancenet-conversion-source-map-v1', updated_utc=utc_now(),
            scope='Existing canonical table receipts; upstream lineage and release eligibility are recorded in sibling TABLE manifests',
            tables=[mappings[task] for task in sorted(mappings)]))
        report = progress_report(dict(current_resources, active_workers=0, process_pool_workers=0,
            runnable_tasks=0, idle_eligible_workers=0,
            throttling_reason='Interrupted; retained completed outputs are reusable' if stats['stopped'] else stats.get('deferred_reason'),
            **stats), [], 'Census conversion dispatch interrupted' if stats['stopped'] else 'Resource-deferred work remains' if stats.get('resource_deferred') else 'Eligible census conversion queue drained')
        result = dict(journal.totals(), invocation=invocation, parallel=stats,
            status='interrupted' if stats['stopped'] else 'resource_deferred' if stats.get('resource_deferred') else 'completed_with_failures' if invocation['failed_tables'] else 'drained',
            exit_code=2 if stats['stopped'] or invocation['interrupted_tables'] else 1 if invocation['failed_tables'] else 0)
        # Close the journal for its WAL checkpoint while keeping all output
        # locks and the mounted volume pinned through publication.
        journal_stack.close()
        if not (result['exit_code'] or invocation['held_tables'] or recovery_issues
                or pending_promotion or stats.get('interrupted_groups')):
            stamp = _clean_stamp(work, roots, coordinators, before, expected)
            if stamp:
                report['recovery_stamp'] = stamp
        publish_progress(report)
        print(json.dumps(result))
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--work', '--workspace', dest='work', type=Path, required=True)
    parser.add_argument('--source-row', action='append', type=int, default=[])
    parser.add_argument('--table-id', action='append', default=[])
    parser.add_argument('--workers', type=int)
    parser.add_argument('--chunk-tables', type=int, default=1)
    parser.add_argument('--limit', type=int, help='Explicit diagnostic task limit; normal dispatch has no table limit')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--pending-only', action='store_true')
    selection.add_argument('--retry-failed', action='store_true')
    selection.add_argument('--retry-held', action='store_true')
    args = parser.parse_args()
    result = run(args.repo, args.work, source_rows=args.source_row, table_ids=args.table_id,
        workers=args.workers, chunk_tables=args.chunk_tables, limit=args.limit,
        pending_only=args.pending_only, retry_failed=args.retry_failed, retry_held=args.retry_held)
    return result['exit_code']


if __name__ == '__main__':
    sys.exit(main())
