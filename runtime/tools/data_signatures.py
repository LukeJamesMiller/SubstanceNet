"""Pin the reader fingerprints for a reviewed, digest-checked converter patch.

The installer must verify the installed source and apply only its exact approved
edits before calling pin_reader_transition. Parse both files as data. No imports
of the installed converter or writes to the repository are needed.
"""
import ast
import hashlib
import json
import pprint


def _normalize_ast(node):
    # Match substancenet_master_data._normalize_ast, including Python 3.12.
    if isinstance(node, ast.AST):
        return {"node": type(node).__name__, "fields": {
            key: _normalize_ast(value) for key, value in ast.iter_fields(node)
            if not (key == "type_params" and not value)}}
    if isinstance(node, list):
        return [_normalize_ast(value) for value in node]
    if isinstance(node, bytes):
        return {"literal_bytes_hex": node.hex()}
    if node is Ellipsis:
        return {"literal": "Ellipsis"}
    return node


def _reader_parts(source):
    module = ast.parse(source)
    constants = {n.targets[0].id: n.value for n in module.body
                 if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    functions = {n.name: n for n in module.body
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    common = ast.literal_eval(constants['_COMMON_READER_DEFINITIONS'])
    formats = ast.literal_eval(constants['_FORMAT_READER_DEFINITIONS'])
    schema = ast.literal_eval(constants['READER_FINGERPRINT_SCHEMA'])
    if schema != 'substancenet-reader-ast-v1':
        raise ValueError('Unknown reader fingerprint schema')
    values = {key: ast.literal_eval(constants[key]) for key in
              ('CORE_VERSION', 'SCHEMA_VERSION', 'RECORD_ID_COLUMN', 'RECORD_ORDINAL_COLUMN')}
    values['_SHA256_PATTERN'] = ast.literal_eval(constants['_SHA256_PATTERN'].args[0])
    values['_RESERVED_COLUMNS'] = sorted(values[v.id] for v in constants['_RESERVED_COLUMNS'].elts)
    definitions = {name: _normalize_ast(functions[name]) for names in formats.values()
                   for name in names}
    definitions.update({name: _normalize_ast(functions[name]) for name in common})
    return schema, values, common, formats, definitions


def _signature(parts, reader):
    schema, constants, common, formats, definitions = parts
    selected = {name: definitions[name] for name in common + formats[reader]}
    raw = json.dumps(dict(schema=schema, constants=constants, definitions=selected),
                     ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def pin_reader_transition(before: bytes, after: bytes) -> bytes:
    """Record exact old and new AST signatures for each previously installed format."""
    marker = b'_FORMAT_SIGNATURE_PAIRS = {}'
    if after.count(marker) != 1 or marker in before:
        raise ValueError('Expected a single new reader signature table')
    old, new = _reader_parts(before), _reader_parts(after)
    if old[:3] != new[:3] or 'native_extra' in old[3] or set(new[3]) != set(old[3]) | {'native_extra'}:
        raise ValueError('Unexpected change to the reader registry')
    if any(new[3][name] != plan for name, plan in old[3].items()):
        raise ValueError('Existing reader definition list changed')
    changes = {name for name, node in old[4].items() if new[4][name] != node}
    if changes != {'_normalize_descriptor', '_record_identity', '_record_locator_convention'}:
        raise ValueError('Unexpected edit to an existing reader implementation')
    pairs = {key: (_signature(new, key), _signature(old, key)) for key in old[3]}
    return after.replace(marker, b'_FORMAT_SIGNATURE_PAIRS = ' +
                         pprint.pformat(pairs, width=120, sort_dicts=True).encode('ascii'))
