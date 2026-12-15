"""Pilot deterministic batch for frozen Census geography and population whole-file layouts."""
import argparse
import json
import resource
import shutil
import sqlite3
from pathlib import Path

from substancenet_master_catalog import (ExactArtifactResolver, GitMetadataStore,
                                         RestorationIndex, SourceReferenceError, VerifiedFileCache)
from substancenet_master_data import _write_json, build_table


def restore_population_split(resolver, source, digest, size):
    """Resolve an ordered transport receipt from the frozen source tree."""
    path = Path(source)
    store = resolver.store
    receipt = store.json(source + '.sidecar.json')
    if (receipt.get('sha256'), receipt.get('file_bytes'), receipt.get('file_name')) != (digest, size, path.name):
        raise SourceReferenceError('Pinned split sidecar identifies different logical bytes')
    parts = []
    for ordinal, part in enumerate(receipt['ordered_parts'], 1):
        name = part['file_name']
        if name != f'{path.name}.part{ordinal:03d}':
            raise SourceReferenceError('Unexpected split part name or order')
        parts.append(dict(kind='git', commit=store.revision, path=str(path.with_name(name)),
                          size_bytes=part['file_bytes'], sha256=part['sha256']))
    return resolver.restore(dict(sha256=digest, size_bytes=size,
                                 destination=dict(kind='github_split', parts=parts)))


def restore_lodes_original(resolver, manifest, source, digest, size):
    """Bind a frozen original by scoped filename, digest and length, not URL."""
    path = Path(source)
    if path.parent.as_posix() != 'snapshots/first-2025-12/row_56':
        raise SourceReferenceError('Unexpected LEHD original path')
    entry = manifest['external_originals'].get(path.name, {})
    if (entry.get('sha256'), entry.get('file_bytes')) != (digest, size):
        raise SourceReferenceError('No exact frozen LEHD external original receipt')
    asset_id = entry.get('release_asset_id')
    if type(asset_id) is not int or asset_id <= 0:
        raise SourceReferenceError('Frozen LEHD receipt lacks a numeric Release asset ID')
    return resolver.restore(dict(sha256=digest, size_bytes=size,
                                 destination=dict(kind='github_release', asset_id=asset_id)))



def restore_qcew_original(resolver, manifest, source, digest, size):
    """Restore the exact pre-cleanup Drive object listed in the frozen manifest."""
    path = Path(source)
    if path.parent.as_posix() != 'snapshots/first-2025-12/row_35':
        raise SourceReferenceError('Unexpected QCEW original path')
    entry = manifest['external_originals'].get(path.name, {})
    if (entry.get('sha256'), entry.get('file_bytes')) != (digest, size):
        raise SourceReferenceError('No exact frozen QCEW external original receipt')
    return resolver.restore(dict(sha256=digest, size_bytes=size,
                                 destination=dict(kind='drive', file_id=entry.get('drive_file_id'))))


GEOGRAPHY_CODE = '1c61e41433379132e35f1d7050e132b60235fd87'
GEOGRAPHY_LAYOUT = 'snapshots/first-2025-12/row_01/annual-geographies-layouts.json'
GEOGRAPHY_LAYOUT_SHA = 'eb374e01d9b25f838da06fc8eeaa15785947b88b5c33bdf64c17a3749fb8b81f'
GEOGRAPHY_COLUMNS = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end',
                     'variable', 'value_as_published', 'value', 'value_flag', 'source_release', 'worksheet_row')


