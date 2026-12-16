"""Read-only proofs for exact, pinned historical nonstandard outcomes."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from .historical_fixes import REVIEWED, _is_native, digest, selector
from .retained import FROZEN_REVISION, readonly

CATALOG = 'inputs/catalog.sqlite3'
RECONCILIATION = 'output-reconciliation.jsonl'
ENTRY = 'master-entrypoint.json'
DDL_ROOT = 'release/provenance/fbi-ddl'
DDL_INVENTORY = f'{DDL_ROOT}/inventory.json'
DDL_INVENTORY_SHA256 = 'feb96983339577164bc2e7c193405c66c148a7cceb99b064bed03dd953d35078'
HANDOFF = {'hud_json': 'hud-row43-json-reference-evidence.jsonl',
           'lehd_json': 'lehd-row56-json-reference-evidence.jsonl'}
EVIDENCE = {
    'lehd_namespaces': (ENTRY,),
    'fbi_ddl': (CATALOG, RECONCILIATION, DDL_INVENTORY,
                f'{DDL_ROOT}/tables.parquet', f'{DDL_ROOT}/fields.parquet'),
    **{k: (CATALOG, RECONCILIATION, name) for k, name in HANDOFF.items()},
}
KINDS = {'lehd_namespaces': 'verified_alternate_namespace', 'fbi_ddl': 'verified_schema_reference',
         'lehd_json': 'verified_reference_only', 'hud_json': 'mixed_reference_and_canonical'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def _reconciliation(work, bindings, selector_ids):
    seen = {}
    with (work/RECONCILIATION).open(encoding='utf8') as stream:
        for line in stream:
            row = json.loads(line)
            table = row.get('table_id')
            if table not in selector_ids:
                continue
            if table not in bindings:
                require(row.get('state') != 'non_data_reference', f'Protected native table classified as reference: {table}')
                continue
            expected = bindings[table]
            require(table not in seen and all(k in row and row[k] == v for k, v in expected.items())
                    and row.get('release_ready') is False and row.get('release_disposition') in ('private_review', 'pending_package_review'),
                    f'Canonical private reference differs or is ambiguous: {table}')
            seen[table] = row
    require(seen.keys() == bindings.keys(), 'Missing exact canonical private reference dispositions')
    return digest(seen)


def _bindings(work, kind, items):
    from substancenet_master_reconcile import _fbi_ddl_references, _hud_references, _lehd_references

    with readonly(work/CATALOG) as db:
        db.execute('BEGIN')
        known = {}
        for table, source, asset, schema in db.execute(
                "SELECT identity,source_row,asset_id,schema_id FROM records WHERE catalog='tables' AND source_row=?",
                (56 if kind == 'lehd_json' else 43 if kind == 'hud_json' else 46,)):
            if table in items:
                require(table not in known, f'Ambiguous original census identity: {table}')
                known[table] = (source, asset, schema)
        require(known.keys() == items.keys(), 'Missing exact original census identities')
        if kind == 'fbi_ddl':
            return _fbi_ddl_references(work, known)
        resolver = _hud_references if kind == 'hud_json' else _lehd_references
        return resolver(work, db, known)


def _inventory(work, items):
    from pyarrow.parquet import ParquetFile

    manifest_path = work/DDL_INVENTORY
    raw = manifest_path.read_bytes()
    require(sha256(raw).hexdigest() == DDL_INVENTORY_SHA256, 'Changed reviewed FBI inventory receipt')
    manifest = json.loads(raw)
    require(manifest['state'] == 'indexed_subset' and manifest['scope'] == 'DDL only; archive availability not checked',
            'FBI inventory must be schema-only')
    files = {row['path']: row for row in manifest['files']}
    names = ('provenance/fbi-ddl/tables.parquet', 'provenance/fbi-ddl/fields.parquet')
    require(len(manifest['files']) == len(files) == 2 and files.keys() == set(names), 'FBI inventory member set differs')
    common = {}
    for table, item in items.items():
        common[table] = {k: item[k] for k in ('table_id', 'asset_id', 'schema_id', 'archive_member', 'selector', 'source_row')}
        common[table].update(artifact_sha256=item['artifact']['sha256'], artifact_size_bytes=item['artifact']['size_bytes'])
    positions = set()
    counts = Counter()
    tables = set()
    for name in names:
        path = work/'release'/name
        member = files[name]
        require(path.resolve().is_relative_to((work/'release').resolve())
                and path.stat().st_size == member['size_bytes'] <= 16 * 1024 * 1024
                and sha256(path.read_bytes()).hexdigest() == member['sha256'], f'Changed FBI inventory member: {name}')
        with ParquetFile(path) as parquet:
            require(parquet.metadata.num_rows == member['records']
                    and (parquet.schema_arrow.metadata or {}).get(b'disposition') == b'schema_reference',
                    f'Member lacks exact schema-reference metadata: {name}')
            for batch in parquet.iter_batches(batch_size=8192):
                for row in batch.to_pylist():
                    table = row['table_id']
                    require(table in common and all(row.get(k) == v for k, v in common[table].items()),
                            f'FBI inventory row conflicts with its original binding: {table}')
                    if name == names[0]:
                        require(table not in tables and row['field_count'] == items[table]['field_count'],
                                f'FBI inventory table is duplicated or changed: {table}')
                        tables.add(table)
                    else:
                        field = row['native_position']
                        require(isinstance(field, int) and 1 <= field <= items[table]['field_count']
                                and row['census_position'] == field - 1 and (table, field) not in positions
                                and row['field_id'] and row['source_name'],
                                f'FBI inventory field is duplicated, missing or changed: {table}')
                        positions.add((table, field))
                        counts[table] += 1
    require(tables == items.keys() and all(counts[t] == item['field_count'] for t, item in items.items()),
            'FBI inventory does not cover every bound table and field')
    return {'inventory_sha256': sha256(raw).hexdigest(), 'members': files}


def _trace(work, items):
    from substancenet_master_sources import MasterSourceInterface

    interface = MasterSourceInterface(work/ENTRY)
    entry = interface.manifest
    require(entry['input_revision'] == FROZEN_REVISION and entry['private'] is True
            and entry['public_release_ready'] is False, 'Unexpected source map revision or access state')
    proofs = {}
    with readonly(interface.index_path) as db:
        db.execute('BEGIN')
        metadata = dict(db.execute("SELECT key,value FROM metadata WHERE key IN ('input_revision','generation')"))
        require(json.loads(metadata['generation']) == entry['generation']
                and json.loads(metadata['input_revision']) == FROZEN_REVISION, 'Source map index differs from entry point')
        for table, item in items.items():
            primary = db.execute('SELECT payload FROM tables WHERE table_id=?', (table,)).fetchall()
            alternate = db.execute('SELECT payload FROM alternate_namespaces WHERE table_id=?', (table,)).fetchall()
            require(len(primary) == len(alternate) == 1, f'Missing exact primary/alternate namespace pair: {table}')
            aliases = [json.loads(group[0][0]) for group in (primary, alternate)]
            pairs = {
                item['canonical_namespace']: (item['canonical_output_root'], item['canonical_manifest'],
                                              item['canonical_master_table_id'], item['canonical_ns_definition']),
                item['record_namespace']: ('vertical-aggregate', item['manifest'], item['master_table_id'],
                                           item['legacy_ns_definition']),
            }
            require({a['record_namespace'] for a in aliases} == pairs.keys() and len(pairs) == 2,
                    f'Wrong retained namespace pair: {table}')
            results = []
            for alias in aliases:
                namespace = alias['record_namespace']
                root, relative, master, definition = pairs[namespace]
                require(alias['table_id'] == table and alias['table_manifest'] == f'{root}/{relative}'
                        and alias['output_root'] == root and alias['master_table_id'] == master
                        and alias['row_count'] == item['rows'], f'Wrong retained namespace locator: {table}')
                record = f"snmr-v1:{namespace}:{alias['first_native_ordinal']}"
                trace = interface.trace(record, alias['first_field_id'])
                source = trace['source_document']
                native = trace['native_selector']
                require(trace['master_record_id'] == record and trace['master_table_id'] == master
                        and trace['source_occurrence_id'] == definition['source_occurrence_id']
                        and trace['source_row'] == source['source_row'] == 56
                        and trace['source_document_id'] == source['source_document_id'] == alias['source_document_id']
                        and source['census_asset_id'] == definition['artifact_id']
                        and trace['artifact']['sha256'] == source['artifact']['sha256'] == item['parquet_sha256']
                        and native['native_record_ordinal'] == alias['first_native_ordinal']
                        and native['native_table'] == alias['native_table']
                        and native['convention'] == definition['locator_convention']
                        and trace.get('transformation') == (definition['transformation'] if namespace == item['record_namespace'] else None),
                        f'Actual source trace differs from its reviewed lineage: {table}/{namespace}')
                results.append((alias, trace))
            proofs[table] = digest(results)
    require(MasterSourceInterface(work/ENTRY).manifest == entry, 'Source map generation changed during trace')
    return {'generation': entry['generation'], 'trace_sha256': digest(proofs),
            'source_index': str(interface.index_path.relative_to(work))}


def verify(work, kind, path):
    scopes = [s for s in REVIEWED.values() if s.kind == kind and kind in KINDS]
    require(len(scopes) == 1, 'Unknown or ambiguous historical proof kind')
    scope = scopes[0]
    ids, items = selector(path, scope)
    expected = {t for t in ids if not _is_native(scope, t)}
    if kind == 'lehd_namespaces':
        details = _trace(work, items)
    else:
        bindings = _bindings(work, kind, items)
        require(expected <= bindings.keys() and bindings.keys() <= items.keys(), 'Exact private binding cohort differs')
        if kind != 'hud_json':
            require(bindings.keys() == expected, 'Private binding cohort contains unexpected tables')
        details = {'reconciliation_sha256': _reconciliation(work, {t: bindings[t] for t in expected}, items)}
        if kind == 'fbi_ddl':
            details.update(_inventory(work, items))
    return dict(count=len(expected), ids_sha256=digest(sorted(expected)), **details)


def engine_main(work, request):
    print(json.dumps(verify(work, request['kind'], Path(request['selector']))))
