"""Verify the historical county tables and retain the CDC source strings."""
import csv
from datetime import UTC, datetime
from importlib import import_module
import json
import re

from check_gazetteer_codes import county_codes
from census_gazetteer import digest, save_json, SNAPSHOTS

VALIDATION = import_module('access_test.row_14.research_20261203T022819Z-35c5d659_76f17483a0d7.validate_q011')
HEADERS = VALIDATION.COLUMNS
EXPECTED = {2017: 2955, 2018: 2881}
FIELDS = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable', 'value_as_published', 'value', 'value_flag', 'source_release', 'county_name', 'state')
NOTICE = 'Source: CDC and IQVIA. Originals are available free from CDC. The derived tables are SubstanceNet calculations. No endorsement by CDC or IQVIA is implied.'


def finish(staging, label, end_month):
    """Check identifiers and each source row without padding fields in either derived table."""
    issues = {}
    for year, count in EXPECTED.items():
        if year > int(end_month[:4]):
            continue
        original = staging / f'county{year}.html'
        metadata = json.loads(original.with_suffix('.html.sidecar.json').read_text())
        assert digest(original.read_bytes()) == metadata['sha256']
        text = original.read_text()
        assert f'U.S. County Opioid Dispensing Rates, {year}' in text
        table = VALIDATION.CountyTable()
        table.feed(text)
        assert table.table_count == 1 and (not table.caption or table.caption.endswith(str(year)))
        headings, *rows = table.rows
        assert len(rows) == count and sorted(headings) == sorted(HEADERS)
        identifiers = set()
        states = set()
        derived = staging / f'county{year}.csv'
        with derived.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(FIELDS)
            for record in rows:
                fields = dict(zip(headings, record, strict=True))
                county, state, identifier, rate = [fields[name] for name in HEADERS]
                assert county and re.fullmatch('[A-Z]{2}', state) and re.fullmatch('[0-9]{4,5}', identifier)
                assert VALIDATION.RATE_PATTERN.fullmatch(rate) and identifier not in identifiers
                identifiers.add(identifier)
                states.add(state)
                writer.writerow(('county', identifier, '', f'{year}-01-01', f'{year}-12-31', HEADERS[-1], rate, rate,
                                 'observed', metadata['release'], county, state))
        assert len(states) == 51
        with derived.open(newline='') as stream:
            for cell, source in zip(csv.DictReader(stream), rows, strict=True):
                rebuilt = dict(zip(HEADERS, [cell['county_name'], cell['state'], cell['geo_code'], cell['value_as_published']], strict=True))
                assert [rebuilt[name] for name in headings] == source
        reference = county_codes(SNAPSHOTS / label / 'row_01' / f'all-geocodes-v{year}.xlsx')
        issues[year] = dict(input=original.name, sha256=metadata['sha256'], county_records=count, source_states=len(states),
            short_identifiers=sum(len(code) == 4 for code in identifiers), boundary_vintage='not stated',
            exact_code_not_in_observation_year_roster=sorted(identifiers-reference),
            unmatched_even_after_padding_for_check_only=sorted(code for code in identifiers if code.zfill(5) not in reference),
            suppression_markers=0, geographic_attribution='pharmacy location; changes to prescriber location in 2019')
    if (staging / 'county2020.html').exists():
        assert 'data-file="/drugoverdose/data-files/2020-County-Rx-Map.csv"' in (staging / 'county2020.html').read_text()
        issues[2020] = 'Page contains the CSV link but not the county table. Both archive attachment routes returned HTTP 404.'
    save_json(staging / 'issues.json', issues)
    save_json(staging / 'dictionary.json', {HEADERS[-1]: dict(source_name=HEADERS[-1], definition=HEADERS[-1],
            unit='prescriptions dispensed per 100 residents', note='Absent counties have no row; do not treat as zero.')})
    (staging / 'NOTICE.md').write_text(NOTICE + '\n')
    hashes = {path.name: digest(path.read_bytes()) for path in sorted(staging.iterdir()) if path.name != 'manifest.json'}
    save_json(staging / 'manifest.json', dict(files=hashes, end_month=end_month, snapshot=label, snapshot_date=datetime.now(UTC).date().isoformat()))
    staging.rename(SNAPSHOTS / label / 'row_14')
