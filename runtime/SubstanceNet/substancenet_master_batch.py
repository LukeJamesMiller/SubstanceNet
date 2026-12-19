"""Bounded parallel conversion of exact frozen Census native table families."""
import argparse
from substancenet_master_eviction_metadata import is_variable_dictionary
import json
from functools import lru_cache
import os
import re
import zipfile
import sys
import time
import sqlite3
from pathlib import Path

from substancenet_master_catalog import (ExactArtifactResolver, GitMetadataStore,
                                         RestorationIndex, SourceReferenceError, VerifiedFileCache)
from substancenet_master_data import _write_json, build_table
import substancenet_master_acs_2024_native as acs_native
import substancenet_master_acs_sequence as acs_sequence
import substancenet_master_cms_qies_pages as qies_pages
import substancenet_master_fcc_terminal as fcc_terminal
import substancenet_master_asr as asr
import substancenet_master_irs_xls as irs_xls
import substancenet_master_formats as extra
from substancenet_master_parallel import (BatchJournal, GIB, MIB, ParallelControls,
    WorkerInterrupted, coordinator_lock, emit_worker_event, run_process_pool,
    sample_resources, utc_now, worker_stopping)

CENSUS_CONVERSION_CAPABILITY = 'retained-native-artifact-v2'


def retained_source_identity(asset, index):
    """Resolve a census occurrence without changing its recorded source role.

    The private-production prefix is the census's retained-path convention, not
    an alias for a similar snapshot filename. Content-only restoration remains
    qualified by the exact digest and size in the existing preservation index.
    """
    source = asset.get('evidence_reference')
    if not isinstance(source, str) or not source or '..' in Path(source).parts or '\x00' in source:
        raise ValueError('Census artifact lacks an exact retained source reference')
    private = source.startswith('private-production/') or source.startswith('/mnt/substancenet_data/')
    preserved = ('/mnt/substancenet_data/' + source.removeprefix('private-production/')
                 if source.startswith('private-production/') else source)
    digest, size = asset.get('sha256'), asset.get('size_bytes')
    if type(size) is not int or size < 0:
        raise ValueError('Census artifact lacks an exact retained byte count')
    if not digest:
        candidates = list(index.candidates(path=preserved, size_bytes=size))
        digests = {entry['sha256'] for entry in candidates if entry['path'] == preserved}
        if len(digests) != 1:
            raise ValueError('Retained census path has no unique exact preservation digest')
        digest = next(iter(digests))
    if not re.fullmatch(r'[0-9a-f]{64}', str(digest)):
        raise ValueError('Census artifact lacks a verified SHA-256 identity')
    return source, preserved, digest, size, private


def census_text_reader(table, *, archive_member=None):
    """Use the frozen profiler's format and decoding evidence, without sniffing.

    CSV/TSV are explicit serialization contracts even when an older profiler
    omitted its redundant delimiter field. The core still verifies the native
    header and every logical record width; decoding never replaces bad bytes.
    """
    sampling = table.get('sampling') or {}
    fmt = table['format']
    native_format = str(archive_member or fmt).lower()
    is_tsv = native_format.endswith(('.tsv', '.tsv.gz')) or native_format in {'tsv', 'tsv.gz'}
    delimiter = sampling.get('delimiter')
    if delimiter is None:
        if is_tsv:
            delimiter = '\t'
        elif fmt in {'csv', 'csv.gz'} or str(archive_member or '').lower().endswith('.csv'):
            delimiter = ','
        elif fmt == 'txt':
            raise HeldTable('Text census lacks an explicit delimiter or established native layout')
        else:
            delimiter = ','
    if not isinstance(delimiter, str) or len(delimiter) != 1:
        raise ValueError('Census delimiter must identify one literal character')
    recorded_encoding = sampling.get('encoding')
    encoding = recorded_encoding or 'utf-8-sig'
    if encoding in ('latin-1 (byte-preserving fallback; publisher encoding unverified)',
                    'latin-1 (reversible fallback; publisher encoding unverified)'):
        encoding = 'latin-1'
    reader = dict(format='tsv' if is_tsv else 'csv', encoding=encoding,
                  delimiter=delimiter, header_records=1,
                  input_compression='gzip' if fmt in {'csv.gz', 'tsv.gz'} else None)
    if recorded_encoding != encoding or not recorded_encoding:
        reader['encoding_evidence'] = recorded_encoding or 'strict UTF-8 decode; no publisher encoding claim'
    if sampling.get('delimiter') is None:
        reader['delimiter_evidence'] = 'Frozen census serialization format; native header and every record width verified'
    return reader



# The frozen collectors bind these archive SHA-256 values to CSV_ENCODING=cp1252.
# Whole-member verification found the same 24 affected county tables in each ZIP.
_HUD_CHAS_COUNTY_ARCHIVES = {
    'f9dc0beda076f427713ef58e0e6862ad5335460b866d8c425904684c5662066e':
        ('2013thru2017-050-csv/050/', 'parse_hud_chas_county_2013_2017.py'),
    '956498c1d14047d0789eb6486cbdad8d175dd13be58098e8b5d6e7295684517c':
        ('050/', 'parse_hud_chas_county_2014_2018.py'),
    '8e513c9b0fae21997c5253deb77c5f8eaa372127ad6e30843d57d87b7dad0bcf':
        ('2016thru2020-050-csv/', 'parse_hud_chas_county_archive.py'),
}
_HUD_CHAS_COUNTY_TABLES = {f'Table{token}.csv' for token in (
    *range(1, 14), '14A', '14B', '15A', '15B', '15C', 16,
    '17A', '17B', '18A', '18B', '18C',
)}


def hud_chas_sample_encoding(table, digest):
    """Correct only the verified county CSVs' incomplete UTF-8 profiles."""
    verified = _HUD_CHAS_COUNTY_ARCHIVES.get(digest)
    sampling = table.get('sampling') or {}
    if (not verified or table.get('format') != 'zip'
            or sampling.get('encoding') != 'utf-8-sig'
            or sampling.get('complete_object') is not False):
        return {}
    prefix, collector = verified
    member = table.get('archive_member') or ''
    if not member.startswith(prefix) or member[len(prefix):] not in _HUD_CHAS_COUNTY_TABLES:
        return {}
    return dict(encoding='cp1252', encoding_evidence=(
        f'Frozen collectors/{collector}: archive SHA-256 and CSV_ENCODING; '
        'strict whole-member verification supersedes incomplete UTF-8 census sample'))


def capability_retry(previous, table):
    """Retry only old failures addressed by this exact conversion capability."""
    if previous.get('conversion_capability') == CENSUS_CONVERSION_CAPABILITY:
        return False
    if previous.get('state') not in {'held', 'failed'}:
        return False
    message = previous.get('message') or ''
    if message.startswith(('Requires source role or derivation reconciliation',
                           'Private legacy-regression archive occurrence;',
                           'ValueError: Source selector is not a scoped source artifact path',
                           'ValueError: Unexpected private production selector',
                           'Private staging requires a registered unclassified whole CSV asset')):
        return True
    if message.startswith(('ValueError: CSV selector is not the whole asset',
                           'ValueError: CMS profile does not identify a frozen external original')):
        return table.get('name') in {'csv_profile', 'tsv_profile'} and not table.get('archive_member')
    if message == 'ValueError: CMS frozen part identity or fields disagree with census':
        return table.get('format') == 'jsonl.gz' and str(table.get('table_id')).startswith('row-18-table-')
    return message in {"KeyError: 'delimiter'", "KeyError: 'encoding'"} and table.get('format') in {
        'csv', 'tsv', 'csv.gz', 'tsv.gz', 'zip'}



def acs_lineage(store, asset, table):
    from substancenet_master_catalog import EVIDENCE_REVISION
    match = re.fullmatch(r'2012-2016/([a-z]{2})/([0-9]{4})/([em])\.csv\.gz', asset['path'])
    if not match or table['name'] != asset['path']:
        return None
    state, seq, kind = match.groups()
    path = str(Path(asset['evidence_reference']).with_name('receipt.json'))
    r = store.json(path)
    m, g = r['members'][kind], r['county_geography']
    if (r['jurisdiction'], r['sequence'], m['sha256'], m['bytes'], m['county_rows']) != (
            state, seq, asset['sha256'], asset['size_bytes'], table.get('row_count')):
        raise ValueError('ACS frozen receipt does not match extract')
    parsers = {'parse_acs_2016_counties.py': '09f408e81e9ba2ce17a8a419abcd62a2270b581f06e3483b387b9b4d05e99922',
               'read_acs_xls.py': 'ecd4ea842c846e3981b878ad48a151c7a78012c22d7c8ed7e036f0eebac8e6d3'}
    if r['parser'] != parsers:
        raise ValueError('ACS parser identities differ from frozen revision')
    inputs = []
    for name, member, digest, sheet in (
        ('All_Geographies_Not_Tracts_Block_Groups.tar.gz', m['source_member'], m['source_sha256'], None),
        ('2016_ACS_Geography_Files.zip', g['member'], g['source_sha256'], None),
        ('2016_5yr_Summary_FileTemplates.zip', r['template_member'], m['template_sha256'], m['worksheet']),
    ):
        x = r['inputs'][name]
        inputs.append(dict(artifact_id='sha256:' + x['sha256'], sha256=x['sha256'], size_bytes=x['bytes'],
                           receipt_path=x['receipt'], archive_member=member, member_sha256=digest, worksheet=sheet))
    return dict(level='input_tables_and_transformation', transformation=dict(
        transformation_id=table['table_id'] + '-county-extract-v1', code_commit=EVIDENCE_REVISION,
        operation='Filter sequence rows by county geography LOGRECNO membership; preserve lexical cells and source order; label columns from template',
        grouping_keys=[], inputs=inputs, configuration=dict(jurisdiction=state, sequence=seq, kind=kind,
            SUMLEVEL='050', COMPONENT='00', match_key='LOGRECNO', receipt_path=path,
            code_files={f'collectors/{name}': digest for name, digest in parsers.items()})))

def restore_population_split(resolver, source, digest, size):
    """Resolve an ordered transport receipt from the frozen source tree."""
    path = Path(source)
    store = resolver.store
    receipt = store.json(source + '.sidecar.json')
    if (receipt.get('sha256'), receipt.get('file_bytes'), receipt.get('file_name')) != (digest, size, path.name):
        raise SourceReferenceError('Pinned split sidecar identifies different logical bytes')
    parts = []
    for ordinal, part in enumerate(receipt['ordered_parts'], 1):
        name = part['file_name']
        if name != f'{path.name}.part{ordinal:03d}':
            raise SourceReferenceError('Unexpected split part name or order')
        parts.append(dict(kind='git', commit=store.revision, path=str(path.with_name(name)),
                          size_bytes=part['file_bytes'], sha256=part['sha256']))
    return resolver.restore(dict(sha256=digest, size_bytes=size,
                                 destination=dict(kind='github_split', parts=parts)))


