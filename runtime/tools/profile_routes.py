"""Install exact metadata routes without replacing unrelated droplet edits."""
import ast

BATCH = 'substancenet_master_batch.py'
DISPATCH = 'substancenet_master_dispatch.py'
RECONCILE = 'substancenet_master_reconcile.py'
READER = 'substancenet_master_profiles.py'

EDITS = {
    BATCH: [
        ('descriptor', "        if self.configuration.get('family') == 'row-27-hrsa-headers':\n",
"""        if self.configuration.get('retained_profile'):
            from substancenet_master_profiles import describe
            if not selected_table(table, self.configuration):
                raise HeldTable('Profile selector changed during planning')
            descriptor = describe(table, asset, schema, store, index)
            emit_worker_event('input_ready', input_identity=descriptor['artifact']['sha256'],
                              asset_id=asset['asset_id'])
            return descriptor
"""),
        ('selected_table', "    if configuration.get('family') == 'row-27-hrsa-headers':\n",
"""    if configuration.get('retained_profile'):
        import substancenet_master_profiles as profiles
        return (source_row == table.get('row') and configuration['family'] == profiles.family(source_row)
                and profiles.selects(table))
""")],
    DISPATCH: [
        ('discover_configurations', '    if not source_rows or 27 in source_rows:\n',
"""    if not source_rows or set(source_rows).intersection((5, 11, 36, 49, 61)):
        import substancenet_master_profiles as profiles
        candidates = [key for key, binding in profiles.BINDINGS.items()
                      if (not source_rows or binding.row in source_rows) and (not table_ids or key in table_ids)]
        if candidates:
            slots = ','.join('?' for _ in candidates)
            selected = defaultdict(list)
            for row, key, raw in catalog.execute(
                    f"SELECT source_row,identity,payload FROM records WHERE catalog='tables' AND identity IN ({slots})",
                    candidates):
                table = json.loads(raw)
                if row == table.get('row') and key == table.get('table_id') and profiles.selects(table):
                    selected[row].append(key)
            for row, identities in selected.items():
                if len(identities) != len(set(identities)):
                    raise ValueError('Ambiguous frozen profile identity')
                family = profiles.family(row)
                configurations[family] = dict(repo=str(repo), work=str(work),
                    output=str(work / (family + '-batch')), family=family, source_row=row,
                    crosswalk_only=False, workbook_only=False, json_only=False, gzip_only=False,
                    zip_csv_only=False, census_dispatch=True, retained_profile=True,
                    native_formats=['json'], table_ids=tuple(sorted(identities)))
""")],
    RECONCILE: [
        ('matches_schema', "    if desc['schema_id'] == schema:\n",
"""    if source in (5, 11, 36) and desc['schema_id'] == table + '-profile-v1':
        from substancenet_master_profiles import BINDINGS, selects
        original = desc.get('metadata', {}).get('census_table', {})
        binding = BINDINGS.get(table)
        return (binding is not None and binding.row == source and binding.schema_id == schema
                and original.get('table_id') == table and selects(original)
                and desc.get('source_occurrence_id') == binding.asset_id
                and desc.get('artifact', {}).get('sha256') == binding.sha256)
""")],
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
        if 'substancenet_master_profiles' in block or 'retained_profile' in block:
            raise ValueError('Different profile implementation in '+method)
        offset = sum(map(len,lines[:fn.lineno-1]))+block.index(anchor)
        source = source[:offset]+insert+source[offset:]
    compile(source,name,'exec')
    return source.encode('utf-8')


def before_profiles(name, updated):
    """Reproduce the source used to build the preceding HRSA ZIP."""
    prior = updated
    for _,anchor,insert in EDITS.get(name,()):
        block = (insert+anchor).encode()
        if prior.count(block)!=1:
            raise ValueError('Missing exact profile route in '+name)
        prior = prior.replace(block,anchor.encode())
    if name in EDITS and extend(name,prior)!=updated:
        raise ValueError('Cannot reconstruct the original module')
    return prior
