"""Join retained output receipts to canonical original conversion jobs.

This coordinator operation reuses immutable builds. It reads only the named
table's retained metadata and output stat receipts, never its payload. Physical
completion, upstream evidence and release disposition remain separate.
"""
from __future__ import annotations

from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3


JOB_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}\Z')


def _within(root, relative):
    if not isinstance(relative, str) or not relative or '\\' in relative:
        raise ValueError('Expected a nonempty relative output path')
    path = Path(relative)
    if path.is_absolute() or '..' in path.parts or not path.parts or any(ord(value) < 32 for value in relative):
        raise ValueError('Output paths must remain inside their declared root')
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()) or resolved == root.resolve():
        raise ValueError('Output path or symlink escapes its declared root')
    return resolved


def _read_json(path):
    content = path.read_bytes()
    return json.loads(content), hashlib.sha256(content).hexdigest()


def _readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True, timeout=1)


def _binding(catalog, table_id, descriptor):
    from substancenet_master_reconcile import matches_schema

    rows = catalog.execute("SELECT source_row,asset_id,schema_id,payload FROM records WHERE catalog='tables' AND identity=?",
                           (table_id,)).fetchall()
    if len(rows) != 1:
        raise ValueError('Original task is not one exact frozen catalog table')
    source, asset_id, schema_id, table_payload = rows[0]
    if (descriptor['table_id'] != table_id or descriptor['source_row'] != source
            or descriptor['artifact'].get('asset_id') != asset_id
            or descriptor['source_occurrence_id'] != asset_id
            or not matches_schema(descriptor, table_id, source, schema_id)):
        raise ValueError('Source/occurrence/asset/schema binding differs from the frozen table')
    assets = catalog.execute("SELECT payload FROM records WHERE catalog='assets' AND identity=?", (asset_id,)).fetchall()
    if len(assets) != 1:
        raise ValueError('Frozen table has no unique retained asset record')
    asset = json.loads(assets[0][0])
    source_reference = asset.get('evidence_reference')
    if not source_reference or descriptor['artifact'].get('source_path') != source_reference:
        raise ValueError('Output source selector differs from its exact frozen artifact occurrence')
    table = json.loads(table_payload)
    recorded_table = descriptor.get('metadata', {}).get('census_table', {})
    if recorded_table and any(recorded_table.get(key) != table.get(key)
                              for key in ('table_id', 'asset_id', 'schema_id', 'name', 'archive_member') if key in table):
        raise ValueError('Output native-table selector differs from the frozen table')
    if table.get('archive_member'):
        reader = descriptor.get('reader', {})
        if table['archive_member'] not in {reader.get('zip_member'), reader.get('tar_member')}:
            raise ValueError('Output reader selects a different frozen archive member')
    return {'source_row': source, 'asset_id': asset_id, 'schema_id': schema_id}, asset


def _source_identity(work, descriptor, asset):
    artifact = descriptor['artifact']
    digest, size = artifact['sha256'], artifact.get('size')
    if not isinstance(size, int) or size < 0 or asset.get('size_bytes') != size:
        raise ValueError('Retained input size differs from the frozen asset')
    frozen_digest = asset.get('sha256')
    if frozen_digest:
        if frozen_digest != digest:
            raise ValueError('Retained input SHA-256 differs from the frozen asset')
        return {'basis': 'frozen_asset_sha256', 'sha256': digest, 'size_bytes': size}
    # This is the existing frozen private-production namespace used by the
    # batch reader. It is an exact mapping, never a suffix/name substitution.
    reference = asset['evidence_reference']
    expected_path = reference
    if reference.startswith('private-production/'):
        suffix = Path(reference.removeprefix('private-production/'))
        if not suffix.parts or suffix.parts[0] not in {'production-jobs', 'execution'} or '..' in suffix.parts:
            raise ValueError('Unrecognized frozen private-production source namespace')
        expected_path = str(Path('/mnt/substancenet_data') / suffix)
    with closing(_readonly(work / 'inputs' / 'restoration.sqlite3')) as database:
        rows = database.execute('SELECT receipt_id,sha256 FROM receipts WHERE path=? AND size_bytes=?',
                                (expected_path, size)).fetchall()
    if not rows:
        raise ValueError('No frozen digest or exact preservation receipt binds these retained input bytes')
    if {row[1] for row in rows} != {digest}:
        raise ValueError('Preserved source path has ambiguous or different byte identities; an exact frozen binding is required')
    return {'basis': 'exact_preservation_receipt', 'sha256': digest, 'size_bytes': size,
            'receipt_ids': sorted({row[0] for row in rows})}


