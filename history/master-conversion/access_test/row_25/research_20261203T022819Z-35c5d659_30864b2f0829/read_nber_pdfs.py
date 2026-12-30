"""Read the two linked NBER papers for terms and release notices; retain only receipts."""
import hashlib
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from urllib.robotparser import RobotFileParser

from probe import LOG, MAX_BYTES, NoRedirect, PRODUCT, ROOT, TIMEOUT, USER_AGENT, honor_crawl_delay

BASE = 'https://www.nber.org'
ROBOTS = ROOT / 'www.nber.org-robots.body'
EXTRACTOR = ROOT / 'extract_pdf_text'
PDFS = (
    ('nber-31142-pdf', BASE + '/system/files/working_papers/w31142/w31142.pdf'),
    ('nber-33105-pdf', BASE + '/system/files/working_papers/w33105/w33105.pdf'),
)
NOTICE_PATTERN = re.compile(
    r'data availability|data and code|replication|availab(?:le|ility) (?:on|upon|at|from|for)|'
    r'project optic|pdaps|legalscience|dataverse|github|osf\.io|policy data|data set|dataset|'
    r'creativecommons|\boptic\b|all rights reserved|without explicit permission|copyright',
    re.IGNORECASE,
)


def review_pdf(label, address):
    """Retrieve one public documentation PDF, checking its size and recording provenance."""
    from datetime import datetime, timezone

    honor_crawl_delay(address)
    receipt = {'method': 'GET', 'address': address, 'label': label,
               'time_utc': datetime.now(timezone.utc).isoformat()}
    request = urllib.request.Request(address, headers={'User-Agent': USER_AGENT}, method='GET')
    opener = urllib.request.build_opener(NoRedirect())
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            receipt['status'] = response.code
            receipt['content-type'] = response.headers.get('Content-Type')
            body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError('Documentation exceeds cap')
        receipt['bytes'] = len(body)
        receipt['sha256'] = hashlib.sha256(body).hexdigest()
        receipt['retention'] = 'Read in memory only. Full paper not retained pending rights to republish.'
        if receipt['status'] == 200 and body.startswith(b'%PDF-'):
            review_text(body, receipt)
    except (OSError, urllib.error.URLError, ValueError, subprocess.SubprocessError) as error:
        receipt['error'] = type(error).__name__
    finally:
        with LOG.open('a') as stream:
            stream.write(json.dumps(receipt) + '\n')
        print(label, receipt.get('status'), receipt.get('error'), receipt.get('bytes'))


def review_text(body, receipt):
    """Search the paper text without writing a PDF, full text, or URL credential to disk."""
    descriptor = os.memfd_create('nber-documentation')
    with os.fdopen(descriptor, 'wb') as stream:
        stream.write(body)
        stream.flush()
        result = subprocess.run([str(EXTRACTOR), f'/proc/self/fd/{descriptor}'],
                                pass_fds=(descriptor,), capture_output=True, check=True,
                                timeout=TIMEOUT)
    pages = result.stdout.decode('utf-8').strip().split('\f')
    receipt['extracted_pages'] = len(pages)
    receipt['matching_pages'] = []
    for page_number, page in enumerate(pages, start=1):
        lines = page.splitlines()
        matches = [index for index, line in enumerate(lines) if NOTICE_PATTERN.search(line)]
        if not matches:
            continue
        receipt['matching_pages'].append(page_number)
        print(f"{receipt['label']} PDF page {page_number}")
        for index in matches:
            context = ' '.join(lines[max(0, index - 1):index + 2])
            # All addresses are withheld from console output; review continues within the paper.
            context = re.sub(r'https?\S+|\S+@\S+', '[address omitted]', context)
            print(context[:325])


def run():
    """Allow only the two citation-PDF paths covered by the saved NBER robots file."""
    existing = LOG.read_text()
    robots = RobotFileParser()
    robots.parse(ROBOTS.read_text().splitlines())
    for label, address in PDFS:
        if label in existing:
            raise RuntimeError('The article was already checked')
        if robots.can_fetch(PRODUCT, address):
            review_pdf(label, address)


if __name__ == '__main__':
    run()
