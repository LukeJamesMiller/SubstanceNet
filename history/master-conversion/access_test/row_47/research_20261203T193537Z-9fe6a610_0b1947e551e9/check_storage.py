"""Recalculate Row 47 storage options using retained local evidence only."""

from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urljoin

PRIOR_EVIDENCE = Path(__file__).resolve().parent.parent / (
    'research_20261203T022819Z-35c5d659_7d56790aca18/evidence'
)
CHECKED_BODIES = (
    'inventory', 'old-directory', 'summary', 'table2024', 'five-directory',
    'sample', 'historic', 'calendar', 'pandemic', 'latest', 'table2025', 'schedule',
)
TABLE_ENTRY = re.compile(
    r'href="(acsdt5y2024-([bc][0-9]{5,6}[a-z]*)\.dat)".*?'
    r'<td align="right">\s*([\d.]+)([KMG]?)\s*</td>', re.IGNORECASE,
)
COUNTY_ID = re.compile(rb'0500000US[0-9]{5}')
DISPLAY_MULTIPLIERS = {'': 1, 'K': 1024, 'M': 1024**2, 'G': 1024**3}
TABLE_SHORTLIST = ('B01001', 'B15003', 'B25003', 'B08301', 'B21001', 'B18101')
AUXILIARY_NAMES = ('Geos20245YR.txt', 'ACS20245YR_Table_Shells.txt')
GIT_BLOB_LIMIT = 100 * 1024**2
GIT_PART_BYTES = 90 * 1024**2
RELEASE_PART_BYTES = 1_900_000_000
RELEASE_ASSET_LIMIT = 1000
COMPARISON_EDITION_COUNT = 9


def read_evidence(stem):
    """Verify the exact size and hash of a retained source response."""
    receipt = json.loads((PRIOR_EVIDENCE / f'{stem}.json').read_text())
    assert receipt['method'] == 'GET' and receipt['status'] == 200
    assert receipt['request'].startswith('https://') and receipt['retrieved_utc']
    body = (PRIOR_EVIDENCE / receipt['body']).read_bytes()
    assert len(body) == receipt['bytes'] <= 10_000_000
    assert sha256(body).hexdigest() == receipt['sha256']
    return receipt, body


def check_release_evidence(bodies):
    """Check the listed vintages, dates and delivery-format claims used in the supplement."""
    for vintage in range(2015, 2025):
        assert f'href="{vintage}/"'.encode() in bodies['inventory'][1]
    for subdirectory in ('data/', 'documentation/'):
        assert f'href="{subdirectory}"'.encode() in bodies['old-directory'][1]
    assert b'Posted December 8, 2016' in bodies['historic'][1]
    assert b'March 17, 2022' in bodies['pandemic'][1]
    assert b'January 29, 2026' in bodies['latest'][1]
    assert b'2018-2020: Select the Prototype folder' in bodies['summary'][1]
    assert b'from 2005 to 2017 only had the sequence-based format' in bodies['summary'][1]
    assert b'only format available starting with the 2022 data release' in bodies['summary'][1]
    assert b'id="tbd-2"' in bodies['schedule'][1] and b'id="5yr-data"' in bodies['schedule'][1]
    auxiliary_urls = {}
    for filename in AUXILIARY_NAMES:
        pattern = rb'href="(https://[^"\s]*/' + re.escape(filename.encode()) + rb')"'
        match = re.search(pattern, bodies['table2024'][1])
        assert match is not None
        auxiliary_urls[filename] = match[1].decode()
    return auxiliary_urls


def directory_totals(receipt, listing):
    """Parse each Detailed Table listing and retain the display text with its URL."""
    text = listing.decode('iso-8859-1')
    tables = {}
    for filename, table_id, number, suffix in TABLE_ENTRY.findall(text):
        assert table_id not in tables
        tables[table_id] = {
            'display_size': number + suffix,
            'estimated_bytes': int(Decimal(number) * DISPLAY_MULTIPLIERS[suffix]),
            'url': urljoin(receipt['request'], filename),
        }
    assert len(tables) == text.count('.dat"') == 1198
    ranked = sorted(tables.values(), key=lambda row: row['estimated_bytes'], reverse=True)
    total_bytes = sum(row['estimated_bytes'] for row in ranked)
    assert ranked[0]['estimated_bytes'] == 374 * 1024**2
    assert total_bytes > 48_000_000_000
    shortlist = {name: tables[name.lower()] for name in TABLE_SHORTLIST}
    return {
        'listing_url': receipt['request'],
        'files': len(tables),
        'estimated_bytes': total_bytes,
        'display_above_100_mib': sum(row['estimated_bytes'] > GIT_BLOB_LIMIT for row in ranked),
        'display_at_100_mib': sum(row['estimated_bytes'] == GIT_BLOB_LIMIT for row in ranked),
        'largest_listed': ranked[0],
        'shortlist': shortlist,
        'shortlist_estimated_bytes': sum(row['estimated_bytes'] for row in shortlist.values()),
    }