def geography_derivative(catalog, layout, task, name):
    path = str(Path(GEOGRAPHY_LAYOUT).with_name(layout['input']))
    matches = catalog.execute("""
        SELECT t.payload,a.payload FROM records a JOIN records t
          ON json_extract(t.payload,'$.asset_id')=a.identity
        WHERE a.catalog='assets' AND t.catalog='tables' AND a.source_row=1 AND t.source_row=1
          AND json_extract(a.payload,'$.evidence_reference')=?
          AND json_extract(a.payload,'$.sha256')=? AND json_extract(t.payload,'$.name')=?
    """, (path, layout['sha256'], layout['sheet'])).fetchall()
    if len(matches) != 1:
        raise ValueError(f'Expected one exact geography worksheet input; found {len(matches)} for {name}')
    table, asset = map(json.loads, matches[0])
    fields = [dict(field_id=f'{task}-output-field-{i}', native_position=i, native_name=column)
              for i, column in enumerate(GEOGRAPHY_COLUMNS, 1)]
    transform = dict(transformation_id=f'{task}-unpivot-v1', code_commit=GEOGRAPHY_CODE,
        code_path='collectors/derive_annual_geographies.py', grouping_keys=['worksheet_row', 'variable'],
        operation='Historical worksheet unpivot without aggregation: skip title, header and empty rows; '
                  'emit one record per worksheet field in physical row and field order.',
        inputs=[dict(artifact_id=asset['asset_id'], table_id=table['table_id'], sha256=asset['sha256'],
                     member='xl/worksheets/sheet1.xml', worksheet=layout['sheet'])],
        configuration=dict(layout=layout, layout_path=GEOGRAPHY_LAYOUT, layout_sha256=GEOGRAPHY_LAYOUT_SHA,
            field_mapping=dict(variable='worksheet header', value_as_published='worksheet cell lexical value',
                worksheet_row='physical worksheet row', geo_type='native summary level label',
                geo_code='concatenate native level-specific code components; see LEVELS in recorded code',
                geo_vintage='filename year', source_release='filename year',
                period_start='filename year + -01-01', period_end='filename year + -12-31',
                value='empty string', value_flag='observed'),
            qualifications='Year labels and period strings are inherited derivative values, not inferred observation dates.'))
    return fields, dict(level='input_tables_and_transformation', transformation=transform)


def commuting_derivative(catalog, store, task, source):
    layout_path = str(Path(source).with_name('flow-layouts.json'))
    workbook = source.removesuffix('.csv.gz') + '.xlsx'
    layout = store.json(layout_path)[Path(workbook).name]
    matches = catalog.execute("""
        SELECT t.payload,a.payload FROM records a JOIN records t
          ON json_extract(t.payload,'$.asset_id')=a.identity
        WHERE a.catalog='assets' AND t.catalog='tables' AND a.source_row=55 AND t.source_row=55
          AND json_extract(t.payload,'$.format')='xlsx'
          AND json_extract(a.payload,'$.evidence_reference')=?
          AND json_extract(a.payload,'$.sha256')=?
    """, (workbook, layout['input_sha256'])).fetchall()
    if len(matches) != 1:
        raise ValueError(f'Expected one exact commuting worksheet input; got {len(matches)}')
    table, asset = map(json.loads, matches[0])
    columns, destination, measures = layout['schema']
    header = (*GEOGRAPHY_COLUMNS,
              *(c for c in columns if c not in measures))
    fields = [dict(field_id=f'{task}-output-field-{i}', native_position=i, native_name=column)
              for i, column in enumerate(header, 1)]
    return fields, dict(level='input_tables_and_transformation', transformation=dict(
        transformation_id=f'{task}-commuting-unpivot-v1',
        code_commit='ec1731f4334d44741e7bc1ebb553d5e795970447',
        code_path='collectors/derive_commuting.py', grouping_keys=['worksheet_row', 'variable'],
        operation='Recorded commuting worksheet unpivot; worker and margin records in native order, no aggregation.',
        inputs=[dict(artifact_id=asset['asset_id'], table_id=table['table_id'], sha256=asset['sha256'],
                     member='xl/worksheets/sheet1.xml', worksheet=table['name'])],
        configuration=dict(layout_path=layout_path, sidecar_path=workbook + '.sidecar.json',
                           worksheet_columns=columns, destination_columns=destination,
                           measure_columns=measures, input_revision=store.revision)))


