"""Bind the 12 frozen FCC API bundles and their metadata selectors."""
import hashlib
import json
from pathlib import Path
import re
from typing import NamedTuple


REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
PREFIX = 'snapshots/first-2025-12/row_50/api-pages/'
PAGE = re.compile(r'(?:partitions/p[0-9]{4}/)?pages/page-[0-9]{6}\.json\.gz')
CURSOR = re.compile(r'row-[a-z0-9]{4}[-._~][a-z0-9]{4}[-._~][a-z0-9]{4}')
SHA256 = re.compile('[0-9a-f]{64}')


class Binding(NamedTuple):
    asset_id: str
    name: str
    date: str
    pages_id: str
    pages_schema: str
    identity_id: str
    identity_schema: str
    archive_sha256: str
    archive_size: int
    sidecar_sha256: str
    sidecar_size: int
    release_id: int
    page_count: int
    rows: int
    start_cursor: str | None

    @property
    def dataset(self):
        return self.name[4:13]

    @property
    def sidecar(self):
        return PREFIX + self.dataset + '/' + self.name + '.sidecar.json'


# The FCC snapshot, census IDs and exact Git sidecar bytes are all from REV.
BINDINGS = {b.asset_id: b for b in (
    Binding('row-50-asset-21288c91bbdcdf1912e5a19f', 'fcc-9r8r-g7ut-api-pages-0001.tar', '2017-06-30',
            'row-50-table-f14d36cd1e7eefeead3fe60e', 'row-50-schema-4d72e7dd2b545dd7d77353cb',
            'row-50-table-bfe92db53b13822d3660345c', 'row-50-schema-511646d599f080387c42151b',
            '77eef04f2fce8e56683e4732c371506302e40037b2bf5af0d0a4177fd9d38e91', 1898280960,
            '78b0f39777faef9d5dbc8f1e21f887f2b7f176495544b0fa59b5bdfc41ac7625', 3107480,
            863490715, 807, 40350000, None),
    Binding('row-50-asset-e0a31c6ac3379af40b48d525', 'fcc-9r8r-g7ut-api-pages-0002.tar', '2017-06-30',
            'row-50-table-d3d642aa7c37c5c37020e2b2', 'row-50-schema-4d72e7dd2b545dd7d77353cb',
            'row-50-table-10ea98caafed72897bdf3d99', 'row-50-schema-511646d599f080387c42151b',
            '2f60130590b358c5eda93571ea82291cff7c500ef627484d0e7d6823bff9a12e', 1403258880,
            '0b240fc96f805cded8fe35fcd2c3eb84a2c639e839cfff4135e4bfb51f67a787', 2299668,
            863493641, 597, 29818830, 'row-pbi4_z8tf-ud5v'),
    Binding('row-50-asset-0755f9e57acbf4af5a9c98ad', 'fcc-c67e-jknh-api-pages-0001.tar', '2019-06-30',
            'row-50-table-4727be96f51191cfb9580879', 'row-50-schema-4d72e7dd2b545dd7d77353cb',
            'row-50-table-d4dd2ab28b62dbc85c951361', 'row-50-schema-511646d599f080387c42151b',
            'ce364a5393e26c8940288d06aaf3e167cf865f484fbcd6a9f9b8faa0a2626046', 1899202560,
            '4bdeda0670102b9b3ab2bfa528d171bb7aa51e28dfcb9c84b2ceb5af4c38a1f1', 3576454,
            868008214, 911, 42226468, None),
    Binding('row-50-asset-199809927f6457fc479decec', 'fcc-c67e-jknh-api-pages-0002.tar', '2019-06-30',
            'row-50-table-0b802a5bf16547aef2f455dd', 'row-50-schema-4d72e7dd2b545dd7d77353cb',
            'row-50-table-3cb161a19785a256a34e424b', 'row-50-schema-511646d599f080387c42151b',
            '78b450c32ae4e58a3744e76bd7f3ec6cd51448014202f0ac07e608aa43dce2b1', 865075200,
            'e64d3443b1d304e6836a53db538ea33ead0c5887d8e9770f8edb627875185a09', 3600931,
            868012765, 866, 30519810, None),
    Binding('row-50-asset-5805672da6f28ead838348cf', 'fcc-ehbi-rr4z-api-pages-0001.tar', '2018-06-30',
            'row-50-table-da9b274a699a40f78755d252', 'row-50-schema-4d72e7dd2b545dd7d77353cb',
            'row-50-table-46e92046b17e5af86811f61c', 'row-50-schema-b16863e742e961ca425fedc4',
            '7dcd275584101a83f7f8b94d7df9d85a3d0804c1fff91132883886a8b7db7566', 1350451200,
            'cfa2a979c83595cec0ef6e50f995472aa6c7def0730a9946a6155fb1876a5cb0', 5361701,
            863912179, 1391, 69548702, None),
    Binding('row-50-asset-4bb3de420d11dbe6380b1c0e', 'fcc-hicn-aujz-api-pages-0001.tar', '2020-12-31',
            'row-50-table-a866be38093e1df32f1f1e15', 'row-50-schema-4e3cbf7615b3a049e3a433cb',
            'row-50-table-46d50369f1b428856a402347', 'row-50-schema-af893e38b294afa4f44bbac3',
            'ed28f52db3bdcbe0a306503d54c5371993c8264b8aa3c36e8e52402e19106c0d', 1444597760,
            '99c43f9d284a72b881115e3ca732fe69f4723a49b8b3822a444efe085e322fcd', 5706486,
            868051052, 1506, 75297642, None),
    Binding('row-50-asset-9c6ee600ab3b908b04f4358c', 'fcc-jdr4-3q4p-api-pages-0001.tar', '2021-06-30',
            'row-50-table-ac40af0e4ba8144e1e289594', 'row-50-schema-4e3cbf7615b3a049e3a433cb',
            'row-50-table-a71c3608e1892da86a041be1', 'row-50-schema-af893e38b294afa4f44bbac3',
            '444413267ae51cd1e99b3e27655e073f182eb247841be8f706b718d8cf8202e5', 1899161600,
            'f5e674f5b83ee46ea08aed753dd86dd9f79700e9c01b9fc2a75ed13bf474956d', 4780788,
            868071253, 1262, 52653784, None),
    Binding('row-50-asset-ce343e05db9a68f6aa0c4e1c', 'fcc-jdr4-3q4p-api-pages-0002.tar', '2021-06-30',
            'row-50-table-4dc15c86caf34c68f4a48877', 'row-50-schema-4e3cbf7615b3a049e3a433cb',
            'row-50-table-e2e80554b5a3cb9684b43958', 'row-50-schema-af893e38b294afa4f44bbac3',
            'e2356ea7d3690a4865c7b18ee79ee0b2a13a01fce062633378986d0bd2926607', 668108800,
            '24682f95a7526583b723e07a57e747ece37703d22d736ce4533cfc8f8537267a', 2572873,
            868073733, 663, 25408299, 'row-9i9y~xka2.tirf'),
    Binding('row-50-asset-a28fdcdd46776fdbfa5e256c', 'fcc-kydr-hyy5-api-pages-0001.tar', '2018-12-31',
            'row-50-table-5551b5b09bbe3937d1aa94ab', 'row-50-schema-4d72e7dd2b545dd7d77353cb',
            'row-50-table-2de64f1a83b0c32a7f293c28', 'row-50-schema-511646d599f080387c42151b',
            'ee7fa300689fadbfe38b76b42a3e112c7487449cb8c64e8d7c8ece0c84d04ebc', 1375498240,
            '79dd22356e3c8ce921657d7e9f27e3ba1810f7a6420ae3a63f32791125a8cd98', 5448147,
            866511135, 1416, 70767192, None),
    Binding('row-50-asset-6cef8be5ef88eff02f1bfef7', 'fcc-pp56-kd4g-api-pages-0001.tar', '2020-06-30',
            'row-50-table-0c7818ed48062926d28e0297', 'row-50-schema-4e3cbf7615b3a049e3a433cb',
            'row-50-table-1658839418faa7ef60ab3c9e', 'row-50-schema-af893e38b294afa4f44bbac3',
            'e54d0e251142d4ad21b220aecd2a75cc8d5d40f5b947c84a674ef5e37c0698af', 1427793920,
            '2049b472704cd5237d47311d1f35e04e5c2724bbc48fd8aa0db6d7e86e20a125', 5601297,
            868016586, 1477, 73821385, None),
    Binding('row-50-asset-c1dcc7050a796e6518cdeae4', 'fcc-whue-6pnt-api-pages-0001.tar', '2019-12-31',
            'row-50-table-aad019fa7d42289418d45088', 'row-50-schema-4e3cbf7615b3a049e3a433cb',
            'row-50-table-24c2252cec136946deee9466', 'row-50-schema-af893e38b294afa4f44bbac3',
            'c2265623561a000ef2b9abb8f5c813dd45265e0c7fe6acf89b4315e353551d3a', 1899776000,
            'ba64ccbb0105294658d4413d83aabbab08464a5212716e9b26bb83685901c090', 5030026,
            868069235, 1322, 55269544, None),
    Binding('row-50-asset-de16fca045de0e45e920cb99', 'fcc-whue-6pnt-api-pages-0002.tar', '2019-12-31',
            'row-50-table-26c3052895503f1522e68ce9', 'row-50-schema-4e3cbf7615b3a049e3a433cb',
            'row-50-table-6136ed6fd1770d8b0acd24ee', 'row-50-schema-af893e38b294afa4f44bbac3',
            'e6abbfd6ef67dbeb9c1278ebe03c13cc26999c0ec81846615410b5034f51e500', 472442880,
            '8d26057f3c7f74f0d3b8ea4636ba7ad043521ae68418aed2bf212e83bc7b4197', 1782742,
            868071264, 459, 17945833, 'row-pdck-uted_6y2z'),
)}


