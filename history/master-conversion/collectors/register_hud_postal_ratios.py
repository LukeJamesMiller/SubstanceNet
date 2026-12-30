"""Register staged national HUD quarters after verifying each saved request and response."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

from hud_postal_ratios import ENDPOINT, ROOT, SELECTOR, validate_quarter
from census_gazetteer import save_json

TERMS = Path('access_test/row_04/evidence/q002-api-terms.txt')
PROGRAM = 'collectors/hud_postal_ratios.py'
SOURCE = 'HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files'


def register(snapshot, revision, directories):
    """Register every original once, preserving variable-length geographic strings."""
    assert re.fullmatch(r'[A-Za-z0-9_-]+', snapshot) and re.fullmatch('[0-9a-f]{40}', revision)
    destination = ROOT / 'snapshots' / snapshot / 'row_04'
    manifest_path = destination / 'manifest.json'
    manifest = json.loads(manifest_path.read_bytes())
    for directory in directories:
        receipt = json.loads((directory / 'receipt.json').read_bytes())
        body = (directory / 'response').read_bytes()
        assert receipt['status'] == 200 and receipt['size'] == len(body)
        assert receipt['sha256'] == hashlib.sha256(body).hexdigest()
        address = receipt['address']
        assert address.split('?')[0] == ENDPOINT
        query = parse_qs(urlsplit(address).query)
        year, quarter = int(query['year'][0]), int(query['quarter'][0])
        assert query == dict(year=[str(year)], quarter=[str(quarter)], type=['2'], query=[SELECTOR])
        assert 1 <= quarter <= 4 and (2016, 4) <= (year, quarter) <= (2025, 4)
        validate_quarter(body, year, quarter)
        release = f'{year} Q{quarter}'
        original = destination / f'hud-zip-county-{year}q{quarter}.json'
        sidecar = original.with_suffix('.json.sidecar.json')
        assert not original.exists() and not sidecar.exists()
        original.write_bytes(body)
        save_json(sidecar, dict(source_row=4, source_name=SOURCE, source_address=address,
            request=query, retrieved_utc=receipt['utc'], sha256=receipt['sha256'], file_name=original.name,
            file_bytes=len(body), release=release, status_in_source='not stated',
            terms_file=dict(path=str(TERMS), sha256=hashlib.sha256((ROOT / TERMS).read_bytes()).hexdigest(),
                            authority='Q-006; prior owner acceptance. Saved page was empty HTTP 202.'),
            native_geography='postal ZIP to published geoid', native_time_step='quarter',
            coverage_start=release, coverage_end=release, collector=dict(path=PROGRAM, commit=revision),
            snapshot=snapshot, manual_steps='Owner registered and accepted HUD API terms.',
            notes='National All query. Preserve native geoid strings without padding. No ZCTA substitution.'))
        manifest['files'][original.name] = receipt['sha256']
        manifest['files'][sidecar.name] = hashlib.sha256(sidecar.read_bytes()).hexdigest()
        save_json(manifest_path, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('revision')
    parser.add_argument('directories', nargs='+', type=Path)
    args = parser.parse_args()
    register(args.snapshot, args.revision, args.directories)
