"""Bind four HRSA HTTP header selectors to their frozen JSON sidecars."""
import hashlib
import json
from pathlib import Path
from typing import NamedTuple


FAMILY = 'row-27-hrsa-headers'
REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
HEADERS = ('content-length', 'content-type', 'date', 'memento-datetime',
           'x-archive-orig-content-length', 'x-archive-src')


class Binding(NamedTuple):
    asset_id: str
    schema_id: str
    pdf_path: str
    pdf_sha256: str
    pdf_size: int
    sidecar_sha256: str
    sidecar_size: int
    fields_sha256: str

    @property
    def source(self):
        return 'snapshots/first-2025-12/row_27/' + self.pdf_path

    @property
    def sidecar(self):
        return self.source + '.sidecar.json'


BINDINGS = {
    'row-27-table-bfea569dab309a6454f9eeaa': Binding(
        'row-27-asset-52dcc9c98822c4e5fc02e191', 'row-27-schema-22f0e0d45b17a51bb32706fa',
        'historical-evidence/20240303095511/D_BCD_HPSA_H1_FederalRegister.pdf',
        '9a9f1782337a86f09cea19b3aa2b865da62a828c2539097f91e633b356d6da0c', 1327521,
        '14abe641f4f8dc6b01eb85d344ea8be48aa68e78bf45043776f25a802bf822b9', 3426,
        '62cf50a0ec829ea6f2fdcaf34997f8bbe0398c48ee3754a247012fa4269f69df'),
    'row-27-table-a2cc8b7c02c87b5af34dbaac': Binding(
        'row-27-asset-12fe2c33b960eb93bec5dbc4', 'row-27-schema-3a9eecf4b8b6768507b32b70',
        'historical-evidence/20240303095514/F_BCD_HPSA_H7_FederalRegister.pdf',
        '6997d37e555c08ca24ae1057dd337f67cb9e183cb7b50fc923e1114b47f851d1', 1234552,
        '535591c62cd3e420b37382c4e9d24929ff36413def061edc01df16abadf5b39d', 3428,
        '8b46a12b7a77796082fd835593871b8fcdca9c2110b5aa5ac594ca9ebdeca603'),
    'row-27-table-eb41c36f9ac78677db9ca16a': Binding(
        'row-27-asset-b780139e71df1b1463269d20', 'row-27-schema-10b6c442d04d1b5afc04650b',
        'historical-evidence/20240929000210/D_BCD_HPSA_H1_FederalRegister.pdf',
        'ddab66504d46c8b5644b2b32a8742e73d9ff5139616c6add4b1f7af2f7bbc98b', 908455,
        'e58bae904255d5890a0b99a4d333a56966a9232fd4b404ea352f75f17bbfb78e', 3423,
        '74dd8b63ee9e41d7ab193172822ec2122822ece733f32f8fde520bdc9c693c87'),
    'row-27-table-7f2a26519c3b738863cb41cf': Binding(
        'row-27-asset-bb0e700e38ea1346ad179931', 'row-27-schema-1c02f5363240f327fa634603',
        'historical-evidence/20240929062104/F_BCD_HPSA_H7_FederalRegister.pdf',
        '51c50c075a678fa0cd9b5ef94f07a492978df691a250a3a4dac43776f2582128', 943958,
        '7b0cc3e0d4e0d026505e7565e78279b47740f84b0e016b5932ab80b91e19d15b', 3425,
        '315c00a6e9ca747563768ae9862281b4020df429b213f5dfbb089db9813b6340'),
}


def selects(table):
    binding = BINDINGS.get(table.get('table_id'))
    return (binding is not None and table.get('row') == 27 and table.get('format') == 'pdf'
            and table.get('asset_id') == binding.asset_id and table.get('schema_id') == binding.schema_id
            and table.get('name') == 'retrieval_receipt' and table.get('schema_complete') is True
            and table.get('profile_method') == 'retained metadata' and table.get('row_count') is None
            and table.get('archive_member') is None and table.get('json_container') is None)


