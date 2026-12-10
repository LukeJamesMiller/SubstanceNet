"""Verify row 27 notice and index evidence without requesting archive replays."""
import hashlib
from html import unescape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

REPOSITORY = Path(__file__).resolve().parents[3]
SNAPSHOT = REPOSITORY / 'snapshots/first-2025-12/row_27'
EVIDENCE = Path('evidence')
RESULT = Path('replay-candidates.json')
CANDIDATES = {
    'primary-pdf': ('20240929000210', '20240303095511', '20230925070241', '20211020082441', '20201016162129'),
    'mental-pdf': ('20240929062104', '20240303095514', '20211019232659', '20201016160946'),
    'exact-primary': ('20240929030341',),
    'exact-mental': ('20240927231659',),
}
SUFFIX = {'application/pdf': '.pdf', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': '.xlsx'}


def digest(path):
    """Compute the SHA-256 of a saved original or metadata response."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def review_notices():
    """Verify all saved notice originals and match each stated date in the text."""
    notices = json.loads((SNAPSHOT / 'notice-coverage.json').read_text())
    assert len(notices) == 11
    for notice in notices:
        original = SNAPSHOT / notice['original']
        receipt = json.loads(original.with_suffix('.htm.sidecar.json').read_text())
        assert digest(original) == notice['sha256'] == receipt['sha256']
        assert original.stat().st_size == receipt['file_bytes']
        assert not notice['direct_file_links']
        body = unescape(re.sub(r'<[^>]+>', ' ', original.read_text()))
        assert notice['source_date_text'] in ' '.join(body.split())
        print(notice['listing_as_of'], receipt['source_address'])
    return notices


def review_indexes():
    """Create a deduplicated plan of exact historical HRSA payload targets."""
    plan = []
    for index_name, times in CANDIDATES.items():
        body = EVIDENCE / f'cdx-{index_name}.body'
        receipt = json.loads(body.with_suffix('.json').read_text())
        assert digest(body) == receipt['sha256']
        columns, *records = json.loads(body.read_text())
        for timestamp in times:
            matches = [dict(zip(columns, record, strict=True)) for record in records if record[1] == timestamp]
            record, = matches
            original = urlsplit(record['original'])
            assert original.scheme == 'https' and original.netloc == 'data.hrsa.gov'
            assert original.path.startswith('/DataDownload/FRN/')
            assert record['statuscode'] == '200' and original.path.endswith(SUFFIX[record['mimetype']])
            assert re.fullmatch('[A-Z2-7]{32}', record['digest'])
            assert all(existing['digest'] != record['digest'] for existing in plan)
            record['replay_url'] = f'https://web.archive.org/web/{timestamp}id_/{record["original"]}'
            record['retrieval_state'] = 'not attempted'
            record['verified_observation_as_of'] = None
            plan.append(record)
    return plan


def main():
    """Write candidate metadata and confirm unchanged ODbL terms and notices."""
    review_notices()
    plan = review_indexes()
    RESULT.write_text(json.dumps(plan, indent=2) + '\n')
    assert digest(SNAPSHOT / 'ODbL-1.0.txt') == '607680718977f6f6c9607972afd98f208573f19251315ed1362a8589b51beaf5'
    assert 'Open Database License 1.0' in (SNAPSHOT / 'NOTICE.md').read_text()
    print(f'PASS: 11 GovInfo originals, {len(plan)} distinct indexed historical targets, ODbL text and notice')
    print('NOT RUN: replay payload retrieval, original integrity, internal as-of, native geography')


if __name__ == '__main__':
    main()
