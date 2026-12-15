"""Bind retained ACS collection metadata to the exact remote originals."""
import re
from collections import defaultdict

TEMPLATE = '2016_5yr_Summary_FileTemplates.zip'
GEOGRAPHY = '2016_ACS_Geography_Files.zip'
DATA = '5YRData.zip'
CATALOG = '2020-2024/shared/table-catalog.json'
DICTIONARY = '2012-2016/template-dictionary.json.gz'
DESCRIPTORS = {TEMPLATE + '.sidecar.json', GEOGRAPHY + '.sidecar.json', DATA + '.reassembly.json', CATALOG}
SEQUENCE = 'All_Geographies_Not_Tracts_Block_Groups.tar.gz'
TEXT = ('ACS20245YR_Table_Shells.txt', 'Geos20245YR.txt')
DESCRIPTORS.update({SEQUENCE + '.reassembly.json', *(name + '.sidecar.json' for name in TEXT)})
NATIVE_SEQUENCE = re.compile(r'.*/([em])20165([a-z]{2})(\d{4})000\.txt')
RECEIPT = re.compile(r'2020-2024/([BC]\d{5,6}[A-Z]*)/receipt\.json')


def bind_sequences(asset, doc, profile, ref, links, table):
    members = profile.get('member_bytes', {})
    auxiliary = profile.get('auxiliary_member_bytes', {})
    comparison = profile.get('auxiliary_comparison', {})
    canonical = comparison.get('canonical_member')
    if (not members or len(auxiliary) != 1 or set(members) & set(auxiliary)
            or profile.get('members_screened') != len(members) + len(auxiliary)
            or comparison.get('identical') is not True or canonical not in members
            or not comparison.get('canonical_sha256')):
        return
    alias, size = next(iter(auxiliary.items()))
    if (size != members[canonical] or size != comparison.get('canonical_bytes')
            or profile.get('auxiliary_member_sha256', {}).get(alias) != comparison['canonical_sha256']):
        return
    groups = defaultdict(list)
    schemas = defaultdict(dict)
    national = []
    for name, size in members.items():
        match = NATIVE_SEQUENCE.fullmatch(name)
        if not match:
            return
        kind, jurisdiction, sequence = match.groups()
        if jurisdiction == 'us':
            national.append((name, size, kind, sequence))
            continue
        link = links.get(name)
        if not link:
            return
        digest, source_bytes, count, layout, evidence = link
        if digest != asset['sha256'] or source_bytes != size or type(count) is not int or count < 0:
            return
        key = kind, sequence, layout['schema_id']
        schemas[kind, sequence][layout['schema_id']] = layout
        groups[key].append(dict(member=name, size_bytes=size, row_count=count, evidence=evidence,
                                schema_evidence='Recorded'))
    for name, size, kind, sequence in national:
        candidates = schemas[kind, sequence]
        if len(candidates) != 1:
            return
        groups[kind, sequence, next(iter(candidates))].append(dict(
            member=name, size_bytes=size, row_count=None, schema_evidence='Inferred',
            limitation='National member uses the release sequence template; native width and record count not independently measured.'))
    for (kind, sequence, sid), partitions in groups.items():
        if any(partition['member'] == canonical for partition in partitions):
            partitions.append(dict(member=alias, size_bytes=auxiliary[alias], duplicate_of=canonical))
        inferred = any(partition.get('schema_evidence') == 'Inferred' for partition in partitions)
        subtotal = sum(partition['row_count'] for partition in partitions if type(partition.get('row_count')) is int)
        total_known = all(type(partition.get('row_count')) is int and not partition.get('duplicate_of') for partition in partitions)
        count = subtotal if total_known else None
        table(asset, schemas[kind, sequence][sid], doc, ref, label=f'{kind}{sequence}-{sid}',
              count=count, row_count=count, row_count_evidence='Recorded' if total_known else 'Unknown',
              row_count_scope='Sum of the listed distinct native members; unknown when any count or duplicate-count scope is unresolved',
              method='Inferred' if inferred else 'Recorded', complete=not inferred,
              native_partitions=partitions, recorded_partition_rows=subtotal,
              recorded_partition_rows_scope='Subtotal of members with recorded counts; excludes unmeasured national members and duplicate aliases; not an asserted group total',
              schema_binding='Exact release/sequence/estimate-margin worksheet and retained native member receipts; national template applicability is inferred where marked',
              representation_scope='Original nontract/non-block-group members, not the county subset; group total unknown when national count or duplicate-count scope is unresolved')


def bind(assets, documents, dictionary, receipts, schema, table, sequence_links=None):
    def recorded_count(value):
        return value if type(value) is int and value >= 0 else None

    def archive(name, suffix):
        asset = assets.get(name)
        doc, ref = documents.get(name + suffix, ({}, None))
        if asset and asset.get('sha256') and asset['sha256'] == doc.get('sha256') and doc.get('file_name') == name:
            return asset, doc, doc.get('profile', {}), ref
        return None, {}, {}, None

    for name in TEXT:
        asset, doc, profile, ref = archive(name, '.sidecar.json')
        header, count = profile.get('header'), profile.get('following_lines')
        if not asset or not isinstance(header, str) or type(count) is not int or count < 0:
            continue
        fields = header.split('|')
        if len(fields) < 2 or not all(fields) or len(set(fields)) != len(fields):
            continue
        table(asset, schema(fields, ref, default_type='text'), doc, ref, count=count,
              count_scope='Recorded physical lines following the native header',
              representation_scope='Release table-shell documentation' if name == TEXT[0] else 'Release geography lookup',
              schema_binding='Native pipe-delimited header recorded in SHA-256-matched collection sidecar')

    asset, doc, profile, ref = archive(SEQUENCE, '.reassembly.json')
    if asset and sequence_links:
        bind_sequences(asset, doc, profile, ref, sequence_links, table)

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
