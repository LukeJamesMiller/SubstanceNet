#!/usr/bin/env python3
"""Read the frozen census and resolve exact preserved inputs for the master.

Only manifest-listed shards are read. Restoration is a separate explicit
operation; importing this module or querying an index never fetches payloads.
All caches and indexes are private working files, not public release manifests.
"""
from __future__ import annotations

import argparse
from collections import OrderedDict
from contextlib import contextmanager, nullcontext
import fcntl
import hashlib
import importlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sqlite3
import stat
import subprocess
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile


VERSION = "2026-12-14-master-catalog-1"
EVIDENCE_REVISION = "6dd302787fbf6995ac15d32c2b5fc8e37192d8e3"
REPOSITORY_NAME = "LukeJamesMiller/SubstanceNet"
CENSUS_MANIFEST = "census/first-2025-12/MANIFEST.json"
CLEANUP_AUDIT = "storage/cleanup/44f47fb56c17eb047092/AUDIT.json"
DRIVE_ROOT = "1bvZm4DISzN42ZxqBFVIiuROpzLsU6NMi"
CHUNK_BYTES = 1024 * 1024


class SourceReferenceError(RuntimeError):
    """A preserved input cannot be resolved without inventing evidence."""


class DigestMismatch(SourceReferenceError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def require_digest(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise SourceReferenceError("A proven SHA-256 is required; object_id is not a substitute")
    return value


def require_revision(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value):
        raise SourceReferenceError("Git restoration requires an exact 40-character commit or blob identity")
    return value


def relative_path(value):
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        raise SourceReferenceError("Invalid relative artifact path")
    result = PurePosixPath(value)
    if result.is_absolute() or ".." in result.parts or value.startswith("-"):
        raise SourceReferenceError("Artifact paths must remain inside their declared root")
    return str(result)


def stat_identity(path):
    info = Path(path).stat()
    return {"device": info.st_dev, "inode": info.st_ino, "size": info.st_size,
            "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns}


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".master-", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(canonical(value) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


class VerifiedFileCache:
    """Hash during each necessary restoration read; reuse unchanged cached bytes."""

    def __init__(self, directory, *, minimum_free_bytes=512 * 1024**2, progress=None):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.minimum_free_bytes = minimum_free_bytes
        self.progress = progress or (lambda event: None)
        self._held_content_locks = {}
        self.database = sqlite3.connect(self.directory / "cache.sqlite3", timeout=60)
        self.database.execute("PRAGMA journal_mode=WAL")
        self.database.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, path TEXT, identity TEXT, sha256 TEXT, size_bytes INTEGER)")
        self.database.execute("CREATE INDEX IF NOT EXISTS cache_by_path ON cache(path)")
        self.database.execute("CREATE INDEX IF NOT EXISTS cache_by_content ON cache(sha256,size_bytes)")
        self.database.commit()

    def close(self):
        self.database.close()

    def verification(self, path):
        """Supply a trusted local digest receipt to an adopting data reader."""
        path = Path(path).resolve()
        rows = self.database.execute("SELECT key,sha256,size_bytes FROM cache WHERE path=?", (str(path),)).fetchall()
        for row in rows:
            if self.lookup(row[0], row[1], row[2]) is not None:
                return {"sha256": row[1], "stat_identity": stat_identity(path)}
        raise SourceReferenceError("No unchanged verified cache entry matches this input")

    @contextmanager
    def _content_lock(self, key, expected_sha256):
        """Serialize one content restoration across persistent worker processes."""
        identity = expected_sha256 or hashlib.sha256(key.encode("utf-8")).hexdigest()
        if identity in self._held_content_locks:
            # Ordered transport reassembly may contain a single complete part.
            # Its nested request may have the same content identity.
            yield
            return
        directory = self.directory / "locks"
        directory.mkdir(exist_ok=True, mode=0o700)
        descriptor = os.open(directory / (identity + ".lock"), os.O_RDWR | os.O_CREAT, 0o600)
        waiting_since = time.monotonic()
        try:
            while True:
                try:
                    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() - waiting_since >= 1:
                        self.progress({"operation": "waiting_for_shared_input", "sha256": expected_sha256})
                        waiting_since = time.monotonic()
                    time.sleep(0.1)
            self._held_content_locks[identity] = descriptor
            yield
        finally:
            self._held_content_locks.pop(identity, None)
            fcntl.flock(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)

    def _remember(self, key, path, checksum, size):
        self.database.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?,?,?)", (key, str(path), canonical(stat_identity(path)), checksum, size))
        self.database.commit()

    def _matching_content(self, checksum, size):
        if checksum is None:
            return None
        sql = "SELECT key,sha256,size_bytes FROM cache WHERE sha256=?"
        values = [checksum]
        if size is not None:
            sql += " AND size_bytes=?"
            values.append(size)
        for row in self.database.execute(sql, values).fetchall():
            path = self.lookup(row[0], row[1], row[2])
            if path is not None:
                return path, row[2]
        return None

    def lookup(self, key, expected_sha256=None, expected_size=None):
        row = self.database.execute("SELECT path, identity, sha256, size_bytes FROM cache WHERE key=?", (key,)).fetchone()
        if not row:
            return None
        path = Path(row[0])
        try:
            unchanged = not path.is_symlink() and canonical(stat_identity(path)) == row[1]
        except FileNotFoundError:
            unchanged = False
        if (unchanged and (expected_sha256 is None or row[2] == expected_sha256)
                and (expected_size is None or row[3] == expected_size)):
            return path
        return None

    def ingest(self, key, open_source, *, expected_sha256=None, expected_size=None, transport_parts=None):
        """Restore once across processes; each worker owns its SQLite connection."""
        if expected_sha256 is not None:
            require_digest(expected_sha256)
        cached = self.lookup(key, expected_sha256, expected_size)
        if cached is not None:
            return cached
        with self._content_lock(key, expected_sha256):
            # A peer may have completed the same object while this worker waited.
            cached = self.lookup(key, expected_sha256, expected_size)
            if cached is not None:
                return cached
            shared = self._matching_content(expected_sha256, expected_size)
            if shared is not None:
                path, size = shared
                self._remember(key, path, expected_sha256, size)
                return path
            return self._ingest_locked(key, open_source, expected_sha256=expected_sha256, expected_size=expected_size,
                                       transport_parts=transport_parts)

    def _ingest_locked(self, key, open_source, *, expected_sha256=None, expected_size=None, transport_parts=None):
        """Stream an ordinary object or an ordered split into one private staging file."""
        if expected_size is not None and (type(expected_size) is not int or expected_size < 0):
            raise SourceReferenceError("Invalid expected byte size")
        objects = Path(os.environ.get("SUBSTANCENET_CACHE_OBJECTS", str(self.directory / "objects")))
        objects.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Only the owner of this logical digest's content lock may append or
        # promote its staging file. Never register an incomplete object.
        if transport_parts:
            temporary = objects / (".restore-split-" + require_digest(expected_sha256))
            handle = os.open(temporary, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
            info = os.fstat(handle)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                    or info.st_size > expected_size):
                os.close(handle)
                raise SourceReferenceError("Unsafe split restoration staging file")
        else:
            handle, temporary = tempfile.mkstemp(prefix=".restore-", dir=objects)
        digest, count, last_report = hashlib.sha256(), 0, time.monotonic()

        def transfer(stream, output, part=None, replay=False):
            nonlocal count, last_report
            if part is not None:
                part_digest = hashlib.sha256()
                end = count + part["size_bytes"]
            while True:
                chunk = stream.read(min(CHUNK_BYTES, end - count) if replay else CHUNK_BYTES)
                if not chunk:
                    break
                count += len(chunk)
                if part is not None:
                    if count > end:
                        raise DigestMismatch("Transport part exceeds its recorded byte size")
                    part_digest.update(chunk)
                if expected_size is not None and count > expected_size:
                    raise DigestMismatch("Restored input exceeds its recorded byte size")
                if not replay:
                    output.write(chunk)
                digest.update(chunk)
                if time.monotonic() - last_report >= 10:
                    self.progress({"operation": "restoring", "bytes_read": count, "expected_bytes": expected_size})
                    if shutil.disk_usage(objects).free < self.minimum_free_bytes:
                        raise SourceReferenceError("Restoration admission held: cache space reserve reached")
                    last_report = time.monotonic()
            if part is not None and (count != end or part_digest.hexdigest() != part["sha256"]):
                raise DigestMismatch("Transport part differs from its recorded size or SHA-256")

        keep_prefix = False
        try:
            with os.fdopen(handle, "r+b") as output:
                os.fchmod(output.fileno(), 0o600)
                existing = os.fstat(handle).st_size
                keep_prefix = existing > 0
                if shutil.disk_usage(objects).free < (expected_size or 0) - existing + self.minimum_free_bytes:
                    raise SourceReferenceError("Restoration admission held: insufficient free cache space")
                if not transport_parts:
                    with open_source() as stream:
                        transfer(stream, output)
                for part in transport_parts or ():
                    # Rebuild the whole digest on retry from complete, verified
                    # parts only. Replace any torn tail from its part boundary.
                    start = count
                    replay = existing >= start + part["size_bytes"] and part["size_bytes"] > 0
                    if not replay and existing > start:
                        output.truncate(start)
                        existing = start
                    try:
                        source = nullcontext(output) if replay else open_source(part)
                        with source as stream:
                            transfer(stream, output, part, replay)
                    except BaseException:
                        keep_prefix = start > 0
                        output.truncate(start)
                        raise
                keep_prefix = False
                output.flush()
                os.fsync(output.fileno())
            checksum = digest.hexdigest()
            if expected_sha256 is not None and checksum != expected_sha256:
                raise DigestMismatch("Restored bytes differ from the recorded SHA-256")
            if expected_size is not None and count != expected_size:
                raise DigestMismatch("Restored byte size differs from the recorded size")
            destination = objects / checksum
            if destination.exists():
                # The cache may already hold the same bytes for a different
                # source occurrence. Retain its identity instead of rewriting.
                known = self.database.execute("SELECT key FROM cache WHERE path=? AND sha256=? LIMIT 1", (str(destination), checksum)).fetchone()
                if not known or self.lookup(known[0], checksum, count) is None:
                    os.replace(temporary, destination)
            else:
                os.replace(temporary, destination)
            self._remember(key, destination, checksum, count)
            return destination
        finally:
            if not keep_prefix:
                Path(temporary).unlink(missing_ok=True)


class GitMetadataStore:
    """Pin metadata reads without modifying a cleaned or edited worktree."""

    def __init__(self, repository, cache, *, revision=EVIDENCE_REVISION):
        self.repository = Path(repository).resolve()
        self.cache = cache
        self.revision = require_revision(revision)
        self.restoration_resolver = None

    @contextmanager
    def git_stream(self, revision, path=None, blob=None):
        object_name = require_revision(blob) if blob else require_revision(revision) + ":" + relative_path(path)
        process = subprocess.Popen(["git", "-C", str(self.repository), "cat-file", "blob", object_name], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            yield process.stdout
            error = process.stderr.read(8192)
            if process.wait() != 0:
                raise SourceReferenceError("Pinned Git object is unavailable: " + object_name + "; fetch the recorded commit or use its preservation receipt")
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait()
            process.stdout.close()
            process.stderr.close()

    def file(self, path, *, sha256=None, size_bytes=None, revision=None):
        path = relative_path(path)
        revision = require_revision(revision or self.revision)
        if sha256 is not None:
            preserved = self.cache.lookup("artifact:" + sha256, sha256, size_bytes)
            if preserved is not None:
                return preserved
        key = "git:" + revision + ":" + path
        try:
            return self.cache.ingest(key, lambda: self.git_stream(revision, path), expected_sha256=sha256, expected_size=size_bytes)
        except SourceReferenceError:
            if self.restoration_resolver is None or sha256 is None:
                raise
            # Some catalog bytes were edited during the final census and
            # preserved separately by cleanup. Select exact bytes by digest.
            return self.restoration_resolver.resolve(sha256=sha256, size_bytes=size_bytes)

    def json(self, path, **kwargs):
        with self.file(path, **kwargs).open(encoding="utf-8") as stream:
            return json.load(stream)


class ActiveCatalog:
    """Read one logical record for each active manifest entry, including fragments."""

    def __init__(self, store, manifest_path=CENSUS_MANIFEST):
        self.store = store
        self.manifest_path = relative_path(manifest_path)
        self.manifest = store.json(self.manifest_path)
        self.catalogs = {}
        for catalog in self.manifest["catalogs"]:
            name = catalog["name"]
            if name in self.catalogs:
                raise SourceReferenceError("Duplicate active catalog name: " + name)
            self.catalogs[name] = catalog

    def _fragment(self, descriptor, fragments):
        info = descriptor["fragmented_record"]
        if info.get("encoding") != "JSON text segments":
            raise SourceReferenceError("Unknown fragmented-record encoding")
        digest, length, references = hashlib.sha256(), 0, info["fragments"]
        if len(references) != len(set(references)):
            raise SourceReferenceError("Repeated fragment path")
        with tempfile.SpooledTemporaryFile(max_size=1024**2, mode="w+", encoding="utf-8", dir=self.store.cache.directory) as output:
            for sequence, reference in enumerate(references, 1):
                if reference not in fragments:
                    raise SourceReferenceError("Fragment is absent from the active manifest: " + reference)
                entry = fragments[reference]
                fragment = self.store.json(reference, sha256=entry["sha256"], size_bytes=entry.get("size_bytes", entry.get("bytes")))
                if (fragment.get("sequence") != sequence or entry.get("sequence", sequence) != sequence
                        or fragment.get("record_sha256") != info["sha256"]):
                    raise SourceReferenceError("Fragment order or record identity differs from its descriptor")
                text = fragment["json_text"]
                encoded = text.encode("utf-8")
                digest.update(encoded)
                length += len(encoded)
                output.write(text)
            if digest.hexdigest() != info["sha256"] or length != info["serialized_utf8_bytes"]:
                raise DigestMismatch("Reassembled catalog record differs from its descriptor")
            output.seek(0)
            record = json.load(output)
        for identity in ("asset_id", "table_id", "schema_id", "field_id", "object_id", "row"):
            if identity in descriptor and record.get(identity) != descriptor[identity]:
                raise SourceReferenceError("Reassembled record identity differs from its descriptor")
        return record

    def iter_records(self, name):
        if name not in self.catalogs:
            raise SourceReferenceError("Catalog is not listed in the active manifest: " + name)
        catalog = self.catalogs[name]
        fragments = {item["path"]: item for item in catalog.get("fragment_shards", [])}
        count, seen = 0, set()
        for shard in catalog["shards"]:
            path = relative_path(shard["path"])
            if path in seen:
                raise SourceReferenceError("Repeated active shard: " + path)
            seen.add(path)
            actual = 0
            with self.store.file(path, sha256=shard["sha256"], size_bytes=shard.get("size_bytes", shard.get("bytes"))).open(encoding="utf-8") as stream:
                for number, line in enumerate(stream, 1):
                    if not line.strip():
                        continue
                    try:
                        record = json.loads(line)
                    except ValueError as error:
                        raise SourceReferenceError(f"Invalid catalog JSON at {path}:{number}") from error
                    if not isinstance(record, dict):
                        raise SourceReferenceError(f"Non-object catalog record at {path}:{number}")
                    if "fragmented_record" in record:
                        record = self._fragment(record, fragments)
                    actual += 1
                    count += 1
                    yield record
            if actual != shard["records"]:
                raise SourceReferenceError("Catalog shard record count differs: " + path)
        if count != catalog["records"]:
            raise SourceReferenceError("Catalog logical record count differs: " + name)


class RestorationIndex:
    """Index the published base audit and ordered deltas, retaining receipt history."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.database = sqlite3.connect(self.path, timeout=60)
        self.database.row_factory = sqlite3.Row
        self.database.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS receipts (receipt_id TEXT PRIMARY KEY, path TEXT, sha256 TEXT, size_bytes INTEGER, sequence INTEGER, payload TEXT);
            CREATE INDEX IF NOT EXISTS receipts_by_path ON receipts(path,sequence DESC);
            CREATE INDEX IF NOT EXISTS receipts_by_hash ON receipts(sha256,size_bytes);
            CREATE TABLE IF NOT EXISTS dispositions (path TEXT PRIMARY KEY, sequence INTEGER, payload TEXT);
            CREATE TABLE IF NOT EXISTS loaded_shards (identity TEXT PRIMARY KEY, records INTEGER);
            CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT);
        """)
        os.chmod(self.path, 0o600)

    def close(self):
        self.database.close()

    def ingest_audit(self, store, audit_path=CLEANUP_AUDIT, *, progress=None):
        audit = store.json(audit_path)
        audit_identity = hashlib.sha256(canonical(audit).encode()).hexdigest()
        previous = self.database.execute("SELECT value FROM metadata WHERE key='audit_identity'").fetchone()
        if previous is not None and previous[0] != audit_identity:
            raise SourceReferenceError("Restoration index belongs to another frozen audit; use a new index path")
        self.database.execute("INSERT OR IGNORE INTO metadata VALUES ('audit_identity',?)", (audit_identity,))
        self.database.commit()
        base = audit["base"]
        entries = []
        for kind, field in (("restoration", "restoration_paths"), ("disposition", "disposition_paths")):
            for path in base[field]:
                entries.append({"path": path, "kind": kind, "revision": base["commit"], "sequence": 0})
        deltas = sorted(audit["shards"], key=lambda item: item["sequence"])
        if len({item["sequence"] for item in deltas}) != len(deltas):
            raise SourceReferenceError("Duplicate cleanup delta sequence")
        entries.extend(deltas)
        for entry in entries:
            key = hashlib.sha256(canonical(entry).encode()).hexdigest()
            if self.database.execute("SELECT 1 FROM loaded_shards WHERE identity=?", (key,)).fetchone():
                continue
            file = store.file(entry["path"], revision=entry.get("revision"), sha256=entry.get("sha256"), size_bytes=entry.get("size_bytes"))
            count = 0
            with self.database:
                with file.open(encoding="utf-8") as stream:
                    for line in stream:
                        if not line.strip():
                            continue
                        record = json.loads(line)
                        if entry["kind"] == "restoration":
                            require_digest(record["sha256"])
                            self.database.execute("INSERT OR REPLACE INTO receipts VALUES (?,?,?,?,?,?)", (record["receipt_id"], record["path"], record["sha256"], record["size_bytes"], entry["sequence"], canonical(record)))
                        elif entry["kind"] == "disposition":
                            self.database.execute("INSERT INTO dispositions VALUES (?,?,?) ON CONFLICT(path) DO UPDATE SET sequence=excluded.sequence,payload=excluded.payload WHERE excluded.sequence>=dispositions.sequence", (record["path"], entry["sequence"], canonical(record)))
                        else:
                            raise SourceReferenceError("Unknown cleanup audit shard kind")
                        count += 1
                if "record_count" in entry and count != entry["record_count"]:
                    raise SourceReferenceError("Cleanup audit record count differs: " + entry["path"])
                self.database.execute("INSERT INTO loaded_shards VALUES (?,?)", (key, count))
            if progress:
                progress({"operation": "indexing_restoration", "shard": entry["path"], "records": count})
        return {"receipts": self.database.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], "dispositions": self.database.execute("SELECT COUNT(*) FROM dispositions").fetchone()[0], "audit_sha256": audit_identity}

    def candidates(self, *, path=None, sha256=None, size_bytes=None):
        if path is None and sha256 is None:
            raise SourceReferenceError("An exact source path or content digest is required")
        conditions, values = [], []
        for column, value in (("path", path), ("sha256", sha256), ("size_bytes", size_bytes)):
            if value is not None:
                if column == "sha256":
                    require_digest(value)
                conditions.append(column + "=?")
                values.append(str(value) if column == "path" else value)
        rows = self.database.execute("SELECT payload FROM receipts WHERE " + " AND ".join(conditions) + " ORDER BY sequence DESC, json_extract(payload,'$.prepared_utc') DESC, receipt_id", values)
        for row in rows:
            yield json.loads(row[0])

    def current_disposition(self, path):
        row = self.database.execute("SELECT payload FROM dispositions WHERE path=?", (str(path),)).fetchone()
        return json.loads(row[0]) if row else None


class _NoCredentialRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        from urllib.parse import urlparse
        if urlparse(new_url).scheme != "https":
            raise SourceReferenceError("Refusing a non-HTTPS preservation redirect")
        redirected = super().redirect_request(request, response, code, message, headers, new_url)
        if urlparse(request.full_url).netloc != urlparse(new_url).netloc:
            redirected.remove_header("Authorization")
        return redirected


class ExactArtifactResolver:
    """Restore only exact preserved receipts; never query a live publisher."""

    def __init__(self, store, index, *, allow_network=False, drive_remote="substancenet_drive"):
        self.store, self.index = store, index
        self.allow_network, self.drive_remote = allow_network, drive_remote
        self._drive = None
        self._opener = urllib.request.build_opener(_NoCredentialRedirect())
        # Cleanup TARs contain many small files. Keep only a few open archives
        # and their header indexes; never reread every header for each member.
        # File payloads remain on disk and are read through bounded streams.
        self._archives = OrderedDict()
        self._maximum_open_archives = 4

    def close(self):
        for entry in self._archives.values():
            entry["container"].close()
        self._archives.clear()

    def _archive(self, path):
        key = str(path)
        identity = stat_identity(path)
        cached = self._archives.get(key)
        if cached is not None:
            if cached["identity"] == identity:
                self._archives.move_to_end(key)
                return cached
            cached["container"].close()
            del self._archives[key]
        container = None
        try:
            if zipfile.is_zipfile(path):
                container = zipfile.ZipFile(path)
                entry = {"kind": "zip", "container": container, "identity": identity}
            else:
                container = tarfile.open(path, "r:*")
                # getmember() would scan its member list again. Index once;
                # the last duplicate name follows TAR/ZIP lookup semantics.
                members = {member.name: member for member in container.getmembers()}
                entry = {"kind": "tar", "container": container, "members": members, "identity": identity}
        except (OSError, tarfile.TarError, zipfile.BadZipFile) as error:
            if container is not None:
                container.close()
            raise SourceReferenceError("Preserved archive cannot be opened: " + type(error).__name__) from None
        self._archives[key] = entry
        while len(self._archives) > self._maximum_open_archives:
            _, evicted = self._archives.popitem(last=False)
            evicted["container"].close()
        return entry

    @contextmanager
    def _http(self, url, headers):
        request = urllib.request.Request(url, headers=headers)
        try:
            with self._opener.open(request, timeout=120) as response:
                yield response
        except urllib.error.HTTPError as error:
            # Never echo active signed URLs, credentials, or response bodies.
            raise SourceReferenceError(f"Preserved object request failed with HTTP {error.code}") from None
        except urllib.error.URLError:
            raise SourceReferenceError("Preserved object request failed; inspect network/authentication locally") from None

    def _drive_authorization(self):
        if self._drive is None:
            finish = importlib.import_module("substancenet_storage_finish")
            finish.load_embedded_modules()
            module = importlib.import_module("substancenet_drive_transfer")
            self._drive = module.DriveTransfer(self.drive_remote, DRIVE_ROOT, self.store.cache.directory / "drive")
        return self._drive._authorization()

    def restore(self, receipt):
        checksum, size = require_digest(receipt["sha256"]), receipt["size_bytes"]
        destination = receipt["destination"]
        return self._destination(destination, checksum, size)

    def _destination(self, destination, checksum, size):
        require_digest(checksum)
        key = "artifact:" + checksum
        known = self.store.cache.lookup(key, checksum, size)
        if known is not None:
            return known
        if destination.get("kind") == "github_split":
            parts = destination.get("parts")
            if (not isinstance(parts, list) or not parts or
                    any(not isinstance(p, dict) or type(p.get("size_bytes")) is not int or p["size_bytes"] < 0
                        for p in parts) or sum(p["size_bytes"] for p in parts) != size):
                raise SourceReferenceError("Ordered transport parts do not match the logical object")
            for part in parts:
                require_digest(part.get("sha256"))
                # A nested one-part envelope can describe the same content.
                # It must not open its own parent staging file recursively.
                if part.get("kind") == "github_split" and part["sha256"] == checksum:
                    if len(parts) != 1:
                        raise SourceReferenceError("Conflicting nested transport identity")
                    return self._destination(part, checksum, size)
            return self.store.cache.ingest(key, self._transport_source, expected_sha256=checksum,
                                           expected_size=size, transport_parts=parts)
        source = self._source(destination, checksum, size)
        return self.store.cache.ingest(key, source, expected_sha256=checksum, expected_size=size)

    @contextmanager
    def _transport_source(self, part):
        """Reuse retained parts, but stream new ones without creating duplicate cache objects."""
        digest, size = part["sha256"], part["size_bytes"]
        known = self.store.cache._matching_content(digest, size)
        if known is not None:
            source = known[0].open("rb")
        elif part.get("kind") == "github_split":
            source = self._destination(part, digest, size).open("rb")
        else:
            source = self._source({"kind": "github_release", **part}, digest, size)()
        with source as stream:
            yield stream

    def _source(self, destination, checksum, size):
        kind = destination.get("kind")
        if kind == "git":
            if destination.get("repository", REPOSITORY_NAME) != REPOSITORY_NAME:
                raise SourceReferenceError("Unexpected preservation repository")
            source = lambda: self.store.git_stream(destination["commit"], destination["path"], destination.get("blob"))
        elif kind == "archive_member":
            if (destination.get("member_sha256") != checksum or destination.get("member_size_bytes") != size
                    or destination.get("membership_verified") is not True):
                raise SourceReferenceError("Archive member receipt lacks matching preservation evidence")
            archive = destination["archive"]
            archive_path = self._destination(archive, archive["sha256"], archive["size_bytes"])
            member_name = relative_path(destination["member"])

            @contextmanager
            def source():
                saved_archive = self._archive(archive_path)
                container = saved_archive["container"]
                try:
                    if saved_archive["kind"] == "zip":
                        member = container.getinfo(member_name)
                        if member.file_size != size or member.is_dir():
                            raise SourceReferenceError("Saved ZIP member differs from its receipt")
                        with container.open(member) as stream:
                            yield stream
                    else:
                        member = saved_archive["members"][member_name]
                        if not member.isfile() or member.size != size:
                            raise SourceReferenceError("Saved TAR member differs from its receipt")
                        with container.extractfile(member) as stream:
                            yield stream
                except KeyError:
                    raise SourceReferenceError("Exact archive member is absent from its preserved container") from None
        elif kind in {"github_release", "drive"}:
            if not self.allow_network:
                raise SourceReferenceError("Exact preserved input is not cached; explicitly enable restoration transfers")
            if kind == "github_release":
                if destination.get("repository", REPOSITORY_NAME) != REPOSITORY_NAME or type(destination.get("asset_id")) is not int:
                    raise SourceReferenceError("Invalid exact GitHub release asset identity")
                url = "https://api.github.com/repos/" + REPOSITORY_NAME + "/releases/assets/" + str(destination["asset_id"])
                token = next((os.environ[key] for key in ("SUBSTANCENET_RELEASE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN", "GITHUB_API_TOKEN") if os.environ.get(key)), None)
                headers = {"Accept": "application/octet-stream", "User-Agent": "SubstanceNet-master", "X-GitHub-Api-Version": "2022-11-28"}
                if token:
                    headers["Authorization"] = "Bearer " + token
            else:
                identifier = destination.get("file_id")
                if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", identifier):
                    raise SourceReferenceError("Invalid exact Drive object identity")
                url = "https://www.googleapis.com/drive/v3/files/" + identifier + "?alt=media&supportsAllDrives=true"
                headers = {"Authorization": "Bearer " + self._drive_authorization(), "User-Agent": "SubstanceNet-master"}
            source = lambda: self._http(url, headers)
        else:
            raise SourceReferenceError("Unsupported preservation destination: " + str(kind))
        return source

    def resolve(self, *, path=None, sha256=None, size_bytes=None):
        # An unchanged verified exact cache identity needs no remote receipt read.
        if sha256 is not None and size_bytes is not None:
            require_digest(sha256)
            cached = self.store.cache.lookup("artifact:" + sha256, sha256, size_bytes)
            if cached is not None:
                return cached
        failures = []
        if path is not None and sha256 is None:
            disposition = self.index.current_disposition(path)
            if disposition and disposition.get("sha256"):
                sha256 = require_digest(disposition["sha256"])
                recorded_size = disposition.get("size_bytes", disposition.get("size"))
                if size_bytes is not None and recorded_size is not None and size_bytes != recorded_size:
                    raise SourceReferenceError("Requested path size differs from its final disposition")
                size_bytes = recorded_size if recorded_size is not None else size_bytes
        candidates = list(self.index.candidates(path=path, sha256=sha256, size_bytes=size_bytes))
        if candidates and path is not None and sha256 is None:
            # A path-only request identifies its latest recorded content. A
            # failed destination must never make us restore an older edition.
            latest = candidates[0]
            candidates = [item for item in candidates if item["sha256"] == latest["sha256"] and item["size_bytes"] == latest["size_bytes"]]
        if not candidates and sha256 is not None and path is not None:
            candidates = list(self.index.candidates(sha256=sha256, size_bytes=size_bytes))
        for receipt in candidates:
            try:
                return self.restore(receipt)
            except SourceReferenceError as error:
                failures.append(str(error))
        if not candidates:
            raise SourceReferenceError("No cleanup preservation receipt matches this identity; resolve its retained source/release receipt if it was already remote before cleanup")
        raise SourceReferenceError("Exact preservation candidates unavailable: " + "; ".join(dict.fromkeys(failures)))


def build_catalog_index(catalog, path, *, names=None, progress=None):
    """Create a resumable structural index, retaining every complete source record."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    database = sqlite3.connect(path, timeout=60)
    database.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS records (catalog TEXT, ordinal INTEGER, identity TEXT, source_row INTEGER, asset_id TEXT, table_id TEXT, schema_id TEXT, payload TEXT, PRIMARY KEY(catalog,ordinal));
        CREATE INDEX IF NOT EXISTS records_identity ON records(catalog,identity);
        CREATE INDEX IF NOT EXISTS records_source ON records(catalog,source_row);
        CREATE INDEX IF NOT EXISTS records_asset ON records(catalog,asset_id);
        CREATE TABLE IF NOT EXISTS completed_catalogs (catalog TEXT PRIMARY KEY, fingerprint TEXT, records INTEGER);
    """)
    os.chmod(path, 0o600)
    counts = {}
    try:
        for name in names or catalog.catalogs:
            description = catalog.catalogs[name]
            fingerprint = hashlib.sha256(canonical(description).encode()).hexdigest()
            existing = database.execute("SELECT fingerprint,records FROM completed_catalogs WHERE catalog=?", (name,)).fetchone()
            if existing and existing[0] == fingerprint:
                counts[name] = existing[1]
                continue
            with database:
                database.execute("DELETE FROM records WHERE catalog=?", (name,))
                count = 0
                identity_name = {"sources": "source_row", "tables": "table_id", "assets": "asset_id", "fields": "field_id", "schemas": "schema_id", "objects": "object_id", "locations": "location_id", "products": "product_id"}.get(name)
                for count, record in enumerate(catalog.iter_records(name), 1):
                    identity = (record.get("source_row", record.get("row")) if name == "sources"
                                else record.get(identity_name) if identity_name else None)
                    database.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?)", (name, count, str(identity) if identity is not None else None, record.get("source_row", record.get("row")), record.get("asset_id"), record.get("table_id"), record.get("schema_id"), canonical(record)))
                    if progress and count % 1000 == 0:
                        progress({"operation": "indexing_catalog", "catalog": name, "completed": count, "total": description["records"]})
                database.execute("INSERT OR REPLACE INTO completed_catalogs VALUES (?,?,?)", (name, fingerprint, count))
            counts[name] = count
        return counts
    finally:
        database.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--revision", default=EVIDENCE_REVISION)
    parser.add_argument("--allow-network-restoration", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)
    index = commands.add_parser("index", help="Index the frozen audit and active catalog membership")
    index.add_argument("--catalog", action="append", help="One active catalog; repeat to select several")
    inspect = commands.add_parser("catalog", help="Show bounded active catalog records")
    inspect.add_argument("name")
    inspect.add_argument("--limit", type=int, default=3)
    restore = commands.add_parser("restore", help="Materialize one exact preserved object")
    restore.add_argument("--source-path")
    restore.add_argument("--sha256")
    restore.add_argument("--size-bytes", type=int)
    args = parser.parse_args(argv)
    args.workspace.mkdir(parents=True, exist_ok=True)
    progress = lambda event: print(canonical(event), flush=True)
    cache = VerifiedFileCache(args.workspace / "cache", progress=progress)
    restoration = RestorationIndex(args.workspace / "restoration.sqlite3")
    resolver = None
    try:
        store = GitMetadataStore(args.repo, cache, revision=args.revision)
        audit_summary = restoration.ingest_audit(store, progress=progress)
        resolver = ExactArtifactResolver(store, restoration, allow_network=args.allow_network_restoration)
        store.restoration_resolver = resolver
        if args.command == "restore":
            result = resolver.resolve(path=args.source_path, sha256=args.sha256, size_bytes=args.size_bytes)
            print(canonical({"restored_path": str(result)}))
        else:
            catalog = ActiveCatalog(store)
            if args.command == "catalog":
                import itertools
                if args.limit < 1:
                    parser.error("--limit must be positive")
                for record in itertools.islice(catalog.iter_records(args.name), args.limit):
                    print(canonical(record))
            else:
                counts = build_catalog_index(catalog, args.workspace / "catalog.sqlite3", names=args.catalog, progress=progress)
                atomic_json(args.workspace / "input_inventory.json", {"version": VERSION, "evidence_revision": args.revision, "snapshot": catalog.manifest["snapshot"], "catalogs": counts, "restoration": audit_summary, "master_constructed": False})
                print(canonical({"catalogs": counts, "restoration": audit_summary}))
    finally:
        if resolver is not None:
            resolver.close()
        restoration.close()
        cache.close()


if __name__ == "__main__":
    main()

