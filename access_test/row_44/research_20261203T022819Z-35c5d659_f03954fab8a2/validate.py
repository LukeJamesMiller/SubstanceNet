"""Check row 44 evidence, local references, and numerical validation outputs."""

import argparse
import json
from pathlib import Path
import re

from probe import EVIDENCE, MAX_BYTES, QUARANTINE, USER_AGENT, credential_spans, digest

ROOT = Path(__file__).resolve().parent
RECORD = ROOT / 'record.md'
FIELDS = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files', 'Terms result',
    'Automated access', 'Attribution wording', 'Test fetch', 'Native geography', 'Area covered',
    'Native time step', 'First and last period', 'Collection period held', 'Release schedule',
    'Revisions', 'History kept', 'Suppression', 'Definition breaks', 'Size', 'Rate limits',
    'Needs from Luke', 'Result',
)
YEAR_RANGE = range(2017, 2026)
EXPECTED_REPORT_BYTES = 1_084_181
EXPECTED_REQUEST_COUNT = 24


def read_sidecars():
    """Check provenance and verify all retained originals and sanitized copies."""
    entries = {}
    bodies = set()
    for path in EVIDENCE.glob('*.json'):
        entry = json.loads(path.read_bytes())
        if not {'address', 'utc', 'method'}.issubset(entry):
            continue
        entries[path.name] = entry
        assert entry['address'].startswith('https://') and entry['utc'].startswith('2026-12-03')
        assert entry['user_agent'] == USER_AGENT
        assert entry['method'] in ('GET', 'HEAD') and entry['status'] in (200, 202, 301, 403, 404)
        if entry['method'] == 'HEAD':
            assert 'saved' not in entry
        else:
            body_path = EVIDENCE / entry['saved']
            bodies.add(body_path)
            body = body_path.read_bytes()
            assert len(body) == entry['bytes'] <= MAX_BYTES
            assert entry['sha256'] == digest(body)
            if not entry.get('redactions'):
                assert entry['original_sha256'] == entry['sha256']
                assert entry['original_bytes'] == entry['bytes']
            else:
                assert body_path.name.endswith('.sanitized') and entry['redactions'] == 1
                assert entry['original_sha256'] != entry['sha256']
    assert len(entries) == EXPECTED_REQUEST_COUNT
    assert set(EVIDENCE.iterdir()) == bodies | {EVIDENCE / key for key in entries}
    print(f'{len(entries)} new requests; {len(bodies)} retained response bodies validated.')
    return entries


def check_record():
    """Validate the 24 fields, citation syntax and reused evidence sidecars."""
    record = RECORD.read_text()
    table_text = record.split('\n## Annual report route\n')[0]
    fields = re.findall(r'^\| ([^|]+?) \| (.+) \|$', table_text, flags=re.M)
    assert tuple(field for field, _finding in fields)[1:] == FIELDS
    for field, finding in fields[1:]:
        assert finding.strip() and '[' in finding, field
    local_links = set(re.findall(r'\]\(([^) ]+)\)', record))
    reused = set()
    for link in local_links:
        if link.startswith('#'):
            assert re.search(r'^## ' + re.escape(link[1:].replace('-', ' ')) + r'$', record, flags=re.M | re.I)
        elif not link.startswith('https://'):
            path = ROOT / link
            assert path.is_file(), link
            if link.startswith('../../') and link.endswith('.json'):
                entry = json.loads(path.read_bytes())
                if 'address' not in entry:
                    assert (path.parent / f'{path.name}.json').is_file()
                    continue
                assert entry['address'].startswith('https://') and entry['utc']
                assert re.fullmatch(r'[a-f0-9]{64}', entry['sha256'])
                if entry.get('body_saved') is not False:
                    body_path = path.parent / entry.get('saved', path.name.removesuffix('.json'))
                    body = body_path.read_bytes()
                    assert digest(body) == entry['sha256'] and len(body) == entry['bytes'] <= MAX_BYTES
                reused.add(path)
    references = set(re.findall(r'^\[([^\]]+)\]: https://', record, flags=re.M))
    assert set(re.findall(r'\]\[([^\]]+)\]', record)) <= references
    assert 'Q-006 is limited to the ZIP Code Crosswalk' in record
    print(f'{len(FIELDS)} named fields, nonempty findings, local links, citation labels and {len(reused)} reused provenance records checked.')


def check_reports(entries, report_text, methodology_text):
    """Validate observations, report headers and parsed guide snippets."""
    sizes = []
    for year in YEAR_RANGE:
        entry = entries[f'dc-{year}-report-head.json']
        assert entry['status'] == 200 and entry['content-type'] == 'application/pdf'
        assert entry['address'].endswith(f'/CoC_PopSub_CoC_DC-500-{year}_DC_{year}.pdf')
        sizes.append(int(entry['content-length']))
    assert sum(sizes) == EXPECTED_REPORT_BYTES and max(sizes) == 194_857
    report = entries['dc-2025-report.pdf.json']
    assert report['status'] == 200 and report['bytes'] == sizes[-1]
    assert report_text.count('\f') == 3 and 'DC-500 District of Columbia CoC' in report_text
    assert 'Point-in Time Date: 1/29/2025' in report_text
    assert re.search(r'Total Homeless Persons\s+3,275\s+1,065\s+798\s+5,138', report_text)
    assert re.search(r'Parenting Youth Under 18\s+0\s+0\s+0\s+0', report_text)
    assert 'Safe Haven programs are included in the Emergency Shelter category.' in report_text
    assert methodology_text.count('\f') == 79 and 'September 2014' in methodology_text
    assert 'at least biennially, a PIT count' in methodology_text
    assert 'The sheltered and unsheltered PIT counts must be conducted during the last 10 days' in methodology_text
    print('Nine annual headers and sizes; three report pages and published totals, date, zero and footnote; 79 methodology pages and stated requirements checked.')


def scan_artifacts(entries, texts, verify_quarantine):
    """Scan public artifacts and, when available, compare against exact quarantined spans."""
    private_values = []
    if verify_quarantine:
        for entry in entries.values():
            if not entry.get('redactions'):
                continue
            path = QUARANTINE / entry['saved'].removesuffix('.sanitized')
            original = path.read_bytes()
            assert mode_without_owner(path) == mode_without_owner(QUARANTINE) == 0
            assert digest(original) == entry['original_sha256'] and len(original) == entry['original_bytes']
            spans = credential_spans(original)
            assert len(spans) == entry['redactions']
            for start, stop in spans:
                private_values.append(original[start:stop])
    for path in ROOT.rglob('*'):
        if path.is_file():
            body = path.read_bytes()
            assert not credential_spans(body), str(path)
            assert not any(token in body for token in private_values), str(path)
    for text in texts:
        encoded = text.encode()
        assert not credential_spans(encoded)
        assert not any(token in encoded for token in private_values)
    print(f'Public artifacts and decoded PDF text: zero credential matches. Privately verified {len(private_values)} redactions.')


def mode_without_owner(path):
    """Return group and other permission bits."""
    return path.stat().st_mode & 0o077


def main():
    """Run all row-specific validation against the local PDF text extraction."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report_text', type=Path)
    parser.add_argument('methodology_text', type=Path)
    parser.add_argument('--verify-quarantine', action='store_true')
    arguments = parser.parse_args()
    entries = read_sidecars()
    check_record()
    report_text = arguments.report_text.read_text()
    methodology_text = arguments.methodology_text.read_text()
    check_reports(entries, report_text, methodology_text)
    scan_artifacts(entries, (report_text, methodology_text), arguments.verify_quarantine)


if __name__ == '__main__':
    main()
