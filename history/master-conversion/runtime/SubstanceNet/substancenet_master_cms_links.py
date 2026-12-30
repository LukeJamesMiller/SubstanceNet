"""Resolve the credited CMS address-part occurrences to their existing native rows.

Each pair comes from the frozen census and the two published partition manifests.
No new rows, namespaces, release permissions, field traces or source payload reads.
"""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

SCHEMA = 'row-18-schema-5cf822203bf67fc4fd81692a'
KEY = 'cms_occurrence_links'
# Occurrence table and asset, scan table and asset, part, rows, compressed size,
# SHA-256 of the published JSONL.GZ part (not the Parquet payload).
PAIRS = (
    ('row-18-table-843b06bd0441e12392583601', 'row-18-asset-47736b755bbc977bc0be1f9b',
     'row-18-table-f496988d506e5833299be9d9', 'row-18-asset-36986f95b726fed67c2ddc63',
     'address-2017/part-001.jsonl.gz', 125000, 27575252, 'd57e9994c23a821591b794d82ded15b852f802691762756d0500bf77627cb9b5'),
    ('row-18-table-1351abc9143b2d35a79faa01', 'row-18-asset-5b3afda09c2110d1f6d17b70',
     'row-18-table-47420dda125a4d1ebe934fa0', 'row-18-asset-81991abfc8263e16453eb522',
     'address-2017/part-002.jsonl.gz', 125000, 27468811, '2d454c4c9dae064b359cd847dc459773de37a9980fdb4ff8f6ee00856bbddc5f'),
    ('row-18-table-279272d75ed4a4a6cb36a0b9', 'row-18-asset-f9ffb1a4e74a100b8e92e611',
     'row-18-table-31dcc8c59dddd6eb8346c2f5', 'row-18-asset-7e7ffe65f155bfa5a1250820',
     'address-2017/part-003.jsonl.gz', 125000, 27550502, 'fed411e9ca2c409166dee698edc09517081bc73f57cb2cc74de5ed1136df63fb'),
    ('row-18-table-c4ccdcd2fb48679b3bc72755', 'row-18-asset-e67a05b0c1e2da78ff45f68b',
     'row-18-table-5d7f437020a098b6bd6a96e6', 'row-18-asset-5a0ec0c4f74cb8a531ca0158',
     'address-2017/part-004.jsonl.gz', 125000, 27353120, '19dbbd1c40f5fb8052c576e9723a98945b13eb078ed148ec523a6255878a28fc'),
    ('row-18-table-ce027411f4d02e763b831a10', 'row-18-asset-54b711118323fc951cb19f46',
     'row-18-table-c398bbfbcf8d2be27885dfdd', 'row-18-asset-957081129faff3fd519bbc62',
     'address-2017/part-005.jsonl.gz', 125000, 27466708, 'e6193408d5d178dfc476f07cd7a964a39bb5c32925ae37cfee5291a8f9baaf53'),
    ('row-18-table-a878f3e3a81a286f55f51ab1', 'row-18-asset-49ba36ed818d99cb0b74454a',
     'row-18-table-a54c449c3239d3cd5f5e35a2', 'row-18-asset-639bd77a24707758c485569e',
     'address-2017/part-006.jsonl.gz', 125000, 27411188, 'f60fd85dd4e61ee900a26f263d6a69dd872e2891fac838d03dda3778cbb0d100'),
    ('row-18-table-49fb47c2764430b4afe2bb36', 'row-18-asset-d43eee8a8df3ece456778604',
     'row-18-table-0bdb5d8fad362017cc0dffa2', 'row-18-asset-714a1ddfcb7c86b10ef46e74',
     'address-2017/part-007.jsonl.gz', 125000, 27400476, 'df0016a9a1de5dd4739bb80120dd6af08a2090ef89f61f2abc1373d714137c71'),
    ('row-18-table-1c6ae1d8190e72b4c9ad36f7', 'row-18-asset-aea44b471b0ff5ccb47a6f22',
     'row-18-table-f68c33caa6c7cfac3cdc16be', 'row-18-asset-ecfd93b52eba3ae4852d494f',
     'address-2017/part-008.jsonl.gz', 125000, 27400543, '3a21f3d7872e653eb86942ac162e77fe1e1594ac01d3727bc8beed3eaed30a22'),
    ('row-18-table-e1d77d6376de37ea93ea2411', 'row-18-asset-9d54c2e1bba9288e05b87655',
     'row-18-table-7f3aabf3515c5e3dfc4fedff', 'row-18-asset-e238b6bdba1794c7bc1afd02',
     'address-2017/part-009.jsonl.gz', 125000, 27384645, '25cead3ad0b7ca79730aa826c8b45b6d7407d919c61e45b1cc53a30b02efca73'),
    ('row-18-table-bbfe67cb705edc4a73e23d1f', 'row-18-asset-bcdfb40783704a8f83a462e5',
     'row-18-table-7127c2565749304a2e67ce8e', 'row-18-asset-2de6409db3320d349faa9d45',
     'address-2017/part-010.jsonl.gz', 37898, 8246827, '1567ece26a3e1ccb932fa9ab730224527b396ab588fa6e324ae38d30b0ce6c9a'),
    ('row-18-table-08f39652a59c7648e5038bad', 'row-18-asset-8bf653f9295b64dca4d6c318',
     'row-18-table-1e25632142a870d97dc76fa6', 'row-18-asset-c772477042a8a364ba42319d',
     'address-2018/part-001.jsonl.gz', 125000, 27360897, '2e440ae60208d886c6c11d300ad0921bb580fe1b76ed69532597857cb63ff9ec'),
    ('row-18-table-95de47c3ffabf12453c50377', 'row-18-asset-6928f73855beb99e340cb2d3',
     'row-18-table-aa33852b3d51950cbe5e5ef7', 'row-18-asset-1c4d5a78acbc0c08540776ff',
     'address-2018/part-002.jsonl.gz', 125000, 27314580, '3d4b05fbb007ca91b3c7de11439427e18c8c2a9c1045c5c9a32db9d63318a753'),
    ('row-18-table-445e0cfcdf0c0fd185bfe942', 'row-18-asset-661d028075d89dca3ba09218',
     'row-18-table-fc0316ea41d09389f7e56d66', 'row-18-asset-cb136f609c84a71c9b274778',
     'address-2018/part-003.jsonl.gz', 125000, 27359878, 'efe372780901272c6453fcdc7ab48d46931b6150496d4f07bba0486814f43770'),
    ('row-18-table-04a3180d569ad09280d69c27', 'row-18-asset-816a6dc30334d67196a53a4d',
     'row-18-table-34f7b80c907ea0066931eaef', 'row-18-asset-0f6c80f0bc335cafa066eef2',
     'address-2018/part-004.jsonl.gz', 125000, 27288369, 'd0b64f565251b0c1741e400dadd6916de2b2266093fc7ebd24a9226a7db8f571'),
    ('row-18-table-af1fdd9b8316bdbff5bea0bf', 'row-18-asset-14d08902c4cfe575631afda5',
     'row-18-table-d2d32fcfc6c6bc949085e289', 'row-18-asset-cae709c1f41f585e9c03fc49',
     'address-2018/part-005.jsonl.gz', 125000, 27294998, '217e5a320f363af22585199d152bc7c3ba300ed93e935e1c9582490d7d73b1c8'),
    ('row-18-table-c8b64542a7ab6ac5a89e29ad', 'row-18-asset-8721ca51ea6d322306543a8f',
     'row-18-table-9ce63f4eca87697d7d02c2a3', 'row-18-asset-25271fbb207691ba0b3c7a59',
     'address-2018/part-006.jsonl.gz', 125000, 27196987, '273e68601be1a85f09980007bbf8420f6c095549d50db453c6063f1b6cd872eb'),
    ('row-18-table-971dd3e64b27be4ae5008537', 'row-18-asset-5a8d77a733a3fcbff4aae7f1',
     'row-18-table-84c0f24e75b5f42f551810b6', 'row-18-asset-916bf994fe254ac772156a5d',
     'address-2018/part-007.jsonl.gz', 125000, 27254433, '460ed6098c65417c191dd2a35fb7e50aeaa6121f1b2d183ce3265d64103b2374'),
    ('row-18-table-936cc6f32a3eff3dcfe615a3', 'row-18-asset-270865e171658ec3924645d9',
     'row-18-table-1fd9123030c526d80772c409', 'row-18-asset-010bc58ea16e3887e987ce8f',
     'address-2018/part-008.jsonl.gz', 125000, 27186923, 'a1488585eb0cd22d346eb805ee7a297ed54e44d68c7e79be94fcadfb7c91986d'),
    ('row-18-table-fba7c0eefed20980ce02a5bb', 'row-18-asset-aff4a25987b689a11d4bc87d',
     'row-18-table-03d2fcd138b7756ab1c949fe', 'row-18-asset-6dff0ef7928253d12910dfd6',
     'address-2018/part-009.jsonl.gz', 125000, 27390607, '0ae7a05fd523232339f79b9ffa094df89905f83ef525e1263adb6dfc68eb5998'),
    ('row-18-table-ea8e66bde19ce70d2f1d2242', 'row-18-asset-90a4da2f33540995cf6998d3',
     'row-18-table-416702304feed773a425b9eb', 'row-18-asset-d5338d103ca3e48bee50dbc1',
     'address-2018/part-010.jsonl.gz', 79935, 17355859, 'e9658d7930ba4942a0d40ced60407e586ed2893addca10c7d500e72271c7dbc3'),
)


