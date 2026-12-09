"""Plan county mortality jobs and inspect the authorized public browser route."""
import argparse
import csv
import io
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import re
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import TimeoutError as BrowserTimeout, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / 'collection_records' / 'wonder'
PRIVATE = Path.home() / '.substancenet-wonder'
NEXT_START = RECORDS / 'next-browser-start.txt'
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


def collect_export(page, database, year, pilot, record, months=None, outcome="drug-and-alcohol"):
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
    if pilot:
        fields['F_'+database+'.V9'] = '11'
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
        (PRIVATE / 'last-submit-dialog.txt').write_text(dialog.message)
        record['dialog_type'] = dialog.type
        dialog.dismiss()

    page.on('response', note_response)
    page.on('dialog', note_dialog)
    try:
        with page.expect_download(timeout=180000) as pending:
            page.locator('[name="action-Send"]').first.click(no_wait_after=True)
    except BrowserTimeout:
        # Keep any returned error or warning private; a timeout alone does not identify its cause.
        (PRIVATE / 'latest-submit-page.txt').write_text(page.locator('body').inner_text())
        record['failure'] = 'Timed out waiting for the TSV download; inspect private submit-page text.'
        raise
    download = pending.value
    assert not download.failure()
    name = f'{database}-{year}-{outcome}-annual-' + ('DC-pilot.tsv' if pilot else '01.tsv')
    if months:
        name = f'{database}-{year}-{outcome}-monthly-{months[0]:02}.tsv'
    path = PRIVATE / name
    assert not path.exists(), 'Refusing to replace a saved original'
    download.save_as(path)
    record['downloaded_utc'] = datetime.now(UTC).isoformat()
    record['suggested_filename'] = download.suggested_filename
    body = path.read_bytes()
    record.update(file_name=name, file_bytes=len(body), sha256=sha256(body).hexdigest(), stage='validate original')
    text = body.decode('utf-8-sig')
    reader = csv.DictReader(io.StringIO(text.split('"---"',1)[0]), delimiter='\t')
    rows = list(reader)
    record['columns'] = reader.fieldnames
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
    assert all(row['Deaths'] == 'Suppressed' or row['Deaths'].isdigit() for row in rows)
    if not months:
        assert 'Calculate Rates Per: 100,000' in text
    assert 'Show Totals: Disabled' in text
    if pilot:
        assert len(rows) == 2 and {row[county_field] for row in rows} == {'11001'}
    for required in ('Suggested Citation:', 'Caveats:', 'Query Parameters:', 'Show Suppressed: True', 'Show Zero Values: True'):
        assert required in text, required
    record.update(stage='validated export', rows=len(rows), counties=len({row[county_field] for row in rows}))


def inspect(database, receipt, agree, year, pilot, months=None, outcome="drug-and-alcohol"):
    """Visit the actual request form; keep page source and session material outside Git."""
    # Respect the shared browser cooldown across separate foreground batches.
    if NEXT_START.exists():
        wait = (datetime.fromisoformat(NEXT_START.read_text().strip()) - datetime.now(UTC)).total_seconds()
        if wait > MIN_INTERVAL.total_seconds():
            raise RuntimeError('WONDER cooldown active until ' + NEXT_START.read_text().strip())
        if wait > 0:
            time.sleep(wait)
    NEXT_START.write_text((datetime.now(UTC) + MIN_INTERVAL).isoformat() + '\n')
    PRIVATE.mkdir(exist_ok=True, mode=0o700)
    address = ENTRY[database]
    revision = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
    record = dict(address=address, collector_commit=revision, utc=datetime.now(UTC).isoformat(), stage='browser launch')
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            record['chromium'] = browser.version
            page = browser.new_page(user_agent=AGENT)
            def respect_throttling(response):
                """Persist the publisher's 30-minute hold on any rate-limited request."""
                if response.status == 429:
                    NEXT_START.write_text((datetime.now(UTC) + THROTTLE_WAIT).isoformat() + '\n')
                    record['cooldown_until_utc'] = NEXT_START.read_text().strip()

            page.on('response', respect_throttling)
            record['stage'] = 'public form navigation'
            record['entry_timeout_ms'] = ENTRY_TIMEOUT_MS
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
            (PRIVATE / f'{database}-form.html').write_bytes(body)
            if not response.ok:
                raise RuntimeError(f'Public form navigation returned HTTP {response.status}')
            (PRIVATE / f'{database}-entry.txt').write_text(page.locator('body').inner_text(), encoding='utf-8')
            record['form_count'] = page.locator('form').count()
            record['control_count'] = page.locator('input,select,button').count()
            if agree:
                displayed = page.locator('body').inner_text()
                terms = (RECORDS / f'{database.lower()}-agreement.txt').read_text()
                assert terms in displayed, 'Agreement not verified: do not accept'
                record['stage'] = 'agreement submission'
                record['agreement_sha256'] = sha256(terms.encode()).hexdigest()
                record['clicked_utc'] = datetime.now(UTC).isoformat()
                with page.expect_navigation(wait_until='domcontentloaded', timeout=90000) as navigation:
                    page.get_by_role('button', name='I Agree', exact=True).click()
                reply = navigation.value
                record['agreement_reply_status'] = reply.status if reply else None
                record['agreement_reply_title'] = page.title()
                assert reply and reply.ok, f'Agreement submission failed: {record["agreement_reply_status"]}'
                (PRIVATE / f'{database}-request.html').write_text(page.content(), encoding='utf-8')
                record['request_controls'] = page.locator('input,select,button').count()
            if year:
                collect_export(page, database, year, pilot, record, months, outcome)
    finally:
        receipt.write_text(json.dumps(record, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['plan','inspect'])
    parser.add_argument('--database', choices=['D176','D77'], default='D176')
    parser.add_argument('--year', type=int)
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--agree', action='store_true')
    parser.add_argument('--receipt', type=Path)
    options = parser.parse_args()
    if options.action == 'plan':
        print(json.dumps(plan(), indent=2))
    else:
        if not options.receipt:
            parser.error('inspect requires --receipt PATH')
        if options.year and (not options.agree or not (2018 <= options.year <= 2025 and options.database == 'D176' or options.year == 2017 and options.database == 'D77')):
            parser.error('Export requires a verified agreement and in-scope year')
        inspect(options.database, options.receipt, options.agree, options.year, options.pilot)