def route_for(table):
    """Select only the observation and metadata records for these exact bundles."""
    b = BINDINGS.get(table.get('asset_id'))
    if (not b or table.get('row') != 50 or table.get('format') != 'tar'
            or table.get('schema_complete') is not True or table.get('evidence') != [b.sidecar]
            or table.get('coverage') != {'source_observation_date': b.date}):
        return None
    record = tuple(table.get(key) for key in ('table_id', 'schema_id', 'name', 'archive_member', 'row_count'))
    if record == (b.pages_id, b.pages_schema, b.name, None, b.rows):
        return 'fcc_pages'
    if record == (b.identity_id, b.identity_schema, 'metadata_identity', 'metadata_identity', None):
        return 'fcc_identity'
    return None


def _check_document(doc, b, schema, route):
    identity = doc['metadata_identity']
    columns = identity['columns']
    fields = doc['fields']
    pages = doc['pages']
    if (doc['version'] != '2026-12-fcc-api-pages-1' or doc['snapshot'] != 'first-2025-12'
            or doc['source_row'] != 50 or doc['dataset_id'] != b.dataset
            or doc['source_observation_date'] != b.date or doc['file_name'] != b.name
            or doc['file_bytes'] != b.archive_size or doc['sha256'] != b.archive_sha256
            or doc['source_address'] != f'https://opendata.fcc.gov/resource/{b.dataset}.json'
            or doc['release_asset_id'] != b.release_id or len(pages) != b.page_count
            or identity['dataset_id'] != b.dataset or type(identity['rowsUpdatedAt']) is not int
            or fields != [col['fieldName'] for col in columns] or len(set(fields)) != len(fields)):
        raise ValueError('FCC archive identity or page inventory changed')
    expected = [(i, col['fieldName'], col['dataTypeName'] if route == 'fcc_identity' else None)
                for i, col in enumerate(columns)]
    if [(f['position'], f['name'], f.get('data_type')) for f in schema['fields']] != expected:
        raise ValueError('FCC field positions, names or declarations changed')
    seen = set()
    rows = 0
    previous = None
    for page in pages:
        path = page['file']
        # A new partition restarts pagination. The first page may continue a
        # sequence from the previous TAR, even in the middle of a partition.
        start = b.start_cursor if previous is None else (
            previous['end_cursor'] if path.rpartition('/')[0] == previous['file'].rpartition('/')[0] else None)
        if (not PAGE.fullmatch(path) or path in seen or page['metadata_identity'] != identity
                or page['storage_encoding'] != 'gzip' or page['response']['http_status'] != 200
                or page['response']['bytes'] != page['bytes'] or page['bytes'] <= 0
                or type(page['rows']) is not int or not 0 < page['rows'] <= 50000
                or not SHA256.fullmatch(page['sha256']) or not SHA256.fullmatch(page['decoded_sha256'])
                or page['start_cursor'] != start or not CURSOR.fullmatch(page['first_cursor'])
                or not CURSOR.fullmatch(page['end_cursor'])):
            raise ValueError(f'FCC sidecar page binding changed at {path}')
        seen.add(path)
        rows += page['rows']
        previous = page
    if rows != b.rows:
        raise ValueError('FCC page sum differs from the frozen table count')


