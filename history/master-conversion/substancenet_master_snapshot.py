"""Serialize one explicitly reviewed source batch of exact originals as a streaming TAR."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import tarfile
import tempfile


class HashStream:
    def __init__(self, stream):
        self.stream = stream
        self.hash = hashlib.sha256()

    def read(self, size):
        data = self.stream.read(size)
        self.hash.update(data)
        return data

    def write(self, data):
        size = self.stream.write(data)
        if size != len(data):
            raise OSError('Short package write')
        self.hash.update(data)
        return size


def build(plan, target):
    """The plan is private; receipt contains only explicitly selected public metadata."""
    if target.exists() or not plan['members']:
        raise ValueError('Target must be absent and package nonempty')
    seen = set()
    directories = set()
    entries = []
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        pending = Path(tmp.name)
        try:
            output = HashStream(tmp)
            with tarfile.open(fileobj=output, mode='w|', format=tarfile.PAX_FORMAT) as archive:
                for member in plan['members']:
                    name = member['member_path']
                    path = PurePosixPath(name)
                    if (not name or path.is_absolute() or path.as_posix() != name or
                            any(p in ('.', '..') for p in name.split('/')) or
                            '\\' in name or any(ord(c) < 32 for c in name) or name in seen):
                        raise ValueError(f'Unsafe or duplicate member name: {name!r}')
                    parents = {str(parent) for parent in path.parents}
                    if parents & seen or name in directories:
                        raise ValueError(f'File/directory conflict: {name!r}')
                    directories.update(parents)
                    seen.add(name)
                    if member['access'] != 'approved_public':
                        raise ValueError('Only reviewed public members may enter this archive')
                    info = tarfile.TarInfo(name)
                    info.size = member['size_bytes']
                    with Path(member['local_path']).open('rb') as raw:
                        if os.fstat(raw.fileno()).st_size != info.size:
                            raise ValueError(f'Input size mismatch: {name!r}')
                        source = HashStream(raw)
                        archive.addfile(info, source)
                        if raw.read(1) or source.hash.hexdigest() != member['sha256']:
                            raise ValueError(f'Input digest mismatch: {name!r}')
                    entries.append({key: member[key] for key in (
                        'member_path', 'artifact_id', 'object_id', 'size_bytes', 'sha256',
                        'source_occurrences', 'logical_parent', 'part_index')})
            tmp.flush()
            os.fsync(tmp.fileno())
            receipt = dict(package_id=plan['package_id'], format='tar', path=target.name,
                           sha256=output.hash.hexdigest(), size_bytes=tmp.tell(), members=entries)
            os.link(pending, target)
            return receipt
        finally:
            pending.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    print(json.dumps(build(json.loads(args.plan.read_text()), args.target)))
