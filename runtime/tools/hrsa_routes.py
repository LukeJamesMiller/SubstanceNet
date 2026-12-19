"""Add the three HRSA routing branches and preserve all other installed bytes."""
import ast

BATCH = 'substancenet_master_batch.py'
DISPATCH = 'substancenet_master_dispatch.py'
READER = 'substancenet_master_hrsa.py'

EDITS = {
    BATCH: [
        ('descriptor', "        if route in ('fcc_pages', 'fcc_identity'):\n",
"""        if self.configuration.get('family') == 'row-27-hrsa-headers':
            from substancenet_master_hrsa import describe
            if not selected_table(table, self.configuration):
                raise HeldTable('HRSA capture selector changed during planning')
            descriptor = describe(table, asset, schema, store)
            emit_worker_event('input_ready', input_identity=descriptor['artifact']['sha256'],
                              asset_id=asset['asset_id'])
            return descriptor
"""),
        ('selected_table', "    route = configuration.get('extra_reader')\n",
"""    if configuration.get('family') == 'row-27-hrsa-headers':
        from substancenet_master_hrsa import selects
        return source_row == 27 and selects(table)
""")],
    DISPATCH: [
        ('discover_configurations', '    if not source_rows or 50 in source_rows:\n',
"""    if not source_rows or 27 in source_rows:
        import substancenet_master_hrsa as hrsa
        candidates = sorted(set(hrsa.BINDINGS).intersection(table_ids) if table_ids else hrsa.BINDINGS)
        if candidates:
            slots = ','.join('?' for _ in candidates)
            bound = tuple(sorted(identity for identity, raw in catalog.execute(
                f"SELECT identity,payload FROM records WHERE catalog='tables' AND source_row=27 AND identity IN ({slots})",
                candidates) if hrsa.selects(json.loads(raw))))
            if bound:
                configurations[hrsa.FAMILY] = dict(repo=str(repo), work=str(work),
                    output=str(work / (hrsa.FAMILY + '-batch')), family=hrsa.FAMILY, source_row=27,
                    crosswalk_only=False, workbook_only=False, json_only=False, gzip_only=False,
                    zip_csv_only=False, census_dispatch=True, native_formats=['pdf'], table_ids=bound)
""")]
}


def extend(name, data):
    source = data.decode('utf-8')
    for method, anchor, insert in EDITS[name]:
        functions = [fn for fn in ast.walk(ast.parse(source)) if isinstance(fn,ast.FunctionDef) and fn.name==method]
        if len(functions)!=1:
            raise ValueError('Ambiguous installed method '+method)
        fn = functions[0]
        lines = source.splitlines(keepends=True)
        block = ''.join(lines[fn.lineno-1:fn.end_lineno])
        if block.count(anchor)!=1:
            raise ValueError('Unknown installed route in '+method)
        if insert+anchor in block:
            continue
        if 'substancenet_master_hrsa' in block or 'row-27-hrsa-headers' in block:
            raise ValueError('Different HRSA implementation in '+method)
        offset = sum(map(len,lines[:fn.lineno-1]))+block.index(anchor)
        source = source[:offset]+insert+source[offset:]
    compile(source,name,'exec')
    return source.encode('utf-8')
