"""Reshape a registered FBI incident archive's suspected-drug table at agency geography."""
import argparse
from collections import Counter
import csv
from datetime import date
from decimal import Decimal
import io
import json
import re
from pathlib import PurePosixPath
import zipfile

from census_gazetteer import SNAPSHOTS, save_json
from register_fbi_archives import digest
from index_changed_source import index

ROW = 'row_46'
MANIFEST = 'manifest.json'
MEMBER = 'NIBRS_SUSPECTED_DRUG.csv'
NATIVE = ('data_year', 'suspected_drug_type_id', 'property_id', 'est_drug_qty',
          'drug_measure_type_id', 'nibrs_suspected_drug_id')
VARIABLE = 'est_drug_qty'
EXTRA = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable',
         'value_as_published', 'value', 'value_flag', 'source_release', 'suspected_drug_code',
         'suspected_drug_name', 'drug_measure_code', 'drug_measure_name', 'incident_id',
         'agency_id', 'report_date_flag')
KEYS = (('NIBRS_PROPERTY.csv', 'property_id'), ('NIBRS_incident.csv', 'incident_id'),
        ('agencies.csv', 'agency_id'), ('NIBRS_SUSPECTED_DRUG_TYPE.csv', 'suspected_drug_type_id'),
        ('NIBRS_DRUG_MEASURE_TYPE.csv', 'drug_measure_type_id'))


REQUIRED_CONTEXT = {
    KEYS[0][0]: ('data_year', 'property_id', 'incident_id'),
    KEYS[1][0]: ('data_year', 'incident_id', 'agency_id', 'incident_date', 'report_date_flag'),
    KEYS[2][0]: ('data_year', 'agency_id', 'ori', 'state_postal_abbr'),
    KEYS[3][0]: ('suspected_drug_type_id', 'suspected_drug_code', 'suspected_drug_name'),
    KEYS[4][0]: ('drug_measure_type_id', 'drug_measure_code', 'drug_measure_name'),
}
README = 'README.md'
PUBLISHED_DATE = 'incident_date_as_published'
UNIT_CONTEXT = ('drug_measure_code', 'drug_measure_name')
LEGACY_MONTHS = ('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC')
LEGACY_DATE = re.compile(r'([0-9]{2})-([A-Z]{3})-([0-9]{2})')
# These are the native headers of the six projected CSV members in the observed legacy layout.
# The two literal "0" columns are unrelated to this projection and remain in the original ZIP.
LEGACY_HEADERS = {
    MEMBER: tuple(field.upper() for field in NATIVE),
    'NIBRS_PROPERTY.csv': tuple(
        'DATA_YEAR PROPERTY_ID INCIDENT_ID PROP_LOSS_ID STOLEN_COUNT RECOVERED_COUNT'.split()),
    'NIBRS_incident.csv': tuple((
        'DATA_YEAR AGENCY_ID INCIDENT_ID NIBRS_MONTH_ID CARGO_THEFT_FLAG SUBMISSION_DATE '
        'INCIDENT_DATE REPORT_DATE_FLAG INCIDENT_HOUR CLEARED_EXCEPT_ID CLEARED_EXCEPT_DATE '
        'INCIDENT_STATUS DATA_HOME ORIG_FORMAT DID').split()),
    'agencies.csv': tuple((
        'YEARLY_AGENCY_ID AGENCY_ID DATA_YEAR ORI LEGACY_ORI COVERED_BY_LEGACY_ORI '
        'DIRECT_CONTRIBUTOR_FLAG DORMANT_FLAG DORMANT_YEAR REPORTING_TYPE UCR_AGENCY_NAME '
        'NCIC_AGENCY_NAME PUB_AGENCY_NAME PUB_AGENCY_UNIT AGENCY_STATUS STATE_ID STATE_NAME '
        'STATE_ABBR STATE_POSTAL_ABBR DIVISION_CODE DIVISION_NAME REGION_CODE REGION_NAME '
        'REGION_DESC AGENCY_TYPE_NAME POPULATION SUBMITTING_AGENCY_ID SAI SUBMITTING_AGENCY_NAME '
        'SUBURBAN_AREA_FLAG POPULATION_GROUP_ID POPULATION_GROUP_CODE POPULATION_GROUP_DESC '
        'PARENT_POP_GROUP_CODE PARENT_POP_GROUP_DESC MIP_FLAG POP_SORT_ORDER SUMMARY_RAPE_DEF '
        'PE_REPORTED_FLAG MALE_OFFICER MALE_CIVILIAN PED.MALE_OFFICER+PED.MALE_CIVILIAN '
        'FEMALE_OFFICER FEMALE_CIVILIAN PED.FEMALE_CIVILIAN+PED.FEMALE_OFFICER 0 0 '
        'NIBRS_CERT_DATE NIBRS_START_DATE NIBRS_LEOKA_START_DATE NIBRS_CT_START_DATE '
        'NIBRS_MULTI_BIAS_START_DATE NIBRS_OFF_ETH_START_DATE COVERED_FLAG COUNTY_NAME MSA_NAME '
        'PUBLISHABLE_FLAG PARTICIPATED NIBRS_PARTICIPATED').split()),
    'NIBRS_SUSPECTED_DRUG_TYPE.csv': tuple('SUSPECTED_DRUG_TYPE_ID SUSPECTED_DRUG_CODE SUSPECTED_DRUG_NAME'.split()),
    'NIBRS_DRUG_MEASURE_TYPE.csv': tuple('DRUG_MEASURE_TYPE_ID DRUG_MEASURE_CODE DRUG_MEASURE_NAME'.split()),
}


