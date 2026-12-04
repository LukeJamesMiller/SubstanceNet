"""Read Census County Business Patterns edition dates and the two county layouts."""
from datetime import UTC, datetime
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser

from census_gazetteer import ROOT, USER_AGENT, digest, download, save_json
from census_health_insurance import screen

DIRECTORY = ROOT / 'collectors/evidence/cbp'
ROBOTS = ROOT / 'access_test/row_01/evidence/census-robots.txt'
HOST = 'https://www.census.gov'
YEAR_PAGE = HOST + '/data/datasets/{year}/econ/cbp/{year}-cbp.html'
LAYOUT = HOST + '/programs-surveys/cbp/technical-documentation/record-layouts/'


def document():
    """Preserve each new official reply or record its HTTP error without retrying."""
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    rules = RobotFileParser()
    rules.parse(ROBOTS.read_text().splitlines())
    addresses = [YEAR_PAGE.format(year=year) for year in (2014, 2015)]
    addresses.extend(LAYOUT+name+'-record-layout.html' for name in ('county', 'county-puerto-rico'))
    for address in addresses:
        path = DIRECTORY / Path(address).name
        receipt = path.with_suffix('.request.json')
        if receipt.exists():
            continue
        assert rules.can_fetch(USER_AGENT,address)
        sleep(1)
        metadata = dict(address=address, requested_utc=datetime.now(UTC).isoformat())
        try:
            body = download(address)
        except HTTPError as error:
            metadata['status'] = error.code
        else:
            screen(body)
            path.write_bytes(body)
            metadata.update(status=200, bytes=len(body), sha256=digest(body))
        save_json(receipt,metadata)
        print(path.name, metadata['status'])


if __name__ == '__main__':
    document()
