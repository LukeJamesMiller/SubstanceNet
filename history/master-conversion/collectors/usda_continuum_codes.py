"""Collect the Economic Research Service county classification workbooks and check their long tables."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import io
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from census_gazetteer import ROOT, SNAPSHOTS, USER_AGENT, digest, download, save_json
from check_gazetteer_codes import county_codes
from derive_gazetteer import LONG_HEADER
from read_continuum_workbooks import read_xls, read_xlsx

SOURCE = 'USDA rural-urban continuum codes'
ROW = 'row_49'
EVIDENCE = ROOT / 'access_test/row_49/research_20261203T022819Z-35c5d659_eb8f5910591a/evidence'
POLICIES = ('program', 'documentation', 'website-policy')
FILES = {'2013': 'xls-2013', '2023': 'xlsx-2023'}
COUNTS = {'2013': 3234, '2023': 3235}
CITATION = 'U.S. Department of Agriculture, Economic Research Service. (January 2024). Rural-Urban Continuum Codes.'
COLUMNS = 'ABCDEF'
UNITS = ('identifier', 'abbreviation', 'name', 'people', 'classification code', 'description')
ARTICLE = re.compile(rb'<article\b.*?</article>', re.S)


CHART_VERSION = re.compile(rb'(/media/28495/108333-chart-image-file\.png)\?v=[0-9]+')


def receipt(stem):
    """Read the saved public address and evidence receipt."""
    return json.loads((EVIDENCE / (stem + '.json')).read_text())


def text_value(value):
    """Render integer-valued spreadsheet numbers without introducing a decimal suffix."""
    if value is None:
        return ''
    if isinstance(value, float):
        assert value.is_integer()
        return str(int(value))
    return str(value)


def derive(directory, filename, year, snapshot):
    """Keep every data-sheet column and the complete parsed documentation sheet."""
    path = directory / filename
    sheets = read_xls(path) if year == '2013' else read_xlsx(path)
    title = f'Rural-urban Continuum Code {year}'
    assert set(sheets) == {title, 'Documentation'}
    documentation = sheets['Documentation']
    save_json(directory / f'documentation-{year}.json', documentation)
    source = sheets[title]
    if year == '2023':
        source = [[record.get(column) for column in COLUMNS] for record in source]
    headings = source[0]
    assert headings == ['FIPS', 'State', 'County_Name', 'Population_' + str(int(year)-3), 'RUCC_' + year, 'Description']
    dictionary = {}
    for index, heading in enumerate(headings):
        definition = documentation[2 + index]
        name, description = (definition['A'], definition['B']) if year == '2023' else definition[:2]
        assert name.strip() == heading
        dictionary[heading] = dict(source_name=heading, definition=description, unit=UNITS[index])
    save_json(directory / f'variables-{year}.json', dictionary)
    codes, flags = set(), Counter()
    table = directory / f'continuum-{year}.csv.gz'
    with table.open('wb') as raw, gzip.GzipFile(fileobj=raw, filename='', mode='wb', mtime=0) as archive:
        with io.TextIOWrapper(archive, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(LONG_HEADER)
            for record in source[1:]:
                code = record[0]
                assert re.fullmatch(r'[0-9]{5}', code) and code not in codes
                codes.add(code)
                for index, (heading, original) in enumerate(zip(headings, record, strict=True)):
                    value = text_value(original)
                    flag = 'observed' if original is not None else 'not_applicable_in_source'
                    if original is None:
                        assert index == 4 and record[5].strip() == 'Not Applicable'
                    flags[flag] += 1
                    writer.writerow(('county', code, 'not stated', '', '', heading, value,
                                     value if index in (3, 4) else '', flag, year))
    assert len(codes) == COUNTS[year]
    with gzip.open(table, 'rt', encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        for record in source[1:]:
            for heading, value in zip(headings, record, strict=True):
                cell = next(reader)
                assert cell['geo_code'] == record[0] and cell['variable'] == heading
                assert cell['value_as_published'] == text_value(value) and heading in dictionary
        assert next(reader, None) is None
    reference = snapshot / 'row_01' / f'all-geocodes-v{year}.xlsx'
    return dict(source_sha256=digest(path.read_bytes()), records=len(codes), flags=flags,
                outside_same_year_census_roster=sorted(codes-county_codes(reference)) if reference.exists() else 'Reference unavailable',
                not_applicable_in_source='Blank code with published Not Applicable description; not suppression.',
                periods='Edition validity dates and exact geographic vintages are not stated. Population is from the census named in the column.')


def collect(label, end_month):
    """Fetch whole editions under the verified inventory; do not overwrite a snapshot."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label) and end_month == '2025-12'
    destination = SNAPSHOTS / label / ROW
    if destination.exists():
        raise FileExistsError(destination)
    rules = RobotFileParser()
    rules.parse(download(receipt('robots')['request']).decode().splitlines())
    terms = []
    for stem in POLICIES:
        info = receipt(stem)
        path = EVIDENCE / info['body']
        assert digest(path.read_bytes()) == info['sha256']
        if any(SNAPSHOTS.glob('*/row_49/manifest.json')):
            assert rules.can_fetch(USER_AGENT, info['request'])
            baseline, = ARTICLE.findall(path.read_bytes())
            current, = ARTICLE.findall(download(info['request']))
            # The chart image has a rotating cache query. Preserve its target and all policy wording.
            if CHART_VERSION.sub(rb'\1', baseline) != CHART_VERSION.sub(rb'\1', current):
                raise RuntimeError('Changed source article; skipped before data retrieval: ' + info['request'])
        terms.append(dict(path=str(path.relative_to(ROOT)), sha256=info['sha256'], accepted=False))
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staging = Path(temporary) / ROW
        staging.mkdir()
        issues = {}
        for year, stem in FILES.items():
            address = receipt(stem)['request']
            assert rules.can_fetch(USER_AGENT, address)
            filename = Path(urlsplit(address).path).name
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            (staging / filename).write_bytes(body)
            issues[year] = derive(staging, filename, year, destination.parent)
            save_json(staging / (filename+'.sidecar.json'), dict(source_row=49, source_name=SOURCE,
                source_address=address, request='GET; '+urlsplit(address).query, retrieved_utc=retrieved,
                sha256=digest(body), file_name=filename, file_bytes=len(body), release=year,
                status_in_source='not stated', terms_file=terms, native_geography='county or county equivalent',
                native_time_step='decennial classification edition', coverage_start=str(int(year)-3), coverage_end=year,
                collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=commit), snapshot=label,
                manual_steps='none', notes=CITATION+' Coverage labels are the population reference year and classification edition, not an interval of validity.'))
            print(retrieved, filename, len(body), flush=True)
        issues['definition_break'] = 'Urban criteria changed between editions. Classification codes are not directly comparable across the two releases.'
        save_json(staging / 'issues.json', issues)
        hashes = {path.name: digest(path.read_bytes()) for path in sorted(staging.iterdir())}
        save_json(staging / 'manifest.json', dict(snapshot=label, end_month=end_month,
            snapshot_date=datetime.now(timezone.utc).date().isoformat(), files=hashes))
        staging.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