def restore_release_original(resolver, manifest, source, digest, size, *, source_row):
    """Bind a frozen original by scoped filename, digest and length, not URL."""
    path = Path(source)
    if path.parent.as_posix() != f'snapshots/first-2025-12/row_{source_row}':
        raise SourceReferenceError('Unexpected Release original path')
    entry = manifest['external_originals'].get(path.name, {})
    if (entry.get('sha256'), entry.get('file_bytes')) != (digest, size):
        raise SourceReferenceError('No exact frozen Release external original receipt')
    asset_id = entry.get('release_asset_id')
    if type(asset_id) is not int or asset_id <= 0:
        raise SourceReferenceError('Frozen Release receipt lacks a numeric Release asset ID')
    return resolver.restore(dict(sha256=digest, size_bytes=size,
                                 destination=dict(kind='github_release', asset_id=asset_id)))



def row29_prepared_part(store, source, asset, table, schema):
    """Bind the snapshot part, without promoting its upstream source claim."""
    match = re.fullmatch(r'address-tables/(qies|iqies)/[0-9]{4}-[0-9]{2}-[0-9]{2}/(part-[0-9]+\.csv\.gz)', asset['path'])
    if not match:
        return None
    if table['name'] != asset['path']:
        raise HeldTable('Prepared POS selector is not the whole frozen part')
    manifest_path = source.rsplit('/', 1)[0] + '/manifest.json'
    manifest = store.json(manifest_path)
    parts = [p for p in manifest['parts'] if p['file'] == match[2]]
    if (manifest['family'] != match[1] or len(parts) != 1
            or (parts[0]['sha256'], parts[0]['bytes'], parts[0]['rows']) !=
               (asset['sha256'], asset['size_bytes'], table['row_count'])
            or manifest['fields'] != [f['name'] for f in schema['fields']]
            or manifest['serialization'] !=
               'UTF-8 CSV, CRLF record delimiters, header in every gzip part; all cells text'):
        raise HeldTable('Prepared POS frozen identity, schema, count or serialization disagrees')
    return dict(manifest_path=manifest_path, part=parts[0],
                serialization=manifest['serialization'], recorded_source=manifest['source'])


# Only the failed frozen POS CSV cohort. JSON profile sidecars remain reference-only.
_ROW29_POS_ROOT = 'snapshots/first-2025-12/row_29/'
_ROW29_POS_SIDECARS = {
    'row-29-table-00e9b5174a1507b1f94aead9': 'native-originals/POS_CLIA_Q3_2024.csv.sidecar.json',
    'row-29-table-0289dbd1a07f0300adf6f9a8': 'native-originals/POS_CLIA_Q4_2022.csv.sidecar.json',
    'row-29-table-192d2787858bb1e6abbd6b3b': 'native-originals/POS_CLIA_Q2_2019.csv.sidecar.json',
    'row-29-table-27e862f0633fa2f15f189ece': 'Hospital_and_other.DATA.Q4_2025.csv.sidecar.json',
    'row-29-table-29a4d624262dbdbfc4ab4a10': 'native-originals/POS_CLIA_Q1_2023.csv.sidecar.json',
    'row-29-table-3b209a0dbb29f16ef7bff6fc': 'native-originals/OTHER_Q3Y22.csv.sidecar.json',
    'row-29-table-4884c39cee1ce99d6ff2e376': 'native-originals/POS_CLIA_Q3_2021.csv.sidecar.json',
    'row-29-table-4c4e476e920bbb3a66fcccb4': 'PQWB.POSQ.OTHER.DATA.DEC24.csv.sidecar.json',
    'row-29-table-5f03276546cc4fffda3f7b0a': 'native-originals/POS_CLIA_Q2_2020.csv.sidecar.json',
    'row-29-table-5f929ba53ad6c84ee0164d8d': 'native-originals/POS_CLIA_Q1_2024.csv.sidecar.json',
    'row-29-table-63d3905be00a206d98267fb5': 'native-originals/POS_CLIA_Q3_2022.csv.sidecar.json',
    'row-29-table-6f7b68a417effb4c5d6ddb2e': 'POS_File_iQIES_Q4_2025.csv.sidecar.json',
    'row-29-table-7408f63e9cb5da7b77cedbd1': 'POS_OTHER_DEC19.csv.sidecar.json',
    'row-29-table-7516347cc209ccf77a6ad51f': 'native-originals/POS_CLIA_Q2_2023.csv.sidecar.json',
    'row-29-table-8f5e5073577e0a112b7386a4': 'POS_OTHER_MAR20.csv.sidecar.json',
    'row-29-table-9ed70ac83b8a244c484c1a13': 'POS_OTHER_DEC21.csv.sidecar.json',
    'row-29-table-9f6242ab9b17eae5e890b302': 'native-originals/POS_OTHER_Sep23.csv.sidecar.json',
    'row-29-table-a068b167419c30397410ba7a': 'POS_OTHER_JUN19.csv.sidecar.json',
    'row-29-table-a5bca5ffb4e5080b51700a7d': 'POS_OTHER_MAR22_0.csv.sidecar.json',
    'row-29-table-a6baaee442ade05732d20e5b': 'native-originals/POS_OTHER_MAR23.csv.sidecar.json',
    'row-29-table-a9188ce01a37b1c410a8014c': 'POS_CLIA_Q4_2025.csv.sidecar.json',
    'row-29-table-aa33a8b3d2a6bbf8f3085eb5': 'POS_OTHER_MAR19.csv.sidecar.json',
    'row-29-table-af247e4d306296e36e75325b': 'provider_of_services_file_hospital_non_hospital_facilities_2021_06_30.csv.sidecar.json',
    'row-29-table-bc52b726d83ada9a7cbd1342': 'native-originals/other_data_Q2 2024.csv.sidecar.json',
    'row-29-table-c67b843f5623682301873af1': 'POS_OTHER_SEP21.csv.sidecar.json',
    'row-29-table-cf13da65ced4c70ebe03894b': 'native-originals/other_data_Q3 2024.csv.sidecar.json',
    'row-29-table-d5821403ab370e438b80f719': 'pos_other_sep20.csv.sidecar.json',
    'row-29-table-d70d3b44818612e86928903f': 'pos_other_Dec20.csv.sidecar.json',
    'row-29-table-e184431efe44bd92a8a0ad7d': 'POS_OTHER_DEC18.csv.sidecar.json',
    'row-29-table-e93a2bfb4c09fd0bc0374ac1': 'native-originals/other_data_yr23.csv.sidecar.json',
    'row-29-table-f6c524be8fad17a8bed3bbc6': 'native-originals/POS_OTHER_JUN23.csv.sidecar.json',
    'row-29-table-fe2b2560abcad06d69503b25': 'POS_OTHER_SEP19.csv.sidecar.json',
}


def row29_native_csv_profile(store, source, asset, table, schema, digest, size):
    """Use the exact sidecar as both the CSV interpretation and restore receipt."""
    suffix = _ROW29_POS_SIDECARS[table['table_id']]
    name = suffix.removeprefix('native-originals/').removesuffix('.sidecar.json')
    if (source != _ROW29_POS_ROOT + name or asset['path'] != name
            or table['name'] != 'csv_profile' or table.get('archive_member')):
        raise HeldTable('Mismatched frozen POS whole-file occurrence')
    sidecar_path = _ROW29_POS_ROOT + suffix
    sidecar = store.json(sidecar_path)
    if (sidecar.get('source_row'), sidecar.get('file_name'), sidecar.get('sha256'),
            sidecar.get('file_bytes')) != (29, name, digest, size):
        raise HeldTable('Frozen POS sidecar does not identify the census artifact')
    profile = sidecar['csv_profile']
    if (profile['fields'] != [f['name'] for f in schema['fields']]
            or profile['records'] != table['row_count']):
        raise HeldTable('Frozen POS profile does not match the census header or count')
    source_encoding = sidecar.get('source_encoding')
    reading_policy = (profile.get('reading_encoding'), profile.get('reading_errors'))
    reader = dict(delimiter=',', encoding_evidence=sidecar_path, expected_data_rows=profile['records'])
    if source_encoding is not None:
        if (source_encoding.get('source_decoder') != 'latin-1' or reading_policy != (None, None)):
            raise HeldTable('Unrecognized frozen POS reversible-decoding policy')
        reader.update(encoding='latin-1')
    elif reading_policy == ('utf-8-sig', 'surrogateescape'):
        # Arrow strings cannot hold surrogate code points. Keep dequoted token
        # bytes, not a guessed publisher encoding or a replacement character.
        reader.update(encoding='utf-8-sig', preserve_csv_token_bytes=True)
    elif reading_policy == (None, None):
        # Q4 2025 profiles do not document a reversible fallback. Fail strictly.
        reader.update(encoding='utf-8-sig')
    else:
        raise HeldTable('Unrecognized frozen POS CSV decoding policy')
    return reader, sidecar


def restore_row29_pos_profile(resolver, sidecar, digest, size):
    asset_id = sidecar.get('release_asset_id')
    if type(asset_id) is not int or asset_id <= 0:
        raise SourceReferenceError('Frozen POS sidecar lacks a numeric Release asset ID')
    return resolver.restore(dict(sha256=digest, size_bytes=size,
                                 destination=dict(kind='github_release', asset_id=asset_id)))


def restore_row29_native_csv(resolver, store, source, digest, size):
    """Use only digest-qualified, pinned native CSV sidecars."""
    path = Path(source)
    root = Path('snapshots/first-2025-12/row_29')
    if path.parent not in (root, root / 'native-originals') or path.suffix != '.csv':
        raise SourceReferenceError('Unexpected row-29 native CSV path')
    receipt = store.json(f'{root}/native-originals/{path.name}.sidecar.json')
    if (receipt.get('file_name'), receipt.get('sha256'), receipt.get('file_bytes')) != (path.name, digest, size):
        raise SourceReferenceError('Frozen row-29 sidecar identifies different bytes')
    asset_id = receipt.get('release_asset_id')
    if type(asset_id) is not int or asset_id <= 0:
        raise SourceReferenceError('Frozen row-29 sidecar lacks a numeric Release asset ID')
    return resolver.restore(dict(sha256=digest, size_bytes=size,
                                 destination=dict(kind='github_release', asset_id=asset_id)))


def restore_qcew_original(resolver, manifest, source, digest, size):
    """Restore the exact pre-cleanup Drive object listed in the frozen manifest."""
    path = Path(source)
    if path.parent.as_posix() != 'snapshots/first-2025-12/row_35':
        raise SourceReferenceError('Unexpected QCEW original path')
    entry = manifest['external_originals'].get(path.name, {})
    if (entry.get('sha256'), entry.get('file_bytes')) != (digest, size):
        raise SourceReferenceError('No exact frozen QCEW external original receipt')
    return resolver.restore(dict(sha256=digest, size_bytes=size,
                                 destination=dict(kind='drive', file_id=entry.get('drive_file_id'))))


