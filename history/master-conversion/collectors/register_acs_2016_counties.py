"""Register complete 2012–2016 ACS county sequence batches without re-reading the national tar."""
import argparse
import gzip
import json
from pathlib import Path
import re
import shutil

from parse_acs_2016_counties import ESTIMATES, GEOGRAPHY, TEMPLATE, PARSER_FILES, KINDS, artifact, digest, resume_pairs, screen

REPOSITORY = Path(__file__).resolve().parents[1]
MANIFEST = 'manifest.json'
ROW = 'row_47'
EDITION = '2012-2016'
PLAN = 'resume-plan.json'
DICTIONARY = 'template-dictionary.json.gz'
SEQUENCES = tuple(f'{number:04}' for number in range(1, 123))


def load(path):
    """Read a receipt from local storage."""
    return json.loads(path.read_bytes())


def save(path, document):
    """Replace a checked inventory with its incremental extension."""
    path.write_text(json.dumps(document, sort_keys=True, indent=2) + '\n')


def register(label, batches):
    """Preflight every candidate and source identity before copying new payloads."""
    root = REPOSITORY / 'snapshots' / label
    row = root / ROW
    snapshot = load(root / MANIFEST)
    manifest = load(row / MANIFEST)
    assert snapshot['snapshot'] == manifest['snapshot'] == label
    indexed = {name.removeprefix(ROW+'/'): checksum for name, checksum in snapshot['files'].items() if name.startswith(ROW+'/')}
    assert indexed.pop(MANIFEST) == digest(row / MANIFEST) and indexed == manifest['files']
    sources = {name: manifest['external_originals'][name] for name in (GEOGRAPHY, TEMPLATE)}
    sources[ESTIMATES] = load(row / (ESTIMATES + '.reassembly.json'))
    identity = {name: digest(REPOSITORY / 'collectors' / name) for name in PARSER_FILES}
    additions = {}
    for batch in batches:
        plan = load(batch / PLAN)
        assert plan['parser'] == identity and set(plan['inputs']) == set(sources)
        for name, source in sources.items():
            assert (plan['inputs'][name]['bytes'],plan['inputs'][name]['sha256']) == (source['file_bytes'],source['sha256'])
        states = sorted(plan['geography'])
        assert states and all(re.fullmatch('[a-z]{2}', state) for state in states)
        planned = [(state, sequence) for state in states for sequence in SEQUENCES]
        assert plan['completed'] == plan['selected'] == list(map(list, planned)) and not plan['remaining']
        receipts = resume_pairs(batch, planned, plan['inputs'], identity)
        assert len(receipts) == len(planned) and artifact(batch / DICTIONARY) == plan['dictionary']
        paths = {DICTIONARY: batch / DICTIONARY, 'batches/'+'-'.join(states)+'.json': batch / PLAN}
        for state in states:
            geo = load(batch / state / 'geography.receipt.json')
            assert geo == plan['geography'][state]
            assert artifact(batch / state / 'geography.csv.gz') == {key: geo[key] for key in ('bytes','sha256')}
            for name in ('geography.csv.gz','geography.receipt.json'):
                paths[state+'/'+name] = batch / state / name
            for sequence in SEQUENCES:
                pair = receipts[state, sequence]
                assert pair['county_geography'] == geo
                for kind in KINDS:
                    assert pair['members'][kind]['county_rows'] == geo['county_rows']
                for name in ('receipt.json','e.csv.gz','m.csv.gz'):
                    relative = '/'.join((state, sequence, name))
                    paths[relative] = batch / relative
        for name, path in paths.items():
            relative = EDITION+'/'+name
            checksum = digest(path)
            if relative in indexed or relative in additions:
                assert name == DICTIONARY and checksum == (indexed.get(relative) or additions[relative][1])
                continue
            assert not (row / relative).exists() and path.is_file() and not path.is_symlink()
            payload = path.read_bytes()
            screen(gzip.decompress(payload) if path.suffix == '.gz' else payload)
            additions[relative] = path, checksum
    for relative, (path, checksum) in additions.items():
        target = row / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        assert digest(target) == checksum
        manifest['files'][relative] = snapshot['files'][ROW+'/'+relative] = checksum
    save(row / MANIFEST, manifest)
    snapshot['files'][ROW+'/'+MANIFEST] = digest(row / MANIFEST)
    save(root / MANIFEST, snapshot)
    print(f'Registered {len(additions)} files for {label}.')


if __name__ == '__main__':
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument('snapshot')
    command.add_argument('batches', type=Path, nargs='+')
    arguments = command.parse_args()
    register(arguments.snapshot, arguments.batches)
