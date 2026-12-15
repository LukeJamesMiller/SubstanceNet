"""Extract CMS row-18 part ranges and verify recorded parser identities.

This checks frozen collection receipts, without reopening the payloads.
"""
import hashlib
import json
import subprocess

REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
RECIPES = {2017: (REV, 2017), 2018: (REV, 2018), 2019: (REV, 2020),
           2020: ('dbc65e312d3c84fc409e02324eaa056c2d73bdb8', 2020)}


def blob(commit, path):
    return subprocess.check_output(['git', 'show', f'{commit}:{path}'])


def evidence():
    for year in range(2017, 2025):
        manifest_path = f'snapshots/first-2025-12/row_18/address-{year}/manifest.json'
        m = json.loads(blob(REV, manifest_path))
        s = m['source']
        original = s.get('published_asset') or s['original_at_collection']
        digest = m['program_sha256']
        recipe = None
        if year in RECIPES:
            commit, script_year = RECIPES[year]
            path = f'collectors/parse_cms_part_d_{script_year}.py'
            data = blob(commit, path)
            if not data or hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f'Parser identity mismatch for {year}')
            recipe = dict(commit=commit, path=path, sha256=digest)
        verification_path = manifest_path.replace('/manifest.json', '/verification.json')
        verification_bytes = blob(REV, verification_path)
        v = json.loads(verification_bytes)
        flags = ('all_gzip_part_hashes_and_ranges_match',
                 'all_logical_fields_equal_original',
                 'byte_reconstruction_matches_original',
                 'original_provenance_and_hash_match')
        if (not all(v.get(flag) is True for flag in flags)
                or v['original_sha256'] != original['sha256']
                or v['reconstructed_csv_sha256'] != original['sha256']
                or v['records'] != m['records']
                or v['fields'] != len(m['fields'])
                or v['cells'] != v['fields'] * v['records']):
            raise ValueError(f'Inconsistent original-equivalence receipt for {year}')
        next_record = 1
        seen = set()
        for part in m['parts']:
            if (part['first_data_record'] != next_record or part['records'] < 1
                    or part['last_data_record'] != next_record + part['records'] - 1
                    or part['path'] in seen):
                raise ValueError(f'Invalid part range for {year}: {part["path"]}')
            seen.add(part['path'])
            next_record += part['records']
        if next_record != m['records'] + 1:
            raise ValueError(f'Edition total mismatch for {year}')
        yield dict(year=year, manifest=manifest_path, revision=REV,
                   original_sha256=original['sha256'], original_size=original['file_bytes'],
                   original_sidecar=s['original_sidecar'], records=m['records'], parts=m['parts'],
                   collection_equivalence_receipt=dict(
                       path=verification_path, revision=REV,
                       sha256=hashlib.sha256(verification_bytes).hexdigest(),
                       fields=v['fields'], cells=v['cells']),
                   recipe=recipe, recorded_program_sha256=digest,
                   recipe_state='hash_matched' if recipe else 'unresolved_empty_program_digest')


if __name__ == '__main__':
    for row in evidence():
        print(json.dumps(row, sort_keys=True))
