"""Read the printed area schedules without assigning HUD areas to counties."""
import argparse
import csv
from datetime import datetime
import json
import re

from pypdf import PdfReader

from hud_fair_market_rents import PRINT_NOTICE, ROW, SNAPSHOTS, MANIFEST, NOTICES, digest, save_json, screen

COUNTS = {2017:2,2018:8,2019:10,2020:6,2021:4,2022:12,2023:5,2024:1,2025:60}
TABLE = 'area-rent-notices.csv'
ISSUES = 'area-rent-issues.json'
DICTIONARY = 'area-rent-dictionary.json'
FIELDS = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release source_sha256 area_as_printed area_name'.split()
MONEY = r'\$?\d[\d,]*'
DATA = re.compile(r'^(\S.*?)\s{2,}('+MONEY+r'(?:\s+'+MONEY+r'){4})$')
DATE = re.compile(r'[A-Z][a-z]+ \d{1,2}, 20\d\d')
BEDROOMS = [f'{number} BR' for number in range(5)]


def read_table(text,year):
    """Reject unexpected lines; preserve all punctuation and wraps of the printed area label."""
    header = next(line for line in text.splitlines() if '0 BR' in line)
    expected = BEDROOMS[:4] if year == 2020 else BEDROOMS
    assert re.findall(r'\d BR',header) == expected
    section = text.split(header+'\n')[1].splitlines()
    assert set(section[0]) <= {'-',' '}
    records = []
    for line in section[1:]:
        if re.fullmatch('-+',line):
            break
        if not line.strip() or re.fullmatch(r'\[\[Page \d+\]\]',line):
            continue
        match = DATA.fullmatch(line)
        if match:
            records.append([match[1],match[2].split()])
        else:
            assert line.startswith(' ') and line.endswith('.'),line
            records[-1][0] += '\n'+line
    else:
        raise ValueError('Table did not close')
    assert len(records) == COUNTS[year] == len({record[0] for record in records})
    return records


def verify_printed_schedule(directory, manifest, records):
    """Resolve the missing HTML header using the six corresponding rows on printed page 14236."""
    original = directory/(PRINT_NOTICE+'.pdf')
    checksum = digest(original.read_bytes())
    assert checksum == manifest['files'][original.name]
    page = PdfReader(original).pages[1].extract_text(extraction_mode='layout')
    start = page.index('0 BR')
    lines = page[start:].splitlines()
    assert lines[0].split() == [word for bedroom in BEDROOMS for word in bedroom.split()]
    assert not lines[1].strip()
    for line, (area, amounts) in zip(lines[2:8], records, strict=True):
        printed = re.fullmatch(r'(.*?)\s*\.{2,}\s+(.*)', line.strip())
        assert printed and printed[2].split() == amounts
        assert printed[1].strip() == ' '.join(area.rstrip('.').split())
    return checksum


def derive(label):
    """Write and read back each amount with the correct area, effective date and printed units."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    expected = []
    fields = {}
    sources = {}
    with (directory/TABLE).open('w',newline='') as stream:
        writer = csv.DictWriter(stream,FIELDS)
        writer.writeheader()
        for _, number, year in NOTICES:
            original = directory/(number+'.htm')
            if original.name not in manifest['files']:
                continue
            body = original.read_bytes()
            receipt = json.loads((directory/(original.name+'.sidecar.json')).read_text())
            assert digest(body) == receipt['sha256'] == manifest['files'][original.name]
            sources[number] = receipt['sha256']
            text = body.decode()
            if number == '2016-26874':
                assert 'newly-posted Schedule B' in text and '0 BR' not in text
                continue
            dates = DATE.findall(text.split('\nDATES:')[1].split('\n\n')[0])
            assert len(dates) == 1
            start = datetime.strptime(dates[0],'%B %d, %Y').date().isoformat()
            assert start.startswith(str(year))
            records = read_table(text,year)
            if number == PRINT_NOTICE:
                sources[PRINT_NOTICE+'.pdf'] = verify_printed_schedule(directory,manifest,records)
            for area, amounts in records:
                # The 2020 HTML has five amounts but only four, visibly displaced, headings.
                variables = BEDROOMS
                area_name = area.rstrip('.').replace('-\n ','-').replace('\n ',' ')
                for variable, amount in zip(variables,amounts,strict=True):
                    numeric = amount.replace('$','').replace(',','')
                    assert numeric.isdigit()
                    fields[variable] = dict(source_name=variable,unit='US dollars per month',note='BR denotes number of bedrooms in unit.')
                    writer.writerow(dict(geo_type='hud_rent_area',geo_code='',geo_vintage='',period_start=start,period_end=f'{year}-09-30',variable=variable,value_as_published=amount,value=numeric,value_flag='observed',source_release=receipt['release'],source_sha256=sources[number],area_as_printed=area,area_name=area_name))
                expected.append((sources[number],area,variables,amounts))
    with (directory/TABLE).open(newline='') as stream:
        rows = csv.DictReader(stream)
        for checksum,area,variables,amounts in expected:
            rebuilt = []
            for variable in variables:
                row = next(rows)
                assert row['source_sha256'] == checksum and row['area_as_printed'] == area and row['variable'] == variable
                rebuilt.append(row['value_as_published'])
            assert rebuilt == amounts
        assert next(rows,None) is None
    save_json(directory/DICTIONARY,fields)
    save_json(directory/ISSUES,dict(source_sha256=sources,area_records=len(expected),rent_cells=5*len(expected),suppressed=0,notes=['Names only. No native county identifiers or geographic vintages. End dates denote the fiscal-year boundary, not evidence about subsequent valid schedules.','FY 2019 San Diego carries an asterisk for the 50th percentile rent.','The FY 2020 HTML omits a bedroom heading. The same notice on printed page 14236 labels all five columns, 0 BR through 4 BR. All six area names and all 30 amount strings matched.','The November 2016 Dallas small-area notice links to an external table. It does not contain the schedule. National base schedules remain absent.']))
    for name in (TABLE,DICTIONARY,ISSUES):
        body = (directory/name).read_bytes()
        screen(body)
        manifest['files'][name] = digest(body)
    save_json(directory/MANIFEST,manifest)
    print(len(expected),'area records;',len(expected)*5,'amounts verified')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
