"""Register the Drive-hosted BLS Local Area Unemployment Statistics files and parse every county observation."""
import argparse
import calendar
from collections import Counter
from contextlib import ExitStack
import csv
from functools import cache
import gzip
import hashlib
import io
import json
import re

from census_gazetteer import ROOT, SNAPSHOTS, save_json
from drive_handoff_transfer import PRIVATE, RECEIPTS, transfer
from index_changed_source import index

ROW = 'row_34'
SOURCE = 'BLS Local Area Unemployment Statistics'
COUNTY = 'la.data.64.County.txt'
SERIES = 'la.series.txt'
MEASURE = 'la.measure.txt'
FILES = (COUNTY, SERIES, MEASURE, 'la.area.txt', 'la.area_type.txt', 'la.footnote.txt', 'la.period', 'la.seasonal', 'la.state_region_division.txt')
BULK = 'https://download.bls.gov/pub/time.series/la/'
TERMS = ROOT / 'access_test/row_34/research_20261203T022819Z-35c5d659_f0b6a9e2fcce/evidence/federal-catalog-product.sanitized.body'
COLUMNS = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release source_row_number series_id year period footnote_codes'.split()
NUMERIC = re.compile(r'-?\d+(?:\.\d+)?')
UNITS = {'03':'percent','04':'persons','05':'persons','06':'persons'}
FLAGS = {'':'observed','X':'missing_in_source','G':'shortened_annual_average','N':'missing_in_source','U':'missing_in_source','Y':'controlled_to_interpolated_statewide_totals','P':'provisional'}
UNKNOWN = 'not stated'


