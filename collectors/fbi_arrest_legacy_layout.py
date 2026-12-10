"""Historical FBI ASR byte-layout adapter for the established wide parser."""
from collections import Counter
from functools import lru_cache
import re

import derive_fbi_arrest_wide as wide

PRODUCT_NAMES = ('ASR1MON', 'ASR6MON', 'ASRMONTHLY', 'ASR12MON')
EXTENDED = 'extended_monthly_geography_bytes'
WIDTH = 471
EXPECTED_LONG = {2018: 407, 2019: 697, 2020: 1065}
NATIVE_NUMERIC = re.compile(r'(?:[0-9]+|[0-9]*[A-R]| [0-9]+)\Z', re.ASCII)
STANDARD_SLOTS = re.compile(rb'(?:(?:00[1-9]|0[1-4][0-9]|05[0-6])[0-9]{5})*')
STANDARD_WIDTH = wide.SLOT_WIDTH
ORIGINAL_LAYOUT = wide.layout
ORIGINAL_CHECKS = wide.RecordChecks


def configure(year):
    """Use exact publisher member paths and bind only this process to the legacy layout."""
    wide.require(year in EXPECTED_LONG, 'Unsupported historical edition')
    documented = wide.original_layout.MEMBERS
    prefix = '' if year == 2018 else f'asr-{year}/'
    members = {}
    for product, spec in zip(PRODUCT_NAMES, documented.values(), strict=True):
        members[f'{prefix}{year}_{product}_NATIONAL_MASTER_FILE.txt'] = spec
    monthly = next(name for name in members if 'ASRMONTHLY' in name)
    for module in (wide.original_layout, wide.original_parser, wide):
        module.MEMBERS = members
        module.MONTHLY = monthly
    for module in (wide.original_parser, wide):
        module.YEAR = year
        module.RELEASE = str(year)
    wide.PERIOD_LABEL = (f'{year}-01-01', f'{year}-12-31', 'publisher_reporting_year_label_only')
    wide.cached_month.cache_clear()
    wide.layout = layout
    wide.RecordChecks = HistoricalChecks
    wide.select_records = select_records
    wide.parse_values = parse_values


@lru_cache(maxsize=None)
def layout(member):
    """Add a separately typed span for widened monthly geography bytes."""
    schema, plans = ORIGINAL_LAYOUT(member)
    if member != wide.MONTHLY:
        return schema, plans
    schema = schema.append(wide.pa.field(EXTENDED, wide.pa.string()))
    plans = dict(plans)
    for kind in ('monthly_header', 'offense_detail'):
        spans = []
        for name, start, end, role in plans[kind]:
            if name == 'division':
                spans.append((EXTENDED, start, end + 1, 'text'))
            elif start >= 13:
                spans.append((name, start + 1, end + 1, role))
            else:
                spans.append((name, start, end, role))
        plans[f'{kind}_extended'] = spans
    return schema, plans


def select_records(archive, member, first, blocks, selection):
    """Stream native records in order, including the extra byte on select monthly rows."""
    wide.require(first == 1 and blocks is None, 'Historical parser expects a complete member')
    headed = 0
    extended = 0
    width = wide.MEMBERS[member][1]
    monthly = member == wide.MONTHLY
    with archive.open(member) as stream:
        for line, binary in enumerate(stream, 1):
            if not binary.endswith(b'\n') or not (len(binary) == width + 1 or monthly and len(binary) == width + 2):
                raise ValueError(f'{member}:{line}: unexpected width or line delimiter')
            record = binary[:-1].decode('ascii')
            if len(record) == width:
                kind = wide.original_parser.identify(record, member)
            else:
                # Published records use a two-byte span at positions 13–14.
                if record[12:14] != '99' or record[13:15] == '00':
                    raise ValueError(f'{member}:{line}: unexpected widened span')
                kind = 'monthly_header_extended' if record[18:21] == '000' else 'offense_detail_extended'
                extended += 1
            if kind == 'agency_header':
                headed += 1
            if headed == 0:
                raise ValueError(f'{member}:{line}: no preceding agency header')
            yield line, binary, record, kind
    wide.require(extended == (EXPECTED_LONG[wide.YEAR] if monthly else 0), f'{member}: widened record count mismatch')
    selection.update(start_line=1, next_start_line=None, block_count=headed, widened_monthly_records=extended)


