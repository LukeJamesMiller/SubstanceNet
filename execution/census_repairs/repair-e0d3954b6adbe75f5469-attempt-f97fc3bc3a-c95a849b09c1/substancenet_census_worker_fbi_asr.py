"""Native ASR layouts from retained asr-help.zip and FBI collector layouts."""
import io
import re
from pathlib import PurePosixPath

from substancenet_census_readers import CountingReader, ReaderUnavailable, _samples, check

PRODUCTS = {
    'monthly': 'ASR MONTHLY 1980 to Current.pdf',
    '1': 'Record Description.pdf',
    '6': 'ASR 6+months Summarized.doc',
    '12': 'ASR 12 month Record Description.doc',
}


def product(archive, name):
    match = re.fullmatch(r'asr-(201[7-9]|202[0-5])\.zip', PurePosixPath(archive).name)
    if not match:
        return None
    year = match[1]
    if int(year) <= 2020:
        prefix = f'asr-{year}/' if int(year) >= 2019 else ''
        return next((kind for kind, token in (('1', '1MON'), ('6', '6MON'),
                    ('12', '12MON'), ('monthly', 'MONTHLY'))
                     if name == f'{prefix}{year}_ASR{token}_NATIONAL_MASTER_FILE.txt'), None)
    return {f'asr-{year}.txt': '1', f'asr-m6-{year}.txt': '6',
            f'asr-m12-{year}.txt': '12', f'asr_monthly-{year}.txt': 'monthly'}.get(name)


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
    return span_fields(spans, 564, evidence)


def span_fields(spans, width, evidence):
    result = []
    def append(name, start, end, definition, unit):
        result.append(dict(name=name, position=len(result), byte_start=start, byte_end=end,
                           definition=definition, unit=unit, native_type='fixed-width text', evidence=evidence))
    cursor = 1
    for name, start, end, definition, *units in (*spans, ('', width + 1, width + 1, '')):
        if cursor < start:
            append(f'unused_bytes_{cursor}_{start-1}', cursor, start-1, 'Publisher-reserved bytes', 'bytes')
        if name:
            append(name, start, end, definition, units[0] if units else 'text')
        cursor = end + 1
    return result


def monthly_layouts(year, evidence):
    common = COMMON[:5] + (
        ('report_month_code', 14, 15, '00 agency header; 01–12 reporting month'),
        ('report_year_code', 16, 17, 'Last two digits of reporting year'),
    )
    offense = ('offense_code', 18, 20, 'Raw offense code; 000 identifies a monthly header')
    spans = {
        'agency_header': common + (
            ('msa_code', 18, 20, 'Metropolitan Statistical Area number, if any'),
            ('native_county_code', 21, 23, 'Native county code of agency location'),
            ('sequence_number', 24, 28, 'Alphabetic ordering of cities regardless of state'),
            ('suburban', 29, 29, '0 non-suburban; 1 suburban'),
            ('core_city', 30, 30, 'Y core city of an MSA; N not core city'),
            ('covered_by', 31, 31, '0 not covered; 1 covered by another agency'),
            ('agency_population', 32, 40, 'Population of agency for reporting year', 'persons'),
            ('agency_name', 41, 64, 'Agency name'), ('state_name', 65, 70, 'State name'),
        ),
        'monthly_header': common + (offense,
            ('breakdown_indicator', 21, 21, 'Totals/breakdowns for offenses 18 and 19; blank is a defined code'),
            ('monthly_demographic_indicator', 22, 22, 'Blank age, race and ethnic origin; 2 no race; 3 no ethnic origin; 4 neither race nor ethnic origin'),
            ('zero_data_indicator', 24, 24, '0 not used; 1 reported no data'),
            ('date_last_update', 25, 31, 'Last update, 0MMDDYY; preserve raw zeros'),
            ('date_previous_update_1', 32, 38, 'First previous update, 0MMDDYY'),
            ('date_previous_update_2', 39, 45, 'Second previous update, 0MMDDYY'),
            ('juvenile_disposition_indicator', 46, 46, 'Blank update; 1 no data; 2 delete; 3 adjust'),
        ) + tuple((f'juvenile_disposition_{name}', 47 + 5*i, 51 + 5*i, definition, 'dispositions')
                  for i, (name, definition) in enumerate((('released', 'Handled within department and released'),
                      ('juvenile_court', 'Referred to juvenile court'), ('welfare', 'Referred to welfare agency'),
                      ('police', 'Referred to other police agency'), ('adult_court', 'Referred to criminal or adult court')))),
        'offense_detail': common + (offense,
            ('occurrences', 21, 23, 'Declared nonzero arrest/counter groups; not a physical slot bound', 'groups'),
            ('arrest_slot_payload', 24, 471, 'Raw payload: nominally 56 eight-byte groups, three-byte arrest code and five-byte counter (arrests). Inactive 00000000 groups are not observations; nonstandard payloads are not interpreted.', 'bytes'),
        ),
    }
    result = {kind: span_fields(layout, 471, evidence) for kind, layout in spans.items()}
    if year <= 2020:
        for kind in ('monthly_header', 'offense_detail'):
            layout = tuple(
                ('extended_monthly_geography_bytes', 13, 14, 'Unresolved native two-byte span') if start == 13
                else (name, start + 1, end + 1, *rest) if start >= 14 else (name, start, end, *rest)
                for name, start, end, *rest in spans[kind])
            result[kind + '_extended'] = span_fields(layout, 472, evidence + [
                'collectors/fbi_arrest_2017_layout.py' if year == 2017 else 'collectors/fbi_arrest_legacy_layout.py'])
    return result


