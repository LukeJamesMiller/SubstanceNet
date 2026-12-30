"""Convert the frozen FCC TAR pages and their distinct sidecar selectors."""
import gzip
import hashlib
import io
from pathlib import Path, PurePosixPath
import tarfile
import time
import zlib

from substancenet_master_data import (MasterDataError, RECORD_ORDINAL_COLUMN, SCHEMA_VERSION,
    _arrow, _file_digest, _stat_identity, _verified_input_digest)
from substancenet_master_fcc_bindings import BINDINGS, REV, bind, route_for
from substancenet_master_parallel import MIB, WorkerInterrupted, emit_worker_event, worker_stopping


def _require(ok, message):
    if not ok:
        raise MasterDataError(message)


def _output_budget(size):
    return 2 * size + 64 * MIB


def reservation(jobs, asset, route, cache):
    b = BINDINGS[asset['asset_id']]
    identity = route == 'fcc_identity'
    _require(len(jobs) == 1 and jobs[0]['task_id'] == (b.identity_id if identity else b.pages_id),
             'Unexpected FCC task or grouping')
    checksum = b.sidecar_sha256 if identity else b.archive_sha256
    extra = 0 if cache.lookup('git:' + REV + ':' + b.sidecar, b.sidecar_sha256, b.sidecar_size) else b.sidecar_size
    if not identity and not cache.lookup('artifact:' + checksum, checksum, b.archive_size):
        extra += b.archive_size
    return dict(jobs=list(jobs), asset_id=asset['asset_id'], input_identity=checksum, input_bytes=extra,
                disk_bytes=16*MIB if identity else _output_budget(b.archive_size),
                memory_bytes=(384 if identity else 1536)*MIB)


def describe(table, asset, schema, store, resolver):
    from substancenet_master_formats import prepare
    sidecar, doc = bind(store, table, asset, schema)
    b = BINDINGS[asset['asset_id']]
    task = table['table_id']
    metadata = dict(census_table=table, census_schema=schema, release_eligible=False,
                    fcc_release_asset_id=b.release_id,
                    fcc_sidecar=dict(path=b.sidecar, sha256=b.sidecar_sha256, size_bytes=b.sidecar_size))
    if route_for(table) == 'fcc_identity':
        # The selector is a key in the sidecar. It is not a member of the TAR.
        path, digest, size = sidecar, b.sidecar_sha256, b.sidecar_size
        source = b.sidecar
        names = list(doc['metadata_identity'])
        _require(set(names) == {'dataset_id','rowsUpdatedAt','columns'}, 'Unexpected FCC sidecar properties')
        fields = [dict(field_id=task+'-property-'+name, native_name=name, native_position=i, native_path=[name])
                  for i,name in enumerate(names,1)]
        reader = dict(format='json_object', encoding='utf-8', json_path=['metadata_identity'],
                      max_document_characters=size)
        native = dict(kind='json_container', name='metadata_identity', json_pointer='/metadata_identity')
        schema_id = task+'-fcc-sidecar-v1'
        role, original = 'metadata', False
    else:
        _require(route_for(table) == 'fcc_pages', 'Unrecognized FCC TAR')
        size, digest = b.archive_size, b.archive_sha256
        source = asset['evidence_reference']
        role, original = 'original', True
        fields = [dict(field_id=task+'-socrata-id', native_name=':id', native_position=1,
                       native_path=[':id'], role='Socrata row identifier')]
        for i,field in enumerate(sorted(schema['fields'],key=lambda f:f['position']),2):
            fields.append(dict(field, native_name=field['name'], native_position=i, native_path=[field['name']],
                               census_native_position=field['position'],
                               census_position_convention='zero_based_excluding_socrata_cursor'))
        _require([f['native_name'] for f in fields[1:]] == doc['fields'], 'FCC column names or order differ')
        metadata['fcc_pages'] = [{k:p[k] for k in ('file','rows','bytes','sha256','first_cursor','end_cursor')}
                                 for p in doc['pages']]
        reader = prepare(table, fields, 'fcc_pages')
        native = dict(kind='archive_partitions', name=b.name)
        schema_id = task+'-fcc-pages-v1'
        path = resolver.restore(dict(sha256=digest, size_bytes=size,
            destination=dict(kind='github_release', asset_id=b.release_id)))
    status = 'recorded_original' if original else 'incomplete'
    metadata.update(source_role=role, logical_original=original, upstream_lineage_status=status,
                    source_provenance=dict(census_asset=asset, census_table_id=task,
                        retained_source_reference=source, preservation_path=source,
                        retained_sha256=digest, retained_size_bytes=size,
                        source_role=role, logical_original=original, upstream_lineage_status=status))
    return dict(source_row=50, source_occurrence_id=asset['asset_id'], table_id=task,
                schema_id=schema_id, fields=fields, native_table=native, reader=reader,
                artifact=dict(asset_id=asset['asset_id'], path=str(path), source_path=source,
                              sha256=digest, identity_basis='verified_sha256', verification=store.cache.verification(path)),
                lineage=dict(level='direct_record_field'), metadata=metadata)