def require(ok, message):
    if not ok:
        raise ValueError('CMS occurrence map. '+message)


def readonly(path):
    return closing(sqlite3.connect(Path(path).as_uri()+'?mode=ro',uri=True,timeout=30))


def record(db,kind,key):
    rows = db.execute("SELECT payload FROM records WHERE catalog=? AND identity=? AND source_row=18",
                      (kind,key)).fetchall()
    require(len(rows)==1,'Expected one frozen record for '+key)
    return json.loads(rows[0][0])


def bindings(work):
    """The installed resolver is the authority used by coverage, even for held jobs."""
    try:
        from substancenet_master_cms_occurrences import read_occurrences
    except ModuleNotFoundError as error:
        if error.name!='substancenet_master_cms_occurrences':
            raise
        return {}
    keys = set(read_occurrences(work))
    if not keys:
        return {}
    require(keys=={row[0] for row in PAIRS},'Unexpected credited CMS IDs. No partial associations.')
    result = {}
    with readonly(work/'inputs/catalog.sqlite3') as db, readonly(work/'inputs/restoration.sqlite3') as receipts:
        for alias,occurrence,task,asset,name,count,size,sha in PAIRS:
            old = record(db,'tables',alias)
            new = record(db,'tables',task)
            source = record(db,'assets',occurrence)
            target = record(db,'assets',asset)
            for table,artifact,t,a in ((old,source,alias,occurrence),(new,target,task,asset)):
                require(table['table_id']==t and table['asset_id']==artifact['asset_id']==a and
                        table['name']==artifact['path'] and table['format']==artifact['format']=='jsonl.gz'
                        and table['schema_id']==SCHEMA and table['row_count']==count
                        and artifact['size_bytes']==size,'Frozen part changed for '+t)
            year = name.split('/')[0][-4:]
            require(new['name']==name and target['sha256']==sha and old['edition']==new['edition']==year
                    and old['name'].startswith('private-production/')
                    and old['name'].endswith('/row18-'+year+'/'+name.split('/')[-1])
                    and len(old['evidence'])==1 and old['evidence'][0] in new['evidence'],
                    'Inconsistent private and registered declarations for '+alias)
            # Private census hashes are null. Read the same accepted restoration
            # receipt that connects the private path to the registered part.
            digests = {row[0] for row in receipts.execute(
                'SELECT sha256 FROM receipts WHERE path=? AND size_bytes=?',(source['local_path'],size))}
            if source.get('sha256'):
                digests.add(source['sha256'])
            require(digests=={sha},'Conflicting private receipt for '+alias)
            result[alias] = dict(occurrence_table_id=alias,occurrence_asset_id=occurrence,
                      occurrence_path=source['evidence_reference'],table_id=task,asset_id=asset,
                      schema_id=SCHEMA,source_row=18,part=name,edition=year,rows=count,
                      source_bytes=size,source_sha256=sha,private_sha256=sha,
                      basis='accepted CMS occurrence, restoration digest and shared partition manifest',
                      ordinal_rule='preserve native JSONL ordinal including header offset')
    return result


