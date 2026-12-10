"""Build lossless D176 annual county tables from registered national exports, offline."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re

import pyarrow as arrow
import pyarrow.parquet as parquet
from index_changed_source import index

SNAPSHOTS = Path(__file__).resolve().parents[1] / 'snapshots'
ROW = 'row_09'
MANIFEST = 'manifest.json'
COUNTY = 'Residence County (without Puerto Rico) Code'
GROUP = 'UCD - Drug/Alcohol Induced Code'
IDENTIFIERS = ['Notes', 'Residence County (without Puerto Rico)', COUNTY, 'Year', 'Year Code']
GROUP_FIELDS = ['UCD - Drug/Alcohol Induced', GROUP]
MEASURES = ['Deaths', 'Population', 'Crude Rate', 'Crude Rate Lower 95% Confidence Interval',
            'Crude Rate Upper 95% Confidence Interval', 'Crude Rate Standard Error']
YEARS = range(2018, 2026)
SERIES = ['drug-and-alcohol', 'suicide', 'any-opioid', 'heroin', 'natural-semisynthetic', 'methadone',
          'synthetic-other-than-methadone', 'cocaine', 'psychostimulants']
NUMBER = re.compile(r'\d+(?:\.\d+)?')


def save(path, record):
    """Save a reproducible human-readable receipt."""
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')


def flag(value, status):
    """Classify only explicit source markers; never estimate a hidden count."""
    if value == 'Suppressed':
        return 'suppressed_by_source'
    if value == 'Not Available':
        return 'unavailable_in_source'
    assert NUMBER.fullmatch(value), value
    return 'provisional' if status == 'provisional' else 'observed'


def parse_export(source, output, reference_codes, manifest):
    """Preserve each native column and compare the read-back table to the parsed source."""
    content = source.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    metadata = json.loads(source.with_suffix('.tsv.sidecar.json').read_text())
    assert digest == metadata['sha256'] == manifest[source.name]
    body, footer = content.decode('utf-8-sig').split('"---"', 1)
    assert all(label in footer for label in ('Suggested Citation:', 'Caveats:', 'Query Parameters:'))
    reader = csv.DictReader(io.StringIO(body), delimiter='\t')
    combined = 'drug-and-alcohol' in source.name
    fields = IDENTIFIERS + (GROUP_FIELDS if combined else []) + MEASURES
    assert reader.fieldnames == fields
    records = list(reader)
    year = metadata['coverage_start'][:4]
    status = metadata['status_in_source']
    assert status == ('provisional' if year == '2025' else 'final')
    assert metadata['coverage_start'] == year + '-01' and metadata['coverage_end'] == year + '-12'
    keys = set()
    codes = set()
    for record in records:
        code = record[COUNTY]
        assert re.fullmatch(r'\d{5}', code) and not code.startswith('72')
        assert record['Year Code'] == year and None not in record and None not in record.values()
        if combined:
            assert record[GROUP] in ('A', 'D')
        keys.add((code, record.get(GROUP)))
        codes.add(code)
    assert len(codes) == 3142 and len(keys) == len(records) == (6284 if combined else 3142)
    table = arrow.Table.from_pylist(records)
    counts = Counter()
    for measure in MEASURES:
        flags = [flag(record[measure], status) for record in records]
        counts.update(flags)
        table = table.append_column(measure + ' flag', arrow.array(flags))
    table = table.replace_schema_metadata({'original': source.name, 'sha256': digest,
                                           'status_in_source': status, 'source_release': metadata['release']})
    target = output / (source.stem + '.parquet')
    parquet.write_table(table, target, compression='zstd')
    rebuilt = parquet.read_table(target)
    assert rebuilt.equals(table, check_metadata=True) and rebuilt.select(fields).to_pylist() == records
    assert counts['suppressed_by_source'] == sum(list(record.values()).count('Suppressed') for record in records)
    return dict(original_sha256=digest, rows=len(records), flags=counts,
                zero_death_cells=sum(record['Deaths'] == '0' for record in records),
                codes_outside_observation_year_census_list=sorted(codes - reference_codes))


def build(label):
    """Process the annual D176 batch, then register all verified tables once."""
    root = SNAPSHOTS / label
    directory = root / ROW
    output = directory / 'annual-tables'
    output.mkdir(exist_ok=True)
    manifest = json.loads((directory / MANIFEST).read_text())
    checks = {}
    for year in YEARS:
        census = root / 'row_01' / f'annual-geographies-{year}.csv.gz'
        with gzip.open(census, 'rt', newline='') as stream:
            reference = {record['geo_code'] for record in csv.DictReader(stream) if record['geo_type'] == 'county'}
        assert len(reference) >= 3100
        for series in SERIES:
            source = directory / f'D176-{year}-{series}-annual-01.tsv'
            checks[source.name] = parse_export(source, output, reference, manifest['files'])
    save(output / 'checks.json', checks)
    for path in output.iterdir():
        manifest['files'][str(path.relative_to(directory))] = hashlib.sha256(path.read_bytes()).hexdigest()
    save(directory / MANIFEST, manifest)
    index(label, ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    build(parser.parse_args().snapshot)
