"""Build native HRSA address tables and verify every field against the saved originals."""
import argparse
import csv
import gzip
import hashlib
import io
from itertools import zip_longest
import json
from pathlib import Path

from validate_hrsa_original import csv_rows, xml_rows, require

EVIDENCE = Path(__file__).resolve().parents[1] / 'collection_records/hrsa-sites/archive-recovery'
EDITIONS = (('wayback-xlsx-20210318-original', '2021-03-17', 15022, 66),
           ('wayback-csv-20251117-original', '2025-11-16', 18640, 55))
DICTIONARY = ('dictionary', 67, 2)


def write_checked_table(destination, records, row_count, width, header_trailing_delimiter):
    """Store all parsed strings and compare the round-trip sequence, header and shapes."""
    with destination.open('xb') as output:
        with gzip.GzipFile(filename='', mode='wb', fileobj=output, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
                writer = csv.writer(stream)
                for position, record in enumerate(records):
                    expected = width + int(position == 0 and header_trailing_delimiter)
                    require(len(record) == expected, f'Unexpected row width at {position}')
                    writer.writerow(record)
    require(len(records) == row_count + 1, 'Unexpected source record count')
    with gzip.open(destination, 'rt', encoding='utf-8', newline='') as stream:
        for position, (original, recovered) in enumerate(zip_longest(records, csv.reader(stream, strict=True))):
            require(original == recovered, f'Native field mismatch in record {position}')
    return dict(file=destination.name, sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                rows=row_count, fields=width, header_cells=len(records[0]), bytes=destination.stat().st_size)


def build(source_root, destination):
    """Keep both as-of files separate. Native postal codes and workbook numeric strings stay text."""
    destination.mkdir(parents=True, exist_ok=False)
    results = []
    for receipt, as_of, rows, width in EDITIONS:
        profile = json.loads((EVIDENCE / (receipt + '-profile.json')).read_text())
        path = source_root / as_of / profile['file']
        body = path.read_bytes()
        require(hashlib.sha256(body).hexdigest() == profile['sha256'], 'Wrong processing copy')
        if path.suffix == '.csv':
            tables = [('sites', rows, width, list(csv_rows(body)), True)]
        else:
            tables = [('sites', rows, width, list(xml_rows(body, 1, False)), False),
                      (*DICTIONARY, list(xml_rows(body, 2, False)), False)]
        for name, row_count, fields, records, trailing in tables:
            target = destination / f'{as_of}-{name}.csv.gz'
            check = write_checked_table(target, records, row_count, fields, trailing)
            results.append(dict(**check, source_sha256=profile['sha256'], refresh_date=as_of))
    (destination / 'verification.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_root', type=Path)
    parser.add_argument('destination', type=Path)
    arguments = parser.parse_args()
    build(arguments.source_root, arguments.destination)
