"""Join FCC terminal metadata selectors to content-verified frozen manifests."""
import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
from tempfile import NamedTemporaryFile

REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
PREFIX = 'snapshots/first-2025-12/row_50/api-pages/'
SELECTOR = re.compile(r'(0|[1-9][0-9]*)/terminal/(response|metadata_identity)')


FAMILY = 'row-50-fcc-terminal'
SCHEMA_SUFFIX = '-fcc-terminal-object-schema-v1'
BINDINGS_FILE = 'fcc-terminal-bindings.jsonl'
MANIFEST_PATH = re.compile(re.escape(PREFIX) + r'[a-z0-9]+-[a-z0-9]+\.json')
FIELDS = {
    'response': {'bytes', 'content_encoding', 'ended_utc', 'headers', 'http_status', 'started_utc', 'status'},
    'metadata_identity': {'columns', 'dataset_id', 'rowsUpdatedAt'},
}


def load_bindings(work):
    """Only successfully bound identities may bypass the generic census reader."""
    source = work / BINDINGS_FILE
    if not source.exists():
        return {}
    bindings = {}
    with source.open(encoding='utf-8') as stream:
        for line in stream:
            binding = json.loads(line)
            if binding['state'] != 'terminal_metadata_bound':
                continue
            task = binding['table_id']
            if task in bindings:
                raise ValueError(f'Duplicate FCC terminal binding: {task}')
            bindings[task] = binding
    return bindings


def selector_for(table, asset, binding):
    """Verify the exact census occurrence, schema and artifact before any read."""
    match = SELECTOR.fullmatch(table.get('name') or '')
    if (not match or table.get('row') != 50 or table.get('format') != 'json'
            or table.get('archive_member') is not None or binding.get('source_row') != 50
            or asset.get('row') != 50 or asset.get('format') != 'json' or asset.get('role') != 'metadata'
            or binding.get('state') != 'terminal_metadata_bound'
            or binding.get('revision') != REV or not MANIFEST_PATH.fullmatch(binding.get('path') or '')
            or not re.fullmatch(r'[0-9a-f]{64}', binding.get('sha256') or '')
            or type(binding.get('size_bytes')) is not int or binding['size_bytes'] <= 0
            or type(binding.get('terminal_rows')) is not int or binding['terminal_rows'] < 0
            or not isinstance(binding.get('partition_id'), str) or not binding['partition_id']
            or any(table.get(key) != binding.get(key) for key in ('table_id', 'asset_id', 'schema_id'))
            or (asset.get('asset_id'), asset.get('evidence_reference'), asset.get('sha256'), asset.get('size_bytes'))
                != (binding.get('asset_id'), binding['path'], binding['sha256'], binding['size_bytes'])):
        raise ValueError(f'FCC terminal census/artifact binding mismatch: {table.get("table_id")}')
    index, role = match.groups()
    if (role != binding.get('metadata_role') or
            binding.get('json_pointer') != f'/partitions/{index}/terminal/{role}'):
        raise ValueError(f'FCC terminal selector binding mismatch: {table["table_id"]}')
    return ['partitions', int(index), 'terminal', role]


@lru_cache(maxsize=5)
def terminal_shapes(path, digest):
    """Cache just shape evidence from the already verified cache artifact.

    The exact reader still projects from and verifies the complete retained
    artifact. Never use json.load's reconstructed values as output.
    """
    with path.open(encoding='utf-8') as stream:
        manifest = json.load(stream)
    return tuple((partition['id'], partition['terminal']['rows'], {
        role: tuple(value) for role in FIELDS
        if isinstance(value := partition['terminal'].get(role), dict)
    }) for partition in manifest['partitions'])


def physical_fields(path, binding, selector):
    partition, rows, objects = terminal_shapes(path, binding['sha256'])[selector[1]]
    names = objects.get(selector[-1], ())
    if (partition != binding['partition_id'] or type(rows) is not int
            or rows != binding['terminal_rows'] or set(names) != FIELDS[selector[-1]]):
        raise ValueError(f'FCC terminal object binding mismatch: {binding["table_id"]}')
    return [dict(field_id=f'{binding["table_id"]}-fcc-terminal-{name}',
                 native_name=name, native_position=position, native_path=[name])
            for position, name in enumerate(names, 1)]