def digest(path):
    """Compute SHA-256 using a bounded buffer."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


@cache
def interval(year, period):
    """Retain the calendar window even when BLS qualifies the annual average."""
    month = int(period[1:])
    assert period == f'M{month:02}' and 1 <= month <= 13 and re.fullmatch(r'\d{4}',year)
    if month == 13:
        return year+'-01-01', year+'-12-31'
    prefix = f'{year}-{month:02}-'
    return prefix+'01', prefix+str(calendar.monthrange(int(year),month)[1])


def rows(path):
    """Read the bulk tab-delimited fields without stripping publisher padding from values."""
    with path.open(encoding='latin1',newline='') as stream:
        reader = csv.reader(stream,delimiter='\t')
        header = [field.strip() for field in next(reader)]
        for fields in reader:
            yield dict(zip(header,fields,strict=True))


def register(directory,label,manifest):
    """Reuse transfer receipts, preserving original transfer provenance distinct from local parsing."""
    paths = {}
    for name in FILES:
        address = BULK + name.removesuffix('.txt')
        transfer(name,address)
        path, = PRIVATE.glob('*/'+name)
        receipt = json.loads((RECEIPTS/(path.parent.name+'.json')).read_bytes())
        assert receipt['publisher_url'] == address
        paths[name] = path
        revision = '64d71070' if name in (SERIES,COUNTY) else '30ca6383'
        sidecar = dict(source_row=34,source_name=SOURCE,source_address=receipt['download_url'],publisher_address=address,
            request='Drive attachment GET',retrieved_utc=receipt['agent_download_utc'],drive_file_id=path.parent.name,
            file_name=name,file_bytes=receipt['file_bytes'],sha256=receipt['sha256'],release=name,status_in_source='see source footnotes',
            terms_file=dict(path=str(TERMS.relative_to(ROOT)),sha256=digest(TERMS),accepted=False),native_geography='county and equivalent' if name==COUNTY else 'BLS lookup table',
            native_time_step='month and annual average' if name==COUNTY else 'lookup table',coverage_start='1990-01-01' if name==COUNTY else 'not applicable to lookup',
            coverage_end='2026-10-31' if name==COUNTY else 'not applicable to lookup', snapshot=label,
            collector=dict(program='collectors/drive_handoff_transfer.py',working_copy_preserved_in_commit=revision),
            manual_steps='Owner transferred the unchanged publisher file to Drive moments after download.',notes='Precise publisher retrieval time unknown.')
        save_json(directory/(name+'.sidecar.json'),sidecar)
        manifest['external_originals'][name] = {key:sidecar[key] for key in ('drive_file_id','file_bytes','sha256','source_address')}
    return paths


def parse(directory,paths):
    """Write bounded state partitions and check every source field against their reconstructed rows."""
    series = {record['series_id']:record for record in rows(paths[SERIES])}
    measures = {record['measure_code']:record['measure_text'] for record in rows(paths[MEASURE])}
    areas = {record['area_code'] for record in rows(paths['la.area.txt']) if record['area_type_code']=='F'}
    native = {}
    for key,metadata in series.items():
        if metadata['area_type_code'] != 'F':
            continue
        area = metadata['area_code']
        assert re.fullmatch(r'CN\d{5}00000000',area) and area in areas
        native[key] = (area[2:7],metadata['measure_code'])
    flags = Counter()
    counts = Counter()
    variables = Counter()
    periods = Counter()
    counties = set()
    with ExitStack() as stack:
        writers = {}
        for ordinal,record in enumerate(rows(paths[COUNTY]),1):
            county,measure = native[record['series_id']]
            state = county[:2]
            if state not in writers:
                stream = stack.enter_context(gzip.GzipFile(directory/f'county-{state}.csv.gz','wb',compresslevel=5,mtime=0))
                writer = csv.writer(stack.enter_context(io.TextIOWrapper(stream,encoding='utf8',newline='')))
                writer.writerow(COLUMNS)
                writers[state] = writer
            year,period = record['year'],record['period']
            start,end = interval(year,period)
            raw,note = record['value'],record['footnote_codes']
            flag = FLAGS[note]
            number = raw.strip()
            if flag=='missing_in_source':
                assert number=='-'
                number=''
            else:
                assert NUMERIC.fullmatch(number)
            writers[state].writerow(('county',county,UNKNOWN,start,end,measures[measure],raw,number,flag,COUNTY,ordinal,record['series_id'],year,period,note))
            counts[year] += 1
            flags[flag] += 1
            variables[measure] += 1
            counties.add(county)
            periods[period] += 1
            if ordinal % 1000000 == 0:
                print('Parsed',ordinal,flush=True)
    assert set(variables)==set(UNITS)
    with ExitStack() as stack:
        readers = {state:csv.DictReader(stack.enter_context(gzip.open(directory/f'county-{state}.csv.gz','rt',newline=''))) for state in writers}
        for ordinal,record in enumerate(rows(paths[COUNTY]),1):
            county,measure = native[record['series_id']]
            derived = next(readers[county[:2]])
            assert derived['geo_code']==county and derived['variable']==measures[measure] and derived['source_row_number']==str(ordinal)
            restored = dict(series_id=derived['series_id'],year=derived['year'],period=derived['period'],value=derived['value_as_published'],footnote_codes=derived['footnote_codes'])
            assert record==restored
        assert all(next(reader,None) is None for reader in readers.values())
    save_json(directory/'variables.json',{measures[code]:dict(source_name=measures[code],measure_code=code,unit=UNITS[code],definition='BLS measure label; expanded definition not supplied in la.measure.') for code in variables})
    save_json(directory/'data-issues.json',dict(original_sha256={name:digest(path) for name,path in paths.items()}, reconstructed_rows=ordinal,county_codes=len(counties),state_partitions=len(writers),year_counts=counts,period_counts=periods,flag_counts=flags,footnotes={row['footnote_code']:row['footnote_text'] for row in rows(paths['la.footnote.txt'])},
        notes='M13 is an annual average. G denotes a shortened annual average. Y denotes controlling to interpolated statewide totals. Dash cells with N, U or X are unavailable, not confidentiality suppressions. No geographic vintage supplied. A vintage-specific row 1 check and the release immediately before 2017 remain unverified.'))


def collect(label,end_month):
    """Register complete originals without trimming their years to the end month."""
    root = SNAPSHOTS/label
    snapshot = json.loads((root/'manifest.json').read_bytes())
    assert snapshot['end_month']==end_month
    directory = root/ROW
    directory.mkdir(exist_ok=True)
    manifest = dict(snapshot=label,end_month=end_month,snapshot_date=snapshot['snapshot_date'],external_originals={})
    parse(directory,register(directory,label,manifest))
    manifest['files'] = {path.name:digest(path) for path in sorted(directory.iterdir()) if path.name!='manifest.json'}
    save_json(directory/'manifest.json',manifest)
    index(label,ROW)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