HIGHWAY_MANIFEST = 'snapshots/first-2025-12/row_59/manifest.json'


def highway_derivative(catalog, store, task, asset, path):
    """Bind the historical unpivot to exact ArcGIS feature-response members."""
    name = asset['path']
    edition = name.removeprefix('native-').split('-')[0]
    manifest = store.json(HIGHWAY_MANIFEST)['files']
    if manifest[name] != asset['sha256']:
        raise ValueError('Highway derivative is not the pinned distribution')
    with zipfile.ZipFile(path) as archive:
        hashes = json.loads(archive.read('input-hashes.json'))
    pages = sorted(n for n in manifest if re.fullmatch(re.escape(edition) + r'-[0-9]+\.zip', n))
    start = pages.index(name.removeprefix('native-'))
    ordered = pages[start:start+50]
    if start % 50 or set(hashes) != set(ordered):
        raise ValueError('Highway input receipt does not match the recorded page partition')
    inputs = []
    for page in ordered:
        digest = hashes[page]['archive_sha256']
        reference = str(Path(HIGHWAY_MANIFEST).with_name(page))
        rows = catalog.execute("""SELECT payload FROM records WHERE catalog='assets' AND source_row=59
            AND json_extract(payload,'$.evidence_reference')=? AND json_extract(payload,'$.sha256')=?""",
            (reference, digest)).fetchall()
        if digest != manifest[page] or len(rows) != 1:
            raise ValueError(f'No unique pinned highway page: {page}')
        original = json.loads(rows[0][0])
        response = original['metadata']['original_response']
        if (response['member'], response['sha256']) != ('features.json', hashes[page]['feature_response_sha256']):
            raise ValueError(f'Highway feature-response receipt mismatch: {page}')
        inputs.append(dict(artifact_id=original['asset_id'], sha256=digest, member='features.json',
                           member_sha256=response['sha256'], native_table_selector='$.features'))
    return dict(level='input_tables_and_transformation', transformation=dict(
        transformation_id=task + '-historical-unpivot-v1',
        code_commit='5704d900b7d695101900d7551682197bc8d51fdb',
        code_path='collectors/derive_highway_segments.py', grouping_keys=[], inputs=inputs,
        operation='Historical ArcGIS feature unpivot: emit attributes in source order then geometry per feature; no aggregation.',
        configuration=dict(edition=edition, page_order='ascending page filename',
            input_receipt_member='input-hashes.json', coordinate_system='WKID 4326',
            qualification='Edition-date strings are inherited; no county assignment. YEAR remains a separate native attribute.')))


GEOGRAPHY_CODE = '1c61e41433379132e35f1d7050e132b60235fd87'
GEOGRAPHY_LAYOUT = 'snapshots/first-2025-12/row_01/annual-geographies-layouts.json'
GEOGRAPHY_LAYOUT_SHA = 'eb374e01d9b25f838da06fc8eeaa15785947b88b5c33bdf64c17a3749fb8b81f'
GEOGRAPHY_COLUMNS = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end',
                     'variable', 'value_as_published', 'value', 'value_flag', 'source_release', 'worksheet_row')


def geography_derivative(catalog, layout, task, name):
    path = str(Path(GEOGRAPHY_LAYOUT).with_name(layout['input']))
    matches = catalog.execute("""
        SELECT t.payload,a.payload FROM records a JOIN records t
          ON json_extract(t.payload,'$.asset_id')=a.identity
        WHERE a.catalog='assets' AND t.catalog='tables' AND a.source_row=1 AND t.source_row=1
          AND json_extract(a.payload,'$.evidence_reference')=?
          AND json_extract(a.payload,'$.sha256')=? AND json_extract(t.payload,'$.name')=?
    """, (path, layout['sha256'], layout['sheet'])).fetchall()
    if len(matches) != 1:
        raise ValueError(f'Expected one exact geography worksheet input; found {len(matches)} for {name}')
    table, asset = map(json.loads, matches[0])
    fields = [dict(field_id=f'{task}-output-field-{i}', native_position=i, native_name=column)
              for i, column in enumerate(GEOGRAPHY_COLUMNS, 1)]
    transform = dict(transformation_id=f'{task}-unpivot-v1', code_commit=GEOGRAPHY_CODE,
        code_path='collectors/derive_annual_geographies.py', grouping_keys=['worksheet_row', 'variable'],
        operation='Historical worksheet unpivot without aggregation: skip title, header and empty rows; '
                  'emit one record per worksheet field in physical row and field order.',
        inputs=[dict(artifact_id=asset['asset_id'], table_id=table['table_id'], sha256=asset['sha256'],
                     member='xl/worksheets/sheet1.xml', worksheet=layout['sheet'])],
        configuration=dict(layout=layout, layout_path=GEOGRAPHY_LAYOUT, layout_sha256=GEOGRAPHY_LAYOUT_SHA,
            field_mapping=dict(variable='worksheet header', value_as_published='worksheet cell lexical value',
                worksheet_row='physical worksheet row', geo_type='native summary level label',
                geo_code='concatenate native level-specific code components; see LEVELS in recorded code',
                geo_vintage='filename year', source_release='filename year',
                period_start='filename year + -01-01', period_end='filename year + -12-31',
                value='empty string', value_flag='observed'),
            qualifications='Year labels and period strings are inherited derivative values, not inferred observation dates.'))
    return fields, dict(level='input_tables_and_transformation', transformation=transform)


def commuting_derivative(catalog, store, task, source):
    layout_path = str(Path(source).with_name('flow-layouts.json'))
    workbook = source.removesuffix('.csv.gz') + '.xlsx'
    layout = store.json(layout_path)[Path(workbook).name]
    matches = catalog.execute("""
        SELECT t.payload,a.payload FROM records a JOIN records t
          ON json_extract(t.payload,'$.asset_id')=a.identity
        WHERE a.catalog='assets' AND t.catalog='tables' AND a.source_row=55 AND t.source_row=55
          AND json_extract(t.payload,'$.format')='xlsx'
          AND json_extract(a.payload,'$.evidence_reference')=?
          AND json_extract(a.payload,'$.sha256')=?
    """, (workbook, layout['input_sha256'])).fetchall()
    if len(matches) != 1:
        raise ValueError(f'Expected one exact commuting worksheet input; got {len(matches)}')
    table, asset = map(json.loads, matches[0])
    columns, destination, measures = layout['schema']
    header = (*GEOGRAPHY_COLUMNS,
              *(c for c in columns if c not in measures))
    fields = [dict(field_id=f'{task}-output-field-{i}', native_position=i, native_name=column)
              for i, column in enumerate(header, 1)]
    return fields, dict(level='input_tables_and_transformation', transformation=dict(
        transformation_id=f'{task}-commuting-unpivot-v1',
        code_commit='ec1731f4334d44741e7bc1ebb553d5e795970447',
        code_path='collectors/derive_commuting.py', grouping_keys=['worksheet_row', 'variable'],
        operation='Recorded commuting worksheet unpivot; worker and margin records in native order, no aggregation.',
        inputs=[dict(artifact_id=asset['asset_id'], table_id=table['table_id'], sha256=asset['sha256'],
                     member='xl/worksheets/sheet1.xml', worksheet=table['name'])],
        configuration=dict(layout_path=layout_path, sidecar_path=workbook + '.sidecar.json',
                           worksheet_columns=columns, destination_columns=destination,
                           measure_columns=measures, input_revision=store.revision)))


def dispensing_map_derivative(catalog, store, task, source):
    original = str(Path(source).with_name('county-opioid-dispensing.original.json'))
    manifest = store.json(str(Path(source).with_name('manifest.json')))
    digest = manifest['files'][Path(original).name]
    matches = catalog.execute("""
        SELECT t.identity, a.identity FROM records t JOIN records a
          ON a.identity=json_extract(t.payload,'$.asset_id') AND a.catalog='assets'
        WHERE t.catalog='tables' AND t.source_row=14 AND a.source_row=14
          AND json_extract(t.payload,'$.name')='data'
          AND json_extract(a.payload,'$.evidence_reference')=?
          AND json_extract(a.payload,'$.sha256')=?
    """, (original, digest)).fetchall()
    if len(matches) != 1:
        raise ValueError('Expected one exact dispensing JSON data input')
    table_id, asset_id = matches[0]
    return dict(level='input_tables_and_transformation', transformation=dict(
        transformation_id=f'{task}-dispensing-map-unpivot-v1',
        code_commit=store.revision, code_path='collectors/dispensing_county_map.py',
        grouping_keys=['YEAR', 'STATE_COUNTY_FIP_U', 'variable'],
        operation='Recorded derive function emits rate then legend cell per source county-year; no aggregation.',
        inputs=[dict(artifact_id=asset_id, table_id=table_id, sha256=digest, json_path=['data'])],
        configuration=dict(entry_point='derive', variables=['opioid_dispensing_rate',
                           'Opioid Dispensing Rate (per 100 persons)'], unavailable_token='Data unavailable')))



class HeldTable(RuntimeError):
    """A concrete source or resource condition is retained for later review."""