def resolve_members(archive, state, release):
    """Select one package directory: flat, STATE/, or STATE-YEAR/STATE/."""
    names = archive.namelist()
    assert len(set(names)) == len(names), 'Duplicate ZIP member names'
    required = (MEMBER, *REQUIRED_CONTEXT, README)
    matched = {name: [] for name in required}
    for name in names:
        basename = PurePosixPath(name).name
        if basename in matched and not name.endswith('/'):
            matched[basename].append(name)
    assert all(len(matches) == 1 for matches in matched.values()), 'Missing or ambiguous incident member'
    resolved = {name: matches[0] for name, matches in matched.items()}
    drug_parent = PurePosixPath(resolved[MEMBER]).parent
    supported = {PurePosixPath('.'), PurePosixPath(state), PurePosixPath(f'{state}-{release}', state)}
    assert drug_parent in supported, 'Unsupported incident package directory'
    assert all(PurePosixPath(name).parent == drug_parent for name in resolved.values()), 'Mixed package directories'
    return resolved


def legacy_layout(archive, members):
    """Identify the observed legacy header without assuming that all packages in a year match."""
    with archive.open(members[MEMBER]) as stream, io.TextIOWrapper(stream, encoding='utf-8-sig', newline='') as text:
        fields = tuple(next(csv.reader(text, strict=True)))
    assert fields in (NATIVE, LEGACY_HEADERS[MEMBER]), f'Unexpected CSV schema: {members[MEMBER]}'
    return fields == LEGACY_HEADERS[MEMBER]


def read_table(archive, member, required, headers, *, exact=False, legacy=False):
    """Validate shape and read CSV as text, keeping empty and zero cells distinct."""
    with archive.open(member) as stream, io.TextIOWrapper(stream, encoding='utf-8-sig', newline='') as text:
        reader = csv.reader(text, strict=True)
        fields = tuple(next(reader))
        if legacy:
            assert fields == LEGACY_HEADERS[PurePosixPath(member).name], f'Unexpected legacy CSV schema: {member}'
        else:
            assert fields and all(fields) and len(set(fields)) == len(fields), f'Invalid CSV header: {member}'
        # Translate field names for lookup only; keep the published header and every projected cell as text.
        source_fields = tuple(field.upper() for field in required) if legacy else required
        assert (fields == source_fields if exact else all(fields.count(field) == 1 for field in source_fields)), (
            f'Unexpected CSV schema: {member}')
        assert headers.setdefault(member, fields) == fields, f'Changed CSV header: {member}'
        positions = [fields.index(field) for field in source_fields]
        for line in reader:
            assert len(line) == len(fields), f'Invalid CSV row width: {member}:{reader.line_num}'
            yield {field: line[position] for field, position in zip(required, positions, strict=True)}


def unique_index(archive, member, field, required, headers, *, legacy):
    """Reject ambiguous keys rather than multiplying or collapsing observations."""
    indexed = {}
    for row in read_table(archive, member, required, headers, legacy=legacy):
        key = row[field]
        assert key and key not in indexed, f'Blank or duplicate join key: {member}'
        indexed[key] = row
    return indexed


def context_indexes(archive, members, headers, *, legacy=False):
    """Index only native columns needed for source-defined links."""
    return tuple(unique_index(archive, members[member], field, REQUIRED_CONTEXT[member], headers, legacy=legacy)
                 for member, field in KEYS)


def incident_period(published_date, data_year, *, legacy):
    """Represent the published date in ISO form without guessing the century."""
    if not legacy:
        assert date.fromisoformat(published_date).isoformat() == published_date
        return published_date
    match = LEGACY_DATE.fullmatch(published_date)
    assert match, 'Unexpected legacy incident date format'
    day, month, suffix = match.groups()
    assert re.fullmatch(r'[0-9]{4}', data_year) and data_year.endswith(suffix) and month in LEGACY_MONTHS, (
        'Legacy incident date cannot be resolved from the native data year')
    return date(int(data_year), LEGACY_MONTHS.index(month) + 1, int(day)).isoformat()


