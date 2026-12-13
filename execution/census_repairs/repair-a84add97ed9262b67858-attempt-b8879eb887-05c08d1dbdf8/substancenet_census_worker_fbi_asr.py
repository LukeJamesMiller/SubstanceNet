"""Native 2017 ASR summary layouts, transcribed from retained asr-help.zip
and collectors/fbi_arrest_layout.py. Monthly is a separate layout.
"""
import io
import re
from pathlib import PurePosixPath

from substancenet_census_readers import CountingReader, ReaderUnavailable, _samples, check

PRODUCTS = {
    '1': 'Record Description.pdf',
    '6': 'ASR 6+months Summarized.doc',
    '12': 'ASR 12 month Record Description.doc',
}


def product(archive, name):
    if PurePosixPath(archive).name == 'asr-2017.zip':
        match = re.fullmatch(r'2017_ASR(1|6|12)MON_NATIONAL_MASTER_FILE\.txt', name)
        if match:
            return match[1]
    return None


COMMON = (
    ('file_identifier', 1, 1, '3 identifies the ASR Master File'),
    ('ucr_state_code', 2, 3, 'UCR numeric state code, not FIPS'),
    ('ori', 4, 10, 'Originating Agency Identifier'),
    ('population_group', 11, 12, '0 possessions; 1–7 cities; 8–9 counties'),
    ('division', 13, 13, 'Geographic division of the state'),
    ('report_year_code', 14, 15, 'Last two digits of reporting year'),
    ('msa_code', 16, 18, 'Metropolitan Statistical Area number, if any'),
)
ADJUST = ('summary_demographic_adjustment', 22, 22,
          '0 all reported; 1 no age; 2 no race; 3 no ethnic origin; 4 no race or ethnic origin; 5 no age or ethnic origin; 6 no age or race')
AGENCY = (
    ('suburban', 19, 19, '1 suburban; 0 non-suburban'),
    ('report_indication', 21, 21, '0 juvenile and adult; 1 juvenile only; 2 adult only; 3 not reported'),
    ADJUST, ('offense_code', 23, 25, '000 identifies agency header'),
    ('sequence_number', 28, 32, 'Alphabetic ordering of cities regardless of state'),
    ('native_county_code', 33, 35, 'Native county code of agency location'),
    ('core_city', 40, 40, 'Y core city of an MSA; N not core city'),
    ('agency_population', 41, 50, 'Agency population for reporting year', 'persons'),
    ('agency_count_indicator', 110, 110, 'Accumulates agencies used in tabulations'),
    ('agency_name', 111, 135, 'Agency name'), ('state_name', 136, 141, 'State name'),
)
DETAIL = (
    ('card_1_adult_male', 19, 19, '0 adult male not reported; 1 reported'),
    ('card_2_adult_female', 20, 20, '0 adult female not reported; 1 reported'),
    ('card_3_juvenile', 21, 21, '0 juvenile not reported; 1 reported'),
    ADJUST, ('offense_code', 23, 25, 'Published offense code; preserve padding'),
)
AGES = 'under_10 10_12 13_14 15 16 17 18 19 20 21 22 23 24 25_29 30_34 35_39 40_44 45_49 50_54 55_59 60_64 over_64'.split()
CATEGORIES = 'white black indian asian hispanic non_hispanic'.split()
TOTALS = [f'{sex}_age_{age}' for sex in ('male', 'female') for age in AGES]
TOTALS += [f'{group}_{category}' for group in ('juvenile', 'adult') for category in CATEGORIES]


def fields(kind, evidence):
    spans = COMMON + (AGENCY if kind == 'agency_header' else DETAIL + tuple(
        ('arrests_' + name, 41 + 9*i, 49 + 9*i, 'Arrest total: ' + name.replace('_', ' '), 'arrests')
        for i, name in enumerate(TOTALS)))
    result = []
    def append(name, start, end, definition, unit):
        result.append(dict(name=name, position=len(result), byte_start=start, byte_end=end,
                           definition=definition, unit=unit, native_type='fixed-width text', evidence=evidence))
    cursor = 1
    for name, start, end, definition, *units in (*spans, ('', 565, 565, '')):
        if cursor < start:
            append(f'unused_bytes_{cursor}_{start-1}', cursor, start-1, 'Publisher-reserved bytes', 'bytes')
        if name:
            append(name, start, end, definition, units[0] if units else 'text')
        cursor = end + 1
    return result


def profiles(stream, asset, name, variant, options, budget, cancelled):
    label = asset['path'] + '#' + name
    doc = str(PurePosixPath(asset['path']).with_name('asr-help.zip')) + '#help/' + PRODUCTS[variant]
    layouts = {kind: fields(kind, [label, doc]) for kind in ('agency_header', 'offense_detail')}
    rows = {kind: [] for kind in layouts}
    limit = max(1, int(options.get('sample_rows', 1000)))
    target = max(565, int(options.get('sample_bytes', 2 * 1024**2)))
    counter = CountingReader(stream, budget, cancelled, options.get('emit'), label)
    consumed = 0
    complete = False
    with io.BufferedReader(counter) as reader:
        for i in range(limit):
            check(cancelled)
            line = reader.readline(566)
            if not line:
                complete = True
                break
            if len(line) != 565 or not line.endswith(b'\n') or line[:1] != b'3' or line[13:15] != b'17':
                raise ReaderUnavailable(f'{label}: unexpected ASR summary framing or identifier at record {i+1}')
            kind = 'agency_header' if line[22:25] == b'000' else 'offense_detail'
            if i == 0 and kind != 'agency_header':
                raise ReaderUnavailable(f'{label}: expected initial agency header')
            rows[kind].append([line[f['byte_start']-1:f['byte_end']].decode('latin-1') for f in layouts[kind]])
            consumed += len(line)
            if consumed >= target:
                break
    if not consumed:
        raise ReaderUnavailable(f'{label}: no ASR summary records')
    return [dict(label=kind, fields=schema, schema_complete=True,
                 schema_completion_method='retained ASR summary layout; sampled native record framing',
                 evidence_class='Measured', evidence=[label, doc],
                 row_count=len(rows[kind]) if complete else None,
                 sampling=dict(rows=len(rows[kind]), scope='entire member' if complete else 'member prefix statistics',
                               complete_object=complete, complete_record_count=complete,
                               complete_field_statistics=complete, decoded_bytes_read=counter.bytes_read,
                               sample_row_limit=limit, sample_byte_target=target,
                               encoding='latin-1 (byte-preserving; publisher encoding not inferred)',
                               fields=_samples(schema, rows[kind])))
            for kind, schema in layouts.items()], counter.bytes_read
