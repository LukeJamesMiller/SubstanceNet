"""Bind retained ACS collection metadata to the exact remote originals."""
import re

TEMPLATE = '2016_5yr_Summary_FileTemplates.zip'
GEOGRAPHY = '2016_ACS_Geography_Files.zip'
DATA = '5YRData.zip'
CATALOG = '2020-2024/shared/table-catalog.json'
DICTIONARY = '2012-2016/template-dictionary.json.gz'
DESCRIPTORS = {TEMPLATE + '.sidecar.json', GEOGRAPHY + '.sidecar.json', DATA + '.reassembly.json', CATALOG}
RECEIPT = re.compile(r'2020-2024/([BC]\d{5,6}[A-Z]*)/receipt\.json')


def bind(assets, documents, dictionary, receipts, schema, table):
    def recorded_count(value):
        return value if type(value) is int and value >= 0 else None

    def archive(name, suffix):
        asset = assets.get(name)
        doc, ref = documents.get(name + suffix, ({}, None))
        if asset and asset.get('sha256') and asset['sha256'] == doc.get('sha256') and doc.get('file_name') == name:
            return asset, doc, doc.get('profile', {}), ref
        return None, {}, {}, None

    templates, _, profile, ref = archive(TEMPLATE, '.sidecar.json')
    if templates and profile.get('members') and profile.get('workbook_count'):
        templates['census_documentary_disposition'] = {
            'reason': 'Native workbook templates describe the release; they are not observation tables.',
            'evidence': [ref], 'recorded_archive_profile': profile}

    geography, doc, profile, ref = archive(GEOGRAPHY, '.sidecar.json')
    if geography and dictionary:
        layout, layout_ref = dictionary
        sheets = layout.get('sheets', [])
        if len(sheets) == 1 and sheets[0].get('name') == 'geographytemplate':
            rows = sheets[0].get('rows', [])
            if len(rows) >= 2 and len(rows[0]) == len(rows[1]) == profile.get('csv_columns') == 53:
                fields = [{'name': name if name != 'BLANK' else f'BLANK_{i}', 'source_name': name,
                           'source_position': i, 'description': meaning, 'storage_type': 'text'}
                          for i, (name, meaning) in enumerate(zip(*rows[:2]), 1)]
                count = recorded_count(profile.get('csv_rows'))
                table(geography, schema(fields, layout_ref, default_type='text'), doc, ref,
                      label='geo/*.csv', count=count, row_count=count,
                      row_count_evidence='Recorded' if count is not None else 'Unknown', recorded_archive_profile=profile,
                      representation_scope='CSV layout and counts only; TXT and XLSX layouts not validated by collection',
                      schema_binding='2016 geography template and independently recorded CSV width')

    data, doc, profile, ref = archive(DATA, '.reassembly.json')
    catalog, catalog_ref = documents.get(CATALOG, ({}, None))
    if not data or not catalog:
        return
    expected = {name for name in profile.get('members', []) if not name.endswith('/')}
    if not expected or expected != {entry.get('member') for entry in catalog.values()} or len(expected) != len(catalog):
        return
    # Validate all links before registering any table: partial bindings must not
    # mark the whole archive complete. No archive or Parquet payload reads.
    bindings = []
    for name, entry in catalog.items():
        receipt, receipt_ref = receipts.get(name, ({}, None))
        original = receipt.get('provenance', {}).get('originals', {}).get(DATA, {})
        names = entry.get('fields_in_source_order', [])
        mapping = entry.get('field_map', {})
        if (original.get('sha256') != data['sha256'] or receipt.get('table_id') != name
                or receipt.get('member') != entry['member'] or not entry.get('member_zip_crc32')
                or receipt.get('member_zip_crc32') != entry['member_zip_crc32']
                or not names or names[0] != 'GEO_ID' or len(names) != len(mapping) + 1 or set(names[1:]) != set(mapping)):
            return
        bindings.append((entry, names, mapping, receipt, receipt_ref))
    for entry, names, mapping, receipt, receipt_ref in bindings:
        fields = [{'name': 'GEO_ID', 'description': 'Native ACS geography identifier', 'storage_type': 'text'}]
        fields.extend({'name': name, 'storage_type': 'text',
                       'description': f"{mapping[name]['measure']} for table shell line {mapping[name]['shell_id']}"}
                      for name in names[1:])
        count = recorded_count(receipt.get('source_member_rows'))
        table(data, schema(fields, catalog_ref, default_type='text'), receipt['provenance'], receipt_ref,
              label=entry['member'], count=count, row_count=count,
              row_count_evidence='Recorded' if count is not None else 'Unknown',
              member_bytes=entry.get('member_bytes'), archive_inventory_evidence=ref,
              schema_binding='Native ordered headers and shell references linked by member name, CRC and original SHA-256',
              representation_scope='Original member, including noncounty rows; county marker counts do not describe the full member')
