"""Look up a SubstanceNet table or record. Only extraction reads Parquet bytes.

Place this script beside members.csv and source-documents.sqlite3. A table lookup
lists the volumes to download. A record lookup also needs the manifest volume.
With --extract, download the listed volumes and choose a new output directory.
The original TABLE.json describes the source build. Use the printed local file
names for extracted data, never the old machine's paths in the manifest.
"""
import argparse
from contextlib import closing, contextmanager
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import tarfile


class MasterIntegrityError(ValueError):
    """Retained master metadata or data disagrees with its recorded identity."""


class MasterLookupError(ValueError):
    """An exact table or record identity could not be resolved."""


def require(condition, message):
    if not condition:
        raise MasterIntegrityError(message)


MEMBER_COLUMNS = (
    'source_row', 'table_id', 'record_namespace', 'source_document_id',
    'alternate', 'table_rows', 'manifest_archive', 'manifest_member',
    'file_number', 'archive', 'member', 'size_bytes', 'sha256',
)


def lookup(root, table, record, *, member_rows=None):
    root = Path(root).resolve()
    if (table is None) == (record is None):
        raise MasterLookupError('Supply exactly one table ID or record ID')
    identifier = table if record is None else record
    if not isinstance(identifier, str) or not identifier:
        raise MasterLookupError('Expected a nonempty table ID or record ID')
    namespace = ordinal = association = None
    if record is not None:
        match = re.fullmatch(r'snmr-v1:([0-9a-f]{64}):([1-9][0-9]*)', record)
        require(match, 'Expected snmr-v1:<64 lowercase hex digits>:<positive native ordinal>')
        namespace, ordinal = match[1], int(match[2])
    uri = (root / 'source-documents.sqlite3').as_uri() + '?mode=ro&immutable=1'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        if namespace:
            results = db.execute("""SELECT payload,0 FROM tables WHERE record_namespace=?
                UNION ALL SELECT payload,1 FROM alternate_namespaces WHERE record_namespace=?""",
                                 (namespace, namespace)).fetchall()
        else:
            results = db.execute('SELECT payload,0 FROM tables WHERE table_id=? OR master_table_id=?',
                                 (table, table)).fetchall()
            if not results and db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='metadata'").fetchone():
                saved = db.execute("SELECT value FROM metadata WHERE key='cms_occurrence_links'").fetchone()
                association = json.loads(saved[0]).get(table) if saved else None
                if association:
                    results = db.execute('SELECT payload,0 FROM tables WHERE table_id=? AND record_namespace=?',
                                         (association['table_id'],association['record_namespace'])).fetchall()
        if len(results) != 1:
            raise MasterLookupError('Unknown or ambiguous table or record namespace: ' + identifier)
        payload, alternate = results[0]
        loc = json.loads(payload)
        doc = db.execute('SELECT payload FROM documents WHERE source_document_id=?',
                         (loc['source_document_id'],)).fetchone()
        require(doc, 'Missing source document')
        canonical = db.execute('SELECT record_namespace FROM tables WHERE table_id=?', (loc['table_id'],)).fetchone()
        require(canonical, 'Missing canonical table')
    if member_rows is None:
        with (root / 'members.csv').open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            require(reader.fieldnames is not None and len(set(reader.fieldnames)) == len(reader.fieldnames)
                    and set(MEMBER_COLUMNS).issubset(reader.fieldnames), 'Invalid members.csv header')
            files = [row for row in reader if row['record_namespace'] == loc['record_namespace']]
    else:
        files = member_rows(loc['record_namespace'])
    files = sorted(files, key=lambda row: int(row['file_number']))
    require(files and len(files) == len(loc['data_files']), 'Missing or duplicate member entries')
    for number, (row, data) in enumerate(zip(files, loc['data_files']), 1):
        require(all(row[key] == str(loc[key]) for key in ('source_row', 'table_id', 'source_document_id'))
                and (int(row['file_number']), int(row['alternate']), int(row['table_rows']), int(row['size_bytes']))
                == (number, alternate, loc['row_count'], data['size_bytes'])
                and (not data.get('sha256') or data['sha256'] == row['sha256'])
                and all(row[k] == files[0][k] for k in ('manifest_archive', 'manifest_member')),
                'Member entry differs from source index')
    result = {key: loc[key] for key in ('table_id', 'master_table_id', 'source_row', 'row_count',
              'record_namespace', 'first_native_ordinal', 'native_table', 'locator_convention')}
    result.update(canonical_namespace=canonical[0], alternate=bool(alternate), source_document=json.loads(doc[0]),
                  files=files)
    for key in ('reader', 'schema_id', 'census_schema_id', 'census_asset_id',
                'source_occurrence_id', 'lineage_level', 'lineage_gaps', 'disposition',
                'state', 'ordinal_runs', 'worksheet_member'):
        if key in loc:
            result[key] = loc[key]
    if association:
        require(association==loc.get('cms_occurrence') and association['occurrence_table_id']==table,
                'Incorrect CMS occurrence target')
        result['requested_table_id'] = table
    if loc.get('cms_occurrence'):
        result['cms_occurrence'] = loc['cms_occurrence']
    return result, loc, ordinal


