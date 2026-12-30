"""Dispatch retained census tables across source families in one bounded pool."""

import argparse
from collections import defaultdict
from substancenet_master_drain import pending_catalog, bind_families, drain_families
from substancenet_master_ready_index import ReadyIndex
from substancenet_master_receipt_map import open_map
from substancenet_master_checked import CheckedCoordinator, OutputMismatch
from substancenet_master_batch import selected_table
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
from substancenet_master_data import (MasterCommitCoordinator, _files_present,
    _validate_manifest_metadata, _write_json)
from substancenet_master_parallel import (BatchJournal, ParallelControls,
    coordinator_lock, private_output_mount, run_process_pool, sample_resources, utc_now)
from substancenet_master_reconcile import matches_schema
import substancenet_master_acs_2024_native as acs_native
import substancenet_master_acs_sequence as acs_sequence
import substancenet_master_fcc_terminal as fcc_terminal
import substancenet_master_asr as asr
import substancenet_master_cms_qies_pages as qies_pages
import substancenet_master_irs_xls as irs_xls
import substancenet_master_formats as extra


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
    for (source_row, route), formats in extra.extra_configurations(catalog, conditions, parameters).items():
        family = f'row-{source_row:02d}-native-' + route.removeprefix('native_').replace('_', '-')
        configurations[family] = dict(repo=str(repo), work=str(work),
            output=str(work / (family + '-batch')), family=family, source_row=source_row,
            crosswalk_only=False, workbook_only=False, json_only=False, gzip_only=False,
            zip_csv_only=False, census_dispatch=True, native_formats=sorted(formats),
            extra_reader=route, table_ids=table_ids)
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
    if not source_rows or set(source_rows).intersection((5, 11, 36, 49, 61)):
        import substancenet_master_profiles as profiles
        candidates = [key for key, binding in profiles.BINDINGS.items()
                      if (not source_rows or binding.row in source_rows) and (not table_ids or key in table_ids)]
        if candidates:
            slots = ','.join('?' for _ in candidates)
            selected = defaultdict(list)
            for row, key, raw in catalog.execute(
                    f"SELECT source_row,identity,payload FROM records WHERE catalog='tables' AND identity IN ({slots})",
                    candidates):
                table = json.loads(raw)
                if row == table.get('row') and key == table.get('table_id') and profiles.selects(table):
                    selected[row].append(key)
            for row, identities in selected.items():
                if len(identities) != len(set(identities)):
                    raise ValueError('Ambiguous frozen profile identity')
                family = profiles.family(row)
                configurations[family] = dict(repo=str(repo), work=str(work),
                    output=str(work / (family + '-batch')), family=family, source_row=row,
                    crosswalk_only=False, workbook_only=False, json_only=False, gzip_only=False,
                    zip_csv_only=False, census_dispatch=True, retained_profile=True,
                    native_formats=['json'], table_ids=tuple(sorted(identities)))
    if not source_rows or 27 in source_rows:
        import substancenet_master_hrsa as hrsa
        candidates = sorted(set(hrsa.BINDINGS).intersection(table_ids) if table_ids else hrsa.BINDINGS)
        if candidates:
            slots = ','.join('?' for _ in candidates)
            bound = tuple(sorted(identity for identity, raw in catalog.execute(
                f"SELECT identity,payload FROM records WHERE catalog='tables' AND source_row=27 AND identity IN ({slots})",
                candidates) if hrsa.selects(json.loads(raw))))
            if bound:
                configurations[hrsa.FAMILY] = dict(repo=str(repo), work=str(work),
                    output=str(work / (hrsa.FAMILY + '-batch')), family=hrsa.FAMILY, source_row=27,
                    crosswalk_only=False, workbook_only=False, json_only=False, gzip_only=False,
                    zip_csv_only=False, census_dispatch=True, native_formats=['pdf'], table_ids=bound)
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


def _source_mapping(manifest):
    descriptor = manifest['descriptor']
    return dict(source_row=descriptor['source_row'], source_occurrence_id=descriptor['source_occurrence_id'],
        source_path=descriptor['artifact'].get('source_path'),
        artifact_sha256=descriptor['artifact']['sha256'],
        record_namespace=manifest['record_identity']['namespace'],
        native_locator_convention=manifest['record_identity']['locator_convention'])