def profiles(stream, asset, name, variant, options, budget, cancelled):
    label = asset['path'] + '#' + name
    doc = str(PurePosixPath(asset['path']).with_name('asr-help.zip')) + '#help/' + PRODUCTS[variant]
    year = int(PurePosixPath(asset['path']).stem.rsplit('-', 1)[1])
    year_code = str(year)[-2:].encode('ascii')
    monthly = variant == 'monthly'
    width = 472 if monthly else 565  # Including LF; historical monthly may add one byte.
    layouts = monthly_layouts(year, [label, doc]) if monthly else {
        kind: fields(kind, [label, doc]) for kind in ('agency_header', 'offense_detail')}
    rows = {kind: [] for kind in layouts}
    limit = max(1, int(options.get('sample_rows', 1000)))
    target = max(width, int(options.get('sample_bytes', 2 * 1024**2)))
    counter = CountingReader(stream, budget, cancelled, options.get('emit'), label)
    consumed = 0
    complete = False
    with io.BufferedReader(counter) as reader:
        for i in range(limit):
            check(cancelled)
            line = reader.readline(width + 2)
            if not line:
                complete = True
                break
            extended = monthly and year <= 2020 and len(line) == width + 1 and line[12:14] == b'99'
            shift = int(extended)
            offset = 15 + shift if monthly else 13
            if (len(line) != width + shift or not line.endswith(b'\n')
                    or line[:1] != b'3' or line[offset:offset+2] != year_code):
                raise ReaderUnavailable(f'{label}: unexpected ASR framing or identifier at record {i+1}')
            if monthly:
                month = line[13+shift:15+shift]
                if not month.isdigit() or int(month) > 12 or (extended and month == b'00'):
                    raise ReaderUnavailable(f'{label}: invalid ASR month at record {i+1}')
                kind = ('agency_header' if month == b'00' else
                        'monthly_header' if line[17+shift:20+shift] == b'000' else 'offense_detail')
                if extended:
                    kind += '_extended'
            else:
                kind = 'agency_header' if line[22:25] == b'000' else 'offense_detail'
            if i == 0 and kind != 'agency_header':
                raise ReaderUnavailable(f'{label}: expected initial agency header')
            rows[kind].append([line[f['byte_start']-1:f['byte_end']].decode('latin-1') for f in layouts[kind]])
            consumed += len(line)
            if consumed >= target:
                break
    if not consumed:
        raise ReaderUnavailable(f'{label}: no ASR records')
    return [dict(label=kind, fields=schema, schema_complete=True,
                 schema_completion_method='retained ASR layout; sampled native record framing',
                 evidence_class='Measured', evidence=[label, doc],
                 row_count=len(rows[kind]) if complete else None,
                 sampling=dict(rows=len(rows[kind]), scope='entire member' if complete else 'member prefix statistics',
                               complete_object=complete, complete_record_count=complete,
                               complete_field_statistics=complete, decoded_bytes_read=counter.bytes_read,
                               sample_row_limit=limit, sample_byte_target=target,
                               encoding='latin-1 (byte-preserving; publisher encoding not inferred)',
                               fields=_samples(schema, rows[kind])))
            for kind, schema in layouts.items()], counter.bytes_read
