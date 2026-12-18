"""Exercise ACS transport cleanup against temporary cache files and SQLite indexes."""
from contextlib import closing
import fcntl
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import transport_release


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(path):
    info = path.stat()
    return dict(device=info.st_dev, inode=info.st_ino, size=info.st_size,
                mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


class TransportRelease(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.work = self.home / 'volume/parquet-master/task'
        runtime = self.home / '.substancenet-runtime'
        self.task = runtime / 'state/parquet-master/task'
        (self.task / 'next-agent').mkdir(parents=True)
        self.marker = self.task.parent / 'stop.json'
        self.marker.write_text('{"action":"stop"}')
        self.root = runtime / ('master-cache-' + digest(str(self.work).encode())[:20])
        self.root.mkdir()
        self.cache = self.work / 'inputs/cache'
        (self.cache / 'objects').mkdir(parents=True)
        (self.cache / 'locks').mkdir()
        self.db = sqlite3.connect(self.cache / 'cache.sqlite3')
        self.addCleanup(self.db.close)
        self.db.execute('''CREATE TABLE cache (
            key TEXT PRIMARY KEY, path TEXT, identity TEXT, sha256 TEXT, size_bytes INTEGER)''')
        self.routes, self.parts, self.archives = [], [], []
        self.originals = {}
        for year in (2017, 2018):
            data = b''
            parts = []
            for index in range(4):
                content = f'ACS-{year}-{index}'.encode() * (512 + index)
                part = self.store(content)
                self.parts.append(part)
                parts.append(dict(sha256=part.name, size=len(content), offset=len(data)))
                data += content
            archive = self.store(data)
            self.archives.append(archive)
            self.routes.append(dict(year=year, sha256=archive.name, size=len(data), parts=parts))
        self.unrelated = self.store(b'active ACS 2016 input')
        self.registry = self.work / 'row-47-acs-native-sequence-batch/provenance.sqlite'
        self.registry.parent.mkdir()
        with closing(sqlite3.connect(self.registry)) as registry, registry:
            registry.executescript('''
                CREATE TABLE materializations (
                    request_fingerprint TEXT PRIMARY KEY, input_path TEXT NOT NULL,
                    stat_json TEXT NOT NULL, table_manifest TEXT NOT NULL);
                CREATE TABLE artifacts (
                    artifact_id TEXT NOT NULL, sha256 TEXT NOT NULL, metadata_json TEXT NOT NULL,
                    PRIMARY KEY(artifact_id,sha256));
            ''')
            for archive in self.archives:
                self.reference(registry, archive, archive)

    def store(self, data):
        path = self.root / digest(data)
        path.write_bytes(data)
        self.originals[path] = data
        with self.db:
            self.db.execute('INSERT INTO cache VALUES (?,?,?,?,?)', (
                'artifact:' + path.name, str(path), encoded(identity(path)), path.name, len(data)))
        return path

    def reference(self, registry, path, source):
        registry.execute('INSERT INTO materializations VALUES (?,?,?,?)',
                         (digest(str(path).encode()), str(path), encoded(identity(source)), 'TABLE.json'))

    def update(self, item, **fields):
        with self.db:
            for field, value in fields.items():
                self.db.execute(f'UPDATE cache SET {field}=? WHERE key=?',
                                (value, 'artifact:' + item.name))

    def invoke(self, apply=False):
        report = transport_release.release(self.home, self.work, self.task, self.routes,
                                           self.marker, apply=apply)
        json.dumps(report, allow_nan=False)
        return report

    def protected(self, *paths):
        """A disputed object must survive both a refusal and a partial safe release."""
        kept = (*paths, *self.archives, self.unrelated)
        snapshot = {p: (p.read_bytes(), p.is_symlink(), identity(p)) for p in kept}
        try:
            self.invoke(apply=True)
        except (OSError, ValueError, RuntimeError, sqlite3.Error):
            pass
        for path, saved in snapshot.items():
            self.assertEqual((path.read_bytes(), path.is_symlink(), identity(path)), saved)

    def test_preview_apply_and_repeat(self):
        receipts = list(self.db.execute('SELECT * FROM cache ORDER BY key'))
        allocated = sum(path.stat().st_blocks * 512 for path in self.parts)
        report = self.invoke()
        self.assertEqual(report['candidate_parts'], 8)
        self.assertEqual((report['removed_parts'], report['released_allocated_bytes']), (0, 0))
        for path, data in self.originals.items():
            self.assertEqual(path.read_bytes(), data)
        report = self.invoke(apply=True)
        self.assertEqual((report['removed_parts'], report['released_allocated_bytes']), (8, allocated))
        self.assertFalse(any(path.exists() for path in self.parts))
        self.assertEqual(receipts, list(self.db.execute('SELECT * FROM cache ORDER BY key')))
        for path in (*self.archives, self.unrelated):
            self.assertEqual(path.read_bytes(), self.originals[path])
        for route in self.routes:
            content = (self.root / route['sha256']).read_bytes()
            for part in route['parts']:
                start = part['offset']
                self.assertEqual(digest(content[start:start + part['size']]), part['sha256'])
        report = self.invoke(apply=True)
        self.assertEqual((report['candidate_parts'], report['removed_parts'],
                          report['released_allocated_bytes']), (0, 0, 0))

    def test_resume_after_missing_parts(self):
        self.parts[0].unlink()
        self.parts[5].unlink()
        report = self.invoke(apply=True)
        self.assertEqual(report['removed_parts'], 6)
        self.assertFalse(any(path.exists() for path in self.parts))
        for path in self.archives:
            self.assertEqual(path.read_bytes(), self.originals[path])

    def test_stop_marker_required(self):
        self.marker.unlink()
        self.protected(*self.parts)

    def test_changed_archive_even_with_current_stat_receipt(self):
        archive = self.archives[0]
        with archive.open('r+b') as stream:
            stream.write(b'!')
        self.update(archive, identity=encoded(identity(archive)))
        self.protected(*self.parts[:4])

    def test_changed_part_even_with_current_stat_receipt(self):
        part = self.parts[3]
        with part.open('r+b') as stream:
            stream.write(b'!')
        self.update(part, identity=encoded(identity(part)))
        self.protected(part)

    def test_truncated_archive(self):
        archive = self.archives[1]
        archive.write_bytes(self.originals[archive][:-1])
        self.protected(*self.parts[4:])

    def test_valid_whole_archive_but_wrong_range_order(self):
        route = self.routes[0]
        route['parts'] = list(reversed(route['parts']))
        offset = 0
        for part in route['parts']:
            part['offset'] = offset
            offset += part['size']
        self.protected(*self.parts[:4])

    def test_changed_part_inode(self):
        path = self.parts[0]
        moved = path.with_suffix('.original')
        path.rename(moved)
        path.write_bytes(self.originals[path])
        self.protected(path, moved)

    def test_stale_cache_metadata(self):
        self.update(self.parts[0], identity=encoded(dict(identity(self.parts[0]), inode=-1)))
        self.protected(self.parts[0])

    def test_wrong_digest_in_cache_metadata(self):
        self.update(self.parts[1], sha256='0' * 64)
        self.protected(self.parts[1])

    def test_wrong_size_in_cache_metadata(self):
        self.update(self.parts[2], size_bytes=11)
        self.protected(self.parts[2])

    def test_moved_cache_record(self):
        self.update(self.parts[3], path=str(self.home / 'other'))
        self.protected(self.parts[3])

    def test_hardlink_with_updated_stat_receipt(self):
        part = self.parts[0]
        shared = self.home / 'shared'
        shared.hardlink_to(part)
        self.update(part, identity=encoded(identity(part)))
        self.protected(part, shared)

    def test_symlink_with_updated_stat_receipt(self):
        linked = self.parts[1]
        target = self.home / 'other'
        linked.rename(target)
        linked.symlink_to(target)
        self.update(linked, identity=encoded(identity(linked)))
        self.protected(linked, target)

    def test_relocation_alias(self):
        part = self.parts[5]
        alias = self.cache / 'objects' / part.name
        alias.symlink_to(part)
        self.protected(part, alias)

    def test_relocation_receipt(self):
        part = self.parts[5]
        record = self.root / 'relocations' / (part.name + '.json')
        record.parent.mkdir()
        record.write_text(encoded(dict(destination=str(part), state='relocated')))
        self.protected(part, record)

    def test_shared_cache_key(self):
        path = self.parts[0]
        with self.db:
            self.db.execute('INSERT INTO cache VALUES (?,?,?,?,?)', (
                'another-key', str(path), encoded(identity(path)), path.name, path.stat().st_size))
        self.protected(path)

    def test_open_reader(self):
        with self.parts[1].open('rb'):
            self.protected(self.parts[1])

    def test_active_cache_lock(self):
        path = self.parts[4]
        with (self.cache / 'locks' / (path.name + '.lock')).open('a+') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.protected(path)

    def test_materialization_by_path(self):
        with closing(sqlite3.connect(self.registry)) as registry, registry:
            self.reference(registry, self.parts[0], self.archives[0])
        self.protected(self.parts[0])

    def test_materialization_by_inode_with_aliased_path(self):
        with closing(sqlite3.connect(self.registry)) as registry, registry:
            self.reference(registry, self.home / 'aliased-input', self.parts[1])
        self.protected(self.parts[1])

    def test_artifact_reference_in_secondary_output(self):
        part = self.parts[2]
        with closing(sqlite3.connect(self.registry)) as registry, registry:
            registry.execute('INSERT INTO artifacts VALUES (?,?,?)', ('old', part.name, '{}'))
        directory = self.work / 'private-staging/home-output/other-batch'
        directory.mkdir(parents=True)
        self.registry.rename(directory / self.registry.name)
        self.protected(part)

    def test_new_reader_before_final_check(self):
        original = transport_release._verify
        def inspect(*args):
            original(*args)
            reader = self.parts[-1].open('rb')
            self.addCleanup(reader.close)
        with patch.object(transport_release, '_verify', inspect):
            self.protected(self.parts[-1])

    def test_stop_withdrawn_after_verification(self):
        original = transport_release._write
        def withdraw(*args):
            original(*args)
            self.marker.unlink(missing_ok=True)
        with patch.object(transport_release, '_write', withdraw):
            self.protected(*self.parts)

    def test_unwritable_receipt_leaves_all_parts(self):
        with patch.object(transport_release, '_write', side_effect=OSError('No space')):
            self.protected(*self.parts)


if __name__ == '__main__':
    unittest.main()
