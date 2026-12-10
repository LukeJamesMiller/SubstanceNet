"""Verify March captures against repository evidence and profile undated PDFs offline."""
import base64
from collections import Counter
from datetime import timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
from pathlib import Path
import re
from xml.etree import ElementTree

from pypdf import PdfReader, __version__

REPOSITORY = Path(__file__).resolve().parents[4]
RECORD = REPOSITORY / 'collection_records/hrsa-shortage-areas/archive-recovery'
NOTICE = REPOSITORY / 'snapshots/first-2025-12/row_27/2023-28844.htm'
TERMS = RECORD / 'evidence/archive-published-terms-metadata.body'
DIRECTORY = Path('march-2024')
OUTPUT = Path('march-2024-audit.json')
TARGETS = {'primary-care': ('20240303095511', 'PRIMARY CARE'),
           'mental-health': ('20240303095514', 'MENTAL HEALTH')}
EXPECTED_PYPDF = '5.9.0'
LABELS = ('Facility', 'Population Group', 'Geographic Area')
HEADING = 'County and County Equivalent Listing'
NO_LISTING = 'No Health Professional Service Areas (HPSAs) available for the County and County Equivalent Listing.'
DATE_PATTERN = re.compile(r'\b(?:as\s+of|data\s+pull|effective\s+date|report(?:ing)?\s+date|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+\d{1,2}(?:,?\s+\d{4})?|(?:19|20)\d{2}|\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4})\b', re.IGNORECASE)
MARKER_PATTERN = re.compile(r'[†‡*\ufffd]|withdraw|\bsuppress|\bFIPS\b|\bdesignation\s+ID\b|\bstatus\b', re.IGNORECASE)
SECRET_PATTERN = re.compile(rb'\bsk\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+')
XMP_NS = '{http://ns.adobe.com/xap/1.0/}'
PDFX_NS = '{http://ns.adobe.com/pdfx/1.3/}'


def sha256(payload):
    """Return a printable SHA-256 without reserializing source bytes."""
    return hashlib.sha256(payload).hexdigest()


def verified_evidence(path, sidecar):
    """Match the saved source evidence to its recorded provenance."""
    receipt = json.loads(sidecar.read_text())
    payload = path.read_bytes()
    assert receipt['sha256'] == sha256(payload)
    assert receipt.get('file_bytes', receipt.get('bytes')) == len(payload)
    return receipt, payload


def matching_lines(lines, pattern):
    """Report matching page line numbers rather than altering source text."""
    return [{'line': line_number, 'text': line} for line_number, line in enumerate(lines, 1)
            if pattern.search(re.sub(r'\s+', ' ', line))]