def sample_filter(receipt, sample):
    """Measure a hypothetical county-only row filter without saving filtered data."""
    header, *rows = sample.splitlines(keepends=True)
    assert header.startswith(b'GEO_ID|') and header.count(b'|') == 14
    retained_bytes = len(header)
    county_ids = set()
    jurisdictions = Counter()
    for row in rows:
        identifier = row.split(b'|', 1)[0]
        if COUNTY_ID.fullmatch(identifier):
            assert identifier not in county_ids
            county_ids.add(identifier)
            jurisdictions[identifier[9:11].decode()] += 1
            retained_bytes += len(row)
    assert len(rows) == 28462 and len(county_ids) == 3199
    assert len(jurisdictions) == 52 and jurisdictions['72'] == 78
    return {
        'url': receipt['request'],
        'bytes': len(sample),
        'rows': len(rows),
        'retained_county_rows': len(county_ids),
        'omitted_noncounty_rows': len(rows) - len(county_ids),
        'retained_county_raw_bytes_including_header': retained_bytes,
        'omitted_raw_bytes': len(sample) - retained_bytes,
    }


def part_sizes(total_bytes, max_part_bytes):
    """Plan consecutive fixed-maximum-size parts without padding or dropped bytes."""
    full_parts, remainder = divmod(total_bytes, max_part_bytes)
    sizes = [max_part_bytes] * full_parts
    if remainder:
        sizes.append(remainder)
    assert sum(sizes) == total_bytes
    return sizes


def check_archive(directory_url):
    """Check the original HEAD and compute lossless plans without archive contents."""
    receipt = json.loads((PRIOR_EVIDENCE / 'archive.json').read_text())
    assert receipt['method'] == 'HEAD' and receipt['status'] == 200 and receipt['retrieved_utc']
    assert receipt['request'] == urljoin(directory_url, '5YRData.zip')
    assert all(receipt[key] is None for key in ('bytes', 'sha256', 'body'))
    assert receipt['headers']['Content-Type'] == 'application/zip'
    archive_bytes = int(receipt['headers']['Content-Length'])
    assert archive_bytes == 12_370_801_169
    git_parts = part_sizes(archive_bytes, GIT_PART_BYTES)
    release_parts = part_sizes(archive_bytes, RELEASE_PART_BYTES)
    assert len(git_parts) == 132 and max(git_parts) < GIT_BLOB_LIMIT
    assert len(release_parts) == 7 and max(release_parts) < 2 * 1024**3
    assert len(release_parts) < RELEASE_ASSET_LIMIT
    return {
        'url': receipt['request'],
        'advertised_bytes': archive_bytes,
        'comparison_nine_editions_at_this_size_only_bytes': archive_bytes * COMPARISON_EDITION_COUNT,
        'git_part_bytes': GIT_PART_BYTES,
        'git_part_count': len(git_parts),
        'git_last_part_bytes': git_parts[-1],
        'release_part_bytes': RELEASE_PART_BYTES,
        'release_part_count': len(release_parts),
        'release_last_part_bytes': release_parts[-1],
    }


def check_synthetic_reassembly():
    """Verify the lossless part arithmetic on synthetic bytes; do not touch source bytes."""
    source = bytes(range(256)) * 13
    parts = []
    offset = 0
    for size in part_sizes(len(source), 101):
        parts.append(source[offset:offset + size])
        offset += size
    assert len(parts) == 33 and len(parts[-1]) == 96
    assert sha256(b''.join(parts)).digest() == sha256(source).digest()
    assert sha256(b''.join(reversed(parts))).digest() != sha256(source).digest()


def main():
    """Print repeatable check results from the previously captured records."""
    bodies = {stem: read_evidence(stem) for stem in CHECKED_BODIES}
    auxiliary_urls = check_release_evidence(bodies)
    directory = directory_totals(*bodies['five-directory'])
    sample = sample_filter(*bodies['sample'])
    archive = check_archive(directory['listing_url'])
    check_synthetic_reassembly()
    print(json.dumps({
        'validated_body_count': len(bodies),
        'validated_archive_head_count': 1,
        'new_network_requests': 0,
        'auxiliary_urls_unmeasured': auxiliary_urls,
        'loose_tables': directory,
        'test_table': sample,
        'national_zip': archive,
        'synthetic_reassembly_and_wrong_order_detection': 'passed',
    }, indent=2))


if __name__ == '__main__':
    main()