def _status(root, manifest, asset):
    descriptor = manifest['descriptor']
    gaps = list(manifest.get('lineage_gaps', []))
    metadata = descriptor.get('metadata', {})
    private = ('private-staging' in root.parts or metadata.get('private_input_review_pending')
               or str(descriptor['artifact'].get('source_path', '')).startswith('private-production/'))
    if metadata.get('private_input_review_pending'):
        gaps.append('Retained private occurrence requires provenance and release-disposition review')
    if descriptor.get('lineage', {}).get('level') == 'direct_record_field' and asset.get('role') != 'original':
        gaps.append('Direct locators identify the retained artifact; its upstream role/transformation remains unresolved')
    if private and not gaps:
        gaps.append('Private staging has not established the upstream/public-release disposition')
    return {'physical_status': 'complete',
            'provenance_status': 'upstream_evidence_pending' if gaps else 'complete_to_retained_artifact',
            'lineage_gaps': list(dict.fromkeys(gaps)),
            'release_disposition': 'private' if private else 'pending_package_review',
            'release_ready': False, 'package_mapping_gaps': manifest.get('package_mapping_gaps', [])}


def _output_evidence(work, output_root, manifest, task_id):
    from substancenet_master_data import READY_RECEIPT_SCHEMA, _stat_identity, _validate_manifest_metadata

    work = Path(work).resolve()
    root = _within(work, output_root)
    path = _within(root, manifest)
    if not path.is_relative_to(root / 'tables') or path.name != 'TABLE.json':
        raise ValueError('Association requires an immutable tables/.../TABLE.json manifest')
    metadata, manifest_sha256 = _read_json(path)
    _validate_manifest_metadata(metadata)
    if metadata['manifest_path'] != manifest:
        raise ValueError('Output manifest path differs from its immutable receipt')
    with closing(_readonly(work / 'inputs' / 'catalog.sqlite3')) as catalog:
        binding, asset = _binding(catalog, task_id, metadata['descriptor'])
    identity = _source_identity(work, metadata['descriptor'], asset)
    ready, ready_sha256 = _read_json(path.with_name('READY.json'))
    if ready.get('receipt_schema_version') != READY_RECEIPT_SCHEMA or ready.get('state') != 'output_written':
        raise ValueError('Retained output lacks a successful worker-completion receipt')
    for key in ('master_table_id', 'build_fingerprint', 'manifest_path'):
        if ready.get(key) != metadata.get(key):
            raise ValueError('READY receipt and immutable manifest disagree: ' + key)
    if ready.get('table_id') != task_id or ready.get('manifest_sha256') != manifest_sha256:
        raise ValueError('READY receipt does not bind this exact original table/manifest')
    if len(ready.get('data_files', [])) != len(metadata['data_files']):
        raise ValueError('READY receipt and manifest data-file lists differ')
    # Reusing an already accepted historical build is not a claim that the
    # current Python/PyArrow/reader version would produce identical bytes.
    # Require the original coordinator's exact manifest acceptance instead.
    with closing(_readonly(root / 'provenance.sqlite')) as registry:
        accepted = registry.execute('SELECT build_fingerprint,entry_json FROM active_table_builds WHERE master_table_id=?',
                                    (metadata['master_table_id'],)).fetchall()
    if len(accepted) != 1:
        raise ValueError('Retained output has no existing coordinator acceptance')
    entry = json.loads(accepted[0][1])
    if (accepted[0][0] != metadata['build_fingerprint'] or any(entry.get(key) != value for key, value in {
            'master_table_id': metadata['master_table_id'], 'table_id': task_id,
            'build_fingerprint': metadata['build_fingerprint'], 'manifest': manifest,
            'manifest_sha256': manifest_sha256, 'record_namespace': metadata['record_identity']['namespace'],
            'row_count': metadata['row_count']}.items()) or entry.get('state') not in {'complete', 'complete_with_limitations'}):
        raise ValueError('Retained output differs from its existing coordinator acceptance')
    output_stats = []
    for recorded, item in zip(ready['data_files'], metadata['data_files']):
        target = _within(root, item['relative_path']) if item.get('relative_path') else Path(item['external_path']).resolve()
        if not target.is_file() or target.stat().st_size != item['size']:
            raise ValueError('Retained output data is missing or truncated')
        stat = _stat_identity(target)
        if any(recorded.get(key) != item.get(key) for key in ('relative_path', 'external_path', 'sha256', 'size')):
            raise ValueError('READY output identity differs from the immutable file list')
        if recorded.get('stat_identity') != stat:
            raise ValueError('Retained output metadata changed; check that specific file before association')
        output_stats.append({'relative_path': item.get('relative_path'), 'external_path': item.get('external_path'),
                             'sha256': item['sha256'], 'size': item['size'], 'stat_identity': stat})
    return {**binding, **_status(root, metadata, asset), 'table_id': task_id,
            'output_root': str(root.relative_to(work)), 'manifest': manifest,
            'master_table_id': metadata['master_table_id'], 'build_fingerprint': metadata['build_fingerprint'],
            'request_fingerprint': metadata['request_fingerprint'], 'record_identity': metadata['record_identity'],
            'manifest_sha256': manifest_sha256, 'ready_sha256': ready_sha256,
            'coordinator_acceptance': {'registry': str((root / 'provenance.sqlite').relative_to(work)),
                'master_table_id': metadata['master_table_id'], 'build_fingerprint': metadata['build_fingerprint'],
                'manifest_sha256': manifest_sha256},
            'original_implementation': metadata['implementation'],
            'input_identity': identity, 'data_files': output_stats,
            'rows': metadata['row_count'], 'bytes_written': sum(item['size'] for item in metadata['data_files']),
            'disposition': metadata['disposition'],
            'verification_scope': 'Frozen identity, prior coordinator acceptance, immutable TABLE/READY and unchanged output stats; no payload reread or current-reader compatibility claim'}


