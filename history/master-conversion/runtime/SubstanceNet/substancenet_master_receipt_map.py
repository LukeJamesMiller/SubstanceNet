"""Refresh only changed conversion receipts in the existing source-map snapshot.

The coordinator owns the journal. Persistent SQLite triggers record affected
table IDs in the same transaction as a job change, including changes made
before a crash. The JSON file remains the single exported index. Each entry
points to the immutable TABLE.json containing its source and row convention.
"""
import json
import os
from pathlib import Path
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone


FILE = 'conversion-source-map.json'
SCHEMA = 'substancenet-conversion-source-map-v1'
SCOPE = ('Existing canonical table receipts; upstream lineage and release '
         'eligibility are recorded in sibling TABLE manifests')
CANDIDATE = """state='validated' AND family NOT GLOB '*-private-pilot'
               AND family NOT GLOB '*-private-unresolved'"""
PREFIX = b'{"table_id":'


@contextmanager
def _transaction(db):
    # SAVEPOINT also works when the caller has a pending transaction.
    db.execute('SAVEPOINT receipt_map')
    try:
        yield
    except BaseException:
        db.execute('ROLLBACK TO receipt_map')
        raise
    finally:
        db.execute('RELEASE receipt_map')


def open_map(connection, work, receipt_root):
    """Install change tracking once. Call finish() once after all dispatches."""
    with _transaction(connection):
        connection.execute("""CREATE TABLE IF NOT EXISTS receipt_map_dirty (
            task_id TEXT PRIMARY KEY) WITHOUT ROWID""")
        connection.execute("""CREATE TABLE IF NOT EXISTS receipt_map_snapshot (
            id INTEGER PRIMARY KEY CHECK(id=1), signature TEXT, entries INTEGER)""")
        # The coordinator uses INSERT OR REPLACE. SQLite can omit the implicit
        # delete trigger, so look up the outgoing state BEFORE replacement.
        connection.execute("""CREATE TRIGGER IF NOT EXISTS receipt_map_insert BEFORE INSERT ON jobs
            WHEN NEW.state='validated' OR EXISTS(
                SELECT 1 FROM jobs WHERE family=NEW.family AND task_id=NEW.task_id AND state='validated')
            BEGIN INSERT OR IGNORE INTO receipt_map_dirty VALUES (NEW.task_id); END""")
        connection.execute("""CREATE TRIGGER IF NOT EXISTS receipt_map_update AFTER UPDATE ON jobs
            WHEN NEW.state='validated' OR OLD.state='validated'
            BEGIN
                INSERT OR IGNORE INTO receipt_map_dirty VALUES (OLD.task_id);
                INSERT OR IGNORE INTO receipt_map_dirty VALUES (NEW.task_id);
            END""")
        connection.execute("""CREATE TRIGGER IF NOT EXISTS receipt_map_delete AFTER DELETE ON jobs
            WHEN OLD.state='validated'
            BEGIN INSERT OR IGNORE INTO receipt_map_dirty VALUES (OLD.task_id); END""")
    return ReceiptMap(connection, Path(work).resolve(), receipt_root)


def _encode(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(',', ':')).encode('ascii')


def _identity(path):
    try:
        s = path.stat()
        return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    except FileNotFoundError:
        return None


def _snapshot_rows(path):
    # Old pretty-printed or externally modified exports take the rebuild path.
    # New snapshots keep one JSON object per line, sorted by table ID.
    decoder = json.JSONDecoder()
    with path.open('rb') as stream:
        if not stream.readline().endswith(b',"tables":[\n'):
            raise ValueError('Invalid source-map header')
        for line in stream:
            if line == b']}\n':
                return
            if not line.startswith(PREFIX):
                raise ValueError('Invalid source-map entry')
            task, _ = decoder.raw_decode(line.decode('ascii'), len(PREFIX))
            yield task, line.rstrip(b',\n')
        raise ValueError('Incomplete source-map snapshot')


