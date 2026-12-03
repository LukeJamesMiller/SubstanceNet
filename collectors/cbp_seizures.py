"""Collect the permitted whole Nationwide Drug Seizures attachments from CBP."""
import argparse
import calendar
import csv
from datetime import date, datetime, timezone
import html
import io
from pathlib import Path
import re
import subprocess
from urllib.parse import urljoin

from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json

HOST = 'https://www.cbp.gov'
INDEX = HOST + '/document/stats/nationwide-drug-seizures'
EVIDENCE = Path('access_test/row_23/research_20261203T022819Z-35c5d659_e09f04be5661')
POLICIES = {'cbp-robots.response': '/robots.txt', 'cbp-policy.response': '/site-policy-notices',
            'copyright.response': '/site-policy-notices/copyright-notice'}
ROW = 'row_23'
SOURCE = 'CBP nationwide drug seizures'
PROGRAM = 'collectors/cbp_seizures.py'
PERMITTED = re.compile(r'/sites/default/files/\d{4}-\d\d/nationwide-drugs-[\w-]+\.csv')
MANUAL = '/sites/default/files/assets/documents/'
MONTHS = {month.upper(): number for number, month in enumerate(calendar.month_abbr) if number}


def policy_body(content, filename):
    """Compare the article body and all links, not Drupal navigation or trackers."""
    if filename == 'cbp-robots.response':
        return content
    article = content.split(b'</article>', 1)[0]
    return article[article.rindex(b'<div class="clearfix text-formatted field field--name-body'):]


def periods(records):
    """Read actual year/month labels. The federal fiscal year starts in October."""
    values = set()
    for record in records:
        month = MONTHS[record['Month (abbv)'].strip().upper()]
        year = int(record['FY'].removesuffix(' (FYTD)')) - int(month >= 10)
        values.add(date(year, month, 1).isoformat()[:7])
    return sorted(values)


def collect(label, end_month):
    """Collect dated CSV editions that overlap the requested observation window."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert date.fromisoformat(end_month + '-01').year >= 2017
    directory = SNAPSHOTS / label / ROW
    if directory.exists():
        raise FileExistsError(directory)
    update = any(SNAPSHOTS.glob('*/row_23/manifest.json'))
    policies = []
    for name, path in POLICIES.items():
        saved = (ROOT / EVIDENCE / name).read_bytes()
        if update and policy_body(download(HOST + path), name) != policy_body(saved, name):
            raise RuntimeError(f'Changed policy at {path}; stopped before data retrieval.')
        policies.append(dict(path=str(EVIDENCE / name), sha256=digest(saved), accepted=False))
    publication = download(INDEX).decode('utf-8')
    rows = re.findall(r'<tr scope="row">(.*?)</tr>', publication, flags=re.S)
    assert rows
    directory.mkdir(parents=True)
    files = {}
    pending = []
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    for row in rows:
        path, raw_label = re.search(r'<a href="([^"]+)">\s*(.*?)\s*</a>', row, re.S).groups()
        release = html.unescape(raw_label)
        address = urljoin(HOST, path)
        if path.startswith(MANUAL):
            pending.append(dict(address=address, release=release))
            continue
        assert PERMITTED.fullmatch(path), path
        size, day = re.search(r'<td data-sort-value="(\d+)">.*?<td data-sort-value="([\d/]+)">', row, re.S).groups()
        body = download(address)
        retrieved = datetime.now(timezone.utc).isoformat()
        assert len(body) == int(size), path
        name = Path(path).name
        # Preserve unexpected CSV editions for local diagnosis before registration.
        (directory / name).write_bytes(body)
        records = list(csv.DictReader(io.StringIO(body.decode('utf-8-sig'), newline='')))
        months = periods(records)
        assert any('2017-01' <= month <= end_month for month in months), 'Inventory requires review for requested window'
        notes = 'Source: U.S. Customs and Border Protection, Nationwide Drug Seizures, '+release+'. Edition date: '+day+'. Fiscal-year labels are not calendar years.'
        side = directory / (name + '.sidecar.json')
        save_json(side, dict(source_row=23, source_name=SOURCE, source_address=address, request='GET without query',
            retrieved_utc=retrieved, sha256=digest(body), file_name=name, file_bytes=len(body), release=release,
            status_in_source='subject to change; no row-level final status assigned', terms_file=policies,
            native_geography='CBP field office or sector', native_time_step='month in fiscal year',
            coverage_start=months[0], coverage_end=months[-1], collector=dict(path=PROGRAM, commit=revision),
            snapshot=label, manual_steps='none for this attachment', notes=notes))
        files[name] = digest(body)
        files[side.name] = digest(side.read_bytes())
        print(name, len(records), months[0], months[-1], flush=True)
    assert files and len(pending) == 3
    save_json(directory / 'manifest.json', dict(snapshot=label, snapshot_date=datetime.now(timezone.utc).date().isoformat(),
        end_month=end_month, files=files, pending_manual=pending))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
