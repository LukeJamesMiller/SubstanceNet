"""Build the executable HRSA update from the checked-in reader and route insertions."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib
import json

from profile_routes import before_profiles
from hrsa_routes import BATCH, DISPATCH, READER, EDITS, extend


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def build():
    tools = Path(__file__).resolve().parent
    root = tools.parent
    master = root/'SubstanceNet'
    target = root/'SubstanceNet_HRSA.zip'
    files = {'__main__.py':(tools/'run_hrsa.py').read_bytes()}
    for name in ('hrsa_routes','apply_drain','apply_format_support','run_fcc_remaining',
                 'fcc_batch_cache','fcc_reclaim','acs_dependencies','fcc_reporting',
                 'reconcile_reporting','fcc_space','transport_release'):
        files[name+'.py'] = (tools/(name+'.py')).read_bytes()
    for name in (READER,'substancenet_master_fcc_bindings.py'):
        files[name] = (master/name).read_bytes()
    hashes = {READER:dict(after=sha(files[READER]))}
    for name in (BATCH,DISPATCH):
        updated = before_profiles(name,(master/name).read_bytes())
        prior = updated
        for _,anchor,insert in EDITS[name]:
            block = (insert+anchor).encode()
            if prior.count(block)!=1:
                raise ValueError('Missing exact HRSA route in '+name)
            prior = prior.replace(block,anchor.encode())
        if extend(name,prior)!=updated or extend(name,updated)!=updated:
            raise ValueError('Reader update is not reproducible')
        hashes[name] = dict(before=sha(prior),after=sha(updated))
    files['HRSA_MANIFEST.json'] = json.dumps(hashes,sort_keys=True).encode()
    with ZipFile(target,'w') as z:
        for name,data in sorted(files.items()):
            if name.endswith('.py'):
                compile(data,name,'exec')
            info = ZipInfo(name,(2026,12,18,0,0,0))
            info.external_attr = 0o100644 << 16
            z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(target) as z:
        if z.testzip():
            raise ValueError('Invalid HRSA package')
    print(sha(target.read_bytes()),target.name,target.stat().st_size)


if __name__=='__main__':
    build()
