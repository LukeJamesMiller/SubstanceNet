"""Reconstruct the national population and components CSVs using each vintage's own layout."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import gzip
import io
import json
import re
from time import monotonic

from pypdf import PdfReader

from census_population import KEYS, MANIFEST, NUMBER, ROW, SNAPSHOTS, YEARS, county_codes, digest, save_json, screen
from population_component_layouts import DOCUMENTS, EXISTING

FIELDS = ['geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published',
          'value','value_flag','source_release','source_record',*KEYS]
DICTIONARY = 'components-dictionaries.json'
ISSUES = 'components-table-issues.json'
DATE = r'\d{1,2}/\d{1,2}/\d{4}'
RATE = re.compile('^R(?:BIRTH|DEATH|NATURAL|INTERNATIONAL|DOMESTIC|NETMIG)')


def layout(year, names):
    """Read dates from each printed definition rather than assigning every field a calendar year."""
    path = DOCUMENTS/f'{year}.pdf' if year < 2025 else EXISTING
    receipt = json.loads(path.with_suffix('.pdf.json').read_text())
    assert digest(path.read_bytes()) == receipt['sha256']
    text = '\n'.join(page.extract_text() for page in PdfReader(path).pages)
    boundary = re.search(r'geographic boundaries[^.]{0,140}as of January 1,\s*(\d{4})',text,re.I)
    assert boundary
    definitions = {}
    for name in names:
        # Older layouts print NPOPCHG without the underscore found in their CSV headers.
        printed = name.replace('NPOPCHG_','NPOPCHG')
        match = re.search(r'^\s*'+printed+r'\s+([^\n]+)',text,re.M)
        assert match, (year,name)
        definition = match[1].strip()
        dates = [datetime.strptime(date,'%m/%d/%Y').date().isoformat() for date in re.findall(DATE,definition)]
        assert len(dates) in (1,2) and dates[0] <= dates[-1]
        assert dates[-1][:4] == re.search(r'\d{4}', name)[0], (name,dates)
        definitions[name] = dict(source_name=name,layout_field=printed,definition=definition,
            unit='per 1,000 residents' if RATE.match(name) else 'persons',
            period_start=dates[0],period_end=dates[-1])
    return dict(layout=receipt['address'],layout_sha256=receipt['sha256'],geo_vintage=boundary[1],variables=definitions)


def treatment(name, text):
    """Retain the inapplicable decennial count as X rather than a zero or a withheld estimate."""
    if text.strip() == 'X':
        assert name == 'CENSUS2010POP'
        return '', 'area_not_yet_formed'
    assert NUMBER.fullmatch(text.strip()), (name,text)
    return text.strip(), 'observed'


def derive(directory, year, manifest):
    """Write one vintage and independently reconstruct its ordered rows from the saved table."""
    path = directory/f'co-est{year}-alldata.csv'
    sidecar = json.loads(path.with_suffix('.csv.sidecar.json').read_text())
    assert digest(path.read_bytes()) == sidecar['sha256'] == manifest['files'][path.name]
    release = sidecar['release']
    table = path.with_suffix('.long.csv.gz')
    counts = Counter()
    geographies = Counter()
    codes = set()
    with path.open(encoding='latin1',newline='') as stream, gzip.GzipFile(str(table),'wb',compresslevel=3,mtime=0) as compressed, io.TextIOWrapper(compressed,newline='') as output:
        reader = csv.reader(stream)
        header = next(reader)
        assert header[:len(KEYS)] == KEYS and len(set(header)) == len(header)
        names = header[len(KEYS):]
        dictionary = layout(year,names)
        vintage = dictionary['geo_vintage']
        writer = csv.writer(output)
        writer.writerow(FIELDS)
        for position, record in enumerate(reader,1):
            keys = record[:len(KEYS)]
            level, _, _, state, county = keys[:5]
            assert level in ('040','050') and (county == '000') == (level == '040')
            geography = 'county' if level == '050' else 'state'
            identifier = state+county if geography == 'county' else state
            assert re.fullmatch(r'[0-9]{2}|[0-9]{5}',identifier) and identifier not in codes
            codes.add(identifier)
            geographies[geography] += 1
            for name,text in zip(names,record[len(KEYS):],strict=True):
                entry = dictionary['variables'][name]
                number, flag = treatment(name,text)
                writer.writerow((geography,identifier,vintage,entry['period_start'],entry['period_end'],name,text,
                    number,flag,release,position,*keys))
                counts[flag] += 1
    roster = county_codes(directory.parent/'row_01'/f'all-geocodes-v{vintage}.xlsx')
    exceptions = sorted(code for code in codes if len(code)==5 and code not in roster)
    # Check every descriptor and ordered measure from the on-disk long table.
    with path.open(encoding='latin1',newline='') as stream, gzip.open(table,'rt',newline='') as derived:
        reader = csv.reader(stream)
        assert next(reader) == header
        cells = csv.reader(derived)
        assert next(cells) == FIELDS
        for number, record in enumerate(reader,1):
            keys = record[:len(KEYS)]
            state_level = keys[0] == '040'
            prefix = ['state' if state_level else 'county',keys[3] if state_level else keys[3]+keys[4],vintage]
            rebuilt = []
            for name in names:
                cell = next(cells)
                entry = dictionary['variables'][name]
                assert cell[:6] == [*prefix,entry['period_start'],entry['period_end'],name]
                assert cell[7:9] == list(treatment(name,cell[6]))
                assert cell[9:] == [release,str(number),*keys]
                rebuilt.append(cell[6])
            assert [*keys,*rebuilt] == record
        assert next(cells,None) is None and number == position
    assert sum(counts.values()) == position*len(names)
    assert counts['area_not_yet_formed'] == (2 if year == 2020 else 0)
    return table,dictionary,dict(original=path.name,sha256=sidecar['sha256'],records=geographies,measure_cells=counts,
        geo_vintage=vintage,county_codes_outside_boundary_year_roster=exceptions)


def run(label):
    """Register only the eleven reconstructed files and their documentation."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    dictionaries = {}
    reports = {}
    outputs = []
    started = monotonic()
    for year in YEARS:
        table,dictionaries[year],reports[year] = derive(directory,year,manifest)
        outputs.append(table)
        print(f'{monotonic()-started:.1f}s: reconstructed Vintage {year}: {reports[year]}',flush=True)
    save_json(directory/DICTIONARY,dictionaries)
    save_json(directory/ISSUES,dict(tables=reports,flags={'area_not_yet_formed':'X denotes an area formed after the 2010 Census. No census count or numeric value is supplied.'},
        timing='Stock dates, population-change endpoints and component reference intervals follow the individual record layouts. Rates are per thousand, not counts.',
        geography='State records are not counties. Each layout identifies the boundary year. Vintage 2021 uses January 1, 2020 geography.'))
    for path in [*outputs,directory/DICTIONARY,directory/ISSUES]:
        payload = path.read_bytes()
        screen(payload)
        manifest['files'][path.name] = digest(payload)
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    run(parser.parse_args().snapshot)
