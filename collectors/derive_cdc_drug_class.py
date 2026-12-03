"""Reconstruct both provisional mortality resources at their native geographies."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
import gzip
import io
import json

from cdc_drug_class import EVIDENCE, PRODUCTS, ROW, STATE, window
from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_gazetteer import LONG_HEADER

STATE_MEASURES = ('data_value','predicted_value','percent_complete','percent_pending_investigation')
REGION_MEASURES = ('drug_overdose_deaths',)
WITHHELD = ('Data suppressed (<10).','Data not shown due to low data quality.','Death counts between 1-9 are suppressed.')
DEFINITIONS = {'percent_complete':'percent completeness in overall death reporting',
               'percent_pending_investigation':'percentage of deaths with cause of death pending further investigation',
               'predicted_value':'adjust provisional counts for reporting delays by generating a set of predicted provisional counts'}


def derive(label):
    """Keep source row identity, qualifiers and labels beside each published measure."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/'manifest.json').read_text())
    for code, fields in PRODUCTS.items():
        original = directory/(code+'.csv')
        sidecar = json.loads((directory/(original.name+'.sidecar.json')).read_text())
        checksum = digest(original.read_bytes())
        assert checksum == sidecar['sha256'] == manifest['files'][original.name]
        profile = json.loads((EVIDENCE/(code+'.txt')).read_bytes())
        measures = STATE_MEASURES if code==STATE else REGION_MEASURES
        columns = [column['fieldName'] for column in profile['columns']]
        context = [field for field in columns if field not in measures]
        table = directory/(code+'-long.csv.gz')
        flags, jurisdictions, notes, months = Counter(),Counter(),Counter(),Counter()
        variables = {}
        with original.open(newline='') as source, table.open('wb') as raw:
            with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as zipped, io.TextIOWrapper(zipped,encoding='utf-8',newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow([*LONG_HEADER,'source_row_number','source_column',*context])
                for number, record in enumerate(csv.DictReader(source),1):
                    start, end = window(record[fields[0]],record[fields[1]])
                    geography, indicator = record[fields[3]],record[fields[4]]
                    assert geography and indicator and record[fields[2]] == '12 month-ending'
                    level = 'state' if code==STATE else 'hhs_region'
                    if geography in ('US','United States'):
                        level = 'national'
                    elif geography=='YC':
                        level = 'city'
                    elif geography=='PR':
                        level = 'territory'
                    if code!=STATE:
                        assert record['month_ending_date'][:10] == end.isoformat()
                    months[end.isoformat()] += 1
                    jurisdictions[geography] += 1
                    notes[record['footnote']] += 1
                    suppressed = any(marker in record['footnote'] for marker in WITHHELD)
                    assert not suppressed or record[measures[0]]==''
                    for measure in measures:
                        variable = measure if measure.startswith('percent_') else measure+': '+indicator
                        value = record[measure]
                        if measure=='predicted_value' and value:
                            flag = 'modeled_by_source'
                        elif value:
                            flag = 'provisional'
                        elif suppressed and measure==measures[0]:
                            flag = 'suppressed_by_source'
                        else:
                            flag = 'missing_in_source'
                        assert not value or Decimal(value).is_finite()
                        flags[flag] += 1
                        unit = 'percent' if measure.startswith('percent_') or indicator=='Percent with drugs specified' else 'deaths'
                        variables[variable] = dict(source_column=measure,source_name=variable,definition=DEFINITIONS.get(measure,indicator),unit=unit)
                        writer.writerow([level,geography,'not stated',start,end,variable,value,value,flag,sidecar['release'],number,measure,*(record[name] for name in context)])
        with original.open(newline='') as source, gzip.open(table,'rt',newline='') as stream:
            reader = csv.DictReader(stream)
            for number, record in enumerate(csv.DictReader(source),1):
                rebuilt = {}
                for measure in measures:
                    cell = next(reader)
                    assert cell['source_column']==measure and cell['variable'] in variables
                    assert cell['source_row_number']==str(number) and cell['geo_code']==record[fields[3]]
                    assert all(cell[name]==record[name] for name in context)
                    rebuilt.update({name:cell[name] for name in context})
                    rebuilt[measure] = cell['value_as_published']
                assert rebuilt==record
            assert next(reader,None) is None
        assert flags['suppressed_by_source']==sum(count for note,count in notes.items() if any(marker in note for marker in WITHHELD))
        dictionary = directory/(code+'-variables.json')
        issues = directory/(code+'-issues.json')
        save_json(dictionary,variables)
        save_json(issues,dict(original_sha256=checksum,flags=flags,records_by_jurisdiction=jurisdictions,records_by_ending_month=months,
            note_counts=notes,technical_notes=profile['description'],citation=sidecar['notes'],
            geography='Not county observations. NY and YC are separate reporting jurisdictions in the state resource.',
            periods='Overlapping 12-month periods. Do not sum across ending months.',
            suppression='Footnotes identify withheld reported values. No reason assigned to blank prediction cells. No value reconstructed from related cells.'))
        for artifact in (table,dictionary,issues):
            manifest['files'][artifact.name] = digest(artifact.read_bytes())
        print(code,len(variables),sum(months.values()),flags,flush=True)
    save_json(directory/'manifest.json',manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
