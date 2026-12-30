"""Parse and reconstruct the Census County Business Patterns island county-equivalent files."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import re
from time import monotonic
from zipfile import ZipFile

from census_business_patterns import MANIFEST, ROOT, ROW, SNAPSHOTS, digest, save_json, screen
from profile_business_patterns import OUTPUT as PROFILE

LAYOUTS = ROOT / 'collectors/evidence/cbp'
LAYOUT_YEARS = (2014, 2015, 2017, 2018, 2020)
LONG = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable',
        'value_as_published', 'value', 'value_flag', 'source_release', 'source_record')
DICTIONARY = 'island-variable-dictionary.json'
ISSUES = 'island-table-issues.json'
NOISED = ('emp', 'qp1', 'ap')
SIZE_MARKER = 'not_available_or_not_comparable'
NOISE_FLAG = 'noise_infused_by_source'
PROGRESS_INTERVAL = 20000


def definitions(year, measures):
    """Read the applicable record layout, including the wrapped establishment size classes."""
    layout_year = max(start for start in LAYOUT_YEARS if start <= year)
    stem = f'county_layout_{layout_year}' if layout_year < 2018 else f'county-layout-{layout_year}'
    path = LAYOUTS / (stem+'.txt')
    receipt = json.loads(path.with_suffix('.request.json').read_text())
    assert digest(path.read_bytes()) == receipt['sha256']
    result = {}
    for name in measures:
        match = re.search(r'^'+re.escape(name.upper())+r'[ \t]+N[ \t]+([^\n]+(?:\n[ \t]+[\d,]+[- ][^\n]+)?)', path.read_text(), re.M)
        assert match, (name, path)
        unit = 'establishments'
        if name in NOISED:
            unit = 'employees' if name == 'emp' else 'thousands of dollars'
        result[name] = dict(column=name, definition=' '.join(match[1].split()), unit=unit, layout=receipt['address'])
    return result


def treatment(name, record):
    """Interpret only explicit publisher markers. Keep suppressed printed zeros out of numeric use."""
    text = record[name]
    if name in NOISED:
        marker = record[name+'_nf']
        if marker in ('D', 'S'):
            assert text == '0'
            return '', 'suppressed_by_source'
        assert marker in ('G', 'H', 'J') and text.isdigit(), (marker, name)
        return text, NOISE_FLAG
    if text == 'N':
        assert name.startswith('n')
        return '', SIZE_MARKER
    assert text.isdigit(), name
    return text, 'observed'


def derive(path, facts, layout):
    """Keep all identifiers and noise/range codes alongside each measure for reversible parsing."""
    sidecar = json.loads(path.with_suffix('.zip.sidecar.json').read_text())
    checksum = digest(path.read_bytes())
    assert checksum == sidecar['sha256'] == facts['sha256']
    year = str(facts['reference_year'])
    fields = facts['fields']
    measures = [*NOISED, *fields[fields.index('est'):fields.index('n1000_4')+1]]
    descriptors = [name for name in fields if name not in measures]
    layout[year] = definitions(int(year), measures)
    periods = dict.fromkeys(measures, (year+'-01-01', year+'-12-31'))
    # Employment refers to the pay period including March 12; an employer's exact bounds are unknown.
    periods['emp'] = ('', '')
    periods['qp1'] = (year+'-01-01', year+'-03-31')
    table = path.with_suffix('.long.csv.gz')
    counts = Counter()
    geo_counts = Counter()
    started = monotonic()
    with ZipFile(path) as archive, io.TextIOWrapper(archive.open(path.stem+'.txt'), newline='') as original, gzip.GzipFile(str(table), 'wb', compresslevel=4, mtime=0) as compressed, io.TextIOWrapper(compressed, newline='') as output:
        reader = csv.DictReader(original)
        assert reader.fieldnames == fields
        writer = csv.writer(output)
        writer.writerow((*LONG, *descriptors))
        for position, record in enumerate(reader, 1):
            context = [record[name] for name in descriptors]
            code = record['fipstate']+record['fipscty']
            assert re.fullmatch(r'[0-9]{5}', code)
            geography = 'county_unspecified' if record['fipscty']=='999' else 'county_equivalent'
            geo_counts[geography] += 1
            for name in measures:
                number, flag = treatment(name, record)
                counts[flag] += 1
                writer.writerow((geography, code, 'not stated', *periods[name], name, record[name], number,
                                 flag, sidecar['release'], position, *context))
            if position % PROGRESS_INTERVAL == 0:
                print(f'{year}: wrote {position} records in {monotonic()-started:.1f}s', flush=True)
    # Reconstruct the ordered parsed original from disk. Never compare against another edition.
    with ZipFile(path) as archive, io.TextIOWrapper(archive.open(path.stem+'.txt'), newline='') as original, gzip.open(table, 'rt', newline='') as derived:
        reader = csv.reader(original)
        assert next(reader) == fields
        cells = csv.DictReader(derived)
        for position, published in enumerate(reader, 1):
            reconstructed = {}
            for name in measures:
                cell = next(cells)
                assert cell['variable'] == name and cell['source_record'] == str(position)
                assert cell['geo_code'] == cell['fipstate']+cell['fipscty']
                for descriptor in descriptors:
                    assert reconstructed.setdefault(descriptor, cell[descriptor]) == cell[descriptor]
                reconstructed[name] = cell['value_as_published']
                assert (cell['value'],cell['value_flag']) == treatment(name, reconstructed)
            assert [reconstructed[field] for field in fields] == published
        assert next(cells, None) is None and position == facts['records']
    withheld = 0
    for noise_counts in facts['noise_flag_counts'].values():
        withheld += noise_counts.get('D', 0)+noise_counts.get('S', 0)
    assert counts['suppressed_by_source'] == withheld and counts[SIZE_MARKER] == facts['size_class_N_cells']
    assert sum(counts.values()) == position*len(measures)
    print(f'{year}: reconstructed {position} records, {sum(counts.values())} cells in {monotonic()-started:.1f}s', flush=True)
    return dict(original=path.name, sha256=checksum, records=position, measure_cells=counts,
                geographic_records=geo_counts, reference_year_roster_exceptions=facts['reference_year_roster_exceptions'])


def run(label):
    """Register the checked island tables with their input hashes, dictionary and scope limitations."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    coverage = json.loads((directory/PROFILE).read_text())
    layout = {}
    tables = {}
    for path in sorted(directory.glob('*pr_ia_co.zip')):
        table = path.with_suffix('.long.csv.gz')
        tables[table.name] = derive(path, coverage[path.name], layout)
    assert len(tables) == 10
    save_json(directory/DICTIONARY, layout)
    save_json(directory/ISSUES, dict(tables=tables, flags={SIZE_MARKER:'N: Not available or not comparable',
        NOISE_FLAG:'Published employment or payroll with source noise flag G, H or J.'},
        geography='Publisher county-equivalent categories are kept. Code 999 is not a specific county. No boundary vintage assigned.',
        timing='Annual establishment series. Employment refers to mid-March; exact pay-period bounds are unknown. Payroll covers the first quarter or full year.',
        disclosure='D and S qualify printed zeros. Missing industry rows are not zero-establishment rows. EMPFLAG and all noise flags are retained as text.',
        industry='2012 NAICS through 2016; 2017 NAICS in 2017–2023. Keep industry strings, including punctuation.'))
    for name in (*tables, DICTIONARY, ISSUES):
        payload = (directory/name).read_bytes()
        screen(payload)
        manifest['files'][name] = digest(payload)
    save_json(directory/MANIFEST, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    run(parser.parse_args().snapshot)
