"""Verify receipts, the publisher checksum, the OD sample, and listing sizes offline."""
from collections import Counter
import csv
import datetime
from decimal import Decimal
import gzip
import hashlib
import io
import json
import re
from urllib.parse import urlsplit

from probe import POLICY_ROOT, REQUEST_INTERVAL, ROOT, MAX_BYTES, SECRET, USER_AGENT

EVIDENCE = ROOT / 'evidence'
POLICY_FILES = ('census-robots.txt', 'files-robots.txt', 'open-gov.html', 'open-data.html',
                'citation.html', 'policies.html')
OD_ARCHIVES = ('ca', 'dc', 'fl', 'ny', 'pr', 'tx', 'wy')
LISTING_PATTERN = re.compile(r'<a href="(?P<filename>[a-z]{2}_od_(?P<part>main|aux)_'
                             r'(?P<job_type>JT0[0-5])_(?P<year>\d{4})\.csv\.gz)">.*?</a></td>'
                             r'<td[^>]*>(?P<modified>[^<]+)</td><td[^>]*>\s*'
                             r'(?P<size>[\d.]+)(?P<unit>[KMG]?)\s*</td>')
UNITS = {'': 1, 'K': 1024, 'M': 1024**2, 'G': 1024**3}
FIRST_IN_SCOPE = 2017
LAST_IN_SCOPE = 2025
EXPECTED_HEADER = ('w_geocode', 'h_geocode', 'S000', 'SA01', 'SA02', 'SA03', 'SE01',
                   'SE02', 'SE03', 'SI01', 'SI02', 'SI03', 'createdate')
EXPECTED_ROW = ('560019627001000', '080050852001022', '1', '1', '0', '0', '0', '0',
                '1', '0', '0', '1', '20261014')


def read_receipt(label):
    """Read the recorded HTTP outcome for a probe label."""
    return json.loads((EVIDENCE / f'{label}.json').read_text())


def check_receipts():
    """Validate hashes, size limit, timestamps, pacing, and status evidence."""
    saved_bodies = set()
    reply_counts = Counter()
    same_host_times = {}
    receipts = sorted(EVIDENCE.glob('*.json'), key=lambda path: read_receipt(path.stem)['utc'])
    assert len(receipts) == 24
    for path in receipts:
        receipt = read_receipt(path.stem)
        host = urlsplit(receipt['address']).hostname
        retrieval = datetime.datetime.fromisoformat(receipt['utc'])
        assert retrieval.utcoffset() == datetime.timedelta(0)
        assert receipt['user_agent'] == USER_AGENT
        assert not receipt.get('error')
        if host in same_host_times:
            assert (retrieval - same_host_times[host]).total_seconds() >= REQUEST_INTERVAL
        same_host_times[host] = retrieval
        reply_counts[receipt['method'], receipt['status']] += 1
        if receipt['method'] == 'HEAD':
            assert 'saved' not in receipt and int(receipt['headers']['Content-Length']) > MAX_BYTES
        else:
            body = EVIDENCE / receipt['saved']
            saved_bodies.add(body)
            content = body.read_bytes()
            assert len(content) == receipt['bytes'] <= MAX_BYTES
            assert hashlib.sha256(content).hexdigest() == receipt['sha256']
    assert saved_bodies == set(EVIDENCE.glob('*.response'))
    print('Receipt outcomes:', dict(reply_counts))
    print('All 23 body lengths and SHA-256 hashes, 1 HEAD, and same-host probe intervals passed.')
    for filename in POLICY_FILES:
        receipt = json.loads((POLICY_ROOT / (filename + '.json')).read_text())
        content = (POLICY_ROOT / filename).read_bytes()
        assert receipt['address'] and receipt['utc'] and receipt['status'] == 200
        assert receipt['bytes'] == len(content)
        assert receipt['sha256'] == hashlib.sha256(content).hexdigest()
    assert read_receipt('lodes-tech')['utc'] < read_receipt('wy-2024')['utc']
    assert read_receipt('lehd-data')['utc'] < read_receipt('wy-2024')['utc']
    assert read_receipt('lehd-robots')['utc'] < read_receipt('wy-2024')['utc']
    print('Six reused agency evidence hashes and fresh product-document chronology passed.')


