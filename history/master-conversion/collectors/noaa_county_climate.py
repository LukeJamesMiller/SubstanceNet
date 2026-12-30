"""Acquire complete county precipitation and temperature files from NOAA's permitted current directory."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
import time

from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json
from census_health_insurance import screen

ROW = 'row_61'
SOURCE = 'NOAA county climate series (nClimDiv)'
EVIDENCE = next((ROOT / 'access_test' / ROW).glob('research*/evidence'))
DIRECTORY = 'https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/'
ELEMENTS = {'pcpncy':'01','tmpccy':'02','tmaxcy':'27','tmincy':'28'}
CITATION = ('Vose, Russell S.; Applequist, Scott; Squires, Mike; Durre, Imke; Menne, Matthew J.; '
            'Williams, Claude N., Jr.; Fenimore, Chris; Gleason, Karin; Arndt, Derek (2014): '
            'NOAA Monthly U.S. Climate Divisional Database (NClimDiv). County temperature and '
            'precipitation. NOAA National Climatic Data Center. doi:10.7289/V5M32STR.')
DOCUMENTS = {'county-readme.txt':'county-readme', 'county-to-climdivs.txt':'county-crosswalk'}
POLICIES = ('metadata','ncei-policy','ncei-robots')


def collect(label, end_month, products=ELEMENTS):
    """Use saved access evidence for the first snapshot and check policies before future downloads."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])', end_month) and end_month >= '2017-01'
    dest = SNAPSHOTS / label / ROW
    update = any(path.parent != dest for path in SNAPSHOTS.glob(f'*/{ROW}/manifest.json'))
    receipts = {item['label']:item for item in json.loads((EVIDENCE/'requests.json').read_text())}
    terms = []
    for key in POLICIES:
        receipt = receipts[key]
        path = EVIDENCE.parent / receipt['file']
        assert digest(path.read_bytes()) == receipt['sha256']
        if update and digest(download(receipt['url'])) != receipt['sha256']:
            raise RuntimeError(f'Changed NOAA policy response: {key}; skipped collection.')
        terms.append(dict(path=str(path.relative_to(ROOT)), sha256=receipt['sha256'], accepted=False))
    listing = download(DIRECTORY).decode() if update else (EVIDENCE/'catalog-current.response').read_text()
    names = []
    for product in products:
        matches = re.findall(r'href="(climdiv-'+product+r'-v[\d.]+-\d{8})"', listing)
        assert len(matches) == 1, product
        names.extend(matches)
    assert len({name.split('-',2)[2] for name in names}) == 1
    release = names[0].split('-',2)[2]
    dest.mkdir(parents=True, exist_ok=True)
    manifest = dest/'manifest.json'
    files = json.loads(manifest.read_text())['files'] if manifest.exists() else {}
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    for name in list(DOCUMENTS) + names:
        if name in files:
            assert digest((dest/name).read_bytes()) == files[name]
            continue
        if name in DOCUMENTS and not update:
            receipt = receipts[DOCUMENTS[name]]
            assert receipt['status'] == 200 and receipt['url'] == DIRECTORY + name
            body = (EVIDENCE.parent / receipt['file']).read_bytes()
            assert digest(body) == receipt['sha256']
            stamp = receipt['retrieval_utc']
        else:
            time.sleep(2)
            print('Requesting',name,flush=True)
            body = download(DIRECTORY + name)
            stamp = datetime.now(UTC).isoformat()
        screen(body)
        if name in DOCUMENTS:
            assert b'county' in body.lower() and b'<html' not in body.lower()
            first = last = 'not applicable; file documentation'
        else:
            lines = body.splitlines()
            element = ELEMENTS[name.split('-')[1]].encode()
            assert all(line[:11].isdigit() and line[5:7] == element for line in lines)
            years = {line[7:11].decode() for line in lines}
            assert '2017' in years and end_month[:4] in years
            first, last = min(years), max(years)
        (dest/name).write_bytes(body)
        sidecar = dest/(name+'.sidecar.json')
        save_json(sidecar,dict(source_row=61, source_name=SOURCE, source_address=DIRECTORY+name,
            request='GET; no query', retrieved_utc=stamp, sha256=digest(body), file_name=name,
            file_bytes=len(body), release=release if name in names else 'undated documentation in current directory',
            status_in_source='no individual provisional or final flags', terms_file=terms,
            native_geography='county or equivalent; NOAA identifier', native_time_step='monthly' if name in names else 'not applicable',
            coverage_start=first, coverage_end=last, collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),
            snapshot=label,manual_steps='none',notes=CITATION+' Accessed '+stamp[:10]+'. Coverage years include missing-value fields.'))
        files[name] = digest(body)
        files[sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,dict(snapshot=label,end_month=end_month,snapshot_date=stamp[:10],files=files))
        print(stamp,name,len(body),first,last,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
