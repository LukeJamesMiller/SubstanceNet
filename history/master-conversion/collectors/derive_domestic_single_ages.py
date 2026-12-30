"""Reconstruct the domestic Census county single-year-of-age CSVs in source order."""
import argparse
import csv
import gzip
import io
import json
from time import monotonic

from census_population import MANIFEST, ROW, SNAPSHOTS, digest, save_json, screen
from derive_county_grouped_ages import LONG_HEADER
from derive_municipio_age_series import DIRECTORY, interpret
from profile_population_single_age import FIELDS, PROFILE

MEASURES = FIELDS[7:]
HEADER = LONG_HEADER + ['AGE']
DICTIONARY = 'domestic-single-age-definitions.json'
ISSUES = 'domestic-single-age-issues.json'
YEARS = range(2023, 2026)


def reconstruct(path, files, profile, layout):
    """Write three person counts per record, then independently read the table back."""
    receipt = json.loads(path.with_suffix('.csv.sidecar.json').read_text())
    assert digest(path.read_bytes()) == files[path.name] == receipt['sha256']
    with path.open(encoding='utf-8-sig', newline='') as source:
        heading, *records = csv.reader(source)
    assert heading == FIELDS
    # Empty trailing lines are counted in the saved profile, not population observations.
    trailing = 0
    while records and not records[-1]:
        trailing += 1
        records.pop()
    assert len(records) == profile['records'] and trailing == profile['empty_lines']
    assert not profile['outside_reference'] and not profile['nonnumeric_cells']
    assert set(layout['dates']) == set(profile['date_codes'])
    table = path.with_suffix('.long.csv.gz')
    with table.open('wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', mtime=0, compresslevel=3) as compressed, io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(HEADER)
        for position, record in enumerate(records, 1):
            descriptors = record[:7]
            county = record[1] + record[2]
            date = layout['dates'][record[5]]['date']
            for field, value in zip(MEASURES, record[7:], strict=True):
                assert value.isascii() and value.isdecimal()
                writer.writerow(['county', county, layout['boundary_year'], date, date, field, value, value,
                                 'observed', receipt['release'], position] + descriptors)
    with gzip.open(table, 'rt', encoding='utf-8', newline='') as stream:
        cells = csv.reader(stream)
        assert next(cells) == HEADER
        for position, record in enumerate(records, 1):
            rebuilt = []
            for field in MEASURES:
                cell = next(cells)
                assert cell[5] == field and cell[6] == cell[7] and cell[8] == 'observed'
                assert cell[10] == str(position) and cell[11:] == record[:7]
                if not rebuilt:
                    rebuilt.extend(cell[11:])
                rebuilt.append(cell[6])
            assert rebuilt == record
        assert next(cells, None) is None
    screen(gzip.decompress(table.read_bytes()))
    files[table.name] = digest(table.read_bytes())
    return dict(source_sha256=receipt['sha256'], records=len(records), counties=profile['counties'],
                numeric_cells=len(records)*len(MEASURES), unavailable_cells=0, suppressed_cells=0,
                trailing_empty_lines=trailing, unmatched_county_codes=[])


def derive(label):
    """Use the verified whole files and the layouts that apply to both counties and municipios."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / MANIFEST).read_text())
    files = manifest['files']
    profile_bytes = (directory / PROFILE).read_bytes()
    assert digest(profile_bytes) == files[PROFILE]
    profiles = json.loads(profile_bytes)
    definitions = {}
    reports = {}
    started = monotonic()
    for year in YEARS:
        stem = f'cc-est{year}-syasex'
        layout = interpret(DIRECTORY / (stem+'.pdf'), MEASURES)
        assert layout['boundary_year'] == str(year)
        layout.update(fields=FIELDS, age_key='AGE is single-year of age (0, 1, 2,… 84, 85+ years).')
        definitions[year] = layout
        names = sorted(name for name in profiles if name.startswith(stem))
        assert len(names) == 51
        for position, name in enumerate(names, 1):
            reports[name] = reconstruct(directory / name, files, profiles[name], layout)
            if position % 10 == 0 or position == len(names):
                print(f'{monotonic()-started:.1f}s: Vintage {year}, {position}/{len(names)}', flush=True)
    for name, document in ((DICTIONARY, definitions), (ISSUES, reports)):
        save_json(directory / name, document)
        body = (directory / name).read_bytes()
        screen(body)
        files[name] = digest(body)
    save_json(directory / MANIFEST, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
