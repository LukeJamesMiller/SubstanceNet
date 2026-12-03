"""Collect DEA NFLIS-Drug signed-out publications. No registered DQS requests."""
import argparse
from datetime import datetime, timezone
import io
import re
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json

ROW = 'row_21'
SOURCE = 'DEA NFLIS-Drug public data'
EVIDENCE = ROOT / 'access_test/row_21/research_20261203T022819Z-35c5d659_32f1cda76e12/evidence'
LISTINGS = ('inventory-filter.sanitized.body', 'inventory-page-two.sanitized.body')
HOST = 'https://www.nflis.deadiversion.usdoj.gov'
GUIDE = HOST+'/nflisdata/docs/2k17NFLISCitationsGuide.pdf'
ENTRY = re.compile(r'(\d{4}) Public Data</td><td[^>]+>(\d{2}-\d{4})</td>.*?window.open\(\'([^?\']+)', re.S)
NOTICE = ('U.S. Drug Enforcement Administration. NFLIS-Drug Public Data Sets. Retrieved from the NFLIS Public Resource Library: '
          'nflis.deadiversion.usdoj.gov/publicationsRedesign.xhtml. Retain the suggested citation inside each original table. '
          '“However, publications may not be reproduced or distributed for a fee without the specific, written authorization '
          'of the DEA within the U.S. Department of Justice.” SubstanceNet distributes these publications without charge.')


def collect(label, end_month):
    """Fetch complete packages selected by publication date, including earlier observation years."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert '2017-01' <= end_month <= '2025-12'
    datetime.strptime(end_month, '%Y-%m')
    destination = SNAPSHOTS/label/ROW
    if destination.exists():
        raise FileExistsError(destination)
    guide_path = EVIDENCE/'nflis-citation.body'
    guide_hash = digest(guide_path.read_bytes())
    # The signed-out file host returned robots 404 under Q-002. Q-013 covers only no-fee publication.
    if any(SNAPSHOTS.glob('*/row_21/manifest.json')) and digest(download(GUIDE)) != guide_hash:
        raise RuntimeError('DEA citation guide changed. No data requested.')
    inventory = []
    for listing in LISTINGS:
        inventory.extend(ENTRY.findall((EVIDENCE/listing).read_text().replace(r'\/', '/')))
    assert sorted(int(entry[0]) for entry in inventory) == list(range(2007, 2023))
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staging = Path(temporary)/ROW
        staging.mkdir()
        members = {}
        start = time.monotonic()
        for year, published, address in sorted(inventory):
            month = datetime.strptime(published, '%m-%Y').strftime('%Y-%m')
            if month > end_month:
                continue
            assert address == f'{HOST}/nflisdata/docs/publications/{year} Public Data.zip'
            address = address.replace(' ', '%20')
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            name = f'{year} Public Data.zip'
            with ZipFile(io.BytesIO(body)) as archive:
                assert archive.testzip() is None and archive.namelist()
                members[name] = archive.namelist()
            (staging/name).write_bytes(body)
            save_json(staging/(name+'.sidecar.json'), dict(source_row=21, source_name=SOURCE, source_address=address,
                      request='GET; no query or form', retrieved_utc=retrieved, sha256=digest(body), file_name=name,
                      file_bytes=len(body), release=f'{year} Public Data; published {published}', status_in_source='not stated',
                      terms_file=dict(path=str(guide_path.relative_to(ROOT)), sha256=guide_hash, accepted=False, ruling='Q-013'),
                      native_geography='United States and subnational tables; see individual table titles', native_time_step='annual',
                      coverage_start=year, coverage_end=year, snapshot=label, manual_steps='none', notes=NOTICE,
                      collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=commit)))
            print(f'{year}: {len(body)} bytes, {time.monotonic()-start:.1f}s elapsed', flush=True)
        assert members, 'No qualifying published edition in this inventory'
        save_json(staging/'archive-members.json', members)
        (staging/'NOTICE.txt').write_text(NOTICE+'\n')
        hashes = {path.name: digest(path.read_bytes()) for path in sorted(staging.iterdir())}
        save_json(staging/'manifest.json', dict(snapshot=label, snapshot_date=retrieved[:10], end_month=end_month, files=hashes))
        staging.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
