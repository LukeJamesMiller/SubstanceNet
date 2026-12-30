"""Frozen FBI ASR archive selectors and byte-preserving record framing."""
import re

FAMILY = 'row-46-zip-asr'
FORMAT = 'fbi_asr'
SOURCE_PREFIX = 'snapshots/first-2025-12/row_46/'


def member_product(member):
    """Return (archive basename, reporting year, product) for an exact member."""
    m = re.fullmatch(r'(?:(asr-20\d\d)/)?(201[7-9]|2020)_ASR(1MON|6MON|12MON|MONTHLY)_NATIONAL_MASTER_FILE\.txt', member)
    if m:
        folder, year, product = m.groups()
        archive = f'asr-{year}'
        if folder == (archive if int(year) >= 2019 else None):
            return archive + '.zip', int(year), product == 'MONTHLY'
    m = re.fullmatch(r'asr(-m6|-m12|_monthly)?-(202[1-5])\.txt', member)
    if m:
        product, year = m.groups()
        return f'asr-{year}.zip', int(year), product == '_monthly'
    return None


def allowed_kinds(year, monthly):
    return {'agency_header', 'offense_detail'} | ({'monthly_header'} if monthly else set()) | (
        {'monthly_header_extended', 'offense_detail_extended'} if monthly and year <= 2020 else set())


def table_layout(table):
    if table.get('row') != 46 or table.get('format') != 'zip' or table.get('schema_complete') is not True:
        return None
    member = table.get('archive_member')
    product = member_product(member) if isinstance(member, str) else None
    if product:
        archive, year, monthly = product
        name = table.get('name') or ''
        kind = name.removeprefix(member + '#')
        if kind != name and kind in allowed_kinds(year, monthly):
            return archive, year, monthly, kind
    return None


def field_widths(fields, expected):
    """Check that the census field IDs cover every byte exactly once."""
    widths = []
    cursor = 1
    for idx, field in enumerate(fields, 1):
        start, end = field.get('byte_start'), field.get('byte_end')
        if (field.get('native_position') != idx or type(start) is not int or type(end) is not int
                or start != cursor or end < start):
            raise ValueError('ASR census has a noncontiguous or unordered byte-span mapping')
        widths.append(end - start + 1)
        cursor = end + 1
    if cursor != expected + 1:
        raise ValueError(f'ASR census width does not match the record kind ({expected} bytes)')
    return widths


def payload_width(monthly, kind):
    return 471 + int(kind.endswith('_extended')) if monthly else 564


def records(raw, year, monthly):
    """Validate and classify all member records by physical LF-delimited line."""
    width = 472 if monthly else 565  # including LF
    year_code = str(year)[-2:].encode('ascii')
    ordinal = 0
    while line := raw.readline(width + 2):
        ordinal += 1
        shift = int(monthly and year <= 2020 and len(line) == width + 1 and line[12:14] == b'99')
        offset = 15 + shift if monthly else 13
        if (len(line) != width + shift or not line.endswith(b'\n') or line[:1] != b'3'
                or line[offset:offset + 2] != year_code):
            raise ValueError(f'Unexpected ASR framing or identifier at physical line {ordinal}')
        if monthly:
            month = line[13 + shift:15 + shift]
            if not month.isdigit() or int(month) > 12 or (shift and month == b'00'):
                raise ValueError(f'Invalid ASR month at physical line {ordinal}')
            kind = ('agency_header' if month == b'00' else
                    'monthly_header' if line[17 + shift:20 + shift] == b'000' else 'offense_detail')
            if shift:
                kind += '_extended'
        else:
            kind = 'agency_header' if line[22:25] == b'000' else 'offense_detail'
        if ordinal == 1 and kind != 'agency_header':
            raise ValueError('Expected ASR agency header at physical line 1')
        yield ordinal, kind, line
    if not ordinal:
        raise ValueError('Empty ASR member')
