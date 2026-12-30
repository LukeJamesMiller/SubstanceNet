"""Check the supplied CDC WONDER browser evidence without submitting any queries."""

import csv
import json
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent / 'q010_browser_20261203'
MANIFEST = PACKAGE / 'SHA256SUMS.txt'
PROVENANCE = PACKAGE / 'provenance.json'
AGREEMENT = 'data_use_agreement.txt'
INDEX_PAGE = 'mortality_index_page.txt'
DATA_USE_PAGE = 'public_datause_page.txt'
PUBLIC_ORIGIN = 'https://wonder.cdc.gov/'
FINAL_ENTRY = PUBLIC_ORIGIN + 'mcd-icd10-expanded.html'
PUBLIC_FORM = PUBLIC_ORIGIN + 'controller/datarequest/D157'
DATABASE = 'Multiple Cause of Death, 2018-2024, Single Race'
COUNTY = 'Los Angeles County, CA'
COUNTY_CODE = '06037'
YEAR = '2019'
MAX_BYTES = 10_000_000
COLUMNS = [
    'Notes', 'County', 'County Code', 'Year', 'Year Code', 'Deaths', 'Population',
    'Crude Rate', 'Crude Rate Lower 95% Confidence Interval',
    'Crude Rate Upper 95% Confidence Interval',
]
TESTS = {
    'heroin_involved_overdose': (
        'heroin_overdose_los_angeles_2019.tsv', ['D1', 'D2', 'D3', 'D4'], 'T40.1',
        ['MCD - ICD-10 Codes: T40.1 (Heroin)', 'UCD - Drug/Alcohol Induced Causes: Drug poisonings',
         '(X40-X44)', '(X60-X64)', '(X85)', '(Y10-Y14)'],
    ),
    'alcohol_induced_deaths': (
        'alcohol_induced_los_angeles_2019.tsv', ['A'], '',
        ['UCD - Drug/Alcohol Induced Causes: Alcohol-induced causes'],
    ),
    'suicide_deaths': (
        'suicide_los_angeles_2019.tsv', ['2'], '', ['UCD - Injury Intent: Suicide'],
    ),
}
METADATA_MARKER = ['---']
PAGE_ADDRESSES = {INDEX_PAGE: PUBLIC_ORIGIN + 'mcd.html', DATA_USE_PAGE: PUBLIC_ORIGIN + 'datause.html'}
PAGE_LABELS = ('2018 - Last Week:', '2018 - 2024:', '1999 - 2020:')
AGREEMENT_USE = 'Use these data for health statistical reporting and analysis only.'
GENERAL_RULE = 'Not present or publish statistics representing nine or fewer births or deaths'
DETAILS = ('submitted_at_utc', 'result_observed_at_utc', 'download_completed_at_utc')


def check_manifest():
    """Require exactly the eight declared files and verify their original bytes."""
    expected_names = {PROVENANCE.name, 'REPORT.md', AGREEMENT, *PAGE_ADDRESSES}
    for expected_test in TESTS.values():
        expected_names.add(expected_test[0])
    verified = {}
    for line in MANIFEST.read_text().splitlines():
        digest, filename = line.split('  ')
        assert filename in expected_names and filename not in verified, filename
        body = (PACKAGE / filename).read_bytes()
        assert sha256(body).hexdigest() == digest, filename
        assert len(body) <= MAX_BYTES, filename
        verified[filename] = (len(body), digest)
    assert verified.keys() == expected_names
    return verified


def check_utc(stamp):
    """Use browser UTC timestamps only; the publisher's query dates have no zone."""
    observed = datetime.fromisoformat(stamp)
    assert observed.utcoffset() == timedelta(0)
    return observed