def audit_pdf(discipline, timestamp, heading, entry):
    """Verify an exact original and inspect all pages plus embedded document metadata."""
    path = DIRECTORY / discipline
    receipt = json.loads((path / 'receipt.json').read_text())
    original = path / receipt['local_response_file']
    payload = original.read_bytes()
    headers = receipt['headers']
    assert receipt['index_entry'] == entry
    assert receipt['http_status'] == 200 and receipt['final_url'] == entry['replay_url']
    assert receipt['verified_publisher_pdf'] and receipt['pdf_signature_and_eof']
    assert len(payload) == receipt['file_bytes'] == int(headers['x-archive-orig-content-length']) == int(headers['content-length'])
    assert headers['content-type'] == 'application/pdf'
    assert parsedate_to_datetime(headers['memento-datetime']).astimezone(timezone.utc).strftime('%Y%m%d%H%M%S') == timestamp
    assert sha256(payload) == receipt['sha256']
    assert base64.b32encode(hashlib.sha1(payload).digest()).decode() == entry['digest']
    assert not SECRET_PATTERN.search(payload)
    pdf = PdfReader(original, strict=True)
    xmp_bytes = pdf.trailer['/Root']['/Metadata'].get_data()
    assert not SECRET_PATTERN.search(xmp_bytes)
    xmp = ElementTree.fromstring(xmp_bytes)
    embedded_dates = {name: xmp.findtext('.//' + XMP_NS + name) for name in ('CreateDate', 'ModifyDate', 'MetadataDate')}
    embedded_dates['SourceModified'] = xmp.findtext('.//' + PDFX_NS + 'SourceModified')
    assert xmp.findtext('.//' + PDFX_NS + 'Company') == 'HRSA'
    date_hits = {'plain': [], 'layout': []}
    marker_hits = {'plain': [], 'layout': []}
    label_counts = Counter()
    jurisdiction_headings = []
    county_equivalent_headings = 0
    no_listing_pages = []
    no_listing_context = []
    image_pages = []
    annotation_pages = []
    prefix = heading + ': '
    for page_number, page in enumerate(pdf.pages, 1):
        assert page.rotation == 0 and tuple(page.mediabox) == (0, 0, 612, 792)
        if page.images:
            image_pages.append(page_number)
        if page.get('/Annots'):
            annotation_pages.append(page_number)
        for mode in ('plain', 'layout'):
            text = page.extract_text(extraction_mode=mode)
            assert text.strip() and not SECRET_PATTERN.search(text.encode())
            lines = [line.strip() for line in text.splitlines()]
            date_matches = matching_lines(lines, DATE_PATTERN)
            marker_matches = matching_lines(lines, MARKER_PATTERN)
            if date_matches:
                date_hits[mode].append({'page': page_number, 'matches': date_matches})
            if marker_matches:
                marker_hits[mode].append({'page': page_number, 'matches': marker_matches})
            if mode == 'plain':
                continue
            for line in lines:
                if line.startswith(prefix):
                    jurisdiction_headings.append(line.removeprefix(prefix))
                if line == HEADING:
                    county_equivalent_headings += 1
                if line == NO_LISTING:
                    no_listing_pages.append(page_number)
                    no_listing_context.append({'page': page_number, 'jurisdiction': jurisdiction_headings[-1]})
                label, separator, _ = line.partition(':')
                if separator and label in LABELS:
                    label_counts[label] += 1
    assert len(jurisdiction_headings) == len(set(jurisdiction_headings)) == county_equivalent_headings == 60
    assert jurisdiction_headings[0] == 'Alabama' and jurisdiction_headings[-1] == 'U.S. Virgin Islands'
    assert set(label_counts) == set(LABELS)
    return {
        'path': str(original), 'issuer_company': 'HRSA', 'bytes': len(payload), 'sha256': receipt['sha256'],
        'publisher_address': entry['original'], 'wayback_replay': entry['replay_url'], 'capture_utc': headers['memento-datetime'],
        'retrieved_utc': receipt['retrieved_utc'], 'indexed_payload_digest': entry['digest'],
        'title': pdf.metadata.title, 'creation_date_raw': pdf.metadata.creation_date_raw,
        'modification_date_raw': pdf.metadata.modification_date_raw, 'xmp_document_workflow_dates': embedded_dates,
        'pdf_pages': len(pdf.pages), 'image_pages': image_pages, 'annotation_pages': annotation_pages,
        'jurisdiction_headings': jurisdiction_headings, 'county_and_county_equivalent_title_occurrences': county_equivalent_headings,
        'designation_label_occurrences_in_layout': dict(label_counts), 'no_listing_notice': NO_LISTING,
        'no_listing_pages': no_listing_pages, 'no_listing_context': no_listing_context,
        'date_candidate_lines': date_hits, 'suppression_identifier_and_status_candidate_lines': marker_hits,
    }


def main():
    """Record the examination; leave any observation-date decision explicit in the review."""
    assert __version__ == EXPECTED_PYPDF
    notice_receipt, notice_html = verified_evidence(NOTICE, NOTICE.with_suffix('.htm.sidecar.json'))
    assert b'December 2, 2023' in notice_html
    for timestamp, _ in TARGETS.values():
        assert timestamp.encode() not in notice_html
    terms_receipt, terms_bytes = verified_evidence(TERMS, TERMS.with_suffix('.json'))
    assert b'indemnify and hold harmless' in terms_bytes
    entries = {entry['timestamp']: entry for entry in json.loads((RECORD / 'replay-candidates.json').read_text())}
    audits = {}
    for discipline, (timestamp, heading) in TARGETS.items():
        audits[discipline] = audit_pdf(discipline, timestamp, heading, entries[timestamp])
    result = {'pypdf_version': __version__, 'publisher_notice': notice_receipt, 'saved_archive_terms': terms_receipt,
              'audits': audits}
    OUTPUT.write_text(json.dumps(result, indent=2) + '\n')
    for discipline, audit in audits.items():
        print(discipline, audit['pdf_pages'], audit['designation_label_occurrences_in_layout'], audit['no_listing_context'], flush=True)


if __name__ == '__main__':
    main()
