"""Bind staged LEHD wide parts to Q-024 external originals and frozen evidence."""
import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

from substancenet_master_catalog import atomic_json

REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
RESEARCH = 'access_test/row_56/research_20261203T022819Z-35c5d659_f745f545cc0e/'


def build(work):
    root = work / 'lehd-portable'
    inventory = json.loads((root / 'inventory.json').read_text())['files']
    links = json.loads((work / 'lehd-original-links.json').read_text())
    if links['input_revision'] != REV or links['issues']:
        raise ValueError('Unresolved original links')
    evidence = {}

    def retain(name, expected=None):
        if name not in evidence:
            data = subprocess.check_output(['git', 'show', f'{REV}:{name}'])
            digest = hashlib.sha256(data).hexdigest()
            if expected and digest != expected:
                raise ValueError(f'Evidence mismatch: {name}')
            path = Path('evidence') / name
            dst = root / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                tmp = dst.with_name(dst.name + '.partial')
                tmp.write_bytes(data)
                tmp.replace(dst)
            elif dst.read_bytes() != data:
                raise ValueError(f'Conflicting staged evidence: {name}')
            evidence[name] = dict(path=path.as_posix(), size_bytes=len(data), sha256=digest)
        result = evidence[name]
        if expected and expected != result['sha256']:
            raise ValueError(f'Conflicting evidence hash: {name}')
        return result['path']

    notices = [retain(RESEARCH + 'evidence/lodes-tech.response'),
               retain(RESEARCH + 'lodes-tech-extract.txt')]
    parts = []
    originals = {}
    with sqlite3.connect((work / 'lehd-wide-offsets.sqlite3').as_uri() + '?mode=ro', uri=True) as db:
        for part in inventory:
            row = db.execute('SELECT binding FROM offsets WHERE table_id=?', (part['table_id'],)).fetchone()
            binding = json.loads(row[0])
            for key in ('asset_id', 'records', 'sha256', 'size_bytes'):
                if part[key] != binding[key]:
                    raise ValueError(f'Conflicting staged part {part["table_id"]}: {key}')
            asset = binding['input_asset_id']
            link = links['bindings'][asset]
            if link['state'] != 'external_receipt_bound' or link['sha256'] != binding['input_sha256']:
                raise ValueError(f'Conflicting original link: {asset}')
            originals[asset] = {key: link[key] for key in ('release_asset_id', 'url', 'sha256', 'size_bytes')}
            for key in ('recipe', 'receipt'):
                binding[key] = retain(binding[key], binding[key + '_sha256'])
            parts.append(binding | {'path': part['path']})
        if len({p['table_id'] for p in parts}) != len(parts) or len(parts) != db.execute('SELECT count(*) FROM offsets').fetchone()[0]:
            raise ValueError('Incomplete or duplicate part inventory')
    atomic_json(root / 'bindings.json', dict(state='staged', input_revision=REV, source_row=56,
                source_ruling='Q-024', source_notices=notices, evidence=list(evidence.values()),
                parts=parts, external_originals=originals))
    counts = dict(parts=len(parts), external_originals=len(originals), frozen_evidence_files=len(evidence))
    progress = json.loads((work / 'progress.json').read_text())
    progress['lehd_wide_bundle'] = counts
    atomic_json(work / 'progress.json', progress)
    with (work / 'work-journal.txt').open('a') as journal:
        journal.write(f'\nLEHD staged wide bundle: {counts}; Q-024 external receipt joins and frozen evidence, not release adoption.\n')
    print(counts)


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve())
