"""Test the CDC AtlasPlus CSV form for two previously retrieved public table rows."""

from argparse import ArgumentParser
from base64 import b64encode
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
import re
from time import time
from urllib import error, parse, request

from probe import EVIDENCE, MAX_BYTES, OPENER, TABLE_PAGE, TIMEOUT, TOKEN_PATTERN, USER_AGENT

EXPORT_ADDRESS = 'https://gis.cdc.gov/grasp/nchhstpatlas/tableExport.aspx'
ORIGIN = 'https://gis.cdc.gov'
FOOTNOTE_PATTERN = re.compile(r'"(Data for 2025 and 2026 are considered preliminary[^"\n]+)"')
CASE_CONFIG = {
    'hiv': (203, 545, 5266, 650, '06037'),
    'hcv': (212, 545, 5005, 651, '06'),
}
EXPECTED_SOURCE_LENGTH = 16
RELEASED_FLAG = 400
ALL_RACES = 551
BOTH_SEXES = 601
ALL_TRANSMISSION = 801
NA_FOOTNOTE = '<br>NA - Not Applicable.'
COMMON_COLUMNS = ['Geography', 'FIPS', 'Age Group', 'Race/Ethnicity', 'Sex', 'Cases', 'Rate per 100,000', 'Population']


def pack_json(value):
    """Encode JSON without adding layout whitespace to the form fields."""
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def build_form(label, download_timestamp):
    """Reproduce the CDC client’s one-row Underlying data form submission."""
    indicator, year, geography, age_group, fips = CASE_CONFIG[label]
    source = json.loads((EVIDENCE / f'{label}-table.body').read_bytes(), parse_float=Decimal)
    assert set(source) == {'sourcedata'}
    assert len(source['sourcedata']) == 1
    row = source['sourcedata'][0]
    assert len(row) == EXPECTED_SOURCE_LENGTH
    assert row[:8] == [indicator, year, geography, RELEASED_FLAG, ALL_RACES, BOTH_SEXES, age_group, ALL_TRANSMISSION]
    assert isinstance(row[8], Decimal)
    assert isinstance(row[9], int) and isinstance(row[10], int)
    assert row[11:] == [None] * 5
    choices = json.loads((EVIDENCE / 'table-choices.body').read_bytes())
    by_id = {entry['id']: entry for entry in choices['varvals']}
    assert by_id[geography]['fips'] == fips
    geo_name = by_id[geography]['name']
    columns = ['Indicator', 'Year']
    displayed_row = [by_id[indicator]['name'], by_id[year]['name']]
    if label == 'hiv':
        county, state = geo_name.split(',', 1)
        columns.extend(['State', 'County'])
        displayed_row.extend([state.strip(), county])
    columns.extend(COMMON_COLUMNS)
    displayed_row.extend([geo_name, fips, by_id[age_group]['name'], by_id[ALL_RACES]['name'],
                          by_id[BOTH_SEXES]['name'], format(row[9], ','), str(row[8]), format(row[10], ',')])
    assert len(columns) == len(displayed_row)
    criteria = [by_id[indicator]['name'], by_id[year]['name'], geo_name, by_id[ALL_RACES]['name'],
                by_id[BOTH_SEXES]['name'], by_id[age_group]['name']]
    footnote = ''
    if label == 'hiv':
        table_script = (EVIDENCE / 'table-script.body').read_text(encoding='utf-8')
        matches = FOOTNOTE_PATTERN.findall(table_script)
        assert len(matches) == 1
        footnote = matches[0]
    footnote += NA_FOOTNOTE
    # The published JavaScript strips commas from header cells and substitutes them in its notes field.
    header_cells = [column.replace(',', '') for column in columns]
    export_notes = footnote.replace('&ge;', '≥').replace('<br>', '\r\n   ').replace(',', '͵')
    headers = {'Title': '"' + ' | '.join(criteria) + '"', 'tableHTML': 'html', 'NumOfHeaderRows': 1,
               'NumOfColumns': 1, 'notes': export_notes, 'additionalNotes': ''}
    data = {'dataForExport': [displayed_row], 'headerText': ','.join(header_cells) + '\r\n', 'nestingLevel': 1}
    return {'json': b64encode(pack_json(headers).encode()).decode('ascii'), 'tabledata': pack_json(data),
            'downloadToken': str(download_timestamp)}


def fetch_export(label):
    """Save the form response verbatim and record only non-sensitive headers and form fields."""
    receipt = EVIDENCE / f'{label}-csv.json'
    assert not receipt.exists()
    # The displayed source script uses the event timestamp as a download-completion cookie label.
    fields = build_form(label, int(time() * 1000))
    posted = parse.urlencode(fields).encode('ascii')
    headers = {'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity', 'Referer': TABLE_PAGE,
               'Origin': ORIGIN, 'Content-Type': 'application/x-www-form-urlencoded'}
    form_request = request.Request(EXPORT_ADDRESS, data=posted, headers=headers, method='POST')
    details = {'address': EXPORT_ADDRESS, 'method': 'POST', 'user_agent': USER_AGENT,
               'referer': TABLE_PAGE, 'utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
               'request_body_sha256': sha256(posted).hexdigest(),
               'request_fields_except_timestamp': {key: value for key, value in fields.items() if key != 'downloadToken'}}
    try:
        try:
            response = OPENER.open(form_request, timeout=TIMEOUT)
        except error.HTTPError as failure:
            response = failure
        with response:
            details.update(status=response.status, content_type=response.headers.get('Content-Type'),
                           content_length=response.headers.get('Content-Length'))
            body = response.read(MAX_BYTES + 1)
            details['bytes_read'] = len(body)
            if len(body) > MAX_BYTES:
                raise ValueError('Size exceeds the access-test cap; body not saved.')
            if TOKEN_PATTERN.search(body):
                raise ValueError('Possible incidental credential; body not saved.')
            details['body'] = f'{label}-csv.body'
            details['sha256'] = sha256(body).hexdigest()
            (EVIDENCE / details['body']).write_bytes(body)
    except (OSError, ValueError) as failure:
        details['error_type'] = type(failure).__name__
        raise
    finally:
        receipt.write_text(json.dumps(details, indent=2) + '\n')
        print(label, details.get('status'), details.get('bytes_read'), details.get('error_type', ''), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('label', choices=CASE_CONFIG)
    options = parser.parse_args()
    fetch_export(options.label)
