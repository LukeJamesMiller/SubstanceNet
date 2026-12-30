"""Reconstruct each CDC PLACES county export independently from its long table."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import io
import json
import re
from time import monotonic

from cdc_places import EVIDENCE, ROW, SNAPSHOTS, save_json
from census_health_insurance import screen

ESTIMATES = ('Data_Value', 'Low_Confidence_Limit', 'High_Confidence_Limit')
POPULATIONS = ('TotalPopulation', 'TotalPop18plus')
LONG = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable',
        'value_as_published', 'value', 'value_flag', 'source_release', 'source_record')
MANIFEST = 'manifest.json'
SUPPRESSION = 'Estimates suppressed for population less than 50'


def checksum(path):
    """Stream a file into SHA-256 without changing its bytes."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def county_roster(directory, year):
    """Read the survey-year reference roster, not an inferred PLACES vintage."""
    path = directory.parent / 'row_01' / f'annual-geographies-{year}.csv.gz'
    with gzip.open(path, 'rt', newline='') as stream:
        codes = {record['geo_code'] for record in csv.DictReader(stream) if record['geo_type'] == 'county'}
    assert len(codes) > 3100
    return codes


def derive_file(path, reference):
    """Retain all descriptors and emit one cell per measure, bound and population field."""
    start = monotonic()
    sidecar = json.loads(path.with_suffix('.csv.sidecar.json').read_text())
    assert checksum(path) == sidecar['sha256']
    edition = path.stem[-4:]
    profile_path = EVIDENCE / f'profile-{edition}.body'
    assert checksum(profile_path) == sidecar['terms_file']['sha256']
    profile = json.loads(profile_path.read_text())
    descriptions = {item['name']:item.get('description', '') for item in profile['columns'] if 'computationStrategy' not in item}
    measures = [name for name in (*ESTIMATES, *POPULATIONS) if name in descriptions]
    descriptors = [name for name in descriptions if name not in measures]
    population_years = {}
    for name in measures:
        if name in POPULATIONS:
            population_years[name] = re.search(r'census (\d{4}) estimates', descriptions[name])[1]
    table = path.with_suffix('.long.csv.gz')
    flags = Counter()
    exceptions = defaultdict(set)
    identifiers = Counter()
    years = Counter()
    footnotes = Counter()
    variables = {}
    with path.open(encoding='utf-8-sig', newline='') as original, gzip.GzipFile(str(table), 'wb', compresslevel=3, mtime=0) as compressed, io.TextIOWrapper(compressed, encoding='utf-8', newline='') as output:
        reader = csv.DictReader(original)
        assert reader.fieldnames == list(descriptions)
        writer = csv.writer(output)
        writer.writerow((*LONG, *descriptors))
        for position, record in enumerate(reader, 1):
            year = record['Year']
            years[year] += 1
            national = record['StateAbbr'] == 'US'
            code = record.get('LocationID', '')
            identifiers['national' if national else 'county with code' if code else 'county without code'] += 1
            if not national and code:
                assert re.fullmatch(r'[0-9]{5}', code)
                if year not in reference:
                    reference[year] = county_roster(path.parent, year)
                if code not in reference[year]:
                    exceptions[year].add(code)
            symbol = record['Data_Value_Footnote_Symbol']
            assert symbol in ('', '#', '*') and (symbol == '*') == (record['Data_Value_Footnote'] == SUPPRESSION)
            footnotes[symbol] += 1
            assert record['Data_Value_Unit'] == '%'
            context = [record[name] for name in descriptors]
            for name in measures:
                population = name in population_years
                period = population_years.get(name, year)
                variable = name if population else ':'.join((record['MeasureId'], record['DataValueTypeID'], name))
                text = record[name]
                number = text.replace(',', '') if population else text
                if population:
                    assert not text or re.fullmatch(r'\d+|\d{1,3}(,\d{3})+', text)
                else:
                    assert not text or re.fullmatch(r'\d+(\.\d+)?', text)
                if not population and symbol == '*':
                    assert not text
                    flag = 'suppressed_by_source'
                elif not text:
                    flag = 'missing_in_source'
                else:
                    flag = 'observed' if population else 'modeled_by_source'
                flags[flag] += 1
                if variable not in variables:
                    variables[variable] = dict(column=name, definition=descriptions[name], unit='persons' if population else '%',
                        measure=None if population else record['Measure'], estimate_type=None if population else record['Data_Value_Type'])
                writer.writerow(('national' if national else 'county', code, 'not stated', period+'-01-01', period+'-12-31',
                    variable, text, number, flag, sidecar['release'], position, *context))
            if position % 50000 == 0:
                print(f'{edition}: wrote {position} source records in {monotonic()-start:.1f}s', flush=True)
    assert years == sidecar['records_by_survey_year']
    # Read the saved output, not the writer buffers. Rebuild every source field in order.
    checked = Counter()
    with path.open(encoding='utf-8-sig', newline='') as original, gzip.open(table, 'rt', newline='') as derived:
        rebuilt = csv.DictReader(derived)
        for position, record in enumerate(csv.DictReader(original), 1):
            for name in measures:
                cell = next(rebuilt)
                assert cell['source_record'] == str(position) and variables[cell['variable']]['column'] == name
                assert cell['value_as_published'] == record[name]
                assert all(cell[key] == record[key] for key in descriptors)
                checked[cell['value_flag']] += 1
        assert next(rebuilt, None) is None and checked == flags
    assert flags['suppressed_by_source'] == len(ESTIMATES) * footnotes['*']
    dictionary = table.with_suffix('.dictionary.json')
    issues = table.with_suffix('.issues.json')
    save_json(dictionary, variables)
    save_json(issues, dict(original=path.name, original_sha256=sidecar['sha256'], survey_year_counts=years,
        geography=identifiers, survey_year_roster_exceptions={year:sorted(codes) for year,codes in exceptions.items()},
        footnote_record_counts=footnotes, value_flag_counts=flags, population_reference_years=population_years,
        notes='No boundary vintage inferred. Confidence limits are not margins of error. National records are not county observations.'))
    print(f'{edition}: reconstructed {position} records and {sum(checked.values())} cells in {monotonic()-start:.1f}s', flush=True)
    return table, dictionary, issues


def derive(label):
    """Register checked outputs for every original in the selected snapshot."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / MANIFEST).read_text())
    reference = {}
    for path in sorted(directory.glob('*.csv')):
        for output in derive_file(path, reference):
            screen(output.read_bytes())
            manifest['files'][output.name] = checksum(output)
        save_json(directory / MANIFEST, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
