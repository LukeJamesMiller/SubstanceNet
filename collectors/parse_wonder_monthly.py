"""Derive registered D176 monthly county exports without contacting WONDER."""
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
from parse_wonder_annual import COUNTY, GROUP, GROUP_FIELDS, IDENTIFIERS, MANIFEST, MEASURES, ROW, SNAPSHOTS, flag, save

MONTH_FIELDS = IDENTIFIERS[:3] + ['Month', 'Month Code']
MONTH_MEASURES = MEASURES[:-1]
COUNTY_PATTERN = re.compile(r'[0-9]{5}')


def derive(source, destination, manifest, reference):
    """Read one verified TSV and compare all reconstructed native cells in source order."""
    sidecar = json.loads(source.with_suffix('.tsv.sidecar.json').read_text())
    content = source.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    assert digest == sidecar['sha256'] == manifest[source.name]
    assert len(content) == sidecar['file_bytes'] and sidecar['native_time_step'] == 'monthly'
    year, first = sidecar['coverage_start'].split('-')
    last_year, last = sidecar['coverage_end'].split('-')
    assert year == last_year and 1 <= int(first) <= int(last) <= 12
    status = sidecar['status_in_source']
    assert status == ('provisional' if year == '2025' else 'final')
    body, footer = content.decode('utf-8-sig').split('"---"', 1)
    assert all(label in footer for label in ('Suggested Citation:', 'Caveats:', 'Query Parameters:'))
    reader = csv.DictReader(io.StringIO(body), delimiter='\t')
    combined = 'drug-and-alcohol' in source.name
    fields = MONTH_FIELDS + (GROUP_FIELDS if combined else []) + MONTH_MEASURES
    assert reader.fieldnames == fields
    records = list(reader)
    months = {f'{year}/{month:02}' for month in range(int(first), int(last) + 1)}
    keys = set()
    codes = set()
    death_flags = []
    for record in records:
        assert None not in record and None not in record.values()
        code = record[COUNTY]
        month = record['Month Code']
        assert COUNTY_PATTERN.fullmatch(code) and not code.startswith('72') and month in months
        if combined:
            assert record[GROUP] in ('A', 'D')
        keys.add((code, month, record.get(GROUP)))
        codes.add(code)
        deaths = record['Deaths']
        assert deaths == 'Suppressed' or deaths == '0' or (deaths.isdecimal() and int(deaths) >= 10)
        death_flags.append(flag(deaths, status))
        assert all(record[field] == 'Not Applicable' for field in MONTH_MEASURES[1:])
    assert len(codes) == 3142
    assert len(keys) == len(records) == 3142 * len(months) * (2 if combined else 1)
    table = arrow.Table.from_pylist(records).append_column('Deaths flag', arrow.array(death_flags))
    table = table.replace_schema_metadata({'original': source.name, 'sha256': digest,
                                           'status_in_source': status, 'source_release': sidecar['release']})
    target = destination / (source.stem + '.parquet')
    parquet.write_table(table, target, compression='zstd')
    rebuilt = parquet.read_table(target)
    assert rebuilt.equals(table, check_metadata=True) and rebuilt.select(fields).to_pylist() == records
    counts = Counter(death_flags)
    assert counts['suppressed_by_source'] == sum(record['Deaths'] == 'Suppressed' for record in records)
    return dict(original=source.name, sha256=digest, table_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                months=sorted(months), records=len(records), death_flags=counts,
                zero_deaths=sum(record['Deaths'] == '0' for record in records),
                codes_outside_observation_year_census_list=sorted(codes - reference))


def build(label, year, output):
    """Build a private year batch using the available snapshot inputs only."""
    root = SNAPSHOTS / label
    row = root / ROW
    output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((row / MANIFEST).read_text())['files']
    census = root / 'row_01' / f'annual-geographies-{year}.csv.gz'
    with gzip.open(census, 'rt', newline='') as stream:
        reference = {record['geo_code'] for record in csv.DictReader(stream) if record['geo_type'] == 'county'}
    assert len(reference) >= 3100
    names = sorted(row.glob(f'D176-{year}-*-monthly-*.tsv'))
    assert names
    for source in names:
        receipt = output / (source.stem + '.json')
        if receipt.exists():
            saved = json.loads(receipt.read_text())
            assert manifest[source.name] == saved['sha256'] and saved['original'] == source.name
            assert hashlib.sha256(receipt.with_suffix('.parquet').read_bytes()).hexdigest() == saved['table_sha256']
            continue
        save(receipt, derive(source, output, manifest, reference))
    print(f'{year}: {len(names)} registered input files checked', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('output', type=Path)
    parser.add_argument('years', type=int, nargs='+')
    arguments = parser.parse_args()
    for requested_year in arguments.years:
        build(arguments.snapshot, requested_year, arguments.output)
