"""Validate and losslessly reshape the CDC MIOV county product, not the incumbent series."""
import argparse
import calendar
from collections import Counter, defaultdict
import csv
from datetime import date, datetime
from decimal import Decimal
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
from xml.etree import ElementTree
from zipfile import ZipFile

from fetch_miov import SECRET

SOURCE = Path('psx4-wq38.csv')
EVIDENCE = Path('miov-evidence')
SOURCE_RECEIPT = EVIDENCE / 'psx4-wq38.csv.receipt.json'
PROFILE = EVIDENCE / 'psx4-wq38.profile.json'
PROFILE_RECEIPT = EVIDENCE / 'psx4-wq38.profile.original-receipt.json'
WORKBOOK = EVIDENCE / 'Injury_DataDictionary.xlsx'
WORKBOOK_RECEIPT = WORKBOOK.with_suffix('.xlsx.receipt.json')
DERIVED = Path('psx4-wq38.long.csv.gz')
VARIABLES = Path('psx4-wq38.variables.json')
ISSUES = Path('psx4-wq38.issues.json')
RELEASE = 'psx4-wq38; annual analysis 2026-05-14; TTM analysis 2026-12-07'
FIELDS = ('GEOID', 'NAME', 'ST_GEOID', 'ST_NAME', 'Intent', 'Period', 'Count', 'Rate', 'Rate_M', 'Rate_M_CI', 'Data_As_Of', 'TTM_Date_Range')
LONG_FIELDS = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable', 'value_as_published', 'value', 'value_flag', 'source_release', 'source_row_number')
INTENTS = {'All_Homicide', 'All_Suicide', 'Drug_OD', 'FA_Deaths', 'FA_Homicide', 'FA_Suicide'}
NUMERIC = re.compile(r'[0-9]+(?:\.[0-9]+)?')
INTERVAL = re.compile(r'([0-9]+(?:\.[0-9]+)?)-([0-9]+(?:\.[0-9]+)?)')
PERIODS = {str(year): 3141 for year in range(2020, 2025)} | {'2019': 3142, 'TTM': 3142}
ANALYSIS_DATES = {'annual': date(2026, 5, 14), 'TTM': date(2026, 12, 7)}
OVERDOSE_TTM = 'June, 2025 to May, 2026'
OTHER_TTM = 'August, 2025 to July, 2026'
COUNT_MARKERS = {'1-9', '10-50'}
UNSTABLE = '-999'
US_JURISDICTIONS = set(('01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 '
                        '25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 '
                        '47 48 49 50 51 53 54 55 56').split())
OVERDOSE_EXPECTED = {
    # period: (non-modeled rate, modeled numeric rate, modeled unstable rate)
    '2019': (1555, 1431, 156), '2020': (1646, 1372, 123), '2021': (1724, 1327, 90),
    '2022': (1721, 1325, 95), '2023': (1708, 1333, 100), '2024': (1590, 1422, 129),
    'TTM': (1283, 1710, 149),
}
SPREADSHEET = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
COUNTY_SHEET = 'xl/worksheets/sheet4.xml'
COUNTY_SHEET_TITLE = 'Mapping Injury, Overdose, and Violence - County'
CITATION = ('Centers for Disease Control and Prevention, National Center for Injury Prevention and Control. '
            'Mapping Injury, Overdose, and Violence - County. https://data.cdc.gov/d/psx4-wq38. '
            'Accessed 2026-12-10 UTC. No CDC endorsement is implied.')
