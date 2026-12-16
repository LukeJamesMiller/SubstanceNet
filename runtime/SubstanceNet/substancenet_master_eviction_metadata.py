"""Frozen Eviction Lab variable dictionaries; not independent CSV tables."""

_PREFIX = 'snapshots/first-2025-12/row_45/'
_BINDINGS = {
    'row-45-table-09f2dff519bee9a28e5eef9f-151ec3d92d9733d7f6417161': (
        'row-45-asset-f9c9a6c215fe6dc1acdae52a', 'row-45-schema-20218ba70e3c535138b698dc',
        'allstates_monthly_county_2020_2021'),
    'row-45-table-95edbac983292223c3ff31e3-52fe9c6b3ca7c8fa1bea48af': (
        'row-45-asset-eafd12a4823783146943a3c3', 'row-45-schema-b676a215c7c8a400e59ad415',
        'all_sites_weekly_county_2020_2021'),
    'row-45-table-abe4a3299866f68cbc362f50-b64318cfea4a0f698f194c48': (
        'row-45-asset-6c28b7c2b7b5d4867bb28655', 'row-45-schema-8468c8210040db631e86530d',
        'allstates_weekly_county_2020_2021'),
    'row-45-table-ccbb88b10f94015c03072006-52fe9c6b3ca7c8fa1bea48af': (
        'row-45-asset-9128e47d257d5fed4fc9e425', 'row-45-schema-b676a215c7c8a400e59ad415',
        'all_sites_monthly_county_2020_2021'),
}


def is_variable_dictionary(table):
    """Match the verified descriptor, never a physical CSV or another sidecar."""
    binding = _BINDINGS.get(table.get('table_id'))
    if binding is None:
        return False
    asset, schema, stem = binding
    return (table.get('row') == 45 and table.get('format') == 'csv'
            and table.get('asset_id') == asset and table.get('schema_id') == schema
            and table.get('name') == stem + '.csv'
            and table.get('evidence') == [_PREFIX + stem + '.variables.json'])
