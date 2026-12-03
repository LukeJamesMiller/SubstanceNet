"""Check historical follow-up receipts, evidence integrity and edition findings."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import stat

from probe import EVIDENCE, MAX_BYTES, QUARANTINE, USER_AGENT, credential_spans, digest

ROOT = Path(__file__).resolve().parent
OLDER = ROOT.parent / 'research_20261203T022819Z-35c5d659_f03954fab8a2' / 'evidence'
MASK = b'[REDACTED WEBSITE CREDENTIAL]'


def check_receipts(verify_quarantine):
    """Check all receipts, including the mapping to any sanitized response."""
    receipts = {}
    public_files = set()
    redaction_count = 0
    if verify_quarantine:
        assert stat.S_IMODE(QUARANTINE.stat().st_mode) == 0o700
    for receipt in sorted(EVIDENCE.glob('*.json')):
        reply = json.loads(receipt.read_bytes())
        receipts[receipt.stem] = reply
        assert reply['address'].startswith('https://')
        assert datetime.fromisoformat(reply['utc']).utcoffset() is not None
        assert reply['user_agent'] == USER_AGENT
        assert reply['method'] in {'GET', 'HEAD'}
        assert 100 <= reply['status'] <= 599
        if reply['method'] == 'HEAD':
            assert 'saved' not in reply
            continue
        public_files.add(reply['saved'])
        public = (EVIDENCE / reply['saved']).read_bytes()
        assert len(public) == reply['bytes'] <= MAX_BYTES
        assert digest(public) == reply['sha256']
        if 'content-length' in reply:
            assert int(reply['content-length']) == reply['original_bytes']
        if not reply.get('redactions'):
            assert reply['sha256'] == reply['original_sha256']
            assert reply['bytes'] == reply['original_bytes']
            continue
        assert reply['saved'].endswith('.sanitized')
        assert public.count(MASK) == reply['redactions']
        redaction_count += reply['redactions']
        if verify_quarantine:
            private = QUARANTINE / receipt.stem
            assert stat.S_IMODE(private.stat().st_mode) == 0o600
            original = private.read_bytes()
            assert digest(original) == reply['original_sha256']
            assert len(original) == reply['original_bytes']
            spans = credential_spans(original)
            assert len(spans) == reply['redactions']
            for start, stop in spans:
                original = original[:start] + MASK + original[stop:]
            assert original == public
    assert public_files == {item.name for item in EVIDENCE.iterdir() if item.suffix != '.json'}
    assert len(receipts) == 24 and len(public_files) == 22 and redaction_count == 2
    return receipts


def check_findings(receipts, report_text):
    """Check date evidence, waiver counts and PDF marker and definition details."""
    press2016 = (EVIDENCE / 'press-2016-176.html').read_bytes()
    assert b'issued on November 17, 2016.' in press2016
    assert b'2016 Annual Homeless Assessment Report to Congress' in press2016
    assert b'During one night in late January of 2016' in press2016
    assert receipts['landing-2016.html']['address'].encode() in press2016
    for name in ('pit-2016-head.json', 'ahar-2016.pdf.json'):
        old = json.loads((OLDER / name).read_bytes())
        assert old['status'] == 301
        assert old['location'] == receipts['landing-2016.html']['address']
    assert receipts['landing-2016.html']['status'] == 404
    assert receipts['roster-selector.html']['status'] == 404
    press2017 = (EVIDENCE / 'press-2017-109.html').read_bytes()
    assert b'issued on December 6, 2017.' in press2017
    assert b'2017 Annual Homeless Assessment Report' in press2017
    press2021 = (EVIDENCE / 'press-2022-022.html').read_bytes()
    assert b'February 4, 2022' in press2021 and b'today released its 2021' in press2021
    assert b'138 communities, 36 percent of all communities' in press2021
    assert b'additional 72 communities conducted a partial count' in press2021
    assert b'waived the requirement for communities to conduct the count of unsheltered homelessness in 2021' in press2021
    report = report_text.read_bytes()
    assert b'DC-500 District of Columbia CoC' in report and b'Point-in Time Date: 1/27/2021' in report
    assert re.search(rb'Total Homeless Persons\s+3,352\s+1,078\s+681\s+5,111', report)
    assert re.search('Households without children¹\\s+2,541\\s+643\\s+—\\s+—', report.decode())
    assert b'Safe Haven programs are included in the Transitional Housing category.' in report
    assert b'unsheltered and total homeless counts reported here may be missing data.' in report
    assert not credential_spans(report)


def scan_public_evidence():
    """Scan publishable evidence, receipts and the report without printing matches."""
    paths = sorted(EVIDENCE.iterdir())
    paths.append(ROOT / 'supplement.md')
    for path in paths:
        assert not credential_spans(path.read_bytes()), path.name


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('decoded_pdf', type=Path)
    parser.add_argument('--verify-quarantine', action='store_true')
    arguments = parser.parse_args()
    checked_receipts = check_receipts(arguments.verify_quarantine)
    check_findings(checked_receipts, arguments.decoded_pdf)
    scan_public_evidence()
    print('Passed: 24 receipts, 22 saved responses within 10 MB, 2 redactions, and edition facts.')
    print('No credential-pattern matches in public evidence, supplement or decoded PDF.')
    if arguments.verify_quarantine:
        print('Verified both original hashes, both replacements, and account-only permissions.')
