"""Count fixed-width structures and anomalies without deriving or aggregating arrests."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import zipfile

from derive_fbi_arrest import approved_inputs, identify, require
from fbi_arrest_layout import ARREST_CODES, DATA_ARCHIVE, EMPTY_SLOT, MEMBERS, MONTHLY, SLOT_WIDTH

ORI_SHAPE = re.compile(r'[A-Z0-9]{7}')


def profile(archive, member):
    """Stream a ZIP member to EOF (ZIP CRC is checked there)."""
    stats = defaultdict(Counter)
    unique_ids = set()
    state_ids = defaultdict(set)
    agency_keys = Counter()
    active_agency = None
    active_month = None
    monthly = member == MONTHLY
    with archive.open(member) as stream:
        for number, binary in enumerate(stream, 1):
            stats['record_width_with_lf'][len(binary)] += 1
            require(binary.endswith(b'\n') and len(binary) == MEMBERS[member][1] + 1,
                    f'{member}:{number}: unexpected width or line ending')
            record = binary[:-1].decode('ascii')
            kind = identify(record, member)
            stats['record_types'][kind] += 1
            stats['file_identifier'][record[0]] += 1
            state = record[1:3]
            ori = record[3:10]
            prefix = record[:13]
            require(ORI_SHAPE.fullmatch(ori) is not None, f'{member}:{number}: invalid ORI text')
            unique_ids.add(ori)
            state_ids[state].add(ori)
            stats['records_by_state_code'][state] += 1
            month = record[13:15] if monthly else None
            year = record[15:17] if monthly else record[13:15]
            stats['report_year_code'][year] += 1
            offense = record[17:20] if monthly else record[22:25]
            if kind == 'agency_header':
                active_agency = prefix
                active_month = None
                agency_keys[(state, ori)] += 1
                stats['agency_headers_by_state'][state] += 1
                county = record[20:23] if monthly else record[32:35]
                if not county.isdigit():
                    stats['non_digit_county_text'][county] += 1
                population = record[31:40] if monthly else record[40:50]
                if not population.isdigit():
                    stats['unexpected_population_tokens'][population] += 1
            elif kind == 'monthly_header':
                active_month = month
                stats['monthly_header_months'][month] += 1
                stats['zero_data_indicator'][record[23]] += 1
                stats['demographic_indicator'][record[21]] += 1
                stats['juvenile_disposition_indicator'][record[45]] += 1
                count_text = record[46:71]
                if not count_text.isdigit():
                    stats['unexpected_disposition_count_bytes'].update(set(count_text).difference('0123456789'))
            else:
                stats['offense_codes'][offense] += 1
                if monthly:
                    if active_month != month:
                        stats['context_anomalies']['wrong_month'] += 1
                    inspect_slots(record, stats)
                else:
                    stats['summary_card_indicators'][record[18:21]] += 1
                    stats['demographic_indicator'][record[21]] += 1
                    payload = record[40:544]
                    if not payload.isdigit():
                        stats['unexpected_summary_count_bytes'].update(set(payload).difference('0123456789'))
            if active_agency != prefix:
                stats['context_anomalies']['wrong_agency'] += 1
    return {'counts': dict(stats), 'distinct_ori_text_count': len(unique_ids),
            'distinct_state_ori_count': sum(map(len, state_ids.values())),
            'repeated_agency_headers_beyond_first_per_state_ori': sum(count - 1 for count in agency_keys.values()),
            'distinct_ori_by_state_code': {state: len(values) for state, values in sorted(state_ids.items())}}


def inspect_slots(record, stats):
    """Check the actual monthly slot population independently of Occurrences."""
    occurrences = record[20:23]
    if not occurrences.isdigit():
        stats['unexpected_occurrence_text'][occurrences] += 1
    slots = record[23:]
    if not slots.isdigit():
        stats['unexpected_slot_bytes'].update(set(slots).difference('0123456789'))
    seen = set()
    inactive = False
    population = 0
    for start in range(0, len(slots), SLOT_WIDTH):
        slot = slots[start:start + SLOT_WIDTH]
        if slot == EMPTY_SLOT:
            inactive = True
            continue
        population += 1
        code = slot[:3]
        count = slot[3:]
        if inactive:
            stats['slot_anomalies']['interior_inactive'] += 1
        if code in seen:
            stats['slot_anomalies']['repeated_code'] += 1
        seen.add(code)
        if code not in ARREST_CODES:
            stats['slot_anomalies']['unknown_code'] += 1
        if count == '00000':
            stats['slot_anomalies']['zero_count_active_slot'] += 1
        stats['populated_arrest_codes'][code] += 1
    if occurrences.isdigit():
        stats['declared_minus_populated'][str(int(occurrences) - population)] += 1


def main():
    """Verify registration and produce an all-member coverage receipt on stdout."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    args = parser.parse_args()
    inputs = approved_inputs(args.source)
    with zipfile.ZipFile(args.source / DATA_ARCHIVE) as archive:
        require(set(archive.namelist()) == set(MEMBERS), 'Unexpected data member inventory')
        members = {}
        for member in MEMBERS:
            members[member] = profile(archive, member)
    print(json.dumps({'inputs': inputs, 'members': members}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
