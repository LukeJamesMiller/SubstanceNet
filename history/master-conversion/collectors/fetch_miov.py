"""Fetch unfiltered CDC publisher files and record sanitized transfer provenance."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
CDC = 'data.cdc.gov'
ATTACHMENT_HOST = 'sa-core-blob-storage-us-east-1-fedramp-prod.s3-fips.us-east-1.amazonaws.com'
ATTACHMENT = f'https://{CDC}/api/views/psx4-wq38/files/4cd4fb74-439d-434e-8363-912cb84d1bcc?download=true&filename=Injury_DataDictionary.xlsx'
EXPORT = f'https://{CDC}/api/v3/views/psx4-wq38/export.csv?accessType=DOWNLOAD'
TARGETS = {
    'dictionary': (ATTACHMENT, ROOT / 'evidence' / 'Injury_DataDictionary.xlsx'),
    'export': (EXPORT, ROOT / 'psx4-wq38.csv'),
}
SECRET = re.compile(rb'sk\.eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16}|ASIA[A-Z0-9]{16}|X-Amz-(?:Signature|Security-Token)=', re.I)


class OfficialRedirect(HTTPRedirectHandler):
    """Follow only the official CDC redirect to its signed attachment host."""
    def __init__(self, allow_attachment):
        self.allow_attachment = allow_attachment
        self.redirects = []

    def redirect_request(self, request, stream, code, message, headers, new_url):
        """Record host and status only; never record a signed location."""
        target = urlsplit(new_url)
        self.redirects.append({'status': code, 'host': target.hostname})
        attachment_ok = self.allow_attachment and target.hostname == ATTACHMENT_HOST
        if target.scheme != 'https' or not (target.hostname == CDC or attachment_ok):
            return None
        time.sleep(1)
        return super().redirect_request(request, stream, code, message, headers, new_url)


def fetch(name):
    """Save the exact response and log failures without printing signed query strings."""
    address, destination = TARGETS[name]
    receipt_path = destination.with_suffix(destination.suffix + '.receipt.json')
    if destination.exists() or receipt_path.exists():
        raise SystemExit('Refusing to overwrite existing evidence')
    redirect = OfficialRedirect(name == 'dictionary')
    receipt = {'address': address, 'request': 'GET', 'started_utc': datetime.now(timezone.utc).isoformat(), 'redirects': redirect.redirects}
    temporary = destination.with_suffix('.download-part')
    if temporary.exists():
        raise SystemExit('Inspect preserved partial file before retry')
    digest = hashlib.sha256()
    byte_count = 0
    try:
        with build_opener(redirect).open(Request(address, headers={'Accept-Encoding': 'identity'}), timeout=90) as response:
            receipt.update(status=response.status, final_host=urlsplit(response.url).hostname,
                           content_type=response.headers.get('Content-Type'),
                           content_length=response.headers.get('Content-Length'),
                           last_modified=response.headers.get('Last-Modified'))
            with temporary.open('xb') as stream:
                for chunk in iter(lambda: response.read(1024 * 1024), b''):
                    stream.write(chunk)
                    digest.update(chunk)
                    byte_count += len(chunk)
            if receipt['content_length'] is not None:
                assert byte_count == int(receipt['content_length']), 'Incomplete response'
            assert byte_count > 0, 'Empty response'
            if name == 'dictionary':
                with temporary.open('rb') as stream:
                    assert stream.read(4) == b'PK\x03\x04', 'Response is not XLSX'
            temporary.rename(destination)
    except HTTPError as error:
        receipt.update(status=error.code, error='HTTP request failed', final_host=urlsplit(error.url).hostname)
    except (URLError, OSError, AssertionError) as error:
        receipt.update(error=type(error).__name__)
    finally:
        completed = destination.exists()
        stored = destination if completed else temporary
        receipt.update(retrieved_utc=datetime.now(timezone.utc).isoformat(), bytes=byte_count,
                       sha256=digest.hexdigest(), path=str(stored.relative_to(ROOT)) if stored.exists() else None,
                       complete_transfer=completed)
        receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
        print(json.dumps(receipt))
    return completed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=TARGETS)
    raise SystemExit(0 if fetch(parser.parse_args().target) else 1)