def dispensing_map_derivative(catalog, store, task, source):
    original = str(Path(source).with_name('county-opioid-dispensing.original.json'))
    manifest = store.json(str(Path(source).with_name('manifest.json')))
    digest = manifest['files'][Path(original).name]
    matches = catalog.execute("""
        SELECT t.identity, a.identity FROM records t JOIN records a
          ON a.identity=json_extract(t.payload,'$.asset_id') AND a.catalog='assets'
        WHERE t.catalog='tables' AND t.source_row=14 AND a.source_row=14
          AND json_extract(t.payload,'$.name')='data'
          AND json_extract(a.payload,'$.evidence_reference')=?
          AND json_extract(a.payload,'$.sha256')=?
    """, (original, digest)).fetchall()
    if len(matches) != 1:
        raise ValueError('Expected one exact dispensing JSON data input')
    table_id, asset_id = matches[0]
    return dict(level='input_tables_and_transformation', transformation=dict(
        transformation_id=f'{task}-dispensing-map-unpivot-v1',
        code_commit=store.revision, code_path='collectors/dispensing_county_map.py',
        grouping_keys=['YEAR', 'STATE_COUNTY_FIP_U', 'variable'],
        operation='Recorded derive function emits rate then legend cell per source county-year; no aggregation.',
        inputs=[dict(artifact_id=asset_id, table_id=table_id, sha256=digest, json_path=['data'])],
        configuration=dict(entry_point='derive', variables=['opioid_dispensing_rate',
                           'Opioid Dispensing Rate (per 100 persons)'], unavailable_token='Data unavailable')))


