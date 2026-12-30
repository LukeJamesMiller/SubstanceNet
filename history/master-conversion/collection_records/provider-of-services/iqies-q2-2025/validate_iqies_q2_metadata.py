"""Index the linked iQIES workbook and audit consequential native-field exceptions."""
from collections import Counter
import csv
import io
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from stage_iqies_q2_2025 import (DERIVED, DESTINATION, REPOSITORY, REPORT, digest, output,
                                read_json, screen, write_receipt)
from build_row29_dictionary import CREDIT, PDF_HELPER, POPPLER_VERSION, workbook_definitions

DOCUMENTS = Path('documentation')
PDF = DOCUMENTS / 'IQIES POS File Methodology for HHA_ASC_Hospice Providers.pdf'
ZIP = DOCUMENTS / 'iQIES POS Data Dictionary.zip'
DIAGNOSTICS = Path('diagnostics')
DELIMITERS = {'fips_state_cd': 2, 'fips_cnty_cd': 3, 'ssa_state_cd': 2, 'ssa_cnty_cd': 3}


def original_document(path):
    """Check size and hash using the corresponding saved publisher transfer receipt."""
    sidecar = read_json(output(Path(str(path) + '.sidecar.json')))
    transfer = read_json(output(Path(str(path) + '.transfer.json')))
    original = output(path)
    assert transfer['http_status'] == 200 and transfer['address'] == sidecar['source_address']
    assert transfer['finished_utc'] == sidecar['retrieved_utc']
    assert original.stat().st_size == sidecar['file_bytes'] and digest(original) == sidecar['sha256']
    screen(original.read_bytes())
    return sidecar


def workbook(sidecar, fields):
    """Verify both archive layers and bind exact ordered CSV fields to the linked dictionary."""
    with ZipFile(output(ZIP)) as archive:
        assert archive.testzip() is None
        member, = archive.namelist()
        payload = archive.read(member)
    with ZipFile(io.BytesIO(payload)) as archive:
        assert archive.testzip() is None
        for inner_member in archive.namelist():
            screen(archive.read(inner_member))
    definitions = workbook_definitions(payload)
    assert set(definitions) == {field.upper() for field in fields}
    entries = []
    for field in fields:
        definition, = definitions[field.upper()]
        assert definition['publisher_field'] == field and definition['definition']
        entries.append(dict(variable=field, source_field=field, definitions=[definition], unit=None, storage_type='text'))
    write_receipt(DERIVED / 'variable_dictionary.json', dict(fields=entries, credit=CREDIT,
                  source=dict(cms_title=sidecar['release'], source_address=sidecar['source_address'],
                              archive_sha256=sidecar['sha256'], archive_member=member),
                  notes='CMS links this dictionary to the Q2 resources, but its resource title says Q3 2025. '
                        'All Q2 field names match exactly. No claim is made about unobserved codes. '
                        'Null unit means no separately verified unit; see CMS definitions and format.'))


def methodology(sidecar):
    """Read the actual Q4 2023–Q2 2025 methodology with the repository PDF helper."""
    version = subprocess.check_output(['pkg-config', '--modversion', 'poppler'], text=True).strip()
    assert version == POPPLER_VERSION
    flags = subprocess.check_output(['pkg-config', '--cflags', '--libs', 'poppler'], text=True).split()
    output(DIAGNOSTICS).mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output(DIAGNOSTICS)) as scratch:
        executable = Path(scratch) / 'read_pdf'
        subprocess.run(['c++', '-std=c++17', str(REPOSITORY / PDF_HELPER), '-o', str(executable), *flags], check=True)
        text = subprocess.check_output([str(executable), str(output(PDF))])
    screen(text)
    assert all(phrase in text.decode('utf-8') for phrase in ('Applicable”', '“Not Available”', 'Hospice Providers'))
    output(DIAGNOSTICS / 'methodology-derived.txt').write_bytes(text)
    return dict(cms_title=sidecar['release'], source_sha256=sidecar['sha256'], poppler_version=version,
                helper_path=str(PDF_HELPER), helper_sha256=digest(REPOSITORY / PDF_HELPER))


def literals(record, manifest):
    """Explain the native-code shape exceptions and record the actual processing date."""
    geography = Counter()
    provider_types = Counter()
    processing_dates = Counter()
    with output(DESTINATION / record['file_name']).open(encoding='utf-8-sig', newline='') as stream:
        rows = csv.DictReader(stream, strict=True)
        assert rows.fieldnames == manifest['fields']
        for row in rows:
            assert None not in row and None not in row.values()
            values = tuple(row[field] for field in DELIMITERS)
            if any(len(value) != width or not value.isascii() or not value.isdecimal()
                   for value, width in zip(values, DELIMITERS.values())):
                geography[values] += 1
            provider_types[row['prvdr_type_id']] += 1
            processing_dates[row['processing_date']] += 1
    assert sum(provider_types.values()) == manifest['records'] == sum(processing_dates.values())
    assert geography == {('Not Available',) * len(DELIMITERS): 509}
    return dict(processing_date_literal_counts=processing_dates, provider_type_literal_counts=provider_types,
                four_native_fips_ssa_components_not_available=geography[('Not Available',) * len(DELIMITERS)],
                geographic_components=list(DELIMITERS), county_assignment='none', geographic_definition_vintage='not stated')


def main():
    """Run offline checks; do not issue publisher requests."""
    assert __debug__
    record = read_json(output(REPORT))
    manifest = read_json(output(DERIVED / 'manifest.json'))
    original_zip = original_document(ZIP)
    original_pdf = original_document(PDF)
    workbook(original_zip, manifest['fields'])
    metadata = methodology(original_pdf)
    write_receipt(DERIVED / 'metadata_checks.json', dict(
        source_sha256=record['sha256'], workbook_exact_fields=len(manifest['fields']),
        workbook_sha256=original_zip['sha256'], methodology=metadata, **literals(record, manifest)))
    print(f'Linked workbook definitions match all {len(manifest["fields"])} source fields; PDF and native-code audit pass.')


if __name__ == '__main__':
    main()
