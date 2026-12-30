"""Write portable FBI DDL selector indexes, without asserting archive availability."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from substancenet_master_catalog import atomic_json


def package(work):
    root = work / 'release'
    dest = root / 'provenance/fbi-ddl'
    dest.mkdir(parents=True, exist_ok=True)
    if (dest / 'inventory.json').exists():
        raise ValueError('DDL index already finalized')
    evidence = json.loads((work / 'ddl-evidence-check.json').read_text())
    if evidence['state'] != 'catalog_evidence_verified':
        raise ValueError('Missing verified DDL evidence')
    common = [(k, pa.string()) for k in ('table_id', 'asset_id', 'schema_id', 'archive_member', 'selector', 'artifact_sha256')]
    common += [('source_row', pa.int32()), ('artifact_size_bytes', pa.int64())]
    layouts = [('tables', 'ddl-catalog-bindings', [('field_count', pa.int32())], 'binding_tables'),
               ('fields', 'ddl-field-references', [('field_id', pa.string()), ('source_name', pa.string()),
                 ('census_position', pa.int32()), ('native_position', pa.int32())], 'field_occurrences')]
    files, tables = [], {}
    with tempfile.TemporaryDirectory(dir=dest) as temp:
        for name, stem, specific, count_key in layouts:
            schema = pa.schema(common + specific, metadata={b'disposition': b'schema_reference'})
            tmp = Path(temp) / (name + '.parquet')
            count, pending, occurrences = 0, [], {}
            with pq.ParquetWriter(tmp, schema) as writer, (work / (stem + '.jsonl')).open() as source:
                for line in source:
                    ref = json.loads(line)
                    if ref['disposition'] != 'schema_reference' or ref['source_row'] != 46:
                        raise ValueError('Unexpected DDL reference')
                    ref.update(artifact_sha256=ref['artifact']['sha256'], artifact_size_bytes=ref['artifact']['size_bytes'])
                    identity = tuple(ref[k] for k, _ in common)
                    table = ref['table_id']
                    if name == 'tables':
                        if table in tables or ref['state'] != 'catalog_bound':
                            raise ValueError(f'Invalid binding {table}')
                        tables[table] = identity, ref['field_count']
                    else:
                        i = occurrences.get(table, 0)
                        if tables[table][0] != identity or ref['census_position'] != i or ref['native_position'] != i + 1:
                            raise ValueError(f'Invalid field selector {table}')
                        occurrences[table] = i + 1
                    pending.append({k: ref[k] for k in schema.names})
                    count += 1
                    if len(pending) == 8192:
                        writer.write_table(pa.Table.from_pylist(pending, schema=schema))
                        pending.clear()
                if pending:
                    writer.write_table(pa.Table.from_pylist(pending, schema=schema))
            if count != evidence[count_key] or pq.ParquetFile(tmp).metadata.num_rows != count:
                raise ValueError(f'DDL count mismatch for {name}')
            if name == 'fields' and any(occurrences.get(t, 0) != f for t, (_, f) in tables.items()):
                raise ValueError('DDL table field counts differ')
            with tmp.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            target = dest / tmp.name
            files.append(dict(path=target.relative_to(root).as_posix(), sha256=digest, size_bytes=tmp.stat().st_size, records=count))
        for file in files:
            target = root / file['path']
            (Path(temp) / target.name).replace(target)
    atomic_json(dest / 'inventory.json', dict(state='indexed_subset', scope='DDL only; archive availability not checked', files=files))
    progress = json.loads((work / 'progress.json').read_text())
    progress['fbi_ddl_index'] = {Path(f['path']).stem: f['records'] for f in files}
    atomic_json(work / 'progress.json', progress)
    print(progress['fbi_ddl_index'])


if __name__ == '__main__':
    package(Path(sys.argv[1]).resolve())
