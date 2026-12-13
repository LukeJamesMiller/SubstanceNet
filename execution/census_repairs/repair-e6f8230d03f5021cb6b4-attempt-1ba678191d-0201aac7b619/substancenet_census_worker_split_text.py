"""Bounded sequential access to a registered split delimited original."""
import io
from pathlib import PurePosixPath, Path


def locate(target, descriptor, document, assets, cancelled):
    parts = document.get('ordered_parts')
    if not parts or not target or target.get('format') not in {'csv', 'tsv', 'txt'}:
        return None
    paths, seen = [], set()
    total = 0
    for entry in parts:
        if cancelled and cancelled():
            raise InterruptedError('split original lookup cancelled')
        name = entry.get('file_name')
        if not isinstance(name, str) or PurePosixPath(name).name != name or name in seen:
            return None
        seen.add(name)
        part = assets.get(str(PurePosixPath(descriptor['path']).parent / name))
        if not part or not part.get('local_path') or not part.get('sha256') or part['sha256'] != entry.get('sha256'):
            return None
        path = Path(part['local_path'])
        try:
            stat = path.stat()
        except FileNotFoundError:
            return None
        if stat.st_size != entry.get('file_bytes'):
            return None
        total += stat.st_size
        paths.append((str(path), stat.st_size, stat.st_mtime_ns, part['sha256']))
    return paths if total == target.get('size_bytes') else None


class SplitStream(io.RawIOBase):
    def __init__(self, parts):
        self.parts = iter(parts)
        self.current = None

    def readable(self):
        return True

    def readinto(self, buffer):
        if not buffer:
            return 0
        while True:
            if self.current is None:
                part = next(self.parts, None)
                if part is None:
                    return 0
                self.current = open(part[0], 'rb', buffering=0)
            count = self.current.readinto(buffer)
            if count:
                return count
            self.current.close()
            self.current = None

    def close(self):
        if self.current is not None:
            self.current.close()
        super().close()
