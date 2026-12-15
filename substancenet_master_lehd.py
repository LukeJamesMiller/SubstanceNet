"""Bind frozen county-flow receipts to exact census input tables, without rebuilding flows."""
import json
import subprocess
from pathlib import Path, PurePosixPath

RECEIPT_COMMIT = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'


def input_index(connection):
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
    return assets, tables


def resolve_inputs(connection, receipt, index=None):
    assets, tables = input_index(connection) if index is None else index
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
    if year not in {str(y) for y in range(2017, 2025)} or job_type not in {f'JT{i:02d}' for i in range(6)}:
        raise ValueError('Not a frozen county-flow receipt selector')
    path = f'snapshots/first-2025-12/row_56/county-flows/{year}-{job_type}.json'
    commit = subprocess.check_output(['git', '-C', str(repository), 'rev-parse', RECEIPT_COMMIT], text=True).strip()
    raw = subprocess.check_output(['git', '-C', str(repository), 'show', f'{commit}:{path}'])
    receipt = json.loads(raw)
    if str(receipt['year']) != year or receipt['job_type'] != job_type:
        raise ValueError('Receipt selector mismatch')
    return path, commit, receipt


def build_slice(repository, workspace, year=2017, job_type='JT00', index=None, inputs=None):
    """Adopt one frozen production aggregate and exercise its public trace."""
    import sqlite3
    from pathlib import Path
    from substancenet_master_data import MasterInterface, RECORD_ID_COLUMN, build_table, _write_json

    workspace = Path(workspace)
    relative, commit, receipt = read_receipt(repository, year, job_type)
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
        if inputs is None:
            inputs = resolve_inputs(db, receipt, index)
    if (asset['sha256'], asset['size_bytes'], table['row_count']) != (receipt['sha256'], receipt['file_bytes'], receipt['records']):
        raise ValueError('Frozen census and aggregate receipt disagree')
    for field in fields:
        pos = field['position']
        field.update(native_position=pos+1, census_native_position=pos,
                     census_position_convention='zero_based', native_name=field['name'])
    source = workspace / 'lehd-originals' / f'{year}-{job_type}.parquet'
    source.parent.mkdir(exist_ok=True)
    if not source.exists():
        tmp = source.with_suffix('.tmp')
        with tmp.open('wb') as stream:
            subprocess.run(['git','-C',str(repository),'show',f'6dd302787fbf6995ac15d32c2b5fc8e37192d8e3:{path}'], stdout=stream, check=True)
        tmp.replace(source)
    transformation = dict(transformation_id=f'lodes-county-flows-{year}-{job_type}',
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
    return dict(manifest=result['manifest_path'], rows=result['row_count'], input_tables=len(inputs), sample=sample, trace=trace, request_fingerprint=result['request_fingerprint'])


def run(repository, workspace):
    import os
    import shutil
    import sqlite3
    from substancenet_master_data import _write_json

    journal = workspace / 'lehd-jobs.jsonl'
    latest = {}
    if journal.exists():
        with journal.open() as stream:
            for line in stream:
                row = json.loads(line)
                latest[row['task_id']] = row

    def record(task, state, **details):
        row = dict(task_id=task, state=state, **details)
        with journal.open('a') as stream:
            stream.write(json.dumps(row) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
        latest[task] = row

    with sqlite3.connect(f"file:{workspace / 'inputs/catalog.sqlite3'}?mode=ro", uri=True) as db:
        index = input_index(db)
    for year in range(2017, 2025):
        for j in range(6):
            job_type = f'JT{j:02d}'
            task = f'row-56-{year}-{job_type}'
            if latest.get(task, {}).get('state') == 'validated':
                continue
            record(task, 'running')
            try:
                evidence = build_slice(repository, workspace, year, job_type, index)
                record(task, 'validated', **evidence)
            except (ValueError, KeyError, RuntimeError, OSError, subprocess.SubprocessError, AssertionError) as exc:
                record(task, 'failed', message=str(exc) or type(exc).__name__)
            good = [r for r in latest.values() if r['state'] == 'validated']
            issues = [dict(task_id=r['task_id'], message=r['message'], disposition='repair_pending')
                      for r in latest.values() if r['state'] == 'failed']
            def proc_kb(file, key):
                return next(int(line.split()[1]) * 1024 for line in open(file) if line.startswith(key))
            _write_json(workspace / 'progress.json', dict(stage=3, activity='Adopt frozen LEHD county-flow Parquet',
                counts=dict(reused_parquet_tables=len(good), records_written=sum(r['rows'] for r in good)),
                workers=[], resources=dict(available_bytes=proc_kb('/proc/meminfo', 'MemAvailable:'),
                process_tree_rss_bytes=proc_kb('/proc/self/status', 'VmRSS:'),
                disk_free_bytes=shutil.disk_usage(workspace).free,
                cgroup_cpu_max=(Path('/sys/fs/cgroup/cpu.max').read_text().strip() if Path('/sys/fs/cgroup/cpu.max').is_file() else None), cpu_affinity_count=len(os.sched_getaffinity(0))),
                issues=issues, publication_preparation='Not assembled'))
    print(json.dumps(dict(validated=sum(r['state']=='validated' for r in latest.values()),
                          failed=sum(r['state']=='failed' for r in latest.values()))))


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    args = parser.parse_args()
    run(args.repo, args.workspace)
