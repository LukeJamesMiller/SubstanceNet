"""Reshape the 2015 state distribution and population-rate PDFs without mixing units."""
import argparse
import csv
import json
import re
from decimal import Decimal

from pypdf import PdfReader
from census_gazetteer import SNAPSHOTS, digest, save_json

ROW = 'row_22'
REPORTS = {
    2: ('RETAIL DRUG DISTRIBUTION BY STATE WITHIN DRUG CODE BY GRAMS WT', 'grams', 1589, 45),
    3: ('QUARTERLY DRUG DISTRIBUTION BY STATE PER 100K POPULATION BY GRAM WT', 'grams per 100,000 population', 1591, 46),
}
PERIODS = (('01-01', '03-31'), ('04-01', '06-30'), ('07-01', '09-30'), ('10-01', '12-31'), ('01-01', '12-31'))
HEADINGS = {2: ('QUARTER 1', 'QUARTER 2', 'QUARTER 3', 'QUARTER 4', 'TOTAL GRAMS'),
            3: ('1ST QUARTER', '2ND QUARTER', '3RD QUARTER', '4TH QUARTER', 'TOTAL GRAMS')}
HEADER = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable', 'value_as_published',
          'value', 'value_flag', 'source_release', 'drug_code', 'drug_name', 'pdf_page', 'source_column')
NUMBER = r'-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
MEASURES = re.compile(r'([A-Z. ]+) ' + ' '.join([f'({NUMBER})'] * 5))
DRUG = re.compile(r'DRUG CODE:\s*(\w+) DRUG NAME:\s*(.*)')
TOTALS = {'TOTAL', 'U.S. TOTAL'}
TERRITORIES = {'AMERICAN SAMOA', 'GUAM', 'PUERTO RICO', 'VIRGIN ISLANDS'}


def parse_report(path, number):
    """Account for every nonblank line on every data page before writing any cells."""
    definition, _, count, drugs = REPORTS[number]
    reader = PdfReader(path)
    records = {}
    # Some pages continue the preceding drug before printing the next heading.
    code = name = None
    for page_number, page in enumerate(reader.pages[1:], start=2):
        lines = [' '.join(line.split()) for line in page.extract_text(extraction_mode='layout').splitlines()]
        title = f'ARCOS 3 - REPORT {number} {definition} Run Date: 03/07/2016'
        assert lines[0] == title
        period = 'REPORTING PERIOD: 01/01/2015 TO 12/31/2015'
        if number == 3:
            period = 'Population Year: 2010 ' + period
        assert lines[1] == period
        headings = ' '.join(HEADINGS[number])
        for line in lines[2:]:
            if line in ('', 'STATE', headings, 'STATE ' + headings):
                continue
            heading = DRUG.fullmatch(line)
            if heading:
                code, name = heading.groups()
                continue
            match = MEASURES.fullmatch(line)
            assert match and code and name is not None, (page_number, line)
            area, *values = match.groups()
            key = (page_number, code, name, area)
            assert key not in records
            records[key] = values
    assert len(records) == count and len({key[1] for key in records}) == drugs
    return records


def derive(label):
    """Keep source labels and separate national totals; compare reloaded wide records."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/'manifest.json').read_text())
    for number, (definition, unit, _, _) in REPORTS.items():
        path = directory/f'2015_rpt{number}.pdf'
        checksum = digest(path.read_bytes())
        assert checksum == manifest['files'][path.name]
        release = json.loads((directory/(path.name+'.sidecar.json')).read_text())['release']
        records = parse_report(path, number)
        table = path.with_suffix('.long.csv')
        dictionary = {}
        zeros = 0
        with table.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADER)
            for (page, code, name, area), values in records.items():
                geography = 'national' if area in TOTALS else 'territory' if area in TERRITORIES else 'state'
                for heading, (start, end), raw in zip(HEADINGS[number], PERIODS, values, strict=True):
                    variable = f'ARCOS Report {number}: {code}: {name}'
                    dictionary[variable] = dict(source_name=name, drug_code=code, definition=definition, unit=unit)
                    numeric = raw.replace(',', '')
                    zeros += Decimal(numeric) == 0
                    writer.writerow((geography, area, 'not stated', '2015-'+start, '2015-'+end, variable, raw,
                                     numeric, 'observed', release, code, name, page, heading))
        rebuilt = {}
        with table.open(newline='') as stream:
            for row in csv.DictReader(stream):
                key = (int(row['pdf_page']), row['drug_code'], row['drug_name'], row['geo_code'])
                values = rebuilt.setdefault(key, [])
                assert row['source_column'] == HEADINGS[number][len(values)] and row['variable'] in dictionary
                values.append(row['value_as_published'])
        assert records == rebuilt
        dictionary_path = path.with_suffix('.variables.json')
        issues_path = path.with_suffix('.issues.json')
        save_json(dictionary_path, dictionary)
        save_json(issues_path, dict(source_sha256=checksum, source=path.name, records=len(records), measures=len(records)*5,
                  zeros=zeros, suppression_markers=0, distinct_area_labels=len({key[-1] for key in records}),
                  cells_with_blank_drug_name=5*sum(not key[2] for key in records),
                  population_year=2010 if number == 3 else 'not applicable',
                  notes='Names identify areas. Four quarters and the independently printed annual total are retained. No absent drug-area pair is filled.'))
        for output in (table, dictionary_path, issues_path):
            manifest['files'][output.name] = digest(output.read_bytes())
        print(number, len(records), len(dictionary), zeros)
    save_json(directory/'manifest.json', manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
