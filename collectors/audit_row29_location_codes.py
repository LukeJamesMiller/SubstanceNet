"""Identify the native values behind the observed CMS location-code shape exceptions."""
import argparse
from collections import Counter
import csv
import gzip
from pathlib import Path

from parse_row29 import CODE_WIDTHS, FAMILIES, digest, read_json, save_json, screen


def audit_family(directory):
    """Count literal exceptions, distinct affected rows and coverage by published provider type."""
    manifest = read_json(directory / 'manifest.json')
    fields = manifest['fields']
    positions = {field.upper(): ordinal for ordinal, field in enumerate(fields)}
    errors = {field: Counter() for field in CODE_WIDTHS}
    provider_types = Counter()
    geography_patterns = Counter()
    rows = 0
    type_field = 'PRVDR_TYPE_ID' if directory.name == 'iqies' else 'PRVDR_CTGRY_CD'
    for part in manifest['parts']:
        with gzip.open(directory / part['file'], 'rt', encoding='utf-8', newline='') as stream:
            reader = csv.reader(stream, strict=True)
            assert next(reader) == fields
            for row in reader:
                rows += 1
                provider_types[row[positions[type_field]]] += 1
                affected = []
                for field, width in CODE_WIDTHS.items():
                    value = row[positions[field]]
                    if value and not (len(value) == width and value.isascii() and value.isdecimal()):
                        errors[field][value] += 1
                        affected.append(field)
                if affected:
                    geography_patterns[' + '.join(affected)] += 1
    assert rows == manifest['records']
    assert {field: sum(values.values()) for field, values in errors.items()} == (
        manifest['profile']['nonblank_codes_outside_expected_digit_shape'])
    return {'manifest_sha256': digest(directory / 'manifest.json'), 'source_sha256': manifest['source']['sha256'],
            'nondigit_or_wrong_length_native_values': errors, 'affected_rows_by_field_combination': geography_patterns,
            'provider_type_field': fields[positions[type_field]], 'rows_by_provider_type_literal': provider_types}


def main():
    """Apply the targeted audit to private derived tables, not a shared snapshot."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    assert __debug__ and output.is_relative_to(Path.cwd()) and output != Path.cwd()
    results = {family: audit_family(output / family) for family in FAMILIES}
    report = output / 'location_code_audit.json'
    save_json(report, {'reason': 'Distinguish literal unavailability from other observed non-digit or wrong-width location fields.',
                       'program_sha256': digest(Path(__file__)), 'families': results})
    screen(report.read_bytes())
    for family, result in results.items():
        print(f'{family}: location shapes and provider type counts checked; '
              f'{sum(result["affected_rows_by_field_combination"].values())} rows outside nonblank digit shapes')


if __name__ == '__main__':
    main()
