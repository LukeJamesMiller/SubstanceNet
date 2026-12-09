#!/usr/bin/env python3
"""Parse and independently reconstruct the first 100 logical CMS CSV records."""

import csv
import hashlib
import io
import itertools
import os
import json
import re
from collections import Counter
from pathlib import Path

WORKSPACE = Path(os.environ['SUBSTANCENET_JOB_DIR'])
REPOSITORY = Path(__file__).resolve().parents[1]
EXPECTED_HEAD = '03d51968c05df2851056a03ab290b6665648af7a'
ORIGINAL_NAME = 'mup_dpr_ry21_p04_v20_dy17_npi.csv'
SOURCE = (Path.home() / 'substancenet-release-staging/first-2025-12/part-d-prescribers') / ORIGINAL_NAME
PUBLISHED_DIRECTORY = REPOSITORY / 'snapshots/first-2025-12/row_18'
MANIFEST = PUBLISHED_DIRECTORY / 'manifest.json'
SIDECAR = PUBLISHED_DIRECTORY / (ORIGINAL_NAME + '.sidecar.json')
OUTPUT = WORKSPACE / 'row18_2017_first100.jsonl'
RECEIPT = WORKSPACE / 'row18_2017_first100.receipt.json'
PARTITION_SIZE = 100
EXPECTED_WIDTH = 84
FLAG_FIELDS = {
    'GE65_Sprsn_Flag': ('GE65_Tot_Clms', 'GE65_Tot_30day_Fills', 'GE65_Tot_Drug_Cst', 'GE65_Tot_Day_Suply'),
    'GE65_Bene_Sprsn_Flag': ('GE65_Tot_Benes',),
    'Brnd_Sprsn_Flag': ('Brnd_Tot_Clms', 'Brnd_Tot_Drug_Cst'),
    'Gnrc_Sprsn_Flag': ('Gnrc_Tot_Clms', 'Gnrc_Tot_Drug_Cst'),
    'Othr_Sprsn_Flag': ('Othr_Tot_Clms', 'Othr_Tot_Drug_Cst'),
    'MAPD_Sprsn_Flag': ('MAPD_Tot_Clms', 'MAPD_Tot_Drug_Cst'),
    'PDP_Sprsn_Flag': ('PDP_Tot_Clms', 'PDP_Tot_Drug_Cst'),
    'LIS_Sprsn_Flag': ('LIS_Tot_Clms', 'LIS_Drug_Cst'),
    'NonLIS_Sprsn_Flag': ('NonLIS_Tot_Clms', 'NonLIS_Drug_Cst'),
    'Antpsyct_GE65_Sprsn_Flag': ('Antpsyct_GE65_Tot_Clms', 'Antpsyct_GE65_Tot_Drug_Cst'),
    'Antpsyct_GE65_Bene_Suprsn_Flag': ('Antpsyct_GE65_Tot_Benes',),
}
ALLOWED_FLAG_TEXT = {'', '*', '#'}
IDENTIFIER_WIDTHS = {'Prscrbr_NPI': 10, 'Prscrbr_State_FIPS': 2, 'Prscrbr_Zip5': 5}


def require(condition, message):
    """Fail explicitly even when Python optimizations are enabled."""
    if not condition:
        raise ValueError(message)


def source_lines(source_stream, consumed_lines):
    """Supply physical lines and record precisely which bytes the CSV reader consumed."""
    for raw_line in source_stream:
        consumed_lines.append(raw_line)
        yield raw_line.decode('utf-8', errors='strict')


def read_partition():
    """Read one header and 100 logical records, including any quoted multiline fields."""
    consumed_lines = []
    with SOURCE.open('rb') as source_stream:
        reader = csv.reader(source_lines(source_stream, consumed_lines), strict=True)
        columns = next(reader)
        records = list(itertools.islice(reader, PARTITION_SIZE))
    require(len(columns) == len(set(columns)) == EXPECTED_WIDTH, 'Unexpected header width or duplicate columns')
    require(len(records) == PARTITION_SIZE, 'Too few logical records')
    require(all(len(record) == EXPECTED_WIDTH for record in records), 'Unexpected record width')
    return columns, records, b''.join(consumed_lines)


def inspect_fields(columns, records):
    """Report flag/dependent-field patterns and textual identifier shapes without exposing values."""
    column_positions = {column: position for position, column in enumerate(columns)}
    detected_flags = {column for column in columns if column.endswith(('_Sprsn_Flag', '_Suprsn_Flag'))}
    require(detected_flags == set(FLAG_FIELDS), 'Unexpected suppression flag columns')
    flag_report = {}
    for flag, dependents in FLAG_FIELDS.items():
        patterns = Counter()
        for record in records:
            flag_text = record[column_positions[flag]]
            require(flag_text in ALLOWED_FLAG_TEXT, f'Unexpected symbol in {flag}')
            blanks = tuple(dependent for dependent in dependents if record[column_positions[dependent]] == '')
            patterns[(flag_text, blanks)] += 1
        flag_report[flag] = {
            'dependent_fields': dependents,
            'patterns': [
                {'flag_text': flag_text, 'blank_dependent_fields': blanks, 'records': count}
                for (flag_text, blanks), count in sorted(patterns.items())
            ],
        }
    identifier_report = {}
    for column, width in IDENTIFIER_WIDTHS.items():
        values = [record[column_positions[column]] for record in records]
        identifier_report[column] = {
            'blank': sum(value == '' for value in values),
            'expected_ascii_digit_width': width,
            'nonblank_wrong_shape': sum(bool(value) and not re.fullmatch(rf'[0-9]{{{width}}}', value) for value in values),
            'leading_zero': sum(value.startswith('0') for value in values),
            'distinct_nonblank': len(set(values) - {''}),
        }
    npi_report = identifier_report['Prscrbr_NPI']
    require(npi_report['distinct_nonblank'] == PARTITION_SIZE and not npi_report['nonblank_wrong_shape'], 'Unexpected NPI shape or repetition in partition')
    return flag_report, identifier_report


