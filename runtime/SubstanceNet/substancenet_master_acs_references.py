"""Bind the frozen ACS dictionary, templates and verified Alaska county projection.

Only a canonical geography job can support the projection. The native ZIP
and its row identities remain authoritative. No new output credit is awarded.
"""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile

REVISION = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
NATIVE = 'row-47-table-9a73ff8345148b1a61c14b42'
ARCHIVE = '7f6509ff865ae7e82ccfce479b9ed6dc449a3231fd4db6b37de14a10400226f8'
AK = 'row-47-asset-5097b6d7dc5b76308c7fb527'
AK_SHA = 'dc5cc7dd85a19a200e3b50eb1447a454320fd93bfab784c77d4cb616d71003e6'
COUNTY_SHA = '8f686847d130578398913d3559024c967e5bf7d93b7bf79c51684124718cca81'
MEMBER = 'geo/g20165ak.csv'
SUBSET = 'acs-2016-alaska-county-reference.json'
ALIASES = {
    'row-47-table-54ee4d80a46c6b90a79ab941': 'row-47-schema-8c575bb7cc6cd2ad52dd56a1',
    'row-47-table-54ee4d80a46c6b90a79ab941-983567c60bb6bb54592444a6': 'row-47-schema-edcd802ef4d3b060ac55b693',
}
DICTIONARY = 'row-47-asset-46885bb8eed14e5e670f3a1d'
CATALOG = 'row-47-table-340d8bff0b7f30643071b1a0'
CATALOG_SHA = '9e8f5eae15fada0bc0d1d45e3bd871e9df14e8704371b97aa9d26d363e90e575'
CATALOG_PATH = '2020-2024/shared/table-catalog.json'
TEMPLATES = {
    'row-47-asset-ffe7e3a875cd28943600460d': ('2016_5yr_Summary_FileTemplates.zip',
        '60a9e75ea1fd9dc81d9a60043f831c3eb25fb17d55f126503446a126dbed173d'),
    'row-47-asset-2a9ac1b01197ab702df4b9fa': ('native-2017/2017_5yr_Summary_FileTemplates.zip',
        'a0f31da4a5f7319af5bb9ca31822d32de3795b673d596e4652ffd5858767785d'),
    'row-47-asset-e1b503a767e8cf9da3088249': ('native-2018/2018_5yr_Summary_FileTemplates.zip',
        '338853ee8c5a1ea39b04cfa3a150274de44e9e8680d295c7d2f0dd8093eff218'),
    'row-47-asset-19e265c08c209ef069538024': ('native-2019/2019_5yr_Summary_FileTemplates.zip',
        'f1452595bfccbad5ea505b082fa91bfc0809c459db780aa56d086a328bdec41f'),
    'row-47-asset-ffd7f1fc570fb9dc671d80ba': ('native-2020/2020_5yr_Summary_FileTemplates.zip',
        'e9f52c9bfe95e2258a32a5a4ebe5bd85680fd8beb607ef69ba45c564ca025140'),
}
CANONICAL = "family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved'"


def _db(path):
    return closing(sqlite3.connect(path.resolve(strict=True).as_uri() + '?mode=ro', uri=True, timeout=30))


def _one(db, kind, key):
    rows = db.execute('SELECT source_row, payload FROM records WHERE catalog=? AND identity=? LIMIT 2',
                      (kind, key)).fetchall()
    if len(rows) == 1 and rows[0][0] == 47:
        obj = json.loads(rows[0][1])
        if obj.get('row') == 47 and obj.get(kind[:-1]+'_id') == key:
            return obj
    return {}


def _inside(root, name):
    path = (root/name).resolve(strict=True)
    if not path.is_relative_to(root):
        raise ValueError('ACS output escapes its batch directory')
    return path