def describe(table, asset, schema, binding, store):
    """One native row per collector metadata object, never an observation."""
    selector = selector_for(table, asset, binding)
    task = table['table_id']
    if schema.get('schema_id') != table['schema_id']:
        raise ValueError(f'FCC terminal frozen schema identity mismatch: {task}')
    source, digest, size = binding['path'], binding['sha256'], binding['size_bytes']
    path = store.file(source, revision=REV, sha256=digest, size_bytes=size)
    fields = physical_fields(path, binding, selector)
    gaps = ['Collector terminal metadata; not an FCC broadband observation or a publisher original']
    provenance = dict(census_asset=asset, census_table_id=task,
        retained_source_reference=source, preservation_path=source, retained_sha256=digest,
        retained_size_bytes=size, source_role=asset['role'], logical_original=asset.get('logical_original'),
        upstream_lineage_status='incomplete', upstream_lineage_gaps=gaps)
    return dict(source_row=50, source_occurrence_id=asset['asset_id'], table_id=task,
        schema_id=task + SCHEMA_SUFFIX, fields=fields,
        artifact=dict(asset_id=asset['asset_id'], path=str(path), source_path=source, sha256=digest,
            identity_basis='verified_sha256', verification=store.cache.verification(path)),
        reader=dict(format='json_object', encoding='utf-8', json_path=selector,
            max_document_characters=size),
        native_table=dict(kind='json_container', name=table['name'], json_pointer=binding['json_pointer']),
        lineage=dict(level='direct_record_field'),
        metadata=dict(census_table=table, fcc_terminal_binding=binding, census_schema=schema,
            source_role=asset['role'], logical_original=asset.get('logical_original'),
            source_provenance=provenance, upstream_lineage_status='incomplete',
            upstream_lineage_gaps=gaps, release_eligible=False, private_input_review_pending=True))


def bind(repo, work):
    counts = Counter()
    with sqlite3.connect((work / 'inputs/catalog.sqlite3').as_uri() + '?mode=ro', uri=True) as db:
        @lru_cache(maxsize=32)
        def manifest(asset_id):
            (payload,) = db.execute("SELECT payload FROM records WHERE catalog='assets' AND source_row=50 AND identity=?", (asset_id,)).fetchone()
            a = json.loads(payload)
            path = a['evidence_reference']
            if not MANIFEST_PATH.fullmatch(path):
                raise ValueError('Unexpected manifest path')
            blob = subprocess.check_output(['git', '-C', str(repo), 'show', f'{REV}:{path}'])
            if len(blob) != a['size_bytes'] or hashlib.sha256(blob).hexdigest() != a['sha256']:
                raise ValueError('Frozen manifest differs from catalog bytes')
            return path, a['sha256'], a['size_bytes'], json.loads(blob)

        with NamedTemporaryFile(mode='w', encoding='utf8', dir=work, delete=False) as out:
            temp = Path(out.name)
            try:
                with (work / 'remaining-table-work.jsonl').open() as candidates:
                    for line in candidates:
                        row = json.loads(line)
                        match = SELECTOR.fullmatch(row.get('name') or '')
                        if row['source_row'] != 50 or not match:
                            continue
                        index, key = match.groups()
                        ref = {k: row[k] for k in ('table_id', 'asset_id', 'schema_id', 'source_row')}
                        try:
                            path, digest, size, value = manifest(row['asset_id'])
                            partition = value['partitions'][int(index)]
                            terminal = partition['terminal']
                            metadata = terminal[key]
                            expected_keys = FIELDS[key]
                            if (not isinstance(metadata, dict) or set(metadata) != expected_keys
                                    or type(terminal['rows']) is not int or terminal['rows'] < 0):
                                raise ValueError('Unexpected terminal metadata structure')
                            ref.update(state='terminal_metadata_bound', revision=REV, path=path,
                                       sha256=digest, size_bytes=size, partition_id=partition['id'],
                                       json_pointer=f'/partitions/{index}/terminal/{key}', terminal_rows=terminal['rows'], metadata_role=key)
                        except (KeyError, IndexError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
                            ref.update(state='unresolved', reason=str(exc))
                        counts[ref['state']] += 1
                        out.write(json.dumps(ref, sort_keys=True) + '\n')
                out.flush()
                temp.replace(work / BINDINGS_FILE)
            finally:
                temp.unlink(missing_ok=True)
    return dict(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo', type=Path)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    print(json.dumps(bind(args.repo.resolve(), args.work.resolve())))
