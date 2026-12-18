"""Connect eight archive selectors to already accepted NIBRS Parquet tables.

Each part keeps its own namespace and one-based record IDs. Each source
position identifies a data record in an exact ZIP member, excluding its header.
Only the stopped installer writes this companion. Ordinary reads use metadata.
"""
from contextlib import closing
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from substancenet_master_fbi_bindings import (BINDINGS, REV, PREFIX, HELP_ID, HELP_NAME,
    HELP_SHA256, HELP_MEMBERS, bind, is_help, verify_checks, verify_help)
from substancenet_master_fbi_ordinals import legacy_ordinals, recorded_ordinals

FILE = 'fbi-archive-associations-v1.json'
CANONICAL = "family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved'"
BY_TABLE = {b.table_id:b for b in BINDINGS.values()}
# Frozen collection evidence path -> (part asset, table, schema).
PART_IDS = {
    'snapshots/first-2025-12/row_46/CA-2024/suspected-drugs-wide-00000.parquet':
        ('row-46-asset-3b13dec289ae5e4d3cc2335c', 'row-46-table-ded6022afe79c6c4a82e0c77',
         'row-46-schema-3e9daa57b031613325f4d324'),
    'snapshots/first-2025-12/row_46/CA-2025/suspected-drugs-wide-00000.parquet':
        ('row-46-asset-463f4245dbef0484259b743d', 'row-46-table-3a26bce1d78406d0407459c8',
         'row-46-schema-3e9daa57b031613325f4d324'),
    'snapshots/first-2025-12/row_46/CA-2025/suspected-drugs-wide-00001.parquet':
        ('row-46-asset-159cae9c72d90b569db316e3', 'row-46-table-5566d520632b65373c3ea48d',
         'row-46-schema-3e9daa57b031613325f4d324'),
    'snapshots/first-2025-12/row_46/TX-2020/suspected-drugs-wide-00000.parquet':
        ('row-46-asset-c440dbe33cd6dd0bb5405762', 'row-46-table-680732d3f57358d60f6efa86',
         'row-46-schema-70a8681c87bfa84e76149b1d'),
    'snapshots/first-2025-12/row_46/TX-2020/suspected-drugs-wide-00001.parquet':
        ('row-46-asset-a003bbcface68809c517bb77', 'row-46-table-bf7aab485ad2e11b70f1f271',
         'row-46-schema-70a8681c87bfa84e76149b1d'),
    'snapshots/first-2025-12/row_46/TX-2021/suspected-drugs-wide-00000.parquet':
        ('row-46-asset-3f056a27fbb79c37d411d433', 'row-46-table-591057acfe9053d33496e74a',
         'row-46-schema-e33bc8c8d489fb324fb8b41b'),
    'snapshots/first-2025-12/row_46/TX-2021/suspected-drugs-wide-00001.parquet':
        ('row-46-asset-ae96277547f906cf475623bc', 'row-46-table-c5c695d33f3d2fb20b160c38',
         'row-46-schema-e33bc8c8d489fb324fb8b41b'),
    'snapshots/first-2025-12/row_46/TX-2022/suspected-drugs-wide-00000.parquet':
        ('row-46-asset-fe820822a6b7cb7e4a7072b2', 'row-46-table-89c8ac038b2410cac1b0ca7d',
         'row-46-schema-e33bc8c8d489fb324fb8b41b'),
    'snapshots/first-2025-12/row_46/TX-2022/suspected-drugs-wide-00001.parquet':
        ('row-46-asset-47fea166ed30a348a70c7b53', 'row-46-table-1d601e11ead80de00c05cf4b',
         'row-46-schema-e33bc8c8d489fb324fb8b41b'),
    'snapshots/first-2025-12/row_46/TX-2023/suspected-drugs-wide-00000.parquet':
        ('row-46-asset-e7f83a28987adb0bfd83a17f', 'row-46-table-a7bd8eb89dbb343b364ec4c6',
         'row-46-schema-3e9daa57b031613325f4d324'),
    'snapshots/first-2025-12/row_46/TX-2023/suspected-drugs-wide-00001.parquet':
        ('row-46-asset-fb22adc4c8189be4466b4f80', 'row-46-table-1498b5a61cc2b15d28f4f802',
         'row-46-schema-3e9daa57b031613325f4d324'),
    'snapshots/first-2025-12/row_46/TX-2024/suspected-drugs-wide-00000.parquet':
        ('row-46-asset-9f75d130faaa20e463117f2b', 'row-46-table-0c2b6de70bc13a8e791b849d',
         'row-46-schema-3e9daa57b031613325f4d324'),
    'snapshots/first-2025-12/row_46/TX-2024/suspected-drugs-wide-00001.parquet':
        ('row-46-asset-06882606857b5bab2f534248', 'row-46-table-dce07cdcf0d9bb975f2b2618',
         'row-46-schema-3e9daa57b031613325f4d324'),
    'snapshots/first-2025-12/row_46/TX-2025/suspected-drugs-wide-00000.parquet':
        ('row-46-asset-b7eff6ab7c0aa1d2db36f3aa', 'row-46-table-418d16862a68d25d5b38727d',
         'row-46-schema-3e9daa57b031613325f4d324'),
    'snapshots/first-2025-12/row_46/TX-2025/suspected-drugs-wide-00001.parquet':
        ('row-46-asset-c9379e38f383d1d73ad56623', 'row-46-table-0d61e687f73a088931da3483',
         'row-46-schema-3e9daa57b031613325f4d324'),
}
PART_TABLES = {row[1] for row in PART_IDS.values()}
ERRORS = (KeyError, IndexError, TypeError, ValueError, AttributeError, OSError, sqlite3.Error)


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _db(path):
    return closing(sqlite3.connect(path.resolve(strict=True).as_uri()+'?mode=ro',uri=True,timeout=20))


