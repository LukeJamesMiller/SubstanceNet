"""Plan county mortality jobs and inspect the authorized public browser route."""
import argparse
import csv
import io
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import os
import re
from urllib.parse import urlsplit

from playwright.sync_api import TimeoutError as BrowserTimeout, sync_playwright

ENTRY_TIMEOUT_MS = 180_000
MIN_INTERVAL = timedelta(seconds=65)
THROTTLE_WAIT = timedelta(minutes=30)
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
ENTRY = {'D176': 'https://wonder.cdc.gov/mcd-icd10-provisional.html',
         'D77': 'https://wonder.cdc.gov/mcd-icd10.html'}
ANNUAL = ['Deaths', 'Population', 'Crude Rate', 'Crude Rate Lower 95% Confidence Interval',
          'Crude Rate Upper 95% Confidence Interval', 'Crude Rate Standard Error']
OUTCOMES = {
    'drug-and-alcohol': ('A,D1,D2,D3,D4', []), 'suicide': ('Intentional self-harm (suicide)', []),
    'any-opioid': ('D1,D2,D3,D4', ['T40.0','T40.1','T40.2','T40.3','T40.4','T40.6']),
    'heroin': ('D1,D2,D3,D4', ['T40.1']), 'natural-semisynthetic': ('D1,D2,D3,D4', ['T40.2']),
    'methadone': ('D1,D2,D3,D4', ['T40.3']), 'synthetic-other-than-methadone': ('D1,D2,D3,D4', ['T40.4']),
    'cocaine': ('D1,D2,D3,D4', ['T40.5']), 'psychostimulants': ('D1,D2,D3,D4', ['T43.6']),
}


def plan():
    """Keep annual queries independent of monthly queries; never sum drug series."""
    jobs = []
    for year in range(2017, 2026):
        database = 'D77' if year == 2017 else 'D176'
        for outcome, (underlying, multiple) in OUTCOMES.items():
            for frequency in ('annual', 'monthly'):
                windows = [(1, 6), (7, 12)] if (frequency, outcome) == ('monthly', 'drug-and-alcohol') else [(1, 12)]
                for first, last in windows:
                    jobs.append(dict(job_id=f'{database}-{year}-{outcome}-{frequency}-{first:02}', database=database,
                                     outcome=outcome, underlying=underlying, multiple_cause=multiple,
                                     group_induced_parent=outcome == 'drug-and-alcohol', frequency=frequency,
                                     start=f'{year}-{first:02}', end=f'{year}-{last:02}',
                                     measures=ANNUAL if frequency == 'annual' else ['Deaths'],
                                     release_status='provisional' if year == 2025 else 'final', state='pending'))
    assert len(jobs) == len({job['job_id'] for job in jobs}) == 171
    return dict(geography='US county of residence excluding Puerto Rico', population='All combined',
                show_zero=True, show_suppressed=True, optional_totals=False, jobs=jobs)