def _job(database, family, task_id):
    if not JOB_ID.fullmatch(str(family)) or not JOB_ID.fullmatch(str(task_id)) or family.endswith('-private-pilot'):
        raise ValueError('Specify an existing original family/task, not a private-pilot attempt')
    rows = database.execute('SELECT state,payload FROM jobs WHERE family=? AND task_id=?', (family, task_id)).fetchall()
    if len(rows) != 1:
        raise ValueError('Original conversion job does not exist')
    result = json.loads(rows[0][1])
    if result.get('task_id') != task_id or result.get('state') != rows[0][0]:
        raise ValueError('Original journal state disagrees with its durable payload')
    return result


def associate_existing_output(work, *, family, task_id, output_root, manifest):
    """Close an original physical task without copying or reconverting output."""
    from substancenet_master_parallel import BatchJournal, coordinator_lock

    work = Path(work).resolve()
    with coordinator_lock(work):
        if not (work / 'parallel_batches.sqlite3').is_file():
            raise ValueError('Existing original-task journal is required')
        journal = BatchJournal(work)
        try:
            # Existing incremental recovery preserves a partial prior JSONL
            # tail before this coordinator appends a new terminal event.
            journal.import_existing()
            return _associate_locked(work, journal, family, task_id, output_root, manifest)
        finally:
            journal.close()


def _associate_locked(work, journal, family, task_id, output_root, manifest):
    from substancenet_master_catalog import atomic_json

    original = _job(journal.connection, family, task_id)
    if original['state'] not in {'failed', 'held', 'interrupted', 'validated'}:
        raise ValueError('Original task must be stopped or complete before output association')
    evidence = _output_evidence(work, output_root, manifest, task_id)
    if original['state'] == 'validated':
        if (original.get('build_fingerprint') != evidence['build_fingerprint']
                or original.get('output_root', family + '-batch') != evidence['output_root']
                or original.get('manifest') != evidence['manifest']):
            raise ValueError('Original task names a different complete output; preserve both for explicit reconciliation')
        return {'family': family, 'task_id': task_id, 'already_complete': True,
                'association_receipt': original.get('association_receipt'), **evidence}
    key = {'family': family, 'task_id': task_id, 'output_root': evidence['output_root'],
           'manifest': manifest, 'build_fingerprint': evidence['build_fingerprint']}
    identifier = hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()
    relative = 'output-associations/' + identifier + '.json'
    receipt_path = _within(work, relative)
    recorded_utc = datetime.now(timezone.utc).isoformat()
    receipt = {'schema_version': 'substancenet-output-association-v1', **key, **evidence,
               'original_state': original['state'], 'recorded_utc': recorded_utc,
               'scope': 'Private physical association; upstream gaps and release status remain separate'}
    if receipt_path.is_file():
        existing, _ = _read_json(receipt_path)
        if any(existing.get(field) != receipt.get(field) for field in receipt if field not in {'recorded_utc', 'original_state'}):
            raise ValueError('Existing association receipt differs; inspect that specific evidence change')
        recorded_utc = existing['recorded_utc']
    else:
        atomic_json(receipt_path, receipt)
    journal.record(family, task_id, 'validated', manifest=manifest, output_root=evidence['output_root'],
        build_fingerprint=evidence['build_fingerprint'], request_fingerprint=evidence['request_fingerprint'],
        rows=evidence['rows'], bytes_written=evidence['bytes_written'], disposition=evidence['disposition'],
        physical_status='complete', provenance_status=evidence['provenance_status'],
        lineage_gaps=evidence['lineage_gaps'], release_disposition=evidence['release_disposition'], release_ready=False,
        association_receipt=relative, adoption_recorded_utc=recorded_utc,
        adopted_from={name: evidence[name] for name in ('output_root', 'manifest', 'build_fingerprint')},
        packaging='pending', message=None, hold_kind=None, pid=None, chunk_id=None)
    return {'family': family, 'task_id': task_id, 'already_complete': False,
            'association_receipt': relative, 'adoption_recorded_utc': recorded_utc, **evidence}