def describe(table, asset, schema, store):
    """Read only the HTTP response header object. The PDF remains a separate source."""
    if not selects(table):
        raise ValueError('Unexpected HRSA receipt selector')
    task = table['table_id']
    binding = BINDINGS[task]
    name = Path(binding.pdf_path).name
    details = asset.get('metadata') or {}
    if (asset.get('asset_id') != binding.asset_id or asset.get('row') != 27
            or asset.get('role') != 'documentation' or asset.get('format') != 'pdf'
            or asset.get('logical_original') is not False or asset.get('path') != binding.pdf_path
            or asset.get('evidence_reference') != binding.source or binding.sidecar not in asset.get('evidence', ())
            or asset.get('sha256') != binding.pdf_sha256 or asset.get('size_bytes') != binding.pdf_size
            or details.get('file_name') != name or details.get('file_bytes') != binding.pdf_size
            or set(asset.get('recorded_table_ids', ())) != {task}):
        raise ValueError('HRSA PDF catalog identity differs from the frozen receipt binding')

    # The table cites the prepared copy. The field records cite the snapshot.
    # Pin all six original field declarations, including IDs, order and evidence.
    declarations = schema.get('fields')
    encoded = json.dumps(declarations, sort_keys=True, separators=(',', ':')).encode('utf-8')
    evidence = table.get('evidence')
    if (schema.get('row') != 27 or schema.get('schema_id') != binding.schema_id
            or not isinstance(evidence, list) or len(evidence) != 1
            or schema.get('evidence') != [binding.sidecar, *evidence]
            or hashlib.sha256(encoded).hexdigest() != binding.fields_sha256):
        raise ValueError('HRSA receipt evidence or census fields changed')

    path = Path(store.file(binding.sidecar, revision=REV, sha256=binding.sidecar_sha256,
                           size_bytes=binding.sidecar_size))
    raw = path.read_bytes()
    if len(raw) != binding.sidecar_size or hashlib.sha256(raw).hexdigest() != binding.sidecar_sha256:
        raise ValueError('HRSA receipt differs from the frozen sidecar')
    document = json.loads(raw)
    receipt = document['retrieval_receipt']
    headers = receipt['headers']
    if (document['source_row'] != 27 or document['snapshot'] != 'first-2025-12'
            or document['archive_capture_timestamp'] != Path(binding.pdf_path).parent.name
            or document['file_name'] != name or receipt['local_response_file'] != name
            or document['file_bytes'] != binding.pdf_size or receipt['file_bytes'] != binding.pdf_size
            or document['sha256'] != binding.pdf_sha256 or receipt['sha256'] != binding.pdf_sha256
            or document['eligible_for_dated_analysis'] is not False or document['observation_as_of'] is not None
            or receipt['verified_observation_as_of'] is not None or tuple(headers) != HEADERS
            or [(f['position'], f['name'], f['description']) for f in declarations]
            != [(i, key, headers[key]) for i, key in enumerate(HEADERS)]):
        raise ValueError('HRSA sidecar does not describe the selected PDF and its HTTP headers')

    fields = [dict(field, native_name=field['name'], native_position=field['position'] + 1,
                   census_native_position=field['position'], census_position_convention='zero_based')
              for field in declarations]
    provenance = dict(census_asset=asset, census_table_id=task, source_role='metadata',
                      logical_original=False, retained_source_reference=binding.sidecar,
                      preservation_path=binding.sidecar, retained_sha256=binding.sidecar_sha256,
                      retained_size_bytes=binding.sidecar_size, upstream_lineage_status='incomplete',
                      physical_conversion_scope='Archived HTTP response headers only')
    return dict(source_row=27, source_occurrence_id=binding.asset_id, table_id=task,
                schema_id=binding.schema_id, fields=fields, lineage=dict(level='direct_record_field'),
                native_table=dict(kind='json_container', name=table['name'], json_pointer='/retrieval_receipt/headers'),
                reader=dict(format='json_object', encoding='utf-8', json_path=['retrieval_receipt', 'headers'],
                            max_document_characters=binding.sidecar_size),
                artifact=dict(asset_id=binding.asset_id, path=str(path), source_path=binding.sidecar,
                              sha256=binding.sidecar_sha256, identity_basis='verified_sha256',
                              verification=store.cache.verification(path)),
                metadata=dict(census_table=table, census_schema=schema, source_provenance=provenance,
                              source_role='metadata', logical_original=False, release_eligible=False,
                              upstream_lineage_status='incomplete', eligible_for_dated_analysis=False,
                              observation_as_of=None))