def _native(work):
    with _db(work/'parallel_batches.sqlite3') as db:
        rows = db.execute("SELECT family,payload FROM jobs WHERE task_id=? AND state='validated' AND " +
                          CANONICAL, (NATIVE,)).fetchall()
    if len(rows) != 1:
        raise ValueError('There must be exactly one accepted native geography build')
    family, raw = rows[0]
    job = json.loads(raw)
    private = work/'private-staging'/(family+'-batch')
    root = _inside(work, job.get('output_root') or (private if private.is_dir() else work/(family+'-batch')))
    path = _inside(root, job['manifest'])
    content = path.read_bytes()
    table = json.loads(content)
    desc = table['descriptor']
    runs = [(a,b) for a,b,outer,member in table['record_identity']['nested_member_runs']
            if outer is None and member == MEMBER]
    if (desc['table_id'] != NATIVE or desc['artifact']['sha256'] != ARCHIVE
            or len(runs) != 1 or runs[0][1]-runs[0][0]+1 != 3634 or len(table['data_files']) != 1):
        raise ValueError('Native geography occurrence changed')
    data = table['data_files'][0]
    physical = _inside(root, data['relative_path'])
    s = physical.stat()
    if s.st_size != data['size']:
        raise ValueError('Retained geography output size changed')
    return dict(table_id=NATIVE, member=MEMBER, archive_sha256=ARCHIVE, member_range=list(runs[0]),
                manifest=str(path.relative_to(work)), manifest_sha256=hashlib.sha256(content).hexdigest(),
                parquet=str(physical.relative_to(work)), parquet_sha256=data['sha256'],
                identity=[s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns])


def _ordinal_digest(ordinals):
    return hashlib.sha256(json.dumps(ordinals, separators=(',', ':')).encode()).hexdigest()


def _receipt(work):
    path = work/SUBSET
    if not path.is_file() or path.is_symlink():
        return None
    try:
        proof = json.loads(path.read_bytes())
        if (proof['revision'] != REVISION or proof['derived_asset'] != AK
                or proof['derived_sha256'] != AK_SHA or proof['sorted_county_sha256'] != COUNTY_SHA
                or proof['native'] != _native(work)):
            return None
        first, last = proof['native']['member_range']
        ordinals = proof['native_ordinals_in_derived_order']
        if (proof['aliases'] == sorted(ALIASES) and isinstance(ordinals, list)
                and proof['ordinal_sha256'] == _ordinal_digest(ordinals)
                and len(ordinals) == len(set(ordinals)) == 29
                and all(type(n) is int and first <= n <= last for n in ordinals)):
            return proof
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error):
        return None


def bind_subset(work, check_geography):
    """Create the exact row link once under the stopped controller locks."""
    work = Path(work).resolve()
    path = work/SUBSET
    if _receipt(work):
        print('Reusing the Alaska county row link.')
        return True
    if os.path.lexists(path):
        print('Alaska receipt differs. Existing receipt retained for review.')
        return False
    before = _native(work)
    ordinals = check_geography(work)
    first, last = before['member_range']
    if (_native(work) != before or len(set(ordinals)) != 29 or len(ordinals) != 29
            or not all(type(n) is int and first <= n <= last for n in ordinals)):
        raise ValueError('Accepted geography output changed during binding')
    proof = dict(revision=REVISION, derived_asset=AK, derived_sha256=AK_SHA, aliases=sorted(ALIASES),
                 sorted_county_sha256=COUNTY_SHA, native=before, native_ordinals_in_derived_order=ordinals,
                 ordinal_sha256=_ordinal_digest(ordinals),
                 scope='Derived data rows 1 through 29, excluding the CSV header. Native ordinals are one-based.')
    fd, name = tempfile.mkstemp(dir=work, prefix='.acs-subset-')
    try:
        with os.fdopen(fd, 'w') as out:
            json.dump(proof, out, indent=2, sort_keys=True)
            out.flush()
            os.fsync(out.fileno())
        os.link(name, path)
    finally:
        Path(name).unlink(missing_ok=True)
    print('Saved Alaska county row link', path)
    return True


