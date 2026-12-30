"""Reconstruct the state files of county age and sex estimates for 2019 and 2020."""
import argparse
import csv
import gzip
import io
import json
import re
from time import monotonic

from census_population import MANIFEST, NUMBER, ROW, SNAPSHOTS, county_codes, digest, save_json, screen
from derive_county_grouped_ages import DESCRIPTORS, LONG_HEADER
from derive_municipio_age_series import interpret
from state_grouped_age_layouts import DOCUMENTS, YEARS

DICTIONARY = 'state-grouped-age-definitions.json'
ISSUES = 'state-grouped-age-issues.json'
FLAG = 'area_not_formed_at_census'


def reconstruct(path, files, metadata, roster, year):
    """Write and check every measure, including X for post-census areas in Alaska."""
    receipt = json.loads(path.with_suffix('.csv.sidecar.json').read_text())
    assert digest(path.read_bytes()) == files[path.name] == receipt['sha256']
    with path.open(encoding='latin1',newline='') as stream:
        header,*records = csv.reader(stream)
    assert header == metadata['fields']
    measures = header[len(DESCRIPTORS):]
    state = path.stem[-2:]
    vintage = metadata['boundary_year']
    table = path.with_suffix('.long.csv.gz')
    coordinates = set()
    codes = set()
    marker_count = 0
    with table.open('wb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',mtime=0,compresslevel=3) as compressed, io.TextIOWrapper(compressed,encoding='utf-8',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(LONG_HEADER)
        for position, record in enumerate(records,1):
            summary,printed_state,county,_,_,date_code = record[:6]
            assert summary in ('050','50') and re.fullmatch(r'\d{1,2}',printed_state) and printed_state.zfill(2) == state
            assert re.fullmatch(r'\d{1,3}',county)
            code = state+county.zfill(3)
            codes.add(code)
            assert (code,date_code) not in coordinates
            coordinates.add((code,date_code))
            date = metadata['dates'][date_code]['date']
            for field,value in zip(measures,record[6:],strict=True):
                numeric,flag = value,'observed'
                if value == 'X':
                    assert year == 2020 and code in ('02063','02066') and date_code == '1'
                    marker_count += 1
                    numeric,flag = '',FLAG
                else:
                    assert NUMBER.fullmatch(value)
                writer.writerow(['county',code,vintage,date,date,field,value,numeric,flag,receipt['release'],position]+record[:6])
    assert len(coordinates) == len(codes)*len(metadata['dates'])
    with gzip.open(table,'rt',encoding='utf-8',newline='') as stream:
        cells = csv.reader(stream)
        assert next(cells) == LONG_HEADER
        for position, record in enumerate(records,1):
            rebuilt = []
            for field in measures:
                cell = next(cells)
                assert cell[5] == field and cell[10] == str(position) and cell[11:] == record[:6]
                assert cell[7:9] == (['',FLAG] if cell[6]=='X' else [cell[6],'observed'])
                if not rebuilt:
                    rebuilt.extend(cell[11:])
                rebuilt.append(cell[6])
            assert rebuilt == record
        assert next(cells,None) is None
    screen(gzip.decompress(table.read_bytes()))
    files[table.name] = digest(table.read_bytes())
    return dict(source_sha256=receipt['sha256'],records=len(records),counties=len(codes),measure_cells=len(records)*len(measures),
                inapplicable_cells=marker_count,explicit_suppressions=0,roster_year=vintage or year,unmatched_codes=sorted(codes-roster))


def derive(label):
    """Register all state tables after validating their local originals and dated layouts."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    issues = {'flag_meanings':{FLAG:'The area did not exist at the 2010 Census. X is not a suppression.'},'files':{}}
    definitions = {}
    started = monotonic()
    for year in YEARS:
        stem = f'cc-est{year}-agesex'
        paths = sorted(directory.glob((stem if year == 2019 else stem.upper())+'-??.csv'))
        assert len(paths) == 51
        with paths[0].open(encoding='latin1',newline='') as stream:
            fields = next(csv.reader(stream))
        assert fields[:6] == DESCRIPTORS and len(set(fields)) == len(fields) == 96
        metadata = interpret(DOCUMENTS/(stem+'.pdf'),fields[6:],require_boundary=year!=2019)
        assert len(metadata['dates']) == (12 if year==2019 else 14)
        metadata.update(fields=fields,encoding='latin1')
        definitions[year] = metadata
        roster = county_codes(directory.parent/'row_01'/f'all-geocodes-v{year}.xlsx')
        for position,path in enumerate(paths,1):
            issues['files'][path.name] = reconstruct(path,manifest['files'],metadata,roster,year)
            if position%10 == 0 or position == len(paths):
                print(f'{monotonic()-started:.1f}s Vintage {year}: {position}/{len(paths)} files',flush=True)
    for name,document in ((DICTIONARY,definitions),(ISSUES,issues)):
        save_json(directory/name,document)
        body = (directory/name).read_bytes()
        screen(body)
        manifest['files'][name] = digest(body)
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
