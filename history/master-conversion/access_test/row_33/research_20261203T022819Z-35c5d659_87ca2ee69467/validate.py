"""Validate saved provenance, the legacy archive, and the current header."""

from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

from probe import MAX_BYTES, SECRET_PATTERN, USER_AGENT

ARTIFACTS = Path(__file__).resolve().parent
EVIDENCE = ARTIFACTS / 'evidence'
ZIP_NAME = 'sahie-2013-csv.zip'
CSV_NAME = 'sahie_2013.csv'
CURRENT_HEADERS = 'sahie-2024-headers.json'
EXPECTED_COLUMNS = ('year,version,statefips,countyfips,geocat,agecat,racecat,sexcat,iprcat,'
                    'NIPR,nipr_moe,NUI,nui_moe,NIC,nic_moe,PCTUI,pctui_moe,PCTIC,pctic_moe,'
                    'PCTELIG,pctelig_moe,PCTLIIC,pctliic_moe,state_name,county_name,').split(',')
REUSED_POLICIES = {
    'row_01': ('citation.html', 'open-data.html', 'open-gov.html', 'policies.html',
               'census-robots.txt', 'files-robots.txt'),
    'row_02': ('api-terms.html', 'api-robots.txt'),
}


def validate_provenance():
    """Check every saved body and reused policy against its request record."""
    log_paths = sorted(EVIDENCE.glob('*.json'))
    assert len(log_paths) == 24
    body_names = set()
    for log_path in log_paths:
        assert not SECRET_PATTERN.search(log_path.read_bytes()), log_path.name
        request = json.loads(log_path.read_text())
        assert request['address'].startswith('https://') and request['utc']
        assert request['user_agent'] == USER_AGENT
        if request['method'] == 'HEAD':
            assert 'saved' not in request
            continue
        body_names.add(request['saved'])
        body = (EVIDENCE / request['saved']).read_bytes()
        assert len(body) == request['bytes'] <= MAX_BYTES
        assert hashlib.sha256(body).hexdigest() == request['sha256']
        assert not SECRET_PATTERN.search(body), request['saved']
    assert len(body_names) == 23
    assert body_names == {path.name for path in EVIDENCE.iterdir() if path.suffix != '.json'}
    for row_name, file_names in REUSED_POLICIES.items():
        for file_name in file_names:
            policy_path = ARTIFACTS.parents[1] / row_name / 'evidence' / file_name
            request = json.loads(policy_path.with_name(f'{file_name}.json').read_text())
            assert request['utc'] and request['address']
            assert hashlib.sha256(policy_path.read_bytes()).hexdigest() == request['sha256']
    headers = json.loads((EVIDENCE / CURRENT_HEADERS).read_text())
    assert headers['status'] == 200 and headers['content-type'] == 'application/zip'
    assert int(headers['content-length']) == 13_653_790 > MAX_BYTES
    print('24 requests; 23 verified bodies under 10 MB; 8 reused policy hashes verified; current HEAD passed.')


def validate_csv():
    """Verify archive integrity and inspect parsed strings without modifying source bytes."""
    with ZipFile(EVIDENCE / ZIP_NAME) as archive:
        assert archive.namelist() == [CSV_NAME] and archive.testzip() is None
        with archive.open(CSV_NAME) as member:
            raw_member = member.read()
    assert not SECRET_PATTERN.search(raw_member), CSV_NAME
    table = io.StringIO(raw_member.decode('ascii'), newline='')
    for line in table:
        if line.startswith('year,'):
            assert next(csv.reader([line])) == EXPECTED_COLUMNS
            break
    else:
        raise ValueError('Expected SAHIE header not found.')
    states = set()
    counties = set()
    observations = Counter()
    example = {}
    kalawao = Counter()
    for row in csv.reader(table):
        assert len(row) == len(EXPECTED_COLUMNS) and not row[-1]
        assert row[0] == '2013'
        version = row[1].strip()
        state_code, county_code, geography = row[2:5]
        assert len(state_code) == 2 and len(county_code) == 3
        assert state_code.isdecimal() and county_code.isdecimal()
        if geography == '40':
            assert county_code == '000'
            states.add(state_code)
        else:
            assert geography == '50' and county_code != '000' and row[6] == '0'
            counties.add((state_code, county_code))
        observations[(version, geography)] += 1
        if (state_code, county_code) == ('01', '001') and row[5:9] == ['0', '0', '0', '0']:
            assert version not in example
            example[version] = (row[15], row[16])
        if (state_code, county_code) == ('15', '005'):
            kalawao[(row[15].strip(), row[16].strip())] += 1
    assert len(states) == 51 and '11' in states
    assert {(state_code, county_code) for state_code, county_code in counties if state_code == '11'} == {('11', '001')}
    assert {state_code for state_code, _ in counties} == states
    assert not states.intersection({'60', '66', '69', '72', '78'})
    assert len(counties) == 3143
    assert observations == {('Updated', '40'): 14994, ('Updated', '50'): 245154}
    assert example == {'Updated': (' 13.4', '  1.2')}
    assert kalawao == {('.', '.'): 78}
    print('County identifiers:', len(counties), 'version/geography counts:', dict(observations))
    print('Autauga PCTUI and MOE as strings:', example)
    print('Kalawao observed PCTUI and MOE:', dict(kalawao))


if __name__ == '__main__':
    validate_provenance()
    validate_csv()
