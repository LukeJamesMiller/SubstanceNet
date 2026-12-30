"""Resolve retained BLS originals using the collector's staged transfer receipts."""
import json
from pathlib import Path, PurePosixPath
import re


def originals(repository, snapshot, row):
    if row not in (34, 35):
        return {}
    try:
        return json.loads((repository / 'snapshots' / snapshot / f'row_{row:02d}' /
                           'manifest.json').read_text(encoding='utf-8')).get('external_originals', {})
    except FileNotFoundError:
        return {}


def link(repository, asset, entries, private=None):
    name = asset['path']
    entry = entries.get(name)
    if asset.get('local_path') or not asset.get('registered') or not asset.get('acquired') or not entry:
        return
    identifier = entry.get('drive_file_id', '')
    if not isinstance(identifier, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', identifier):
        return
    if not name or PurePosixPath(name).name != name or name in ('.', '..'):
        return
    digest, size = entry.get('sha256'), entry.get('file_bytes')
    if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest) or digest != asset.get('sha256') or size != asset.get('size_bytes'):
        return
    receipt_ref = f'collection_records/drive/transfers/{identifier}.json'
    try:
        receipt = json.loads((repository / receipt_ref).read_text(encoding='utf-8'))
        if any(receipt.get(key) != value for key, value in {
            'result': 'staged', 'drive_file_id': identifier, 'file_name': name,
            'sha256': digest, 'file_bytes': size,
        }.items()):
            return
        root = (private if private is not None else Path.home() / '.substancenet-drive').resolve()
        # The collector's private directory can link to its production-volume copy.
        path = (root / identifier / name).resolve()
        if path.name != name or path.parent.name != identifier or not path.is_file():
            return
        stat = path.stat()
        if stat.st_size != size:
            return
    except (OSError, ValueError):
        return
    location = str(path)
    asset.update(local_path=location, local_mtime_ns=stat.st_mtime_ns, size_evidence='Measured')
    asset.setdefault('locations', []).append(location)
    asset.setdefault('location_details', []).append({'path': location, 'kind': 'collector_staged_copy',
                                                      'size_bytes': size, 'evidence': [receipt_ref]})
    if receipt_ref not in asset.setdefault('evidence', []):
        asset['evidence'].append(receipt_ref)
    if name in ('la.period', 'la.seasonal'):
        asset['format'] = 'tsv'
