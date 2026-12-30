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


CROSSWALK = 'county-to-climdivs.txt'
CROSSWALK_FIELDS = ('POSTAL_FIPS_ID', 'NCDC_FIPS_ID', 'CLIMDIV_ID')


def handles(label):
    name = PurePosixPath(label).name
    return name == CROSSWALK or bool(NAME.fullmatch(name))


def _crosswalk(path, label, options, budget, cancelled):
    fields = fields_from_names(CROSSWALK_FIELDS, label)
    for field, meaning in zip(fields, ('County postal FIPS identifier',
                                      'NCDC county identifier', 'NOAA climate division identifier')):
        field['description'] = meaning
    limit = max(1, int(options.get('sample_rows', 1000)))
    target = max(8192, int(options.get('sample_bytes', 2097152)))
    rows, preamble = [], []
    complete = False
    with open_binary(path, label) as binary:
        counter = CountingReader(binary, budget, cancelled, options.get('emit'), label)
        with io.BufferedReader(counter) as stream:
            first, second = stream.readline(), stream.readline()
            if not first.startswith(b'This file matches each county to a climate division.') or not second.strip() or stream.readline().strip() or tuple(stream.readline().decode('ascii').split()) != CROSSWALK_FIELDS:
                raise ValueError(f'{label}: expected NOAA crosswalk preamble and three-column header')
            preamble = [line.decode('ascii').strip() for line in (first, second)]
            while True:
                check(cancelled)
                raw = stream.readline()
                if not raw:
                    complete = True
                    break
                if not raw.strip():
                    continue
                values = raw.decode('ascii').split()
                if len(values) != len(fields):
                    raise ValueError(f'{label}: crosswalk record has {len(values)} fields; expected {len(fields)}')
                if rows and (len(rows) >= limit or counter.bytes_read >= target):
                    break
                rows.append(values)
    if not rows:
        raise ValueError(f'{label}: empty county climate crosswalk')
    return {'fields': fields, 'schema_complete': True,
            'schema_completion_method': 'native whitespace-separated header after publisher preamble',
            'row_count': len(rows) if complete else None, 'evidence_class': 'Measured', 'bytes_read': counter.bytes_read,
            'sampling': {'rows': len(rows), 'complete_object': complete, 'complete_record_count': complete,
                         'complete_field_statistics': complete, 'scope': 'entire table' if complete else 'prefix statistics; complete native header',
                         'non_tabular_notes': preamble, 'fields': _samples(fields, rows)}}


def profile(path, asset, options, budget, cancelled):
    label = asset['path']
    if PurePosixPath(label).name == CROSSWALK:
        return _crosswalk(path, label, options, budget, cancelled)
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
