"""Bind retained profile selectors to one native JSON object per occurrence."""
import hashlib
import json
from pathlib import Path
from typing import NamedTuple


REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
SNAPSHOT = 'snapshots/first-2025-12/'


class Binding(NamedTuple):
    row: int
    asset_id: str
    schema_id: str
    source: str
    sha256: str
    size: int
    name: str | None


def _hud(year):
    return Binding(
        5, 'row-05-asset-7261842c00549b518171b94e', 'row-05-schema-443c94dca79c58e43e1aae6c',
        SNAPSHOT + 'row_05/national-archive-profile.json',
        '5066d6bac05b5a7d38fcb314fd9d251b3a066ca1751aecb0f46436183443c670', 4128,
        f'CoC_GIS_National_Boundary_20{year}.zip/layers/FY{year}_CoC_National_Bnd')


def _cdc(asset_id, *, private=False):
    name = 'miov-evidence/psx4-wq38.profile.json'
    return Binding(
        11, asset_id, 'row-11-schema-52220cfe75af49c70fc044d8', SNAPSHOT + 'row_11/' + name,
        '0dc0a4b48ff58f5eb0b4a6f035c8625b73e2254c84fc9489050cd22f077b0da8', 21464,
        None if private else name)


BINDINGS = {
    'row-05-table-4c410756928d7d25fad143f3': _hud(23),
    'row-05-table-96d25053ac35425230a966d6': _hud(24),
    'row-05-table-4f8583118c92c1a1656d0792': _hud(25),
    'row-11-table-adad263164b12dca14a6b09f': _cdc('row-11-asset-15870ff7769c9491fe0d27f0'),
    'row-11-table-7c4829bae4b5e6a517e470c4': _cdc('row-11-asset-29cef85116646d2589e885e3', private=True),
    'row-36-table-a642393241a8a91082f71080': Binding(
        36, 'row-36-asset-cc91a52ebef5fd5a64e1637c', 'row-36-schema-9a02704ac86d56957d12124d',
        SNAPSHOT + 'row_36/layout.json',
        '77907ffd8e517d3d078850a2210cab9a37ea5fac330c05e8b3a01cb6f45d35f1', 1197, 'CAINC35.zip'),
    'row-49-table-90e01b95c25d9e6f275e5500': Binding(
        49, 'row-49-asset-59f2ac1a0c9904c158f915a0', 'row-49-schema-9c5978f4b2c7372bc3cdf031',
        SNAPSHOT + 'row_49/variables-2013.json',
        '8a8cc9acc20f9894e18bf7b103eec1288d4d05e06c25249f4a2a1e5818ce0c97', 785, 'variables-2013.json'),
    'row-49-table-1b19b405b15e159a80cb4d61': Binding(
        49, 'row-49-asset-cc477675ef690eff21f9c640', 'row-49-schema-4c27d8e9229a93f02b58fa84',
        SNAPSHOT + 'row_49/variables-2023.json',
        '038cac24681057ed059c271915960e6b9edcd82d6348f76e7be01f64cffb4bfb', 879, 'variables-2023.json'),
    'row-61-table-d7f0e20bfd2dcf371d3d756a': Binding(
        61, 'row-61-asset-ca70bd0031df98108c6f2fd8', 'row-61-schema-e6800094935e5e9cee48df07',
        SNAPSHOT + 'row_61/climdiv-tmpccy-v1.0.0-20261207.sidecar.json',
        '996148b4d1b1ad6193efd712e7a4488516f617bf6be0bae832cfee9f8bd02058', 2686, 'request'),
}

# Pin the full declarations, including field order, IDs and evidence references.
SCHEMA_DIGESTS = {
    'row-05-schema-443c94dca79c58e43e1aae6c': '6c055d1cb999f08b3389cf9328d18a254d9e99077b28e83f4a1a392ac8551d2c',
    'row-11-schema-52220cfe75af49c70fc044d8': 'a9b82e4c9dc4c4dcf7d080552fd5f739238aeaefc13a6ab1b3eb71324732ab4e',
    'row-36-schema-9a02704ac86d56957d12124d': '410b37c3450537c6be8acc4e1cfe8ffef761b773328c48c0f7eca484d771a307',
    'row-49-schema-9c5978f4b2c7372bc3cdf031': 'b3053814fae53d1a2dac5e884bf9d551a9b825af9dbf66fe5f99fd53b4188c6c',
    'row-49-schema-4c27d8e9229a93f02b58fa84': 'f4300f7843b08415f902dc1b2c26c98ebd98b91ec7b2476e70832e344dec9607',
    'row-61-schema-e6800094935e5e9cee48df07': '7d7b426ff57967df5c8bd8d1abac6815a720601d8d18172f0fcff72aaa106688',
}


