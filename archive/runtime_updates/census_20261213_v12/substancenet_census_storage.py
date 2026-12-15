"""Disk-backed census objects and streaming, backwards-compatible receipts.

Small JSON subtrees occupy one SQLite cell. Large containers remain lazy;
neither source receipts nor catalog serialization require a whole-source string.
"""
from __future__ import annotations

from collections.abc import Mapping, MutableMapping, MutableSequence, MutableSet, Sequence
from contextlib import contextmanager
from functools import lru_cache
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import sqlite3
import re
import tempfile
import threading
import uuid

STORAGE_VERSION = 1
CATALOG_VERSIONS = {1, 2}
INLINE_BYTES = 4096
_SEQUENCE = (list, tuple, Sequence)
_DEPENDENCY_NAME = "__census_immutable_catalog_dependencies__"


@lru_cache(maxsize=256)
def _decoded_small_json(payload):
    # Packed cells are bounded by INLINE_BYTES. Views never expose these
    # containers for mutation; writes unpack from a fresh JSON decode.
    return json.loads(payload)


def _decoded_packed(payload):
    return _decoded_small_json(payload) if len(payload) <= INLINE_BYTES else json.loads(payload)


class _RetainedCatalogReference(Exception):
    pass


def is_sequence(value):
    return isinstance(value, _SEQUENCE) and not isinstance(value, (str, bytes, bytearray))


def _redactor():
    secrets = sorted({value for name, value in os.environ.items() if len(value) >= 8 and any(part in name.upper() for part in ("TOKEN", "PASSWORD", "SECRET", "API_KEY"))}, key=len, reverse=True)
    def redact_text(value):
        for secret in secrets:
            value = value.replace(secret, "[REDACTED]")
        return re.sub(r"(?i)(https?://)[^/\s:@]+:[^/\s@]+@", r"\1[REDACTED]@", value)
    return redact_text


def iter_json_chunks(value, sort_keys=False, redact=False, _reference_guard=None):
    """Yield JSON without materializing disk collections or complete output."""
    if _reference_guard is not None and _reference_guard(value):
        raise _RetainedCatalogReference
    redactor = _redactor() if redact is True else redact if callable(redact) else None
    if isinstance(value, Mapping):
        yield "{"
        items = ((key, value[key]) for key in sorted(value, key=str)) if sort_keys else value.items()
        first = True
        for key, item in items:
            if not first:
                yield ","
            yield json.dumps(redactor(str(key)) if redactor else str(key), ensure_ascii=False)
            yield ":"
            yield from iter_json_chunks(item, sort_keys=sort_keys, redact=redactor, _reference_guard=_reference_guard)
            first = False
        yield "}"
    elif is_sequence(value):
        yield "["
        first = True
        for item in value:
            if not first:
                yield ","
            yield from iter_json_chunks(item, sort_keys=sort_keys, redact=redactor, _reference_guard=_reference_guard)
            first = False
        yield "]"
    else:
        yield json.dumps(redactor(value) if redactor and isinstance(value, str) else value, ensure_ascii=False, default=str, separators=(",", ":"))


