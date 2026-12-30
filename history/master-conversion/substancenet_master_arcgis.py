"""Lossless selectors for recorded ArcGIS feature pages; never reprojects geometry."""
import hashlib
import json
import zipfile


class Number(str):
    """JSON number token, distinct from JSON text."""


class Object(list):
    """Ordered JSON object pairs, including duplicate keys."""


def lexical_json(value):
    if isinstance(value, Number):
        return str(value)
    if isinstance(value, Object):
        return '{' + ','.join(json.dumps(k) + ':' + lexical_json(v) for k, v in value) + '}'
    if isinstance(value, list):
        return '[' + ','.join(map(lexical_json, value)) + ']'
    return json.dumps(value, ensure_ascii=True, allow_nan=False)


def unique(obj):
    if not isinstance(obj, Object):
        raise ValueError('Expected JSON object')
    result = dict(obj)
    if len(result) != len(obj):
        raise ValueError('Ambiguous duplicate JSON object keys')
    return result


def _invalid_constant(token):
    raise ValueError(f'Non-JSON constant: {token}')


def read_page(path, receipt, expected_rows, fields, *, max_bytes=32 << 20):
    """Return page metadata and native ordinal / lexical attribute / geometry rows.

    Attribute strings are JSON-encoded (distinguishing strings from numbers),
    and None denotes a missing property, not an explicit JSON null.
    """
    member = receipt['member']
    with zipfile.ZipFile(path) as archive:
        matches = [e for e in archive.infolist() if e.filename == member]
        if len(matches) != 1 or matches[0].is_dir():
            raise ValueError('Missing or ambiguous original response member')
        entry = matches[0]
        if entry.file_size != receipt['bytes'] or entry.file_size > max_bytes:
            raise ValueError('Response size disagrees with receipt or admission bound')
        data = archive.read(entry)
    if hashlib.sha256(data).hexdigest() != receipt['sha256']:
        raise ValueError('Response digest disagrees with receipt')
    doc = unique(json.loads(data, parse_int=Number, parse_float=Number,
                            parse_constant=_invalid_constant, object_pairs_hook=Object))
    features = doc.pop('features')
    if type(features) is not list or len(features) != expected_rows or 'error' in doc:
        raise ValueError('Not an expected feature page')
    allowed = set(fields)
    if len(allowed) != len(fields):
        raise ValueError('Duplicate dictionary fields')

    def rows():
        for ordinal, feature in enumerate(features, 1):
            keys = unique(feature)
            if keys.keys() - {'attributes', 'geometry'}:
                raise ValueError('Unmapped native feature properties')
            attrs = unique(keys['attributes'])
            if attrs.keys() - allowed:
                raise ValueError('Unmapped native attributes')
            yield (ordinal, tuple(lexical_json(attrs[f]) if f in attrs else None for f in fields),
                   lexical_json(keys['geometry']) if 'geometry' in keys else None)

    return {key: lexical_json(value) for key, value in doc.items()}, rows()