def run(repo, work, crosswalk_only=False, workbook_only=False, source_row=1, retry_failed=False, limit=None, pending_only=False, json_only=False, gzip_only=False, zip_csv_only=False):
    inputs = work / 'inputs'
    cache = VerifiedFileCache(inputs / 'cache')
    index = RestorationIndex(inputs / 'restoration.sqlite3')
    store = GitMetadataStore(repo, cache)
    resolver = ExactArtifactResolver(store, index, allow_network=True)
    catalog = sqlite3.connect(f'file:{inputs / "catalog.sqlite3"}?mode=ro', uri=True)
    family = {1: 'geography', 2: 'population'}.get(source_row, f'row-{source_row:02d}-csv')
    if workbook_only and source_row != 1:
        family = f'row-{source_row:02d}-xlsx'
    if json_only:
        family = f'row-{source_row:02d}-json'
    if gzip_only:
        family = f'row-{source_row:02d}-gzip'
    if zip_csv_only:
        family = f'row-{source_row:02d}-zip-csv'
    journal = work / f'{family}-jobs.jsonl'
    latest = {}
    latin1_tasks = set()
    empty_record_tasks = set()
    if journal.exists():
        with journal.open(encoding="utf-8") as previous:
            for line in previous:
                event = json.loads(line)
                if "'utf-8' codec can't decode byte 0xf1" in event.get('message', ''):
                    latin1_tasks.add(event['task_id'])
                if 'has 0 fields; expected' in event.get('message', '') or event.get('preserve_empty_records'):
                    empty_record_tasks.add(event['task_id'])
                if event["state"] in {"failed", "validated", "held"}:
                    latest[event["task_id"]] = event
    layouts = (GitMetadataStore(repo, cache, revision='92e2758a1d402022440d8b0efa69c7801fc4a27d')
               .json(GEOGRAPHY_LAYOUT, sha256=GEOGRAPHY_LAYOUT_SHA)) if source_row == 1 else {}
    totals = dict(converted_tables=0, records_written=0, bytes_written=0)
    issues = []

    def progress(task=None):
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        cgroup = Path('/sys/fs/cgroup')
        def metric(name):
            path = cgroup / name
            return path.read_text().strip() if path.exists() else None
        available = next(int(line.split()[1]) * 1024 for line in
                         Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
        _write_json(work / 'progress.json', dict(stage=3, activity=f'Frozen Census {family} batch',
            counts=dict(totals, usable_structured_tables=None, reader_work_remaining=None,
                        concrete_conversion_exceptions=0),
            workers=[dict(task_id=task, source_row=source_row, activity='Restore and convert', state='running', rss_bytes=rss)] if task else [],
            resources=dict(available_bytes=available, process_tree_rss_bytes=None, worker_peak_rss_bytes=rss,
                           cgroup_cpu_max=metric('cpu.max'), cgroup_memory_max=metric('memory.max'),
                           disk_free_bytes=shutil.disk_usage(work).free), issues=issues,
            publication_preparation='Private batch; package not assembled'))

    def record(task, state, **detail):
        with journal.open('a', encoding='utf-8') as handle:
            handle.write(json.dumps(dict(task_id=task, state=state, **detail), ensure_ascii=False) + '\n')

    lodes_manifest = qcew_manifest = None

    def lookup(kind, identity):
        matches = catalog.execute('SELECT payload FROM records WHERE catalog=? AND identity=? LIMIT 2',
                                  (kind, identity)).fetchall()
        if len(matches) != 1:
            raise ValueError(f'Expected one {kind} record for {identity}; got {len(matches)}')
        return json.loads(matches[0][0])

    attempted = 0
    try:
        for payload, in catalog.execute("SELECT payload FROM records WHERE catalog='tables' AND source_row=? ORDER BY ordinal", (source_row,)):
            table = json.loads(payload)
            fmt = table.get('format')
            if table["table_id"] != "row-01-table-2d8adfbb77fcedb73b000bde" and crosswalk_only:
                continue
            if zip_csv_only:
                if fmt != 'zip' or not str(table.get('archive_member')).lower().endswith('.csv'):
                    continue
            elif json_only:
                if source_row != 14 or fmt != 'json' or table.get('json_container') not in ('data', 'filters'):
                    continue
            elif gzip_only:
                if fmt != 'csv.gz':
                    continue
            elif workbook_only and fmt != 'xlsx':
                continue
            elif not workbook_only and fmt not in ({'csv.gz', 'xlsx'} if source_row == 1 else {'csv.gz'} if source_row == 55 else {'csv'}):
                continue
            if not table.get('schema_complete'):
                continue
            task = table['table_id']
            if pending_only and task in latest:
                continue
            if retry_failed and latest.get(task, {}).get('state') != 'failed':
                continue
            if limit is not None and attempted >= limit:
                break
            attempted += 1
            record(task, 'planned')
            record(task, 'running')
            progress(task)
            try:
                asset = lookup('assets', table['asset_id'])
                schema = lookup('schemas', table['schema_id'])
                source = asset['evidence_reference']
                digest = asset.get('sha256')
                size = asset['size_bytes']
                restore_source = source
                if (zip_csv_only and source_row == 46 and source == asset['path']
                        and source.startswith('private-production/production-jobs/')
                        and '/legacy-regression/first-2025-12/row_46/' in source
                        and '..' not in Path(source).parts):
                    record(task, 'held', message='Private legacy-regression archive occurrence; reconcile preservation and scope separately from snapshot originals')
                    continue
                private_occurrence = (task == 'row-02-table-66b473cee7510d92c0142078' or
                                      (fmt == 'xlsx' and source_row in (27, 40) and
                                       source.startswith('private-production/')))
                if private_occurrence:
                    root = 'execution' if source_row == 27 else 'production-jobs'
                    prefix = f'private-production/{root}/'
                    if source != asset['path'] or not source.startswith(prefix) or '..' in Path(source).parts:
                        raise ValueError('Unexpected private production selector')
                    restore_source = f'/mnt/substancenet_data/{root}/' + source.removeprefix(prefix)
                    candidates = list(index.candidates(path=restore_source, size_bytes=size))
                    digests = {r['sha256'] for r in candidates if r['path'] == restore_source}
                    if len(digests) != 1 or (digest and digest not in digests):
                        raise ValueError('Private production path has no unique exact preservation digest')
                    digest = next(iter(digests))
                elif source != f'snapshots/first-2025-12/row_{source_row:02d}/' + asset['path']:
                    raise ValueError('Source selector is not a scoped source artifact path')
                if not asset.get('acquired') or asset.get('format') != fmt or not digest:
                    raise ValueError('No matching acquired whole-file artifact with verified SHA-256')
                dispensing_map = source_row == 14 and asset['path'] == 'county-map-2019-2024.csv'
                if not dispensing_map and not private_occurrence and source_row not in (1, 2, 12, 48, 55) and asset.get('role') != 'original':
                    record(task, 'held', message='Requires source role or derivation reconciliation')
                    continue
                profile_alias = source_row == 29 and fmt == 'csv' and table['name'] == 'csv_profile'
                if fmt not in ('xlsx', 'json') and table['name'] != asset['path'] and not profile_alias and not zip_csv_only:
                    raise ValueError('CSV selector is not the whole asset')
                try:
                    path = resolver.resolve(path=restore_source, sha256=digest, size_bytes=size)
                except SourceReferenceError as error:
                    if private_occurrence or not str(error).startswith('No cleanup preservation receipt'):
                        raise
                    if source_row == 2:
                        path = restore_population_split(resolver, source, digest, size)
                    elif source_row == 35:
                        if qcew_manifest is None:
                            qcew_manifest = store.json('snapshots/first-2025-12/row_35/manifest.json')
                        path = restore_qcew_original(resolver, qcew_manifest, source, digest, size)
                    elif source_row == 56:
                        if lodes_manifest is None:
                            lodes_manifest = store.json('snapshots/first-2025-12/row_56/manifest.json')
                        path = restore_lodes_original(resolver, lodes_manifest, source, digest, size)
                    else:
                        raise
                fields = [dict(f, native_name=f['name'], native_position=f['position'] + 1,
                               census_native_position=f['position'], census_position_convention='zero_based')
                          for f in schema['fields']]
                if task == 'row-02-table-caaa2de780c8291cc82b9fbd':
                    # This frozen dictionary enumerates only population measures.
                    # Its positions are dictionary positions, not CSV selectors.
                    prefix = ('SUMLEV', 'REGION', 'DIVISION', 'STATE', 'COUNTY', 'STNAME', 'CTYNAME')
                    fields = [dict(f, native_position=f['native_position'] + len(prefix),
                                   census_position_scope='dictionary_measure_list', census_position_convention='zero_based_dictionary') for f in fields]
                    fields = [dict(native_name=name, native_position=pos,
                                   field_id=f'{task}-native-position-{pos}',
                                   census_position_scope='not_listed_in_dictionary')
                              for pos, name in enumerate(prefix, 1)] + fields
                reader = (dict(format='xlsx', sheet=('CT (09) COU-COUSUB Crosswalk' if task == 'row-01-table-2d8adfbb77fcedb73b000bde' else table['name'])) if fmt == 'xlsx' else
                          dict(format='csv', encoding='utf-8-sig', delimiter=',', header_records=1, input_compression='gzip' if fmt == 'csv.gz' else None))
                if fmt == 'xlsx' and table['name'] == asset['path']:
                    from substancenet_master_xlsx import sole_worksheet_name
                    reader['sheet'] = sole_worksheet_name(path)
                if fmt == 'json':
                    reader = dict(format='json_array', encoding=table['sampling']['encoding'],
                                  json_path=[table['json_container']])
                if fmt not in ('xlsx', 'json') and source_row not in (1, 2, 55):
                    sampling = table.get('sampling') or {}
                    if source_row in (7, 32) and sampling.get('encoding'):
                        # Frozen census inventory CSV profiler uses comma for CSV
                        # and records the reversible decoding fallback verbatim.
                        encoding = sampling['encoding']
                        reader.update(encoding='latin-1' if encoding ==
                                      'latin-1 (reversible fallback; publisher encoding unverified)' else encoding,
                                      delimiter=sampling.get('delimiter', ','),
                                      encoding_evidence=encoding)
                    elif not sampling and (gzip_only or (source_row in (18, 29, 45) and fmt == 'csv')):
                        # Retained metadata lacks a sampling receipt. Try strict
                        # UTF-8 comma-separated parsing; the core verifies the
                        # exact native header and every logical record width.
                        reader['encoding_evidence'] = 'strict UTF-8 decode; no publisher encoding claim'
                    else:
                        reader.update(encoding=sampling['encoding'], delimiter=sampling['delimiter'])
                if zip_csv_only:
                    reader['zip_member'] = table['archive_member']
                    encoding = reader['encoding']
                    if encoding in ('latin-1 (byte-preserving fallback; publisher encoding unverified)',
                                    'latin-1 (reversible fallback; publisher encoding unverified)'):
                        reader.update(encoding='latin-1', encoding_evidence=encoding)
                if source_row == 2 and (private_occurrence or task in latin1_tasks or task == 'row-02-table-caaa2de780c8291cc82b9fbd'):
                    # Frozen row-02 collectors decode original population CSVs as
                    # Latin-1; grouped ages explicitly documents the F1 spelling.
                    reader['encoding'] = 'latin-1'
                    reader['encoding_evidence'] = 'frozen row-02 collectors; derive_county_grouped_ages.py'
                if task in empty_record_tasks:
                    reader['preserve_empty_records'] = True
                lineage = dict(level='direct_record_field')
                if dispensing_map:
                    lineage = dispensing_map_derivative(catalog, store, task, source)
                schema_id = table['schema_id']
                if fmt == 'xlsx' and source_row == 55:
                    layout_path = 'snapshots/first-2025-12/row_55/flow-layouts.json'
                    layout = store.json(layout_path)[Path(source).name]
                    if layout['input_sha256'] != digest:
                        raise ValueError('Commuting layout does not identify these workbook bytes')
                    width_columns = layout['schema'][0]
                    if width_columns != 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[:len(width_columns)]:
                        raise ValueError('Unexpected commuting layout column coordinates')
                    from substancenet_master_xlsx import worksheet_declared_last_column
                    last_column = worksheet_declared_last_column(path, reader['sheet'])
                    if len(last_column) != 1:
                        raise ValueError('Unexpected commuting worksheet dimension')
                    width_columns = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[:max(len(width_columns), ord(last_column) - 64)]
                    schema_id = task + '-physical-worksheet-v1'
                    fields = [dict(native_name=letter, native_position=i,
                                   field_id=f'{task}-worksheet-{letter}')
                              for i, letter in enumerate(width_columns, 1)]
                if fmt == 'csv.gz' and source_row == 55:
                    fields, lineage = commuting_derivative(catalog, store, task, source)
                    schema_id = task + '-commuting-unpivot-schema-v1'
                if fmt == 'csv.gz' and table['name'] in layouts:
                    fields, lineage = geography_derivative(catalog, layouts[table['name']], task, table['name'])
                    schema_id = task + '-historical-unpivot-schema-v1'
                descriptor = dict(source_row=source_row, source_occurrence_id=asset['asset_id'], table_id=task,
                    schema_id=schema_id, artifact=dict(asset_id=asset['asset_id'], path=str(path),
                    source_path=source, sha256=digest, identity_basis='verified_sha256',
                    verification=cache.verification(path)), fields=fields, reader=reader,
                    native_table=dict(kind='worksheet' if fmt == 'xlsx' else 'json_container' if fmt == 'json' else 'archive_member' if zip_csv_only else 'whole_file', name=reader['sheet'] if fmt == 'xlsx' else asset['path'] if profile_alias else table['name']),
                    lineage=lineage, metadata=dict(census_table=table, **({'grouped_census_schema': schema, 'frozen_layout': layout, 'frozen_layout_path': layout_path} if fmt == 'xlsx' and source_row == 55 else {}), **({'private_input_review_pending': True} if private_occurrence and source_row in (27, 40) else {})))
                result = build_table(descriptor, work / f'{family}-batch')
                record(task, 'validated', manifest=result['manifest_path'], resumed=result.get('resumed', False),
                       rows=result['row_count'], packaging='pending',
                       request_fingerprint=result['request_fingerprint'],
                       preserve_empty_records=reader.get('preserve_empty_records', False))
                totals['converted_tables'] += 1
                totals['records_written'] += result['row_count']
                totals['bytes_written'] += sum(f['size'] for f in result['data_files'])
            except (ValueError, LookupError, RuntimeError, OSError) as exc:
                issue = dict(task_id=task, message=str(exc), disposition='repair_pending')
                issues.append(issue)
                record(task, 'failed', message=str(exc))
            progress()
    finally:
        catalog.close()
        resolver.close()
        index.close()
        cache.close()
    print(json.dumps(dict(totals, failed=len(issues))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument("--crosswalk-only", action="store_true")
    parser.add_argument("--workbook-only", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--pending-only", action="store_true", help="Select jobs without a prior validated or failed receipt")
    parser.add_argument("--source-row", type=int, default=1)
    parser.add_argument("--retry-failed", action="store_true",
                        help="Select only previously failed jobs; counts describe this invocation")
    parser.add_argument("--json-only", action="store_true")
    parser.add_argument("--gzip-only", action="store_true")
    parser.add_argument("--zip-csv-only", action="store_true")
    args = parser.parse_args()
    run(args.repo, args.workspace, args.crosswalk_only, args.workbook_only, args.source_row, args.retry_failed, args.limit, args.pending_only, args.json_only, args.gzip_only, args.zip_csv_only)
