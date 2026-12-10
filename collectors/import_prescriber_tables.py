"""Register verified Part D prescriber address bundles without rehashing prior years."""
import argparse
from pathlib import Path
import shutil

from census_gazetteer import SNAPSHOTS, save_json
from parse_cms_part_d_2020 import (FLAG_FIELDS, MANIFEST, MAX_PART_BYTES, PART_TEMPLATE,
                                   SNAPSHOT_NAME, VERIFICATION, WIDTH, YEARS, input_secrets,
                                   load_json, require, screen, sha256)

ROW = 'row_18'
STAGING_RECORDS = SNAPSHOTS.parent / 'collection_records/part-d-prescribers'
TRANSFER_RECORDS = STAGING_RECORDS / 'annual-transfers'
PARSER = Path(__file__).with_name('parse_cms_part_d_2020.py')
SUCCESS_KEYS = ('all_gzip_part_hashes_and_ranges_match', 'all_logical_fields_equal_original',
                'byte_reconstruction_matches_original', 'credential_screen_passed',
                'original_provenance_and_hash_match', 'saved_collection_profile_matches')


def review(bundle, year):
    """Validate output identity, staged source receipts, completed checks and ordered part boundaries."""
    manifest = load_json(bundle / MANIFEST)
    verification = load_json(bundle / VERIFICATION)
    collection_path = STAGING_RECORDS / SNAPSHOT_NAME / (year + '.json')
    collection = load_json(collection_path)
    source = manifest['source']
    original = source['original_at_collection']
    receipt_paths = {'collection_receipt': collection_path,
                     'transfer_receipt': TRANSFER_RECORDS / (year+'-transfer.json'),
                     'original_sidecar': TRANSFER_RECORDS / (collection['file_name']+'.sidecar.json')}
    for key, path in receipt_paths.items():
        require(source[key] == {'filename': path.name, 'sha256': sha256(path)}, 'Receipt mismatch: '+key)
    require(original == load_json(receipt_paths['original_sidecar']), 'Staged original provenance differs')
    require(manifest['program_sha256'] == sha256(PARSER), 'Unexpected executed parser')
    require(verification['original_sha256'] == verification['reconstructed_csv_sha256'] == collection['sha256'],
            'Reconstructed original digest differs')
    require(all(verification[key] is True for key in SUCCESS_KEYS), 'Incomplete verification')
    count = collection['csv_profile']['records']
    require(verification['records'] == manifest['records'] == count and verification['cells'] == count * WIDTH,
            'Record or cell count mismatch')
    require(manifest['fields'] == collection['csv_profile']['fields'] and verification['fields'] == WIDTH,
            'Field roster mismatch')
    require(set(verification['profile']['suppression_flag_patterns']) == set(FLAG_FIELDS), 'Flag roster mismatch')
    secrets = input_secrets()
    for name in (MANIFEST, VERIFICATION):
        screen((bundle / name).read_bytes(), secrets)
    checksums = {name: sha256(bundle / name) for name in (MANIFEST, VERIFICATION)}
    end = 0
    for number, part in enumerate(manifest['parts'], 1):
        name = PART_TEMPLATE.format(number=number)
        require(part['path'] == name and part['first_data_record'] == end + 1, 'Unexpected part order')
        end += part['records']
        require(part['last_data_record'] == end, 'Part record counts differ')
        require((bundle/name).stat().st_size == part['bytes'] <= MAX_PART_BYTES, 'Part size mismatch')
        checksums[name] = part['sha256']
    require(end == count and set(checksums) == {path.name for path in bundle.iterdir()}, 'Incomplete bundle')
    require(not any(path.is_symlink() for path in bundle.iterdir()), 'Unexpected bundle link')
    return checksums


def register(workspace, years):
    """Validate all new bundles before adding their entries to both manifests once."""
    root = SNAPSHOTS / SNAPSHOT_NAME
    destination = root / ROW
    source = load_json(destination / MANIFEST)
    snapshot = load_json(root / MANIFEST)
    indexed = {name.removeprefix(ROW+'/'): checksum for name, checksum in snapshot['files'].items() if name.startswith(ROW+'/')}
    require(indexed.pop(MANIFEST) == sha256(destination/MANIFEST) and indexed == source['files'], 'Prior indices differ')
    additions = {}
    for year in years:
        directory = 'address-'+year
        require(not (destination/directory).exists() and directory not in additions, 'Bundle already present')
        additions[directory] = review(workspace/directory, year)
    for directory, checksums in additions.items():
        (destination/directory).mkdir()
        for name, checksum in checksums.items():
            relative = directory+'/'+name
            target = destination / relative
            shutil.copyfile(workspace/relative, target)
            require(sha256(target) == checksum, 'Copied file checksum mismatch: '+relative)
            source['files'][relative] = checksum
            snapshot['files'][ROW+'/'+relative] = checksum
    save_json(destination/MANIFEST, source)
    snapshot['files'][ROW+'/'+MANIFEST] = sha256(destination/MANIFEST)
    save_json(root/MANIFEST, snapshot)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path)
    parser.add_argument('years', choices=YEARS[1:], nargs='+')
    arguments = parser.parse_args()
    register(arguments.workspace, arguments.years)