class BatchWorkerContext:
    """Private SQLite handles and reused exact-archive caches for one process."""

    def __init__(self, configuration):
        self.configuration = configuration
        self.source_row = configuration.get('source_row')
        self.work = Path(configuration['work'])
        self.output = Path(configuration.get('output', self.work / 'dispatch-batch'))
        inputs = self.work / 'inputs'
        self.cache = VerifiedFileCache(inputs / 'cache', progress=self.report_activity)
        self.index = RestorationIndex(inputs / 'restoration.sqlite3')
        self.store = GitMetadataStore(Path(configuration['repo']), self.cache)
        self.resolver = ExactArtifactResolver(self.store, self.index, allow_network=True)
        self.catalog = sqlite3.connect(f'file:{inputs / "catalog.sqlite3"}?mode=ro', uri=True)
        self.layouts = (GitMetadataStore(Path(configuration['repo']), self.cache,
                       revision='92e2758a1d402022440d8b0efa69c7801fc4a27d')
                       .json(GEOGRAPHY_LAYOUT, sha256=GEOGRAPHY_LAYOUT_SHA)) if self.source_row == 1 else {}
        self.release_manifests = {}
        self.qcew_manifest = None
        self.fcc_terminal_bindings = None
        self.source_layouts = {self.source_row: self.layouts}

    def configure(self, configuration):
        """Switch source families without reopening catalogs or exact caches."""
        self.configuration = configuration
        self.source_row = configuration['source_row']
        self.output = Path(configuration['output'])
        if self.source_row not in self.source_layouts:
            self.source_layouts[self.source_row] = (GitMetadataStore(
                Path(configuration['repo']), self.cache,
                revision='92e2758a1d402022440d8b0efa69c7801fc4a27d')
                .json(GEOGRAPHY_LAYOUT, sha256=GEOGRAPHY_LAYOUT_SHA)) if self.source_row == 1 else {}
        self.layouts = self.source_layouts[self.source_row]

    @staticmethod
    def report_activity(event):
        emit_worker_event('activity', **event)

    @lru_cache(maxsize=256)
    def lookup(self, kind, identity):
        matches = self.catalog.execute('SELECT payload FROM records WHERE catalog=? AND identity=? LIMIT 2',
                                       (kind, identity)).fetchall()
        if len(matches) != 1:
            raise ValueError(f'Expected one {kind} record for {identity}; got {len(matches)}')
        return json.loads(matches[0][0])

    def close(self):
        self.lookup.cache_clear()
        self.catalog.close()
        self.resolver.close()
        self.index.close()
        self.cache.close()

    def descriptor(self, table, hints):
        source_row = self.source_row
        gzip_only = self.configuration['gzip_only']
        zip_csv_only = self.configuration['zip_csv_only']
        task, fmt = table['table_id'], table['format']
        route = self.configuration.get('extra_reader')
        feature_page = source_row == 59 and self.configuration['json_only'] and fmt == 'zip'
        nested = fmt == 'zip' and self.configuration['workbook_only']
        lookup = self.lookup
        catalog, cache, index = self.catalog, self.cache, self.index
        store, resolver, layouts = self.store, self.resolver, self.layouts
        asset = lookup('assets', table['asset_id'])
        schema = lookup('schemas', table['schema_id'])
        if self.configuration.get('retained_profile'):
            from substancenet_master_profiles import describe
            if not selected_table(table, self.configuration):
                raise HeldTable('Profile selector changed during planning')
            descriptor = describe(table, asset, schema, store, index)
            emit_worker_event('input_ready', input_identity=descriptor['artifact']['sha256'],
                              asset_id=asset['asset_id'])
            return descriptor
        if self.configuration.get('family') == 'row-27-hrsa-headers':
            from substancenet_master_hrsa import describe
            if not selected_table(table, self.configuration):
                raise HeldTable('HRSA capture selector changed during planning')
            descriptor = describe(table, asset, schema, store)
            emit_worker_event('input_ready', input_identity=descriptor['artifact']['sha256'],
                              asset_id=asset['asset_id'])
            return descriptor
        if route in ('fcc_pages', 'fcc_identity'):
            from substancenet_master_fcc_pages import describe
            if not selected_table(table, self.configuration):
                raise HeldTable('FCC archive selector changed during planning')
            descriptor = describe(table, asset, schema, store, resolver)
            emit_worker_event('input_ready', input_identity=descriptor['artifact']['sha256'],
                              asset_id=asset['asset_id'])
            return descriptor
        if self.configuration.get('family') == fcc_terminal.FAMILY:
            if self.fcc_terminal_bindings is None:
                self.fcc_terminal_bindings = fcc_terminal.load_bindings(self.work)
            binding = self.fcc_terminal_bindings.get(task)
            if not binding or not selected_table(table, self.configuration):
                raise HeldTable('Missing exact frozen FCC terminal binding for ' + task)
            descriptor = fcc_terminal.describe(table, asset, schema, binding, store)
            emit_worker_event('input_ready', input_identity=binding['sha256'], asset_id=asset['asset_id'])
            return descriptor
        if self.configuration.get('family') == acs_sequence.FAMILY:
            fields = [dict(f, native_name=f['name'], native_position=f['position'] + 1,
                           census_native_position=f['position'], census_position_convention='zero_based')
                      for f in schema['fields']]
            source, route, reader, binding = acs_sequence.bind(table, asset, fields, store)
            digest, size = route['sha256'], route['size_bytes']
            try:
                path = resolver.resolve(path=source, sha256=digest, size_bytes=size)
            except SourceReferenceError as error:
                if not str(error).startswith('No cleanup preservation receipt'):
                    raise
                path = resolver.restore(route)
            emit_worker_event('input_ready', input_identity=digest, asset_id=asset['asset_id'])
            return dict(source_row=47, source_occurrence_id=asset['asset_id'], table_id=task,
                schema_id=table['schema_id'], artifact=dict(asset_id=asset['asset_id'], path=str(path),
                    source_path=source, sha256=digest, identity_basis='verified_sha256',
                    verification=cache.verification(path)), fields=fields, reader=reader,
                native_table=dict(kind='archive_member', name=table['name']),
                lineage=dict(level='direct_record_field'),
                metadata=dict(census_table=table, source_role='original', release_eligible=False,
                    coverage={k: binding[k] for k in ('edition', 'coverage_start', 'coverage_end')},
                    source_provenance=dict(census_asset=asset, census_table_id=task,
                        source_role='original', retained_source_reference=source, preservation_path=source,
                        retained_sha256=digest, retained_size_bytes=size, exact_archive_binding=binding)))
        qies_page = self.configuration.get('family') == qies_pages.FAMILY
        if qies_page and not qies_pages.selects(table):
            raise HeldTable('Missing exact frozen CMS QIES publisher page binding for ' + task)
        acs_2024 = self.configuration.get('family') == acs_native.FAMILY
        if acs_2024:
            if not acs_native.selects(table):
                raise HeldTable('Missing exact frozen ACS 2024 member binding for ' + task)
            source = restore_source = acs_native.SOURCE
            digest, size, private_occurrence = acs_native.SHA256, acs_native.SIZE, False
        else:
            source, restore_source, digest, size, private_occurrence = retained_source_identity(asset, index)
        if qies_page and (source, digest, size) != (qies_pages.SOURCE, qies_pages.SHA256, qies_pages.SIZE):
            raise HeldTable('Frozen CMS QIES ZIP identity does not match ' + task)
        asr_layout = None
        if self.configuration.get('family') == asr.FAMILY:
            asr_layout = asr.table_layout(table)
            if (not asr_layout or asset.get('path') != asr_layout[0]
                    or source != asr.SOURCE_PREFIX + asr_layout[0]):
                raise HeldTable('No exact FBI ASR archive/member occurrence for ' + task)
        provenance_gaps = []
        legacy_occurrence = (zip_csv_only and source_row == 46 and source == asset['path']
                and source.startswith('private-production/production-jobs/')
                and '/legacy-regression/first-2025-12/row_46/' in source
                and '..' not in Path(source).parts)
        if self.configuration.get('fbi_private_pilot') and not legacy_occurrence:
            raise HeldTable('Private FBI input no longer matches exact occurrence scope')
        if asset.get('format') != fmt or not digest:
            raise ValueError('No matching retained whole-file artifact with verified SHA-256')
        legacy_xls = self.configuration.get('family') == irs_xls.FAMILY
        if legacy_xls and (not selected_table(table, self.configuration) or
                           digest != irs_xls.ARCHIVES.get(asset['path']) or
                           source != irs_xls.SOURCE_ROOT + asset['path'] or restore_source != source):
            raise HeldTable('IRS XLS asset does not match a frozen migration ZIP')
        if nested:
            fmt = 'xls' if legacy_xls else 'xlsx'
        pos_part = None
        if source_row == 29 and gzip_only and fmt == 'csv.gz' and not private_occurrence:
            try:
                pos_part = row29_prepared_part(store, source, asset, table, schema)
            except (ValueError, KeyError, SourceReferenceError, HeldTable) as error:
                provenance_gaps.append('Retained POS preparation receipt: ' + str(error))
        cms_part = None
        cms_positional = source_row == 18 and fmt == 'jsonl.gz'
        if cms_positional:
            match = re.fullmatch(r'address-(20(?:1[7-9]|2[0-4]))/(part-[0-9]+\.jsonl\.gz)', asset['path'])
            if not match:
                raise HeldTable('Unrecognized CMS positional part')
            year, filename = match.groups()
            manifest_path = source.rsplit('/', 1)[0] + '/manifest.json'
            try:
                manifest = store.json(manifest_path)
                parts = [p for p in manifest['parts'] if p['path'] == filename]
                if (len(parts) != 1 or parts[0]['bytes'] != size or parts[0]['sha256'] != digest
                        or manifest['fields'] != [f['name'] for f in schema['fields']]):
                    raise ValueError('CMS frozen part identity or fields disagree with census')
                cms_part = dict(manifest_path=manifest_path, year=int(year), part=parts[0],
                    recorded_program_sha256=manifest['program_sha256'],
                    original=manifest['source'].get('published_asset') or manifest['source']['original_at_collection'],
                    selector_note='Original CSV bounds are recipe data ordinals, not master selectors')
            except (ValueError, KeyError, SourceReferenceError) as error:
                provenance_gaps.append('Retained CMS preparation receipt: ' + str(error))
        dispensing_map = source_row == 14 and asset['path'] == 'county-map-2019-2024.csv'
        highway = (source_row == 59 and zip_csv_only and
                   table.get('archive_member') == 'native-segments.csv' and
                   re.fullmatch(r'native-[0-9]{4}\.[0-9]{2}\.[0-9]{2}-[0-9]+\.zip', asset['path']))
        acs = None
        if source_row == 47 and fmt == 'csv.gz':
            try:
                acs = acs_lineage(store, asset, table)
            except (ValueError, KeyError, SourceReferenceError) as error:
                provenance_gaps.append('Retained ACS upstream receipt: ' + str(error))
        private_unresolved = self.configuration.get('private_unresolved_table') == task
        profile_alias = (fmt in {'csv', 'tsv', 'csv.gz', 'tsv.gz'} and
                         table['name'] in {'csv_profile', 'tsv_profile'} and not table.get('archive_member'))
        cms_profile = (source_row == 18 and fmt == 'csv' and table['name'] == 'csv_profile'
                       and not table.get('archive_member'))
        if not route and fmt not in ('xlsx', 'xls', 'json', 'parquet') and table['name'] != asset['path'] and not profile_alias and not zip_csv_only and not feature_page and not asr_layout and not acs_2024 and not qies_page:
            raise ValueError('CSV selector is not the whole asset')
        pos_native = (row29_native_csv_profile(store, source, asset, table, schema, digest, size)
                      if source_row == 29 and fmt == 'csv' and task in _ROW29_POS_SIDECARS else None)
        try:
            if asr_layout or legacy_xls:
                # ASR and IRS XLS ZIPs are present at the pinned frozen Git paths, not in
                # the cleanup receipt index. Verify the exact census bytes.
                path = store.file(restore_source, sha256=digest, size_bytes=size)
            elif acs_2024:
                path = acs_native.restore(resolver, store, asset)
            else:
                path = resolver.resolve(path=restore_source, sha256=digest, size_bytes=size)
        except SourceReferenceError as error:
            if acs_2024 or private_occurrence or not str(error).startswith('No cleanup preservation receipt'):
                raise
            if route in {'filegdb', 'geography', 'acs_partitions', 'xml'}:
                path = extra.restore_archive(store, resolver, table, source, digest, size)
            elif route and source.startswith('snapshots/first-2025-12/'):
                # Only the pinned Git blob is eligible. The store verifies size and digest.
                path = store.file(restore_source, sha256=digest, size_bytes=size)
            elif source_row == 2:
                path = restore_population_split(resolver, source, digest, size)
            elif source_row == 35:
                if self.qcew_manifest is None:
                    self.qcew_manifest = store.json('snapshots/first-2025-12/row_35/manifest.json')
                path = restore_qcew_original(resolver, self.qcew_manifest, source, digest, size)
            elif pos_native:
                path = restore_row29_pos_profile(resolver, pos_native[1], digest, size)
            elif profile_alias and source_row == 29:
                path = restore_row29_native_csv(resolver, store, source, digest, size)
            elif qies_page or source_row in (18, 56):
                if source_row not in self.release_manifests:
                    self.release_manifests[source_row] = store.json(f'snapshots/first-2025-12/row_{source_row}/manifest.json')
                if cms_profile:
                    entry = self.release_manifests[source_row]['external_originals'].get(asset['path'], {})
                    if (entry.get('sha256'), entry.get('file_bytes')) != (digest, size):
                        raise ValueError('CMS profile does not identify a frozen external original')
                path = restore_release_original(resolver, self.release_manifests[source_row], source, digest, size, source_row=source_row)
            else:
                raise
        emit_worker_event('input_ready', input_identity=digest, asset_id=asset['asset_id'])
        fields = [dict(f, native_name=f['name'], native_position=f['position'] + 1,
                       census_native_position=f['position'], census_position_convention='zero_based')
                  for f in schema['fields']]
        if task == 'row-02-table-caaa2de780c8291cc82b9fbd':
            # This frozen dictionary enumerates only population measures.
            # Its positions are dictionary positions, not CSV selectors.
            prefix = ('SUMLEV', 'REGION', 'DIVISION', 'STATE', 'COUNTY', 'STNAME', 'CTYNAME')
            fields = [dict(f, native_position=f['native_position'] + len(prefix),
                           census_position_scope='dictionary_measure_list', census_position_convention='zero_based_dictionary') for f in fields]
            fields = [dict(native_name=name, native_position=pos,
                           field_id=f'{task}-native-position-{pos}',
                           census_position_scope='not_listed_in_dictionary')
                      for pos, name in enumerate(prefix, 1)] + fields
        reader = (dict(format=asr.FORMAT, zip_member=table['archive_member'], record_kind=asr_layout[3])
                  if asr_layout else dict(format='xls', expected_rows=table['row_count'],
                       member_size_bytes=table['member_uncompressed_size_bytes']) if legacy_xls else
                  dict(format='xlsx', sheet=('CT (09) COU-COUSUB Crosswalk' if task == 'row-01-table-2d8adfbb77fcedb73b000bde' else table['name'])) if fmt == 'xlsx' else
                  dict(format='parquet', adoption_mode='reference') if fmt == 'parquet' else
                  census_text_reader(table, archive_member=table.get('archive_member'))
                  if fmt in {'csv', 'tsv', 'csv.gz', 'tsv.gz'} or zip_csv_only else
                  dict(format='csv', encoding='utf-8-sig', delimiter=',', header_records=1, input_compression=None))
        if nested:
            member = table['archive_member']
            prefix = member + '#'
            if not table['name'].startswith(prefix) or not table['name'][len(prefix):]:
                raise HeldTable('Invalid frozen archive worksheet selector')
            reader.update(zip_member=member, sheet=table['name'][len(prefix):])
        if fmt == 'tsv.gz':
            sampling = table.get('sampling') or {}
            reader.update(format='tsv', delimiter='\t')
            encoding = sampling.get('encoding')
            if encoding:
                reader.update(encoding='latin-1' if encoding.startswith('latin-1 (') else encoding,
                              encoding_evidence=encoding)
        if source_row == 1 and fmt == 'txt':
            reader['delimiter'] = '|'
            if asset['path'] == 'national_county.txt':
                # The census profiler used the first observation as a header.
                # Keep all rows and mark these field names as positional.
                reader.update(delimiter=',', header_records=0)
                fields = [dict(f, census_profile_name=f['native_name'],
                               native_name=f'column_{i}', native_name_basis='position; no source header')
                          for i, f in enumerate(fields, 1)]
            elif asset['path'] == 'ct_cou_to_cousub_crosswalk.txt':
                reader['section_boundary'] = 'ct_crosswalk_glossary'
                fields = [dict(f, census_profile_name=f['native_name'],
                               native_name=f['native_name'].replace(r'\n', '\n')) for f in fields]
            elif asset['path'] != 'national_county2020.txt' and not re.fullmatch(
                    r'national_gcn_\d{4}(?:_\d{4})?\.txt', asset['path']):
                raise HeldTable('Unverified geography text layout')
        if fmt == 'xlsx' and table['name'] == asset['path']:
            from substancenet_master_xlsx import sole_worksheet_name
            reader['sheet'] = sole_worksheet_name(path)
        if feature_page:
            response = asset['metadata']['original_response']
            if (response['member'] != 'features.json'
                    or not 0 < response['bytes'] <= 32 * 1024 * 1024
                    or not re.fullmatch(r'[0-9a-f]{64}', response['sha256'])):
                raise ValueError('Invalid frozen feature response receipt')
            fmt = 'json'
            reader = dict(format='json_array', encoding='utf-8-sig', zip_member=response['member'],
                          json_path=['features'], max_document_characters=response['bytes'])
            fields = [dict(f, native_path=['geometry'] if f['native_name'] == 'geometry'
                           else ['attributes', f['native_name']]) for f in fields]
        elif qies_page:
            reader = qies_pages.reader(table)
            fmt = 'json'
        elif fmt == 'json' and not route:
            container = table['json_container']
            if source_row == 5 and asset['path'] == 'cart-boundary-rosters.json':
                if (not re.fullmatch(r'[0-9]{4}/[0-9]{4}-[0-9]{2}-[0-9]{2}', container)
                        or [f['native_name'] for f in fields] != ['$value']):
                    raise HeldTable('Invalid frozen CART boundary roster layout')
                reader = dict(format='json_array', encoding=table['sampling']['encoding'],
                              json_path=[container], string_scalar_array=True)
            elif (source_row == 27 and container == 'reused_capture_timestamps'
                  and [f['native_name'] for f in fields] == ['$value']):
                reader = dict(format='json_array', encoding=table['sampling']['encoding'],
                              json_path=[container], string_scalar_array=True)
            elif source_row == 5:
                if not re.fullmatch(r'cart-[0-9]{4}-offset-[0-9]+\.json', asset['path']):
                    raise HeldTable('CART page reader requires an exact retained offset page')
                reader = dict(format='json_object' if container == 'object metadata' else 'json_array',
                              encoding=table['sampling']['encoding'])
                if size > 64 * 1024 * 1024:
                    raise HeldTable("CART page requires a streaming reader above 64 MiB")
                if size > 16 * 1024 * 1024:
                    reader["max_document_characters"] = size
                if container != 'object metadata':
                    reader['json_path'] = [container]
                # Keep entire attributes and geometry objects at their frozen
                # field IDs. Missing optional members are distinct from null.
                fields = [dict(f, native_path=[f['native_name']]) for f in fields]
            elif (source_row == 43 and container in ('fields', 'object metadata')
                    and re.fullmatch(r'snapshots/first-2025-12/row_43/counties-[0-9]{4}\.json', source)):
                # Keep the publisher's field dictionary and the envelope's
                # spatial reference, aliases and transfer-limit flag. The
                # envelope is the root, not a literal "object metadata" key.
                reader = dict(format='json_object' if container == 'object metadata' else 'json_array',
                              encoding=table['sampling']['encoding'])
                names = {f['native_name'] for f in fields}
                if container == 'fields':
                    if names != {'name', 'type', 'alias', 'length'}:
                        raise HeldTable('Unexpected HUD CHAS ArcGIS field dictionary layout')
                    reader['json_path'] = ['fields']
                else:
                    required = {'displayFieldName', 'fieldAliases', 'geometryType', 'spatialReference'}
                    if not required <= names <= required | {'exceededTransferLimit'}:
                        raise HeldTable('Unexpected HUD CHAS ArcGIS page metadata layout')
                # Missing `length` remains distinct from explicit JSON null;
                # sibling `fields` and `features` are not envelope fields.
                fields = [dict(f, native_path=[f['native_name']]) for f in fields]
            elif source_row == 9 and container == 'object metadata':
                # The census labels the non-array properties of the root
                # object as a synthetic container, not a literal path. Sibling
                # arrays keep their own table and are not included here.
                reader = dict(format='json_object', encoding=table['sampling']['encoding'])
                fields = [dict(f, native_path=[f['native_name']]) for f in fields]
            else:
                reader = dict(format='json_array', encoding=table['sampling']['encoding'],
                              json_path=[container])
        if cms_positional:
            reader = dict(format='jsonl', encoding='utf-8', input_compression='gzip',
                          positional_string_arrays=True, header_records=1)
        if not route and fmt not in ('xlsx', 'xls', 'json', 'jsonl.gz', 'parquet') and source_row not in (1, 2, 55):
            sampling = table.get('sampling') or {}
            if pos_native:
                reader.update(pos_native[0])
            elif pos_part:
                reader.update(encoding='utf-8', delimiter=',',
                              encoding_evidence=pos_part['manifest_path'])
            elif source_row == 43 and zip_csv_only and 'encoding' not in sampling:
                # All three frozen parse_hud_chas_county collectors specify CP1252.
                reader.update(encoding='cp1252', delimiter=sampling.get('delimiter', ','),
                              encoding_evidence='frozen parse_hud_chas_county collectors: CSV_ENCODING')
            elif source_row == 18 and fmt == 'csv' and not sampling.get('encoding'):
                reader.update(encoding='utf-8-sig', delimiter=',',
                              encoding_evidence='frozen collectors/cms_part_d_prescribers.py')
            elif fmt == 'txt':
                reader = census_text_reader(table)
        if source_row == 9 and fmt == 'tsv':
            reader.update(format='tsv', section_boundary='cdc_wonder_notes')
        if zip_csv_only:
            reader['zip_member'] = table['archive_member']
            if source_row == 43:
                reader.update(hud_chas_sample_encoding(table, digest))
            encoding = reader['encoding']
            if encoding in ('latin-1 (byte-preserving fallback; publisher encoding unverified)',
                            'latin-1 (reversible fallback; publisher encoding unverified)'):
                reader.update(encoding='latin-1', encoding_evidence=encoding)
        if source_row == 2 and (private_occurrence or hints.get('latin1') or task == 'row-02-table-caaa2de780c8291cc82b9fbd'):
            # Frozen row-02 collectors decode original population CSVs as
            # Latin-1; grouped ages explicitly documents the F1 spelling.
            reader['encoding'] = 'latin-1'
            reader['encoding_evidence'] = 'frozen row-02 collectors; derive_county_grouped_ages.py'
        if ((source_row == 57 and zip_csv_only)
                or (source_row == 1 and task == 'row-01-table-c9806b0a4560e4e28fab8acc')) and hints.get('latin1'):
            reader.update(encoding='latin-1', encoding_evidence=
                          'Reversible byte-preserving fallback after strict UTF-8 failure; publisher encoding unverified')
        if acs_2024:
            member = table['name']
            with zipfile.ZipFile(path) as archive:
                matches = [info for info in archive.infolist() if info.filename == member]
                if len(matches) != 1 or matches[0].file_size != table.get('member_bytes'):
                    raise HeldTable('Frozen ACS 2024 ZIP member is missing, ambiguous, or differs in size: ' + member)
            # The frozen original reader splits each native line on literal pipes.
            # Quotes are data, not CSV quoting; do not apply the county selector.
            reader.update(encoding='utf-8-sig', delimiter='|', quotechar=None, zip_member=member,
                          encoding_evidence='Frozen ACS 2024 original member reader')
        if hints.get('preserve_empty_records') and not pos_native:
            reader['preserve_empty_records'] = True
        header_artifact = None
        if task == 'row-28-table-944a0b8602a647293e91229b':
            receipt = 'snapshots/first-2025-12/row_28/verification.json'
            if ((source_row, fmt, source, digest, size, asset['asset_id']) != (
                    28, 'csv', 'snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv',
                    '842516f0214ced0f5f9f96077ad4f5610727cd308b2ca8569622b10f44ef7124',
                    13583750, 'row-28-asset-14a069fee7e659c613651284')
                    or len(fields) != 56 or fields[-1]['native_position'] != 56
                    or fields[-1]['native_name'] != ''
                    or fields[-1]['field_id'] != 'row-28-field-3cf70a218d8cef13995f406e'):
                raise HeldTable('HRSA trailing header delimiter does not match the frozen occurrence')
            # The frozen archive-recovery record confirms one extra delimiter
            # in the header only. Keep its census identity as header metadata,
            # not as an invented column with no native record positions.
            header_artifact = dict(census_field=fields[-1], evidence=receipt,
                basis='Trailing header delimiter only; all 18640 source records have 55 native fields')
            fields = fields[:-1]
            reader.update(header_trailing_empty_field=True, expected_data_rows=18640)
        lineage = acs or dict(level='direct_record_field')
        if highway:
            try:
                lineage = highway_derivative(catalog, store, task, asset, path)
            except (ValueError, KeyError, SourceReferenceError) as error:
                provenance_gaps.append('Retained highway upstream receipt: ' + str(error))
        if dispensing_map:
            try:
                lineage = dispensing_map_derivative(catalog, store, task, source)
            except (ValueError, KeyError, SourceReferenceError) as error:
                provenance_gaps.append('Retained dispensing upstream receipt: ' + str(error))
        if route:
            reader = extra.prepare(table, fields, route)
            if route == 'archive_json':
                from substancenet_master_archive_variants import bind_archive_variants
                bind_archive_variants(table, fields, reader, path)
        schema_id = table['schema_id']
        if fmt == 'xlsx' and source_row == 55:
            layout_path = 'snapshots/first-2025-12/row_55/flow-layouts.json'
            layout = store.json(layout_path)[Path(source).name]
            if layout['input_sha256'] != digest:
                raise ValueError('Commuting layout does not identify these workbook bytes')
            width_columns = layout['schema'][0]
            if width_columns != 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[:len(width_columns)]:
                raise ValueError('Unexpected commuting layout column coordinates')
            from substancenet_master_xlsx import worksheet_declared_last_column
            last_column = worksheet_declared_last_column(path, reader['sheet'])
            if len(last_column) != 1:
                raise ValueError('Unexpected commuting worksheet dimension')
            width_columns = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[:max(len(width_columns), ord(last_column) - 64)]
            schema_id = task + '-physical-worksheet-v1'
            fields = [dict(native_name=letter, native_position=i,
                           field_id=f'{task}-worksheet-{letter}')
                      for i, letter in enumerate(width_columns, 1)]
        if fmt == 'csv.gz' and source_row == 55:
            fields, lineage = commuting_derivative(catalog, store, task, source)
            schema_id = task + '-commuting-unpivot-schema-v1'
        if fmt == 'csv.gz' and table['name'] in layouts:
            fields, lineage = geography_derivative(catalog, layouts[table['name']], task, table['name'])
            schema_id = task + '-historical-unpivot-schema-v1'
        role = asset.get('role', 'unclassified')
        upstream_status = ('recorded_transformation' if lineage.get('transformation') else
                           'recorded_original' if role == 'original' and asset.get('logical_original') is not False
                           else 'unresolved')
        if upstream_status == 'unresolved':
            provenance_gaps.append('Retained artifact source role is ' + str(role) +
                '; upstream derivation or publisher-original status remains unresolved')
        if provenance_gaps:
            upstream_status = 'incomplete'
        source_provenance = dict(census_asset=asset, census_table_id=task,
            retained_source_reference=source, preservation_path=restore_source,
            retained_sha256=digest, retained_size_bytes=size,
            source_role=role, logical_original=asset.get('logical_original'),
            physical_conversion_scope='Exact retained artifact; native row and field locators',
            upstream_lineage_status=upstream_status, upstream_lineage_gaps=provenance_gaps)
        if qies_page:
            source_provenance['capture_receipt_path'] = qies_pages.CAPTURE_RECEIPT
        descriptor = dict(source_row=source_row, source_occurrence_id=asset['asset_id'], table_id=task,
            schema_id=schema_id, artifact=dict(asset_id=asset['asset_id'], path=str(path),
            source_path=source, sha256=digest, identity_basis='verified_sha256',
            verification=cache.verification(path)), fields=fields, reader=reader,
            native_table=dict(kind='worksheet' if fmt in {'xlsx', 'xls'} else 'json_container' if fmt == 'json' and not qies_page else 'archive_member' if zip_csv_only or asr_layout or acs_2024 or qies_page else 'whole_file', name=reader['sheet'] if fmt in {'xlsx', 'xls'} else asset['path'] if (profile_alias or cms_profile) else table['name']),
            lineage=lineage, metadata=dict(census_table=table, source_provenance=source_provenance,
                source_role=role, logical_original=asset.get('logical_original'),
                upstream_lineage_status=upstream_status, upstream_lineage_gaps=provenance_gaps,
                release_eligible=False,
                **({'grouped_census_schema': schema, 'frozen_layout': layout, 'frozen_layout_path': layout_path} if fmt == 'xlsx' and source_row == 55 else {}),
                **({'private_input_review_pending': True} if private_occurrence else {})))
        if route:
            descriptor['native_table'] = dict(
                kind={'xls': 'worksheet', 'filegdb': 'layer', 'archive_json': 'json_container', 'native_json': 'json_container',
                      'geography': 'archive_partitions', 'acs_partitions': 'archive_partitions'}.get(
                          route, 'archive_member' if table.get('archive_member') else 'whole_file'),
                name=table['name'])
        if acs_2024:
            source_provenance['exact_archive_binding'] = dict(receipt_path=acs_native.RECEIPT,
                edition='2020–2024 ACS 5-Year Estimates', coverage_start='2020-01-01',
                coverage_end='2024-12-31',
                census_limitation='Census occurrence is retained unchanged; its 2019–2023 label and byte count are not the binding for these 2024 members.')
            descriptor['metadata']['archive_member_crc32'] = f'{matches[0].CRC:08x}'
            source_provenance.pop('census_table_id')
        if profile_alias:
            descriptor['metadata']['census_profile_alias'] = dict(label=table['name'],
                exact_whole_asset=asset['path'], basis='Recorded census profiler label; native header verified')
        if private_unresolved:
            descriptor['metadata']['private_input_review_pending'] = True
        if header_artifact:
            descriptor['metadata']['native_header_artifact'] = header_artifact
        if pos_part:
            descriptor['metadata'].update(private_input_review_pending=True, release_eligible=False,
                pos_part_receipt=pos_part)
        if cms_part:
            descriptor['metadata']['cms_part_receipt'] = cms_part
        return descriptor


