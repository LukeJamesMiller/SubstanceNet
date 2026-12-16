"""Small durable JSON records; no replacement for the production job ledger."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile


def now():
    return datetime.now(timezone.utc).isoformat()


def key(value):
    return hashlib.sha256(str(value).encode()).hexdigest()[:32]


def read(path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding='utf8'))


def write(path, value):
    """Durable replace, including the directory entry. Private by default."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, temporary = tempfile.mkstemp(prefix='.checkpoint-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        parent = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(parent)
        finally:
            os.close(parent)
    finally:
        Path(temporary).unlink(missing_ok=True)


def process_identity(pid):
    """Linux PID plus kernel start time; PID alone is not a process identity."""
    try:
        fields = Path(f'/proc/{int(pid)}/stat').read_text().rsplit(')', 1)[1].split()
        if fields[0] in ('Z', 'X'):
            return None
        return fields[19]
    except (OSError, ValueError, IndexError, TypeError):
        return None


def same_process(record):
    return bool(record and record.get('start_identity') and
                process_identity(record.get('pid')) == record['start_identity'])


def clipped(text, characters=1200):
    return str(text or '')[:characters]
