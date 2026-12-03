"""Validate the bounded ARCOS investigation with no network access."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'requests.jsonl'
MANIFEST = ROOT / 'redactions.json'
REPORT_INDEX = ROOT / 'evidence/report-index.sanitized.html'
ARCHIVE_INDEX = ROOT / 'evidence/report-archive.sanitized.html'
LIMIT = 10_000_000
REDACTED_PARAMETER = re.compile(rb'(?:csrf_token|jfwid)=(?!\[REDACTED\])[^"&#\s]+', re.IGNORECASE)
MAPBOX_PATTERN = re.compile(rb'\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_.-]{20,}', re.IGNORECASE)
CREDENTIAL_PATTERN = re.compile(rb'\bAKIA[A-Z0-9]{16}\b|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----')
REPORT_HEADINGS = re.compile(rb'ARCOS 3 - REPORT (\d{2}) by GRAMS?\s+RUN DATE: (\d{2}/\d{2}/\d{4})')
STATE_HEADING = re.compile(rb'^STATE: ([A-Z]{2}) - ', re.MULTILINE)
EXPECTED_JURISDICTIONS = set(b'AK AL AR AS AZ CA CO CT DC DE FL GA GU HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC ND NE NH NJ NM NV NY OH OK OR PA PR RI SC SD TN TX UT VA VI VT WA WI WV WY'.split())


def validate_credential_patterns(path, contents, originals):
    """Fail with the path, not the possible secret value."""
    assert not MAPBOX_PATTERN.search(contents), path
    assert not CREDENTIAL_PATTERN.search(contents), path
    assert not REDACTED_PARAMETER.search(contents), path
    for original in originals:
        assert original not in contents, path


def validate(extractor, quarantine):
    """Check the evidence, map sanitized paths, and inspect all tested PDF pages."""
    requests = [json.loads(line) for line in LOG.read_text().splitlines()]
    redactions = {entry['label']: entry for entry in json.loads(MANIFEST.read_text())}
    originals = set()
    for entry in redactions.values():
        private_path = quarantine / (entry['label'] + '.body')
        private_body = private_path.read_bytes()
        assert sha256(private_body).hexdigest() == entry['original']['sha256']
        assert len(private_body) == entry['original']['bytes']
        assert private_path.stat().st_mode & 0o077 == 0
        matches = REDACTED_PARAMETER.findall(private_body)
        assert len(matches) == entry['redaction_count'] == 2
        for match in matches:
            originals.add(match.split(b'=', maxsplit=1)[1])
    assert len(redactions) == 7
    assert quarantine.stat().st_mode & 0o077 == 0

    assert len(requests) == 21
    sizes = {}
    files = set()
    data_samples = []
    for request in requests:
        label = request['label']
        assert request['url'].startswith('https://')
        assert datetime.fromisoformat(request['utc']).tzinfo is not None
        assert 'error' not in request
        if request['method'] == 'HEAD':
            assert 'file' not in request
            assert request['status'] == 200
            assert request['headers']['Content-Type'] == 'application/pdf'
            sizes[label] = int(request['headers']['Content-Length'])
            continue
        assert request['method'] == 'GET'
        if label in redactions:
            entry = redactions[label]
            assert request['sha256'] == entry['original']['sha256']
            assert request['bytes'] == entry['original']['bytes']
            assert request['url'] == entry['url']
            assert request['utc'] == entry['utc']
            assert not (ROOT / request['file']).exists()
            evidence = entry['sanitized']
        else:
            evidence = request
        path = ROOT / evidence['file']
        payload = path.read_bytes()
        assert len(payload) == evidence['bytes'] <= LIMIT
        assert sha256(payload).hexdigest() == evidence['sha256']
        files.add(path)
        if request['headers']['Content-Type'] == 'application/pdf':
            assert request['status'] == 200
            assert payload.startswith(b'%PDF-')
            assert payload.rstrip().endswith(b'%%EOF')
            data_samples.append(path)
    assert files == set((ROOT / 'evidence').iterdir())
    assert len(files) == 11
    assert set(sizes) == {f'headers-{year}' for year in range(2016, 2026)}
    assert sum(sizes.values()) == 135_184_841
    assert sum(sizes.values()) - sizes['headers-2016'] == 128_675_252
    assert max(sizes, key=sizes.get) == 'headers-2019'
    assert sizes['headers-2019'] == 65_983_544
    assert min(sizes, key=sizes.get) == 'headers-2024'
    assert len(data_samples) == 1
    assert sizes['headers-2024'] == data_samples[0].stat().st_size
    assert len(re.findall(rb'href="\d{4}/[^"/]+\.pdf"', REPORT_INDEX.read_bytes())) == 60
    assert set(re.findall(rb'href="report_yr_(\d{4})\.pdf"', REPORT_INDEX.read_bytes())) == {
        str(year).encode() for year in range(2016, 2026)}
    assert set(re.findall(rb'href="report_yr_(\d{4})\.pdf"', ARCHIVE_INDEX.read_bytes())) == {
        str(year).encode() for year in range(2000, 2006)}
    text = subprocess.check_output([extractor, data_samples[0]])
    pages = [page for page in text.split(b'\x0c') if page.strip()]
    assert len(pages) == 178
    headings = REPORT_HEADINGS.findall(text)
    assert len(headings) == 177
    assert {number for number, run_date in headings} == {b'01', b'02', b'03', b'04', b'05', b'07'}
    assert {run_date for number, run_date in headings} == {b'06/26/2025'}
    assert text.count(b'DATE RANGE: 01/01/2024 TO 12/31/2024') == 177
    report_one = text.split(b'ARCOS 3 - REPORT 02')[0]
    assert set(STATE_HEADING.findall(report_one)) == EXPECTED_JURISDICTIONS
    assert len(EXPECTED_JURISDICTIONS) == 55
    assert re.search(rb'REGISTRANT ZIP CODE 3\s+1ST QUARTER\s+2ND QUARTER\s+3RD QUARTER\s+4TH QUARTER\s+TOTAL GRAMS', report_one)
    assert re.search(rb'^\s+0\d\d\s+\d', report_one, re.MULTILINE)
    assert not re.search(rb'\b(?:9064|buprenorphine)\b', text, re.IGNORECASE)
    for path in ROOT.rglob('*'):
        if path.is_file() and path.resolve() != extractor.resolve():
            validate_credential_patterns(path, path.read_bytes(), originals)
    validate_credential_patterns(data_samples[0], text, originals)
    print('PASS: 21 request records, 10 header-only replies, 11 public evidence files and seven original/sanitized hash pairs.')
    print('PASS: public evidence <= 10 MB; one PDF (178 pages), reports 01, 02, 03, 04, 05, 07; 55 report 01 jurisdictions.')
    print('PASS: 2024 coverage, run date, ZIP3 leading zero, quarterly gram headings and absence of buprenorphine.')
    print('PASS: 2000–2025 labeled link inventory and advertised sizes for 2016–2025.')
    print('PASS: no original incidental values or configured secret patterns in the publishable files or extracted PDF text.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('extractor', type=Path)
    parser.add_argument('quarantine', type=Path)
    arguments = parser.parse_args()
    validate(arguments.extractor, arguments.quarantine)
