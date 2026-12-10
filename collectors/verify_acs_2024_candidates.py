"""Verify private ACS candidate partitions for coordinator registration without accessing the network."""
import argparse
from collections import Counter
import os
from pathlib import Path
import re

import pyarrow.parquet as parquet

from parse_acs_2024_counties import (COUNTY_ID, RECEIPT, checked_receipt, digest_rows, hash_file, identity,
                                    load, marker_token, require, row_bytes, save)

DESTINATION = Path('snapshots/first-2025-12/row_47/2020-2024')
MAPBOX = re.compile(rb'(?<![0-9A-Za-z])sk\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}')
CREDENTIAL_SUFFIXES = ('_TOKEN', '_API_KEY', '_PASSWORD')


def screen(payload, credentials, label):
    """Reject credential indicators without including matched bytes in diagnostics."""
    require(not MAPBOX.search(payload), f'Credential pattern detected: {label}')
    require(all(value not in payload for value in credentials), f'Environment credential detected: {label}')


def parquet_rows(path, shape, credentials):
    """Check native text types and screen logical contents, not just compressed bytes."""
    table = parquet.read_table(path, use_threads=False)
    require(table.num_rows == shape['rows'] and table.num_columns == shape['columns'], f'Wrong shape: {path}')
    require(all(str(field.type) == 'string' for field in table.schema), f'Non-text type: {path}')
    rows = list(zip(*(column.to_pylist() for column in table.columns), strict=True))
    require(digest_rows(table.column_names, rows) == shape['canonical_fields_sha256'], f'Field digest: {path}')
    screen(row_bytes(table.column_names), credentials, path.name)
    for row in rows:
        screen(row_bytes(row), credentials, path.name)
    return table.column_names, rows


def plan(batch, parser):
    """Build an exact path/size/hash list after checking identifiers, labels and marker counts."""
    provenance = load(batch / 'shared' / RECEIPT)['provenance']
    require(hash_file(parser) == provenance['parser_sha256'], 'Candidate parser identity differs')
    shared_dir = batch / 'shared'
    shared = checked_receipt(shared_dir, provenance)
    credentials = tuple(value.encode() for name, value in os.environ.items()
                        if (name.endswith(CREDENTIAL_SUFFIXES) or name in ('GH_TOKEN', 'GITHUB_TOKEN')) and len(value) >= 8)
    for path in (parser, Path(__file__)):
        screen(path.read_bytes(), credentials, path.name)
    geo_name = 'county-geography.parquet'
    shell_name = 'table-shells.parquet'
    fields, county_rows = parquet_rows(shared_dir / geo_name, shared['outputs'][geo_name], credentials)
    county_col = fields.index('GEO_ID')
    level_col = fields.index('SUMLEVEL')
    component_col = fields.index('COMPONENT')
    require(all(row[level_col] == '050' and row[component_col] == '00' and COUNTY_ID.fullmatch(row[county_col])
                for row in county_rows), 'Noncounty identifier in geography output')
    roster = {row[county_col] for row in county_rows}
    require(len(roster) == len(county_rows) == 3222, 'County geography duplicates or changed coverage')
    shell_fields, shell_rows = parquet_rows(shared_dir / shell_name, shared['outputs'][shell_name], credentials)
    shell_id_col = shell_fields.index('Unique ID')
    shell_table_col = shell_fields.index('Table ID')
    shell_label_col = shell_fields.index('Label')
    catalog = load(shared_dir / 'table-catalog.json')
    plan_files = {}
    totals = Counter()
    marker_counts = {'estimate': Counter(), 'margin_of_error': Counter()}
    completed = []
    for directory in sorted(batch.iterdir()):
        if not directory.is_dir() or directory.name.startswith('.'):
            continue
        table_id = directory.name
        receipt = shared
        if table_id != 'shared':
            entry = catalog[table_id]
            receipt = checked_receipt(directory, provenance, table_id)
            require(receipt['member'] == entry['member'] and receipt['member_zip_crc32'] == entry['member_zip_crc32'],
                    f'Archive member identity changed: {table_id}')
            name = 'county.parquet'
            field_names, rows = parquet_rows(directory / name, receipt['outputs'][name], credentials)
            require(field_names == entry['fields_in_source_order'] and len(rows) == receipt['county_rows'], table_id)
            observed = {row[0] for row in rows}
            require(observed <= roster and len(observed) == len(rows), f'Unexpected county coverage: {table_id}')
            require(sorted(roster - observed) == receipt['roster_counties_without_published_rows'],
                    f'Changed absent county list: {table_id}')
            markers = {'estimate': Counter(), 'margin_of_error': Counter()}
            for index, field in enumerate(field_names[1:], 1):
                descriptor = entry['field_map'][field]
                shell = shell_rows[descriptor['shell_row_1_based'] - 1]
                require(shell[shell_id_col] == descriptor['shell_id'] and shell[shell_table_col] == table_id
                        and shell[shell_label_col], f'Source label link changed: {field}')
                measure = descriptor['measure']
                for row in rows:
                    token = marker_token(row[index])
                    if token is not None:
                        markers[measure][token] += 1
            for measure, counts in markers.items():
                require(dict(counts) == receipt['marker_spellings'][measure], f'Marker count mismatch: {table_id}')
                marker_counts[measure].update(counts)
            require(receipt['estimate_cells'] == len(rows) * entry['estimates'] and
                    receipt['moe_cells'] == len(rows) * entry['margins_of_error'], f'Measure counts: {table_id}')
            for key in ('county_rows', 'estimate_cells', 'moe_cells', 'noncounty_rows_retained_only_in_original'):
                totals[key] += receipt[key]
            completed.append(table_id)
        for path in sorted(directory.iterdir()):
            screen(path.read_bytes(), credentials, path.name)
            key = directory.name + '/' + path.name
            plan_files[str(DESTINATION / key)] = dict(identity(path), relative_to_batch=key)
    return {'provenance': provenance, 'candidate_files': plan_files, 'completed_table_ids': completed,
            'remaining_table_ids': sorted(catalog.keys() - set(completed)), 'totals': totals,
            'marker_spellings': marker_counts, 'archive_estimate_fields': shared['archive_estimate_fields'],
            'archive_moe_fields': shared['archive_moe_fields'], 'credentials_check': 'No matches in candidates or code.'}


def main():
    """Write the registration preflight plan only within the private workspace."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--batch', required=True, type=Path)
    cli.add_argument('--parser', required=True, type=Path)
    cli.add_argument('--plan', required=True, type=Path)
    args = cli.parse_args()
    target = args.plan.resolve()
    require(target.is_relative_to(Path.cwd()) and not target.exists(), 'Require a new private plan path')
    result = plan(args.batch.resolve(strict=True), args.parser.resolve(strict=True))
    save(target, result)
    print(f"Checked {len(result['completed_table_ids'])} table partitions, {len(result['candidate_files'])} files, "
          f"{len(result['remaining_table_ids'])} tables remaining")


if __name__ == '__main__':
    main()