def stream_json(path_or_file, value, sort_keys=False, redact=False):
    """Write a JSON value incrementally; paths are replaced atomically."""
    own = not hasattr(path_or_file, "write")
    if own:
        path = Path(path_or_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
        stream = temporary.open("w", encoding="utf-8")
        os.chmod(temporary, 0o600)
    else:
        stream = path_or_file
    try:
        buffer, size = [], 0
        for chunk in iter_json_chunks(value, sort_keys=sort_keys, redact=redact):
            buffer.append(chunk)
            size += len(chunk)
            if size >= 65536:
                stream.write("".join(buffer))
                buffer, size = [], 0
        if buffer:
            stream.write("".join(buffer))
        stream.write("\n")
        if own:
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        if own:
            stream.close()
    if own:
        temporary.replace(path)


def json_digest(value):
    digest = hashlib.sha256()
    for chunk in iter_json_chunks(value, sort_keys=True):
        digest.update(chunk.encode("utf-8"))
    return digest.hexdigest()


def materialize(value):
    """Explicit conversion for bounded configuration, never whole catalogs."""
    if isinstance(value, Mapping):
        return {key: materialize(item) for key, item in value.items()}
    if is_sequence(value):
        return [materialize(item) for item in value]
    return value


def raise_memory_error(error):
    """Keep allocation failures out of ordinary artifact failure catalogs."""
    if isinstance(error, MemoryError):
        raise error
    if isinstance(error, sqlite3.Error) and (
        getattr(error, "sqlite_errorcode", None) == sqlite3.SQLITE_NOMEM
        or str(error).strip().lower() in {"out of memory", "not enough memory"}
    ):
        raise MemoryError("SQLite could not allocate memory") from error


def _key(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _unkey(value):
    decoded = json.loads(value)
    def hashable(item):
        return tuple(hashable(child) for child in item) if isinstance(item, list) else item
    return hashable(decoded)


def _key_order(left, right):
    left, right = str(_unkey(left)), str(_unkey(right))
    return (left > right) - (left < right)


def _inline(value, reference_guard=None):
    pieces, size = [], 0
    try:
        for chunk in iter_json_chunks(value, _reference_guard=reference_guard):
            size += len(chunk.encode("utf-8"))
            if size > INLINE_BYTES:
                return None
            pieces.append(chunk)
    except _RetainedCatalogReference:
        return None
    return "".join(pieces)


class SQLiteStore:
    """One persistent catalog; object views reopen its connection after close."""
    def __init__(self, path, readonly=False):
        self.path = Path(path).resolve()
        self.readonly = bool(readonly)
        self._connection = None
        self._lock = threading.RLock()
        self._changes = 0
        self._reference_directory = None
        self._reference_nodes = {}
        self._referenced_stores = {}
        self._dependency_paths = None
        if not readonly:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = self.connection
        if not readonly:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS nodes(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload TEXT, length INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS children(parent INTEGER NOT NULL, ordinal INTEGER NOT NULL, mapkey TEXT NOT NULL, child INTEGER NOT NULL, PRIMARY KEY(parent,mapkey), UNIQUE(parent,ordinal));
                CREATE TABLE IF NOT EXISTS names(name TEXT PRIMARY KEY, node INTEGER NOT NULL);
            """)
            if connection.execute("PRAGMA user_version").fetchone()[0] == 0:
                connection.execute("PRAGMA user_version=1")
            connection.commit()
        if connection.execute("PRAGMA user_version").fetchone()[0] not in CATALOG_VERSIONS:
            raise ValueError("Unsupported census catalog storage version")

    @property
    def connection(self):
        if self._connection is None:
            self._connection = sqlite3.connect(self.path.as_uri() + ("?mode=ro" if self.readonly else ""), uri=True, timeout=60, check_same_thread=False)
            self._connection.create_collation("census_key_order", _key_order)
            self._connection.execute("PRAGMA cache_size=-4096")
            self._connection.execute("PRAGMA temp_store=FILE")
            if not self.readonly:
                self._connection.execute("PRAGMA journal_mode=WAL")
                self._connection.execute("PRAGMA synchronous=FULL")
        return self._connection

    def _changed(self):
        self._changes += 1
        if self._changes >= 4096:
            self.connection.commit()
            self._changes = 0

    def commit(self):
        if not self.readonly and self._connection is not None:
            self._connection.commit()
            self._changes = 0

    flush = commit

    def close(self):
        for store in self._referenced_stores.values():
            store.close()
        self._referenced_stores.clear()
        if self._connection is not None:
            if not self.readonly:
                self.commit()
                self._connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            self._connection.close()
            self._connection = None

    def _row(self, node):
        row = self.connection.execute("SELECT kind,payload,length FROM nodes WHERE id=?", (node,)).fetchone()
        if row is None:
            raise ValueError("Missing census catalog node: " + str(node))
        return row

    def dependencies(self):
        """Return the complete immutable dependency set, without scanning nodes."""
        if self._dependency_paths is None:
            row = self.connection.execute("SELECT node FROM names WHERE name=?", (_DEPENDENCY_NAME,)).fetchone()
            names = self.value(row[0]) if row else ()
            self._dependency_paths = set()
            for name in names:
                if not isinstance(name, str) or Path(name).name != name:
                    raise ValueError("Unsafe immutable census catalog dependency")
                self._dependency_paths.add(self.path.parent / name)
        return set(self._dependency_paths)

    def _can_reference(self, value):
        return (isinstance(value, _DiskView) and value.store.readonly
                and value.store.path != self.path and self._reference_directory is not None
                and value.store.path.parent == self._reference_directory)

    def _new_reference(self, value):
        reference = {"version": STORAGE_VERSION, "catalog_file": value.store.path.name,
                     "record_node": value.node_id, "record_path": list(value._path),
                     "kind": "mapping" if isinstance(value, Mapping) else "sequence", "length": len(value)}
        encoded = _key(reference)
        if encoded in self._reference_nodes:
            return self._reference_nodes[encoded]
        dependencies = self.dependencies()
        if value.store.path not in dependencies:
            required = {value.store.path} | value.store.dependencies()
            if any(item.parent != self.path.parent or item.is_symlink() or not item.is_file() for item in required):
                raise ValueError("Missing or unsafe immutable census catalog dependency")
            dependencies.update(required)
            dependency_node = self._new(sorted(item.name for item in dependencies), independent=True)
            self.connection.execute("INSERT OR REPLACE INTO names(name,node) VALUES (?,?)", (_DEPENDENCY_NAME, dependency_node))
            self._dependency_paths = dependencies
        self.connection.execute("PRAGMA user_version=2")
        node = self.connection.execute("INSERT INTO nodes(kind,payload,length) VALUES ('reference',?,?)", (encoded, reference["length"])).lastrowid
        self._reference_nodes[encoded] = node
        self._changed()
        return node

    def _reference_value(self, payload):
        reference = json.loads(payload)
        name = reference.get("catalog_file")
        if (reference.get("version") != STORAGE_VERSION or not isinstance(name, str)
                or Path(name).name != name or reference.get("kind") not in {"mapping", "sequence"}):
            raise ValueError("Unsupported immutable census catalog reference")
        path = self.path.parent / name
        if path not in self.dependencies() or path.is_symlink() or not path.is_file():
            raise ValueError("Missing or unsafe immutable census catalog dependency")
        if path not in self._referenced_stores:
            self._referenced_stores[path] = SQLiteStore(path, readonly=True)
        value = self._referenced_stores[path].value(int(reference["record_node"]))
        for key in reference.get("record_path", []):
            value = value[key]
        expected = DiskMapping if reference["kind"] == "mapping" else DiskSequence
        if not isinstance(value, expected) or len(value) != reference["length"]:
            raise ValueError("Immutable census catalog reference changed type or length")
        return value

    def _new(self, value, force_container=False, independent=False):
        if not independent and self._can_reference(value):
            return self._new_reference(value)
        if isinstance(value, _DiskView) and value.store.path == self.path and not independent:
            node, kind, payload, remaining = value._location()
            if not remaining:
                return node
            if not value.store.readonly:
                return value._unpacked()
            value = value._selected(payload, remaining)
        container = isinstance(value, Mapping) or is_sequence(value)
        if container and not force_container:
            packed = _inline(value, self._can_reference if not independent and self._reference_directory is not None else None)
            if packed is not None:
                node = self.connection.execute("INSERT INTO nodes(kind,payload,length) VALUES ('packed',?,?)", (packed, len(value))).lastrowid
                self._changed()
                return node
        if not container:
            node = self.connection.execute("INSERT INTO nodes(kind,payload) VALUES ('value',?)", (json.dumps(value, ensure_ascii=False, default=str),)).lastrowid
            self._changed()
            return node
        mapping = isinstance(value, Mapping)
        node = self.connection.execute("INSERT INTO nodes(kind) VALUES (?)", ("object" if mapping else "array",)).lastrowid
        iterator = value.items() if mapping else enumerate(value)
        count = 0
        for key, child in iterator:
            child_id = self._new(child, independent=independent)
            self.connection.execute("INSERT INTO children(parent,ordinal,mapkey,child) VALUES (?,?,?,?)", (node, count, _key(key) if mapping else uuid.uuid4().hex, child_id))
            count += 1
            self._changed()
        self.connection.execute("UPDATE nodes SET length=? WHERE id=?", (count, node))
        self._changed()
        return node

    def _replace(self, node, value, force_container=False):
        replacement = self._new(value, force_container=force_container)
        kind, payload, length = self._row(replacement)
        self.connection.execute("DELETE FROM children WHERE parent=?", (node,))
        self.connection.execute("UPDATE nodes SET kind=?,payload=?,length=? WHERE id=?", (kind, payload, length, node))
        self.connection.execute("UPDATE children SET parent=? WHERE parent=?", (node, replacement))
        self.connection.execute("DELETE FROM nodes WHERE id=?", (replacement,))
        self._changed()

    def value(self, node):
        kind, payload, _ = self._row(node)
        if kind == "reference":
            return self._reference_value(payload)
        if kind == "value":
            return json.loads(payload)
        if kind == "packed":
            parsed = _decoded_packed(payload)
            return DiskMapping(self, node) if isinstance(parsed, dict) else DiskSequence(self, node)
        return DiskMapping(self, node) if kind == "object" else DiskSequence(self, node)

    def clone(self, value):
        return self.value(self._new(value, independent=True))

    def _named(self, name, mapping):
        row = self.connection.execute("SELECT node FROM names WHERE name=?", (str(name),)).fetchone()
        if row is None:
            if self.readonly:
                raise KeyError(name)
            node = self._new({} if mapping else [], force_container=True)
            self.connection.execute("INSERT INTO names(name,node) VALUES (?,?)", (str(name), node))
            self._changed()
        else:
            node = row[0]
        result = self.value(node)
        if not isinstance(result, DiskMapping if mapping else DiskSequence):
            raise TypeError("Catalog namespace has another collection type: " + str(name))
        return result

    def mapping(self, name):
        return self._named(name, True)

    def sequence(self, name):
        return self._named(name, False)

    def set(self, name):
        return DiskSet(self.mapping(name))

    def load_json(self, path, name=None):
        return load_json_file(path, self, name)


class _DiskView:
    def __init__(self, store, node_id, path=()):
        self.store, self.node_id, self._path = store, int(node_id), tuple(path)

    def _location(self):
        node = self.node_id
        for position, key in enumerate(self._path):
            kind, payload, _ = self.store._row(node)
            if kind == "packed":
                return node, kind, payload, self._path[position:]
            if kind == "object":
                found = self.store.connection.execute("SELECT child FROM children WHERE parent=? AND mapkey=?", (node, _key(key))).fetchone()
            elif kind == "array":
                found = self.store.connection.execute("SELECT child FROM children WHERE parent=? AND ordinal=?", (node, key)).fetchone()
            else:
                raise TypeError("Catalog view path no longer names a container")
            if found is None:
                raise KeyError(key)
            node = found[0]
        kind, payload, _ = self.store._row(node)
        return node, kind, payload, ()

    @staticmethod
    def _selected(payload, remaining):
        value = _decoded_packed(payload)
        for key in remaining:
            value = value[key]
        return value

    def _unpacked(self):
        if self.store.readonly:
            raise TypeError("This census source catalog is read-only")
        while True:
            node, kind, payload, remaining = self._location()
            if kind != "packed":
                return node
            self.store._replace(node, json.loads(payload), force_container=True)

    def _packed_child(self, value, key):
        if isinstance(value, dict):
            return DiskMapping(self.store, self.node_id, self._path + (key,))
        if isinstance(value, list):
            return DiskSequence(self.store, self.node_id, self._path + (key,))
        return value

    def __len__(self):
        node, kind, payload, remaining = self._location()
        if remaining:
            return len(self._selected(payload, remaining))
        return self.store._row(node)[2]

    def flush(self):
        self.store.commit()

    def close(self):
        self.store.close()

    def __deepcopy__(self, memo):
        # A view is a durable handle. Call store.clone explicitly for a mutable
        # independent tree; never let status copying materialize a catalog.
        return type(self)(self.store, self.node_id, self._path)

    def __repr__(self):
        return f"{type(self).__name__}(path={str(self.store.path)!r}, node={self.node_id}, count={len(self)})"


class DiskMapping(_DiskView, MutableMapping):
    def __getitem__(self, key):
        node, kind, payload, remaining = self._location()
        if kind == "packed":
            return self._packed_child(self._selected(payload, remaining)[key], key)
        row = self.store.connection.execute("SELECT child FROM children WHERE parent=? AND mapkey=?", (node, _key(key))).fetchone()
        if row is None:
            raise KeyError(key)
        return self.store.value(row[0])

    def __iter__(self):
        node, kind, payload, remaining = self._location()
        if kind == "packed":
            yield from self._selected(payload, remaining)
            return
        cursor = self.store.connection.execute("SELECT mapkey FROM children WHERE parent=? ORDER BY ordinal", (node,))
        try:
            for row in cursor:
                yield _unkey(row[0])
        finally:
            cursor.close()

    def items(self):
        node, kind, payload, remaining = self._location()
        if kind == "packed":
            for key, value in self._selected(payload, remaining).items():
                yield key, self._packed_child(value, key)
            return
        cursor = self.store.connection.execute("SELECT mapkey,child FROM children WHERE parent=? ORDER BY ordinal", (node,))
        try:
            for key, child in cursor:
                yield _unkey(key), self.store.value(child)
        finally:
            cursor.close()

    def values(self):
        return (value for _, value in self.items())

    def __setitem__(self, key, value):
        node = self._unpacked()
        encoded = _key(key)
        existing = self.store.connection.execute("SELECT ordinal FROM children WHERE parent=? AND mapkey=?", (node, encoded)).fetchone()
        child = self.store._new(value)
        if existing is not None:
            self.store.connection.execute("UPDATE children SET child=? WHERE parent=? AND mapkey=?", (child, node, encoded))
        else:
            ordinal = self.store.connection.execute("SELECT COALESCE(MAX(ordinal),-1)+1 FROM children WHERE parent=?", (node,)).fetchone()[0]
            self.store.connection.execute("INSERT INTO children(parent,ordinal,mapkey,child) VALUES (?,?,?,?)", (node, ordinal, encoded, child))
            self.store.connection.execute("UPDATE nodes SET length=length+1 WHERE id=?", (node,))
        self.store._changed()

    def setdefault(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            self[key] = default
            return self[key]

    def __delitem__(self, key):
        node = self._unpacked()
        result = self.store.connection.execute("DELETE FROM children WHERE parent=? AND mapkey=?", (node, _key(key)))
        if result.rowcount != 1:
            raise KeyError(key)
        self.store.connection.execute("UPDATE nodes SET length=length-1 WHERE id=?", (node,))
        self.store._changed()

    def clear(self):
        node = self._unpacked()
        self.store.connection.execute("DELETE FROM children WHERE parent=?", (node,))
        self.store.connection.execute("UPDATE nodes SET length=0 WHERE id=?", (node,))
        self.store._changed()

    def ordered_values(self):
        node = self._unpacked() if not self.store.readonly else self._location()[0]
        cursor = self.store.connection.execute("SELECT child FROM children WHERE parent=? ORDER BY mapkey", (node,))
        try:
            for row in cursor:
                yield self.store.value(row[0])
        finally:
            cursor.close()

    def ordered_items(self):
        """Iterate decoded key order with SQLite's on-disk sort workspace."""
        node, kind, payload, remaining = self._location()
        if kind == "packed":
            selected = self._selected(payload, remaining)
            for key in sorted(selected, key=str):
                yield key, self._packed_child(selected[key], key)
            return
        cursor = self.store.connection.execute("SELECT mapkey,child FROM children WHERE parent=? ORDER BY mapkey COLLATE census_key_order", (node,))
        try:
            for key, child in cursor:
                yield _unkey(key), self.store.value(child)
        finally:
            cursor.close()


class DiskSequence(_DiskView, MutableSequence):
    def __add__(self, other):
        return CombinedSequence(self, other)

    def __radd__(self, other):
        return CombinedSequence(other, self)

    def __iter__(self):
        node, kind, payload, remaining = self._location()
        if kind == "packed":
            for index, value in enumerate(self._selected(payload, remaining)):
                yield self._packed_child(value, index)
            return
        cursor = self.store.connection.execute("SELECT child FROM children WHERE parent=? ORDER BY ordinal", (node,))
        try:
            for row in cursor:
                yield self.store.value(row[0])
        finally:
            cursor.close()

    def __getitem__(self, index):
        if isinstance(index, slice):
            start, stop, step = index.indices(len(self))
            if step < 0:
                return [self[item] for item in range(start, stop, step)]
            return list(itertools.islice(self, start, stop, step))
        index = int(index)
        if index < 0:
            index += len(self)
        if not 0 <= index < len(self):
            raise IndexError(index)
        node, kind, payload, remaining = self._location()
        if kind == "packed":
            return self._packed_child(self._selected(payload, remaining)[index], index)
        row = self.store.connection.execute("SELECT child FROM children WHERE parent=? AND ordinal=?", (node, index)).fetchone()
        if row is None:
            raise IndexError(index)
        return self.store.value(row[0])

    def __setitem__(self, index, value):
        if isinstance(index, slice):
            raise TypeError("Assign disk sequence items individually or clear/extend")
        index = int(index)
        if index < 0:
            index += len(self)
        if not 0 <= index < len(self):
            raise IndexError(index)
        node = self._unpacked()
        self.store.connection.execute("UPDATE children SET child=? WHERE parent=? AND ordinal=?", (self.store._new(value), node, index))
        self.store._changed()

    def __delitem__(self, index):
        if isinstance(index, slice):
            for position in reversed(range(*index.indices(len(self)))):
                del self[position]
            return
        index = int(index)
        if index < 0:
            index += len(self)
        if not 0 <= index < len(self):
            raise IndexError(index)
        node = self._unpacked()
        self.store.connection.execute("DELETE FROM children WHERE parent=? AND ordinal=?", (node, index))
        self.store.connection.execute("UPDATE children SET ordinal=-ordinal-1 WHERE parent=? AND ordinal>?", (node, index))
        self.store.connection.execute("UPDATE children SET ordinal=-ordinal-2 WHERE parent=? AND ordinal<0", (node,))
        self.store.connection.execute("UPDATE nodes SET length=length-1 WHERE id=?", (node,))
        self.store._changed()

    def insert(self, index, value):
        index = max(0, min(len(self), int(index)))
        node = self._unpacked()
        self.store.connection.execute("UPDATE children SET ordinal=-ordinal-1 WHERE parent=? AND ordinal>=?", (node, index))
        self.store.connection.execute("UPDATE children SET ordinal=-ordinal WHERE parent=? AND ordinal<0", (node,))
        self.store.connection.execute("INSERT INTO children(parent,ordinal,mapkey,child) VALUES (?,?,?,?)", (node, index, uuid.uuid4().hex, self.store._new(value)))
        self.store.connection.execute("UPDATE nodes SET length=length+1 WHERE id=?", (node,))
        self.store._changed()

    def append(self, value):
        node = self._unpacked()
        ordinal = self.store._row(node)[2]
        self.store.connection.execute("INSERT INTO children(parent,ordinal,mapkey,child) VALUES (?,?,?,?)", (node, ordinal, uuid.uuid4().hex, self.store._new(value)))
        self.store.connection.execute("UPDATE nodes SET length=length+1 WHERE id=?", (node,))
        self.store._changed()

    def extend(self, values):
        for value in values:
            self.append(value)

    def clear(self):
        node = self._unpacked()
        self.store.connection.execute("DELETE FROM children WHERE parent=?", (node,))
        self.store.connection.execute("UPDATE nodes SET length=0 WHERE id=?", (node,))
        self.store._changed()


class CombinedSequence(Sequence):
    def __init__(self, *parts):
        self.parts = parts
    def __len__(self):
        return sum(len(part) for part in self.parts)
    def __iter__(self):
        for part in self.parts:
            yield from part
    def __getitem__(self, index):
        if isinstance(index, slice):
            return [self[position] for position in range(*index.indices(len(self)))]
        if index < 0:
            index += len(self)
        for part in self.parts:
            if index < len(part):
                return part[index]
            index -= len(part)
        raise IndexError(index)
    def __add__(self, other):
        return CombinedSequence(*self.parts, other)
    def __radd__(self, other):
        return CombinedSequence(other, *self.parts)


class DiskSet(MutableSet):
    def __init__(self, mapping):
        self.mapping = mapping
    def __contains__(self, value):
        return value in self.mapping
    def __len__(self):
        return len(self.mapping)
    def __iter__(self):
        return iter(self.mapping)
    def add(self, value):
        self.mapping[value] = True
    def discard(self, value):
        self.mapping.pop(value, None)


class _JSONInput:
    def __init__(self, stream):
        self.stream, self.buffer, self.position, self.eof = stream, "", 0, False
        self.decoder = json.JSONDecoder()

    def fill(self):
        self.buffer = self.buffer[self.position:]
        self.position = 0
        block = self.stream.read(65536)
        self.buffer += block
        self.eof = not block

    def peek(self):
        while True:
            while self.position < len(self.buffer) and self.buffer[self.position].isspace():
                self.position += 1
            if self.position < len(self.buffer):
                return self.buffer[self.position]
            if self.eof:
                return ""
            self.fill()

    def consume(self, token):
        if self.peek() != token:
            raise ValueError("Malformed JSON: expected " + repr(token))
        self.position += 1

    def scalar(self):
        self.peek()
        while True:
            try:
                value, end = self.decoder.raw_decode(self.buffer, self.position)
            except json.JSONDecodeError:
                if self.eof:
                    raise
                self.fill()
                continue
            if end == len(self.buffer) and not self.eof:
                self.fill()
                continue
            self.position = end
            return value

    def value(self, store):
        character = self.peek()
        if character not in {"{", "["}:
            return self.scalar()
        mapping = character == "{"
        ending = "}" if mapping else "]"
        self.consume(character)
        result, size, first = ({} if mapping else []), 2, True
        while self.peek() != ending:
            if not first:
                self.consume(",")
            key = self.scalar() if mapping else None
            if mapping:
                if not isinstance(key, str):
                    raise ValueError("JSON object key is not text")
                self.consume(":")
            child = self.value(store)
            if not isinstance(result, _DiskView):
                if isinstance(child, _DiskView):
                    size = INLINE_BYTES + 1
                else:
                    size += len(json.dumps(child, ensure_ascii=False).encode("utf-8")) + (len(key.encode("utf-8")) if mapping else 0) + 4
                if size > INLINE_BYTES:
                    result = store.value(store._new(result, force_container=True))
            if mapping:
                result[key] = child
            else:
                result.append(child)
            first = False
        self.consume(ending)
        return result


def load_json_stream(stream, store, name=None):
    """Parse JSON into bounded packed subtrees and lazy larger containers."""
    parser = _JSONInput(stream)
    value = parser.value(store)
    if parser.peek():
        raise ValueError("Trailing non-whitespace in JSON")
    node = store._new(value)
    if name is not None:
        store.connection.execute("INSERT OR REPLACE INTO names(name,node) VALUES (?,?)", (str(name), node))
        store._changed()
    return store.value(node)


def load_json_file(path, store, name=None):
    with Path(path).open("r", encoding="utf-8-sig") as stream:
        return load_json_stream(stream, store, name)


def read_json(path, store=None, name=None):
    if store is None:
        descriptor, filename = tempfile.mkstemp(prefix="census-json-", suffix=".sqlite")
        os.close(descriptor)
        store = SQLiteStore(filename)
    return load_json_file(path, store, name)


def _catalog_reference(path, record):
    relative = os.path.relpath(record.store.path, Path(path).parent)
    counts = {key: len(value) for key, value in record.items() if is_sequence(value)}
    record.flush()
    record.store.close()
    return {"version": STORAGE_VERSION, "catalog_file": relative, "record_node": record.node_id,
            "record_path": list(record._path), "collection_counts": counts}


def _receipt_dependencies(path, store):
    dependencies = sorted(store.dependencies())
    if any(item.is_symlink() or not item.is_file() for item in dependencies):
        raise ValueError("Source receipt catalog dependency is missing or unsafe")
    return [{"version": STORAGE_VERSION, "catalog_file": os.path.relpath(item, Path(path).parent)}
            for item in dependencies]


def _read_reference(path, reference, dependencies=()):
    if not isinstance(reference, dict) or reference.get("version") != STORAGE_VERSION:
        raise ValueError("Unsupported source receipt catalog reference")
    candidate = (Path(path).parent / reference["catalog_file"]).resolve()
    if not candidate.is_file() or candidate.is_symlink():
        raise ValueError("Source receipt catalog is missing or is not an ordinary file")
    store = SQLiteStore(candidate, readonly=True)
    try:
        actual = store.dependencies()
        declared = set()
        for dependency in dependencies:
            if not isinstance(dependency, dict) or dependency.get("version") != STORAGE_VERSION or not isinstance(dependency.get("catalog_file"), str):
                raise ValueError("Unsupported source receipt catalog dependency")
            supplied = Path(path).parent / dependency["catalog_file"]
            if supplied.is_symlink() or not supplied.is_file():
                raise ValueError("Source receipt catalog dependency is missing or unsafe")
            declared.add(supplied.resolve())
        if actual != declared or any(item.is_symlink() or not item.is_file() for item in actual):
            raise ValueError("Source receipt catalog dependencies are missing or inconsistent")
    except Exception:
        store.close()
        raise
    try:
        record = store.value(int(reference["record_node"]))
        for key in reference.get("record_path", ()):
            record = record[key]
        if not isinstance(record, DiskMapping):
            raise ValueError("Source receipt does not reference a mapping")
        for key, expected in reference.get("collection_counts", {}).items():
            value = record.get(key)
            if not is_sequence(value) or len(value) != expected:
                raise ValueError("Source receipt catalog count mismatch: " + key)
    except Exception:
        store.close()
        raise
    if record.store is not store:
        store.close()
    return record


class ReceiptOverlay(Mapping):
    """Read-only migration metadata over an unchanged, immutable source catalog.

    No assets, fields, tables, or issue records can be replaced by this overlay.
    Migration is admissible only for complete legacy evidence; it cannot turn
    an incomplete or failed native profile into a completed metadata census.
    """
    ALLOWED = {"evidence_completion", "census_summary", "census_evidence_reuse"}

    def __init__(self, record, overrides):
        if not isinstance(overrides, dict) or set(overrides) - self.ALLOWED:
            raise ValueError("Source receipt migration overrides unsupported evidence")
        old = record.get("evidence_completion", {})
        new = overrides.get("evidence_completion", {})
        counters = ("assets_required", "assets_complete", "assets_pending", "products_required", "products_complete", "products_pending")
        if (old.get("version") != "native-evidence-2" or old.get("complete") is not True
                or old.get("pending") or old.get("metadata_pending")
                or any(type(old.get(key)) is not int or old[key] < 0 for key in counters)
                or old["assets_pending"] or old["products_pending"]
                or old["assets_required"] != old["assets_complete"]
                or old["products_required"] != old["products_complete"]
                or new.get("version") != "census-metadata-1" or new.get("complete") is not True
                or new.get("pending") or new.get("metadata_pending")
                or any(new.get(key) != old[key] for key in counters)):
            raise ValueError("Source receipt migration cannot override unfinished or changed evidence counts")
        if any(issue.get("kind") == "execution" and issue.get("severity", "error") in {"error", "fatal"}
               for issue in record.get("issues", [])):
            raise ValueError("Source receipt migration cannot hide an execution failure")
        self.base, self.overrides = record, overrides

    def __getitem__(self, key):
        return self.overrides[key] if key in self.overrides else self.base[key]

    def __iter__(self):
        yield from self.base
        yield from (key for key in self.overrides if key not in self.base)

    def __len__(self):
        return len(self.base) + len(set(self.overrides) - set(self.base))

    @property
    def store(self):
        return self.base.store

    def close(self):
        self.base.close()

    def flush(self):
        self.base.flush()


def write_migrated_source_receipt(path, envelope, record, migrated):
    """Update only a small receipt after current inputs were independently checked."""
    if not isinstance(record, DiskMapping) or not record.store.readonly:
        raise ValueError("Migration requires an immutable retained source catalog")
    overrides = {key: materialize(migrated[key]) for key in ReceiptOverlay.ALLOWED if key in migrated}
    overlay = ReceiptOverlay(record, overrides)
    reference = {"version": STORAGE_VERSION, "catalog_file": os.path.relpath(record.store.path, Path(path).parent),
        "record_node": record.node_id, "record_path": list(record._path),
        "collection_counts": {key: len(value) for key, value in record.items() if is_sequence(value)}}
    small = {key: value for key, value in envelope.items() if key not in {"record", "_census_storage", "_census_record_overrides", "_census_catalog_dependencies"}}
    small.update(_census_storage=reference, _census_record_overrides=overrides)
    dependencies = _receipt_dependencies(path, record.store)
    if dependencies:
        small["_census_catalog_dependencies"] = dependencies
    stream_json(path, small)
    return overlay


def write_source_receipt(path, envelope, record):
    """Commit evidence to disk, then atomically replace its small receipt."""
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    def durable_store(store):
        # Child analysis stores may be removed by atexit/TemporaryDirectory.
        # A durable receipt must never outlive the catalog it references.
        return not store.readonly and store.path.is_relative_to(path.parent)

    if isinstance(record, DiskMapping) and (durable_store(record.store) or (record.store.readonly and record.store.path.parent == path.parent)):
        stored = record
    else:
        store = next((value.store for value in record.values() if isinstance(value, _DiskView) and durable_store(value.store)), None)
        if store is None:
            store = SQLiteStore(path.with_name(path.stem + ".catalog-" + uuid.uuid4().hex + ".sqlite"))
        previous_reference_directory = store._reference_directory
        store._reference_directory = path.parent
        try:
            stored = store.value(store._new(record))
        finally:
            store._reference_directory = previous_reference_directory
    dependencies = _receipt_dependencies(path, stored.store)
    reference = _catalog_reference(path, stored)
    small = {key: value for key, value in envelope.items() if key not in {"record", "_census_catalog_dependencies"}}
    small["_census_storage"] = reference
    if dependencies:
        small["_census_catalog_dependencies"] = dependencies
    stream_json(path, small)
    return _read_reference(path, reference, dependencies)


def read_source_receipt(path):
    """Read v7 handles or incrementally import a legacy full JSON receipt once."""
    path = Path(path)
    if not path.is_file():
        return {}
    stat = path.stat()
    if stat.st_size <= 128 * 1024:
        with path.open("r", encoding="utf-8") as stream:
            small = json.load(stream)
        if isinstance(small, dict) and "_census_storage" in small:
            record = _read_reference(path, small["_census_storage"], small.get("_census_catalog_dependencies", ()))
            if "_census_record_overrides" in small:
                try:
                    record = ReceiptOverlay(record, small["_census_record_overrides"])
                except Exception:
                    record.close()
                    raise
            return {key: value for key, value in small.items() if key not in {"_census_storage", "_census_record_overrides", "_census_catalog_dependencies"}} | {"record": record}
    sidecar = path.with_name(path.name + ".catalog-import.json")
    fingerprint = {"size_bytes": stat.st_size, "mtime_ns": stat.st_mtime_ns}
    if sidecar.is_file():
        saved = json.loads(sidecar.read_text(encoding="utf-8"))
        if saved.get("fingerprint") == fingerprint:
            return dict(saved["envelope"]) | {"record": _read_reference(path, saved["reference"])}
    store = SQLiteStore(path.with_name(path.stem + ".legacy-catalog-" + uuid.uuid4().hex + ".sqlite"))
    loaded = load_json_file(path, store, "legacy-envelope")
    if not isinstance(loaded, Mapping) or not isinstance(loaded.get("record"), Mapping):
        store.close()
        raise ValueError("Legacy source receipt does not contain a source record")
    record = loaded["record"]
    if not isinstance(record, DiskMapping):
        record = store.value(store._new(record))
    envelope = {key: materialize(value) for key, value in loaded.items() if key != "record"}
    reference = _catalog_reference(path, record)
    stream_json(sidecar, {"fingerprint": fingerprint, "envelope": envelope, "reference": reference})
    return envelope | {"record": _read_reference(path, reference)}