def _page_members(archive, pages):
    members, by_name = [], {}
    for member in archive:
        path = PurePosixPath(member.name)
        _require(not path.is_absolute() and '..' not in path.parts and '\\' not in member.name,
                 'Unsafe FCC member path')
        if member.isdir():
            continue
        _require(member.isfile() and not member.issparse() and member.name not in by_name
                 and 0 < member.size <= 4*MIB, 'Unexpected FCC TAR entry')
        members.append(member)
        by_name[member.name] = member
    _require(len(members) == len(pages), 'TAR page count differs from the FCC sidecar')
    if all(p['file'] in by_name for p in pages):
        members = [by_name[p['file']] for p in pages]
    for member, page in zip(members, pages):
        if worker_stopping():
            raise WorkerInterrupted()
        _require(member.size == page['bytes'], 'FCC gzip size differs for ' + member.name)
        with archive.extractfile(member) as stream:
            raw = stream.read()
        _require(hashlib.sha256(raw).hexdigest() == page['sha256'], 'FCC page hash differs for ' + member.name)
        yield member.name, raw, page


def _write(path, output, schema, fields, pages, budget):
    from substancenet_master_fcc_decode import MAX_PAGE_BYTES, decode
    arrow, _, parquet = _arrow()
    names = [field['native_name'] for field in fields]
    dictionary = [f['master_column'] for f in fields if f['native_name'] not in (':id','logrecno')]
    encodings = {RECORD_ORDINAL_COLUMN:'DELTA_BINARY_PACKED'}
    count, runs, last = 0, [], 0
    with tarfile.open(path, 'r:') as archive, parquet.ParquetWriter(
            output, schema, compression='zstd', compression_level=3, version='2.6',
            use_dictionary=dictionary, column_encoding=encodings) as writer:
        for i,(member,raw,page) in enumerate(_page_members(archive,pages),1):
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as compressed:
                payload = compressed.read(MAX_PAGE_BYTES+1)
            _require(len(payload) <= MAX_PAGE_BYTES, 'FCC decoded page exceeds its bound')
            try:
                columns = decode(payload, names, page)
            except MasterDataError as error:
                raise MasterDataError(f'FCC page {i} ({member}): {error}') from error
            first = count+1
            count += page['rows']
            ordinal = arrow.array(range(first,count+1),type=arrow.int64())
            batch = arrow.RecordBatch.from_arrays([ordinal,*columns],schema=schema)
            writer.write_batch(batch)
            runs.append([first,count,None,member])
            del columns, batch, payload
            if output.stat().st_size > budget-16*MIB:
                raise OSError(28,'FCC writer reached its reserved output limit')
            now = time.monotonic()
            if now-last >= 10 or i == len(pages):
                emit_worker_event('activity', activity=f'FCC {i}/{len(pages)} pages, {count:,} rows')
                last = now
    return count, runs


def convert(descriptor, staging):
    info, artifact, fields = descriptor['metadata'], descriptor['artifact'], descriptor['fields']
    b = BINDINGS[descriptor['source_occurrence_id']]
    _require(route_for(info['census_table']) == 'fcc_pages' and descriptor['table_id'] == b.pages_id
             and artifact['sha256'] == b.archive_sha256 and len(info['fcc_pages']) == b.page_count
             and info['fcc_sidecar']['sha256'] == b.sidecar_sha256, 'Incorrect FCC page binding')
    path = Path(artifact['path'])
    before = _stat_identity(path)
    digest = _verified_input_digest(descriptor,before) or _file_digest(path)
    _require(digest == b.archive_sha256 and before['size'] == b.archive_size,
             'FCC archive differs from the frozen release')
    arrow, _, parquet = _arrow()
    reader = descriptor['reader']
    from substancenet_master_formats import locator
    schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN,arrow.int64(),nullable=False)] + [
        arrow.field(field['master_column'],arrow.large_string(),
                    metadata={b'field_id':field['field_id'].encode(),
                              b'native_position':str(field['native_position']).encode()})
        for field in fields], metadata={b'substancenet_schema':SCHEMA_VERSION.encode(),
                                        b'locator_convention':locator(reader).encode()})
    output = staging/'data.parquet'
    try:
        count, runs = _write(path,output,schema,fields,info['fcc_pages'],_output_budget(before['size']))
    except (EOFError, gzip.BadGzipFile, tarfile.TarError, zlib.error) as error:
        raise MasterDataError('Unreadable FCC TAR or gzip page') from error
    with parquet.ParquetFile(output) as footer:
        _require(count == b.rows == reader['expected_rows'] == footer.metadata.num_rows
                 and len(runs) == b.page_count and _stat_identity(path) == before
                 and footer.schema_arrow.equals(schema,check_metadata=True),
                 'FCC output schema, input identity or row count changed')
    for field in fields:
        field.update(physical_column=field['master_column'], arrow_type='large_string',
                     representation='original_json_value_token')
    return dict(input_sha256=digest, row_count=count, sha256=_file_digest(output), portable=True,
                size=output.stat().st_size, filename=output.name, disposition='converted',
                nested_member_runs=runs, physical_schema=str(schema),
                physical_schema_sha256=hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
                validation=dict(record_count_from_conversion=count, record_count_from_parquet_footer=count,
                                field_count=len(fields), pages=len(runs),
                                null_policy='missing_property_is_arrow_null_explicit_null_is_json_token'))