class ReceiptMap:
    def __init__(self, connection, work, receipt_root):
        self.db = connection
        self.work = work
        self.path = work / FILE
        self.receipt_root = receipt_root

    def _signature(self):
        # Older receipts without output_root depend on private directory names.
        return repr((_identity(self.path), _identity(self.work / 'private-staging')))

    def _entry(self, task, roots):
        # Match the last assignment in the old ascending (updated_utc, family)
        # loop. A newer row without a manifest cannot mask a retained receipt.
        # Unary + on state keeps SQLite from scanning every validation using
        # jobs_state for its time ordering. Seek by task ID, then sort its jobs.
        for family, payload in self.db.execute(
                f"""SELECT family,payload FROM jobs WHERE task_id=? AND +{CANDIDATE}
                    ORDER BY updated_utc DESC, family DESC""", (task,)):
            receipt = json.loads(payload)
            if not receipt.get('manifest'):
                continue
            # _receipt_root depends only on the family and its optional
            # output_root. Resolve each path once within the coordinator lock.
            key = family, receipt.get('output_root')
            if key not in roots:
                root = self.receipt_root(self.work, family, receipt)
                roots[key] = str(root.relative_to(self.work))
            return _encode(dict(table_id=task, family=family,
                output_root=roots[key], manifest=receipt['manifest'],
                source_row=receipt.get('source_row'), source_occurrence_id=receipt.get('source_occurrence_id'),
                retained_source_reference=receipt.get('source_path'), record_namespace=receipt.get('record_namespace'),
                native_locator_convention=receipt.get('native_locator_convention'),
                row_mapping='TABLE.json: record_identity and descriptor.artifact',
                field_mapping='TABLE.json: descriptor.fields', adopted_from_family=receipt.get('adopted_from_family')))
        return None

    def _entries(self, rebuild, report):
        roots = {}
        query = (f'SELECT DISTINCT task_id FROM jobs WHERE {CANDIDATE} ORDER BY task_id' if rebuild
                 else 'SELECT task_id FROM receipt_map_dirty ORDER BY task_id')
        previous = iter(()) if rebuild else _snapshot_rows(self.path)
        old = next(previous, None)
        for (task,) in self.db.execute(query):
            while old and old[0] < task:
                yield old[1]
                old = next(previous, None)
            prior = None
            if old and old[0] == task:
                prior = old[1]
                old = next(previous, None)
            entry = self._entry(task, roots)
            report['refreshed_tasks'] += 1
            if entry != prior:
                report['changed_tasks'] += 1
            if entry is not None:
                yield entry
        if old:
            yield old[1]
        for _, entry in previous:
            yield entry

    def _publish(self, rebuild, report):
        header = dict(schema_version=SCHEMA, updated_utc=datetime.now(timezone.utc).isoformat(), scope=SCOPE)
        fd, name = tempfile.mkstemp(dir=self.work, prefix='.receipt-map-', suffix='.tmp')
        try:
            with os.fdopen(fd, 'wb') as out:
                out.write(_encode(header)[:-1] + b',"tables":[\n')
                for entry in self._entries(rebuild, report):
                    if report['tables']:
                        out.write(b',\n')
                    out.write(entry)
                    report['tables'] += 1
                if not rebuild and not report['changed_tasks']:
                    return
                if report['tables']:
                    out.write(b'\n')
                out.write(b']}\n')
                out.flush()
                os.fsync(out.fileno())
            os.replace(name, self.path)
            directory = os.open(self.work, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
            report['state'] = 'rebuilt' if rebuild else 'updated'
        finally:
            Path(name).unlink(missing_ok=True)

    def finish(self):
        """Publish a single atomic snapshot and acknowledge the same journal changes."""
        started = time.monotonic()
        if self.path.is_symlink():
            raise ValueError('Refusing a linked source-map snapshot')
        report = dict(state='unchanged', tables=0, refreshed_tasks=0, changed_tasks=0)
        with _transaction(self.db):
            prior = self.db.execute('SELECT signature,entries FROM receipt_map_snapshot WHERE id=1').fetchone()
            rebuild = not prior or not self.path.is_file() or prior[0] != self._signature()
            if rebuild or self.db.execute('SELECT 1 FROM receipt_map_dirty LIMIT 1').fetchone():
                self._publish(rebuild, report)
                # Interrupted publication leaves the dirty IDs in the journal.
                # A crash after rename changes the signature and forces recovery.
                self.db.execute('INSERT OR REPLACE INTO receipt_map_snapshot VALUES (1,?,?)',
                                (self._signature(), report['tables']))
                self.db.execute('DELETE FROM receipt_map_dirty')
            else:
                report['tables'] = prior[1]
        report['elapsed_seconds'] = round(time.monotonic() - started, 4)
        return report