UNITS = {
    'GEOID': 'identifier', 'NAME': 'text', 'ST_GEOID': 'identifier', 'ST_NAME': 'text',
    'Intent': 'category', 'Period': 'category', 'Count': 'deaths',
    'Rate': 'deaths per 100,000 people', 'Rate_M': 'binary indicator',
    'Rate_M_CI': 'deaths per 100,000 people', 'Data_As_Of': 'date', 'TTM_Date_Range': 'text',
}
FIELD_NOTES = {
    'Count': 'CDC represents withheld exact counts as ranges 1-9 and 10-50. Preserve both strings. The dictionary does not give the rule for 10-50.',
    'Rate': '-999: Unstable Rate. Dictionary does not establish crude versus age-adjusted rates or the population denominator vintage.',
    'Rate_M': 'Applies to Rate and its modeled credible interval, not to Count or the whole record.',
    'Rate_M_CI': '-999: Unstable Rate. No credible interval probability is given. Blank on records with Rate_M=0.',
    'TTM_Date_Range': 'Blank on annual rows. The rolling period differs by outcome.',
}


def write_json(path, data):
    """Write new metadata without replacing an existing record."""
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, indent=2)
        stream.write('\n')


def check_evidence(path, receipt_path):
    """Verify the complete saved response against its receipt and scan text for credentials."""
    data = path.read_bytes()
    receipt = json.loads(receipt_path.read_text())
    assert len(data) == receipt.get('bytes', receipt.get('bytes_read')) and hashlib.sha256(data).hexdigest() == receipt['sha256'], path.name
    assert not SECRET.search(data), path.name
    assert receipt['status'] == 200 and receipt.get('complete_transfer', True), path.name
    return receipt['sha256']


def read_dictionary(workbook):
    """Check the original XLSX and read exact descriptions and notes from the county sheet."""
    with ZipFile(workbook) as archive:
        assert archive.testzip() is None
        for name in archive.namelist():
            assert not SECRET.search(archive.read(name)), name
        strings = []
        if 'xl/sharedStrings.xml' in archive.namelist():
            shared = ElementTree.fromstring(archive.read('xl/sharedStrings.xml'))
            for item in shared:
                strings.append(''.join(node.text or '' for node in item.iter(SPREADSHEET + 't')))
        worksheet = ElementTree.fromstring(archive.read(COUNTY_SHEET))
    cells = {}
    for cell in worksheet.iter(SPREADSHEET + 'c'):
        value = cell.findtext(SPREADSHEET + 'v')
        if cell.get('t') == 's':
            value = strings[int(value)]
        elif cell.get('t') == 'inlineStr':
            value = ''.join(node.text or '' for node in cell.iter(SPREADSHEET + 't'))
        if value is not None:
            cells[cell.attrib['r']] = value
    assert cells['A1'] == COUNTY_SHEET_TITLE and cells['A4'] == 'Column Name'
    variables = []
    for index, field in enumerate(FIELDS, start=5):
        assert cells[f'A{index}'] == field
        variables.append({'variable': field, 'source_name': field, 'definition': cells[f'B{index}'],
                          'unit': UNITS[field], 'publisher_notes': cells.get(f'C{index}', ''),
                          'notes': FIELD_NOTES.get(field, '')})
    assert 'Drug_OD: deaths from unintentional or undetermined intent drug overdose' in cells['C9']
    assert cells['C12'] == cells['C14'] == '-999: Unstable Rate'
    assert cells['C13'] == '1: Modeled\n0: Not modeled'
    return variables


def period_bounds(row):
    """Derive time bounds only from the reported year or trailing-month range."""
    period = row['Period']
    range_text = row['TTM_Date_Range']
    if period != 'TTM':
        assert period in PERIODS and range_text == ''
        return date(int(period), 1, 1), date(int(period), 12, 31)
    assert range_text == (OVERDOSE_TTM if row['Intent'] == 'Drug_OD' else OTHER_TTM)
    first_month, last_month = range_text.split(' to ')
    start = datetime.strptime(first_month, '%B, %Y').date()
    end = datetime.strptime(last_month, '%B, %Y').date()
    assert (end.year - start.year) * 12 + end.month - start.month == 11
    return start, end.replace(day=calendar.monthrange(end.year, end.month)[1])


