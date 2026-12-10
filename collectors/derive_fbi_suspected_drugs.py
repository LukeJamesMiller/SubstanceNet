"""Reshape a registered FBI incident archive's suspected-drug table at agency geography."""
import argparse
from collections import Counter
import csv
from datetime import date
from decimal import Decimal
import io
import json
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


def read_table(archive, member):
    """Read CSV as text, keeping empty and zero cells distinct."""
    with archive.open(member) as stream, io.TextIOWrapper(stream, encoding='utf-8-sig', newline='') as text:
        reader = csv.DictReader(text)
        rows = list(reader)
        assert rows and all(None not in row and None not in row.values() for row in rows)
        return rows


def unique_index(archive, member, field):
    """Reject ambiguous keys rather than multiplying or collapsing observations."""
    rows = read_table(archive, member)
    indexed = {row[field]: row for row in rows}
    assert len(indexed) == len(rows) and '' not in indexed, member
    return indexed


def derive(label, filename):
    """Resolve only source-defined links and compare the saved projection to all native drug cells."""
    root = SNAPSHOTS / label / ROW
    original = root / filename
    manifest = json.loads((root / MANIFEST).read_bytes())
    sidecar = json.loads((root / (filename + '.sidecar.json')).read_bytes())
    checksum = digest(original)
    assert checksum == sidecar['sha256'] == manifest['files'][filename]
    with zipfile.ZipFile(original) as archive:
        drugs = read_table(archive, MEMBER)
        properties, incidents, agencies, types, units = (unique_index(archive, *key) for key in KEYS)
    assert tuple(drugs[0]) == NATIVE and len({drug[NATIVE[-1]] for drug in drugs}) == len(drugs)
    output = root / original.stem
    output.mkdir(exist_ok=True)
    table = output / 'suspected-drugs.csv'
    fields = [name for name in NATIVE if name != VARIABLE] + list(EXTRA)
    unit_counts = Counter()
    agency_codes = set()
    report_dates = Counter()
    flag_counts = Counter()
    with table.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for drug in drugs:
            property_row = properties[drug['property_id']]
            incident = incidents[property_row['incident_id']]
            agency = agencies[incident['agency_id']]
            assert drug['data_year'] == property_row['data_year'] == incident['data_year'] == agency['data_year'] == sidecar['release']
            assert agency['ori'] and agency['state_postal_abbr'] == original.stem.split('-')[0]
            period = incident['incident_date']
            assert date.fromisoformat(period).isoformat() == period
            drug_type = types[drug['suspected_drug_type_id']]
            unit = units[drug['drug_measure_type_id']]
            value = drug[VARIABLE]
            assert not value or Decimal(value).is_finite(), value
            flag = 'observed' if value else 'missing_in_source'
            row = dict(drug)
            del row[VARIABLE]
            row.update(geo_type='agency', geo_code=agency['ori'], geo_vintage='not stated',
                       period_start=period, period_end=period, variable=VARIABLE, value_as_published=value,
                       value=value, value_flag=flag, source_release=sidecar['release'],
                       suspected_drug_code=drug_type['suspected_drug_code'], suspected_drug_name=drug_type['suspected_drug_name'],
                       drug_measure_code=unit['drug_measure_code'], drug_measure_name=unit['drug_measure_name'],
                       incident_id=incident['incident_id'], agency_id=agency['agency_id'], report_date_flag=incident['report_date_flag'])
            writer.writerow(row)
            unit_counts[row['drug_measure_name']] += 1
            flag_counts[flag] += 1
            agency_codes.add(row['geo_code'])
            report_dates[row['report_date_flag']] += 1
    with table.open(encoding='utf-8', newline='') as stream:
        for saved, native in zip(csv.DictReader(stream), drugs, strict=True):
            restored = {field: saved[field] for field in NATIVE if field != VARIABLE}
            restored[VARIABLE] = saved['value_as_published']
            assert restored == native and saved['value'] == saved['value_as_published']
    checks = output / 'checks.json'
    save_json(checks, dict(input_sha256=checksum, records=len(drugs), reconstructed_fields=NATIVE,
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
