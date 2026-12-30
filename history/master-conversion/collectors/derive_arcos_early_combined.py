"""Reconstruct Report 2 in the first two combined DEA ARCOS annual volumes."""
import argparse
import csv
import json
import re
from decimal import Decimal

from pypdf import PdfReader
from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_arcos_state_quarters import DRUG, HEADER, HEADINGS, MEASURES, NUMBER, PERIODS, REPORTS, ROW, TERRITORIES
from profile_arcos_sections import OUTPUT as PAGE_INDEX

# These editions share a layout. Later volumes use different headings and totals.
EXPECTED = {2016: (1570, 33), 2017: (1633, 36)}
TITLE = REPORTS[2][0]
COLUMNS = HEADINGS[2]
COLUMN_LINE = ' '.join(COLUMNS)
COLUMN_LINES = {'STATE', COLUMN_LINE, 'STATE ' + COLUMN_LINE}
FOUR_QUARTERS = re.compile(r'([A-Z. ]+) ' + ' '.join([f'({NUMBER})'] * 4))


def parse_volume(path, year, section):
    """Consume each nonblank line, retaining drug headings over page boundaries."""
    records = {}
    code = name = None
    reader = PdfReader(path)
    for page_number in range(section['first_page'], section['last_page'] + 1):
        lines = []
        for line in reader.pages[page_number-1].extract_text(extraction_mode='layout').splitlines():
            if line.strip():
                lines.append(' '.join(line.split()))
        assert 'ARCOS 3 - REPORT 2' in lines[0] and f'01/01/{year} TO 12/31/{year}' in lines[0]
        assert lines[1] == TITLE
        content = iter(lines[2:])
        for line in content:
            if line in COLUMN_LINES:
                continue
            heading = DRUG.fullmatch(line)
            if heading:
                code, name = heading.groups()
                continue
            match = MEASURES.fullmatch(line)
            if not match and FOUR_QUARTERS.fullmatch(line):
                # The District of Columbia annual cell wraps to the next line in 2016.
                annual = next(content)
                assert re.fullmatch(NUMBER, annual)
                match = MEASURES.fullmatch(line + ' ' + annual)
            assert match and code, (page_number, line)
            area, *values = match.groups()
            key = (page_number, code, name, area)
            assert key not in records
            records[key] = values
    codes = {key[1] for key in records}
    assert (len(records), len(codes)) == EXPECTED[year]
    assert sum(key[-1] == 'TOTAL' for key in records) == len(codes)
    return records


def derive(label):
    """Preserve four quarters and the printed annual amount, then compare all cells."""
    directory = SNAPSHOTS / label / ROW
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    index = json.loads((directory / PAGE_INDEX).read_text())
    for year in EXPECTED:
        if year > int(manifest['end_month'][:4]):
            continue
        path = directory / f'report_yr_{year}.pdf'
        checksum = digest(path.read_bytes())
        assert checksum == manifest['files'][path.name] == index[path.name]['sha256']
        section, = [item for item in index[path.name]['sections'] if item['report'] == 2]
        records = parse_volume(path, year, section)
        release = json.loads(path.with_suffix('.pdf.sidecar.json').read_text())['release']
        table = path.with_suffix('.rpt2.long.csv')
        dictionary = {}
        zeros = 0
        with table.open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(HEADER)
            for (page, code, name, area), values in records.items():
                geography = 'national' if area == 'TOTAL' else 'territory' if area in TERRITORIES else 'state'
                variable = f'ARCOS Report 2: {code}: {name}'
                dictionary[variable] = dict(source_name=name, drug_code=code, definition=TITLE, unit='grams')
                for raw, heading, (start, end) in zip(values, COLUMNS, PERIODS, strict=True):
                    numeric = raw.replace(',', '')
                    zeros += Decimal(numeric) == 0
                    writer.writerow((geography, area, 'not stated', f'{year}-{start}', f'{year}-{end}', variable, raw,
                                     numeric, 'observed', release, code, name, page, heading))
        rebuilt = {}
        with table.open(newline='') as stream:
            for row in csv.DictReader(stream):
                key = (int(row['pdf_page']), row['drug_code'], row['drug_name'], row['geo_code'])
                cells = rebuilt.setdefault(key, [])
                assert row['source_column'] == COLUMNS[len(cells)] and row['variable'] in dictionary
                cells.append(row['value_as_published'])
        assert rebuilt == records
        issues = path.with_suffix('.rpt2.issues.json')
        variables = path.with_suffix('.rpt2.variables.json')
        save_json(variables, dictionary)
        save_json(issues, dict(source=path.name, source_sha256=checksum, section=section, records=len(records),
                               measures=len(records)*len(COLUMNS), zeros=zeros, suppression_markers=0,
                               area_labels=len({key[-1] for key in records}), drug_codes=len(dictionary),
                               notes='State and territory labels and national totals are separate. Annual amounts are printed values, not sums computed here. Missing area-drug combinations are not filled.'))
        for output in (table, issues, variables):
            manifest['files'][output.name] = digest(output.read_bytes())
        print(year, len(records), zeros, flush=True)
    save_json(manifest_path, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
