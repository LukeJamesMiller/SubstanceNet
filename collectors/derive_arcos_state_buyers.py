"""Reconstruct the state purchase summaries in the combined DEA ARCOS reports."""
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
from compare_arcos_buyers import compare
from derive_arcos_buyers import ACTIVITY, HEADER, ROW_PATTERN, WRAPPED
from derive_arcos_later_combined import build_extractor, FOOTER
from derive_arcos_state_quarters import ROW, TERRITORIES
from profile_arcos_sections import OUTPUT as PAGE_INDEX

COUNTS = dict(zip(range(2016, 2026), (3867, 4032, 2485, 2461, 2396, 2426, 2428, 2434, 2157, 2139), strict=True))
TITLE = 'STATISTICAL SUMMARY FOR RETAIL DRUG PURCHASES'
EARLY_TITLE = TITLE + ' BY GRAMS WT'
EARLY_COLUMNS = ('BUYERS', 'TOTAL GRAMS', 'AVG GRAMS')
LATER_COLUMNS = ('NUMBER OF REGISTRANT SOLD TO', 'TOTAL GRAMS', 'AVG GRAMS')
IDENTIFIERS = 'DRUG NAME DRUG CODE '
UNITS = ('buyers', 'grams', 'grams per buyer')
SPLIT_NAME = 'GAMMA HYDROXYBUTYRIC ACID(FDA APPROVED 2012 1 '


def parse(path, year, section, executable):
    """Consume the entire indexed section, carrying the active group across page breaks."""
    pages = subprocess.check_output([executable, path]).decode().split('\f')
    columns = EARLY_COLUMNS if year <= 2017 else LATER_COLUMNS
    title = EARLY_TITLE if year <= 2017 else TITLE
    header = IDENTIFIERS + ' '.join(columns)
    records = []
    unusual_headings = []
    area = activity = None
    for page in range(section['first_page'], section['last_page'] + 1):
        lines = [' '.join(line.split()) for line in pages[page-1].splitlines() if line.strip()]
        position = lines.index(title)
        banner = ' '.join(lines[:position])
        assert position in (1, 2) and re.search(r'ARCOS 3 - REPORT 0?5\b', banner)
        assert f'01/01/{year} TO 12/31/{year}' in banner
        body = iter(lines[position+1:])
        for line in body:
            if line.startswith('STATE:'):
                area, separator, line = line.removeprefix('STATE:').partition(ACTIVITY)
                area = area.strip()
                activity = None
                if not separator:
                    continue
                line = ACTIVITY + line
            if line.startswith(ACTIVITY):
                activity = line.removeprefix(ACTIVITY).strip()
                if activity == WRAPPED:
                    assert next(body) == 'PROGRAMS'
                    activity += ' PROGRAMS'
                continue
            if line == header or FOOTER.fullmatch(line):
                continue
            if year == 2019 and line == IDENTIFIERS + 'J ' + ' '.join(columns):
                unusual_headings.append(dict(page=page, text=line))
                continue
            # One large average in each early volume prints on the following line.
            if year <= 2017 and line.startswith(SPLIT_NAME) and not ROW_PATTERN.fullmatch(line):
                following = next(body)
                assert following == line.split()[-1]
                line += ' ' + following
            match = ROW_PATTERN.fullmatch(line)
            assert match and area and activity, (year, page, line)
            name, code, *values = match.groups()
            records.append((str(page), area, activity, code, name or '', values))
    assert len(records) == COUNTS[year] and len({record[1] for record in records}) == 55
    assert len({record[2] for record in records}) == 6
    assert len({record[1:4] for record in records}) == len(records)
    return records, columns, title, unusual_headings


def write_table(path, year, records, columns, title, unusual_headings, checksum, release):
    """Write one cell per measure and compare each returned row with its source position."""
    table = path.with_suffix('.rpt5.long.csv.gz')
    dictionary_path = path.with_suffix('.rpt5.variables.json')
    issues_path = path.with_suffix('.rpt5.issues.json')
    dictionary = {}
    zeros = 0
    with table.open('wb') as target, gzip.GzipFile(filename='', fileobj=target, mode='wb', mtime=0) as zipped:
        with io.TextIOWrapper(zipped, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow((*HEADER, 'source_area'))
            for page, area, activity, code, name, values in records:
                identifier, _, area_name = area.partition(' - ')
                geo_type = 'territory' if (area_name or identifier) in TERRITORIES else 'state'
                for column, unit, raw in zip(columns, UNITS, values, strict=True):
                    variable = f'ARCOS Report 5: {activity}: {code}: {name}: {column}'
                    dictionary[variable] = dict(source_name=column, unit=unit, drug_code=code, drug_name=name,
                                                business_activity=activity, definition=title)
                    numeric = raw.replace(',', '')
                    zeros += Decimal(numeric) == 0
                    writer.writerow((geo_type, identifier, 'not stated', f'{year}-01-01', f'{year}-12-31', variable, raw,
                                     numeric, 'observed', release, page, activity, code, name, column, area))
    with gzip.open(table, 'rt', newline='') as stream:
        reader = csv.DictReader(stream)
        for page, area, activity, code, name, values in records:
            for column, raw in zip(columns, values, strict=True):
                cell = next(reader)
                assert (cell['pdf_page'], cell['source_area'], cell['business_activity'], cell['drug_code'], cell['drug_name'],
                        cell['source_column'], cell['value_as_published']) == (page, area, activity, code, name, column, raw)
                assert cell['variable'] in dictionary and cell['value_flag'] == 'observed'
        assert next(reader, None) is None
    save_json(dictionary_path, dictionary)
    save_json(issues_path, dict(source=path.name, source_sha256=checksum, records=len(records), cells=3*len(records),
                                areas=55, activities=6, observed_zeros=zeros, rows_without_drug_name=sum(not record[4] for record in records),
                                suppression_markers=0, report_7_comparison=compare(path), unusual_headings=unusual_headings,
                                note='Annual retail purchases by state or territory and business activity. No absent combination was filled. Averages are printed values.'))
    print(year, len(records), zeros, flush=True)
    return table, dictionary_path, issues_path


def derive(label):
    """Verify PDF and page index hashes before registering the outputs."""
    directory = SNAPSHOTS / label / ROW
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    index = json.loads((directory / PAGE_INDEX).read_text())
    with TemporaryDirectory() as temporary:
        executable = build_extractor(temporary)
        for year in COUNTS:
            if year > int(manifest['end_month'][:4]):
                continue
            path = directory / f'report_yr_{year}.pdf'
            checksum = digest(path.read_bytes())
            assert checksum == manifest['files'][path.name] == index[path.name]['sha256']
            section, = [entry for entry in index[path.name]['sections'] if entry['report'] == 5]
            parsed = parse(path, year, section, executable)
            release = json.loads(path.with_suffix('.pdf.sidecar.json').read_text())['release']
            for output in write_table(path, year, *parsed, checksum, release):
                manifest['files'][output.name] = digest(output.read_bytes())
            save_json(manifest_path, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
