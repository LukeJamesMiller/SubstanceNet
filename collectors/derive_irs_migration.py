"""Reshape the two national county flow CSV members of each whole IRS release separately."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import re
import time
from zipfile import ZipFile

from census_gazetteer import SNAPSHOTS, digest, save_json
from census_health_insurance import screen
from irs_migration import ROW

VARIABLES = {'n1': ('Number of returns','returns'), 'n2': ('Number of individuals','individuals'),
             'agi': ('Adjusted Gross Income (AGI)','thousands of dollars')}
LONG = ('geo_type','geo_code','geo_vintage','period_start','period_end','variable',
        'value_as_published','value','value_flag','source_release','source_record')
SPECIAL = {57,58,59,96,97,98}
LEGACY_ENCODING = {'2122','2223'}
MANIFEST = 'manifest.json'


def derive_member(directory, release, member, raw, archive_hash):
    """Keep all six descriptors with each measure; verify reconstructed fields and flag counts."""
    pair = member[-8:-4]
    encoding = 'cp1252' if pair in LEGACY_ENCODING else 'utf-8-sig'
    records = list(csv.reader(io.StringIO(raw.decode(encoding), newline='')))
    header = records.pop(0)
    inflow = member.startswith('countyinflow')
    focal, remote = ('y2','y1') if inflow else ('y1','y2')
    assert header == [focal+'_statefips',focal+'_countyfips',remote+'_statefips',remote+'_countyfips',
                      remote+'_state',remote+'_countyname',*VARIABLES]
    path = directory / (member + '.gz')
    types = Counter()
    suppressed = Counter()
    states = set()
    year_start = release['coverage_start']+'-01-01'
    year_end = release['coverage_end']+'-12-31'
    with gzip.GzipFile(str(path),'wb',compresslevel=3,mtime=0) as compressed, io.TextIOWrapper(compressed,encoding='utf-8',newline='') as output:
        writer = csv.writer(output)
        writer.writerow((*LONG,*header[:6]))
        for position, record in enumerate(records,1):
            assert len(record) == 9
            state, county, other_state, other_county = record[:4]
            assert all(code.isascii() and code.isdigit() for code in record[:4])
            assert max(len(state),len(other_state)) <= 2 and max(len(county),len(other_county)) <= 3
            states.add(state)
            # The composite key uses fixed field widths. The four exact code strings follow it.
            primary = state.zfill(2)+county.zfill(3)
            secondary = other_state.zfill(2)+other_county.zfill(3)
            code = secondary+'_'+primary if inflow else primary+'_'+secondary
            if int(other_state) in SPECIAL or not int(county) or not int(other_county):
                kind = 'migration_summary'
            elif primary == secondary:
                kind = 'nonmigrant_county'
            else:
                kind = 'county_pair'
            types[kind] += 1
            for variable, text in zip(VARIABLES,record[6:],strict=True):
                assert re.fullmatch(r'-?\d+',text)
                flag = 'suppressed_by_source' if text == '-1' else 'observed'
                if text == '-1':
                    suppressed[variable] += 1
                writer.writerow((kind,code,'not stated',year_start,year_end,variable,text,
                    '' if text == '-1' else text,flag,release['release'],position,*record[:6]))
    assert len(states) == 51
    flags = Counter()
    with gzip.open(path,'rt',newline='') as parsed:
        reader = csv.DictReader(parsed)
        for position, original in enumerate(records,1):
            values = []
            for variable in VARIABLES:
                row = next(reader)
                assert row['variable'] == variable and row['source_record'] == str(position)
                assert [row[key] for key in header[:6]] == original[:6]
                values.append(row['value_as_published'])
                if row['value_flag'] == 'suppressed_by_source':
                    assert row['value'] == ''
                    flags[variable] += 1
            assert values == original[6:]
        assert next(reader,None) is None and flags == suppressed
    screen(path.read_bytes())
    return path,dict(archive_sha256=archive_hash, member_sha256=digest(raw),encoding=encoding,
        records=len(records),record_types=types, suppressed_cells=suppressed, focal_state_codes=sorted(states))


def derive(label):
    """Profile each release; do not infer migration flows from the published summaries."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    tables = {}
    start = time.monotonic()
    for path in sorted(directory.glob('*migrationdata.zip')):
        release = json.loads((directory/(path.name+'.sidecar.json')).read_text())
        archive_hash = digest(path.read_bytes())
        assert archive_hash == release['sha256'] == manifest['files'][path.name]
        with ZipFile(path) as archive:
            for direction in ('inflow','outflow'):
                member = 'county'+direction+path.name[:4]+'.csv'
                table, metadata = derive_member(directory,release,member,archive.read(member),archive_hash)
                tables[table.name] = metadata
                manifest['files'][table.name] = digest(table.read_bytes())
                print(f'{time.monotonic()-start:.1f}s: reconstructed {member}: {metadata["records"]} records',flush=True)
    for name, content in [('county-flows-issues.json',tables),('county-flows-variables.json',VARIABLES)]:
        path = directory / name
        save_json(path,content)
        manifest['files'][name] = digest(path.read_bytes())
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