def check_data():
    """Verify both hashes and the untouched OD table without writing a derived table."""
    original = (EVIDENCE / 'wy-2024.response').read_bytes()
    decoded = gzip.decompress(original)
    published_hash, published_name = (EVIDENCE / 'wy-2024-checksum.response').read_text().split()
    assert published_name == 'wy_od_aux_JT00_2024.csv'
    assert published_hash == hashlib.sha256(decoded).hexdigest()
    rows = csv.reader(io.StringIO(decoded.decode('ascii'), newline=''))
    assert tuple(next(rows)) == EXPECTED_HEADER
    keys = set()
    home_prefixes = set()
    total_jobs = 0
    for row_number, row in enumerate(rows, start=1):
        if row_number == 1:
            assert tuple(row) == EXPECTED_ROW
        assert len(row) == len(EXPECTED_HEADER)
        workplace, home = row[:2]
        assert len(workplace) == len(home) == 15 and workplace.isdigit() and home.isdigit()
        assert workplace.startswith('56') and not home.startswith('56')
        assert (workplace, home) not in keys
        keys.add((workplace, home))
        home_prefixes.add(home[:2])
        assert all(value.isdigit() for value in row[2:12])
        assert int(row[2]) > 0 and row[-1] == '20261014'
        total_jobs += int(row[2])
    assert (len(keys), len(home_prefixes), total_jobs) == (25_321, 50, 25_945)
    assert not SECRET.search(decoded)
    print(f'Gzip and publisher CSV SHA-256 passed ({len(decoded):,} decoded bytes).')
    print('13 columns; 25,321 unique pairs; 25,945 jobs; 50 residence code prefixes; no blank counts or zero totals.')


def check_inventory():
    """Compute displayed-size sums without requesting the listed data files."""
    all_job_types = Decimal(0)
    all_jobs = Decimal(0)
    for state in OD_ARCHIVES:
        receipt = read_receipt(f'lodes8-{state}-od')
        listing = (EVIDENCE / receipt['saved']).read_text(encoding='latin-1')
        matches = [entry.groupdict() for entry in LISTING_PATTERN.finditer(listing)]
        years = {int(entry['year']) for entry in matches}
        if not years:
            assert state == 'pr' and '_od_' not in listing
            print(f'{state}: no OD archive links in the directory.')
            continue
        scoped = []
        for entry in matches:
            if FIRST_IN_SCOPE <= int(entry['year']) <= LAST_IN_SCOPE:
                scoped.append(entry)
        assert len(scoped) == 96 and len({entry['filename'] for entry in scoped}) == 96
        assert {int(entry['year']) for entry in scoped} == set(range(2017, 2025))
        total = Decimal(0)
        jobs = Decimal(0)
        for entry in scoped:
            size = Decimal(entry['size']) * UNITS[entry['unit']]
            total += size
            if entry['job_type'] == 'JT00':
                jobs += size
        all_job_types += total
        all_jobs += jobs
        print(f'{state}: {min(years)}–{max(years)}; {len(scoped)} in-scope files; displayed sizes '
              f'{total:,.0f} bytes all types, {jobs:,.0f} bytes JT00.')
    print(f'Six jurisdictions, 576 in-scope files: ~{all_job_types:,.0f} bytes all types; ~{all_jobs:,.0f} bytes JT00.')
    print('A 2017–2024 full complement for the 397 documented state-years implies 4,764 OD files overall, including 794 JT00.')


def check_artifacts():
    """Scan the access record, preserved website files, and extracted source text."""
    for path in ROOT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            assert not SECRET.search(path.read_bytes()), path
    record = (ROOT / 'record.md').read_text()
    fields = re.findall(r'^\| ([^|]+?) \| (.+?) \|$', record.split('## Release inventory')[0], re.M)
    assert len(fields) == 25 and fields[0] == ('Field', 'Finding')
    print('24 nonempty access fields and credential-pattern scan passed; no global inventory checks in this worker.')


if __name__ == '__main__':
    check_receipts()
    check_data()
    check_inventory()
    check_artifacts()
