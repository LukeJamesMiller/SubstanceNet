"""Bind staged LEHD lineage to exact frozen external-original receipts."""
import collections
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

from substancenet_master_catalog import atomic_json

REVISION = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
MANIFEST = 'snapshots/first-2025-12/row_56/manifest.json'


def build(work):
    receipts = json.loads(subprocess.check_output(['git', 'show', REVISION + ':' + MANIFEST]))['external_originals']
    bindings = {}
    issues = {}
    with sqlite3.connect(work / 'inputs/catalog.sqlite3') as cat:
        for line in (work / 'lehd-wide-bindings.jsonl').open():
            row = json.loads(line)
            asset = row['input_asset_id']
            if asset in bindings or asset in issues:
                continue
            matches = cat.execute("SELECT payload FROM records WHERE catalog='assets' AND identity=?", (asset,)).fetchall()
            if len(matches) != 1:
                issues[asset] = 'Asset identity missing or ambiguous'
                continue
            original = json.loads(matches[0][0])
            receipt = receipts.get(original['path'], {})
            if (receipt.get('sha256') != row['input_sha256'] or
                original.get('sha256') != row['input_sha256'] or
                receipt.get('file_bytes') != original.get('size_bytes') or
                receipt.get('asset_url') not in original['locations'] or
                type(receipt.get('release_asset_id')) is not int):
                issues[asset] = 'Pinned receipt does not match original catalog binding'
                continue
            bindings[asset] = dict(sha256=receipt['sha256'], size_bytes=receipt['file_bytes'],
                                   url=receipt['asset_url'], release_asset_id=receipt['release_asset_id'],
                                   state='external_receipt_bound')
    summary = dict(originals_bound=len(bindings), issues=len(issues),
                   original_bytes=sum(x['size_bytes'] for x in bindings.values()))
    atomic_json(work / 'lehd-original-links.json', dict(input_revision=REVISION, manifest=MANIFEST,
                bindings=bindings, issues=issues, summary=summary, packaged=False))
    progress = json.loads((work / 'progress.json').read_text())
    progress['lehd_original_links'] = summary
    atomic_json(work / 'progress.json', progress)
    print(summary, collections.Counter(issues.values()))


if __name__ == '__main__':
    build(Path(sys.argv[1]))