def collect_export(page, database, year, record, attempt, before_request, months, outcome):
    """Collect a native county export and validate the requested outcome and period."""
    fields = {'B_1': database+'.V9-level2', 'B_2': database+'.V1-level1',
              'B_3': database+'.V25-level1', 'F_'+database+'.V1': str(year),
              'F_'+database+'.V25': ['A','D1','D2','D3','D4'], 'O_export-format': 'tsv'}
    underlying = database+'.V25'
    if outcome == 'suicide':
        underlying = database+'.V4'
        del fields['F_'+database+'.V25']
        fields['B_3'] = '*None*'
        fields['V_'+underlying] = 'GR113-124'
    elif OUTCOMES[outcome][1]:
        fields['F_'+underlying] = OUTCOMES[outcome][0].split(',')
        fields['B_3'] = '*None*'
    date_name = 'F_'+database+'.V1'
    if months:
        record['stage'] = 'expand year in public month finder'
        page.locator(f'[name="{date_name}"]').select_option(str(year))
        before_request()
        with page.expect_navigation(wait_until='domcontentloaded', timeout=90000):
            page.locator(f'[name="finder-action-{database}.V1-Open"]').click()
        month_codes = page.locator(f'[name="{date_name}"] option').evaluate_all('(items) => items.map(item => item.value)')
        selected = []
        for month in range(months[0], months[1]+1):
            matches = [code for code in month_codes if re.fullmatch(fr'{year}[^0-9]?{month:02}', code)]
            assert len(matches) == 1, 'Unexpected month finder codes: '+str(month_codes)
            selected.extend(matches)
        fields[date_name] = selected
        fields['B_2'] = database+'.V1-level2'
    record['stage'] = 'outcome form selections'
    page.locator(f'[name="O_ucd"][value="{underlying}"]').check()
    for name, value in fields.items():
        page.locator(f'[name="{name}"]').select_option(value)
    if OUTCOMES[outcome][1]:
        # The first advanced finder box accepts any of its codes, one per line.
        multiple = database+'.V13'
        page.locator(f'[name="O_mcd"][value="{multiple}"]').check()
        codes = '\n'.join(OUTCOMES[outcome][1])
        page.locator(f'textarea[name="V_{multiple}"]').fill(codes)
        assert not page.locator(f'textarea[name="V_{multiple}_AND"]').input_value().strip()
        fields['O_mcd'] = multiple
        fields['V_'+multiple] = codes
    rate_controls = () if months else ('M_31','M_32')
    for name in rate_controls + ('O_show_zeros','O_show_suppressed','O_change_action-Send-Export Results'):
        page.locator(f'[name="{name}"]').check()
        fields[name] = True
    page.locator('[name="O_show_totals"]').uncheck()
    fields['O_show_totals'] = False
    fields['O_ucd'] = underlying
    record['controls'] = fields
    record['stage'] = 'submit query and download TSV'
    def note_response(response):
        """Retain status and MIME type only; do not log URLs or session material."""
        if response.request.is_navigation_request():
            record['query_http_status'] = response.status
            record['query_content_type'] = response.headers.get('content-type', 'not stated')

    def note_dialog(dialog):
        """Do not silently accept additional terms or unknown confirmations."""
        (attempt / 'submit-dialog.txt').write_text(dialog.message)
        record['dialog_type'] = dialog.type
        dialog.dismiss()

    page.on('response', note_response)
    page.on('dialog', note_dialog)
    before_request()
    try:
        with page.expect_download(timeout=180000) as pending:
            page.locator('[name="action-Send"]').first.click(no_wait_after=True)
    except BrowserTimeout:
        # Keep any returned error or warning private; a timeout alone does not identify its cause.
        (attempt / 'submit-page.txt').write_text(page.locator('body').inner_text())
        record['failure'] = 'Timed out waiting for the TSV download; inspect private submit-page text.'
        raise
    download = pending.value
    assert not download.failure()
    name = f'{database}-{year}-{outcome}-annual-01.tsv'
    if months:
        name = f'{database}-{year}-{outcome}-monthly-{months[0]:02}.tsv'
    path = attempt / name
    temporary = attempt / (name + '.incoming')
    if path.exists() or temporary.exists():
        raise FileExistsError('Refusing to replace a saved original or incomplete download')
    download.save_as(temporary)
    with temporary.open('rb') as saved:
        os.fsync(saved.fileno())
    os.link(temporary, path)
    temporary.unlink()
    sync_directory(attempt)
    record['downloaded_utc'] = datetime.now(UTC).isoformat()
    record['suggested_filename'] = download.suggested_filename
    body = path.read_bytes()
    record.update(file_name=name, file_bytes=len(body), sha256=sha256(body).hexdigest(), stage='validate original')
    record.update(validate_export(body, year, months, outcome, selected if months else None))


def validate_export(body, year, months, outcome, selected):
    """Validate the untouched native TSV, including the published query footer."""
    text = body.decode('utf-8-sig')
    reader = csv.DictReader(io.StringIO(text.split('"---"',1)[0]), delimiter='\t')
    rows = list(reader)
    assert all(field in reader.fieldnames for field in (['Deaths'] if months else ANNUAL)), reader.fieldnames
    county_field = next(field for field in reader.fieldnames if 'County' in field and field.endswith(' Code'))
    assert rows and all(len(row[county_field]) == 5 and row[county_field].isdigit() and not row[county_field].startswith('72') for row in rows)
    period_field = 'Month Code' if months else 'Year Code'
    periods = set(selected) if months else {str(year)}
    assert {row[period_field] for row in rows} == periods
    if outcome == 'suicide':
        assert 'UCD - Drug/Alcohol Induced Code' not in reader.fieldnames
        assert 'Intentional self-harm (suicide)' in text.split('Query Parameters:', 1)[1]
    elif OUTCOMES[outcome][1]:
        assert 'UCD - Drug/Alcohol Induced Code' not in reader.fieldnames
        settings = text.split('Query Parameters:', 1)[1].split('Group By:', 1)[0]
        assert 'MCD - ICD-10 Codes:' in settings
        assert set(re.findall(r'\bT\d{2}\.\d\b', settings)) == set(OUTCOMES[outcome][1]), settings
        for category in ('X40-X44', 'X60-X64', 'X85', 'Y10-Y14'):
            assert category in settings
        assert 'Alcohol-induced causes' not in settings
    else:
        assert {row['UCD - Drug/Alcohol Induced Code'] for row in rows} == {'A','D'}
    assert all(row['Notes'] != 'Total' for row in rows)
    keys = {(row[county_field], row[period_field], row.get('UCD - Drug/Alcohol Induced Code', outcome)) for row in rows}
    assert len(keys) == len(rows) == (2 if outcome == 'drug-and-alcohol' else 1) * len(periods) * len({row[county_field] for row in rows})
    assert all(row['Deaths'] in ('Suppressed', '0') or
               (row['Deaths'].isdecimal() and int(row['Deaths']) >= 10) for row in rows)
    if not months:
        assert 'Calculate Rates Per: 100,000' in text
    assert 'Show Totals: Disabled' in text
    for required in ('Suggested Citation:', 'Caveats:', 'Query Parameters:', 'Show Suppressed: True', 'Show Zero Values: True'):
        assert required in text, required
    return dict(stage='validated export', rows=len(rows), columns=reader.fieldnames,
                counties=len({row[county_field] for row in rows}))


