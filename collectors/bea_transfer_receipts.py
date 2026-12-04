"""Snapshot the manual CAINC35 archive and reconstruct its all-areas table."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, digest, save_json
from check_gazetteer_codes import county_codes

AUDIT = runpy.run_path(str(next(ROOT.glob('access_test/row_36/*a479*/verify_owner_cainc35.py'))))
NAME = AUDIT['ARCHIVE_NAME']
ARCHIVE_HASH = 'c4750efcb4a461a17fd6c4d1edfc815cf04c7f4bd1fa2c0d9712fbffacd5c89e'
TERMS = next(ROOT.glob('access_test/row_36/*724*/evidence/terms.html'))
ADDRESS = 'https://apps.bea.gov/regional/histdata/releases/1123lapi/CAINC35.zip'
RELEASE = 'November 16, 2023'
ROW = 'row_36'
MEMBER = AUDIT['ALL_AREAS']
HEADER = AUDIT['METADATA_FIELDS'] + tuple(map(str,AUDIT['YEARS']))
YEARS = HEADER[8:]
STANDARD = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release source_record'.split()
LONG = 'transfer-all-areas.csv.gz'
LAYOUT = 'transfer-all-areas-layout.csv.gz'


def compressed_writer(stack, path):
    """Use deterministic compressed CSV, without embedding paths or times."""
    raw = stack.enter_context(path.open('wb'))
    compressed = stack.enter_context(gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=1))
    stream = stack.enter_context(io.TextIOWrapper(compressed,encoding='utf8',newline=''))
    return csv.writer(stream)


def kind(code):
    """Separate published aggregates from counties and BEA county-equivalent areas."""
    if code == '00000':
        return 'nation'
    if code.endswith('000'):
        return 'bea region' if code.startswith('9') else 'state'
    return 'county or bea combination area'


def derive_member(archive, directory, member, geography_fn, variables, layout_path, long_path, schema_path):
    """Retain every source field, annual value and trailer; check the serialized tables."""
    from contextlib import ExitStack
    flags = Counter()
    codes = set()
    used = set()
    trailer = []
    records = 0
    with ExitStack() as stack:
        layout = compressed_writer(stack,layout_path)
        layout.writerow(HEADER[:8])
        long = compressed_writer(stack,long_path)
        long.writerow(STANDARD)
        original = stack.enter_context(io.TextIOWrapper(archive.open(member),encoding='cp1252',newline=''))
        reader = csv.reader(original)
        assert tuple(next(reader)) == HEADER
        for position, record in enumerate(reader,1):
            if len(record)==1:
                trailer.append(record[0])
                continue
            assert not trailer and len(record)==len(HEADER)
            records += 1
            layout.writerow(record[:8])
            code = AUDIT['GEO_PATTERN'].fullmatch(record[0]).group(1)
            geography = geography_fn(code,record[1])
            if geography.startswith('county'):
                codes.add(code)
            variable = record[4]
            assert record[7] == variables[variable]['unit']
            used.add(variable)
            for year,raw in zip(YEARS,record[8:],strict=True):
                if raw == '(NA)':
                    value,flag = '', 'missing_in_source'
                else:
                    assert AUDIT['NUMBER_PATTERN'].fullmatch(raw)
                    value,flag = raw,'observed'
                flags[flag] += 1
                long.writerow([geography,code,'',year+'-01-01',year+'-12-31',variable,raw,value,flag,RELEASE,position])
    assert tuple(trailer)==AUDIT['EXPECTED_TRAILER']
    assert used == set(variables)
    # Compare complete reconstructed rows, not sums or samples of measures.
    save_json(schema_path, dict(header=HEADER,trailer=trailer,input_sha256=ARCHIVE_HASH,member=member))
    schema = json.loads((schema_path).read_text())
    with io.TextIOWrapper(archive.open(member),encoding='cp1252',newline='') as source, gzip.open(long_path,'rt',newline='') as cells, gzip.open(layout_path,'rt',newline='') as context:
        rows = csv.reader(source)
        values = csv.reader(cells)
        labels = csv.reader(context)
        assert next(rows)==schema['header'] and next(values)==STANDARD and next(labels)==schema['header'][:8]
        for position, label_row in enumerate(labels,1):
            rebuilt = label_row.copy()
            code = AUDIT['GEO_PATTERN'].fullmatch(label_row[0]).group(1)
            for year in YEARS:
                cell = next(values)
                assert cell[1]==code and cell[3:6]==[year+'-01-01',year+'-12-31',label_row[4]] and cell[-1]==str(position)
                rebuilt.append(cell[6])
            assert rebuilt==next(rows)
        assert next(values,None) is None and list(rows)==[[text] for text in schema['trailer']]
    assert sum(flags.values()) == records * len(YEARS)
    return flags, codes, trailer, records


def derive(archive, directory, label):
    """Reconstruct the all-areas table and verify its reference county codes."""
    definitions = ElementTree.fromstring(archive.read(AUDIT['DEFINITIONS']))
    variables = {}
    for line in definitions.findall('LINE'):
        variables[line.findtext('Code')] = dict(source_name=line.findtext('Description'), definition=line.findtext('Definition'),unit='Thousands of dollars')
    flags,codes,trailer,records = derive_member(archive,directory,MEMBER,lambda code,name: kind(code),variables,directory/LAYOUT,directory/LONG,directory/'layout.json')
    assert len(codes)==3140 and records==73600 and flags['missing_in_source']==82109
    exceptions = {}
    for year in YEARS:
        path = SNAPSHOTS/label/'row_01'/f'all-geocodes-v{year}.xlsx'
        if path.exists():
            exceptions[year] = sorted(codes-county_codes(path))
    save_json(directory/'variables.json',variables)
    save_json(directory/'issues.json',dict(original_sha256=ARCHIVE_HASH, all_areas_records=73600, county_or_equivalent_codes=len(codes), value_flags=flags,
        suppression_markers=0, observation_year_roster_exceptions_including_unavailable_series=exceptions, boundary_vintage='Not a single dated county roster. See archive footnotes for Alaska, Hawaii and Virginia.',
        release_note=trailer[2],unpublished_years='2023–2025', other_members='See companion-issues.json for the 57 separate member reconstructions.'))


def collect(label,end_month):
    """Register the whole owner handoff, never requesting the robots-excluded URL."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',label) and re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',end_month) and end_month>='2017-01'
    body = (ROOT/'manual/row_36'/NAME).read_bytes()
    assert digest(body)==ARCHIVE_HASH
    receipt = json.loads(TERMS.with_suffix('.html.json').read_text())
    assert digest(TERMS.read_bytes())==receipt['sha256']
    destination = SNAPSHOTS/label/ROW
    assert not destination.exists()
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        directory = Path(temporary)/ROW
        directory.mkdir()
        (directory/NAME).write_bytes(body)
        with ZipFile(directory/NAME) as archive:
            assert archive.testzip() is None and len(archive.namelist())==60
            AUDIT['verify_documents'](archive)
            derive(archive,directory,label)
            from derive_bea_companions import companions
            companions(directory,archive)
        save_json(directory/(NAME+'.sidecar.json'), dict(source_row=36,source_name='BEA county personal income',source_address=ADDRESS,request='Listed publisher URL; exact browser request not supplied.',retrieved_utc='Not supplied.',
            sha256=ARCHIVE_HASH,file_name=NAME,file_bytes=len(body),release=RELEASE,status_in_source='2022 new; 2013–2021 revised. No provisional or final label stated.',
            terms_file=dict(path=str(TERMS.relative_to(ROOT)),sha256=receipt['sha256'],accepted=False),native_geography='county, combination area, state, region, nation and statistical areas',native_time_step='annual',coverage_start='1969',coverage_end='2022',
            collector=dict(path='collectors/bea_transfer_receipts.py',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()),snapshot=label,manual_steps='Luke supplied the original archive under Q-027. Browser receipt unavailable.',notes='U.S. Bureau of Economic Analysis, CAINC35: Personal current transfer receipts. Do not substitute total transfers for missing years.'))
        files = {str(path.relative_to(directory)):digest(path.read_bytes()) for path in sorted(directory.rglob('*')) if path.is_file()}
        save_json(directory/'manifest.json',dict(files=files,end_month=end_month,snapshot=label,snapshot_date=datetime.now(timezone.utc).date().isoformat()))
        directory.rename(destination)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments=parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
