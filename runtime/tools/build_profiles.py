"""Build the executable profile update from the checked-in reader and route insertions."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib
import json

from profile_routes import BATCH, DISPATCH, RECONCILE, READER, before_profiles, extend


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def build():
    tools = Path(__file__).resolve().parent
    root = tools.parent
    master = root/'SubstanceNet'
    target = root/'SubstanceNet_Profiles.zip'
    files = {'__main__.py':(tools/'run_profiles.py').read_bytes()}
    for name in ('profile_routes','apply_drain','apply_format_support','run_fcc_remaining',
                 'fcc_batch_cache','fcc_reclaim','acs_dependencies','fcc_reporting',
                 'reconcile_reporting','fcc_space','transport_release'):
        files[name+'.py'] = (tools/(name+'.py')).read_bytes()
    for name in (READER,'substancenet_master_fcc_bindings.py'):
        files[name] = (master/name).read_bytes()
    hashes = {READER:dict(after=sha(files[READER]))}
    for name in (BATCH,DISPATCH,RECONCILE):
        updated = (master/name).read_bytes()
        prior = before_profiles(name,updated)
        if extend(name,prior)!=updated or extend(name,updated)!=updated:
            raise ValueError('Reader update is not reproducible')
        hashes[name] = dict(before=sha(prior),after=sha(updated))
    files['PROFILE_MANIFEST.json'] = json.dumps(hashes,sort_keys=True).encode()
    with ZipFile(target,'w') as z:
        for name,data in sorted(files.items()):
            if name.endswith('.py'):
                compile(data,name,'exec')
            info = ZipInfo(name,(2026,12,18,0,0,0))
            info.external_attr = 0o100644 << 16
            z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(target) as z:
        if z.testzip():
            raise ValueError('Invalid PROFILE package')
    print(sha(target.read_bytes()),target.name,target.stat().st_size)


if __name__=='__main__':
    build()
