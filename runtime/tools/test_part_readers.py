"""Exercise ACS reader protection with Linux file leases and restricted procfs."""
from contextlib import ExitStack
import errno
import fcntl
import os
from pathlib import Path
import signal
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_transport_release as fixtures
import transport_release


def restricted_proc():
    real_stat = Path.stat

    def stat(path, *args, **kwargs):
        if path.is_relative_to('/proc') and path.parent.name == 'fd':
            raise PermissionError(errno.EACCES, 'Permission denied', str(path))
        return real_stat(path, *args, **kwargs)

    return patch.object(Path, 'stat', stat)


class PartReaders(unittest.TestCase):
    setUp = fixtures.TransportRelease.setUp
    store = fixtures.TransportRelease.store
    reference = fixtures.TransportRelease.reference
    invoke = fixtures.TransportRelease.invoke
    protected = fixtures.TransportRelease.protected

    def test_unreadable_process_descriptors(self):
        with restricted_proc():
            self.assertEqual(self.invoke()['protected_parts'], 0)
            self.assertTrue(all(p.exists() for p in self.parts))
            self.assertEqual(self.invoke(apply=True)['removed_parts'], 8)
        self.assertFalse(any(p.exists() for p in self.parts))

    def check_one_reader(self, part):
        report = self.invoke(apply=True)
        self.assertEqual((report['protected_parts'], report['removed_parts']), (1, 7))
        self.assertEqual([p for p in self.parts if p.exists()], [part])
        for path in (part, *self.archives, self.unrelated):
            self.assertEqual(path.read_bytes(), self.originals[path])

    def test_only_child_holds_descriptor(self):
        part = self.parts[5]
        with part.open('rb') as reader:
            child = subprocess.Popen([sys.executable, '-IBc', 'import sys\nsys.stdin.buffer.read(1)'],
                                     stdin=subprocess.PIPE, pass_fds=(reader.fileno(),))
        with child, restricted_proc():
            self.assertIsNone(child.poll())
            self.assertEqual(self.invoke()['protected_parts'], 1)
            self.check_one_reader(part)
        self.assertEqual(child.returncode, 0)
        self.assertEqual(self.invoke(apply=True)['removed_parts'], 1)

    def test_unsupported_lease_preserves_all_parts(self):
        actual = fcntl.fcntl
        attempts = []

        def unsupported(fd, cmd, *args):
            if cmd == fcntl.F_SETLEASE and args == (fcntl.F_WRLCK,):
                attempts.append(cmd)
                raise OSError(errno.EOPNOTSUPP, 'File leases unavailable')
            return actual(fd, cmd, *args)

        with patch.object(fcntl, 'fcntl', unsupported):
            self.protected(*self.parts)
        self.assertTrue(attempts)

    def test_reader_arrives_after_last_archive_check(self):
        verify = transport_release._verify
        part = self.parts[0]
        with ExitStack() as stack:
            def late_reader(cache, route, *args, **kwargs):
                verify(cache, route, *args, **kwargs)
                if route['year'] == self.routes[-1]['year']:
                    stack.enter_context(part.open('rb'))

            with patch.object(transport_release, '_verify', late_reader), restricted_proc():
                self.check_one_reader(part)

    def test_reader_requests_access_during_final_lease(self):
        part = self.parts[3]
        target = part.stat()
        actual = fcntl.fcntl
        checks = 0
        signals = []

        def handler(signum, frame):
            signals.append(signum)

        def request_access(fd, cmd, *args):
            nonlocal checks
            if cmd == fcntl.F_GETLEASE and os.path.samestat(os.fstat(fd), target):
                checks += 1
                if checks == 3:
                    with self.assertRaises(BlockingIOError):
                        os.close(os.open(part, os.O_RDONLY | os.O_NONBLOCK))
            return actual(fd, cmd, *args)

        prior = signal.signal(signal.SIGIO, handler)
        self.addCleanup(signal.signal, signal.SIGIO, prior)
        with patch.object(fcntl, 'fcntl', request_access):
            self.check_one_reader(part)
        self.assertEqual(checks, 3)
        self.assertEqual(signals, [])
        self.assertIs(signal.getsignal(signal.SIGIO), handler)


if __name__ == '__main__':
    unittest.main()
