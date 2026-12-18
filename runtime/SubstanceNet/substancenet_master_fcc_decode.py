"""Read a bounded FCC response page and retain each scalar's exact JSON token."""
from functools import lru_cache
import json
from operator import itemgetter
import re

from substancenet_master_data import MasterDataError

MAX_PAGE_BYTES = 64 * 1024**2
MAX_ROWS = 50000

_WS = rb'[ \t\r\n]*'
_STRING = rb'"[^"\\\x00-\x1f]*(?:\\(?:["\\/bfnrt]|u[0-9A-Fa-f]{4})[^"\\\x00-\x1f]*)*"'
_NUMBER = rb'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?'
_SCALAR = rb'(?:' + _STRING + b'|' + _NUMBER + rb'|false|true|null)'
_OPEN = re.compile(_WS + rb'\[')
_CLOSE = re.compile(rb'\]' + _WS + rb'\Z')
_OBJECT = re.compile(_WS + rb'\{')
_PROPERTY = re.compile(_WS + b'(' + _STRING + b')' + _WS + b':' + _WS + b'(' +
                       _SCALAR + b')' + _WS + b'([,}])' + _WS)


@lru_cache(maxsize=16)
def _ordered(keys, compact=False):
    # Capture one whole record in a single anchored match. The compact
    # path requires every property. The general path also accepts omissions.
    space = b'' if compact else _WS
    parts = [_WS, rb'\{', space]
    for index, key in enumerate(keys):
        value = _STRING if key == ':id' else _SCALAR
        entry = re.escape(json.dumps(key).encode('ascii')) + space + b':' + space + b'(' + value + b')' + space
        if index:
            entry = b',' + space + entry
            if not compact and key != ':id':
                entry = b'(?:' + entry + b')?'
        parts.append(entry)
    return re.compile(b''.join(parts) + rb'\}' + _WS).match


def _unordered(payload, pos, names):
    """Handle arbitrary permutations and escaped keys, rejecting key collisions."""
    start = _OBJECT.match(payload, pos)
    if not start:
        raise MasterDataError('Expected an FCC JSON object')
    pos = start.end()
    values = {}
    while True:
        item = _PROPERTY.match(payload, pos)
        if not item:
            raise MasterDataError('Malformed FCC property or non-scalar value')
        key = json.loads(item[1].decode('utf-8'))
        if key not in names or key in values:
            raise MasterDataError('Unknown or duplicate FCC JSON property')
        values[key] = item[2]
        pos = item.end()
        if item[3] == b'}':
            break
    if not values.get(':id', b'').startswith(b'"'):
        raise MasterDataError('Missing or invalid FCC row cursor')
    return pos, values


def decode(payload, names, page):
    """Produce Arrow large strings in field order. JSON null stays the text null."""
    import pyarrow as pa
    expected = page['rows']
    names = tuple(names)
    if (not isinstance(payload, bytes) or len(payload) > MAX_PAGE_BYTES
            or type(expected) is not int or not 1 <= expected <= MAX_ROWS
            or not 2 <= len(names) <= 18 or names[0] != ':id'
            or not all(isinstance(k, str) and k for k in names) or len(set(names)) != len(names)):
        raise MasterDataError('Invalid FCC page size, row count or field list')
    begin = _OPEN.match(payload)
    if not begin:
        raise MasterDataError('Expected an FCC response array')
    pos = begin.end()
    match, compact = _ordered(names), _ordered(names, True)
    misses = 0
    reorder = None
    rows = []
    try:
        for number in range(expected):
            if number:
                if payload[pos:pos+1] != b',':
                    raise MasterDataError('FCC page has too few records or a missing separator')
                pos += 1
            record = compact(payload, pos) if compact else None
            if not record:
                if compact:
                    misses += 1
                    if misses >= 8 and misses * 4 > number:
                        compact = None
                record = match(payload, pos)
            if record:
                row = record.groups()
                if reorder:
                    row = reorder(row)
                pos = record.end()
            else:
                pos, values = _unordered(payload, pos, names)
                row = tuple(values.get(k) for k in names)
                # Some API views emit a stable order different from $select.
                if not number:
                    order = tuple(values) + tuple(k for k in names if k not in values)
                    match, compact = _ordered(order), _ordered(order, True)
                    reorder = itemgetter(*(order.index(k) for k in names)) if order != names else None
            if row[0] == b'""':
                raise MasterDataError('Empty FCC row cursor')
            rows.append(row)
        if not _CLOSE.match(payload, pos):
            raise MasterDataError('FCC page count or end of response disagrees with the receipt')
        if (json.loads(rows[0][0]) != page['first_cursor'] or
                json.loads(rows[-1][0]) != page['end_cursor']):
            raise MasterDataError('FCC cursor boundaries disagree with the page receipt')
        return [pa.array(column, type=pa.large_string()) for column in zip(*rows)]
    except (UnicodeError, json.JSONDecodeError, pa.ArrowInvalid) as error:
        raise MasterDataError('Invalid FCC JSON encoding') from error
