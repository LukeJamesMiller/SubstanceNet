"""Seekable, read-only access to deterministic SubstanceNet TAR members.

Offsets are recovered locally from the certified members.csv insertion order and
the source index's retained manifest sizes. No remote TAR header walk is needed.
"""
from __future__ import annotations

from collections import OrderedDict
from contextlib import closing, contextmanager
import csv
import io
from pathlib import Path
import re
import sqlite3
import tarfile
from threading import RLock

from .read_master import MEMBER_COLUMNS, MasterIntegrityError, require

BLOCK_BYTES = tarfile.BLOCKSIZE
RECORD_BYTES = tarfile.RECORDSIZE
READ_BUFFER_BYTES = 1024 * 1024
SMALL_MEMBER_CACHE_BYTES = 16 * READ_BUFFER_BYTES
SMALL_MEMBER_CACHE_ENTRIES = 128
_NAMESPACE = re.compile(r"[0-9a-f]{64}")
_ARCHIVE = re.compile(r"(?:manifests-[0-9]{4,}|row-[0-9]{2,}-part-[0-9]{4,})\.tar")


def _positive_integer(value, description):
    # The CSV representation consists solely of nonnegative decimal integers.
    if type(value) is int and value > 0:
        return value
    if isinstance(value, str) and value.isdecimal() and int(value) > 0:
        return int(value)
    raise MasterIntegrityError(f"Invalid {description}")


def _header(member, size):
    item = tarfile.TarInfo(member)
    item.size, item.mode, item.mtime = size, 0o600, 0
    header = item.tobuf(format=tarfile.GNU_FORMAT)
    require(len(header) == BLOCK_BYTES, "Unexpected long TAR member header")
    return header


def _range(transport, archive, start, length):
    raw = transport.read_range(archive, start, length)
    require(isinstance(raw, bytes) and len(raw) == length,
            f"Short or invalid remote byte range: {archive}")
    return raw


class _RangeMember(io.RawIOBase):
    """A single seekable TAR payload, fenced from all other TAR bytes."""

    def __init__(self, transport, archive, offset, size):
        super().__init__()
        self._transport = transport
        self._archive = archive
        self._offset = offset
        self._size = size
        self._position = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        if self.closed:
            raise ValueError("I/O operation on closed member")
        return self._position

    def seek(self, offset, whence=io.SEEK_SET):
        if self.closed:
            raise ValueError("I/O operation on closed member")
        if whence == io.SEEK_SET:
            target = offset
        elif whence == io.SEEK_CUR:
            target = self._position + offset
        elif whence == io.SEEK_END:
            target = self._size + offset
        else:
            raise ValueError("Invalid seek origin")
        if target < 0:
            raise ValueError("Negative seek position")
        self._position = target
        return target

    def readinto(self, buffer):
        if self.closed:
            raise ValueError("I/O operation on closed member")
        length = min(len(buffer), max(0, self._size - self._position), READ_BUFFER_BYTES)
        if not length:
            return 0
        data = _range(self._transport, self._archive, self._offset + self._position, length)
        buffer[:length] = data
        self._position += length
        return length


