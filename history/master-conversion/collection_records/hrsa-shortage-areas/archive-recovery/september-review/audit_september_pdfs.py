"""Audit the original PDFs and text extracts, without assigning an observation date."""
import argparse
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from pypdf import PdfReader, __version__

DIRECTORY = Path('september-2024')
OUTPUT = Path('september-2024-audit.json')
PAGES = {'primary-care': 276, 'mental-health': 285}
LABELS = {'primary-care': 'PRIMARY CARE', 'mental-health': 'MENTAL HEALTH'}
TYPES = ('Facility', 'Population Group', 'Geographic Area')
COVERAGE_HEADING = 'County and County Equivalent Listing'
DATE_PATTERN = re.compile(r'\b(?:as\s+of|effective\s+date|report(?:ing)?\s+date|April\s+15|20\d{2}|\d{1,2}/\d{1,2}/\d{2,4})\b', re.IGNORECASE)
MARKER_PATTERN = re.compile(r'[†‡*�]|withdraw|\bsuppress', re.IGNORECASE)
APPARENT_ABSENCE = 'No Health Professional Service Areas (HPSAs) available for the County and County Equivalent Listing.'


def collect_bookmarks(outline):
    """Read all bookmark labels without treating designation numbers as dates."""
    for item in outline:
        if isinstance(item, list):
            yield from collect_bookmarks(item)
        elif hasattr(item, 'title'):
            yield item.title


def audit(discipline, reuse_extracts):
    """Verify the receipt and inspect every page in plain and layout text modes."""
    directory = DIRECTORY / discipline
    receipt = json.loads((directory / 'receipt.json').read_text())
    original = directory / receipt['local_response_file']
    payload = original.read_bytes()
    assert receipt['http_status'] == 200 and receipt['verified_publisher_pdf']
    assert hashlib.sha256(payload).hexdigest() == receipt['sha256']
    assert len(payload) == receipt['file_bytes'] == int(receipt['headers']['x-archive-orig-content-length'])
    assert base64.b32encode(hashlib.sha1(payload).digest()).decode() == receipt['index_entry']['digest']
    assert receipt['detected_mapbox_secret_pattern_count'] == 0
    pdf = PdfReader(original, strict=True)
    assert len(pdf.pages) == PAGES[discipline]
    paths = {mode: directory / filename for mode, filename in (('plain', 'pages-text.txt'), ('layout', 'pages-layout.txt'))}
    for mode, path in paths.items():
        if not reuse_extracts:
            with path.open('w') as output:
                for page in pdf.pages:
                    output.write(page.extract_text(extraction_mode=mode) + '\n\f\n')
    texts = {mode: path.read_text() for mode, path in paths.items()}
    lines = []
    for text in texts.values():
        sections = text.split('\n\f\n')
        assert sections[-1] == '' and len(sections) - 1 == PAGES[discipline]
        assert all(section.strip() for section in sections[:-1])
        lines.append([line.strip() for line in text.splitlines() if line.strip()])
    plain_lines, layout_lines = lines
    jurisdiction_prefix = LABELS[discipline] + ': '
    jurisdictions = [line.removeprefix(jurisdiction_prefix) for line in plain_lines if line.startswith(jurisdiction_prefix)]
    assert len(jurisdictions) == len(set(jurisdictions)) == plain_lines.count(COVERAGE_HEADING) == 60
    assert jurisdictions[0] == 'Alabama' and jurisdictions[-1] == 'U.S. Virgin Islands'
    designation_counts = Counter()
    for line in plain_lines:
        designation = line.partition(':')[0]
        if designation in TYPES and line.startswith(designation + ':'):
            designation_counts[designation] += 1
    assert set(designation_counts) == set(TYPES)
    assert all(page.rotation == 0 and tuple(page.mediabox) == (0, 0, 612, 792) for page in pdf.pages)
    image_pages = sum(bool(page.images) for page in pdf.pages)
    annotations = sum(bool(page.get('/Annots')) for page in pdf.pages)
    absence_count = ' '.join(plain_lines).count(APPARENT_ABSENCE)
    assert absence_count == 1 and image_pages == annotations == 0
    return {
        'publisher_pdf': str(original), 'sha256': receipt['sha256'], 'pdf_pages': len(pdf.pages),
        'page_dimensions_points': [612, 792], 'page_rotation': 0,
        'title': pdf.metadata.title, 'pdf_creation_metadata': pdf.metadata.creation_date_raw,
        'pdf_modification_metadata': pdf.metadata.modification_date_raw,
        'bookmark_labels': list(collect_bookmarks(pdf.outline)),
        'jurisdiction_headings': jurisdictions, 'designation_label_occurrences': dict(designation_counts),
        'pages_with_images': image_pages, 'pages_with_annotations': annotations,
        'date_candidate_lines_by_text_mode': {'plain': [line for line in plain_lines if DATE_PATTERN.search(line)],
                                              'layout': [line for line in layout_lines if DATE_PATTERN.search(line)]},
        'marker_candidate_lines_in_plain': [line for line in plain_lines if MARKER_PATTERN.search(line)],
        'explicit_no_listing_notice': {'jurisdiction': 'U.S. Minor Islands', 'text': APPARENT_ABSENCE, 'occurrences': absence_count},
        'verified_observation_as_of': None,
    }


def main():
    """Emit an audit, not a snapshot registration or a parsed dataset."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse-extracts', action='store_true', help='Analyze text extracted previously from these same originals')
    args = parser.parse_args()
    assert __version__ == '5.9.0'
    results = {discipline: audit(discipline, args.reuse_extracts) for discipline in PAGES}
    OUTPUT.write_text(json.dumps({'pypdf': __version__, 'results': results}, indent=2) + '\n')
    for discipline, result in results.items():
        print(discipline, result['pdf_pages'], len(result['jurisdiction_headings']), result['designation_label_occurrences'], result['date_candidate_lines_by_text_mode'])


if __name__ == '__main__':
    main()
