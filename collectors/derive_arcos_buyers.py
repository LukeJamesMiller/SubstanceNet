"""Reshape and verify both 2015 DEA summaries of purchases by business activity."""
import argparse
import csv
import json
import re
from collections import Counter
from decimal import Decimal

from pypdf import PdfReader
from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_arcos_state_quarters import NUMBER, ROW, TERRITORIES

REPORTS = {
    5: ('STATISTICAL SUMMARY FOR RETAIL DRUG PURCHASES BY GRAMS WT', 3939, 55),
    7: ('UNITED STATES SUMMARY FOR RETAIL DRUG PURCHASES BY GRAMS WT', 146, 1),
}
MEASURES = {'BUYERS': 'buyers', 'TOTAL GRAMS': 'grams', 'AVG GRAMS': 'grams per buyer'}
LABELS = ('DRUG NAME DRUG CODE BUYERS TOTAL GRAMS AVG GRAMS', 'DRUG NAME DRUG CODE BUYERSTOTAL GRAMS AVG GRAMS')
NATIONAL = 'ENTIRE UNITED STATES'
ACTIVITY = 'BUSINESS ACTIVITY:'
WRAPPED = 'N-U NARCOTIC TREATMENT'
ROW_PATTERN = re.compile(r'(?:(.+?) )?(\d{4}[A-Z]?) ' + ' '.join([f'({NUMBER})'] * 3))
HEADER = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable', 'value_as_published',
          'value', 'value_flag', 'source_release', 'pdf_page', 'business_activity', 'drug_code', 'drug_name', 'source_column')


def parse_report(path, number):
    """Consume all data-page text. Carry section headings across page breaks."""
    title, expected_count, area_count = REPORTS[number]
    records = {}
    area = activity = None
    for page, content in enumerate(PdfReader(path).pages[1:], 2):
        lines = [' '.join(line.split()) for line in content.extract_text(extraction_mode='layout').splitlines() if line.strip()]
        assert lines[:2] == [f'ARCOS 3 - REPORT {number} {title} Run Date: 03/07/2016', 'REPORTING PERIOD: 01/01/2015 TO 12/31/2015']
        body = iter(lines[2:])
        for line in body:
            if ACTIVITY in line:
                prefix, activity = line.split(ACTIVITY)
                activity = activity.strip()
                if number == 5:
                    assert prefix.startswith('STATE:')
                    area = prefix.removeprefix('STATE:').strip()
                else:
                    assert prefix.strip() == NATIONAL or (not prefix and area == NATIONAL)
                    area = NATIONAL
                if activity == WRAPPED:
                    assert next(body) == 'PROGRAMS'
                    activity += ' PROGRAMS'
                continue
            if line in LABELS:
                continue
            match = ROW_PATTERN.fullmatch(line)
            assert match and area and activity, (page, line)
            name, code, *values = match.groups()
            key = (str(page), area, activity, code, name or '')
            assert key not in records
            records[key] = values
    assert len(records) == expected_count and len({key[1] for key in records}) == area_count
    return records


def derive(label, number):
    """Verify the PDF, write each reported measure, then pivot back to its source cells."""
    directory = SNAPSHOTS / label / ROW
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    path = directory / f'2015_rpt{number}.pdf'
    checksum = digest(path.read_bytes())
    assert checksum == manifest['files'][path.name]
    release = json.loads((directory/(path.name+'.sidecar.json')).read_text())['release']
    records = parse_report(path, number)
    table = path.with_suffix('.long.csv')
    dictionary = {}
    zeros = Counter()
    with table.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(HEADER)
        for (page, area, activity, code, name), values in records.items():
            geography = 'national' if area == NATIONAL else 'territory' if area in TERRITORIES else 'state'
            for (heading, unit), raw in zip(MEASURES.items(), values, strict=True):
                variable = f'ARCOS Report {number}: {activity}: {code}: {name}: {heading}'
                dictionary[variable] = dict(source_name=heading, definition=REPORTS[number][0], unit=unit,
                                            drug_name=name, drug_code=code, business_activity=activity)
                numeric = raw.replace(',', '')
                zeros[heading] += Decimal(numeric) == 0
                writer.writerow((geography, area, 'not stated', '2015-01-01', '2015-12-31', variable, raw, numeric,
                                 'observed', release, page, activity, code, name, heading))
    rebuilt = {}
    with table.open(newline='') as stream:
        for cell in csv.DictReader(stream):
            key = tuple(cell[field] for field in ('pdf_page', 'geo_code', 'business_activity', 'drug_code', 'drug_name'))
            row = rebuilt.setdefault(key, [])
            assert cell['source_column'] == tuple(MEASURES)[len(row)] and cell['variable'] in dictionary
            row.append(cell['value_as_published'])
    assert rebuilt == records
    issues = dict(source=path.name, source_sha256=checksum, records=len(records), cells=len(records)*len(MEASURES),
                  activities=len({key[2] for key in records}), areas=len({key[1] for key in records}), printed_zeros=zeros,
                  rows_without_drug_name=sum(not key[-1] for key in records), suppression_markers=0,
                  note='Annual purchases by retail business activity. No county attribution. No missing combination was filled. Averages are printed values, not recalculations.')
    dictionary_path = path.with_suffix('.variables.json')
    issues_path = path.with_suffix('.issues.json')
    save_json(dictionary_path, dictionary)
    save_json(issues_path, issues)
    for output in (table, dictionary_path, issues_path):
        manifest['files'][output.name] = digest(output.read_bytes())
    save_json(manifest_path, manifest)
    print(issues)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    snapshot = parser.parse_args().snapshot
    for report_number in REPORTS:
        derive(snapshot, report_number)