def _identity(path):
    info = path.stat()
    _require(path.resolve(strict=True) == path and path.is_file(), 'Non-regular or redirected retained file')
    return dict(device=info.st_dev, inode=info.st_ino, size=info.st_size,
                mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)


def _inside(root, name):
    _require(isinstance(name,str) and name and '..' not in Path(name).parts, 'Invalid output location')
    path = root/name
    _require(path.is_relative_to(root) and path.resolve() == path, 'Output outside retained root')
    return path


def _digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def _load(work):
    path = work/FILE
    _require(_identity(path)['size'] < 12*1024**2, 'Oversized FBI companion')
    body = json.loads(path.read_bytes())
    _require(body.pop('digest') == _digest(body) and body['revision'] == REV and body['version'] == 1
             and body['tables'].keys() <= BY_TABLE.keys() and body['documents'].keys() <= {HELP_ID},
             'Invalid FBI companion')
    return body


def _save(work, body, unchanged):
    path = work/FILE
    fd,name = tempfile.mkstemp(dir=work, prefix='.fbi-', suffix='.tmp')
    try:
        with os.fdopen(fd,'w') as stream:
            json.dump(dict(body,digest=_digest(body)),stream,sort_keys=True,separators=(',',':'))
            stream.flush()
            os.fsync(stream.fileno())
        unchanged()
        _require(not path.is_symlink(),'Refusing a linked FBI companion')
        os.replace(name,path)
        directory = os.open(work,os.O_RDONLY|os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(name).unlink(missing_ok=True)


def _one(db,kind,key):
    found = db.execute('SELECT source_row,payload FROM records WHERE catalog=? AND identity=? LIMIT 2',
                       (kind,key)).fetchall()
    _require(len(found)==1 and found[0][0]==46, 'Missing or ambiguous row 46 identity '+key)
    data = json.loads(found[0][1])
    _require(data['row']==46 and data[kind[:-1]+'_id']==key, 'Wrong catalog identity '+key)
    return data


def _asset_table(db, asset_id, table_id):
    asset = _one(db,'assets',asset_id)
    rows = db.execute("SELECT identity FROM records WHERE catalog='tables' AND asset_id=? LIMIT 2",
                      (asset_id,)).fetchall()
    _require(rows == ([(table_id,)] if table_id else []),'Unexpected catalog selectors for '+asset_id)
    if not table_id:
        return asset, None
    table = _one(db,'tables',table_id)
    _require(table['asset_id']==asset_id, 'Wrong artifact for '+table_id)
    return asset, table


@lru_cache(maxsize=2)
def _reconciled(inventory, identity):
    # Parse each immutable reconciliation generation once per process.
    matches = []
    with inventory.open('rb') as lines:
        for line in lines:
            if b'row-46-table-' not in line:
                continue
            obj = json.loads(line)
            task = obj.get('table_id')
            if (task in PART_TABLES or task in BY_TABLE) and obj.get('state')=='candidate' and obj.get('physical_status')=='retained_output_candidate':
                matches.append((task,(obj.get('output_root'),obj.get('manifest'),obj.get('fingerprint'),
                                      obj.get('rows'),'validated','reconciled')))
    _require(tuple(_identity(inventory).values())==identity,'Changed output reconciliation')
    return tuple(matches)


def journal_signature(work):
    """Invalidate only the FBI associations when a related journal entry changes."""
    if not (work/FILE).is_file():
        return None
    keys = sorted(PART_TABLES.union(BY_TABLE))
    slots = ','.join('?' for _ in keys)
    with _db(work/'parallel_batches.sqlite3') as db:
        return _digest(db.execute(f'SELECT task_id,family,state,rows,payload FROM jobs WHERE task_id IN ({slots}) AND '
                                  +CANONICAL+' ORDER BY task_id,family',keys).fetchall())


def _candidates(work):
    wanted = PART_TABLES.union(BY_TABLE)
    slots = ','.join('?' for _ in wanted)
    result = {key:[] for key in wanted}
    with _db(work/'parallel_batches.sqlite3') as db:
        for family,task,state,rows,payload in db.execute(
                f'SELECT family,task_id,state,rows,payload FROM jobs WHERE task_id IN ({slots}) AND '+CANONICAL,
                tuple(wanted)):
            job = json.loads(payload)
            root = job.get('output_root')
            if not root:
                private = 'private-staging/'+family+'-batch'
                root = private if (work/private).is_dir() else family+'-batch'
            result[task].append((root,job.get('manifest'),job.get('build_fingerprint'),rows,state,'journal'))
    inventory = work/'output-reconciliation.jsonl'
    if inventory.is_file():
        for task,entry in _reconciled(inventory,tuple(_identity(inventory).values())):
            result[task].append(entry)
    return result


def _part(work, db, candidates, b, part):
    asset_id, task, schema = PART_IDS[part.path]
    asset, table = _asset_table(db,asset_id,task)
    _require(asset['format']==table['format']=='parquet' and asset['role']=='derived'
             and asset['sha256']==part.sha256 and asset['size_bytes']==part.size
             and asset['evidence_reference']==part.path and PREFIX+asset['path']==part.path
             and table['name']==asset['path'] and table['schema_complete'] is True
             and table['schema_id']==schema and table['row_count']==part.rows,
             'Unexpected collection part '+part.path)
    choices = candidates[task]
    _require(choices,'No accepted master receipt for '+task)
    manifests = set()
    for directory,name,build,rows,state,kind in choices:
        _require(state=='validated' and rows==part.rows,'Incomplete or conflicting retained job '+task)
        root = _inside(work,directory)
        file = _inside(work,name)
        if not file.is_relative_to(root):
            file = _inside(root,name)
        _require(file.name=='TABLE.json' and file.is_relative_to(root/'tables'),'Unexpected part manifest')
        manifests.add((root,file))
    _require(len(manifests)==1,'Conflicting master outputs for '+task)
    raw = file.read_bytes()
    manifest = json.loads(raw)
    desc = manifest['descriptor']
    artifact = desc['artifact']
    ident = manifest['record_identity']
    _require(all(not c[2] or c[2]==manifest['build_fingerprint'] for c in choices)
             and desc['source_row']==46 and desc['table_id']==task and desc['schema_id']==schema
             and desc['source_occurrence_id']==artifact['asset_id']==asset_id
             and artifact['sha256']==part.sha256 and artifact['source_path']==part.path
             and desc['reader']['format']=='parquet' and manifest['row_count']==part.rows
             and manifest['disposition']=='reused_parquet' and len(manifest['data_files'])==1
             and ident['first_native_ordinal']==1 and len(ident['namespace'])==64
             and tuple(f['native_name'] for f in desc['fields'])==b.fields,
             'Master receipt and retained collection part disagree for '+task)
    data = manifest['data_files'][0]
    _require((data['sha256'],data['size'],data['row_count'])==(part.sha256,part.size,part.rows),
             'Master output does not match collection bytes for '+task)
    if data.get('relative_path'):
        path = _inside(root,data['relative_path'])
    else:
        path = Path(data['external_path'])
        _require(path.is_absolute() and (path.is_relative_to(Path.home().resolve()) or
                 path.is_relative_to(work)), 'Unrecognized master data path for '+task)
    stat = _identity(path)
    _require(stat['size']==part.size and (not data.get('materialization_stat') or data['materialization_stat']==stat),
             'Retained output changed for '+task)
    return dict(table_id=task,asset_id=asset_id,schema_id=schema,part=part.path,sha256=part.sha256,
                first=part.first,rows=part.rows,record_namespace=ident['namespace'],
                build_fingerprint=manifest['build_fingerprint'],manifest=str(file.relative_to(work)),
                manifest_sha256=hashlib.sha256(raw).hexdigest(),parquet=str(path),stat=stat,
                acceptance=choices[0][-1])


def _archive(work, db, candidates, b):
    asset,table = _asset_table(db,b.asset_id,b.table_id)
    _require(bind(table,asset)==b and not candidates[b.table_id], 'Competing original job for '+b.name)
    parts = [_part(work,db,candidates,b,p) for p in b.parts]
    _require(sum(p['rows'] for p in parts)==b.rows and len({p['record_namespace'] for p in parts})==len(parts),
             'Part count or namespace mismatch for '+b.name)
    return dict(table_id=b.table_id,asset_id=b.asset_id,source_row=46,state='retained_archive_association',
                source_path=b.source, archive_sha256=b.archive_sha256, member=b.member, rows=b.rows,
                checks=b.checks, checks_sha256=b.checks_sha256, parts=parts,
                ordinal_basis='source_record_number' if b.version==2 else 'six_native_fields',
                ordinal_convention='one_based_data_record_excluding_header')


def _help(db):
    asset,_ = _asset_table(db,HELP_ID,None)
    _require(is_help(asset),'Unrecognized arrest layout documentation')
    return asset,dict(asset_id=HELP_ID,source_row=46,state='non_data_reference',sha256=HELP_SHA256,
                      path=PREFIX+HELP_NAME,members=sorted(HELP_MEMBERS),reason='Arrest record layout documents')


def _match(current, saved):
    """Retain the exact collection-to-member permutation when input order differs."""
    if 'ordinals' in saved:
        order = saved['ordinals']
        _require(current['ordinal_basis']=='six_native_fields' and len(order)==current['rows']
                 and all(type(n) is int for n in order) and sorted(order)==list(range(1,len(order)+1)),
                 'Invalid original row permutation')
        current['ordinals'] = order
    _require(current==saved,'Stale FBI association')
    return current


def _frozen(work):
    return json.loads((work/'inputs/input_inventory.json').read_bytes()).get('evidence_revision')==REV


def signature(work, signature):
    work = Path(work)
    path = work/FILE
    items = [signature(path)]
    if not items[0]:
        return None
    try:
        body = _load(work)
        for row in body['tables'].values():
            for p in row['parts']:
                for target in (_inside(work,p['manifest']),Path(p['parquet'])):
                    items.append([signature(target),target.stat().st_ctime_ns])
    except ERRORS:
        items.append('unavailable')
    return items


def references(work):
    work = Path(work)
    result = dict(tables={},documents={})
    if not (work/FILE).is_file():
        return result
    try:
        body = _load(work)
        if not _frozen(work):
            return result
        candidates = _candidates(work)
        with _db(work/'inputs/catalog.sqlite3') as db:
            for task,saved in body['tables'].items():
                try:
                    item = _match(_archive(work,db,candidates,BY_TABLE[task]),saved)
                    result['tables'][task] = item
                except ERRORS:
                    continue
            if HELP_ID in body['documents']:
                _,doc = _help(db)
                if body['documents'][HELP_ID]==doc:
                    result['documents'][HELP_ID] = doc
    except ERRORS:
        pass
    return result


def outcomes(work, ids, validated):
    selected = set(ids).intersection(BY_TABLE)
    if not selected or not (work/FILE).is_file():
        return {}
    with _db(work/'file-coverage.sqlite3') as db:
        record = db.execute("SELECT value FROM metadata WHERE key='fbi_references'").fetchone()
        if not record:
            return {}
        prior = json.loads(record[0])['tables']
        linked = {task for task in selected if db.execute(
            'SELECT 1 FROM linked_tables WHERE table_id=? AND complete AND NOT reference',(task,)).fetchone()}
    current = references(work)['tables']
    return {task:dict(state=row['state'],source_row=46,asset_id=row['asset_id'],rows=row['rows'],
                      inventory=FILE,parts=[p['table_id'] for p in row['parts']])
            for task,row in current.items() if task in linked and prior.get(task)==row
            and all(p['acceptance']=='reconciled' or validated(p['table_id']) for p in row['parts'])}


def source_links(work):
    result = {}
    for task, row in references(work)['tables'].items():
        for p in row['parts']:
            link = {k:p[k] for k in ('table_id','record_namespace','build_fingerprint','rows','first')}
            link.update(archive_table_id=task,archive_asset_id=row['asset_id'],source_path=row['source_path'],
                        archive_sha256=row['archive_sha256'],member=row['member'],
                        ordinal_basis=row['ordinal_basis'],ordinal_convention=row['ordinal_convention'])
            if 'ordinals' in row:
                start = p['first']-1
                link['ordinals'] = row['ordinals'][start:start+p['rows']]
            result[p['table_id']] = link
    return result


def locate(link, ordinal):
    _require(type(ordinal) is int and 1<=ordinal<=link['rows'],'Out-of-range FBI record')
    number = link['ordinals'][ordinal-1] if 'ordinals' in link else link['first']+ordinal-1
    return dict(source_row=46,archive_table_id=link['archive_table_id'],asset_id=link['archive_asset_id'],
                source_path=link['source_path'],sha256=link['archive_sha256'],member=link['member'],
                source_record_number=number,ordinal_convention=link['ordinal_convention'])


def _align(b, item, inputs):
    from pyarrow.parquet import ParquetFile
    verify_checks(b,inputs.checks(b))
    paths = []
    for p in item['parts']:
        path = Path(p['parquet'])
        _require(hashlib.sha256(path.read_bytes()).hexdigest()==p['sha256'],'Retained Parquet digest differs')
        with ParquetFile(path) as f:
            _require(f.metadata.num_rows==p['rows'] and tuple(f.schema_arrow.names)==b.fields,
                     'Unexpected retained Parquet layout')
        paths.append(path)
    if b.version==2:
        order = recorded_ordinals(paths,b.rows)
    else:
        with inputs.archive(b) as archive:
            order = legacy_ordinals(archive,paths,b.member,b.rows)
    if any(k!=n for k,n in enumerate(order,1)):
        item['ordinals'] = list(order)
    for p in item['parts']:
        _require(_identity(Path(p['parquet']))==p['stat'],'Parquet changed during FBI mapping')


def associate(work, inputs, unchanged):
    """Use only validated native parts. Commit each success for restart under the owner locks."""
    work = Path(work)
    _require(_frozen(work),'Unexpected FBI input revision')
    path = work/FILE
    body = _load(work) if os.path.lexists(path) else dict(version=1,revision=REV,tables={},documents={})
    candidates = _candidates(work)
    failures = []
    with _db(work/'inputs/catalog.sqlite3') as db:
        for b in sorted(BINDINGS.values(),key=lambda b:(-b.version,b.name)):
            unchanged()
            try:
                item = _archive(work,db,candidates,b)
                if b.table_id in body['tables']:
                    _match(item,body['tables'][b.table_id])
                    state = 'retained'
                else:
                    print('FBI |',b.name,'| mapping',f'{b.rows:,} rows',flush=True)
                    _align(b,item,inputs)
                    body['tables'][b.table_id] = item
                    _save(work,body,unchanged)
                    state = 'linked'
                print(f'FBI | {b.name} | {state} {len(b.parts)} parts | {b.rows:,} rows',flush=True)
            except ERRORS as error:
                failures.append(b.name)
                print('FBI pending |',b.name,'|',str(error)[:220],flush=True)
        unchanged()
        try:
            asset,doc = _help(db)
            if HELP_ID not in body['documents']:
                with inputs.layout() as archive:
                    verify_help(asset,archive.read_bytes())
                body['documents'][HELP_ID] = doc
                _save(work,body,unchanged)
            _require(body['documents'][HELP_ID]==doc,'ASR receipt differs')
            print('FBI | asr-help.zip | 2 PDF and 2 DOC layout references',flush=True)
        except ERRORS as error:
            failures.append(HELP_NAME)
            print('FBI pending |',HELP_NAME,'|',str(error)[:220],flush=True)
    return failures
