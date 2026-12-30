"""Verify that a saved input or active reader protects only the parts it uses."""
from contextlib import closing
import sqlite3
import unittest
from unittest.mock import patch

import test_transport_release as fixtures
import transport_release


class PartReferences(unittest.TestCase):
    setUp = fixtures.TransportRelease.setUp
    store = fixtures.TransportRelease.store
    reference = fixtures.TransportRelease.reference
    invoke = fixtures.TransportRelease.invoke

    def save(self, path, info):
        with closing(sqlite3.connect(self.registry)) as registry, registry:
            registry.execute('INSERT INTO materializations VALUES (?,?,?,?)',
                             (path.name, str(path), fixtures.encoded(info), 'TABLE.json'))

    def check_release(self, *kept):
        report = self.invoke(apply=True)
        self.assertEqual(report['protected_parts'], len(kept))
        self.assertEqual(report['removed_parts'], len(self.parts) - len(kept))
        self.assertEqual({p for p in self.parts if p.exists()}, set(kept))
        for path in (*kept, *self.archives, self.unrelated):
            self.assertEqual(path.read_bytes(), self.originals[path])

    def test_mixed_dependencies_across_years(self):
        direct, moved, exact, partial, linked, artifact, reader, free = self.parts
        other = fixtures.identity(self.unrelated)
        self.save(direct, other)
        self.save(self.home / 'old-cache' / moved.name, other)
        self.save(self.home / 'missing', fixtures.identity(exact))
        info = fixtures.identity(partial)
        self.save(self.home / 'unknown', dict(device=info['device'], inode=info['inode']))
        alias = self.home / 'current'
        alias.symlink_to(linked)
        self.save(alias, other)
        with closing(sqlite3.connect(self.registry)) as registry, registry:
            registry.execute('INSERT INTO artifacts VALUES (?,?,?)', ('a', artifact.name, '{}'))
            registry.execute('INSERT INTO artifacts VALUES (?,?,?)', ('b', artifact.name, '{}'))
        with reader.open('rb'):
            self.assertEqual(self.invoke()['protected_parts'], 7)
            self.assertTrue(all(path.exists() for path in self.parts))
            self.check_release(direct, moved, exact, partial, linked, artifact, reader)
        self.assertFalse(free.exists())

    def test_stale_inode_from_different_input(self):
        for part, path in zip(self.parts, [self.home / 'gone', self.unrelated]):
            old = fixtures.identity(part)
            old.update(size=17, ctime_ns=10, mtime_ns=9)
            self.save(path, old)
        self.check_release()

    def test_uncertain_inode_and_reader_closed_during_check(self):
        same_size, same_time, missing_time, reader = self.parts[:4]
        self.save(self.home / 'a', dict(fixtures.identity(same_size), ctime_ns=10, mtime_ns=9))
        self.save(self.home / 'b', dict(fixtures.identity(same_time), size=17, ctime_ns=10))
        old = dict(fixtures.identity(missing_time), size=17, mtime_ns=9)
        del old['ctime_ns']
        self.save(self.home / 'c', old)
        verify = transport_release._verify
        with reader.open('rb') as handle:
            def close_reader(*args, **kwargs):
                handle.close()
                verify(*args, **kwargs)
            with patch.object(transport_release, '_verify', close_reader):
                self.check_release(same_size, same_time, missing_time, reader)
            self.assertTrue(handle.closed)

    def test_all_protected(self):
        for part in self.parts:
            self.save(part, fixtures.identity(part))
        with patch.object(transport_release, '_verify') as verify:
            self.check_release(*self.parts)
            verify.assert_not_called()

    def test_new_reference_during_verification(self):
        part = self.parts[-1]
        verify = transport_release._verify
        saved = False

        def register(*args, **kwargs):
            nonlocal saved
            verify(*args, **kwargs)
            if not saved:
                self.save(part, fixtures.identity(part))
                saved = True

        with patch.object(transport_release, '_verify', register):
            self.check_release(part)


if __name__ == '__main__':
    unittest.main()
