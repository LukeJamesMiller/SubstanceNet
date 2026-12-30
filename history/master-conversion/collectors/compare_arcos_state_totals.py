"""Compare overlapping ARCOS 2015 state quantities without selecting between reports."""
import argparse
import csv
import gzip
import json
from decimal import Decimal

from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_arcos_state_quarters import ROW

TABLES = ('2015_rpt1.long.csv.gz', '2015_rpt2.long.csv')
REPORT = '2015-state-quantity-comparison.json'
EXPECTED = (7485, 7720)


def compare(label):
    """Match native state labels, drug codes and printed time columns across reports."""
    directory = SNAPSHOTS / label / ROW
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    quantities = []
    hashes = {}
    for index, filename in enumerate(TABLES):
        path = directory / filename
        hashes[filename] = digest(path.read_bytes())
        assert hashes[filename] == manifest['files'][filename]
        opener = gzip.open if index == 0 else open
        subtotal = {}
        with opener(path, 'rt', encoding='utf-8', newline='') as stream:
            for row in csv.DictReader(stream):
                if row['geo_type'] not in ('state', 'territory'):
                    continue
                key = (row['drug_code'], row['geo_code'], row['source_column'])
                assert key not in subtotal
                subtotal[key] = Decimal(row['value'])
        assert len(subtotal) == EXPECTED[index]
        quantities.append(subtotal)
    prefix_report, state_report = quantities
    common = prefix_report.keys() & state_report.keys()
    different = sum(prefix_report[key] != state_report[key] for key in common)
    result = dict(source_tables=hashes, shared_keys=len(common), different_numeric_quantities=different,
                  only_zip_report=len(prefix_report.keys()-common), only_state_report=len(state_report.keys()-common),
                  note='Comparison of printed state and territory quantities in grams. National totals are not compared. Neither report replaces the other.')
    output = directory / REPORT
    save_json(output, result)
    manifest['files'][REPORT] = digest(output.read_bytes())
    save_json(manifest_path, manifest)
    print(result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    compare(parser.parse_args().snapshot)