def cell_value(column, text, modeled):
    """Separate literal text from numeric values without inferring any withheld observation."""
    if column == 'Count' and text in {'1-9', '10-50'}:
        return '', 'suppressed_by_source'
    if column in {'Rate', 'Rate_M_CI'} and text == '-999':
        return '', 'unstable_rate_in_source'
    if not text:
        assert column in {'Rate_M_CI', 'TTM_Date_Range'}
        return '', 'not_applicable_in_source'
    if column in {'Rate', 'Rate_M_CI'} and modeled:
        return text if column == 'Rate' else '', 'modeled_by_source'
    if column in {'Count', 'Rate', 'Rate_M'}:
        # Rate_M is a publisher indicator; its value never reclassifies the Count.
        return text, 'observed'
    return '', 'observed'


def check_record(row):
    """Check identifiers, published markers, rate forms, and individual field relationships."""
    assert None not in row and None not in row.values()
    assert re.fullmatch('[0-9]{5}', row['GEOID']) and re.fullmatch('[0-9]{2}', row['ST_GEOID'])
    assert row['GEOID'].startswith(row['ST_GEOID']) and row['NAME'] and row['ST_NAME']
    assert row['Intent'] in INTENTS and row['Period'] in PERIODS
    assert row['Count'] in {'1-9', '10-50'} or re.fullmatch('[0-9]+', row['Count'])
    assert row['Rate_M'] in {'0', '1'}
    assert row['Rate'] == '-999' or NUMERIC.fullmatch(row['Rate'])
    assert datetime.strptime(row['Data_As_Of'], '%m/%d/%Y').date() == ANALYSIS_DATES['TTM' if row['Period'] == 'TTM' else 'annual']
    if row['Rate_M'] == '0':
        assert not row['Rate_M_CI'] and row['Rate'] != '-999' and row['Count'] not in {'1-9', '10-50'}
    elif row['Rate'] == '-999':
        assert row['Rate_M_CI'] == '-999'
    else:
        interval = INTERVAL.fullmatch(row['Rate_M_CI'])
        assert interval and Decimal(interval[1]) <= Decimal(interval[2])
    return period_bounds(row)


def reconstruct(source, derived):
    """Rebuild the original parsed cell matrix from the long file and compare in source order."""
    with gzip.open(derived, 'rt', encoding='utf-8', newline='') as long_file, source.open(encoding='utf-8', newline='') as original:
        published = csv.reader(original, strict=True)
        assert next(published) == list(FIELDS)
        reshaped = csv.DictReader(long_file, strict=True)
        assert tuple(reshaped.fieldnames) == LONG_FIELDS
        for ordinal, row in enumerate(published, start=1):
            source_row = dict(zip(FIELDS, row, strict=True))
            start, end = period_bounds(source_row)
            cells = []
            for column in FIELDS:
                long_row = next(reshaped)
                assert long_row['variable'] == column and int(long_row['source_row_number']) == ordinal
                cells.append(long_row['value_as_published'])
                assert long_row['geo_type'] == 'county' and long_row['geo_code'] == row[0]
                assert long_row['geo_vintage'] == '' and long_row['source_release'] == RELEASE
                assert long_row['period_start'] == start.isoformat() and long_row['period_end'] == end.isoformat()
                numeric, flag = cell_value(column, source_row[column], source_row['Rate_M'] == '1')
                assert (long_row['value'], long_row['value_flag']) == (numeric, flag)
            assert cells == row, ordinal
        assert next(reshaped, None) is None
    return ordinal


def compare_counties(reference_directory, geoids_by_ending_year):
    """List unmatched codes without assigning a geographic vintage or remapping codes."""
    results = {}
    for year, cdc_codes in sorted(geoids_by_ending_year.items()):
        path = reference_directory / f'annual-geographies-{year}.csv.gz'
        if not path.is_file():
            results[year] = {'row_1_same_year_result': 'No same-year reference file', 'cdc_ids': len(cdc_codes)}
            continue
        reference = set()
        with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
            for row in csv.DictReader(stream):
                if row['geo_type'] == 'county':
                    reference.add(row['geo_code'])
        assert len(reference) > 3000
        results[year] = {'cdc_ids': len(cdc_codes), 'row_1_ids': len(reference), 'cdc_codes_not_in_row_1': sorted(cdc_codes - reference)}
    return results


