"""Fetch previously unrequested GovInfo notice originals for three annual editions."""
from datetime import UTC, datetime
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener
from urllib.robotparser import RobotFileParser
from recover_fmr import BODIES, RECEIPTS, REPOSITORY, MAX_BYTES, TIMEOUT, USER_AGENT, NoRedirect, digest
from package.collectors.hud_fmr_archived_workbooks import screen

BASE = 'https://www.govinfo.gov/content/pkg/FR-{date}/html/{number}.htm'
POLICY_ROOT = REPOSITORY / 'access_test/row_08/evidence'
NOTICES = {2019: ('2018-08-31', '2018-19090'), 2020: ('2019-08-30', '2019-18608'),
           2021: ('2020-08-14', '2020-17717'), 2022: ('2021-08-06', '2021-16148'),
           2023: ('2022-09-01', '2022-18905')}
STORED = {2020, 2023}
POLICY_FILES = ('govinfo-robots.txt', 'govinfo-policy.html')


def policy():
    """Validate the saved terms file and parse the matching GovInfo robots rules."""
    evidence = []
    rules = RobotFileParser()
    for name in POLICY_FILES:
        path = POLICY_ROOT / name
        body = path.read_bytes()
        receipt = path.with_name(name + '.json')
        checksum = digest(body)
        if checksum != json.loads(receipt.read_bytes())['sha256']:
            raise ValueError(f'GovInfo policy evidence hash mismatch: {name}')
        evidence.append(dict(body=str(path.relative_to(REPOSITORY)), receipt=str(receipt.relative_to(REPOSITORY)), sha256=checksum))
        if name == POLICY_FILES[0]:
            rules.parse(body.decode().splitlines())
    return rules, evidence


def main():
    """Save one permitted GET response and typed receipt per previously unrequested notice."""
    rules, evidence = policy()
    for year, (date, number) in NOTICES.items():
        if year in STORED:
            continue
        address = BASE.format(date=date, number=number)
        if not rules.can_fetch(USER_AGENT, address):
            raise ValueError('GovInfo robots rules disallow the notice route')
        name = f'fy{year}-base-notice'
        receipt_path = RECEIPTS / (name + '.json')
        body_path = BODIES / (name + '.body')
        if receipt_path.exists() or body_path.exists():
            raise FileExistsError(f'Refusing to repeat the request: {name}')
        record = dict(url=address, requested_utc=datetime.now(UTC).isoformat(), method='GET', policies=evidence)
        body = b''
        try:
            request = Request(address, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
            try:
                response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
            except HTTPError as error:
                response = error
            with response:
                record['status'] = response.code
                fields = ('Content-Type', 'Content-Length', 'Content-Encoding', 'Retry-After')
                record['headers'] = {field: response.headers[field] for field in fields if field in response.headers}
                body = response.read(MAX_BYTES + 1)
            record['complete'] = len(body) <= MAX_BYTES and int(record['headers'].get('Content-Length', len(body))) == len(body)
        except (OSError, URLError, ValueError) as error:
            record.update(error_type=type(getattr(error, 'reason', error)).__name__, complete=False)
        record.update(finished_utc=datetime.now(UTC).isoformat(), bytes=len(body), sha256=digest(body))
        try:
            screen(body, name)
        except ValueError:
            body_path = BODIES.parent / 'credential-quarantine' / body_path.name
            record['quarantined'] = True
        record['body'] = str(body_path.relative_to(BODIES.parent))
        with body_path.open('xb') as stream:
            stream.write(body)
        with receipt_path.open('x') as stream:
            json.dump(record, stream, indent=2)
            stream.write('\n')
        print(name, record.get('status'), len(body), record.get('error_type'), flush=True)
        if record.get('headers', {}).get('Retry-After') or record.get('status') in (403, 429):
            break
        time.sleep(2)


if __name__ == '__main__':
    main()
