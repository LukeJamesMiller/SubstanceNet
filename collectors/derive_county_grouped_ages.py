"""Reconstruct the national grouped-age county estimates from their printed cells."""
import argparse
import csv
import gzip
import io
import json
import re
from time import monotonic

from census_population import MANIFEST, NUMBER, ROW, SNAPSHOTS, county_codes, digest, save_json, screen
from derive_municipio_age_series import DIRECTORY, interpret
from derive_population_municipio_archives import FIELDS

YEARS = range(2021, 2026)
DESCRIPTORS = ['SUMLEV','STATE','COUNTY','STNAME','CTYNAME','YEAR']
LONG_HEADER = FIELDS[:-1] + DESCRIPTORS
DICTIONARY = 'national-grouped-ages-definitions.json'
ISSUES = 'national-grouped-ages-issues.json'
ENCODINGS = {2022:'utf-8'}  # The other four files encode the ñ in Doña Ana with byte F1.


def derive_file(directory, files, year):
    """Keep all six source descriptors and independently read back every record."""
    stem = f'cc-est{year}-agesex'
    path = directory/(stem+'-all.csv')
    encoding = ENCODINGS.get(year,'latin1')
    receipt = json.loads((directory/(path.name+'.sidecar.json')).read_text())
    assert digest(path.read_bytes()) == files[path.name] == receipt['sha256']
    with path.open(encoding=encoding,newline='') as stream:
        header,*records = csv.reader(stream)
    assert header[:6] == DESCRIPTORS and len(header) == len(set(header)) == 96
    measures = header[6:]
    metadata = interpret(DIRECTORY/(stem+'.pdf'),measures)
    metadata.update(source_sha256=files[path.name],fields=header,encoding=encoding)
    dates = metadata['dates']
    vintage = metadata['boundary_year']
    roster = county_codes(directory.parent/'row_01'/f'all-geocodes-v{vintage}.xlsx')
    table = path.with_suffix('.long.csv.gz')
    keys = set()
    codes = set()
    with table.open('wb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',mtime=0,compresslevel=3) as compressed, io.TextIOWrapper(compressed,encoding='utf-8',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(LONG_HEADER)
        for position,record in enumerate(records,1):
            summary,state,county,_,_,date_code = record[:6]
            assert summary in ('050','50') and re.fullmatch(r'\d{1,2}',state) and re.fullmatch(r'\d{1,3}',county)
            code = state.zfill(2)+county.zfill(3)
            key = (code,date_code)
            assert key not in keys
            keys.add(key)
            codes.add(code)
            date = dates[date_code]['date']
            for field,value in zip(measures,record[6:],strict=True):
                assert NUMBER.fullmatch(value), (field,value)
                writer.writerow(['county',code,vintage,date,date,field,value,value,'observed',receipt['release'],position]+record[:6])
    assert len(keys) == len(codes)*len(dates) and len({code[:2] for code in codes}) == 51
    with gzip.open(table,'rt',encoding='utf-8',newline='') as stream:
        cells = csv.reader(stream)
        assert next(cells) == LONG_HEADER
        for position,record in enumerate(records,1):
            rebuilt = []
            for field in measures:
                cell = next(cells)
                assert cell[5] == field and cell[6] == cell[7] and cell[8] == 'observed'
                assert cell[10] == str(position) and cell[11:] == record[:6]
                if not rebuilt:
                    rebuilt.extend(cell[11:])
                rebuilt.append(cell[6])
            assert rebuilt == record
        assert next(cells,None) is None
    screen(gzip.decompress(table.read_bytes()))
    files[table.name] = digest(table.read_bytes())
    issues = dict(records=len(records),counties=len(codes),measure_cells=len(records)*len(measures),
                  boundary_year=vintage,date_codes=len(dates),unmatched_codes=sorted(codes-roster),
                  missing_cells=0,explicit_suppressions=0)
    return path.name,metadata,issues


def derive(label):
    """Register only tables that pass local reconstruction."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    definitions = {}
    issues = {}
    started = monotonic()
    for year in YEARS:
        name,metadata,counts = derive_file(directory,manifest['files'],year)
        definitions[name] = metadata
        issues[name] = counts
        print(f'{monotonic()-started:.1f}s {year}: {counts}',flush=True)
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
