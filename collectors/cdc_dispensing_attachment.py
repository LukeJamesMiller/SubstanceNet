"""Retrieve the CSV referenced by the archived 2020 CDC table module."""
import json
from datetime import UTC, datetime
from pathlib import Path
import subprocess
from html.parser import HTMLParser

from cdc_dispensing_archive import TEST, download, digest, save_json

PREFIX = 'https://archive.cdc.gov/www_cdc_gov'
EXPECTED = '/drugoverdose/data-files/2020-County-Rx-Map.csv'


class Attachment(HTMLParser):
    """Read the original document's data-file attribute without executing scripts."""
    def handle_starttag(self, tag, attributes):
        """Record the download path from the 2020 data table."""
        fields = dict(attributes)
        if fields.get('class') == 'cdc-datatable-module':
            self.paths.append(fields['data-file'])


def attachment(staging):
    """Resolve the embedded path in CDC's archived www.cdc.gov namespace."""
    parser = Attachment()
    parser.paths = []
    parser.feed((staging / 'county2020.html').read_text())
    assert parser.paths == [EXPECTED]
    address = PREFIX + parser.paths[0]
    filename = address.rsplit('/', 1)[1]
    receipt = staging / (filename + '.sidecar.json')
    if receipt.exists():
        assert digest((staging / filename).read_bytes()) == json.loads(receipt.read_text())['sha256']
        return
    TEST.preflight(address)
    body = download(address)
    now = datetime.now(UTC).isoformat()
    assert not TEST.guard(body) and b'<html' not in body.lower() and b',' in body.partition(b'\n')[0]
    (staging / filename).write_bytes(body)
    metadata = json.loads((staging / 'county2020.html.sidecar.json').read_text())
    metadata.update(source_address=address, file_name=filename, retrieved_utc=now, sha256=digest(body), file_bytes=len(body),
                    collector=dict(path='collectors/cdc_dispensing_attachment.py', commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()))
    save_json(receipt, metadata)
