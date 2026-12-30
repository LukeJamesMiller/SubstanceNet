"""Reconstruct the Vintage 2020 Puerto Rico totals CSV using the Census municipio layout."""
import argparse
import csv
from datetime import datetime
import gzip
import io
import json
import re

from pypdf import PdfReader

from census_population import MANIFEST, ROW, SNAPSHOTS, county_codes, digest, save_json, screen
from population_municipio_layout import LAYOUT

ORIGINAL = 'PRM-EST2020.csv'
TABLE = 'PRM-EST2020.long.csv.gz'
DICTIONARY = 'PRM-EST2020.variables.json'
ISSUES = 'PRM-EST2020.issues.json'
KEYS = ['SUMLEV','STATE','COUNTY','STNAME','CNTYNAME']
FIELDS = ['geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published',
          'value','value_flag','source_release','source_record',*KEYS]
RECORDS = 79
MEASURES = 14


def definitions(names):
    """Read the stock date and definition for each distinct measure from the saved layout."""
    receipt = json.loads(LAYOUT.with_suffix('.pdf.json').read_text())
    assert receipt['sha256'] == digest(LAYOUT.read_bytes())
    text = ' '.join(page.extract_text() for page in PdfReader(LAYOUT).pages)
    boundary = re.search(r'geographic boundaries[^.]+as of January 1, (\d{4})',text)[1]
    entries = {}
    for name in names:
        definition = re.search(r'^'+name+r'\s+(\d+/\d+/\d{4} [^\n]+)',text,re.M)[1].strip()
        date = datetime.strptime(definition.split()[0],'%m/%d/%Y').date().isoformat()
        entries[name] = dict(source_name=name,definition=definition,unit='persons',date=date)
    return dict(layout=receipt['address'],layout_sha256=receipt['sha256'],geo_vintage=boundary,variables=entries)


def derive(label):
    """Write the long table and check all descriptors and measures against the original records."""
    directory = SNAPSHOTS/label/ROW
    path = directory/ORIGINAL
    receipt = json.loads(path.with_suffix('.csv.sidecar.json').read_text())
    manifest = json.loads((directory/MANIFEST).read_text())
    assert digest(path.read_bytes()) == receipt['sha256'] == manifest['files'][ORIGINAL]
    with path.open(encoding='latin1',newline='') as stream:
        reader = csv.reader(stream)
        header = next(reader)
        records = list(reader)
    names = header[len(KEYS):]
    assert header[:len(KEYS)] == KEYS and len(set(names)) == len(names) == MEASURES
    assert len(records) == RECORDS
    dictionary = definitions(names)
    vintage = dictionary['geo_vintage']
    roster = county_codes(directory.parent/'row_01'/f'all-geocodes-v{vintage}.xlsx')
    identifiers = set()
    table = directory/TABLE
    with gzip.GzipFile(str(table),'wb',mtime=0) as compressed, io.TextIOWrapper(compressed,newline='') as output:
        writer = csv.writer(output)
        writer.writerow(FIELDS)
        for position,record in enumerate(records,1):
            level,state,county = record[:3]
            assert state == '72' and level in ('040','050') and county.isdigit() and len(county)==3
            assert (county=='000') == (level=='040')
            code = state if level=='040' else state+county
            assert code not in identifiers
            identifiers.add(code)
            for name,text in zip(names,record[len(KEYS):],strict=True):
                date = dictionary['variables'][name]['date']
                assert re.fullmatch('[0-9]+',text)
                writer.writerow(['territory' if level=='040' else 'municipio',code,vintage,date,date,name,text,text,
                                 'observed',receipt['release'],position,*record[:len(KEYS)]])
    # Rebuild from the persisted output, including the municipio names and FIPS string components.
    with gzip.open(table,'rt',newline='') as stream:
        cells = csv.DictReader(stream)
        for position,record in enumerate(records,1):
            rebuilt = []
            for name in names:
                cell = next(cells)
                keys = [cell[key] for key in KEYS]
                assert keys == record[:len(KEYS)] and cell['variable']==name and cell['source_record']==str(position)
                assert cell['value_flag']=='observed' and cell['value']==cell['value_as_published']
                assert cell['geo_code']==(keys[1] if keys[0]=='040' else keys[1]+keys[2])
                assert cell['period_start']==cell['period_end']==dictionary['variables'][name]['date']
                rebuilt.append(cell['value_as_published'])
            assert keys+rebuilt == record
        assert next(cells,None) is None
    assert '72' in identifiers and len(identifiers)==RECORDS
    exceptions = sorted(identifiers-{'72'}-roster)
    save_json(directory/DICTIONARY,dictionary)
    save_json(directory/ISSUES,dict(original=ORIGINAL,sha256=receipt['sha256'],municipios=RECORDS-1,
        territory_summaries=1,observed=RECORDS*MEASURES,suppressed=0,geographic_vintage=vintage,
        municipio_codes_outside_roster=exceptions,note='The April 1, 2020 value is a population estimate, not a decennial count. Census added it in July 2021. The CSV names the municipio field CNTYNAME; the layout calls it CTYNAME.'))
    for output in (table,directory/DICTIONARY,directory/ISSUES):
        payload = output.read_bytes()
        screen(payload)
        manifest['files'][output.name] = digest(payload)
    save_json(directory/MANIFEST,manifest)
    print(f'Reconstructed {len(records)} records; {len(exceptions)} municipio roster exceptions.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
