"""Add a separately retrieved NOAA mean-temperature original to a private snapshot overlay."""
import argparse
from collections import defaultdict
from datetime import datetime
import gzip
import json
from pathlib import Path
from shutil import copyfile

from census_gazetteer import digest, save_json
from census_health_insurance import screen
from derive_noaa_climate import derive
from noaa_county_climate import CITATION, SOURCE
from profile_noaa_climate import PROFILE, profile

PRODUCT = 'tmpccy'
SNAPSHOT = 'first-2025-12'
BASE_REVISION = '5f7866d71519dfac90f69eb2e6d9e95c4bcdc858'
FIRST_SCOPE_YEAR = 2017
LAST_SCOPE_YEAR = 2025
SCOPE_COUNTIES = 3142
BASE_METADATA = ('manifest.json', PROFILE, 'variables.json', 'monthly-table-issues.json')
CROSSWALK = 'county-to-climdivs.txt'
FETCH_EVIDENCE = 'collection_records/noaa-climate/mean-recovery'
FETCH_PROGRAM = 'collectors/fetch_noaa_mean_recovery.py'
CREDENTIAL_CHUNK = 2**20
CREDENTIAL_OVERLAP = 8192


def assess_scope(body):
    """Require the same native county roster across all nine study years of this original."""
    counties_by_year = defaultdict(set)
    for record in body.splitlines():
        observation_year = int(record[7:11])
        if FIRST_SCOPE_YEAR <= observation_year <= LAST_SCOPE_YEAR:
            identifier = record[:5]
            assert identifier.isdigit() and len(identifier) == 5
            assert identifier not in counties_by_year[observation_year]
            counties_by_year[observation_year].add(identifier)
    roster = counties_by_year[FIRST_SCOPE_YEAR]
    assert len(roster) == SCOPE_COUNTIES
    assert all(counties_by_year[year] == roster for year in range(FIRST_SCOPE_YEAR, LAST_SCOPE_YEAR + 1))
    print(f'{len(roster):,} identical native county IDs in all nine study years', flush=True)
    return roster


def check_overlay(destination, existing, base_files, original_name, roster):
    """Check the merged file set and new payloads without rereading unchanged large files."""
    manifest = json.loads((destination / 'manifest.json').read_text())['files']
    published_names = {path.name for path in existing.iterdir() if path.is_file()}
    staged_names = {path.name for path in destination.iterdir() if path.is_file()}
    assert (published_names | staged_names) - {'manifest.json'} == manifest.keys()
    assert all(manifest[name] == checksum for name, checksum in base_files.items() if name not in staged_names)
    for name in staged_names - {'manifest.json'}:
        payload = (destination / name).read_bytes()
        assert digest(payload) == manifest[name]
        screen(payload)
    sidecar = json.loads((destination / (original_name + '.sidecar.json')).read_text())
    assert all(sidecar.values()) and sidecar['sha256'] == manifest[original_name]
    assert sidecar['file_bytes'] == (destination / original_name).stat().st_size
    coverage = json.loads((destination / PROFILE).read_text())[original_name]
    assert coverage['in_scope_county_months'] == len(roster) * 108
    variables = json.loads((destination / 'variables.json').read_text())
    assert variables[PRODUCT]['element_code'] == '02' and variables[PRODUCT]['unit'] == 'degrees Fahrenheit'
    issues = json.loads((destination / 'monthly-table-issues.json').read_text())
    assert issues['tables'][PRODUCT + '.tsv.gz']['source_sha256'] == manifest[original_name]
    # Screen decompressed text in bounded chunks; include boundaries between chunks.
    with gzip.open(destination / (PRODUCT + '.tsv.gz'), 'rb') as table:
        previous = b''
        while block := table.read(CREDENTIAL_CHUNK):
            window = previous + block
            screen(window)
            previous = window[-CREDENTIAL_OVERLAP:]
    print(f'{len(manifest)} merged manifest entries; all staged digests and size match; credential screen passed', flush=True)
    print(json.dumps({key: coverage[key] for key in ('first_nonmarker_month', 'last_nonmarker_month',
        'in_scope_county_months', 'in_scope_missing', 'undocumented_temperature_minus_99_90_by_year',
        'explicit_suppression_markers', 'native_codes_without_crosswalk', 'crosswalk_codes_absent')}), flush=True)


def stage(existing, destination, original, receipt_path, fetch_script):
    """Profile and derive only the missing product from the private saved original."""
    assert destination.resolve() != existing.resolve()
    destination.mkdir(exist_ok=False)
    for name in BASE_METADATA:
        copyfile(existing / name, destination / name)
    manifest_path = destination / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    base_files = manifest['files'].copy()
    assert manifest['snapshot'] == SNAPSHOT and manifest['end_month'] == '2025-12'
    assert all(digest((destination / name).read_bytes()) == base_files[name] for name in BASE_METADATA if name != 'manifest.json')
    copyfile(existing / CROSSWALK, destination / CROSSWALK)
    assert digest((destination / CROSSWALK).read_bytes()) == base_files[CROSSWALK]
    terms_template = json.loads((existing / (CROSSWALK + '.sidecar.json')).read_text())
    receipt = json.loads(receipt_path.read_text())
    body = original.read_bytes()
    name = original.name
    assert name.startswith('climdiv-tmpccy-') and receipt['url'].endswith('/' + name)
    assert receipt['status'] == 200 and receipt['response_bytes'] == len(body)
    assert receipt['sha256'] == digest(body) and name not in base_files
    retrieved = datetime.fromisoformat(receipt['finished_utc'])
    roster = assess_scope(body)
    years = {line[7:11].decode() for line in body.splitlines()}
    (destination / name).write_bytes(body)
    sidecar = destination / (name + '.sidecar.json')
    save_json(sidecar, dict(source_row=61, source_name=SOURCE, source_address=receipt['url'],
        request={'method': 'GET', 'headers': receipt['request_headers'], 'query': 'none'},
        retrieved_utc=retrieved.isoformat(), sha256=receipt['sha256'], file_name=name, file_bytes=len(body),
        release=name.split('-', 2)[2], status_in_source='no individual provisional or final flags',
        terms_file=terms_template['terms_file'], native_geography='county or equivalent; NOAA identifier',
        native_time_step='monthly', coverage_start=min(years) + '-01', coverage_end=max(years) + '-12',
        collector={'path': FETCH_PROGRAM, 'commit': BASE_REVISION, 'commit_role': 'base checkout only; recovery code ran privately before integration',
                   'executed_script_sha256': digest(fetch_script.read_bytes())},
        snapshot=SNAPSHOT, manual_steps='none', request_receipt=FETCH_EVIDENCE + '/' + receipt_path.name,
        notes=CITATION + ' Accessed ' + retrieved.date().isoformat() + '. Coverage boundaries include missing-value fields. '
              'The separately dated mean-temperature original fills the missing product; existing precipitation, maximum and minimum originals are unchanged.'))
    manifest['files'][name] = receipt['sha256']
    manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
    save_json(manifest_path, manifest)
    profile(SNAPSHOT, destination, PRODUCT)
    derive(SNAPSHOT, destination, PRODUCT)
    (destination / CROSSWALK).unlink()  # The snapshot already has the byte-identical crosswalk.
    check_overlay(destination, existing, base_files, name, roster)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('existing', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('original', type=Path)
    parser.add_argument('receipt', type=Path)
    parser.add_argument('fetch_script', type=Path)
    options = parser.parse_args()
    stage(options.existing, options.destination, options.original, options.receipt, options.fetch_script)
