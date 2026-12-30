import gzip
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock
from substancenet_master_batch import BatchWorkerContext, HeldTable, selected_table

with TemporaryDirectory(dir='.') as directory:
    root = Path(directory).resolve()
    path = root / 'fixture.csv.gz'
    path.write_bytes(gzip.compress(b'code,text\n001,"a,b"\n'))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    source = 'snapshots/first-2025-12/row_38/' + path.name
    task = 'row-38-table-123'
    asset = dict(asset_id='fixture', evidence_reference=source, path=path.name,
                 sha256=digest, size_bytes=path.stat().st_size, acquired=True,
                 registered=True, logical_original=False, role='unclassified', format='csv.gz')
    table = dict(table_id=task, format='csv.gz', asset_id='fixture', schema_id='schema',
                 name=path.name, schema_complete=True)
    schema = dict(fields=[dict(name=name, position=i, field_id=name) for i, name in enumerate(('code', 'text'))])
    config = dict(source_row=38, gzip_only=True, zip_csv_only=False, json_only=False,
                  workbook_only=False, crosswalk_only=False)
    resolver = Mock()
    resolver.resolve.return_value = path
    context = SimpleNamespace(configuration=config, source_row=38, lookup=lambda kind, _: asset if kind == 'assets' else schema,
                              catalog=None, cache=SimpleNamespace(verification=lambda _: None),
                              index=None, store=SimpleNamespace(json=lambda _: {"files": {path.name: digest}}), resolver=resolver, layouts={})
    try:
        BatchWorkerContext.descriptor(context, table, {})
    except HeldTable:
        resolver.resolve.assert_not_called()
    else:
        raise AssertionError('default provenance gate bypassed')
    config['private_unresolved_table'] = task
    assert selected_table(table, config) and not selected_table(dict(table, table_id='row-38-table-456'), config)
    descriptor = BatchWorkerContext.descriptor(context, table, {})
    resolver.resolve.assert_called_once_with(path=source, sha256=digest, size_bytes=path.stat().st_size)
    assert descriptor['metadata']['upstream_lineage_status'] == 'unresolved'
    assert descriptor['metadata']['release_eligible'] is False
    assert descriptor['artifact']['source_path'] == source
    context.store = SimpleNamespace(json=lambda _: {"files": {path.name: "0" * 64}})
    resolver.reset_mock()
    try:
        BatchWorkerContext.descriptor(context, table, {})
    except HeldTable as exc:
        assert 'frozen manifest' in str(exc)
        resolver.resolve.assert_not_called()
    else:
        raise AssertionError('wrong manifest digest accepted')