def archive_path(root, archive):
    root = Path(root).resolve()
    require(isinstance(archive, str) and archive.endswith('.tar') and ':' not in archive and chr(92) not in archive
            and not Path(archive).is_absolute() and '..' not in Path(archive).parts, 'Invalid volume path')
    path = (root / archive).resolve()
    require(path.is_relative_to(root), 'Volume path escapes download folder')
    return path


@contextmanager
def member_stream(root, archive, member):
    path = archive_path(root, archive)
    with tarfile.open(path, 'r:') as volume:
        # Uncompressed tar iteration seeks past payloads. Stop at the requested header.
        item = next((entry for entry in volume if entry.name == member), None)
        require(item and item.isfile() and not item.issparse(), f'Missing or unsafe member {archive} / {member}')
        with volume.extractfile(item) as stream:
            yield stream


def locate(loc, identity, ordinal):
    first = identity['first_native_ordinal']
    runs = identity.get('ordinal_runs', [(first, first + loc['row_count'] - 1)])
    require(any(start <= ordinal <= end for start, end in runs), 'Ordinal outside the table or in a gap')
    result = dict(native_record_ordinal=ordinal, reader=loc['reader'])
    if 'worksheet_member' in identity:
        result['worksheet_member'] = identity['worksheet_member']
    if 'nested_member_runs' in identity:
        for start, end, outer, inner in identity['nested_member_runs']:
            if start <= ordinal <= end:
                result.update(outer_archive_member=outer, inner_archive_member=inner,
                              one_based_member_record_ordinal=ordinal - start + 1)
                break
        else:
            raise ValueError('Ordinal has no nested member')
    if 'fbi_source' in loc:
        source = loc['fbi_source']
        require(1 <= ordinal <= source['rows'], 'Ordinal outside the FBI part')
        link = {k: v for k, v in source.items() if k != 'ordinals'}
        link['source_record_number'] = (source['ordinals'][ordinal - 1] if 'ordinals' in source
                                        else source['first'] + ordinal - 1)
        result['fbi_source'] = link
    return result


def extract(root, destination, files, raw, manifest):
    destination.mkdir(mode=0o700)
    created = []
    try:
        with (destination / 'TABLE.json').open('xb') as output:
            created.append(destination / 'TABLE.json')
            output.write(raw)
        for row, item in zip(files, manifest['data_files']):
            name = 'part-%05d.parquet' % int(row['file_number'])
            size = int(row['size_bytes'])
            digest = row['sha256'] or item.get('sha256')
            require(size == item['size'] and (not item.get('sha256') or item['sha256'] == digest),
                    'Member differs from TABLE.json')
            h = hashlib.sha256()
            with member_stream(root, row['archive'], row['member']) as stream, (destination / name).open('xb') as out:
                created.append(destination / name)
                require(stream.seek(0, 2) == size, 'Unexpected Parquet size')
                stream.seek(0)
                while block := stream.read(1024 * 1024):
                    h.update(block)
                    out.write(block)
                require(out.tell() == size and (not digest or h.hexdigest() == digest), 'Parquet size or SHA-256 mismatch')
            row['local_file'] = name
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        destination.rmdir()
        raise


def read_manifest(root, result, loc, *, open_member=None):
    row = result['files'][0]
    if open_member is None:
        manager = member_stream(root, row['manifest_archive'], row['manifest_member'])
    else:
        manager = open_member(row['manifest_archive'], row['manifest_member'])
    with manager as stream:
        raw = stream.read()
    manifest = json.loads(raw)
    identity = manifest['record_identity']
    require(identity['namespace'] == loc['record_namespace'] and manifest['descriptor']['table_id'] == loc['table_id']
            and identity['first_native_ordinal'] == loc['first_native_ordinal']
            and manifest['row_count'] == loc['row_count'] and len(manifest['data_files']) == len(result['files'])
            and manifest['build_fingerprint'] == loc['build_fingerprint'], 'Wrong table manifest')
    for row, item in zip(result['files'], manifest['data_files']):
        require(int(row['size_bytes']) == item['size']
                and (not item.get('sha256') or item['sha256'] == row['sha256']),
                'Member differs from TABLE.json')
    return manifest, raw


def read(root, *, table=None, record=None, destination=None, member_rows=None):
    root = Path(root).resolve()
    result, loc, ordinal = lookup(root, table, record, member_rows=member_rows)
    if record is not None or destination is not None:
        manifest, raw = read_manifest(root, result, loc)
        identity = manifest['record_identity']
        if record is not None:
            result.update(record_id=record, selector=locate(loc, identity, ordinal))
        if destination is not None:
            extract(root, Path(destination), result['files'], raw, manifest)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--table', help='Table ID or master table ID')
    choice.add_argument('--record', help='snmr-v1:<namespace>:<native ordinal>')
    parser.add_argument('--extract', type=Path, metavar='NEW_FOLDER', help='Extract the entire selected table')
    args = parser.parse_args()
    try:
        print(json.dumps(read(args.root, table=args.table, record=args.record, destination=args.extract), indent=2))
    except (OSError, ValueError, IndexError, KeyError, TypeError, sqlite3.Error, tarfile.TarError, csv.Error) as error:
        parser.exit(1, f'Reader stopped. {error}\n')