_BATCH_WORKER = None


def initialize_batch_worker(configuration):
    global _BATCH_WORKER
    _BATCH_WORKER = BatchWorkerContext(configuration)
    # Arrow conversion remains single threaded inside each independently
    # admitted process; this is unrelated to the agent's process target.
    import pyarrow
    pyarrow.set_cpu_count(1)
    pyarrow.set_io_thread_count(1)


def close_batch_worker():
    global _BATCH_WORKER
    if _BATCH_WORKER is not None:
        _BATCH_WORKER.close()
        _BATCH_WORKER = None


def execute_table_chunk(chunk):
    if 'configuration' in chunk:
        _BATCH_WORKER.configure(chunk['configuration'])
    for job in chunk['jobs']:
        if worker_stopping():
            raise WorkerInterrupted()
        task = job['task_id']
        emit_worker_event('task_started', task_id=task, activity='Resolve exact input and convert native table')
        try:
            table = _BATCH_WORKER.lookup('tables', task)
            descriptor = _BATCH_WORKER.descriptor(table, job.get('repair_hints', {}))
            result = build_table(descriptor, _BATCH_WORKER.output, commit=False)
            emit_worker_event('task_result', task_id=task, state='output_written',
                ready_receipt=result['ready_receipt'], manifest=result['manifest_path'],
                rows=result['row_count'], bytes_written=sum(item['size'] for item in result['data_files']),
                disposition=result['disposition'], request_fingerprint=result['request_fingerprint'],
                resumed=result.get('resumed', False),
                conversion_capability=CENSUS_CONVERSION_CAPABILITY,
                source_occurrence_id=descriptor['source_occurrence_id'],
                source_path=descriptor['artifact']['source_path'],
                artifact_sha256=descriptor['artifact']['sha256'],
                record_namespace=result['record_identity']['namespace'],
                native_locator_convention=result['record_identity']['locator_convention'],
                preserve_empty_records=descriptor['reader'].get('preserve_empty_records', False))
        except WorkerInterrupted:
            emit_worker_event('task_result', task_id=task, state='interrupted',
                              message='Orderly worker stop; any promoted ready receipt is recovered on resume')
            raise
        except HeldTable as error:
            emit_worker_event('task_result', task_id=task, state='held', message=str(error), hold_kind='source_review',
                              conversion_capability=CENSUS_CONVERSION_CAPABILITY)
        except (ValueError, LookupError, RuntimeError, OSError) as error:
            resource_hold = ('Restoration admission held:' in str(error) or
                             (isinstance(error, OSError) and error.errno == 28))
            emit_worker_event('task_result', task_id=task, state='held' if resource_hold else 'failed',
                hold_kind='resource' if resource_hold else None, message=type(error).__name__ + ': ' + str(error),
                conversion_capability=CENSUS_CONVERSION_CAPABILITY)