def verify_original_outcomes(work, outcomes):
    """Verify the named original jobs before resolving their engineering task."""
    if not isinstance(outcomes, list) or not 1 <= len(outcomes) <= 100:
        raise ValueError('Supply 1–100 exact original family/task outcomes')
    work = Path(work).resolve()
    result, seen = [], set()
    with closing(_readonly(work / 'parallel_batches.sqlite3')) as database:
        for item in outcomes:
            family, task_id = item['family'], item['task_id']
            if (family, task_id) in seen:
                continue
            seen.add((family, task_id))
            job = _job(database, family, task_id)
            if job['state'] != 'validated':
                raise ValueError('Original task is not complete: ' + family + '/' + task_id)
            evidence = _output_evidence(work, job.get('output_root', family + '-batch'), job['manifest'], task_id)
            if job.get('build_fingerprint') != evidence['build_fingerprint']:
                raise ValueError('Original task does not bind the retained output build')
            relative = job.get('association_receipt')
            if relative:
                association, _ = _read_json(_within(work, relative))
                if any(association.get(key) != value for key, value in {
                        'family': family, 'task_id': task_id, 'manifest_sha256': evidence['manifest_sha256'],
                        'ready_sha256': evidence['ready_sha256'], 'build_fingerprint': evidence['build_fingerprint']}.items()):
                    raise ValueError('Original association receipt differs from its exact retained output')
            result.append({'family': family, 'task_id': task_id, 'state': 'validated',
                           'build_fingerprint': evidence['build_fingerprint'], 'association_receipt': relative,
                           'physical_status': evidence['physical_status'], 'provenance_status': evidence['provenance_status'],
                           'release_disposition': evidence['release_disposition'], 'release_ready': False})
    return result


def original_task_counts(work, include_identities=False):
    """Count original table identities from job metadata, excluding pilot attempts."""
    work = Path(work).resolve()
    path = work / 'parallel_batches.sqlite3'
    if not path.is_file():
        return {'known_original_tables': None, 'scope': 'Original job journal unavailable'}
    with closing(_readonly(path)) as database:
        rows = database.execute("""SELECT task_id,
            MAX(state='validated'), MAX(state='failed'), MAX(state='held'),
            MAX(json_extract(payload,'$.association_receipt') IS NOT NULL AND state='validated')
            FROM jobs WHERE family NOT LIKE '%-private-pilot' GROUP BY task_id""").fetchall()
    counts = Counter(known_original_tables=len(rows), physically_complete_original_tables=0,
                     failed_original_tables=0, held_original_tables=0, pending_original_tables=0,
                     adopted_original_tables=0)
    for _, complete, failed, held, adopted in rows:
        counts['physically_complete_original_tables' if complete else 'failed_original_tables' if failed
               else 'held_original_tables' if held else 'pending_original_tables'] += 1
        counts['adopted_original_tables'] += int(bool(adopted))
    result = {**counts, 'as_of': datetime.now(timezone.utc).isoformat(),
              'scope': 'Distinct original task_id values in the retained journal; pilot families excluded. Not reconciled whole-master coverage.'}
    if include_identities:
        result['completed_original_task_ids'] = sorted(row[0] for row in rows if row[1])
        result['adopted_original_task_ids'] = sorted(row[0] for row in rows if row[4])
    return result