def check_export(test, verified, accepted_at):
    """Compare source columns, total rows, selected causes and notices with provenance."""
    filename, filter_ids, drug_code, cause_description = TESTS[test['id']]
    assert filename == test['file'] and verified[filename] == (test['bytes'], test['sha256'])
    cause = test['cause_selection']
    assert cause['selected_values'] == filter_ids
    assert cause['TD157.V13-AND1'] == drug_code and cause['TD157.V13-AND2'] == ''
    submitted, observed, completed = [check_utc(test[key]) for key in DETAILS]
    assert accepted_at < submitted < observed < completed

    with (PACKAGE / filename).open(encoding='utf-8', newline='') as source:
        rows = list(csv.reader(source, delimiter='\t', strict=True))
    # The first separator ends the rectangular block. Do not treat metadata as missing data.
    boundary = rows.index(METADATA_MARKER)
    assert boundary == 4 and rows[0] == COLUMNS
    observation, county_total, grand_total = rows[1:boundary]
    assert dict(zip(COLUMNS, observation, strict=True)) == test['observation']
    assert observation[:5] == ['', COUNTY, COUNTY_CODE, YEAR, YEAR]
    assert test['observation_count'] == 1 and test['total_row_count'] == 2
    assert county_total == ['Total', COUNTY, COUNTY_CODE, '', ''] + observation[5:]
    assert grand_total == ['Total', '', '', '', ''] + observation[5:]
    assert all(value.replace('.', '', 1).isdigit() for value in observation[5:])
    assert int(observation[5]) > 9
    assert not test['suppression_flag_present_on_observation']
    assert not test['unreliable_rate_flag_present_on_observation']

    # Join publisher-wrapped footer lines for inspection only. Never rewrite the TSV.
    footer_rows = rows[boundary + 1:]
    assert all(len(row) == 1 for row in footer_rows)
    footer = ' '.join(row[0] for row in footer_rows)
    footer_checks = [
        'Dataset: ' + DATABASE, f'States: {COUNTY} ({COUNTY_CODE})', 'Year/Month: ' + YEAR,
        'Group By: County; Year', 'Show Totals: True', 'Show Zero Values: False',
        'Show Suppressed: True', 'Calculate Rates Per: 100,000',
        'Query Date: ' + test['publisher_query_date_literal'], 'Suggested Citation:',
        'released in 2026.', 'Caveats:', 'These deaths will not be updated on the final mortality datasets.',
    ]
    for fragment in footer_checks + cause_description:
        assert fragment in footer, (filename, fragment)
    assert ('MCD - ICD-10 Codes:' in footer) == bool(drug_code)
    print(f'{filename}: verified one county-year and two total rows; {verified[filename][0]:,} bytes.')
    return completed


def main():
    """Check the three exports, agreement, public page captures and release labels."""
    verified = check_manifest()
    provenance = json.loads(PROVENANCE.read_bytes())
    assert provenance['question'] == 'Q-010' and provenance['authorization_question'] == 'Q-005'
    dataset = provenance['dataset']
    assert dataset['title'] == DATABASE and dataset['publisher_status'] == 'current final'
    assert dataset['public_form_url'] == PUBLIC_FORM and dataset['public_entry_url'] == FINAL_ENTRY
    scope = provenance['test_scope']
    assert scope['county_of_residence'] == COUNTY and scope['county_fips'] == COUNTY_CODE
    assert scope['year_of_death'] == YEAR and scope['test_inputs_only']
    shared = provenance['shared_form_settings']
    assert shared['codes-D157.V9'] == [COUNTY_CODE] and shared['codes-D157.V1'] == [YEAR]
    assert shared['all_population_groups_combined']
    assert all(selection == ['*All*'] for selection in shared['all_value_selectors'].values())
    assert shared['show_totals'] and shared['show_suppressed_values'] and not shared['show_zero_values']
    agreement = provenance['agreement']
    assert agreement['rendered_text_file'] == AGREEMENT and agreement['public_url'] == FINAL_ENTRY
    assert agreement['text_captured_before_acceptance']
    assert agreement['acceptance_result'] == 'request form opened successfully'
    assert verified[AGREEMENT] == (agreement['bytes'], agreement['sha256'])
    assert AGREEMENT_USE in (PACKAGE / AGREEMENT).read_text()
    accepted_at = check_utc(agreement['acceptance_click_initiated_at_utc'])
    tests = provenance['tests']
    assert len(tests) == len(TESTS) and {test['id'] for test in tests} == TESTS.keys()
    last_download = max(check_export(test, verified, accepted_at) for test in tests)

    pages = provenance['public_page_captures']
    assert len(pages) == len(PAGE_ADDRESSES) and {page['file'] for page in pages} == PAGE_ADDRESSES.keys()
    for page in pages:
        assert verified[page['file']] == (page['bytes'], page['sha256'])
        assert page['url'] == PAGE_ADDRESSES[page['file']]
        assert check_utc(page['observed_at_utc']) > last_download
    assert GENERAL_RULE in (PACKAGE / DATA_USE_PAGE).read_text()
    index_text = (PACKAGE / INDEX_PAGE).read_text()
    provisional, final = index_text.split('Current Final Multiple Cause of Death Data')
    assert 'Provisional Multiple Cause of Death Data' in provisional and PAGE_LABELS[0] in provisional
    assert all(label in final.split('Archive Final')[0] for label in PAGE_LABELS[1:])
    print('Eight manifest hashes verified. Agreement precedes all three submissions. '
          'Index documents two current final databases and a provisional database.')


if __name__ == '__main__':
    main()
