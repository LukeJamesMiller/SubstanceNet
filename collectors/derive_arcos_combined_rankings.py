"""Reconstruct the ranked area records from Report 4 in each combined ARCOS volume."""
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
from derive_arcos_later_combined import build_extractor, DRUG_LINE, FOOTER
from derive_arcos_rankings import TITLE, COLUMNS, TOTAL, RANKED_ROW, VALUES
from derive_arcos_state_quarters import HEADER, ROW, TERRITORIES
from profile_arcos_sections import OUTPUT as PAGE_INDEX

LATER_TITLE = 'CUMULATIVE DISTRIBUTION BY STATE PER 100K POPULATION'
EARLY_COLUMNS = ('RANK', '2010 POP', 'TOTAL GRAMS', 'GRAMS/100K POP')
LATER_COLUMNS = ('RANK', 'STATE POPULATION', 'TOTAL GRAMS', 'TOTAL GRAMS/100K POPULATION')
UNITS = ('rank', 'persons', 'grams', 'grams per 100,000 population')
EXPECTED = {2016: (1570, 33), 2017: (1618, 35), 2018: (827, 15), 2019: (825, 15),
            2020: (826, 15), 2021: (825, 15), 2022: (825, 15), 2023: (813, 15),
            2024: (770, 14), 2025: (767, 14)}
EARLY_HEADING = re.compile(r'DRUG CODE:(\w+)(.*?)DRUG NAME:(.*)')
AGGREGATE = re.compile(r'(.+?) ' + VALUES)
CONTINUATION = '1308.13(C)(3)]'
FOOTER_2021 = 'Apr 7, 2022 1 1:53:02 PM'


def parse_section(path, executable, year, section):
    """Require a recognized role for each nonempty line, and verify printed rank sequences."""
    pages = subprocess.check_output([executable, path]).decode().split('\f')
    records = []
    totals = set()
    ranks = {}
    heading = code = name = None
    title = TITLE if year <= 2017 else LATER_TITLE
    area_header = 'STATE NAME' if year < 2023 else 'STATE'
    columns = COLUMNS if year <= 2017 else 'RANK ' + area_header + ' ' + ' '.join(LATER_COLUMNS[1:])
    for page in range(section['first_page'], section['last_page'] + 1):
        lines = [' '.join(line.split()) for line in pages[page-1].splitlines() if line.strip()]
        assert f'01/01/{year} TO 12/31/{year}' in lines[0] and re.search(r'ARCOS 3 - REPORT 0?4\b', lines[0])
        assert lines[1] == title
        for line in lines[2:]:
            if line == columns or FOOTER.fullmatch(line) or (year == 2021 and line == FOOTER_2021):
                continue
            early = EARLY_HEADING.fullmatch(line)
            later = DRUG_LINE.fullmatch(line)
            if early or later:
                heading = line
                code = (early or later)[1]
                name = early[3] if early else later[2]
                continue
            if line == CONTINUATION:
                assert year == 2016 and code == '2100' and name.endswith('21CFR')
                heading += ' ' + line
                name += ' ' + line
                continue
            assert code and code not in totals, (year, page, line)
            ranked = RANKED_ROW.fullmatch(line)
            if ranked:
                rank, label, *values = ranked.groups()
                assert int(rank) == ranks.get(code, 0) + 1
                ranks[code] = int(rank)
                values.insert(0, rank)
            else:
                aggregate = AGGREGATE.fullmatch(line)
                assert aggregate, (year, page, line)
                label, *values = aggregate.groups()
                assert label in (TOTAL, 'US TOTAL', f'{code} - {name} - Total'), (year, page, label)
                totals.add(code)
            records.append((page, code, name, heading, label, values))
    assert set(ranks) == totals and (len(records), len(totals)) == EXPECTED[year]
    return records


def write_table(path, year, records, checksum, release):
    """Keep the population reference date separate from the distribution year."""
    table = path.with_suffix('.rpt4.long.csv.gz')
    dictionary = {}
    columns = EARLY_COLUMNS if year <= 2017 else LATER_COLUMNS
    title = TITLE if year <= 2017 else LATER_TITLE
    zeros = cells = ranks = undated = 0
    with table.open('wb') as binary, gzip.GzipFile(filename='', fileobj=binary, mode='wb', mtime=0) as compressed:
        with io.TextIOWrapper(compressed, newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(HEADER + ('source_drug_heading',))
            for page, code, name, heading, label, values in records:
                ranked = len(values) == len(columns)
                ranks += ranked
                geography = 'national' if not ranked else 'territory' if label in TERRITORIES else 'state'
                for position, raw in enumerate(values, start=int(not ranked)):
                    column = columns[position]
                    variable = f'ARCOS Report 4: {code}: {name}: {column}'
                    dictionary[variable] = dict(source_name=column, definition=title, unit=UNITS[position], drug_code=code, drug_name=name)
                    reference = '2010' if position == 1 else str(year)
                    start, end = reference+'-01-01', reference+'-12-31'
                    if position == 1 and year >= 2018:
                        start = end = ''
                        undated += 1
                    numeric = raw.replace(',', '')
                    zeros += Decimal(numeric) == 0
                    cells += 1
                    writer.writerow((geography, label, 'not stated', start, end, variable, raw, numeric, 'observed', release,
                                     code, name, page, column, heading))
    with gzip.open(table, 'rt', newline='') as stream:
        reader = csv.DictReader(stream)
        for page, code, name, heading, label, values in records:
            for column, raw in zip(columns[-len(values):], values, strict=True):
                row = next(reader)
                assert (row['pdf_page'], row['drug_code'], row['drug_name'], row['source_drug_heading'], row['geo_code'],
                        row['source_column'], row['value_as_published']) == (str(page), code, name, heading, label, column, raw)
                assert row['variable'] in dictionary and row['value_flag'] == 'observed'
        assert next(reader, None) is None
    variables = path.with_suffix('.rpt4.variables.json')
    issues = path.with_suffix('.rpt4.issues.json')
    save_json(variables, dictionary)
    save_json(issues, dict(source=path.name, source_sha256=checksum, records=len(records), ranks=ranks, cells=cells,
                           observed_zeros=zeros, suppression_markers=0, population_cells_without_reference_year=undated,
                           note='No national rank is printed. Neither ranks nor rates were recalculated. Blank period bounds mean the population reference year was not stated. Drug headings remain attached, including overlapping text in 2017.'))
    print(year, len(records), cells, ranks, zeros, undated, flush=True)
    return table, variables, issues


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
            section, = [entry for entry in index[path.name]['sections'] if entry['report'] == 4]
            records = parse_section(path, executable, year, section)
            release = json.loads(path.with_suffix('.pdf.sidecar.json').read_text())['release']
            for output in write_table(path, year, records, checksum, release):
                manifest['files'][output.name] = digest(output.read_bytes())
            save_json(manifest_path, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