def signature(links):
    return hashlib.sha256(json.dumps(links,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def connect(index, links, *, attach=False):
    """Store a second identity on each actual locator. Verify both sides on reuse."""
    targets = set()
    saved = {}
    for alias,link in sorted(links.items()):
        task = link['table_id']
        require(task not in targets and alias==link['occurrence_table_id'] and task not in links
                and not index.execute('SELECT 1 FROM tables WHERE table_id=?',(alias,)).fetchone(),
                'Ambiguous or already materialized occurrence '+alias)
        targets.add(task)
        rows = index.execute('''SELECT t.payload,d.payload FROM tables t JOIN documents d
                     ON d.source_document_id=t.source_document_id WHERE t.table_id=?''',(task,)).fetchall()
        require(len(rows)==1,'Missing scan table '+task)
        loc,doc = map(json.loads,rows[0])
        require(loc['table_id']==task and loc['source_row']==18
                and loc['census_asset_id']==doc['census_asset_id']==link['asset_id']
                and loc['source_document_id']==doc['source_document_id']
                and loc['record_namespace'] and loc['row_count']==link['rows']
                and loc['first_native_ordinal']==loc['reader'].get('header_records',0)+1
                and loc['reader']['format']=='jsonl' and not loc.get('ordinal_runs')
                and loc.get('census_schema_id',loc.get('schema_id'))==link['schema_id']
                and doc['artifact']['sha256']==link['source_sha256'],
                'Scan identity, source digest or ordinal range differs for '+task)
        item = dict(link,source_document_id=loc['source_document_id'],record_namespace=loc['record_namespace'],
                    first_native_ordinal=loc['first_native_ordinal'])
        saved[alias] = item
        if attach:
            loc['cms_occurrence'] = item
            index.execute('UPDATE tables SET payload=? WHERE table_id=?',
                          (json.dumps(loc,sort_keys=True,ensure_ascii=False,separators=(',',':')),task))
        else:
            require(loc.get('cms_occurrence')==item,'Source locator differs for '+alias)
    if attach:
        index.execute('INSERT INTO metadata VALUES (?,?)',(KEY,json.dumps(saved,sort_keys=True)))
    else:
        require(read(index)==saved,'Stored CMS links differ from accepted occurrences')
    return saved


def read(index):
    row = index.execute('SELECT value FROM metadata WHERE key=?',(KEY,)).fetchone()
    return json.loads(row[0]) if row else {}

