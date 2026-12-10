"""Reshape a registered FBI incident archive's suspected-drug table at agency geography."""
import argparse
from collections import Counter
import csv
from datetime import date
from decimal import Decimal
import io
import json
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


def read_table(archive, member, required, headers, *, exact=False):
    """Validate shape and read CSV as text, keeping empty and zero cells distinct."""
    with archive.open(member) as stream, io.TextIOWrapper(stream, encoding='utf-8-sig', newline='') as text:
        reader = csv.reader(text, strict=True)
        fields = tuple(next(reader))
        assert fields and all(fields) and len(set(fields)) == len(fields), f'Invalid CSV header: {member}'
        assert (fields == required if exact else set(required) <= set(fields)), f'Unexpected CSV schema: {member}'
        assert headers.setdefault(member, fields) == fields, f'Changed CSV header: {member}'
        positions = [fields.index(field) for field in required]
        for line in reader:
            assert len(line) == len(fields), f'Invalid CSV row width: {member}:{reader.line_num}'
            yield {field: line[position] for field, position in zip(required, positions, strict=True)}


def unique_index(archive, member, field, required, headers):
    """Reject ambiguous keys rather than multiplying or collapsing observations."""
    indexed = {}
    for row in read_table(archive, member, required, headers):
        key = row[field]
        assert key and key not in indexed, f'Blank or duplicate join key: {member}'
        indexed[key] = row
    return indexed


def context_indexes(archive, members, headers):
    """Index only native columns needed for source-defined links."""
    return tuple(unique_index(archive, members[member], field, REQUIRED_CONTEXT[member], headers)
                 for member, field in KEYS)


def resolved_rows(archive, member, indexes, state, release, headers):
    """Yield every native drug row and its source context in source order."""
    properties, incidents, agencies, types, units = indexes
    seen = set()
    for drug in read_table(archive, member, NATIVE, headers, exact=True):
        drug_key = drug[NATIVE[-1]]
        assert drug_key and drug_key not in seen, f'Blank or duplicate suspected drug key: {member}'
        seen.add(drug_key)
        property_row = properties[drug['property_id']]
        incident = incidents[property_row['incident_id']]
        agency = agencies[incident['agency_id']]
        assert drug['data_year'] == property_row['data_year'] == incident['data_year'] == agency['data_year'] == release
        assert agency['ori'] and agency['state_postal_abbr'] == state
        period = incident['incident_date']
        assert date.fromisoformat(period).isoformat() == period
        drug_type = types[drug['suspected_drug_type_id']]
        unit = units[drug['drug_measure_type_id']]
        value = drug[VARIABLE]
        assert not value or Decimal(value).is_finite(), 'Unexpected quantity marker; review without recoding'
        flag = 'observed' if value else 'missing_in_source'
        yield dict(drug, geo_type='agency', geo_code=agency['ori'], geo_vintage='not stated',
                   period_start=period, period_end=period, variable=VARIABLE, value_as_published=value,
                   value=value, value_flag=flag, source_release=release,
                   suspected_drug_code=drug_type['suspected_drug_code'], suspected_drug_name=drug_type['suspected_drug_name'],
                   drug_measure_code=unit['drug_measure_code'], drug_measure_name=unit['drug_measure_name'],
                   incident_id=incident['incident_id'], agency_id=agency['agency_id'], report_date_flag=incident['report_date_flag'])


def derive(label, filename):
    """Resolve only source-defined links and compare the saved projection to all native drug cells."""
    root = SNAPSHOTS / label / ROW
    original = root / filename
    manifest = json.loads((root / MANIFEST).read_bytes())
    sidecar = json.loads((root / (filename + '.sidecar.json')).read_bytes())
    checksum = digest(original)
    assert checksum == sidecar['sha256'] == manifest['files'][filename]
    output = root / original.stem
    output.mkdir(exist_ok=True)
    table = output / 'suspected-drugs.csv'
    fields = [name for name in NATIVE if name != VARIABLE] + list(EXTRA)
    unit_counts = Counter()
    agency_codes = set()
    report_dates = Counter()
    flag_counts = Counter()
    state = original.stem.split('-')[0]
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
