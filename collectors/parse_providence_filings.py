"""Reconstruct Providence Eviction Tracking System monthly records at their native geography."""
import argparse
from calendar import monthrange
from collections import Counter
import csv
from datetime import datetime
import gzip
import io
import json
import re

from census_gazetteer import SNAPSHOTS, digest, save_json
from eviction_lab import STANDARD
from index_changed_source import index

ROW = 'row_45'
ORIGINAL = 'providence_monthly_2020_2021.csv'
TABLE = 'providence-filings.csv.gz'
ISSUES = 'providence-issues.json'
DICTIONARY = 'providence-variables.json'
MEASURES = ['filings_2020', 'filings_avg', 'filings_avg_prepandemic_baseline']
CONTEXT = ['type', 'GEOID', 'racial_majority', 'month', 'last_updated']
COLUMNS = CONTEXT[:4] + MEASURES + CONTEXT[-1:]
SUFFIX = ['source_record'] + CONTEXT
EXPLANATIONS = ['Current eviction filings for the printed month, not completed evictions.',
                'Published baseline average; not a current filing count.',
                'Published pre-pandemic baseline average; retain a blank when not supplied.']
NUMBER = re.compile(r'[0-9]+(?:\.[0-9]+)?')
TRACT = re.compile(r'[0-9]{11}')


def derive(label):
    """Write the three measures with original context; check every cell against its input."""
    directory = SNAPSHOTS / label / ROW
    original = directory / ORIGINAL
    sidecar = json.loads((directory / (ORIGINAL + '.sidecar.json')).read_text())
    checksum = digest(original.read_bytes())
    assert checksum == sidecar['sha256']
    flags = Counter()
    sealed = 0
    months = Counter()
    keys = set()
    with original.open(newline='') as source, (directory / TABLE).open('wb') as binary:
        reader = csv.DictReader(source)
        assert reader.fieldnames == COLUMNS
        with gzip.GzipFile(filename='', fileobj=binary, mode='wb', mtime=0) as compressed, io.TextIOWrapper(compressed, newline='') as text:
            writer = csv.writer(text)
            writer.writerow(STANDARD + SUFFIX)
            for position, record in enumerate(reader, 1):
                start = datetime.strptime(record['month'], '%m/%Y').date()
                end = start.replace(day=monthrange(start.year, start.month)[1])
                code = record['GEOID']
                assert record['type'] == 'Census Tract'
                assert code == 'sealed' or TRACT.fullmatch(code)
                assert (start, code) not in keys
                keys.add((start, code))
                months[str(start)] += 1
                sealed += code == 'sealed'
                for measure in MEASURES:
                    raw = record[measure]
                    assert not raw or NUMBER.fullmatch(raw)
                    flag = 'observed' if raw else 'missing_in_source'
                    flags[flag] += 1
                    geography = 'undisclosed location' if code == 'sealed' else 'census tract'
                    writer.writerow([geography, code, 'not stated', start, end, measure, raw, raw, flag, sidecar['release'], position] + [record[name] for name in CONTEXT])
    # Rebuild the original CSV in source order from the written cells alone.
    rebuilt = io.StringIO(newline='')
    writer = csv.DictWriter(rebuilt, fieldnames=COLUMNS, lineterminator='\n')
    writer.writeheader()
    with gzip.open(directory / TABLE, 'rt', newline='') as text:
        cells = csv.DictReader(text)
        for position in range(1, len(keys) + 1):
            record = {}
            for measure in MEASURES:
                cell = next(cells)
                assert cell['source_record'] == str(position) and cell['variable'] == measure
                assert cell['value'] == cell['value_as_published'] and cell['geo_code'] == cell['GEOID']
                for field in CONTEXT:
                    assert record.setdefault(field, cell[field]) == cell[field]
                record[measure] = cell['value_as_published']
            writer.writerow(record)
        assert next(cells, None) is None
    assert digest(rebuilt.getvalue().encode('ascii')) == checksum
    assert len(keys) == 11972 and len(months) == sealed == 82 and set(months.values()) == {146}
    save_json(directory / DICTIONARY, {name: dict(source_name=name, unit='filings', notes=note, definition='Exact dictionary wording unavailable; the publisher dictionary was not retrieved.') for name, note in zip(MEASURES, EXPLANATIONS, strict=True)})
    save_json(directory / ISSUES, dict(input_sha256=checksum, source_records=len(keys), cells=sum(flags.values()), flags=flags, sealed_location_records=sealed, suppressed_numeric_cells=0, months=months, citation=sidecar['notes'], note='Sealed is a location label. No county assignment, baseline substitution or suppression reconstruction. Geography vintage not specified per record.'))
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    for name in [TABLE, ISSUES, DICTIONARY]:
        manifest['files'][name] = digest((directory / name).read_bytes())
    save_json(manifest_path, manifest)
    index(label, ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
