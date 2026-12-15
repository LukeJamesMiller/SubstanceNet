"""Reconcile frozen joint-demographic partitions without rereading payloads."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
ROOT = 'snapshots/first-2025-12/row_02/'
RECIPE = 'collectors/derive_joint_demographics.py'
STEP = 25000


def inventory(repo):
    def read(path):
        return subprocess.check_output(['git', '-C', str(repo), 'show', f'{REV}:{path}'])

    manifest = json.loads(read(ROOT + 'manifest.json'))
    files = manifest['files']

    def registered(name):
        payload = read(ROOT + name)
        if hashlib.sha256(payload).hexdigest() != files[name]:
            raise ValueError(f'Frozen metadata digest mismatch: {name}')
        return json.loads(payload)

    recipe = dict(path=RECIPE, revision=REV, sha256=hashlib.sha256(read(RECIPE)).hexdigest(),
                  role='saved transformation implementation; not an execution digest')
    for issues_name in sorted(n for n in files if n.endswith('-issues.json')):
        stem = issues_name.removesuffix('-issues.json')
        prefix = stem + '-from-'
        chunks = {n for n in files if n.startswith(prefix) and n.endswith('.tsv.gz')}
        if not chunks:
            continue
        issues = registered(issues_name)
        definitions_name = stem + '-definitions.json'
        definitions = registered(definitions_name)
        sidecars = [n for n in files if n.startswith(stem + '.') and n.endswith('.sidecar.json')]
        if len(sidecars) != 1:
            raise ValueError(f'Ambiguous original receipt: {stem}')
        original = registered(sidecars[0])
        name, digest = original['file_name'], original['sha256']
        if len({digest, issues['source_sha256'], definitions['source_sha256'],
                manifest['split_originals'].get(name, files.get(name))}) != 1:
            raise ValueError(f'Original identity mismatch: {name}')
        parts = original.get('ordered_parts', [])
        if parts:
            if (sum(p['file_bytes'] for p in parts) != original['file_bytes']
                    or len({p['file_name'] for p in parts}) != len(parts)
                    or any(files[p['file_name']] != p['sha256'] for p in parts)):
                raise ValueError(f'Original part receipt mismatch: {name}')
        fields = definitions['fields']
        keys = ['SUMLEV', 'STATE', 'COUNTY', 'STNAME', 'CTYNAME', 'YEAR', 'AGEGRP']
        count = issues['records']
        width = len(fields) - len(keys)
        if (fields[:len(keys)] != keys or len(set(fields)) != len(fields)
                or width <= 0 or issues['measures'] != count * width):
            raise ValueError(f'Invalid field map: {name}')
        ranges = {f'{prefix}{start:07d}.tsv.gz': (start, min(start + STEP - 1, count))
                  for start in range(1, count + 1, STEP)}
        if chunks != ranges.keys():
            raise ValueError(f'Partition set mismatch: {name}')
        for chunk, (start, end) in ranges.items():
            yield dict(partition_path=ROOT + chunk, partition_sha256=files[chunk],
                       original_path=ROOT + name, original_sha256=digest,
                       original_size=original['file_bytes'], ordered_parts=parts,
                       original_logical_record_range=[start, end], expected_rows=(end-start+1)*width,
                       native_fields=fields, context_fields=keys, measure_fields=fields[len(keys):],
                       evidence={ROOT + n: files[n] for n in (issues_name, definitions_name, sidecars[0])},
                       recipe=recipe)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    tmp = args.output.with_suffix('.tmp')
    count = 0
    with tmp.open('w', encoding='utf8') as stream:
        for record in inventory(args.repo):
            stream.write(json.dumps(record, sort_keys=True) + '\n')
            count += 1
    tmp.replace(args.output)
    print(json.dumps({'partition_receipts': count}))