def dependencies(work, signature):
    """Retire a stale subset link when its canonical job, manifest or data changes."""
    result = [1, signature(work/SUBSET), signature(work/'inputs/input_inventory.json')]
    try:
        if result[1]:
            native = json.loads((work/SUBSET).read_bytes())['native']
            for key in ('manifest','parquet'):
                path = _inside(work, native[key])
                result.append([signature(path), path.stat().st_ctime_ns])
        with _db(work/'parallel_batches.sqlite3') as db:
            result.append([list(row) for row in db.execute(
                'SELECT task_id,family,state,updated_utc FROM jobs WHERE task_id IN (?,?,?,?) AND '
                + CANONICAL + ' ORDER BY task_id,family', (NATIVE, *ALIASES, CATALOG))])
    except (KeyError, TypeError, ValueError, OSError, sqlite3.Error):
        result.append('unavailable')
    return result


def references(work):
    items = dict(templates={}, tables={})
    inventory = work/'inputs/input_inventory.json'
    if not inventory.is_file() or json.loads(inventory.read_bytes()).get('evidence_revision') != REVISION:
        return items
    with _db(work/'inputs/catalog.sqlite3') as db:
        db.execute('BEGIN')
        for key,(path,digest) in TEMPLATES.items():
            asset = _one(db, 'assets', key)
            disposition = asset.get('census_documentary_disposition') or {}
            reason = disposition.get('reason') or ''
            if (asset.get('sha256') == digest and asset.get('path') == path and asset.get('format') == 'zip'
                    and asset.get('acquired') is True and asset.get('role') == 'original'
                    and 'not observation tables' in reason and disposition.get('evidence')
                    and not asset.get('recorded_table_ids') and not db.execute(
                        "SELECT 1 FROM records WHERE catalog='tables' AND asset_id=? LIMIT 1",(key,)).fetchone()):
                items['templates'][key] = dict(path=path,sha256=digest,reason=reason,evidence=disposition['evidence'])
        a = _one(db, 'assets', DICTIONARY)
        t = _one(db, 'tables', CATALOG)
        if (a.get('sha256') == CATALOG_SHA and a.get('path') == CATALOG_PATH
                and t.get('asset_id') == DICTIONARY and t.get('name') == CATALOG_PATH
                and t.get('schema_id') == 'row-47-schema-b2720339b80d33891465adde'
                and t.get('format') == 'json' and t.get('schema_complete') is False):
            items['tables'][CATALOG] = dict(state='variable_dictionary_reference', source_row=47,
                reference_kind='acs_2024_field_catalog', asset_id=DICTIONARY, evidence=CATALOG_PATH,
                sha256=CATALOG_SHA, definitions=56427, native_tables=1199)
        a = _one(db, 'assets', AK)
        proof = _receipt(work)
        if (proof and a.get('sha256') == AK_SHA and a.get('role') == 'derived'
                and a.get('path') == '2012-2016/ak/geography'
                and set(a.get('recorded_table_ids',())) == set(ALIASES)):
            for key, schema in ALIASES.items():
                t = _one(db, 'tables', key)
                if (t.get('asset_id') == AK and t.get('schema_id') == schema
                        and t.get('format') == 'unknown' and t.get('name') == 'geography'):
                    items['tables'][key] = dict(state='derived_subset_reference', source_row=47,
                        reference_kind='acs_2016_county_projection', asset_id=AK, evidence=SUBSET,
                        canonical_table_id=NATIVE, member=MEMBER, rows=29, fields=53,
                        canonical_manifest_sha256=proof['native']['manifest_sha256'])
    return items


def outcomes(work, ids, validated):
    """Report only currently projected, source-specific reference outcomes."""
    selected = set(ids).intersection({CATALOG, *ALIASES})
    cache = work/'file-coverage.sqlite3'
    if not selected or not cache.is_file():
        return {}
    with _db(cache) as db:
        db.execute('BEGIN')
        item = db.execute("SELECT value FROM metadata WHERE key='acs_references'").fetchone()
        if not item:
            return {}
        recorded = json.loads(item[0])['tables']
        linked = {t for t in selected if db.execute(
            'SELECT 1 FROM linked_tables WHERE table_id=? AND reference AND NOT complete', (t,)).fetchone()}
    if not linked:
        return {}
    active = references(work)['tables']
    return {t:dict(active[t], inventory='file-coverage.sqlite3/acs_references')
            for t in linked if t in active and recorded.get(t) == active[t]
            and (t == CATALOG or validated(NATIVE))}