def sync_directory(path):
    """Persist directory entries before the transaction advances."""
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def inspect(job, attempt, terms, record, begin_network, throttle, before_request):
    """Use the authorized public route; all browser evidence stays in the attempt."""
    database = job['database']
    year = int(job['start'][:4])
    months = None
    if job['frequency'] == 'monthly':
        months = (int(job['start'][-2:]), int(job['end'][-2:]))
    address = ENTRY[database]
    record.update(address=address, utc=datetime.now(UTC).isoformat(), stage='browser launch')
    with sync_playwright() as playwright:
        browser_environment = {name: value for name, value in os.environ.items()
                               if not re.search(r'(?:TOKEN|API_KEY|PASSWORD)$', name)}
        browser_environment.update(XDG_CACHE_HOME=str(attempt / 'chrome-cache'),
                                   XDG_CONFIG_HOME=str(attempt / 'chrome-config'))
        browser = playwright.chromium.launch(downloads_path=str(attempt / 'browser-downloads'),
                                             env=browser_environment)
        record['chromium'] = browser.version
        page = browser.new_page(user_agent=AGENT, service_workers='block')

        def respect_throttling(response):
            """Durably extend the hold on any WONDER HTTP 429."""
            if response.status == 429 and urlsplit(response.url).hostname == urlsplit(address).hostname:
                record['throttled'] = True
                record['cooldown_until_utc'] = throttle(response.headers.get('retry-after'))

        def guard_route(route):
            """Prevent further browser requests after a throttle response."""
            if record.get('throttled'):
                route.abort()
            else:
                route.continue_()

        page.on('response', respect_throttling)
        page.route('**/*', guard_route)
        record['stage'] = 'public form navigation'
        record['entry_timeout_ms'] = ENTRY_TIMEOUT_MS
        begin_network()
        try:
            response = page.goto(address, wait_until='domcontentloaded', timeout=ENTRY_TIMEOUT_MS)
        except BrowserTimeout:
            record['error'] = 'Entry navigation timed out before DOMContentLoaded'
            raise
        assert response is not None
        record['http_status'] = response.status
        record['destination_path'] = urlsplit(response.url).path
        record['title'] = page.title()
        body = page.content().encode('utf-8')
        record['rendered_dom_sha256'] = sha256(body).hexdigest()
        (attempt / 'form.html').write_bytes(body)
        if not response.ok:
            raise RuntimeError(f'Public form navigation returned HTTP {response.status}')
        displayed = page.locator('body').inner_text()
        (attempt / 'entry.txt').write_text(displayed, encoding='utf-8')
        record['form_count'] = page.locator('form').count()
        record['control_count'] = page.locator('input,select,button').count()
        assert terms.decode('utf-8') in displayed, 'Agreement not verified: do not accept'
        before_request()
        record['stage'] = 'agreement submission'
        record['agreement_sha256'] = sha256(terms).hexdigest()
        record['clicked_utc'] = datetime.now(UTC).isoformat()
        with page.expect_navigation(wait_until='domcontentloaded', timeout=90000) as navigation:
            page.get_by_role('button', name='I Agree', exact=True).click()
        reply = navigation.value
        record['agreement_reply_status'] = reply.status if reply else None
        record['agreement_reply_title'] = page.title()
        assert reply and reply.ok, f'Agreement submission failed: {record["agreement_reply_status"]}'
        (attempt / 'request.html').write_text(page.content(), encoding='utf-8')
        record['request_controls'] = page.locator('input,select,button').count()
        collect_export(page, database, year, record, attempt, before_request, months, job['outcome'])
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['plan'])
    parser.parse_args()
    print(json.dumps(plan(), indent=2))
