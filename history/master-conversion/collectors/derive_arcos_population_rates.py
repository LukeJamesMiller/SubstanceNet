"""Reconstruct Report 3 in the ten combined DEA ARCOS retail drug summary PDFs."""
import argparse
import csv
from decimal import Decimal
import gzip
import io
import json
import re
import subprocess
from tempfile import TemporaryDirectory

from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_arcos_later_combined import build_extractor, DATA_LINE, DRUG_LINE, FOOTER
from derive_arcos_state_quarters import HEADER, HEADINGS, PERIODS, ROW, TERRITORIES
from profile_arcos_sections import OUTPUT as PAGE_INDEX

TITLE = 'QUARTERLY DRUG DISTRIBUTION BY STATE PER 100K POPULATION'
EARLY_DRUG = re.compile(r'DRUG CODE:(\w+) DRUG NAME: (.+)')
CONTINUATIONS = {'1308.13(C)(3)]': ('2100', '21CFR'), 'DRUG PRODUCT (SYNDROS - CII)': ('7365', 'APPROVED')}
EXPECTED = {2016: (1570, 33), 2017: (1633, 36), 2018: (827, 15), 2019: (825, 15),
            2020: (826, 15), 2021: (825, 15), 2022: (825, 15), 2023: (813, 15),
            2024: (770, 14), 2025: (767, 14)}
CALC_COLUMNS = ('Q1 CALC GRAMS', 'Q2 CALC GRAMS', 'Q3 CALC GRAMS', 'Q4 CALC GRAMS', 'TOTAL GRAMS')
AGGREGATE_LABELS = {'U.S. TOTAL', 'US TOTAL'}
ROW_HEADER = HEADER + ('population_year_in_heading',)


def is_aggregate(label):
    """Two editions label the national row by drug. Other editions label it US TOTAL."""
    return label[0].isdigit() or label in AGGREGATE_LABELS


def parse_pages(path, executable, year, section, columns):
    """Retain source drug headings across page breaks and require one aggregate per block."""
    pages = subprocess.check_output([executable, path]).decode('utf-8').split('\f')
    records = {}
    totals = set()
    code = name = None
    heading_prefix = 'STATE NAME' if 2018 <= year <= 2022 else 'STATE'
    header = heading_prefix + ' ' + ' '.join(columns)
    for page in range(section['first_page'], section['last_page'] + 1):
        lines = [' '.join(line.split()) for line in pages[page - 1].splitlines() if line.strip()]
        title_position, = [position for position, line in enumerate(lines) if TITLE in line]
        banner = ' '.join(lines[:title_position + 1])
        assert f'01/01/{year} TO 12/31/{year}' in banner and re.search(r'ARCOS 3 - REPORT 0?3\b', banner)
        assert ('Population Year: 2010' in banner) == (year <= 2017)
        for line in lines[title_position + 1:]:
            if (year, page, line) == (2019, 429, "Apr 6, 2020 1 8:54:18 AM"):
                continue
            if line == header or FOOTER.fullmatch(line):
                continue
            if year == 2021 and page in (323, 328) and line == 'I_ ' + header:
                continue
            drug = EARLY_DRUG.fullmatch(line) or DRUG_LINE.fullmatch(line)
            if drug:
                code, name = drug.groups()
                continue
            if line in CONTINUATIONS:
                expected_code, ending = CONTINUATIONS[line]
                assert code == expected_code and name.endswith(ending)
                name += ' ' + line
                continue
            match = DATA_LINE.fullmatch(line)
            assert match and name and code not in totals, (page, line)
            label, *values = match.groups()
            if is_aggregate(label):
                assert not label[0].isdigit() or label.split()[0] == code
                totals.add(code)
            else:
                assert re.fullmatch('[A-Z ]+', label)
            key = (page, code, name, label)
            assert key not in records
            records[key] = values
    assert totals == {key[1] for key in records} and (len(records), len(totals)) == EXPECTED[year]
    return records


def write_rates(path, year, release, records, columns, checksum):
    """Write source rates as printed; verify every measurement and coordinate on reload."""
    table = path.with_suffix('.rpt3.long.csv.gz')
    dictionary = {}
    zeros = 0
    population_year = '2010' if year <= 2017 else 'not stated in heading'
    with table.open('wb') as output, gzip.GzipFile(filename='', fileobj=output, mode='wb', mtime=0) as compressed:
        with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(ROW_HEADER)
            for (page, code, name, label), values in records.items():
                geography = 'national' if is_aggregate(label) else 'territory' if label in TERRITORIES else 'state'
                variable = f'ARCOS Report 3: {code}: {name}'
                dictionary[variable] = dict(source_name=name, drug_code=code, definition=TITLE, unit='grams per 100,000 population')
                for raw, heading, (start, end) in zip(values, columns, PERIODS, strict=True):
                    numeric = raw.replace(',', '')
                    zeros += Decimal(numeric) == 0
                    writer.writerow((geography, label, 'not stated', f'{year}-{start}', f'{year}-{end}', variable,
                                     raw, numeric, 'observed', release, code, name, page, heading, population_year))
    rebuilt = {}
    with gzip.open(table, 'rt', newline='') as stream:
        for row in csv.DictReader(stream):
            key = (int(row['pdf_page']), row['drug_code'], row['drug_name'], row['geo_code'])
            cells = rebuilt.setdefault(key, [])
            assert row['source_column'] == columns[len(cells)] and row['variable'] in dictionary
            cells.append(row['value_as_published'])
    assert list(rebuilt.items()) == list(records.items()) and len(dictionary) == EXPECTED[year][1]
    variables = path.with_suffix('.rpt3.variables.json')
    issues = path.with_suffix('.rpt3.issues.json')
    save_json(variables, dictionary)
    save_json(issues, dict(source_sha256=checksum, source=path.name, records=len(records), measures=len(records)*len(columns),
                           zeros=zeros, suppression_markers=0, population_year_in_heading=population_year,
                           drug_codes=len(dictionary), national_rows=len(dictionary),
                           note='These are distribution rates. The printed annual column is not recomputed. Population year is not a boundary vintage.'))
    print(year, len(records), len(dictionary), zeros, flush=True)
    return table, variables, issues


def derive(label):
    """Check original bytes against both manifests before extracting any rate."""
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
            section, = [entry for entry in index[path.name]['sections'] if entry['report'] == 3]
            columns = CALC_COLUMNS if year == 2018 else HEADINGS[3]
            records = parse_pages(path, executable, year, section, columns)
            release = json.loads(path.with_suffix('.pdf.sidecar.json').read_text())['release']
            for output in write_rates(path, year, release, records, columns, checksum):
                manifest['files'][output.name] = digest(output.read_bytes())
            save_json(manifest_path, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