class HistoricalChecks(ORIGINAL_CHECKS):
    """Check geography, time, reporting qualifiers and native numeric exceptions."""

    def __init__(self, member):
        super().__init__(member)
        self.exceptions = Counter()
        self.counts['monthly_slot_encodings'] = Counter()

    def observe(self, line, record, kind):
        """Join headers by source order without interpreting the widened geography span."""
        shifted = kind.endswith('_extended')
        position = 14 if shifted else 13
        if (not record[0] == '3' or not wide.ORI_PATTERN.fullmatch(record[3:10])
                or not record[1:3].isdigit()):
            raise ValueError(f'Invalid native identifier, line {line}')
        month = record[position:position+2] if self.monthly else ''
        offset = position + 2 if self.monthly else position
        if record[offset:offset+2] != wide.RELEASE[-2:]:
            raise ValueError(f'Unexpected reporting year, line {line}')
        self.state_ori.add((record[1:3], record[3:10]))
        self.counts['record_types'][kind] += 1
        qualified = False
        if kind == 'agency_header':
            self.agency = (record[:13], line)
            self.header = None
            county = record[20:23] if self.monthly else record[32:35]
            if not wide.COUNTY_PATTERN.fullmatch(county):
                raise ValueError(f'Unexpected native county code, line {line}')
        else:
            key_width = 12 if shifted else 13
            if self.agency is None or self.agency[0][:key_width] != record[:key_width]:
                raise ValueError(f'Incorrect native agency context, line {line}')
            if kind.startswith('monthly_header'):
                shift = int(shifted)
                self.header = (month, line, record[21+shift] in '234' or record[23+shift] == '1')
                self.counts['monthly_header_months'][month] += 1
                qualified = record[45+shift] in '123'
            else:
                offense = record[offset+2:offset+5] if self.monthly else record[22:25]
                if not wide.OFFENSE_PATTERN.fullmatch(offense):
                    raise ValueError(f'Unexpected offense code, line {line}')
                self.counts['offense_codes'][offense] += 1
                if self.monthly:
                    if self.header is None or self.header[0] != month:
                        raise ValueError(f'Incorrect native monthly context, line {line}')
                    qualified = self.header[2]
                else:
                    qualified = record[18:22] != '1110'
        if qualified:
            self.counts['qualified_numeric_families'][kind] += 1
        period = wide.cached_month(month) if month and month != '00' else wide.PERIOD_LABEL
        return (line, kind, self.agency[1], self.header[1] if self.header else None, *period, qualified)

    def slots(self, payload, declared, line, offense):
        """Retain every slot byte; profile only well-formed nominal slot arrays."""
        if not declared.isdigit() or len(payload) != wide.PAYLOAD_WIDTH:
            raise ValueError(f'Unexpected slot width or Occurrences field, line {line}')
        active = (len(payload.rstrip(b'0')) + STANDARD_WIDTH - 1) // STANDARD_WIDTH
        prefix = payload[:active * STANDARD_WIDTH]
        if STANDARD_SLOTS.fullmatch(prefix):
            codes = set()
            for offset in range(0, len(prefix), STANDARD_WIDTH):
                code = prefix[offset:offset+3]
                if code in codes or prefix[offset+3:offset+STANDARD_WIDTH] == wide.ZERO_COUNT:
                    break
                codes.add(code)
            else:
                self.counts['monthly_slot_encodings']['nominal_3_plus_5'] += 1
                self.counts['declared_minus_populated'][str(int(declared) - active)] += 1
                return
        # Unresolved payloads are bytes, not corrected, aligned, or projected as counts.
        self.counts['monthly_slot_encodings'][f'nonstandard_payload_offense:{offense}'] += 1
        if not payload.isdigit():
            self.exceptions['nondecimal_slot_payloads'] += 1

    def summary(self):
        """Record exceptions without classifying undocumented text as suppression."""
        return dict(super().summary(), native_numeric_encoding_exceptions=self.exceptions)


def parse_values(spans, record, binary, tracker, line):
    """Keep all field text, recording observed non-decimal native count encodings."""
    values = {}
    for name, start, end, role in spans:
        if role == 'slot_payload':
            value = binary[start:end]
            tracker.slots(value, values['occurrences'], line, values['offense_code'])
        else:
            value = record[start:end]
            if role == 'numeric' and not value.isdigit():
                if not NATIVE_NUMERIC.fullmatch(value):
                    raise ValueError(f'Unexpected count encoding at line {line}, {name}: {value!r}')
                encoding = 'leading_space' if value.startswith(' ') else f'trailing_{value[-1]}'
                tracker.exceptions[f'{name}:{encoding}'] += 1
        values[name] = value
    return values
