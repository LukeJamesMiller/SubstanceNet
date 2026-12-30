"""Profile the recovered BLS originals in private Drive staging without altering source cells."""
import csv
import hashlib
import io
import json
import zipfile
from collections import Counter

from drive_handoff_transfer import PRIVATE, RECEIPTS, RECORDS

SERIES = 'la.series.txt'
COUNTY = 'la.data.64.County.txt'
ARCHIVE = '2017_qtrly_by_area.zip'
OUTPUT = RECORDS / 'checks' / 'bls-recovered.json'


def original(name):
    """Verify the local original against its transfer receipt before profiling."""
    path, = PRIVATE.glob('*/' + name)
    receipt = json.loads((RECEIPTS / (path.parent.name + '.json')).read_bytes())
    with path.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == receipt['sha256']
    assert path.stat().st_size == receipt['file_bytes']
    return path


def county_profile():
    """Check the monthly cells against the published series keys; retain annual averages separately."""
    with original(SERIES).open(encoding='latin1') as stream:
        rows = csv.reader(stream, delimiter='\t')
        assert next(rows)[0].strip() == 'series_id'
        keys = {row[0].strip() for row in rows}
    years = Counter()
    periods = Counter()
    footnotes = Counter()
    missing_keys = set()
    source_keys = set()
    with original(COUNTY).open(encoding='latin1') as stream:
        assert stream.readline().split() == ['series_id','year','period','value','footnote_codes']
        for line in stream:
            series, year, period, value, note = line.rstrip('\r\n').split('\t')
            series = series.strip()
            assert year.isdigit() and period.startswith('M')
            years[year] += 1
            periods[period] += 1
            footnotes[note.strip()] += 1
            source_keys.add(series)
            if series not in keys:
                missing_keys.add(series)
    return dict(year_counts=years, periods=periods, footnote_codes=footnotes, unique_series=len(source_keys), series_absent_from_dictionary=sorted(missing_keys))


def quarterly_profile():
    """Check every ZIP member CRC and inspect one native county across all quarters and industries."""
    with zipfile.ZipFile(original(ARCHIVE)) as archive:
        assert archive.testzip() is None
        members = [name for name in archive.namelist() if name.endswith('.csv')]
        sample, = [name for name in members if ' 01001 ' in name]
        counts = Counter()
        disclosure = Counter()
        industries = set()
        with archive.open(sample) as stream:
            rows = csv.DictReader(io.TextIOWrapper(stream, encoding='latin1'))
            for row in rows:
                assert None not in row and None not in row.values()
                assert row['year'] == '2017' and row['area_fips'] == '01001'
                counts[row['qtr']] += 1
                disclosure[row['disclosure_code']] += 1
                industries.add(row['industry_code'])
        assert set(counts) == set('1234')
    return dict(csv_members=len(members), sample=sample, sample_quarter_counts=counts, sample_disclosure_codes=disclosure, sample_industries=len(industries))


if __name__ == '__main__':
    OUTPUT.write_text(json.dumps(dict(laus=county_profile(), qcew=quarterly_profile()), indent=2) + '\n')
