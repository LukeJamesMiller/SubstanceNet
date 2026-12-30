"""Check Luke's second MIT Election Lab handoff against the saved deposit metadata."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
METADATA = ROOT.parent / 'research_20261203T022819Z-35c5d659_7c8699b13d42/evidence/dv-versions.body'
ORIGINAL = ROOT.parents[2] / 'manual/row_51/countypres_2000-2024.tab'
COLUMNS = 'year state state_po county_name county_fips office candidate party candidatevotes totalvotes version mode'.split()


def verify():
    """Identify the depositor original, then count raw election rows and source markers."""
    release, = [entry for entry in json.loads(METADATA.read_bytes())['data'] if entry['versionNumber'] == 17]
    metadata, = [item['dataFile'] for item in release['files'] if item['dataFile']['id'] == 13256842]
    body = ORIGINAL.read_bytes()
    assert metadata['originalFileSize'] == len(body) <= 10_000_000
    assert metadata['originalFileName'] == ORIGINAL.name and metadata['originalFileFormat'] == 'text/tsv'
    assert metadata['checksum'] == {'type': 'MD5', 'value': hashlib.md5(body).hexdigest()}
    counts = Counter()
    with ORIGINAL.open(newline='', encoding='utf-8') as stream:
        reader = csv.DictReader(stream, delimiter='\t')
        assert reader.fieldnames == COLUMNS
        for record in reader:
            assert len(record) == len(COLUMNS) and None not in record.values()
            counts[record['year']] += 1
    print(len(body), hashlib.sha256(body).hexdigest(), dict(sorted(counts.items())))


if __name__ == '__main__':
    verify()