def published_provenance():
    """Match recorded asset provenance and local size without rehashing the full original."""
    manifest = json.loads(MANIFEST.read_bytes())
    sidecar_bytes = SIDECAR.read_bytes()
    require(hashlib.sha256(sidecar_bytes).hexdigest() == manifest['files'][SIDECAR.name], 'Published sidecar hash mismatch')
    sidecar = json.loads(sidecar_bytes)
    asset = manifest['external_originals'][ORIGINAL_NAME]
    for key, value in asset.items():
        require(sidecar[key] == value, f'Sidecar and manifest disagree on {key}')
    require(SOURCE.stat().st_size == asset['file_bytes'], 'Staged original size differs from manifest')
    require(sidecar['coverage_start'] == '2017-01-01' and sidecar['coverage_end'] == '2017-12-31', 'Unexpected observation year')
    return asset, sidecar


def reconstruct_partition(path, columns, records):
    """Read the persisted JSONL and serialize its ordered string arrays as publisher CSV."""
    with path.open(encoding='utf-8') as derived_stream:
        derived_table = [json.loads(line) for line in derived_stream]
    require(all(isinstance(record, list) and all(isinstance(value, str) for value in record)
                for record in derived_table), 'Derived values must be strings')
    require(derived_table == [columns, *records], 'Derived header or field values changed')
    reconstructed_stream = io.StringIO(newline='')
    writer = csv.writer(reconstructed_stream, lineterminator='\n')
    writer.writerows(derived_table)
    return reconstructed_stream.getvalue().encode('utf-8')


def main():
    """Write one checked private partition and its provenance and validation receipt."""
    require(not OUTPUT.exists() and not RECEIPT.exists(), 'Refusing to overwrite existing output')
    asset, sidecar = published_provenance()
    columns, records, source_prefix = read_partition()
    flag_report, identifier_report = inspect_fields(columns, records)
    with OUTPUT.open('x', encoding='utf-8', newline='\n') as output_stream:
        for record in itertools.chain([columns], records):
            output_stream.write(json.dumps(record, ensure_ascii=False) + '\n')
    reconstructed_bytes = reconstruct_partition(OUTPUT, columns, records)
    require(reconstructed_bytes == source_prefix, 'Reconstructed CSV differs from consumed original bytes')
    receipt = {
        'source_row': 18,
        'repository_evidence_head': EXPECTED_HEAD,
        'original_filename': ORIGINAL_NAME,
        'published_asset': asset,
        'publisher_retrieved_utc': sidecar['retrieved_utc'],
        'publisher_request': sidecar['request'],
        'native_geography': sidecar['native_geography'],
        'native_time_step': sidecar['native_time_step'],
        'coverage_start': sidecar['coverage_start'],
        'coverage_end': sidecar['coverage_end'],
        'full_original_check': 'Published sidecar matched manifest and recorded file size matched local copy; full original SHA-256 not recomputed in this partition run.',
        'partition': {'first_data_record': 1, 'last_data_record': PARTITION_SIZE, 'columns': len(columns), 'source_bytes_including_header': len(source_prefix)},
        'output': {'filename': OUTPUT.name, 'sha256': hashlib.sha256(OUTPUT.read_bytes()).hexdigest(), 'format': 'JSON Lines; ordered header array first, then ordered records of string values'},
        'reconstruction': {'field_equality': True, 'byte_equality': True, 'source_prefix_sha256': hashlib.sha256(source_prefix).hexdigest(), 'reconstructed_sha256': hashlib.sha256(reconstructed_bytes).hexdigest()},
        'identifier_shapes': identifier_report,
        'suppression_flag_patterns': flag_report,
        'development_check': 'Initial dry run stopped before output on a misspelled NonLIS dependent column; corrected to the published header NonLIS_Drug_Cst.',
        'unflagged_opioid_claim_blanks': {column: sum(record[columns.index(column)] == '' for record in records) for column in ('Opioid_Tot_Clms', 'Opioid_LA_Tot_Clms')},
    }
    with RECEIPT.open('x', encoding='utf-8') as receipt_stream:
        json.dump(receipt, receipt_stream, indent=2)
        receipt_stream.write('\n')


if __name__ == '__main__':
    main()