def family(row):
    return f'row-{row:02d}-retained-profile'


def selects(table):
    binding = BINDINGS.get(table.get('table_id'))
    if binding is None:
        return False
    name = table.get('name')
    if binding.name is None:
        # The second CDC occurrence has a private catalog path as its selector.
        if (not isinstance(name, str) or hashlib.sha256(name.encode()).hexdigest()
                != 'f094f45ade935b2d51235d42bd94f622aaf8bc943924d650a46561011c2ebf52'):
            return False
    elif name != binding.name:
        return False
    return (table.get('row') == binding.row and table.get('asset_id') == binding.asset_id
            and table.get('schema_id') == binding.schema_id
            and table.get('format') == {36: 'zip', 61: '0-20261207'}.get(binding.row, 'json')
            and table.get('profile_method') == 'retained metadata'
            and table.get('schema_complete') is (binding.row in (36, 61))
            and table.get('row_count') is None and table.get('archive_member') is None
            and table.get('json_container') is None)


def _digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(encoded).hexdigest()


def _occurrence(binding, table, asset, schema, index):
    """Verify the census occurrence separately from the JSON bytes used for reading."""
    parent = binding.row in (36, 61)
    private = binding.name is None
    source = table['name'] if private else binding.source
    evidence = schema['evidence'][1] if binding.row == 61 else source
    recorded = {task for task, item in BINDINGS.items() if item.asset_id == binding.asset_id}
    if (asset.get('asset_id') != binding.asset_id or asset.get('row') != binding.row
            or asset.get('product_id') != table.get('product_id') or asset.get('format') != table['format']
            or asset.get('role') != ('original' if parent else 'metadata')
            or asset.get('logical_original') is not parent or table.get('evidence') != [evidence]
            or set(asset.get('recorded_table_ids', ())) != recorded):
        raise ValueError('Retained profile census occurrence or evidence changed')
    if private:
        # The catalog lacks a digest. Pin both recorded paths and require a unique
        # digest for this exact preservation path and size before reusing Git bytes.
        if (asset.get('path') != source or asset.get('evidence_reference') != source
                or asset.get('sha256') is not None or asset.get('size_bytes') != binding.size
                or _digest(asset.get('evidence')) != 'e280f6e28f7f8d2a1304b3bb4b220bf14298ba7635d2695a8ba755d7b8a48659'):
            raise ValueError('Private CDC profile occurrence differs from the frozen catalog')
        preserved, = asset['evidence']
        digests = {item['sha256'] for item in index.candidates(path=preserved, size_bytes=binding.size)
                   if item.get('path') == preserved}
        if digests != {binding.sha256}:
            raise ValueError('Private CDC profile lacks a unique matching preservation digest')
        return source, preserved
    if binding.row == 36:
        reference = SNAPSHOT + 'row_36/CAINC35.zip'
        digest, size = 'c4750efcb4a461a17fd6c4d1edfc815cf04c7f4bd1fa2c0d9712fbffacd5c89e', 22604331
    elif binding.row == 61:
        reference = source.removesuffix('.sidecar.json')
        digest, size = '69183a4493a51af39f9b977c21ac4fa550ecba38c9f8ac3d0ec37c2eab8958ca', 40923036
        if source not in asset.get('evidence', ()):
            raise ValueError('NOAA catalog does not reference the request sidecar')
    else:
        reference, digest, size = source, binding.sha256, binding.size
    if (asset.get('evidence_reference') != reference or asset.get('sha256') != digest
            or asset.get('size_bytes') != size
            or asset.get('path') != reference.removeprefix(SNAPSHOT + f'row_{binding.row:02d}/')):
        raise ValueError('Retained profile or parent file identity differs from the frozen catalog')
    return source, source


