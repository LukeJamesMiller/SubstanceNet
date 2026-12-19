"""Reconcile immutable conversion outputs with frozen native table identities.

This is a private packaging worklist, not release coverage or payload validation.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3

from substancenet_master_ddl_inventory import SCOPE as FBI_DDL_SCOPE
from substancenet_master_fcc_terminal import SCHEMA_SUFFIX as FCC_TERMINAL_SCHEMA_SUFFIX
from substancenet_master_parallel import private_output_mount
from substancenet_master_outcomes import (associate_existing_output, original_task_counts,
                                         verify_original_outcomes)


EXPANDED_SCHEMA_SUFFIXES = {
    1: {'-historical-unpivot-schema-v1'},
    50: {FCC_TERMINAL_SCHEMA_SUFFIX, '-fcc-pages-v1', '-fcc-sidecar-v1'},
    55: {'-commuting-unpivot-schema-v1', '-physical-worksheet-v1'},
}


def matches_schema(desc, table, source, schema):
    if source in (5, 11, 36) and desc['schema_id'] == table + '-profile-v1':
        from substancenet_master_profiles import BINDINGS, selects
        original = desc.get('metadata', {}).get('census_table', {})
        binding = BINDINGS.get(table)
        return (binding is not None and binding.row == source and binding.schema_id == schema
                and original.get('table_id') == table and selects(original)
                and desc.get('source_occurrence_id') == binding.asset_id
                and desc.get('artifact', {}).get('sha256') == binding.sha256)
    if desc['schema_id'] == schema:
        return True
    original = desc.get('metadata', {}).get('census_table', {})
    return (original.get('table_id') == table
            and original.get('schema_id') == schema
            and desc['schema_id'] in {table + suffix for suffix in EXPANDED_SCHEMA_SUFFIXES.get(source, ())})


# Only the /inputs object projected from ASR validation sidecars, not the
# arrest records or other JSON tables. Bind the exact census asset and path.
_FBI_CHECKS_REFERENCES = """
    SELECT t.identity,t.asset_id,t.schema_id,json_extract(a.payload,'$.evidence_reference')
    FROM records t INDEXED BY records_source
    JOIN records a INDEXED BY records_identity ON a.catalog='assets' AND a.identity=t.asset_id
    WHERE t.catalog='tables' AND t.source_row=46 AND a.source_row=46
      AND json_extract(t.payload,'$.schema_complete')=0
      AND json_extract(t.payload,'$.format')='json'
      AND json_extract(t.payload,'$.name')='inputs'
      AND json_extract(a.payload,'$.native_structure.role')='metadata'
      AND json_extract(a.payload,'$.logical_original')=0
      AND json_extract(a.payload,'$.evidence_reference') GLOB
          'snapshots/first-2025-12/row_46/arrest-*/*/checks.json'
      AND json_extract(t.payload,'$.evidence[0]')=json_extract(a.payload,'$.evidence_reference')
"""


# The frozen POS manifests and CSV profiles describe other files; any row
# counts and fields in them are not POS observations in the JSON document.
_CMS_POS_REFERENCES = """
    SELECT t.identity,t.asset_id,t.schema_id,json_extract(a.payload,'$.path')
    FROM records t INDEXED BY records_source
    JOIN records a INDEXED BY records_identity ON a.catalog='assets' AND a.identity=t.asset_id
    WHERE t.catalog='tables' AND t.source_row=29 AND a.source_row=29
      AND json_extract(t.payload,'$.format')='json'
      AND json_extract(t.payload,'$.profile_method')='retained metadata'
      AND json_extract(t.payload,'$.schema_complete')=0
      AND json_extract(a.payload,'$.role')='metadata'
      AND json_extract(a.payload,'$.path')=json_extract(t.payload,'$.name')
      AND (
          json_extract(a.payload,'$.path') GLOB 'native-originals/*.csv.profile.json'
          OR json_extract(a.payload,'$.path') GLOB 'address-tables/*/manifest.json'
          OR json_extract(a.payload,'$.path') GLOB 'private-production/*/row_29/address-tables/*/manifest.json'
          OR json_extract(a.payload,'$.path') GLOB 'private-production/*/row29/*/manifest.json'
      )
