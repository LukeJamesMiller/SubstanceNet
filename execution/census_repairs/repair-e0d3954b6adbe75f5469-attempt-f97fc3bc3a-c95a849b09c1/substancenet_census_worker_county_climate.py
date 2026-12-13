"""Native county nClimDiv layout from retained county-readme.txt."""
import io
import re
from pathlib import PurePosixPath

from substancenet_census_readers import CountingReader, check, fields_from_names, open_binary, _samples

NAME = re.compile(r'climdiv-(pcpncy|tmaxcy|tmincy|tmpccy)-v\d+\.\d+\.\d+-\d{8}')
CODES = {'pcpncy': '01', 'tmaxcy': '27', 'tmincy': '28', 'tmpccy': '02'}
NAMES = ['STATE-CODE', 'DIVISION-NUMBER', 'ELEMENT CODE', 'YEAR'] + [
    month + '-VALUE' for month in 'JAN FEB MAR APR MAY JUNE JULY AUG SEPT OCT NOV DEC'.split()]
BOUNDS = [0, 2, 5, 7, 11] + list(range(18, 96, 7))


def profile(path, asset, options, budget, cancelled):
    label = asset['path']
    variable = NAME.fullmatch(PurePosixPath(label).name)[1]
    precip = variable == 'pcpncy'
    missing = '-9.99' if precip else '-99.99'
    fields = fields_from_names(NAMES, label)
    descriptions = ['NOAA state code (not state FIPS)', 'County FIPS component',
                    'NOAA climate element code', 'Observation year']
    for i, field in enumerate(fields):
        field['evidence'].append(str(PurePosixPath(label).with_name('county-readme.txt')))
        field['native_columns'] = [BOUNDS[i] + 1, BOUNDS[i + 1]]
        if i < 4:
            field['description'] = descriptions[i]
        else:
            field['unit'] = 'inches' if precip else 'degrees Fahrenheit'
            field['special_values'] = {missing: 'Documented missing value'}
    rows = []
    limit = max(1, int(options.get('sample_rows', 1000)))
    target = max(8192, int(options.get('sample_bytes', 2097152)))
    complete = False
    with open_binary(path, label) as binary:
        counter = CountingReader(binary, budget, cancelled, options.get('emit'), label)
        with io.BufferedReader(counter) as stream:
            while True:
                check(cancelled)
                raw = stream.readline()
                if not raw:
                    complete = True
                    break
                record = raw.rstrip(b'\r\n').decode('ascii')
                if len(record) < 95 or record[95:].strip(' ') or not re.fullmatch(r'[0-9]{11}', record[:11]) or record[5:7] != CODES[variable]:
                    raise ValueError(f'{label}: invalid county climate record {len(rows) + 1}')
                values = [record[a:b].strip(' ') for a, b in zip(BOUNDS, BOUNDS[1:])]
                if any(not re.fullmatch(r'-?[0-9]+\.[0-9]{2}', value) for value in values[4:]):
                    raise ValueError(f'{label}: invalid monthly field in record {len(rows) + 1}')
                if rows and (len(rows) >= limit or counter.bytes_read >= target):
                    break
                rows.append(values)
    if not rows:
        raise ValueError(f'{label}: empty county climate table')
    samples = _samples(fields, rows)
    for i, sample in enumerate(samples[4:], 4):
        count = sum(row[i] == missing for row in rows)
        if count:
            sample['observed_special_tokens'][missing] = count
    return {'fields': fields, 'schema_complete': True,
            'schema_completion_method': 'retained NOAA county fixed-width layout, verified against native records',
            'row_count': len(rows) if complete else None, 'evidence_class': 'Measured', 'bytes_read': counter.bytes_read,
            'sampling': {'rows': len(rows), 'complete_object': complete, 'complete_record_count': complete,
                         'complete_field_statistics': complete, 'scope': 'entire table' if complete else 'prefix statistics; documented full native layout',
                         'fields': samples}}
