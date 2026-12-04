"""Validate the supplied Q-011 documents and compare them with saved CDC evidence."""

import hashlib
import json
from datetime import datetime
from importlib import import_module
from pathlib import Path
from urllib.parse import urljoin

validate_q011 = import_module(
    "access_test.row_14.research_20261203T022819Z-35c5d659_76f17483a0d7.validate_q011"
)

MANIFEST = Path('manual/packages/cdc-browser-20261203/observation_manifest.json')
REVIEW = Path('manual/packages/cdc-browser-20261203/BROWSER_REVIEW.md')
CHECKSUMS = Path('manual/packages/cdc-browser-20261203/SHA256SUMS.txt')
ROW_NOTES = Path('access_test/row_14/q011_browser_20261203/notes.md')
ROW_DOCUMENTS = (MANIFEST, REVIEW, ROW_NOTES)
LIVE = 'https://www.cdc.gov/overdose-prevention/data-research/facts-stats/opioid-dispensing-rate-maps.html'
ARCHIVE_BASE = 'https://archive.cdc.gov/www_cdc_gov/drugoverdose/rxrate-maps/'
POLICY = 'https://www.cdc.gov/other/agencymaterials.html'
METHOD_PATH = '/drugoverdose/rxrate-maps/index.html'
POLICY_EXCERPT = Path('access_test/row_14/evidence/notice-rights.txt')
DATE_FORMAT = '%Y-%m-%d'
SOURCE_NOTICE = 'Source for all dispensing data: IQVIA Xponent 2019–2024.'
CHANGE_NOTICE = ('Starting in 2019, prescriptions were based on the location of the '
                 'prescriber, rather than the location of the pharmacy.')
POLICY_CLAUSE = 'You may not change the substantive content of the materials'
FREE_NOTICE = 'You must state that the material is otherwise available on the agency website for no charge.'
ARCHIVE_TITLE = 'Centers for Disease Control and Prevention'
ARCHIVE_CENTER = 'National Center for Injury Prevention and Control'
ADJACENT_YEARS = (2017, 2019)


def verify_documents():
    """Check the three Q-011 documentation files against the supplied checksum list."""
    declared_hashes = {}
    for line in CHECKSUMS.read_text(encoding='utf-8').splitlines():
        checksum, name = line.split(maxsplit=1)
        path = Path(name) if Path(name).parent != Path(".") else CHECKSUMS.parent / name
        assert path not in declared_hashes, path
        declared_hashes[path] = checksum
    for path in ROW_DOCUMENTS:
        content = path.read_bytes()
        checksum = hashlib.sha256(content).hexdigest()
        assert checksum == declared_hashes[path], path
        assert len(content) <= validate_q011.LIMIT, path
        print(f'{path}: {len(content):,} bytes, SHA-256 {checksum} (matches)')


def verify_browser_observations():
    """Check exact Q-011 metadata and note consistency, not the absent browser response bytes."""
    manifest = json.loads(MANIFEST.read_bytes())
    notes = ROW_NOTES.read_text(encoding='utf-8')
    review = REVIEW.read_text(encoding='utf-8')
    selected = {}
    for page in manifest['pages']:
        if page.get('question') != 'Q-011' and 'Q-011' not in page.get('questions', []):
            continue
        key = page['key']
        assert key not in selected, key
        selected[key] = page
        observation_time = page['observed_at_utc']
        parsed_time = datetime.fromisoformat(observation_time.replace('Z', '+00:00'))
        assert parsed_time.utcoffset().total_seconds() == 0
        assert observation_time in notes or observation_time in review, key
        assert page['url'] in notes or page['url'] in review, key
    assert len(selected) == 4
    live = selected['current_county_opioid']
    assert live['url'] == LIVE and live['archive_copy'] is False
    assert live['page_updated'] == '2026-08-11' and live['year_choices'] == list(range(2024, 2018, -1))
    assert live['export_button_present'] is True and live['export_button_clicked'] is False
    assert live['export_file_url'] is None and SOURCE_NOTICE in notes
    assert manifest['numerical_export_test'] == 'not_performed'
    archived_2018 = selected['archived_county_2018']
    assert archived_2018['url'] == urljoin(ARCHIVE_BASE, 'county2018.html')
    assert archived_2018['archive_copy'] is True and archived_2018['archive_capture_time'] is None
    assert archived_2018['historical_last_reviewed'] == '2020-12-07'
    assert archived_2018['export_file_url'] is None
    archived_2019 = selected['archived_county_2019']
    assert archived_2019['url'] == urljoin(ARCHIVE_BASE, 'county2019.html')
    assert archived_2019['archive_copy'] is True and archived_2019['archive_capture_time'] is None
    assert archived_2019['historical_last_reviewed'] == '2021-09-17'
    assert (archived_2019['title_year'], archived_2019['table_caption_year']) == (2019, 2018)
    assert archived_2019['year_conflict_resolved'] is False
    assert archived_2019['geography_change_year'] == 2019
    assert archived_2019['geography_before'] == 'pharmacy location'
    assert archived_2019['geography_after'] == 'prescriber location'
    assert CHANGE_NOTICE in notes
    policy = selected['cdc_agency_materials']
    assert policy['url'] == POLICY and policy['page_last_reviewed'] == '2026-10-28'
    assert POLICY_CLAUSE in review
    excerpt = POLICY_EXCERPT.read_text(encoding='utf-8')
    assert POLICY_CLAUSE in excerpt and FREE_NOTICE in excerpt
    method_url = urljoin(archived_2018['url'], METHOD_PATH)
    failure = next(entry for entry in manifest['retrieval_failures'] if entry['url'] == method_url)
    assert method_url in notes and method_url in review
    assert failure['http_status'] is None and failure['exact_attempt_timestamp'] is None
    assert failure['browser_overview_reviewed'] is False
    print('Four Q-011 observations agree with the supplied Markdown notes and manifest.')
    print('Current export was not activated; 2019 title/caption conflict remains unresolved.')
    print('CDC substantive-content clause agrees with the saved CDC Search excerpt.')
    print('Methods retrieval has no recorded HTTP status or exact attempt time.')
    return archived_2018


def compare_2018(archived_2018):
    """Verify the independent downloaded archive and cross-check its browser metadata."""
    validate_q011.main()
    evidence_directory = validate_q011.ARTIFACTS
    receipt = json.loads((evidence_directory / 'requests/archive-2018-get.json').read_bytes())
    assert receipt['address'] == archived_2018['url']
    source = Path(receipt['body_path']).read_text(encoding='utf-8')
    last_review = datetime.strptime(archived_2018['historical_last_reviewed'], DATE_FORMAT)
    review_text = f'{last_review:%B} {last_review.day}, {last_review.year}'
    assert f'<span id="last-reviewed-date">{review_text}</span>' in source
    assert ARCHIVE_TITLE in source and ARCHIVE_CENTER in source
    assert f'href="{METHOD_PATH}"' in source
    notes = ROW_NOTES.read_text(encoding='utf-8')
    for year in ADJACENT_YEARS:
        adjacent_path = f'/drugoverdose/rxrate-maps/county{year}.html'
        assert f'href="{adjacent_path}"' in source
        assert urljoin(ARCHIVE_BASE, f'county{year}.html') in notes
    print('2018 archive address, review date, source credit, methods link and adjacent years corroborated.')
    print('No request or comparison of archived 2019 numerical values was performed.')


def main():
    """Run all offline checks from the repository root."""
    verify_documents()
    archived_2018 = verify_browser_observations()
    compare_2018(archived_2018)


if __name__ == '__main__':
    main()
