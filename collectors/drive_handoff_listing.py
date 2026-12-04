"""Inspect the owner-supplied public Drive folder without using account credentials."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from html.parser import HTMLParser
import re
import time
from urllib import error, request, robotparser
import json

FOLDER = 'https://drive.google.com/drive/folders/1bvZm4DISzN42ZxqBFVIiuROpzLsU6NMi?usp=sharing'
ROBOTS = 'https://drive.google.com/robots.txt'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
PRIVATE = Path.home() / 'substancenet-drive-listing'
RECORDS = Path(__file__).resolve().parents[1] / 'collection_records/drive'


class PublicResponseOnly(request.HTTPRedirectHandler):
    """Stop on redirects rather than request another host or an account page."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(address, name):
    """Keep page content private. Record the public request, status, hash and size only."""
    opener = request.build_opener(PublicResponseOnly)
    timestamp = datetime.now(timezone.utc).isoformat()
    try:
        reply = opener.open(request.Request(address, headers={'User-Agent': AGENT}), timeout=40)
    except error.HTTPError as failure:
        reply = failure
    with reply:
        body = reply.read()
        status = reply.status
    (PRIVATE / name).write_bytes(body)
    record = dict(url=address, checked_utc=timestamp, status=status, bytes=len(body), sha256=sha256(body).hexdigest())
    (RECORDS / (name+'.json')).write_text(json.dumps(record, indent=2)+'\n')
    print(name, status, len(body))
    return status, body


class FileEntries(HTMLParser):
    """Extract public file IDs and displayed names, never page scripts or signed links."""
    def __init__(self):
        super().__init__()
        self.files = {}

    def handle_starttag(self, tag, attributes):
        fields = dict(attributes)
        if tag != 'div' or 'data-tooltip' not in fields or 'data-id' not in fields:
            return
        identifier = fields['data-id']
        assert re.fullmatch(r'[A-Za-z0-9_-]+', identifier)
        match = re.fullmatch(r'(.+?) (Compressed archive|HTML|Microsoft Excel|PDF|CSV|Microsoft Word|Text|Binary|Unknown|Markdown)', fields['data-tooltip'])
        assert match and identifier not in self.files, 'Unexpected Drive entry'
        self.files[identifier] = dict(file_name=match[1], drive_file_id=identifier,
                                      view_url=f'https://drive.google.com/file/d/{identifier}/view')


def inventory(body):
    """Record the visible listing, not a verified file or upload timestamp."""
    parser = FileEntries()
    parser.feed(body.decode())
    assert parser.files
    (RECORDS / 'visible-files.json').write_text(json.dumps(list(parser.files.values()), indent=2, ensure_ascii=False)+'\n')
    print('Visible files:', len(parser.files))


def inspect():
    """Respect the effective robots rules before requesting folder metadata."""
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    status, body = fetch(ROBOTS, 'robots.txt')
    if status == 200:
        rules = robotparser.RobotFileParser()
        rules.parse(body.decode().splitlines())
        if not rules.can_fetch(AGENT, FOLDER):
            raise RuntimeError('Drive robots rules exclude the shared folder URL')
    elif not 400 <= status < 500:
        raise RuntimeError(f'Drive robots unavailable: {status}')
    time.sleep(1)
    status, body = fetch(FOLDER, 'folder.html')
    if status != 200:
        raise RuntimeError(f'Drive shared folder status: {status}')
    inventory(body)


if __name__ == '__main__':
    inspect()