"""


# Exact audit of the 38 failed HUD JSON census fragments; the receipt stays
# private. Pin the whole receipt, including digests established by restoration
# evidence where the frozen census has no asset hash. Never match by filename.
_HUD_REFERENCE_EVIDENCE = 'hud-row43-json-reference-evidence.jsonl'
_HUD_REFERENCE_SHA256 = '8090de1c4946467c3ffa4f6f9c6c8cc7e5df3fcc41f3ec9eaf4fe94237531475'
_HUD_REFERENCE_REVISION = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'


def _hud_references(work, catalog, known):
    evidence = work / _HUD_REFERENCE_EVIDENCE
    if not evidence.exists():
        return {}
    raw = evidence.read_bytes()
    if hashlib.sha256(raw).hexdigest() != _HUD_REFERENCE_SHA256:
        raise ValueError(f'Unexpected frozen HUD reference evidence: {evidence.name}')
    inventory = json.loads((work / 'inputs/input_inventory.json').read_text(encoding='utf8'))
    if inventory.get('evidence_revision') != _HUD_REFERENCE_REVISION:
        raise ValueError('HUD reference evidence belongs to a different frozen census revision')

    bindings = {}
    for line in raw.splitlines():
        item = json.loads(line)
        identity, asset, schema = item['table_id'], item['asset_id'], item['schema_id']
        path = item['evidence_reference']
        container = item['container']
        pointer = '' if container == 'object metadata' else '/' + container
        rows = catalog.execute("""
            SELECT t.payload, a.payload
            FROM records t JOIN records a ON a.catalog='assets' AND a.identity=t.asset_id
            WHERE t.catalog='tables' AND t.identity=? AND t.source_row=43 AND a.source_row=43
        """, (identity,)).fetchall()
        if (len(rows) != 1 or known.get(identity) != (43, asset, schema)
                or item['source_row'] != 43 or item['revision'] != _HUD_REFERENCE_REVISION
                or item['pointer'] != pointer
                or item['task_id'] != identity or item['evidence'] != path
                or item['state'] != 'non_data_reference' or item['release_ready'] is not False
                or identity in bindings):
            raise ValueError(f'Invalid frozen HUD reference binding: {identity}')
        table, artifact = map(json.loads, rows[0])
        if (table.get('format') != 'json' or artifact.get('format') != 'json'
                or table.get('json_container') != container or path not in table.get('evidence', [])
                or table.get('row_count') != item['row_count']
                or artifact.get('evidence_reference') != path
                or artifact.get('size_bytes') != item['size_bytes']
                or artifact.get('sha256') not in (None, item['sha256'])):
            raise ValueError(f'HUD reference evidence differs from frozen catalog: {identity}')
        bindings[identity] = {key: item[key] for key in (
            'table_id', 'asset_id', 'schema_id', 'source_row', 'state', 'container',
            'evidence', 'pointer', 'revision', 'sha256', 'size_bytes', 'row_count',
            'reason', 'release_disposition', 'release_ready',
        )}
        bindings[identity]['binding_evidence'] = evidence.name
    return bindings


# Exact row-56 failed JSON fragments only. The audit verifies the frozen bytes
# (including exact private restoration receipts) and all 48 Parquet siblings.
_LEHD_REFERENCE_EVIDENCE = 'lehd-row56-json-reference-evidence.jsonl'
_LEHD_REFERENCE_SHA256 = '27de059e876d517c0976d37b0daa07795497be34581560176855ddb5f1c3ee39'
_LEHD_REFERENCE_REVISION = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'


def _lehd_references(work, catalog, known):
    evidence = work / _LEHD_REFERENCE_EVIDENCE
    if not evidence.exists():
        return {}
    raw = evidence.read_bytes()
    if hashlib.sha256(raw).hexdigest() != _LEHD_REFERENCE_SHA256:
        raise ValueError(f'Unexpected frozen LEHD reference evidence: {evidence.name}')
    inventory = json.loads((work / 'inputs/input_inventory.json').read_text(encoding='utf8'))
    if inventory.get('evidence_revision') != _LEHD_REFERENCE_REVISION:
        raise ValueError('LEHD reference evidence belongs to a different frozen census revision')

    bindings = {}
    for line in raw.splitlines():
        item = json.loads(line)
        identity, asset, schema = item['table_id'], item['asset_id'], item['schema_id']
        rows = catalog.execute("""
            SELECT t.payload, a.payload
            FROM records t JOIN records a ON a.catalog='assets' AND a.identity=t.asset_id
            WHERE t.catalog='tables' AND t.identity=? AND t.source_row=56 AND a.source_row=56
        """, (identity,)).fetchall()
        container = item['container']
        pointers = {'object metadata': '', 'fields': '/fields', 'advertised_years': '/advertised_years'}
        if (len(rows) != 1 or known.get(identity) != (56, asset, schema) or identity in bindings
                or item['source_row'] != 56 or item['revision'] != _LEHD_REFERENCE_REVISION
                or container not in pointers or item['pointer'] != pointers[container]
                or item['state'] != 'non_data_reference' or item['release_ready'] is not False
                or item['release_disposition'] != 'private_review'):
            raise ValueError(f'Invalid frozen LEHD reference binding: {identity}')
        table, artifact = map(json.loads, rows[0])
        route = item['restoration']['kind']
        if (table.get('format') != 'json' or artifact.get('format') != 'json'
                or table.get('json_container') != container or table.get('name') != container
                or item['evidence'] != artifact.get('evidence_reference')
                or item['evidence'] not in table.get('evidence', [])
                or table.get('row_count') != item['row_count']
                or artifact.get('size_bytes') != item['size_bytes']
                or not ((route == 'git' and artifact.get('sha256') == item['sha256'])
                        or (route == 'restoration_receipt' and artifact.get('sha256') is None
                            and item['evidence'].startswith('private-production/')))):
            raise ValueError(f'LEHD reference evidence differs from frozen catalog: {identity}')
        bindings[identity] = dict(item, binding_evidence=evidence.name)
    return bindings


# This private audit covers only the 26 failed row-02 root metadata fragments.
# Do not infer a reference from a filename or from the synthetic selector alone.
_POPULATION_JSON_REFERENCE_EVIDENCE = 'population-row02-json-reference-evidence.jsonl'
_POPULATION_JSON_REFERENCE_SHA256 = '1ae80fa7987801d03c66e7d164f8a143132b5a9c2b95ff7752fc1065d4ee4ba4'
_POPULATION_JSON_REFERENCE_REVISION = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'


def _population_json_references(work, catalog, known):
    evidence = work / _POPULATION_JSON_REFERENCE_EVIDENCE
    if not evidence.is_file():
        return {}
    raw = evidence.read_bytes()
    if hashlib.sha256(raw).hexdigest() != _POPULATION_JSON_REFERENCE_SHA256:
        raise ValueError('Unexpected frozen population JSON reference evidence digest')
    inventory = json.loads((work / 'inputs/input_inventory.json').read_text(encoding='utf8'))
    if inventory.get('evidence_revision') != _POPULATION_JSON_REFERENCE_REVISION:
        raise ValueError('Population JSON reference evidence belongs to a different census revision')

    bindings = {}
    for line in raw.splitlines():
        item = json.loads(line)
        identity, asset, schema = (item[k] for k in ('table_id', 'asset_id', 'schema_id'))
        path = item['evidence']
        rows = catalog.execute("""
            SELECT t.payload, a.payload
            FROM records t INDEXED BY records_identity
            JOIN records a INDEXED BY records_identity ON a.catalog='assets' AND a.identity=t.asset_id
            WHERE t.catalog='tables' AND t.identity=? AND t.source_row=2 AND a.source_row=2
        """, (identity,)).fetchall()
        if len(rows) != 1 or known.get(identity) != (2, asset, schema) or identity in bindings:
            raise ValueError(f'Invalid frozen population JSON reference identity: {identity}')
        table, artifact = map(json.loads, rows[0])
        route = item['restoration']
        if (table.get('name') != 'object metadata' or table.get('json_container') != 'object metadata'
                or table.get('format') != 'json' or artifact.get('format') != 'json'
                or table.get('row_count') != item['row_count'] or path not in table.get('evidence', [])
                or artifact.get('logical_original') is not False or artifact.get('evidence_reference') != path
                or artifact.get('size_bytes') != item['size_bytes']
                or not ((route['kind'] == 'git' and artifact.get('sha256') == item['sha256'])
                        or (route['kind'] == 'restoration_receipt' and artifact.get('sha256') is None
                            and path.startswith('private-production/')))):
            raise ValueError(f'Population JSON reference differs from frozen catalog: {identity}')
        bindings[identity] = dict(item, binding_evidence=evidence.name)
    return bindings


def _cms_json_references(work, catalog, known):
    evidence = work / 'cms-row29-json-reference-evidence.jsonl'
    if not evidence.is_file():
        return {}
    raw = evidence.read_bytes()
    if hashlib.sha256(raw).hexdigest() != '8261bd5245801f07a7c9932f6e8136ce2b65432ddfb25ed395c33b3c076f8ac8':
        raise ValueError('Unexpected CMS JSON reference evidence digest')
    revision = json.loads((work / 'inputs/input_inventory.json').read_text())['evidence_revision']
    result = {}
    journal = sqlite3.connect((work / 'parallel_batches.sqlite3').as_uri() + '?mode=ro', uri=True)
    try:
        for line in raw.splitlines():
            item = json.loads(line)
            identity, asset, schema = (item[k] for k in ('table_id', 'asset_id', 'schema_id'))
            if (known.get(identity) != (29, asset, schema) or identity in result
                    or item['revision'] != revision or item['task_id'] != identity):
                raise ValueError(f'Invalid CMS JSON reference identity: {identity}')
            row = journal.execute('SELECT family, state, updated_utc FROM jobs WHERE task_id=?', (identity,)).fetchone()
            if row and row[1] == 'validated':
                continue
            if row != ('row-29-json', 'failed', item['journal_updated_utc']):
                raise ValueError(f'CMS JSON reference journal changed: {identity}')
            table, artifact = (json.loads(catalog.execute(
                'SELECT payload FROM records WHERE catalog=? AND identity=?', (kind, key)).fetchone()[0])
                for kind, key in (('tables', identity), ('assets', asset)))
            if (table['name'] != item['container'] or table['row_count'] != item['row_count']
                    or artifact['path'] != item['asset_path']
                    or artifact['evidence_reference'] != item['evidence']):
                raise ValueError(f'CMS JSON reference catalog differs: {identity}')
            result[identity] = dict(item, census_schema_id=schema, binding_evidence=evidence.name)
    finally:
        journal.close()
    return result


# Exact ZIP-member audit, not an archive or filename exclusion. This receipt
# records local derivation input checksums, not the original vintage metadata
# required unchanged (with acknowledgment) by Q-022 for any distribution.
_FHWA_HASH_REFERENCES = 'fhwa-row59-input-hash-reference-evidence.jsonl'
_FHWA_HASH_SHA256 = '935c3d2bb8e824b111f86e07da034d4dd64bd3c495b7daf5aed8cbae65af0a7d'
_FHWA_HASH_REVISION = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
_FHWA_HASH_COUNT = 70


def _fhwa_hash_references(work, catalog, known):
    evidence = work / _FHWA_HASH_REFERENCES
    if not evidence.is_file():
        return {}
    raw = evidence.read_bytes()
    if hashlib.sha256(raw).hexdigest() != _FHWA_HASH_SHA256:
        raise ValueError('Unexpected frozen FHWA input hash reference evidence digest')
    revision = json.loads((work / 'inputs/input_inventory.json').read_text(encoding='utf8'))['evidence_revision']
    if revision != _FHWA_HASH_REVISION:
        raise ValueError('FHWA input hash evidence belongs to a different frozen census revision')

    bindings = {}
    for line in raw.splitlines():
        item = json.loads(line)
        identity, asset, schema = (item[k] for k in ('table_id', 'asset_id', 'schema_id'))
        path = item['evidence']
        member = item['archive_member']
        sibling = item['observation_table_id']
        rows = catalog.execute("""
            SELECT t.payload, a.payload, s.payload
            FROM records t
            JOIN records a ON a.catalog='assets' AND a.identity=t.asset_id AND a.source_row=59
            JOIN records s ON s.catalog='tables' AND s.identity=? AND s.asset_id=a.identity AND s.source_row=59
            WHERE t.catalog='tables' AND t.identity=? AND t.source_row=59
        """, (sibling, identity)).fetchall()
        if (len(rows) != 1 or known.get(identity) != (59, asset, schema)
                or identity in bindings or identity == sibling or member != 'input-hashes.json'):
            raise ValueError(f'Invalid frozen FHWA input hash reference identity: {identity}')
        table, archive, observation = map(json.loads, rows[0])
        if (table.get('archive_member') != member or table.get('name') != member
                or table.get('format') != 'zip' or table.get('evidence') != [path]
                or table.get('row_count') != 1
                or table.get('member_uncompressed_size_bytes') != item['member_size_bytes']
                or archive.get('format') != 'zip' or archive.get('evidence_reference') != path
                or archive.get('sha256') != item['archive_sha256']
                or archive.get('size_bytes') != item['archive_size_bytes']
                or observation.get('format') != 'zip' or observation.get('evidence') != [path]
                or observation.get('archive_member') != 'native-segments.csv'):
            raise ValueError(f'FHWA input hash evidence differs from frozen catalog: {identity}')
        bindings[identity] = dict(item, source_row=59, state='non_data_reference',
            reference_kind='transformation_input_receipt', selector=member, revision=revision,
            binding_evidence=evidence.name, release_ready=False, release_disposition='private_review',
            reason='Historical FHWA derivative input-page checksum inventory, not observations',
            owner_ruling='Q-022')
    if len(bindings) != _FHWA_HASH_COUNT:
        raise ValueError('Incomplete frozen FHWA input hash reference cohort')
    return bindings


# Exact existing DDL binding receipt from the frozen census. The package under
# release/provenance/fbi-ddl indexes these declarations by table and field;
# neither the binding nor that package is an observation output.
_FBI_DDL_BINDINGS = 'ddl-catalog-bindings.jsonl'
_FBI_DDL_SHA256 = 'df1369de6af4766b7308ddd291a34e658bd6ff9e5a68198109e0b7b49ff823cb'
_FBI_DDL_REVISION = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'


def _fbi_ddl_references(work, known):
    evidence = work / _FBI_DDL_BINDINGS
    if not evidence.is_file():
        return {}
    inventory = json.loads((work / 'inputs/input_inventory.json').read_text(encoding='utf8'))
    if inventory.get('evidence_revision') != _FBI_DDL_REVISION:
        raise ValueError('FBI DDL reference evidence belongs to a different frozen census revision')
    raw = evidence.read_bytes()
    if hashlib.sha256(raw).hexdigest() != _FBI_DDL_SHA256:
        raise ValueError(f'Unexpected frozen FBI DDL reference evidence: {evidence.name}')

    bindings = {}
    for line in raw.splitlines():
        item = json.loads(line)
        identity, asset, schema = item['table_id'], item['asset_id'], item['schema_id']
        member, selector = item['archive_member'], item['selector']
        if (known.get(identity) != (46, asset, schema) or identity in bindings
                or item['source_row'] != 46 or item['state'] != 'catalog_bound'
                or item['disposition'] != 'schema_reference' or item['scope'] != FBI_DDL_SCOPE
                or member.rsplit('/', 1)[-1] != 'postgres_setup.sql'
                or not selector.startswith(member + '#') or selector == member + '#'):
            raise ValueError(f'Invalid frozen FBI DDL reference binding: {identity}')
        bindings[identity] = dict(
            table_id=identity, asset_id=asset, schema_id=schema, source_row=46,
            state='non_data_reference', reference_kind='schema_reference',
            archive_member=member, selector=selector, artifact=item['artifact'],
            evidence=evidence.name, revision=_FBI_DDL_REVISION, reason=FBI_DDL_SCOPE,
            release_ready=False, release_disposition='private_review')
    return bindings


def _validated_outputs(work, bindings):
    # Canonical receipts may be newer than the reconciliation inventory.
    journal = work / 'parallel_batches.sqlite3'
    if not bindings or not journal.is_file():
        return set()
    tasks = tuple(bindings)
    found = set()
    connection = sqlite3.connect(journal.as_uri() + '?mode=ro', uri=True)
    try:
        # Keep below even the default SQLite variable limit for the DDL cohort.
        for start in range(0, len(tasks), 900):
            chunk = tasks[start:start + 900]
            placeholders = ','.join('?' for _ in chunk)
            found.update(task for task, in connection.execute(f"""
                SELECT task_id FROM jobs WHERE task_id IN ({placeholders}) AND state='validated'
                  AND family NOT LIKE '%-private-pilot'
            """, chunk))
        return found
    finally:
        connection.close()


def reconcile(work, roots=(), *, references_only=False):
    work = Path(work).resolve()
    overflow = private_output_mount(work) if not roots and not references_only else None
    selected = set()
    for root in roots:
        path = Path(root)
        if (path.is_absolute() or '..' in path.parts or not path.parts
                or not (work / path).resolve().is_relative_to(work)):
            raise ValueError("Output roots must remain inside the established work directory")
        resolved = (work / path).resolve()
        if not (resolved / 'tables').is_dir():
            raise ValueError("Explicit output root has no tables directory: " + root)
        selected.add(resolved)
    catalog = sqlite3.connect((work / 'inputs/catalog.sqlite3').as_uri() + '?mode=ro', uri=True)
    try:
        known = {row[0]: row[1:] for row in catalog.execute(
            "SELECT identity, source_row, asset_id, schema_id FROM records WHERE catalog='tables'")}
        hud_references = _hud_references(work, catalog, known)
        lehd_references = _lehd_references(work, catalog, known)
        cms_json_references = _cms_json_references(work, catalog, known)
        population_json_references = _population_json_references(work, catalog, known)
        fhwa_hash_references = _fhwa_hash_references(work, catalog, known)
        cms_pos_references = {identity: (asset, schema, path)
                              for identity, asset, schema, path in catalog.execute(_CMS_POS_REFERENCES)
                              if known.get(identity) == (29, asset, schema)}
    finally:
        catalog.close()
    if references_only and (roots or not (work / 'output-reconciliation.jsonl').is_file()):
        raise ValueError('Reference refresh requires an existing inventory and no output roots')
    if not known:
        raise ValueError('Empty frozen table inventory')
    fbi_ddl_references = _fbi_ddl_references(work, known)
    validated_references = _validated_outputs(
        work, hud_references.keys() | lehd_references.keys() | cms_json_references.keys()
        | population_json_references.keys() | cms_pos_references.keys() | fbi_ddl_references.keys()
        | fhwa_hash_references.keys())
    seen = set()
    stats = Counter()
    output = work / 'output-reconciliation.jsonl'
    pending = output.with_suffix('.tmp')
    with pending.open('w', encoding='utf8') as stream:
        def emit(**record):
            stats[record['state']] += 1
            stream.write(json.dumps(record, sort_keys=True) + '\n')

        if (roots or references_only) and output.exists():
            with output.open(encoding='utf8') as previous:
                for line in previous:
                    record = json.loads(line)
                    if (record['state'] in {'no_matching_output', 'non_data_reference', 'archive_metadata_reference', 'request_metadata_reference', 'variable_dictionary_reference'}
                            or any((work / record['manifest']).resolve().is_relative_to(root) for root in selected)):
                        continue
                    emit(**record)
                    if record['state'] == 'candidate':
                        seen.add(record['table_id'])
        if not roots and not references_only:
            selected = {path for path in work.iterdir() if path.is_dir() and (path / 'tables').is_dir()}
            private = work / 'private-staging'
            if private.is_dir():
                selected.update(path for path in private.iterdir() if path.is_dir() and (path / 'tables').is_dir())
            if overflow is not None:
                selected.update(path for path in overflow.glob('*-batch') if (path / 'tables').is_dir())
        for root in sorted(selected):
            if not root.resolve().is_relative_to(work):
                raise ValueError('Output directory symlink escapes the work directory')
            if not root.is_dir() or not (root / 'tables').is_dir():
                continue
            for manifest in (root / 'tables').glob('*/*/TABLE.json'):
                info = {'manifest': str(manifest.relative_to(work))}
                try:
                    if not manifest.resolve().is_relative_to(root.resolve()):
                        raise ValueError('Manifest symlink escapes output root')
                    meta = json.loads(manifest.read_text(encoding='utf8'))
                    desc = meta['descriptor']
                    table = info['table_id'] = desc['table_id']
                    if table not in known:
                        emit(**info, state='outside_catalog_identity')
                        continue
                    source, asset, schema = known[table]
                    if ((desc['source_row'], desc['artifact']['asset_id']) != (source, asset)
                            or not matches_schema(desc, table, source, schema)):
                        raise ValueError('source/asset/schema binding differs from catalog')
                    files = meta['data_files']
                    if not files:
                        raise ValueError('missing data files')
                    for item in files:
                        relative = item.get('relative_path')
                        target = (root / relative).resolve() if relative else Path(item['external_path'])
                        if relative and not target.is_relative_to(root.resolve()):
                            raise ValueError('data path escapes output root')
                        if not target.is_file() or target.stat().st_size != item['size']:
                            raise ValueError('missing or truncated data file')
                    private = (root.is_relative_to(work / 'private-staging')
                               or desc.get('metadata', {}).get('private_input_review_pending', False))
                    emit(**info, state='candidate', source_row=source, output_root=str(root.relative_to(work)),
                         census_schema_id=schema, output_schema_id=desc['schema_id'], disposition=meta['disposition'],
                         fingerprint=meta['build_fingerprint'], rows=meta['row_count'],
                         physical_status='retained_output_candidate', provenance_status='not_reconciled',
                         lineage_gaps=meta.get('lineage_gaps', []),
                         release_disposition='private' if private else 'pending_package_review', release_ready=False)
                    seen.add(table)
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    emit(**info, state='unresolved_output', reason=str(exc))
        references = set()
        evidence = work / 'fbi-archive-reference-evidence.jsonl'
        if evidence.is_file():
            with evidence.open(encoding='utf8') as records:
                for line in records:
                    item = json.loads(line)
                    table = item['table']
                    identity = table['table_id']
                    if (item['disposition'] != 'archive_metadata_reference'
                            or known.get(identity) != (46, table['asset_id'], table['schema_id'])
                            or identity in references):
                        raise ValueError(f'Invalid archive reference binding: {identity}')
                    references.add(identity)
                    if identity not in seen:
                        emit(table_id=identity, source_row=46, state='archive_metadata_reference',
                             evidence=evidence.name)
        catalog = sqlite3.connect((work / 'inputs/catalog.sqlite3').as_uri() + '?mode=ro', uri=True)
        try:
            for identity, asset, schema, path in catalog.execute(_FBI_CHECKS_REFERENCES):
                if identity in seen or identity in references or known.get(identity) != (46, asset, schema):
                    continue
                references.add(identity)
                emit(table_id=identity, asset_id=asset, schema_id=schema, source_row=46,
                     state='non_data_reference', evidence=path, pointer='/inputs',
                     reason='ASR validation sidecar input inventory, not FBI observations')
        finally:
            catalog.close()
        evidence = work / 'eviction-request-reference-evidence.jsonl'
        if evidence.is_file():
            with evidence.open(encoding='utf8') as records:
                for line in records:
                    item = json.loads(line)
                    table = item['table']
                    identity = table['table_id']
                    if (item['disposition'] != 'request_metadata_reference'
                            or item['revision'] != '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
                            or item['pointer'] != '/request'
                            or item['release_disposition'] != 'private_review'
                            or known.get(identity) != (45, table['asset_id'], table['schema_id'])
                            or identity in references or identity in seen):
                        raise ValueError(f'Invalid private request reference binding: {identity}')
                    references.add(identity)
                    emit(table_id=identity, source_row=45, state='request_metadata_reference',
                         release_disposition='private_review', evidence=evidence.name)
        catalog = sqlite3.connect((work / 'inputs/catalog.sqlite3').as_uri() + '?mode=ro', uri=True)
        try:
            for identity, asset, payload in catalog.execute(
                    "SELECT identity, asset_id, payload FROM records WHERE catalog='tables' AND source_row=45"):
                paths = json.loads(payload).get('evidence', [])
                canonical = identity.rsplit('-', 1)[0]
                if (len(paths) != 1 or not paths[0].endswith('.variables.json')
                        or identity in seen or identity in references or canonical not in seen
                        or known.get(canonical, ())[:2] != (45, asset)):
                    continue
                references.add(identity)
                emit(table_id=identity, source_row=45, state='variable_dictionary_reference',
                     canonical_table_id=canonical, evidence=paths[0], release_disposition='private_review')
        finally:
            catalog.close()
        for identity, record in fbi_ddl_references.items():
            if identity in references:
                raise ValueError(f'Conflicting FBI DDL reference binding: {identity}')
            if identity not in seen and identity not in validated_references:
                emit(**record)
                references.add(identity)
        for identity, record in (hud_references | lehd_references | cms_json_references
                                 | fhwa_hash_references | population_json_references).items():
            # An accepted output is not replaced by a reference recommendation.
            if identity not in seen and identity not in references and identity not in validated_references:
                emit(**record)
                references.add(identity)
        for identity, (asset, schema, path) in cms_pos_references.items():
            if identity in seen or identity in references or identity in validated_references:
                continue
            references.add(identity)
            emit(table_id=identity, asset_id=asset, census_schema_id=schema, source_row=29,
                 state='non_data_reference', evidence=path, release_ready=False,
                 release_disposition='private_review', reason='POS manifest or CSV profile sidecar')
        for table in sorted(known.keys() - seen - references):
            emit(table_id=table, source_row=known[table][0], state='no_matching_output')
    pending.replace(output)
    return dict(stats, catalog_tables=len(known), tables_with_candidate=len(seen))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--root', action='append', default=[], help='Refresh a changed work-relative directory, including private-staging/<family>')
    parser.add_argument('--associate-family', help='Associate one retained output with this existing original job family')
    parser.add_argument('--references-only', action='store_true')
    parser.add_argument('--task-id')
    parser.add_argument('--manifest', help='TABLE.json path relative to the single --root')
    args = parser.parse_args()
    if args.associate_family:
        if args.references_only or len(args.root) != 1 or not args.task_id or not args.manifest:
            parser.error('Association requires one --root, --task-id and --manifest')
        result = associate_existing_output(args.work, family=args.associate_family, task_id=args.task_id,
                                           output_root=args.root[0], manifest=args.manifest)
    else:
        if args.task_id or args.manifest:
            parser.error('--task-id and --manifest require --associate-family')
        result = reconcile(args.work.resolve(), args.root, references_only=args.references_only)
    print(json.dumps(result, sort_keys=True))
