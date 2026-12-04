"""Check headers without reading oversized attachments from the owner's Drive folder."""
import argparse
from datetime import UTC, datetime
import json
from urllib import request, error

from drive_handoff_transfer import ADDRESS, AGENT, LISTING, RECORDS, DownloadRedirect

OUTPUT = RECORDS / 'headers'


def inspect(name):
    """Ask only for headers. Keep only noncredential metadata needed for verification."""
    matches = [item for item in json.loads(LISTING.read_bytes()) if item['file_name'] == name]
    assert len(matches) == 1
    entry = matches[0]
    # confirm=t requests the normal Drive large-file download instead of its preview.
    address = ADDRESS + entry['drive_file_id'] + '&confirm=t'
    headers = {'User-Agent': AGENT, 'Range': 'bytes=0-0'}
    query = request.Request(address, method='HEAD', headers=headers)
    receipt = dict(**entry, method='HEAD', range=headers['Range'], address=address,
                   requested_utc=datetime.now(UTC).isoformat())
    try:
        response = request.build_opener(DownloadRedirect()).open(query, timeout=60)
    except error.HTTPError as failure:
        response = failure
    with response:
        receipt['http_status'] = response.status
        for field in ('Content-Length', 'Content-Range', 'Content-Type', 'Content-Disposition'):
            receipt[field] = response.headers.get(field)
    OUTPUT.mkdir(exist_ok=True)
    destination = OUTPUT / (entry['drive_file_id'] + '.json')
    with destination.open('x') as stream:
        json.dump(receipt, stream, indent=2)
        stream.write('\n')
    print(receipt)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    inspect(parser.parse_args().name)
