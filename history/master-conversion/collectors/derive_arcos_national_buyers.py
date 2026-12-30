"""Recover the national purchase summaries in ten DEA ARCOS combined volumes."""
import argparse
import csv
from decimal import Decimal
import json
import re
import subprocess
from tempfile import TemporaryDirectory

from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_arcos_buyers import ACTIVITY, HEADER, NATIONAL, ROW_PATTERN
from derive_arcos_later_combined import build_extractor, FOOTER
from derive_arcos_state_quarters import ROW
from profile_arcos_sections import OUTPUT as PAGE_INDEX

EXPECTED = dict(zip(range(2016, 2026), (126, 137, 69, 70, 67, 70, 68, 70, 64, 59), strict=True))
REVERSED = (2022, 2024)
TITLE = 'UNITED STATES SUMMARY FOR RETAIL DRUG PURCHASES'
SUFFIX = ' BY GRAMS WT'
WRAPPED = 'DRONABINOL IN AN ORAL SOLUTION IN FDA APPROVED DRUG'
UNITS = ('registrants', 'grams', 'grams per registrant')


def headings(year):
    """Keep the exact count heading, including the source's singular or plural spelling."""
    count = 'BUYERS' if year <= 2017 else 'NUMBER OF REGISTRANT SOLD TO'
    if year in REVERSED:
        count = 'NUMBER OF REGISTRANTS SOLD TO'
    return (count, 'TOTAL GRAMS', 'AVG GRAMS')


def parse_section(path, executable, year, section):
    """Account for every nonblank line of the indexed national section."""
    pages = subprocess.check_output([executable, path]).decode().split('\f')
    title = TITLE + SUFFIX if year <= 2017 else TITLE
    prefix = 'DRUG CODE DRUG NAME' if year in REVERSED else 'DRUG NAME DRUG CODE'
    header = ' '.join((prefix, *headings(year)))
    records = []
    activity = None
    for page in range(section['first_page'], section['last_page'] + 1):
        lines = [' '.join(line.split()) for line in pages[page-1].splitlines() if line.strip()]
        assert re.search(r'ARCOS 3 - REPORT 0?7\b', lines[0]) and f'01/01/{year} TO 12/31/{year}' in lines[0]
        assert lines[1] == title
        body = iter(lines[2:])
        for line in body:
            if line in (NATIONAL, header) or FOOTER.fullmatch(line):
                continue
            if ACTIVITY in line:
                area, activity = line.split(ACTIVITY)
                assert area.strip() in (NATIONAL, '')
                activity = activity.strip()
                continue
            if line == WRAPPED:
                continuation = next(body)
                assert year == 2017 and continuation.startswith('PRODUCT (SYNDROS - CII)')
                line += ' ' + continuation
            match = ROW_PATTERN.fullmatch(line)
            assert match and activity, (year, page, line)
            name, code, *values = match.groups()
            records.append((str(page), activity, code, name or '', values))
    assert len(records) == EXPECTED[year] and len({record[1] for record in records}) == 6
    assert len({(record[1], record[2]) for record in records}) == len(records)
    return records


def write_table(path, year, records, checksum, release):
    """Write all three printed measures, then reconstruct each parsed row in order."""
    table = path.with_suffix('.rpt7.long.csv')
    dictionary_path = path.with_suffix('.rpt7.variables.json')
    issues_path = path.with_suffix('.rpt7.issues.json')
    dictionary = {}
    zeros = 0
    with table.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(HEADER)
        for page, activity, code, name, values in records:
            for column, unit, raw in zip(headings(year), UNITS, values, strict=True):
                variable = f'ARCOS Report 7: {activity}: {code}: {name}: {column}'
                dictionary[variable] = dict(source_name=column, unit=unit, business_activity=activity, drug_code=code,
                                            drug_name=name, definition=TITLE + (SUFFIX if year <= 2017 else ''))
                numeric = raw.replace(',', '')
                zeros += Decimal(numeric) == 0
                writer.writerow(('national', NATIONAL, 'not stated', f'{year}-01-01', f'{year}-12-31', variable,
                                 raw, numeric, 'observed', release, page, activity, code, name, column))
    with table.open(newline='') as stream:
        reader = csv.DictReader(stream)
        for page, activity, code, name, values in records:
            for column, raw in zip(headings(year), values, strict=True):
                cell = next(reader)
                assert (cell['pdf_page'], cell['geo_code'], cell['business_activity'], cell['drug_code'], cell['drug_name'],
                        cell['source_column'], cell['value_as_published']) == (page, NATIONAL, activity, code, name, column, raw)
                assert cell['variable'] in dictionary and cell['value_flag'] == 'observed'
        assert next(reader, None) is None
    save_json(dictionary_path, dictionary)
    save_json(issues_path, dict(source=path.name, source_sha256=checksum, records=len(records), cells=3*len(records),
                                activities=6, observed_zeros=zeros, suppression_markers=0,
                                identifier_headings_reversed_relative_to_values=year in REVERSED,
                                note='Annual national purchases by business activity. The average is printed, not recomputed. No absent activity-drug pair was filled.'))
    print(year, len(records), zeros, flush=True)
    return table, dictionary_path, issues_path


def derive(label):
    """Verify the original and section provenance before registering reconstructed tables."""
    directory = SNAPSHOTS / label / ROW
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    index = json.loads((directory / PAGE_INDEX).read_text())
    with TemporaryDirectory() as temporary:
        executable = build_extractor(temporary)
        for year in EXPECTED:
            if year > int(manifest['end_month'][:4]):
                continue
            path = directory / f'report_yr_{year}.pdf'
            checksum = digest(path.read_bytes())
            assert checksum == manifest['files'][path.name] == index[path.name]['sha256']
            section, = [entry for entry in index[path.name]['sections'] if entry['report'] == 7]
            records = parse_section(path, executable, year, section)
            release = json.loads(path.with_suffix('.pdf.sidecar.json').read_text())['release']
            for output in write_table(path, year, records, checksum, release):
                manifest['files'][output.name] = digest(output.read_bytes())
            save_json(manifest_path, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
