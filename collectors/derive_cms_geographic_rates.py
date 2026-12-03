"""Reconstruct the complete CMS geographic prescribing files without estimating withheld values."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import io
import itertools
import json
import re
from time import monotonic

from pypdf import PdfReader
from check_gazetteer_codes import county_codes
from derive_gazetteer import LONG_HEADER
from profile_cms_geographic_rates import GEOGRAPHY_FIELDS, PRODUCTS, SNAPSHOTS, digest, save_json

NUMBER = re.compile(r'-?[0-9]+(?:\.[0-9]+)?')
FLAG = 'missing_or_suppressed_in_source'
TERMS = {'Tot_Prscrbrs':'Part D Prescribers','Tot_Opioid_Prscrbrs':'Part D Opioid Prescribers',
         'Tot_Opioid_Clms':'Opioid Claims','Tot_Clms':'Overall Claims','Opioid_Prscrbng_Rate':'Opioid Prescribing Rate',
         'LA_Tot_Opioid_Clms':'Long-Acting Opioid Claims','LA_Opioid_Prscrbng_Rate':'Long-Acting Opioid Prescribing Rate'}
for prefix in ('Opioid_Prscrbng_Rate','LA_Opioid_Prscrbng_Rate'):
    for suffix, years in (('_1Y_Chg','One'),('_5Y_Chg','Five')):
        TERMS[prefix+suffix] = years+' Year Change in '+TERMS[prefix]
LEVELS = {'National','State','County','ZIP'}
TABLE = 'geographic-rates-{}.csv.gz'
DICTIONARY = 'variables.json'
ISSUES = 'issues.json'


def definitions(path, columns):
    """Read the source dictionary in column order, removing PDF headers and pagination."""
    parts = []
    for page in PdfReader(path).pages:
        text = ' '.join(page.extract_text().split())
        body = text.split('Variable Name Term Name Definition ')[1]
        parts.append(re.split(r' [12] of 2 \d{2}/\d{2}/\d{4}$',body)[0])
    body = ' '.join(parts)
    dictionary = {}
    for index, column in enumerate(columns):
        term = TERMS[column]
        marker = column+' '+term+' '
        assert body.count(marker)==1
        definition = body.split(marker)[1]
        if index+1<len(columns):
            definition = definition.split(' '+columns[index+1]+' ')[0]
        unit = 'prescribers' if 'Prscrbrs' in column else 'claims'
        if 'Rate' in column:
            unit = 'percentage points' if column.endswith('_Chg') else 'percent'
        dictionary[column] = dict(source_name=term,definition=definition,unit=unit,source_document=path.name)
    return dictionary


def derive(number,label):
    """Write one long table per source year and reconstruct every parsed CSV row in order."""
    started = monotonic()
    directory = SNAPSHOTS/label/f'row_{number}'
    manifest = json.loads((directory/'manifest.json').read_bytes())
    source, = directory.glob('*.csv')
    document, = [path for path in directory.glob('*.pdf') if 'Methodology' not in path.name]
    hashes = {}
    for path in (source,document,*directory.glob('*Methodology*.pdf')):
        hashes[path.name] = digest(path.read_bytes())
        assert hashes[path.name]==manifest['files'][path.name]
    sidecar = json.loads((directory/(source.name+'.sidecar.json')).read_bytes())
    level, code, offset = GEOGRAPHY_FIELDS[number]
    counts, blanks, zeros = Counter(),Counter(),Counter()
    counties = defaultdict(set)
    outputs = []
    with source.open(encoding='utf-8-sig',newline='') as stream:
        reader = csv.DictReader(stream)
        context = reader.fieldnames[:offset]
        measures = reader.fieldnames[offset:]
        variables = definitions(document,measures)
        for year, records in itertools.groupby(reader,key=lambda record:record['Year']):
            assert year not in counts
            table = directory/TABLE.format(year)
            outputs.append(table)
            with table.open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=3) as zipped:
                with io.TextIOWrapper(zipped,encoding='utf-8',newline='') as target:
                    writer = csv.writer(target)
                    writer.writerow([*LONG_HEADER,'year_record',*context])
                    for position,record in enumerate(records,1):
                        assert record[level] in LEVELS
                        counts[year] += 1
                        if record[level]=='County':
                            counties[year].add(record[code])
                        dimensions = [record[name] for name in context]
                        for measure in measures:
                            value = record[measure]
                            assert not value or NUMBER.fullmatch(value)
                            blanks[measure] += not value
                            zeros[measure] += bool(value) and float(value)==0
                            writer.writerow([record[level].lower(),record[code],'not stated',year+'-01-01',year+'-12-31',measure,
                                value,value,'observed' if value else FLAG,sidecar['release'],position,*dimensions])
            print('Reshaped',year,counts[year],round(monotonic()-started),'seconds',flush=True)
    assert counts==manifest['rows_by_year']
    # Compare the entire record rebuilt from the on-disk cells, not just totals.
    with source.open(encoding='utf-8-sig',newline='') as stream:
        reader = csv.DictReader(stream)
        for year in counts:
            with gzip.open(directory/TABLE.format(year),'rt',newline='') as target:
                cells = csv.reader(target)
                header = next(cells)
                assert header==[*LONG_HEADER,'year_record',*context]
                for position in range(1,counts[year]+1):
                    original = next(reader)
                    dimensions = [original[name] for name in context]
                    assert original['Year']==year
                    rebuilt = {}
                    for measure in measures:
                        cell = next(cells)
                        assert cell[0:2]==[original[level].lower(),original[code]] and cell[5]==measure
                        assert cell[6]==cell[7] and cell[8]==('observed' if cell[6] else FLAG)
                        assert cell[10]==str(position) and cell[11:]==dimensions
                        rebuilt.update(zip(context,cell[11:],strict=True))
                        rebuilt[measure] = cell[6]
                    assert rebuilt==original
                assert next(cells,None) is None
            print('Reconstructed',year,round(monotonic()-started),'seconds',flush=True)
        assert next(reader,None) is None
    exceptions = {}
    for year, identifiers in sorted(counties.items()):
        reference = directory.parent/'row_01'/f'all-geocodes-v{year}.xlsx'
        exceptions[year] = sorted(identifiers-county_codes(reference)) if reference.exists() else 'no matching year roster'
    save_json(directory/DICTIONARY,variables)
    save_json(directory/ISSUES,dict(originals=hashes,annual_record_counts=counts,county_codes_outside_observation_year_roster=exceptions,
        zero_counts=zeros,blank_counts=blanks,long_cells=sum(counts.values())*len(measures),
        flag_definition={FLAG:'Empty measure. CMS represents primary and secondary suppression with missing values. The CSV does not identify the cause of each blank.'},
        explicit_distinct_suppression_markers=0,notes=['No suppressed amount was inferred. No attribution to counties was made.',
        'Period bounds denote the data year. Change variables refer to the previous year or five years earlier, not cumulative counts.',
        'The county reference year is not stated. The row 1 comparison uses the observation year only.',
        'Medicare geography describes prescribers; Medicaid geography describes beneficiaries.']))
    for path in [*outputs,directory/DICTIONARY,directory/ISSUES]:
        manifest['files'][path.name] = digest(path.read_bytes())
    save_json(directory/'manifest.json',manifest)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('row',type=int,choices=PRODUCTS)
    parser.add_argument('snapshot')
    arguments = parser.parse_args()
    derive(arguments.row,arguments.snapshot)
