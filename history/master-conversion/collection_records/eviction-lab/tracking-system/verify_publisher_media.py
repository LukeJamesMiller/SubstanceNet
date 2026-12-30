"""Match published ETS downloads to the saved website tree and stage the Providence CSV."""
import csv
import datetime
import hashlib
import io
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from probe_ets_docs import NoRedirect, TOKEN_PATTERN, USER_AGENT

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT / 'access_test/row_45/research_20261203T022819Z-35c5d659_c9ed6c0211b8'
TREE = 'website-development-tree.body'
SELECTED = 'static/uploads/providence_monthly_2020_2021.csv'
STAGE = Path('/mnt/substancenet_data/eviction-tracking/first-2025-12')
MEDIA = HERE / 'publisher-media.json'
TRANSFER = HERE / 'providence-transfer.json'
ACCEPT = 'application/vnd.github.raw+json'
TIMEOUT = 60


def inventory():
    """Join exact download filenames, without treating pooled files as additional observations."""
    receipts = [json.loads(line) for line in (SOURCE / 'requests.jsonl').read_text().splitlines()]
    receipt, = [item for item in receipts if item.get('path') == TREE]
    original = (SOURCE / TREE).read_bytes()
    assert hashlib.sha256(original).hexdigest() == receipt['sha256'] and receipt['status'] == 200
    tree = json.loads(original)
    assert tree['truncated'] is False
    blobs = {entry['path']: entry for entry in tree['tree'] if entry['type'] == 'blob'}
    candidates = []
    with (HERE / 'ets_download_inventory.csv').open() as inventory_file:
        for site in csv.DictReader(inventory_file):
            for frequency in ('weekly', 'monthly'):
                link = site[frequency + '_url']
                path = 'static/uploads/' + Path(urlsplit(link).path).name
                candidates.append(dict(site=site['site'], frequency=frequency, link=link, blob=blobs.get(path)))
    county_files = [entry for path, entry in blobs.items() if path.endswith('_county_2020_2021.csv')]
    assert len(candidates) == 116
    MEDIA.write_text(json.dumps(dict(tree_receipt=receipt, downloads=candidates, additional_county_candidates=county_files), indent=2) + '\n')
    return blobs[SELECTED]


def stage(entry):
    """Request the publisher blob without authentication. Refuse redirects and unverified bytes."""
    STAGE.mkdir(exist_ok=True, parents=True)
    target = STAGE / Path(entry['path']).name
    if TRANSFER.exists():
        receipt = json.loads(TRANSFER.read_text())
        assert receipt['status'] == 200 and receipt['sha256'] == hashlib.sha256(target.read_bytes()).hexdigest()
        return
    assert not target.exists()
    headers = {'User-Agent': USER_AGENT, 'Accept': ACCEPT}
    request = Request(entry['url'], headers=headers)
    receipt = dict(source_address=entry['url'], headers=headers, repository_path=entry['path'], git_blob=entry['sha'])
    try:
        response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
    except HTTPError as error:
        response = error
    with response:
        receipt.update(status=response.status, retrieved_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), content_type=response.headers.get('Content-Type'))
        if response.status != 200:
            TRANSFER.write_text(json.dumps(receipt, indent=2) + '\n')
            raise RuntimeError(f'Publisher blob request returned {response.status}')
        body = response.read(entry['size'] + 1)
    assert len(body) == entry['size'] and not TOKEN_PATTERN.search(body)
    assert hashlib.sha1(f'blob {len(body)}\0'.encode() + body).hexdigest() == entry['sha']
    with io.StringIO(body.decode('utf-8-sig'), newline='') as text:
        records = csv.reader(text)
        columns = next(records)
        count = 0
        for record in records:
            assert len(record) == len(columns)
            count += 1
    receipt.update(sha256=hashlib.sha256(body).hexdigest(), bytes=len(body), file_name=target.name, columns=columns, records=count)
    target.write_bytes(body)
    TRANSFER.write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    stage(inventory())
