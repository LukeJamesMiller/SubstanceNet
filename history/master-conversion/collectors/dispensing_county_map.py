"""Add the Q-037 county map and source page to a staged historical dispensing snapshot."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import subprocess

from census_gazetteer import ROOT, SNAPSHOTS, digest, save_json
from check_gazetteer_codes import county_codes
from index_changed_source import index

ROW = 'row_14'
HANDOFF = ROOT / 'manual' / ROW
PROVENANCE = HANDOFF / 'PROVENANCE.json'
MAP = 'county-opioid-dispensing.original.json'
PAGE = 'opioid-dispensing-rate-maps.original.html'
RATE = 'opioid_dispensing_rate'
LEGEND = 'Opioid Dispensing Rate (per 100 persons)'
IDENTIFIER = 'STATE_COUNTY_FIP_U'
NAMES = ('FullGeoName', 'STATE_NAME', 'STATE_ABBREV', 'COUNTY_NAME')
FIELDS = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable', 'value_as_published', 'value', 'value_flag', 'source_release', *NAMES)
TABLE = 'county-map-2019-2024.csv'
RELEASE = 'CDC County Opioid Dispensing Rates, 2019–2024 (August 11, 2026 page)'
UNAVAILABLE = 'Data unavailable'
MARKER = 'unavailable_by_source'
TERMS = Path('manual/packages/cdc-browser-20261203/BROWSER_REVIEW.md')
NOTICE = 'Source: CDC; IQVIA Xponent 2019–2024. Originals are available free from CDC. Derived tables are SubstanceNet calculations. No endorsement is implied.'


def derive(directory, records, evidence, checksum):
    """Write two source cells per county-year. Reassemble all eight source fields in order."""
    counts = Counter()
    missing = Counter()
    identifiers = defaultdict(set)
    table = directory / TABLE
    with table.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        for record in records:
            assert list(record) == evidence['fields'] and all(isinstance(value, str) for value in record.values())
            year = record['YEAR']
            code = record[IDENTIFIER]
            assert re.fullmatch(r'\d{5}', code) and code not in identifiers[year]
            identifiers[year].add(code)
            counts[year] += 1
            for variable in (RATE, LEGEND):
                text = record[variable]
                available = text != UNAVAILABLE
                if not available:
                    missing[variable] += 1
                if variable == RATE and available:
                    assert re.fullmatch(r'\d+(?:\.\d+)?', text)
                writer.writerow(('county', code, '', year+'-01-01', year+'-12-31', variable, text,
                                 text if variable == RATE and available else '', 'observed' if available else MARKER,
                                 RELEASE, *(record[name] for name in NAMES)))
    assert counts == evidence['years'] and missing[RATE] == evidence['unavailable_rate_markers']
    with table.open(newline='') as stream:
        reader = csv.DictReader(stream)
        for original in records:
            rebuilt = {}
            for variable in (RATE, LEGEND):
                cell = next(reader)
                context = {name: cell[name] for name in NAMES}
                context.update(YEAR=cell['period_start'][:4], STATE_COUNTY_FIP_U=cell['geo_code'])
                assert not rebuilt or all(rebuilt[key] == value for key, value in context.items())
                rebuilt.update(context)
                assert cell['variable'] == variable
                rebuilt[variable] = cell['value_as_published']
                assert (cell['value_flag'] == MARKER) == (original[variable] == UNAVAILABLE)
            assert rebuilt == original
        assert next(reader, None) is None
    exceptions = {}
    for year, codes in identifiers.items():
        reference = county_codes(directory.parent / 'row_01' / f'all-geocodes-v{year}.xlsx')
        exceptions[year] = sorted(codes - reference)
    save_json(directory / 'county-map-issues.json', dict(table=TABLE, source_sha256=checksum, records_by_year=counts,
              unavailable_cells=missing, flag_definitions={MARKER: evidence['legend_description']}, suppression_markers=0,
              geography='Prescriber location from 2019; geographic vintage not stated. Codes retained as published.',
              not_in_observation_year_roster=exceptions, last_observation='2024'))
    print(f'Reconstructed {len(records)} map records from {2*len(records)} cells. Unavailable: {dict(missing)}.')


def integrate(label, end_month):
    """Register exact handoff bytes and their actual receipts, not a fresh publisher download."""
    assert re.fullmatch(r'[A-Za-z0-9_-]+', label)
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / 'manifest.json').read_text())
    assert manifest['end_month'] == end_month and manifest['snapshot'] == label
    index(label, ROW)
    assert not (directory / MAP).exists(), 'Handoff already present'
    receipts = json.loads(PROVENANCE.read_text())
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    assert {item['file'] for item in receipts['original_receipts']} == {MAP, PAGE}
    for item in receipts['original_receipts']:
        original = HANDOFF / item['file']
        body = original.read_bytes()
        assert digest(body) == item['sha256'] and len(body) == item['bytes'] and item['status'] == 200
        destination = directory / original.name
        destination.write_bytes(body)
        save_json(destination.with_suffix(destination.suffix+'.sidecar.json'), dict(source_row=14, source_name='CDC opioid dispensing rates',
                  source_address=item['requested_url'], request='GET; no query', retrieved_utc=item['retrieved_utc'], sha256=item['sha256'],
                  file_name=original.name, file_bytes=len(body), release=RELEASE, status_in_source='not stated',
                  terms_file=dict(path=str(TERMS), sha256=digest((ROOT/TERMS).read_bytes()), accepted=False, authority='Q-011; Q-037'),
                  native_geography='county map; accompanying page also describes states', native_time_step='annual', coverage_start='2019', coverage_end='2024',
                  collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=revision), snapshot=label,
                  manual_steps='Luke supplied the unchanged CDC responses and HTTP receipts in the December 4 handoff.', notes=NOTICE))
    payload = json.loads((directory / MAP).read_bytes())
    evidence = receipts['validation']
    assert payload['legend']['description'] == evidence['legend_description']
    derive(directory, payload['data'], evidence, digest((directory / MAP).read_bytes()))
    save_json(directory / 'county-map-dictionary.json', {
        RATE: dict(source_name=RATE, definition='estimated rate of opioid prescriptions dispensed per 100 persons', unit='prescriptions per 100 persons'),
        LEGEND: dict(source_name=LEGEND, definition=payload['legend']['title'], unit='category of prescriptions per 100 persons')})
    for path in sorted(directory.iterdir()):
        if path.name not in manifest['files'] and path.name != 'manifest.json':
            manifest['files'][path.name] = digest(path.read_bytes())
    save_json(directory / 'manifest.json', manifest)
    index(label, ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    integrate(arguments.snapshot, arguments.end_month)
