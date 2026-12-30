"""Exact 2024 ACS original archive; never substitute the county derivatives."""
import re

from substancenet_master_acs_restore import split_receipt

FAMILY = 'row-47-acs-2024-native-zip'
ASSET_ID = 'row-47-asset-64e3f656c5974f39067ab0c8'
SOURCE = 'snapshots/first-2025-12/row_47/5YRData.zip'
RECEIPT = SOURCE + '.reassembly.json'
SHA256 = 'b06a4ef7bddd232d5829ed90948d251441a58464c127b03a0c2fd68f18e259ff'
SIZE = 12370801169
MEMBER = r'data/prt01/prod/sumfile_new/output/2024/5YRData/acsdt5y2024-[bc][0-9a-z]+[.]dat'


def selects(table):
    return (table.get('row') == 47 and table.get('asset_id') == ASSET_ID
            and table.get('format') == 'zip' and table.get('schema_complete')
            and table.get('archive_inventory_evidence') == RECEIPT
            and re.fullmatch(MEMBER, table.get('name') or '') is not None)


def restore(resolver, store, asset):
    if (asset.get('asset_id'), asset.get('format'), asset.get('evidence_reference'), asset.get('path')) != (
            ASSET_ID, 'zip', SOURCE, '5YRData.zip'):
        raise ValueError('The ACS native member does not identify the frozen archive occurrence')
    original = store.json(RECEIPT)
    if (original['sha256'], original['file_bytes'], original['file_name'],
            original['coverage_start'], original['coverage_end']) != (
            SHA256, SIZE, '5YRData.zip', '2020-01-01', '2024-12-31'):
        raise ValueError('Frozen ACS 2024 reassembly receipt disagrees with the native archive identity')
    return resolver.restore(split_receipt(dict(original, bytes=SIZE, ordered_members=original['ordered_parts'])))