class RemoteMembers:
    """Resolve remote volume members using the local, read-only metadata cache."""

    def __init__(self, root, transport):
        self.root = Path(root).resolve()
        self.transport = transport
        self._index = None
        self._lock = RLock()
        self._small_members = OrderedDict()
        self._small_member_bytes = 0

    def close(self):
        """Release the disposable local offset map (the transport is caller-owned)."""
        with self._lock:
            self._index = None
            self._small_members.clear()
            self._small_member_bytes = 0

    def has_archive(self, archive):
        require(isinstance(archive, str) and _ARCHIVE.fullmatch(archive), "Invalid remote volume path")
        return archive in self.transport.files

    def _manifest_sizes(self):
        uri = (self.root / "source-documents.sqlite3").as_uri() + "?mode=ro&immutable=1"
        signatures = {}
        with closing(sqlite3.connect(uri, uri=True)) as db:
            query = """
                SELECT record_namespace, table_id, 0,
                       json_extract(payload, '$.manifest_signature[2]') FROM tables
                UNION ALL
                SELECT record_namespace, table_id, 1,
                       json_extract(payload, '$.manifest_signature[2]') FROM alternate_namespaces
            """
            for namespace, table_id, alternate, size in db.execute(query):
                require(isinstance(namespace, str) and _NAMESPACE.fullmatch(namespace)
                        and namespace not in signatures, "Invalid or duplicate catalog namespace")
                require(type(size) is int and size > 0, "Invalid catalog manifest size")
                signatures[namespace] = table_id, alternate, size
        return signatures

    def _build(self):
        manifest_sizes = self._manifest_sizes()
        offsets = {}
        index = {}

        def add(archive, member, size):
            require(isinstance(archive, str) and _ARCHIVE.fullmatch(archive), "Invalid remote volume path")
            key = archive, member
            require(key not in index, "Duplicate physical TAR member")
            header_start = offsets.get(archive, 0)
            header = _header(member, size)
            index[key] = header_start, size
            offsets[archive] = header_start + len(header) + size + (-size % BLOCK_BYTES)

        seen_manifests = {}
        current_table = None
        canonical_parts = {}
        with (self.root / "members.csv").open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            require(reader.fieldnames is not None
                    and len(set(reader.fieldnames)) == len(reader.fieldnames)
                    and set(MEMBER_COLUMNS).issubset(reader.fieldnames), "Invalid members.csv header")
            for row in reader:
                require(None not in row and all(row.get(column) is not None for column in MEMBER_COLUMNS),
                        "Malformed members.csv row")
                namespace, table_id = row["record_namespace"], row["table_id"]
                require(namespace in manifest_sizes, "Unknown member namespace")
                expected_table, expected_alt, manifest_size = manifest_sizes[namespace]
                require(row["alternate"] in ("0", "1"), "Invalid alternate namespace flag")
                alternate = int(row["alternate"])
                require(expected_table == table_id and expected_alt == alternate,
                        "Member namespace differs from catalog")
                manifest_archive, manifest_member = row["manifest_archive"], row["manifest_member"]
                require(re.fullmatch(r"manifests-[0-9]{4,}\.tar", manifest_archive)
                        and manifest_member == f"manifests/{namespace}.json", "Invalid manifest location")
                if namespace not in seen_manifests:
                    add(manifest_archive, manifest_member, manifest_size)
                    seen_manifests[namespace] = manifest_archive, manifest_member
                else:
                    require(seen_manifests[namespace] == (manifest_archive, manifest_member),
                            "Inconsistent manifest location")
                row_number = _positive_integer(row["source_row"], "source row")
                number = _positive_integer(row["file_number"], "member file number")
                size = _positive_integer(row["size_bytes"], "member byte size")
                archive, member, digest = row["archive"], row["member"], row["sha256"]
                require(re.fullmatch(rf"row-{row_number:02d}-part-[0-9]{{4,}}\.tar", archive)
                        and _NAMESPACE.fullmatch(digest), "Invalid data member location or digest")
                if table_id != current_table:
                    require(current_table is None or table_id > current_table, "Unexpected catalog table order")
                    require(not alternate, "Unpaired alternate table namespace")
                    current_table, canonical_parts = table_id, {}
                if alternate:
                    # The packaging code references the previously inserted canonical
                    # member for each alternate namespace. It is not another TAR entry.
                    require(canonical_parts.get(number) == (archive, member, size, digest),
                            "Alternate member differs from canonical member")
                else:
                    require(number == len(canonical_parts) + 1
                            and member == f"data/{namespace}-{number:05d}.parquet",
                            "Invalid canonical member sequence or name")
                    add(archive, member, size)
                    canonical_parts[number] = archive, member, size, digest
        require(seen_manifests.keys() == manifest_sizes.keys(), "Missing manifest metadata")
        for archive, end in offsets.items():
            # The original packer appends two zero blocks, then GNU TAR record padding.
            expected_size = ((end + 2 * BLOCK_BYTES + RECORD_BYTES - 1) // RECORD_BYTES) * RECORD_BYTES
            if self.has_archive(archive):
                require(type(self.transport.files[archive].get("bytes")) is int
                        and expected_size == self.transport.files[archive]["bytes"],
                        f"Reconstructed TAR size differs from transfer receipt: {archive}")
        self._index = index

    def _locate(self, archive, member):
        if not self.has_archive(archive):
            raise FileNotFoundError(f"Required remote volume unavailable: {archive}")
        with self._lock:
            if self._index is None:
                self._build()
            try:
                return self._index[archive, member]
            except KeyError as error:
                raise MasterIntegrityError(f"Missing indexed TAR member: {archive} / {member}") from error

    @contextmanager
    def member_stream(self, archive, member):
        """Yield a buffered seekable file for exactly one member, not its volume."""
        start, size = self._locate(archive, member)
        expected = _header(member, size)
        if size <= READ_BUFFER_BYTES:
            # A single range avoids the extra header request for small members.
            # Cache only payloads whose deterministic header was validated.
            key = archive, member
            with self._lock:
                payload = self._small_members.get(key)
                if payload is not None:
                    self._small_members.move_to_end(key)
            if payload is None:
                raw = _range(self.transport, archive, start, len(expected) + size)
                require(raw[:len(expected)] == expected,
                        f"Remote TAR member header differs at recorded offset: {archive} / {member}")
                payload = raw[len(expected):]
                with self._lock:
                    if key in self._small_members:
                        self._small_members.move_to_end(key)
                    elif size <= SMALL_MEMBER_CACHE_BYTES:
                        self._small_members[key] = payload
                        self._small_member_bytes += size
                    while (self._small_member_bytes > SMALL_MEMBER_CACHE_BYTES
                           or len(self._small_members) > SMALL_MEMBER_CACHE_ENTRIES):
                        _, evicted = self._small_members.popitem(last=False)
                        self._small_member_bytes -= len(evicted)
            with io.BufferedReader(io.BytesIO(payload)) as stream:
                yield stream
            return
        actual = _range(self.transport, archive, start, len(expected))
        # This checks the checksum, filename, size, type and deterministic format
        # together; any layout mismatch stops before reading the member payload.
        require(actual == expected, f"Remote TAR member header differs at recorded offset: {archive} / {member}")
        with io.BufferedReader(_RangeMember(self.transport, archive, start + len(expected), size),
                               buffer_size=READ_BUFFER_BYTES) as stream:
            yield stream