def batch_family(source_row, workbook_only=False, json_only=False, gzip_only=False, zip_csv_only=False):
    family = {1: 'geography', 2: 'population'}.get(source_row, f'row-{source_row:02d}-csv')
    if workbook_only and source_row != 1:
        family = f'row-{source_row:02d}-xlsx'
    if json_only:
        family = f'row-{source_row:02d}-json'
    if gzip_only:
        family = f'row-{source_row:02d}-gzip'
    if zip_csv_only:
        family = f'row-{source_row:02d}-zip-csv'
    return family


def selected_table(table, configuration):
    if configuration.get('table_ids') and table['table_id'] not in configuration['table_ids']:
        return False
    target = configuration.get('private_unresolved_table')
    if target is not None and table['table_id'] != target:
        return False
    fmt = table.get('format')
    source_row = configuration['source_row']
    if configuration.get('retained_profile'):
        import substancenet_master_profiles as profiles
        return (source_row == table.get('row') and configuration['family'] == profiles.family(source_row)
                and profiles.selects(table))
    if configuration.get('family') == 'row-27-hrsa-headers':
        from substancenet_master_hrsa import selects
        return source_row == 27 and selects(table)
    route = configuration.get('extra_reader')
    if route:
        return (source_row == table.get('row') and fmt in configuration['native_formats']
                and extra.kind(table) == route)
    if configuration.get('census_dispatch') and extra.kind(table):
        return False  # One canonical reader per selector.
    if source_row == 45 and is_variable_dictionary(table):
        return False
    if source_row == qies_pages.SOURCE_ROW:
        if configuration.get('family') == qies_pages.FAMILY:
            return qies_pages.selects(table)
        if qies_pages.selects(table):
            return False
    if configuration.get('family') == asr.FAMILY:
        return source_row == 46 and asr.table_layout(table) is not None
    bound_fcc_terminal = table['table_id'] in configuration.get('fcc_terminal_ids', ())
    if source_row == 47 and acs_native.selects(table):
        return configuration.get('family') == acs_native.FAMILY
    if configuration.get('family') == acs_native.FAMILY:
        return False
    if source_row == 47 and acs_sequence.selects(table):
        return configuration.get('family') == acs_sequence.FAMILY
    if configuration.get('family') == acs_sequence.FAMILY:
        return False
    if configuration.get('family') == fcc_terminal.FAMILY:
        return bound_fcc_terminal and table.get('row') == source_row == 50 and fmt == 'json'
    if bound_fcc_terminal:
        return False
    if configuration.get('family') == irs_xls.FAMILY:
        member = table.get('archive_member')
        return (table.get('row') == source_row == 57 and fmt == 'zip'
                and bool(table.get('schema_complete')) and isinstance(member, str)
                and member.lower().endswith('.xls') and table.get('name', '').startswith(member + '#')
                and len(table['name']) > len(member) + 1)
    if configuration.get('fbi_private_pilot') and table['table_id'] not in configuration['fbi_private_ids']:
        return False
    if configuration.get('arcos_private_pilot') and table['table_id'] != 'row-22-table-04c2f907dfa1e8a507489ff8':
        return False
    if configuration['crosswalk_only'] and table['table_id'] != 'row-01-table-2d8adfbb77fcedb73b000bde':
        return False
    if configuration.get('census_dispatch'):
        if fmt not in configuration['native_formats']:
            return False
        if fmt == 'zip':
            member = str(table.get('archive_member') or '').lower()
            if configuration['zip_csv_only'] and not member.endswith(('.csv', '.tsv')):
                return False
            if configuration['workbook_only'] and not member.endswith('.xlsx'):
                return False
            if configuration['json_only'] and not (source_row == 59 and table.get('name') == 'features'):
                return False
        if fmt == 'json' and not table.get('json_container'):
            return False
        return bool(table.get('schema_complete'))
    if configuration['zip_csv_only']:
        if fmt != 'zip' or not str(table.get('archive_member')).lower().endswith('.csv'):
            return False
    elif configuration['json_only']:
        containers = {5: ('features', 'fields', 'object metadata'), 14: ('data', 'filters')}
        if source_row == 59:
            return fmt == 'zip' and table['name'] == 'features' and bool(table.get('schema_complete'))
        if fmt != 'json' or table.get('json_container') not in containers.get(source_row, ()):
            return False
    elif configuration['gzip_only']:
        if fmt != 'csv.gz' and not (source_row == 2 and fmt == 'tsv.gz'):
            return False
    elif configuration['workbook_only']:
        if fmt != 'xlsx' and not (source_row == 57 and fmt == 'zip' and
                                  str(table.get('archive_member')).lower().endswith('.xlsx')):
            return False
    elif fmt not in ({'csv.gz', 'xlsx', 'txt'} if source_row == 1 else {'csv.gz'} if source_row == 55 else {'csv', 'tsv'} if source_row == 9 else {'csv', 'jsonl.gz'} if source_row == 18 else {'csv'}):
        return False
    return bool(table.get('schema_complete'))