def derive(input_directory, output_directory, reference_directory):
    """Generate a supplemental table locally and verify every reshaped cell."""
    source = input_directory / SOURCE
    workbook = input_directory / WORKBOOK
    profile_path = input_directory / PROFILE
    source_hash = check_evidence(source, input_directory / SOURCE_RECEIPT)
    dictionary_hash = check_evidence(workbook, input_directory / WORKBOOK_RECEIPT)
    profile_hash = check_evidence(profile_path, input_directory / PROFILE_RECEIPT)
    dictionary = read_dictionary(workbook)
    profile = json.loads(profile_path.read_text())
    assert profile['id'] == 'psx4-wq38' and profile['licenseId'] == 'USGOV_WORKS'
    assert profile['license'] == {'name': 'Public Domain U.S. Government',
                                  'termsLink': 'https://www.usa.gov/government-works'}
    assert 'When there are 1-9 deaths in an area, CDC uses a Bayesian model to calculate rates.' in profile['description']
    assert tuple(column['name'] for column in profile['columns']) == FIELDS
    derived = output_directory / DERIVED
    issues = output_directory / ISSUES
    variables = output_directory / VARIABLES
    assert not any(path.exists() for path in (derived, issues, variables)), 'Output already exists'
    by_period = Counter()
    overdose = Counter()
    flags = Counter()
    markers = Counter()
    overdose_count_status = Counter()
    all_count_status = Counter()
    geoids_by_group = defaultdict(set)
    state_codes_by_group = defaultdict(set)
    identifiers = set()
    geoids_by_ending_year = defaultdict(set)
    with source.open(newline='', encoding='utf-8') as original, derived.open('xb') as output:
        rows = csv.DictReader(original, strict=True)
        assert tuple(rows.fieldnames) == FIELDS
        with gzip.GzipFile(filename='', mode='wb', fileobj=output, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as text:
                writer = csv.writer(text, lineterminator='\n')
                writer.writerow(LONG_FIELDS)
                for ordinal, row in enumerate(rows, start=1):
                    start, end = check_record(row)
                    identifier = (row['GEOID'], row['Intent'], start, end)
                    assert identifier not in identifiers
                    identifiers.add(identifier)
                    geoids_by_ending_year[end.year].add(row['GEOID'])
                    group = (row['Period'], row['Intent'])
                    by_period[group] += 1
                    geoids_by_group[group].add(row['GEOID'])
                    state_codes_by_group[group].add(row['ST_GEOID'])
                    modeled = row['Rate_M'] == '1'
                    count = row['Count']
                    count_status = count if count in COUNT_MARKERS | {'0'} else 'positive_integer'
                    all_count_status[modeled, count_status] += 1
                    if row['Intent'] == 'Drug_OD':
                        overdose[row['Period'], modeled, row['Rate'] == UNSTABLE] += 1
                        overdose_count_status[row['Period'], modeled, count_status] += 1
                    for column in FIELDS:
                        published = row[column]
                        if published in {'1-9', '10-50', '-999', ''}:
                            markers[column, published] += 1
                        number, flag = cell_value(column, published, modeled)
                        flags[flag] += 1
                        writer.writerow(('county', row['GEOID'], '', start, end, column, published, number, flag, RELEASE, ordinal))
    assert set(by_period) == {(period, intent) for period in PERIODS for intent in INTENTS}
    assert all(count == PERIODS[period] for (period, intent), count in by_period.items())
    for (period, intent), codes in geoids_by_group.items():
        assert codes == geoids_by_group[period, 'Drug_OD'], (period, intent)
        assert state_codes_by_group[period, intent] == US_JURISDICTIONS
    expected_overdose = Counter()
    for period, counts in OVERDOSE_EXPECTED.items():
        expected_overdose[period, False, False], expected_overdose[period, True, False], expected_overdose[period, True, True] = counts
    assert overdose == expected_overdose
    assert ordinal == int(profile['columns'][0]['cachedContents']['count']) == 131934
    assert markers['Count', '1-9'] == 71516 and markers['Count', '10-50'] == 51
    assert markers['Count', '1-9'] + markers['Count', '10-50'] == flags['suppressed_by_source'] == 71567
    assert markers['Rate', '-999'] == markers['Rate_M_CI', '-999'] == 6797
    assert flags['unstable_rate_in_source'] == 2 * 6797
    assert flags['not_applicable_in_source'] == markers['Rate_M_CI', ''] + markers['TTM_Date_Range', '']
    assert sum(flags.values()) == ordinal * len(FIELDS) == 1583208
    assert reconstruct(source, derived) == ordinal
    assert [item['variable'] for item in dictionary] == list(FIELDS)
    inputs = {str(SOURCE): source_hash, str(WORKBOOK): dictionary_hash, str(PROFILE): profile_hash}
    write_json(variables, {'input_sha256': inputs, 'release': RELEASE, 'citation': CITATION, 'variables': dictionary})
    write_json(issues, {
        'input_sha256': inputs, 'derived_sha256': hashlib.sha256(derived.read_bytes()).hexdigest(), 'citation': CITATION,
        'source_rows': ordinal, 'derived_rows': sum(flags.values()), 'parsed_cell_reconstruction': 'exact equality in source order',
        'rows_by_period_and_intent': [{'period': period, 'intent': intent, 'rows': count} for (period, intent), count in sorted(by_period.items())],
        'overdose_rows_by_period_and_rate_status': [{'period': period, 'model_flag': int(modeled), 'unstable_rate': unstable, 'rows': count} for (period, modeled, unstable), count in sorted(overdose.items())],
        'overdose_counts_by_period_and_rate_flag': [{'period': period, 'rate_model_flag': int(modeled), 'published_count_category': category, 'rows': count} for (period, modeled, category), count in sorted(overdose_count_status.items())],
        'counts_by_rate_flag_all_outcomes': [{'rate_model_flag': int(modeled), 'published_count_category': category, 'rows': count} for (modeled, category), count in sorted(all_count_status.items())],
        'marker_counts': [{'field': column, 'marker': marker, 'cells': count} for (column, marker), count in sorted(markers.items())],
        'flag_counts': dict(flags), 'geography': 'County of residence across 50 states and DC for each period and outcome. Publisher did not identify a county boundary vintage. geo_vintage is blank. Row 1 comparison is diagnostic only and uses the period ending year; codes remain unchanged.',
        'row_1_diagnostics': compare_counties(reference_directory, geoids_by_ending_year),
        'new_flags': {'unstable_rate_in_source': 'Publisher-defined -999. Not a numeric estimate or an observed zero.', 'not_applicable_in_source': 'Blank credible interval for an unmodeled record or blank trailing range for an annual record.'},
        'coverage': 'Annual 2019–2024. No annual 2025. Drug_OD TTM June 2025–May 2026; others August 2025–July 2026. Entire CSV kept and reshaped.',
        'method_break': 'Drug_OD is unintentional or undetermined overdoses only. Published rate does not establish age adjustment, denominator vintage, credible interval probability, or comparability with incumbent NCHS model. No estimates computed or appended to incumbent data.',
        'suppression': 'Count ranges 1-9 and 10-50 withhold exact counts. The workbook does not establish why 10-50 is used. The model flag is preserved independently of the marker and may appear on precisely published counts; infer neither from the other.',
    })
    print(f'{ordinal} source rows; {sum(flags.values())} long rows; exact cell reconstruction; {flags["suppressed_by_source"]} suppression markers')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-directory', required=True, type=Path)
    parser.add_argument('--output-directory', required=True, type=Path)
    parser.add_argument('--row-1-reference-directory', required=True, type=Path)
    args = parser.parse_args()
    derive(args.input_directory, args.output_directory, args.row_1_reference_directory)