def bind(store, table, asset, schema):
    """Return verified metadata only. Do not open or stage the TAR."""
    route = route_for(table)
    if not route:
        raise ValueError('Unexpected FCC table selector')
    b = BINDINGS[table['asset_id']]
    if (asset.get('asset_id') != b.asset_id or asset.get('row') != 50
            or asset.get('role') != 'original' or asset.get('format') != 'tar'
            or asset.get('sha256') != b.archive_sha256 or asset.get('size_bytes') != b.archive_size
            or asset.get('path') != b.name or b.sidecar not in asset.get('evidence', ())
            or set(asset.get('recorded_table_ids', ())) != {b.pages_id, b.identity_id}
            or schema.get('row') != 50 or schema.get('schema_id') != table['schema_id']):
        raise ValueError('FCC asset or schema does not match the selected table')
    path = Path(store.file(b.sidecar, revision=REV, sha256=b.sidecar_sha256, size_bytes=b.sidecar_size))
    raw = path.read_bytes()
    if len(raw) != b.sidecar_size or hashlib.sha256(raw).hexdigest() != b.sidecar_sha256:
        raise ValueError('FCC sidecar does not match the frozen Git bytes')
    doc = json.loads(raw)
    try:
        _check_document(doc, b, schema, route)
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError('Malformed FCC sidecar or schema') from error
    return path, doc
