"""Add the FBI part associations to the current source map without replacing local edits."""
import ast

HELPERS = b'''def _check_fbi_locator(locator, link):
    if (locator["source_row"] != 46 or locator["reader"]["format"] != "parquet"
            or locator["first_native_ordinal"] != 1 or locator.get("ordinal_runs")
            or locator["table_id"] != link["table_id"]
            or locator["record_namespace"] != link["record_namespace"]
            or locator["build_fingerprint"] != link["build_fingerprint"]
            or locator["row_count"] != link["rows"]):
        raise MasterDataError("FBI archive link does not match the retained part")


def _fbi_archives(work, index, *, attach=False):
    """Bind the already selected parts. Never add another scan or namespace."""
    from substancenet_master_fbi_bindings import BINDINGS
    from substancenet_master_fbi_links import source_links
    archives = {}
    for task, link in source_links(work).items():
        row = index.execute("SELECT payload FROM tables WHERE table_id=?", (task,)).fetchone()
        if row is None or task != link["table_id"]:
            raise MasterDataError("Missing accepted FBI part in the companion index")
        locator = json.loads(row[0])
        _check_fbi_locator(locator, link)
        if attach:
            locator["fbi_source"] = link
            index.execute("UPDATE tables SET payload=? WHERE table_id=?", (_json(locator), task))
        elif locator.get("fbi_source") != link:
            raise MasterDataError("The mapped FBI archive association changed")
        key = link["archive_table_id"]
        archives.setdefault(key, []).append((link["first"], link["rows"], task))
    bindings = {b.table_id: b for b in BINDINGS.values()}
    for key, members in archives.items():
        members.sort()
        binding = bindings.get(key)
        if (binding is None or [(first, count) for first, count, task in members] !=
                [(p.first, p.rows) for p in binding.parts]
                or index.execute("SELECT 1 FROM tables WHERE table_id=?", (key,)).fetchone()):
            raise MasterDataError("Incomplete or duplicate FBI archive association")
    return {key: [task for first, count, task in members] for key, members in archives.items()}


'''

SIGNATURE = b'''        if _input_revision(work) == EVIDENCE_REVISION:
            from substancenet_master_fbi_links import signature as fbi_signature
            signatures["fbi_archive_links"] = fbi_signature(work, _signature)
'''
ATTACH = b'''                fbi_archives = {}
                if input_revision == EVIDENCE_REVISION:
                    fbi_archives = _fbi_archives(work, index, attach=True)
                    if signatures["fbi_archive_links"] != fbi_signature(work, _signature):
                        raise MasterDataError("FBI associations changed during assembly")
                    index.execute("INSERT INTO metadata VALUES ('fbi_archive_links',?)", (_json(fbi_archives),))
'''
COUNTS = b'''        if fbi_archives:
            result["counts"]["fbi_archive_associations"] = len(fbi_archives)
'''
TRACE = b'''        if (self.manifest.get("input_revision") == EVIDENCE_REVISION
                and locator["source_row"] == 46 and locator["reader"]["format"] == "parquet"):
            from substancenet_master_fbi_links import locate, source_links
            link = locator.get("fbi_source")
            if link is None and "fbi_archive_links" not in self.manifest.get("source_signatures", {}):
                # Earlier companion generations remain immutable. Match their exact build.
                if not hasattr(self, "_fbi_retained_parts"):
                    self._fbi_retained_parts = source_links(self.work)
                link = self._fbi_retained_parts.get(locator["table_id"])
            if link is not None:
                _check_fbi_locator(locator, link)
                result["fbi_source"] = locate(link, int(ordinal))
'''
VERIFY = b'''        if result["input_revision"] == EVIDENCE_REVISION:
            mapped.update(_fbi_archives(work, index))
'''


def update(installed: bytes) -> bytes:
    """Require each insertion point in its original function and reject partial edits."""
    blocks = (HELPERS, SIGNATURE, ATTACH, COUNTS, TRACE, VERIFY)
    if b'_fbi_archives(' in installed or b'fbi_archive_links' in installed:
        if any(installed.count(block) != 1 for block in blocks):
            raise ValueError('FBI source map changes are partial or locally edited. Kept the current module.')
        original = installed
        for block in blocks:
            original = original.replace(block, b'', 1)
        if update(original) != installed:
            raise ValueError('Unexpected placement of FBI source map changes')
        return installed
    tree = ast.parse(installed)
    lines = installed.splitlines(keepends=True)
    edits = {}
    def one(items):
        values = list(items)
        if len(values) != 1:
            raise ValueError('Cannot isolate the installed source map implementation. Kept the current module.')
        return values[0]
    def function(name, nodes=tree.body):
        return one(n for n in nodes if isinstance(n, ast.FunctionDef) and n.name == name)
    def line(scope, start):
        return one(i for i in range(scope.lineno-1, scope.end_lineno) if lines[i].startswith(start))
    build = function('build_source_document_map')
    interface = one(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'MasterSourceInterface')
    trace = function('trace', interface.body)
    verify = function('verify_master_product')
    edits[function('_input_revision').lineno-1] = HELPERS
    at = line(build, b'        signatures = _source_signatures(work')
    if not lines[at].rstrip().endswith(b')'):
        raise ValueError('Unrecognized source signature construction')
    edits[at+1] = SIGNATURE
    edits[line(build, b'                index.execute("INSERT INTO metadata VALUES (\'input_revision\',')] = ATTACH
    edits[line(build, b'        manifest = {"version": VERSION, "kind": "private_master_source_documents"')] = COUNTS
    edits[line(trace, b'        result["source_document"] = document')+1] = TRACE
    edits[line(verify, b'        mapped = {row[0] for row in index.execute("SELECT table_id FROM tables")}')+1] = VERIFY
    if len(edits) != len(blocks):
        raise ValueError('Overlapping source map insertion points')
    for position, block in sorted(edits.items(), reverse=True):
        lines.insert(position, block)
    result = b''.join(lines)
    compile(result, 'substancenet_master_sources.py', 'exec')
    return result