def plan_table_chunks(catalog, cache, journal, family, configuration, *, chunk_tables,
                      retry_failed=False, retry_held=False, pending_only=False, limit=None,
                      planning_progress=None, reuse_existing=None):
    """Read the frozen catalog once and queue bounded groups sharing one asset."""
    selected, scanned, current_asset, jobs, asset = 0, 0, None, [], None
    last_report = time.monotonic()

    def group():
        fmt = jobs[0]['format']
        size = max(0, int(asset.get('size_bytes') or 0))
        # CSV/worksheet readers bound their decoded batches. JSON arrays are
        # materialized by the existing exact reader, so reserve expansion space.
        memory = max(512 * MIB, size * 6) if fmt == 'json' else 768 * MIB if fmt == 'xlsx' or configuration['workbook_only'] else 384 * MIB
        output = max(128 * MIB, size * 2) if fmt in {'csv', 'tsv'} else 128 * MIB if fmt == 'zip' else 512 * MIB
        if configuration.get('extra_reader'):
            # Include GDAL/Arrow buffers and the decoded BIFF workbook.
            memory = max(memory, 768 * MIB, size * 12 if fmt == 'xls' else 0)
            output = (512 * MIB if configuration['extra_reader'] == 'acs_partitions'
                      else max(256 * MIB, size * 3))
        if family == qies_pages.FAMILY:
            # One bounded JSON page per worker; the immutable ZIP is shared.
            memory, output = 512 * MIB, 32 * MIB
        if family == fcc_terminal.FAMILY:
            # One object, not a manifest-sized array per census table.
            output = max(8 * MIB, size * 2)
        checksum = asset.get('sha256')
        if configuration.get('extra_reader') in ('fcc_pages', 'fcc_identity'):
            from substancenet_master_fcc_pages import reservation
            return reservation(jobs, asset, configuration['extra_reader'], cache)
        disk_bytes = output * len(jobs)
        if family == acs_native.FAMILY:
            checksum, size = acs_native.SHA256, acs_native.SIZE
            disk_bytes = sum(max(128 * MIB, 2 * job['member_bytes']) for job in jobs)
        if family == acs_sequence.FAMILY:
            _, _, checksum, size = acs_sequence.ARCHIVES[current_asset]
            # Keep per-table output reservations bounded independently of the
            # shared 7 GB archive. The largest native sequence is ~250 columns.
            disk_bytes = 384 * MIB * len(jobs)
        cached = cache.lookup('artifact:' + checksum, checksum, size) if checksum else None
        # Split restoration caches the ordered parts as well as the reassembled input.
        input_bytes = size * (2 if family == acs_sequence.FAMILY or configuration.get('extra_reader') == 'acs_partitions' else 1) if cached is None else 0
        return {'jobs': list(jobs), 'asset_id': current_asset,
                'memory_bytes': memory, 'disk_bytes': disk_bytes,
                'input_identity': checksum or current_asset,
                'input_bytes': input_bytes}

    deferred_path = os.environ.get('SUBSTANCENET_DEFERRED_TABLES')
    deferred_tables = set(json.loads(Path(deferred_path).read_text())) if deferred_path and Path(deferred_path).is_file() else set()
    cursor = catalog.execute("SELECT payload FROM records WHERE catalog='tables' AND source_row=? ORDER BY asset_id,ordinal",
                             (configuration['source_row'],))
    for payload, in cursor:
        scanned += 1
        now = time.monotonic()
        if planning_progress and now - last_report >= 1.0:
            planning_progress(scanned)
            last_report = now
        table = json.loads(payload)
        if not selected_table(table, configuration):
            continue
        task = table['table_id']
        if task in deferred_tables:
            continue
        previous = journal.get(family, task) or {}
        state = previous.get('state')
        if state == 'validated':
            continue
        if reuse_existing is not None and reuse_existing(family, table):
            continue
        resource_hold = state == 'held' and previous.get('hold_kind') == 'resource'
        repaired_capability = capability_retry(previous, table)
        if retry_failed:
            if state != 'failed':
                continue
        elif retry_held:
            if state != 'held':
                continue
        elif state in {'failed', 'held'} and not (resource_hold or repaired_capability):
            continue
        if pending_only and state in {'failed', 'held'} and not (resource_hold or repaired_capability):
            continue
        if limit is not None and selected >= limit:
            break
        if jobs and (table['asset_id'] != current_asset or len(jobs) >= chunk_tables):
            yield group()
            jobs = []
        if table['asset_id'] != current_asset:
            current_asset = table['asset_id']
            records = catalog.execute("SELECT payload FROM records WHERE catalog='assets' AND identity=? LIMIT 2",
                                      (current_asset,)).fetchall()
            # Let the worker retain the exact lookup defect as a failed table.
            asset = json.loads(records[0][0]) if len(records) == 1 else {}
        jobs.append({'task_id': task, 'format': table['format'], 'repair_hints': previous.get('repair_hints', {})})
        if family == acs_native.FAMILY:
            jobs[-1]['member_bytes'] = max(0, int(table.get('member_bytes') or 0))
        selected += 1
    if jobs:
        yield group()


