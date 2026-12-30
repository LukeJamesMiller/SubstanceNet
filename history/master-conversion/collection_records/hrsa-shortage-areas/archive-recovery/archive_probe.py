"""Make bounded public archive metadata requests and record actual responses."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import sys
import time
import requests

EVIDENCE = Path('evidence')
LIMIT = 3 * 1024 * 1024
HEADERS = {'User-Agent': 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'}


def fetch(item):
    """Save the response and a separate receipt without interpreting its content."""
    name, url = item
    body_path = EVIDENCE / (name + '.body')
    receipt_path = EVIDENCE / (name + '.json')
    if receipt_path.exists():
        raise FileExistsError(receipt_path)
    receipt = {'requested_url': url, 'requested_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        with requests.get(url, headers=HEADERS, timeout=(5, 8), stream=True) as response:
            receipt.update(status=response.status_code, final_url=response.url,
                           redirects=[{'status': hop.status_code, 'url': hop.url} for hop in response.history],
                           headers={key: value for key, value in response.headers.items()
                                    if key.lower() in {'content-type', 'content-length', 'retry-after', 'last-modified', 'x-mitmproxy-blocked-reason'}})
            buffer = bytearray()
            for chunk in response.iter_content(chunk_size=65536):
                buffer.extend(chunk)
                if len(buffer) > LIMIT:
                    raise ValueError('Response exceeded private probe limit')
            body_path.write_bytes(buffer)
            receipt.update(bytes=len(buffer), sha256=hashlib.sha256(buffer).hexdigest())
    except (requests.RequestException, ValueError) as error:
        receipt['error'] = str(error)
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(name, receipt.get('status'), receipt.get('bytes'), receipt.get('error', ''), flush=True)


def main():
    """Pace requests to each host and run distinct host queues concurrently."""
    from urllib.parse import urlsplit
    queues = {}
    for name, url in json.loads(Path(sys.argv[1]).read_text()).items():
        queues.setdefault(urlsplit(url).netloc, []).append((name, url))
    EVIDENCE.mkdir(exist_ok=True)

    def run_host(items):
        """Issue one request at a time for this host."""
        for item in items:
            fetch(item)
            time.sleep(2)

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        list(executor.map(run_host, queues.values()))


if __name__ == '__main__':
    main()
