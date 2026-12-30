"""Check new highway distributions and staged workplace flows against their receipts."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

from census_gazetteer import ROOT, digest
from census_health_insurance import screen
from highway_inventory import CREDIT, EVIDENCE, LAYERS
from lehd_origin_destination import STAGING

HIGHWAYS = 'row_59'
WORKPLACE_REPORTS = 'collection_records/lehd'
SIDECAR = '.zip.sidecar.json'
FEATURES = 'features.json'


def changed_files(snapshot, baseline):
    """Include added files since the batch baseline, staged or not."""
    paths = [f'snapshots/{snapshot}/{HIGHWAYS}', f'{WORKPLACE_REPORTS}/{snapshot}']
    names = set()
    for command in (['diff', '--diff-filter=A', '--name-only', baseline], ['ls-files', '--others', '--exclude-standard']):
        result = subprocess.check_output(['git', *command, '-z', '--', *paths], cwd=ROOT)
        names.update(result.decode().rstrip('\0').split('\0'))
    names.discard('')
    return [ROOT / name for name in sorted(names)]


def highway_page(path, totals):
    """Verify the distributed response, acknowledgment and complete original metadata."""
    receipt = json.loads(path.read_bytes())
    edition = receipt['release']
    original = receipt['original_response']
    archive_path = path.parent / receipt['file_name']
    assert archive_path.stat().st_size == receipt['file_bytes']
    assert digest(archive_path.read_bytes()) == receipt['sha256']
    with ZipFile(archive_path) as archive:
        for member in archive.namelist():
            screen(archive.read(member))
        for notice in LAYERS[edition][1]:
            assert archive.read(notice) == (EVIDENCE / notice).read_bytes()
        assert archive.read('ACKNOWLEDGMENT.txt').decode() == CREDIT
        body = archive.read(FEATURES)
        assert digest(body) == original['sha256'] and len(body) == original['bytes']
        assert json.loads(archive.read('receipt.json')) == original
    totals[edition].update(pages=1, segments=receipt['feature_count'], vertices=receipt['coordinate_count'], response_bytes=len(body), distribution_bytes=archive_path.stat().st_size)


def workplace_group(path, snapshot, totals):
    """Verify each staged gzip against its compressed-byte receipt without redownloading."""
    records = json.loads(path.read_bytes())
    assert len(records) == 12 and len({record['file_name'] for record in records}) == 12
    for record in records:
        assert record['snapshot'] == snapshot and record['publication_status'] == 'staged only'
        year = record['coverage_start'][:4]
        original = STAGING / snapshot / 'originals' / year / record['file_name']
        assert original.stat().st_size == record['file_bytes']
        with original.open('rb') as stream:
            assert hashlib.file_digest(stream, 'sha256').hexdigest() == record['sha256']
        totals['LEHD'].update(files=1, compressed_bytes=record['file_bytes'], records=record['block_pair_records'])


def check(snapshot, baseline):
    """Report only newly acquired groups and pages. Do not compare source editions."""
    totals = defaultdict(Counter)
    for path in changed_files(snapshot, baseline):
        if path.name.startswith('native-') and path.suffix == '.zip':
            edition = path.name.split('-')[1]
            with ZipFile(path) as archive:
                for name in archive.namelist():
                    screen(archive.read(name))
                for name in LAYERS[edition][1]:
                    assert archive.read(name) == (EVIDENCE / name).read_bytes()
                assert archive.read('ACKNOWLEDGMENT.txt').decode() == CREDIT
                inputs = json.loads(archive.read('input-hashes.json'))
                for original, hashes in inputs.items():
                    receipt = json.loads((path.parent / (original + '.sidecar.json')).read_bytes())
                    assert hashes['archive_sha256'] == receipt['sha256']
                    assert hashes['feature_response_sha256'] == receipt['original_response']['sha256']
            totals[edition].update(derived_parts=1, derived_archive_bytes=path.stat().st_size, input_pages=len(inputs))
            continue
        if path.suffix == '.zip':
            assert Path(str(path) + '.sidecar.json').is_file()
            continue
        screen(path.read_bytes())
        if path.name.endswith(SIDECAR):
            highway_page(path, totals)
        elif path.parent == ROOT / WORKPLACE_REPORTS / snapshot and path.suffix == '.json':
            workplace_group(path, snapshot, totals)
    print(json.dumps(totals, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('baseline', help='Git revision immediately before the batch')
    arguments = parser.parse_args()
    check(arguments.snapshot, arguments.baseline)