def run(repo, work, crosswalk_only=False, workbook_only=False, source_row=1, retry_failed=False,
        limit=None, pending_only=False, json_only=False, gzip_only=False, zip_csv_only=False,
        workers=None, chunk_tables=8, retry_held=False, *, arcos_private_pilot=False, fbi_private_pilot=False, max_workers=None,
        resource_sampler=None, progress_observer=None, heartbeat_seconds=1.0, stop_grace_seconds=10.0,
        private_unresolved_table=None, table_ids=()):
    """Convert native tables with one coordinator and reusable process workers."""
    from substancenet_master_data import MasterCommitCoordinator

    if type(chunk_tables) is not int or not 1 <= chunk_tables <= 64:
        raise ValueError('chunk_tables must be between 1 and 64')
    if limit is not None and (type(limit) is not int or limit < 0):
        raise ValueError('limit must be a nonnegative integer')
    if sum(bool(value) for value in (retry_failed, retry_held, pending_only)) > 1:
        raise ValueError('Choose only one of retry_failed, retry_held, or pending_only')
    repo, work = Path(repo).resolve(), Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    family = batch_family(source_row, workbook_only, json_only, gzip_only, zip_csv_only)
    if arcos_private_pilot:
        if source_row != 22 or not gzip_only:
            raise ValueError('ARCOS pilot requires row 22 gzip')
        family += '-private-pilot'
    if fbi_private_pilot:
        if source_row != 46 or not zip_csv_only or arcos_private_pilot:
            raise ValueError('FBI pilot requires row 46 ZIP CSV')
        family += '-private-pilot'
    private_output = arcos_private_pilot or fbi_private_pilot or (source_row == 29 and gzip_only)
    if private_unresolved_table is not None:
        plain_private = not gzip_only and (source_row, private_unresolved_table) in {(22, 'row-22-table-06d2e8880f5047a9960ee644'), (44, 'row-44-table-16763e92ce1c7f99aa04c676')}
        if ((not plain_private and not gzip_only) or json_only or workbook_only or zip_csv_only
                or crosswalk_only or arcos_private_pilot or fbi_private_pilot
                or not re.fullmatch(fr'row-{source_row:02d}-table-[0-9a-f]+', private_unresolved_table)):
            raise ValueError('Private unresolved staging requires one exact table ID in a CSV batch')
        family += '-private-unresolved'
    output = (work / 'private-staging' if private_output or private_unresolved_table else work) / (family + '-batch')
    configuration = dict(repo=str(repo), work=str(work), output=str(output), source_row=source_row,
        crosswalk_only=crosswalk_only, workbook_only=workbook_only, json_only=json_only,
        gzip_only=gzip_only, zip_csv_only=zip_csv_only, arcos_private_pilot=arcos_private_pilot, fbi_private_pilot=fbi_private_pilot)
    configuration['private_unresolved_table'] = private_unresolved_table
    configuration['table_ids'] = frozenset(table_ids)
    packaging = 'private_review_pending' if private_unresolved_table or (source_row == 29 and gzip_only) else 'pending'
    if fbi_private_pilot:
        with (work / 'row-46-zip-csv-jobs.jsonl').open() as journal_file:
            configuration['fbi_private_ids'] = frozenset(
                item['task_id'] for item in map(json.loads, journal_file)
                if item.get('state') == 'held' and (item.get('message') or '').startswith(
                    'Private legacy-regression archive occurrence;'))
        if not configuration['fbi_private_ids']:
            raise ValueError('No exact private FBI hold entries found')
    operation_id = os.environ.get('SUBSTANCENET_MASTER_OPERATION_ID')
    sample = resource_sampler or sample_resources
    controls = ParallelControls(work, workers, max_workers)
    current_resources = {}
    current_workers = []
    last_progress = 0.0
    journal = None
    recovery_issues = []
    invocation = dict(validated_tables=0, resumed_tables=0, failed_tables=0, held_tables=0,
                      interrupted_tables=0, recovered_tables=0)

    def write_progress(resources, active_workers, activity=None):
        nonlocal current_resources, current_workers, last_progress
        current_resources, current_workers = dict(resources), list(active_workers)
        totals = journal.totals() if journal is not None else {}
        counts = dict(totals, usable_structured_tables=None, reader_work_remaining=None,
                      concrete_conversion_exceptions=0)
        report = dict(stage=3, activity=activity or f'Frozen Census {family} parallel batch',
            updated_utc=utc_now(), operation_id=operation_id, coordinator_pid=os.getpid(),
            family=family, source_row=source_row, counts=counts, invocation=dict(invocation),
            workers=current_workers, resources=current_resources,
            issues=(journal.issues() if journal is not None else []) + recovery_issues[:10],
            publication_preparation='Private batch; package not assembled')
        _write_json(work / 'progress.json', report)
        last_progress = time.monotonic()
        if progress_observer is not None:
            progress_observer(report)

    def startup_progress(activity, force=False):
        if not force and time.monotonic() - last_progress < heartbeat_seconds:
            return
        limits = controls.read()
        resources = dict(sample(work, []), **limits, parallel_capable=True, active_workers=0,
            admitted_workers=0, runnable_tasks=0, idle_eligible_workers=0,
            process_pool_workers=0, throttling_reason=activity)
        write_progress(resources, [], activity)

    with coordinator_lock(work):
        startup_progress('Importing validated batch receipts', force=True)
        journal = BatchJournal(work)
        cache = catalog = None
        try:
            journal.import_existing(lambda name, count: startup_progress('Importing validated batch receipts: ' + name))
            startup_progress('Recovering durable completed table receipts', force=True)
            with MasterCommitCoordinator(output) as coordinator:
                recovered = coordinator.recover_ready(progress=lambda event:
                    startup_progress('Recovering durable completed table receipts'))
                for record in recovered:
                    task = record['table_id']
                    old = journal.get(family, task)
                    if old and old.get('state') == 'validated' and old.get('manifest') == record['manifest_path']:
                        continue
                    journal.record(family, task, 'validated', manifest=record['manifest_path'],
                        output_root=str(output.relative_to(work)),
                        ready_receipt=record['ready_receipt'], rows=record['row_count'],
                        bytes_written=record['bytes_written'], disposition=record['disposition'],
                        request_fingerprint=record['request_fingerprint'], resumed=True,
                        packaging=packaging, message=None, hold_kind=None)
                    invocation['recovered_tables'] += 1
                for issue in coordinator.recovery_errors:
                    recovery_issues.append(dict(issue, disposition='recovery_review_pending'))

                inputs = work / 'inputs'
                cache = VerifiedFileCache(inputs / 'cache')
                catalog = sqlite3.connect(f'file:{inputs / "catalog.sqlite3"}?mode=ro', uri=True)

                def planning_progress(scanned):
                    # Planning streams ahead of the bounded queue. A large run
                    # may only scan completed receipts, so it still heartbeats.
                    resources = dict(current_resources)
                    resources['throttling_reason'] = 'Planning frozen catalog; already validated receipts are skipped'
                    write_progress(resources, current_workers)

                chunks = plan_table_chunks(catalog, cache, journal, family, configuration,
                    chunk_tables=chunk_tables, retry_failed=retry_failed, retry_held=retry_held,
                    pending_only=pending_only, limit=limit, planning_progress=planning_progress)

                def event_received(event):
                    kind = event['event']
                    if kind == 'chunk_admitted':
                        for task in event['tasks']:
                            journal.record(family, task, 'planned', pid=event['pid'], chunk_id=event['chunk_id'])
                    elif kind == 'task_started':
                        journal.record(family, event['task_id'], 'running', pid=event['pid'], chunk_id=event['chunk_id'])
                    elif kind == 'task_result':
                        state, task = event['state'], event['task_id']
                        details = {key: value for key, value in event.items()
                                   if key not in {'event', 'state', 'task_id', 'monotonic'}}
                        # A late stop notification cannot supersede a receipt
                        # already finalized by this sole coordinator.
                        old = journal.get(family, task) or {}
                        if old.get('state') == 'validated' and state != 'output_written':
                            return
                        journal.record(family, task, state, **details)
                        if state == 'output_written':
                            committed = coordinator.commit(event['ready_receipt'])
                            journal.record(family, task, 'validated', **details, packaging=packaging,
                                output_root=str(output.relative_to(work)),
                                build_fingerprint=committed['build_fingerprint'], message=None, hold_kind=None)
                            invocation['validated_tables'] += 1
                            invocation['resumed_tables'] += int(event.get('resumed', False))
                        elif state in {'failed', 'held', 'interrupted'}:
                            invocation[state + '_tables'] += 1

                stats = run_process_pool(chunks, work=work, initializer=initialize_batch_worker,
                    worker=execute_table_chunk, finalizer=close_batch_worker, configuration=configuration,
                    on_event=event_received, on_progress=write_progress, workers=workers,
                    max_workers=max_workers, resource_sampler=resource_sampler,
                    idle_callback=coordinator.checkpoint, heartbeat_seconds=heartbeat_seconds,
                    stop_grace_seconds=stop_grace_seconds)
                coordinator.checkpoint(force=True)
                final_resources = dict(current_resources, active_workers=0, process_pool_workers=0,
                    runnable_tasks=0, idle_eligible_workers=0,
                    throttling_reason='Interrupted; durable completed receipts retained for resume' if stats['stopped'] else None,
                    **stats)
                write_progress(final_resources, [],
                    f'Frozen Census {family} batch interrupted' if stats['stopped'] else f'Frozen Census {family} batch drained')
                result = dict(journal.totals(), invocation=invocation, parallel=stats,
                    status='interrupted' if stats['stopped'] else 'completed_with_failures' if invocation['failed_tables'] else 'drained',
                    exit_code=2 if stats['stopped'] or invocation['interrupted_tables'] else 1 if invocation['failed_tables'] else 0)
                print(json.dumps(result))
                return result
        finally:
            if catalog is not None:
                catalog.close()
            if cache is not None:
                cache.close()
            journal.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--crosswalk-only', action='store_true')
    parser.add_argument('--workbook-only', action='store_true')
    parser.add_argument('--limit', type=int)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--pending-only', action='store_true', help='Select pending/interrupted tasks and retry resource holds')
    selection.add_argument('--retry-failed', action='store_true', help='Select only previously failed tasks; retain cumulative counts')
    selection.add_argument('--retry-held', action='store_true', help='Explicitly retry held source or resource conditions')
    parser.add_argument('--source-row', type=int, default=1)
    parser.add_argument('--json-only', action='store_true')
    parser.add_argument('--gzip-only', action='store_true')
    parser.add_argument('--zip-csv-only', action='store_true')
    parser.add_argument('--workers', type=int, help='Agent-selected process target within configured ceiling; independent of CPU cores')
    parser.add_argument('--chunk-tables', type=int, default=8, help='Maximum tables per coherent same-asset chunk (1-64)')
    parser.add_argument('--arcos-private-pilot', action='store_true')
    parser.add_argument('--fbi-private-pilot', action='store_true')
    parser.add_argument('--private-unresolved-table')
    parser.add_argument('--table-id', action='append', default=[], help='Restrict selection to exact table IDs')
    args = parser.parse_args()
    outcome = run(args.repo, args.workspace, args.crosswalk_only, args.workbook_only, args.source_row,
        args.retry_failed, args.limit, args.pending_only, args.json_only, args.gzip_only, args.zip_csv_only,
        args.workers, args.chunk_tables, args.retry_held, arcos_private_pilot=args.arcos_private_pilot, fbi_private_pilot=args.fbi_private_pilot,
        private_unresolved_table=args.private_unresolved_table, table_ids=args.table_id)
    sys.exit(outcome['exit_code'])