def run(repo, work, *, source_rows=(), table_ids=(), workers=None, max_workers=None, drain=False,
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
    if drain and (table_ids or retry_failed or retry_held or limit is not None or chunk_tables != 1):
        raise ValueError('Use normal dispatch for exact task lists, retries, limits or multi-table chunks')
    journal = None
    started_at = time.monotonic()
    checks = defaultdict(dict)
    rejected = set()
    timing = dict(worker_seconds=0.0, input_seconds=0.0, commit_seconds=0.0)
    task_starts = {}
    quality = dict(outputs=0, pilots=0, spot_checks=0, mismatches=0)

    configurations, current_workers, recovery_issues = [], [], []
    current_resources = {}
    last_progress = 0.0
    invocation = dict(timing=timing, quality=quality, validated_tables=0, resumed_tables=0, adopted_tables=0,
        failed_tables=0, held_tables=0, interrupted_tables=0, recovered_tables=0)

    def write_progress(resources, active_workers, activity=None):
        nonlocal current_resources, current_workers, last_progress
        current_resources, current_workers = dict(resources), list(active_workers)
        timing['elapsed_seconds'] = round(time.monotonic()-started_at,3)
        schedule = invocation.get('drain') or {}
        if not activity and schedule.get('current'):
            complete = invocation['validated_tables']-schedule['starting_validated']
            activity = (f"{schedule['phase']} for {schedule['current']} | "
                        f"{complete}/{schedule['family_size']} validated | "
                        f"{quality['pilots']} pilots, {quality['spot_checks']} spot checks, "
                        f"{quality['mismatches']} mismatches this run")
        report = dict(stage=3, activity=activity or 'Converting eligible retained census tables across source families',
            updated_utc=utc_now(), operation_id=operation_id, coordinator_pid=os.getpid(),
            family='census-dispatch', source_rows=sorted({item['source_row'] for item in configurations}),
            families=[item['family'] for item in configurations],
            counts=dict(journal.totals() if journal is not None else {},
                usable_structured_tables=None, reader_work_remaining=None, concrete_conversion_exceptions=0),
            invocation=dict(invocation), workers=current_workers, resources=current_resources,
            issues=(journal.issues() if journal is not None else []) + recovery_issues[:10],
            conversion_capability=CENSUS_CONVERSION_CAPABILITY,
            publication_preparation='Retained physical conversion; provenance and release dispositions remain separate')
        _write_json(work / 'progress.json', report)
        last_progress = time.monotonic()
        if progress_observer is not None:
            progress_observer(report)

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
        startup_progress('Importing retained conversion receipts', force=True)
        journal = BatchJournal(work)
        stack.callback(journal.close)
        receipt_map = open_map(journal.connection, work, _receipt_root)
        journal.import_existing(lambda name, count: startup_progress('Importing retained receipts: ' + name))
        inputs = work / 'inputs'
        cache = VerifiedFileCache(inputs / 'cache')
        stack.callback(cache.close)
        catalog = sqlite3.connect(f'file:{inputs / "catalog.sqlite3"}?mode=ro', uri=True)
        stack.callback(catalog.close)
        planning_db = pending_catalog(stack,work,catalog,journal,source_rows,invocation,controls) if drain else catalog
        configurations = discover_configurations(planning_db, repo, work,
            source_rows=source_rows, table_ids=table_ids)
        if drain:
            configurations = bind_families(planning_db,configurations,selected_table,invocation)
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
                coordinators[key] = stack.enter_context(CheckedCoordinator(output, journal, quality))
            return coordinators[key]

        # Recover every existing output root once, including private pilots.
        # A receipt from a later family adoption is not replaced by an older
        # root's recovery pass. Each completed payload stays at its existing path.
        patterns = ['*-batch', 'private-staging/*-batch']
        if output_volume is not None:
            patterns.append(output_volume.relative_to(work).as_posix() + '/*-batch')
        roots = sorted({_workspace_root(work, path) for pattern in patterns
                        for path in work.glob(pattern) if path.is_dir()})
        startup_progress('Recovering interrupted outputs using the journal index')
        validated_by_root = ReadyIndex(journal.connection,work,_receipt_root)
        for output in roots:
            family = output.name.removesuffix('-batch')
            startup_progress('Recovering completed receipts: ' + family)
            coordinator = coordinator_for(output)
            recovered = coordinator.recover_ready(progress=lambda event:
                startup_progress('Recovering completed receipts: ' + family),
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
                    **_source_mapping(dict(descriptor=record['recovered_descriptor'],
                                           record_identity=record['recovered_identity'])),
                    batch_check=record.get('batch_check',{}), build_fingerprint=record['build_fingerprint'],
                    packaging='private_review_pending' if output.is_relative_to(work / 'private-staging') else 'pending',
                    resumed=True, message=None, hold_kind=None)
                invocation['recovered_tables'] += 1
            recovery_issues.extend(dict(issue, family=family, disposition='recovery_review_pending')
                                   for issue in coordinator.recovery_errors)

        def reuse_existing(family, table):
            candidates = journal.connection.execute(
                "SELECT family,payload FROM jobs WHERE task_id=? AND +state='validated' AND family<>? ORDER BY updated_utc DESC,family",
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
        planners = [(configuration, plan_table_chunks(planning_db, cache, journal, configuration['family'], configuration,
            chunk_tables=chunk_tables, retry_failed=retry_failed, retry_held=retry_held,
            pending_only=pending_only, planning_progress=planning_progress, reuse_existing=reuse_existing))
            for configuration in configurations]

        def planned_chunks(items):
            for chunk in round_robin_chunks(items, limit=limit):
                for job in chunk['jobs']:
                    task = job['task_id']
                    if task in task_families:
                        raise ValueError('Census table selected more than once in this dispatch: ' + task)
                    task_families[task] = chunk['family']
                    if retry_held or retry_failed:
                        prior = journal.get(chunk['family'], task) or {}
                        last_check = prior.get('batch_check') or {}
                        if last_check.get('layout'):
                            checks[task]['layout'] = last_check['layout']
                        if last_check.get('sample') or prior.get('hold_kind')=='quality_check':
                            checks[task]['sample'] = last_check.get('sample') or 'spot'
                    checks[task].update(asset=chunk['asset_id'],row=chunk['source_row'])
                yield chunk

        def event_received(event):
            kind = event['event']
            if kind == 'chunk_admitted':
                for task in event['tasks']:
                    journal.record(task_families[task], task, 'planned', batch_check=checks[task], pid=event['pid'], chunk_id=event['chunk_id'])
            elif kind == 'task_started':
                task = event['task_id']
                task_starts[event['pid']] = event.get('monotonic',time.monotonic())
                journal.record(task_families[task], task, 'running', pid=event['pid'], chunk_id=event['chunk_id'])
            elif kind == 'input_ready' and event.get('pid') in task_starts:
                timing['input_seconds'] += max(0,event.get('monotonic',time.monotonic())-task_starts[event['pid']])
            elif kind == 'task_result':
                start = task_starts.pop(event.get('pid'),None)
                if start is not None:
                    timing['worker_seconds'] += max(0,event.get('monotonic',time.monotonic())-start)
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
                    before_commit = time.monotonic()
                    try:
                        committed = coordinator_for(output).accept(event, checks[task])
                    except OutputMismatch as error:
                        if checks[task].get('layout'):
                            rejected.add(checks[task]['layout'])
                        journal.record(family,task,'held',hold_kind='quality_check',message=str(error),
                                       batch_check=dict(checks[task],passed=False))
                        invocation['held_tables'] += 1
                        return
                    finally:
                        timing['commit_seconds'] += time.monotonic()-before_commit
                    details['batch_check'] = dict(checks[task],passed=True)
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

        timing['startup_seconds'] = round(time.monotonic()-started_at,3)
        def registered_chunks(stream):
            # A worker can see the new SQLite file before the materializations
            # table exists. Finish registry setup before exposing any job for
            # this output root to the pool. Recovery has opened existing roots.
            initialized = set()
            for chunk in stream:
                output = chunk['configuration']['output']
                if output not in initialized:
                    coordinator_for(output)
                    initialized.add(output)
                yield chunk

        def execute(stream):
            return run_process_pool(registered_chunks(stream), work=work, initializer=initialize_batch_worker,
                worker=execute_table_chunk, finalizer=close_batch_worker,
                configuration=dict(repo=str(repo), work=str(work)), on_event=event_received,
                on_progress=write_progress, workers=workers, max_workers=max_workers,
                resource_sampler=resource_sampler, idle_callback=checkpoint, output_disk_path=output_volume,
                heartbeat_seconds=heartbeat_seconds, stop_grace_seconds=stop_grace_seconds)
        if drain:
            stats = drain_families(planners,planned_chunks,execute,controls,invocation,
                lambda message:startup_progress(message,force=True),planning_db,journal,checks,rejected)
        else:
            startup_progress('Dispatching selected original tasks',force=True)
            stats = execute(planned_chunks(planners))
        for coordinator in coordinators.values():
            coordinator.checkpoint(force=True)
        invocation['source_map'] = receipt_map.finish()
        if quality['mismatches']:
            stats['deferred_reason'] = 'Output check failed. Inspect the affected layout.'
        write_progress(dict(current_resources, active_workers=0, process_pool_workers=0,
            runnable_tasks=0, idle_eligible_workers=0,
            throttling_reason='Interrupted; retained completed outputs are reusable' if stats['stopped'] else stats.get('deferred_reason'),
            **stats), [], 'Census conversion dispatch interrupted' if stats['stopped'] else 'Resource-deferred work remains' if stats.get('resource_deferred') else 'Output check failed. Inspect the affected layout.' if quality['mismatches'] else 'Eligible census conversion queue drained')
        result = dict(journal.totals(), invocation=invocation, parallel=stats,
            status='interrupted' if stats['stopped'] else 'resource_deferred' if stats.get('resource_deferred') else 'completed_with_failures' if invocation['failed_tables'] else 'quality_hold' if quality['mismatches'] else 'drained',
            exit_code=2 if stats['stopped'] or invocation['interrupted_tables'] else 1 if invocation['failed_tables'] else 0)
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
        drain=not (args.table_id or args.retry_failed or args.retry_held or args.limit is not None or args.chunk_tables!=1),
        pending_only=args.pending_only, retry_failed=args.retry_failed, retry_held=args.retry_held)
    return result['exit_code']


if __name__ == '__main__':
    sys.exit(main())
