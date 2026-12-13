"""Fixed-width SAIPE national estimates, positions from retained Census layout."""
import io
import re
from pathlib import PurePosixPath

LAYOUT = 'snapshots/first-2025-12/row_37/2025-estimate-layout.txt'
RECORD = re.compile(r'est(1[5-9]|2[0-5])all\.txt', re.I)
FIELDS = [('state_fips', 1, 2, None), ('county_fips', 4, 6, None)]
for group, base in [('all_ages', 8), ('ages_0_17', 50), ('related_children_ages_5_17_in_families', 92), ('under_age_5', 155)]:
    positions = [(0, 7), (9, 16), (18, 25), (27, 30), (32, 35), (37, 40)]
    if base == 155:
        positions = [(0, 6), (8, 14), (16, 22), (24, 27), (29, 32), (34, 37)]
    for index, (start, end) in enumerate(positions):
        measure = 'count' if index < 3 else 'percent'
        suffix = ('estimate', '90_ci_lower', '90_ci_upper')[index % 3]
        FIELDS.append((f'{group}_poverty_{measure}_{suffix}', base + start, base + end, 'people' if index < 3 else 'percent'))
for name, start in [('estimate', 134), ('90_ci_lower', 141), ('90_ci_upper', 148)]:
    FIELDS.append((f'median_household_income_{name}', start, start + 5, 'USD'))
FIELDS.extend([('area_name', 194, 238, None), ('postal_state', 240, 241, None), ('filename_and_creation_date_tag', 243, 264, None)])
FIELDS.sort(key=lambda field: field[1])
SEPARATORS = [i for i in range(264) if not any(start <= i + 1 <= end for _, start, end, _ in FIELDS)]


def profile(path, label, options, budget, cancelled):
    from substancenet_census_readers import CountingReader, _samples, check, fields_from_names, open_binary

    edition = RECORD.fullmatch(PurePosixPath(label).name).group(1)
    fields = fields_from_names([field[0] for field in FIELDS], label)
    for field, (name, start, end, unit) in zip(fields, FIELDS):
        field.update(unit=unit, description=f'{name.replace("_", " ")}; native columns {start}–{end}', evidence=[label, LAYOUT])
    limit = max(1, int(options.get('sample_rows', 1000)))
    target = max(8192, int(options.get('sample_bytes', 2 * 1024 ** 2)))
    rows = []
    count = 0
    record_bytes = 0
    with open_binary(path, label) as binary:
        counter = CountingReader(binary, budget, cancelled, options.get('emit'), label)
        with io.BufferedReader(counter) as stream:
            for line in iter(lambda: stream.readline(267), b''):
                check(cancelled)
                count += 1
                record = line.rstrip(b'\r\n')
                if (len(record) != 264 or any(record[i] != 32 for i in SEPARATORS)
                        or not record[:2].isdigit() or not record[3:6].strip().isdigit()
                        or not re.fullmatch(rb'est' + edition.encode('ascii') + rb'all\.txt \d{2}[a-z]{3}\d{4}', record[242:], re.I)):
                    raise ValueError(f'SAIPE record {count} does not match retained 264-column native layout')
                record_bytes += len(line)
                if len(rows) < limit and (not rows or record_bytes <= target):
                    rows.append([record[start-1:end].strip(b' ').decode('ascii', errors='surrogateescape')
                                 for _, start, end, _ in FIELDS])
    if not count:
        raise ValueError('SAIPE native text has no records')
    return {'fields': fields, 'schema_complete': True, 'schema_completion_method': 'retained Census layout checked against every native record',
            'row_count': count, 'evidence_class': 'Measured', 'bytes_read': counter.bytes_read,
            'sampling': {'rows': len(rows), 'complete_record_count': True, 'complete_object': True,
                         'complete_field_statistics': len(rows) == count, 'scope': 'prefix field statistics; complete fixed-width record count' if len(rows) < count else 'entire table',
                         'fields': _samples(fields, rows), 'sample_row_limit': limit, 'sample_byte_target': target}}