def _layout(binding, table, asset, schema, document):
    """Select native properties in file order. Nested values remain JSON lexemes."""
    selector = []
    record = document
    declarations = schema['fields']
    names = [field['name'] for field in declarations]
    if binding.row == 5:
        selector = binding.name.split('/')
        for key in selector:
            record = record[key]
        if tuple(record) != ('fields', 'geometries') or record['fields'] != names:
            raise ValueError('HUD layer profile differs from its census declaration')
    elif binding.row == 11:
        if len(record) != 43 or [column['fieldName'] for column in record['columns']] != names:
            raise ValueError('CDC publisher profile differs from its census declaration')
    elif binding.row == 36:
        if (record['header'] != names or record['input_sha256'] != asset['sha256']
                or record['member'] not in {item['name'] for item in asset['archive_inventory']['members']}):
            raise ValueError('BEA layout does not describe the selected archive')
    elif binding.row == 61:
        selector = ['request', 'headers']
        record = document['request']['headers']
        if (document['source_row'] != 61 or document['snapshot'] != 'first-2025-12'
                or document['file_name'] != asset['path'] or document['sha256'] != asset['sha256']
                or document['file_bytes'] != asset['size_bytes']
                or list(record.values()) != [field['description'] for field in declarations]):
            raise ValueError('NOAA request sidecar does not describe the selected file and headers')

    if binding.row in (49, 61):
        if list(record) != names:
            raise ValueError('Retained dictionary or headers differ from the census fields')
        fields = [dict(field, native_name=field['name'], native_position=field['position'] + 1,
                       census_native_position=field['position'], census_position_convention='zero_based')
                  for field in declarations]
        return selector, binding.schema_id, fields

    # HUD, CDC and BEA census schemas describe the data discussed in the profile.
    # Preserve those declarations separately from the physical profile fields.
    schema_id = table['table_id'] + '-profile-v1'
    fields = [dict(field_id=f'{schema_id}-field-{position}', native_name=name, native_position=position)
              for position, name in enumerate(record, 1)]
    return selector, schema_id, fields


def describe(table, asset, schema, store, index):
    if not selects(table):
        raise ValueError('Unexpected retained profile selector')
    task = table['table_id']
    binding = BINDINGS[task]
    if _digest(schema) != SCHEMA_DIGESTS[binding.schema_id]:
        raise ValueError('Retained profile census schema or field evidence changed')
    source, preserved = _occurrence(binding, table, asset, schema, index)
    path = Path(store.file(binding.source, revision=REV, sha256=binding.sha256, size_bytes=binding.size))
    raw = path.read_bytes()
    if len(raw) != binding.size or hashlib.sha256(raw).hexdigest() != binding.sha256:
        raise ValueError('Retained JSON differs from the frozen profile')
    selector, schema_id, fields = _layout(binding, table, asset, schema, json.loads(raw))
    reader = dict(format='json_object', encoding='utf-8', max_document_characters=binding.size)
    if selector:
        reader['json_path'] = selector
    provenance = dict(census_table_id=task, source_role='metadata', logical_original=False,
                      retained_source_reference=source, preservation_path=preserved,
                      snapshot_path=binding.source, retained_sha256=binding.sha256,
                      retained_size_bytes=binding.size, upstream_lineage_status='incomplete',
                      physical_conversion_scope='One retained JSON metadata object')
    metadata = dict(census_table=table, census_schema=schema, source_provenance=provenance,
                    source_role='metadata', logical_original=False, release_eligible=False,
                    upstream_lineage_status='incomplete', eligible_for_dated_analysis=False)
    if binding.row in (36, 61):
        metadata['parent_census_asset'] = asset
    else:
        provenance['census_asset'] = asset
    if binding.name is None:
        metadata['private_input_review_pending'] = True
    return dict(source_row=binding.row, source_occurrence_id=binding.asset_id, table_id=task,
                schema_id=schema_id, fields=fields, lineage=dict(level='direct_record_field'),
                native_table=dict(kind='json_container', name=table['name'],
                                  json_pointer=''.join('/' + key for key in selector)),
                artifact=dict(asset_id=binding.asset_id, path=str(path), source_path=source,
                              sha256=binding.sha256, identity_basis='verified_sha256',
                              verification=store.cache.verification(path)),
                reader=reader, metadata=metadata)
