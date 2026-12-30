"""Transfer named originals from the listed owner folder, never a user-supplied URL."""
import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import re
from urllib import error, request
from urllib.parse import urlsplit

from drive_handoff_listing import AGENT, RECORDS

PRIVATE = Path.home() / '.substancenet-drive'
LISTING = RECORDS / 'visible-files.json'
RECEIPTS = RECORDS / 'transfers'
ADDRESS = 'https://drive.usercontent.google.com/download?export=download&id='
LIMIT = 10_000_000
SELECTED_ATTACHMENTS = {
    "la.data.64.County.txt": 338548716,
    "2017_qtrly_by_area.zip": 396016900,
}
BLOCK = 65536
HOSTS = {'drive.usercontent.google.com', 'drive.google.com'}


class DownloadRedirect(request.HTTPRedirectHandler):
    """Only follow secure Drive content redirects. Never record signed queries."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != 'https' or target.hostname not in HOSTS or target.username or target.port:
            raise ValueError('Unexpected download redirect; not followed')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def transfer(name, publisher_url):
    """Stage an original, or record the exact transfer barrier without saving an error as data."""
    matches = [entry for entry in json.loads(LISTING.read_bytes()) if entry['file_name'] == name]
    assert len(matches) == 1 and Path(name).name == name
    entry = matches[0]
    identifier = entry['drive_file_id']
    assert re.fullmatch(r'[A-Za-z0-9_-]+', identifier)
    directory = PRIVATE / identifier
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    destination = directory / name
    partial = directory / (name + '.partial')
    RECEIPTS.mkdir(exist_ok=True)
    receipt = RECEIPTS / (identifier + '.json')
    prior = None
    if receipt.exists():
        prior = json.loads(receipt.read_bytes())
        if prior['result'] == 'staged':
            if destination.exists():
                with destination.open('rb') as stream:
                    assert hashlib.file_digest(stream, 'sha256').hexdigest() == prior['sha256']
                return
        else:
            raise ValueError('Prior transfer failed. Require changed access before retrying.')
    assert not destination.exists() and not partial.exists()
    expected = SELECTED_ATTACHMENTS.get(name)
    # Collection attachments must match the verified handoff ID, filename and byte range.
    if re.fullmatch(r'20[0-9]{2}_qtrly_by_area\.zip', name):
        header = json.loads((RECORDS / 'headers' / (identifier + '.json')).read_bytes())
        assert header['http_status'] == 206 and header['file_name'] == name
        assert header['Content-Disposition'] == f'attachment; filename="{name}"'
        match = re.fullmatch(r'bytes 0-0/(\d+)', header['Content-Range'])
        assert match
        expected = int(match[1])
    limit = expected or LIMIT
    url = ADDRESS + identifier + ("&confirm=t" if expected else "")
    record = dict(**entry, download_url=url, publisher_url=publisher_url, request_utc=datetime.now(UTC).isoformat(),
                  publisher_retrieved_utc=None, publisher_time_note='Owner downloaded moments before upload. Upload time unknown.')
    try:
        with request.build_opener(DownloadRedirect()).open(request.Request(url, headers={'User-Agent': AGENT}), timeout=90) as response:
            record.update(http_status=response.status, content_type=response.headers.get_content_type())
            if response.status != 200 or 'attachment' not in response.headers.get('Content-Disposition', '').lower():
                raise ValueError('No HTTP 200 attachment; response not stored as original')
            length = response.headers.get('Content-Length')
            if length and int(length) > limit:
                raise ValueError('Attachment exceeds bounded transfer limit')
            checksum = hashlib.sha256()
            size = 0
            with partial.open('xb') as stream:
                while chunk := response.read(BLOCK):
                    size += len(chunk)
                    if size > limit:
                        raise ValueError('Attachment exceeds bounded transfer limit')
                    stream.write(chunk)
                    checksum.update(chunk)
            assert size and (not length or size == int(length))
            assert expected is None or size == expected
            if prior is not None:
                assert size == prior['file_bytes'] and checksum.hexdigest() == prior['sha256']
            partial.rename(destination)
            record.update(result='staged', agent_download_utc=datetime.now(UTC).isoformat(), file_bytes=size, sha256=checksum.hexdigest())
    except error.HTTPError as failure:
        record.update(result='failed', http_status=failure.code, reason=failure.reason)
    except (error.URLError, ValueError) as failure:
        record.update(result='failed', reason=str(failure.reason) if isinstance(failure,error.URLError) else str(failure))
    finally:
        partial.unlink(missing_ok=True)
    # Restoration must not change the original retrieval provenance.
    if prior is None:
        receipt.write_text(json.dumps(record, indent=2)+'\n')
    else:
        (directory / 'restoration.json').write_text(json.dumps(record, indent=2)+'\n')
    print(name, record['result'], record.get('http_status'), record.get('file_bytes', record.get('reason')))
    if record['result'] != 'staged':
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('publisher_url')
    arguments = parser.parse_args()
    transfer(arguments.name, arguments.publisher_url)
