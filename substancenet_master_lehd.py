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


def build_slice(repository, workspace):
    """Adopt one frozen production aggregate and exercise its public trace."""
    import sqlite3
    from pathlib import Path
    from substancenet_master_data import MasterInterface, RECORD_ID_COLUMN, build_table, _write_json

    workspace = Path(workspace)
    relative, commit, receipt = read_receipt(repository, 2017, 'JT00')
    path = relative.removesuffix('.json') + '.parquet'
    with sqlite3.connect(f"file:{workspace / 'inputs/catalog.sqlite3'}?mode=ro", uri=True) as db:
        def one(sql, args):
            rows = db.execute(sql, args).fetchall()
            if len(rows) != 1:
                raise ValueError(f'Expected one catalog result for {args}, got {len(rows)}')
            return json.loads(rows[0][0])

        asset = one("SELECT payload FROM records WHERE catalog='assets' AND source_row=56 AND json_extract(payload,'$.path')=?", (path.split('/row_56/', 1)[1],))
        table = one("SELECT payload FROM records WHERE catalog='tables' AND asset_id=? AND json_extract(payload,'$.name')=?", (asset['asset_id'], asset['path']))
        fields = [json.loads(row[0]) for row in db.execute("SELECT r.payload FROM records r, json_each(r.payload, '$.schema_ids') j WHERE r.catalog='fields' AND r.source_row=56 AND j.value=?", (table['schema_id'],))]
        inputs = resolve_inputs(db, receipt)
    if (asset['sha256'], asset['size_bytes'], table['row_count']) != (receipt['sha256'], receipt['file_bytes'], receipt['records']):
        raise ValueError('Frozen census and aggregate receipt disagree')
    for field in fields:
        pos = field['position']
        field.update(native_position=pos+1, census_native_position=pos,
                     census_position_convention='zero_based', native_name=field['name'])
    source = workspace / 'lehd-slice-original.parquet'
    if not source.exists():
        tmp = source.with_suffix('.tmp')
        with tmp.open('wb') as stream:
            subprocess.run(['git','-C',str(repository),'show',f'6dd302787fbf6995ac15d32c2b5fc8e37192d8e3:{path}'], stdout=stream, check=True)
        tmp.replace(source)
    transformation = dict(transformation_id='lodes-county-flows-2017-JT00',
                          operation='Aggregate job counts to county origin/destination pairs within year and job type',
                          grouping_keys=['workplace_county','residence_county','year'],
                          configuration={k: receipt[k] for k in ('year','job_type','fields','geography','interpretation')},
                          receipt_path=relative, receipt_commit=commit, inputs=inputs,
                          known_gaps=['Executable historical recipe not yet located; operation documented by retained receipt.'])
    root = workspace / 'vertical-aggregate'
    result = build_table(dict(source_occurrence_id=asset['asset_id'], source_row=56,
                       table_id=table['table_id'], schema_id=table['schema_id'], fields=fields,
                       artifact=dict(asset_id=asset['asset_id'], path=str(source), source_path=path,
                                     sha256=asset['sha256'], identity_basis='verified_sha256'),
                       reader=dict(format='parquet', adoption_mode='hardlink'), metadata=table,
                       lineage=dict(level='input_tables_and_transformation', transformation=transformation)), root)
    interface = MasterInterface(root)
    sample = next(interface.scan(result['master_table_id'], columns=['S000'], include_record_id=True)).slice(0,1).to_pylist()[0]
    trace = interface.trace(sample[RECORD_ID_COLUMN], 'S000')
    assert result['row_count'] == receipt['records'] and trace['transformation']['inputs'] == inputs
    _write_json(workspace / 'lehd-slice-check.json', dict(rows=result['row_count'], input_tables=len(inputs), sample=sample, trace=trace))
