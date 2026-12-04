"""Collect whole IRS migration release bundles for consecutive filing years."""
import argparse
from datetime import UTC, datetime
import io
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.robotparser import RobotFileParser
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, USER_AGENT, digest, download, save_json
from census_health_insurance import screen

SOURCE = 'IRS county-to-county migration'
ROW = 'row_57'
HOST = 'https://www.irs.gov'
EVIDENCE = next((ROOT / 'access_test' / ROW).glob('research*/evidence'))
ZIP_LINK = re.compile(r'href="(?:https://www\.irs\.gov)?(/pub/irs-soi/\d{4}migrationdata\.zip)"', re.I)


def evidence(name, update=False):
    """Verify the retained IRS receipt; fail closed on a policy change for a new snapshot."""
    path = EVIDENCE / (name + '.body')
    receipt = json.loads(path.with_suffix('.json').read_text())
    raw = path.read_bytes()
    assert digest(raw) == receipt['sha256']
    if update and download(receipt['address']) != raw:
        raise RuntimeError(f'Changed IRS {name}; stopped before collecting files.')
    return raw, dict(path=str(path.relative_to(ROOT)), sha256=receipt['sha256'], accepted=False)


def collect(label, end_month):
    """Save a validated bundle and provenance before proceeding to the next listed pair."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    end = datetime.strptime(end_month, '%Y-%m')
    directory = SNAPSHOTS / label / ROW
    manifest = directory / 'manifest.json'
    update = any(path.parent != directory for path in SNAPSHOTS.glob(f'*/{ROW}/manifest.json'))
    raw, robots_receipt = evidence('irs-robots', update)
    rules = RobotFileParser()
    rules.parse(raw.decode().splitlines())
    _, policy = evidence('terms', update)
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    directory.mkdir(parents=True, exist_ok=True)
    files = json.loads(manifest.read_text())['files'] if manifest.exists() else {}
    start = time.monotonic()
    for listing in sorted(EVIDENCE.glob('release-*.body')):
        year = int(listing.stem.split('-')[1])
        if year + 1 < 2017 or year > end.year:
            continue
        page, _ = evidence(listing.stem)
        matches = set(ZIP_LINK.findall(page.decode()))
        assert len(matches) == 1, listing.name
        address = HOST + matches.pop()
        name = address.rsplit('/',1)[1]
        assert name.startswith(f'{year%100:02}{(year+1)%100:02}') and rules.can_fetch(USER_AGENT,address)
        if name in files:
            assert digest((directory/name).read_bytes()) == files[name]
            continue
        print(f'{time.monotonic()-start:.1f}s: requesting {name}', flush=True)
        raw = download(address)
        retrieved = datetime.now(UTC).isoformat()
        screen(raw)
        with ZipFile(io.BytesIO(raw)) as archive:
            assert archive.testzip() is None
            for member in archive.namelist():
                payload = archive.read(member)
                screen(payload)
                if payload.startswith(b'PK\x03\x04'):
                    with ZipFile(io.BytesIO(payload)) as nested:
                        for item in nested.namelist():
                            screen(nested.read(item))
        path = directory / name
        sidecar = directory / (name + '.sidecar.json')
        assert not path.exists() and not sidecar.exists()
        path.write_bytes(raw)
        save_json(sidecar, dict(source_row=57, source_name=SOURCE, source_address=address,
            request='GET; no query', retrieved_utc=retrieved, sha256=digest(raw), file_name=name,
            file_bytes=len(raw), release=f'{year}–{year+1} migration data', status_in_source='not stated',
            terms_file=[policy,robots_receipt], native_geography='county and state flows, including summaries',
            native_time_step='consecutive filing-year pair', coverage_start=str(year),coverage_end=str(year+1),
            collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,
            manual_steps='none',notes='Source: Internal Revenue Service, Statistics of Income. Whole release bundle.'))
        files[name] = digest(raw)
        files[sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,dict(snapshot=label,snapshot_date=retrieved[:10],end_month=end_month,files=files))
        print(f'{time.monotonic()-start:.1f}s: stored {name}: {len(raw)} bytes',flush=True)
        time.sleep(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
