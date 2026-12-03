"""Check row 24 access-test receipts and the unmodified CDC AtlasPlus CSVs."""

from base64 import b64decode
import csv
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from export_form import CASE_CONFIG, FOOTNOTE_PATTERN
from probe import EVIDENCE, MAX_BYTES, TOKEN_PATTERN

EXPECTED_RECEIPTS = {'table-script', 'table-choices', 'hiv-table', 'hcv-table', 'hiv-csv', 'hcv-csv'}
PRIOR_EVIDENCE = Path(__file__).resolve().parent.parent / 'research_20261203T022819Z-35c5d659_105df0643213' / 'evidence'
REUSED_NAMES = ('gis-robots', 'gis-footnotes', 'gis-tables', 'gis-application', 'gis-vendor-script')


def check_receipt(directory, label, status):
    """Assert that each cited receipt records the status and integrity of its original body."""
    receipt = json.loads((directory / f'{label}.json').read_bytes())
    body = (directory / receipt['body']).read_bytes()
    observed_size = receipt['bytes'] if 'bytes' in receipt else receipt['bytes_read']
    assert receipt['address'].startswith('https://gis.cdc.gov/')
    assert receipt['utc'] and receipt['status'] == status
    assert observed_size == len(body) <= MAX_BYTES
    if receipt['content_length'] is not None:
        assert len(body) == int(receipt['content_length'])
    assert receipt['sha256'] == sha256(body).hexdigest()
    assert not TOKEN_PATTERN.search(body)
    return receipt, body


def check_export(label):
    """Verify one observation, textual FIPS, column order, values and exported notices."""
    source_receipt, source_body = check_receipt(EVIDENCE, f'{label}-table', 200)
    csv_receipt, csv_body = check_receipt(EVIDENCE, f'{label}-csv', 200)
    fields = csv_receipt['request_fields_except_timestamp']
    data_form = json.loads(fields['tabledata'])
    notes_form = json.loads(b64decode(fields['json'], validate=True))
    assert source_receipt['content_type'].startswith('application/json')
    assert csv_receipt['content_type'].partition(';')[0] in {'text/csv', 'application/csv'}
    assert csv_body.startswith(b'\xef\xbb\xbf')
    text = csv_body.decode('utf-8-sig')
    assert text.startswith('"Date Printed:')
    assert notes_form['Title'].removesuffix('"') in text
    assert 'Footnote(s): ' + notes_form['notes'] in text
    assert 'NA - Not Applicable.' in text
    if label == 'hiv':
        script = (EVIDENCE / 'table-script.body').read_text(encoding='utf-8')
        published_footnote, = FOOTNOTE_PATTERN.findall(script)
        assert published_footnote.replace(',', '͵') in text
    lines = text.splitlines()
    header_position, = [position for position, line in enumerate(lines) if line.startswith('Indicator,Year,')]
    headings, observation = list(csv.reader(lines[header_position:]))
    assert ','.join(headings) + '\r\n' == data_form['headerText']
    assert [observation] == data_form['dataForExport']
    values = dict(zip(headings, observation, strict=True))
    dataset = json.loads(source_body, parse_float=Decimal)
    source_row, = dataset['sourcedata']
    assert int(values['Cases'].replace(',', '')) == source_row[9]
    assert int(values['Population'].replace(',', '')) == source_row[10]
    assert values['Rate per 100000'] == str(source_row[8])
    assert values['Year'] == '2023' and values['FIPS'] == CASE_CONFIG[label][-1]
    print(f'{label}: verified one 2023 CSV row, exact request labels and footnotes, FIPS {values["FIPS"]}, and three matching numerical fields.')


def check_selector_periods():
    """Verify the published year ranges for the two exact indicator/geography combinations."""
    _, body = check_receipt(EVIDENCE, 'table-choices', 200)
    selectors = json.loads(body)
    names = {choice['id']: choice['name'] for choice in selectors['varvals'] if choice['vtid'] == 2}
    diseases = {disease['id']: disease['combinations'] for disease in selectors['combo']['diseases']}
    assert [203, 530, 548, 551, 601, 650, 801, 1003] in diseases[300]
    assert [212, 522, 545, 551, 601, 651, 801, 1002] in diseases[301]
    assert (names[530], names[548]) == ('2008', '2026')
    assert (names[522], names[545]) == ('2000', '2023')
    print('Verified selector label ranges: county HIV 2008–2026; state acute hepatitis C 2000–2023.')


if __name__ == '__main__':
    assert {path.stem for path in EVIDENCE.glob('*.json')} == EXPECTED_RECEIPTS
    for label in sorted(EXPECTED_RECEIPTS):
        check_receipt(EVIDENCE, label, 200)
    for label in REUSED_NAMES:
        check_receipt(PRIOR_EVIDENCE, label, 404 if label == 'gis-robots' else 200)
    print('Verified six new and five reused receipt/body pairs for URL, UTC, status, bytes, hash, 10 MB cap and credential-pattern scan.')
    check_export('hiv')
    check_export('hcv')
    check_selector_periods()
