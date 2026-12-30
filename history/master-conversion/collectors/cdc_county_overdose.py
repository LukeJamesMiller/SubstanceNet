"""Collect the whole CDC provisional county overdose count release under Q-009."""
import argparse
import csv
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import sleep
from urllib.robotparser import RobotFileParser

from census_gazetteer import ROOT, SNAPSHOTS, USER_AGENT, digest, download, save_json

EVIDENCE = ROOT / 'access_test/row_10/evidence'
ROW = 'row_10'
ORIGINAL = 'gb4e-yj24.csv'
PROFILE = 'https://data.cdc.gov/api/views/gb4e-yj24.json'
EXPORT = 'https://data.cdc.gov/api/v3/views/gb4e-yj24/export.csv?accessType=DOWNLOAD'
POLICY = 'https://www.usa.gov/government-copyright'
CITATION = ('Ahmad FB, Anderson RN, Cisewski JA, Rossen LM, Sutton P. County-level provisional drug overdose death counts. '
            'National Center for Health Statistics. DOI: https://dx.doi.org/10.15620/cdc/20250305009. No federal endorsement is implied.')
POLICY_BODY = re.compile(rb'<div class="content-wrapper">\s*<div class="usa-prose">.*?<div class="usa-prose body-copy">.*?</div>', re.S)


def checked_host(host, paths, delay):
    """Require permitted routes and respect the host's crawl delay."""
    rules = RobotFileParser()
    rules.parse(download(host+'/robots.txt').decode().splitlines())
    assert all(rules.can_fetch(USER_AGENT, path) for path in paths)
    sleep(max(rules.crawl_delay(USER_AGENT) or 0, delay))


def source_date(text):
    """Read the source's calendar date without changing its published string."""
    return datetime.strptime(text, '%m/%d/%Y').date()


def collect(label, end_month):
    """Validate the complete CSV against the published profile before registering it."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    end = date.fromisoformat(end_month+'-01')
    destination = SNAPSHOTS/label/ROW
    if destination.exists():
        raise FileExistsError(destination)
    baseline = json.loads((EVIDENCE/'county-metadata.txt').read_bytes())
    if any(SNAPSHOTS.glob('*/row_10/manifest.json')):
        checked_host('https://www.usa.gov', [POLICY], 10)
        previous, = POLICY_BODY.findall((EVIDENCE/'works-current.txt').read_bytes())
        current, = POLICY_BODY.findall(download(POLICY))
        if current != previous:
            raise RuntimeError('USAGov policy body changed; skipped before data retrieval')
    checked_host('https://data.cdc.gov', [EXPORT, PROFILE], 1)
    metadata = json.loads(download(PROFILE))
    for field in ('license', 'licenseId', 'attribution'):
        if metadata[field] != baseline[field]:
            raise RuntimeError('CDC license or attribution changed; skipped before data retrieval')
    assert metadata['description'] == baseline['description'], 'Review changed CDC technical notes before collection'
    columns = metadata['columns']
    expected = int(columns[0]['cachedContents']['count'])
    sleep(1)
    body = download(EXPORT)
    retrieved = datetime.now(timezone.utc).isoformat()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        directory = Path(temp)/ROW
        directory.mkdir()
        original = directory/ORIGINAL
        original.write_bytes(body)
        with original.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            assert reader.fieldnames == [column['name'] for column in columns], reader.fieldnames
            analysis, endings = set(), set()
            count = 0
            for record in reader:
                assert None not in record and None not in record.values()
                endings.add(record['MonthEndingDate'])
                analysis.add(record['Data as of'])
                count += 1
        assert count == expected and len(analysis) == 1
        release, = analysis
        months = sorted(map(source_date, endings))
        assert any(date(2017, 1, 1) <= month.replace(day=1) <= end for month in months)
        first = months[0]
        start = date(first.year-1+(first.month==12), first.month%12+1, 1)
        commit = subprocess.check_output(['git','rev-parse','HEAD'], text=True, cwd=ROOT).strip()
        terms = []
        for name in ('county-metadata.txt','works-current.txt'):
            path = EVIDENCE/name
            terms.append(dict(path=str(path.relative_to(ROOT)), sha256=digest(path.read_bytes()), accepted=False))
        save_json(directory/(ORIGINAL+'.sidecar.json'), dict(source_row=10, source_name='CDC provisional county overdose counts',
            source_address=EXPORT, request='GET; accessType=DOWNLOAD', retrieved_utc=retrieved, sha256=digest(body), file_bytes=len(body),
            file_name=ORIGINAL, release='Data as of '+release, status_in_source='provisional', terms_file=terms, native_geography='county of residence',
            native_time_step='rolling 12 months ending monthly', coverage_start=start.isoformat(), coverage_end=months[-1].isoformat(),
            collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=commit), snapshot=label, manual_steps='none', notes=CITATION))
        save_json(directory/'manifest.json',dict(snapshot=label,end_month=end_month,snapshot_date=retrieved[:10],files={path.name:digest(path.read_bytes()) for path in sorted(directory.iterdir())}))
        directory.rename(destination)
        print(count, 'records;', len(body), 'bytes;', len(months), 'ending months')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