def resolved_rows(archive, member, indexes, state, release, headers, *, legacy=False):
    """Yield every native drug row and its source context in source order."""
    properties, incidents, agencies, types, units = indexes
    seen = set()
    for drug in read_table(archive, member, NATIVE, headers, exact=True, legacy=legacy):
        drug_key = drug[NATIVE[-1]]
        assert drug_key and drug_key not in seen, f'Blank or duplicate suspected drug key: {member}'
        seen.add(drug_key)
        property_row = properties[drug['property_id']]
        incident = incidents[property_row['incident_id']]
        agency = agencies[incident['agency_id']]
        assert drug['data_year'] == property_row['data_year'] == incident['data_year'] == agency['data_year'] == release
        assert agency['ori'] and agency['state_postal_abbr'] == state
        published_date = incident['incident_date']
        period = incident_period(published_date, incident['data_year'], legacy=legacy)
        drug_type = types[drug['suspected_drug_type_id']]
        value = drug[VARIABLE]
        unit_id = drug['drug_measure_type_id']
        if legacy and not unit_id:
            assert not value, 'Blank legacy unit ID with nonblank quantity; review the source'
            unit_code, unit_name = None, None
        else:
            unit = units[unit_id]
            unit_code, unit_name = (unit[field] for field in UNIT_CONTEXT)
        assert not value or Decimal(value).is_finite(), 'Unexpected quantity marker; review without recoding'
        flag = 'observed' if value else 'missing_in_source'
        record = dict(drug, geo_type='agency', geo_code=agency['ori'], geo_vintage='not stated',
                   period_start=period, period_end=period, variable=VARIABLE, value_as_published=value,
                   value=value, value_flag=flag, source_release=release,
                   suspected_drug_code=drug_type['suspected_drug_code'], suspected_drug_name=drug_type['suspected_drug_name'],
                   drug_measure_code=unit_code, drug_measure_name=unit_name,
                   incident_id=incident['incident_id'], agency_id=agency['agency_id'], report_date_flag=incident['report_date_flag'])
        if legacy:
            record[PUBLISHED_DATE] = published_date
        yield record


def derive(label, filename):
    """Resolve only source-defined links and compare the saved projection to all native drug cells."""
    root = SNAPSHOTS / label / ROW
    original = root / filename
    manifest = json.loads((root / MANIFEST).read_bytes())
    sidecar = json.loads((root / (filename + '.sidecar.json')).read_bytes())
    checksum = digest(original)
    assert checksum == sidecar['sha256'] == manifest['files'][filename]
    state = original.stem.split('-')[0]
    with zipfile.ZipFile(original) as archive:
        members = resolve_members(archive, state, sidecar['release'])
        if legacy_layout(archive, members):
            raise ValueError('Use prepare_fbi_incident_batch.py for the legacy wide Parquet layout')
    output = root / original.stem
    output.mkdir(exist_ok=True)
    table = output / 'suspected-drugs.csv'
    fields = [name for name in NATIVE if name != VARIABLE] + list(EXTRA)
    unit_counts = Counter()
    agency_codes = set()
    report_dates = Counter()
    flag_counts = Counter()
    headers = {}
    with zipfile.ZipFile(original) as archive:
        members = resolve_members(archive, state, sidecar['release'])
        indexes = context_indexes(archive, members, headers)
        with table.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
            rows = resolved_rows(archive, members[MEMBER], indexes, state, sidecar['release'], headers)
            for row in rows:
                del row[VARIABLE]
                writer.writerow(row)
                unit_counts[row['drug_measure_name']] += 1
                flag_counts[row['value_flag']] += 1
                agency_codes.add(row['geo_code'])
                report_dates[row['report_date_flag']] += 1
        with table.open(encoding='utf-8', newline='') as stream:
            drugs = read_table(archive, members[MEMBER], NATIVE, headers, exact=True)
            for saved, native in zip(csv.DictReader(stream), drugs, strict=True):
                restored = {field: saved[field] for field in NATIVE if field != VARIABLE}
                restored[VARIABLE] = saved['value_as_published']
                assert restored == native and saved['value'] == saved['value_as_published']
    checks = output / 'checks.json'
    save_json(checks, dict(input_sha256=checksum, records=sum(flag_counts.values()), reconstructed_fields=NATIVE,
                           reporting_agencies=len(agency_codes), unit_counts=unit_counts, report_date_flags=report_dates,
                           quantity_flags=flag_counts, derived_sha256=digest(table)))
    dictionary = output / 'variable-dictionary.json'
    save_json(dictionary, {VARIABLE: dict(source_name=VARIABLE, definition='No separate field definition in archive README.',
                            source_context='Up to three types of suspected drugs can be recorded for an incident.',
                            unit='drug_measure_name from NIBRS_DRUG_MEASURE_TYPE.csv; not standardized.',
                            notes='Agency-reported estimate, not a county total. report_date_flag identifies dates reported in place of incident dates.')})
    for path in (checks, table, dictionary):
        manifest['files'][str(path.relative_to(root))] = digest(path)
    save_json(root / MANIFEST, manifest)
    index(label, ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('registered_zip')
    arguments = parser.parse_args()
    derive(arguments.snapshot, arguments.registered_zip)
