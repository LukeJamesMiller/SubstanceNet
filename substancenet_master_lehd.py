"""Bind frozen county-flow receipts to exact census input tables, without rebuilding flows."""
import json
import subprocess
from pathlib import PurePosixPath

RECEIPT_COMMIT = 'e56f83d1f'


def resolve_inputs(connection, receipt):
    assets = {}
    for payload, in connection.execute("SELECT payload FROM records WHERE catalog='assets' AND source_row=56"):
        asset = json.loads(payload)
        name = PurePosixPath(asset['path']).name
        assets.setdefault((name, asset.get('sha256')), []).append(asset)
    tables = {}
    for asset_id, table_id, schema_id, payload in connection.execute(
        "SELECT asset_id,table_id,schema_id,payload FROM records WHERE catalog='tables' AND source_row=56"
    ):
        tables.setdefault(asset_id, []).append((table_id, schema_id, json.loads(payload)))
    result = []
    for item in receipt['source_files']:
        name, sha256 = item['original'], item['sha256']
        matches = [(asset, tid, sid) for asset in assets.get((name, sha256), [])
                   for tid, sid, table in tables.get(asset['asset_id'], []) if table['name'] == name]
        if len(matches) != 1:
            raise ValueError(f'{name}: expected one exact census artifact/table match, got {len(matches)}')
        asset, table_id, schema_id = matches[0]
        result.append(dict(artifact_id=asset['asset_id'], sha256=sha256, table_id=table_id,
                           schema_id=schema_id, native_table=name, records=item['records']))
    if len({row['table_id'] for row in result}) != len(result):
        raise ValueError('Duplicate table in county-flow receipt')
    if sum(row['records'] for row in result) != receipt['input_records']:
        raise ValueError('County-flow input counts do not reconcile')
    return result


def read_receipt(repository, year, job_type):
    year = str(year)
    if year not in {'2017', '2018', '2019', '2020'} or job_type not in {f'JT{i:02d}' for i in range(6)}:
        raise ValueError('Not a frozen county-flow receipt selector')
    path = f'snapshots/first-2025-12/row_56/county-flows/{year}-{job_type}.json'
    commit = subprocess.check_output(['git', '-C', str(repository), 'rev-parse', RECEIPT_COMMIT], text=True).strip()
    raw = subprocess.check_output(['git', '-C', str(repository), 'show', f'{commit}:{path}'])
    receipt = json.loads(raw)
    if str(receipt['year']) != year or receipt['job_type'] != job_type:
        raise ValueError('Receipt selector mismatch')
    return path, commit, receipt
