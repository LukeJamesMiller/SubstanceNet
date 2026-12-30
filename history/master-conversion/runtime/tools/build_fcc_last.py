from pathlib import Path as P
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
from hashlib import sha256
import json
r=P(__file__).resolve().parents[1]
t=r/'tools'
z=r/'SubstanceNet_FCC_Last.zip'
with ZipFile(z,'w') as archive:
    def add(name,data):
        if name.endswith('.py'):compile(data,name,'exec')
        assert str(r.parent).encode() not in data
        info=ZipInfo(name,(2026,12,18,0,0,0))
        info.external_attr=0o100644 << 16
        archive.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    add('__main__.py',(t/'run_fcc_last.py').read_bytes())
    for name in ['run_fcc_remaining.py','apply_format_support.py','fcc_batch_cache.py','fcc_reclaim.py','acs_dependencies.py',
                 'fcc_reporting.py','reconcile_reporting.py','fcc_space.py','transport_release.py',
                 'FCC_MANIFEST.json','ACS_REPAIR_MANIFEST.json']:
        add(name,(t/name).read_bytes())
    add('substancenet_master_fcc_bindings.py',(r/'SubstanceNet/substancenet_master_fcc_bindings.py').read_bytes())
    add('substancenet_master_catalog.py',(r/'SubstanceNet/substancenet_master_catalog.py').read_bytes())
with ZipFile(z) as a:
    assert not a.testzip()
    for name,entry in json.loads(a.read('FCC_MANIFEST.json'))['files'].items():
        assert sha256((r.parent/name).read_bytes()).hexdigest()==entry['after']
print(sha256(z.read_bytes()).hexdigest(),z.stat().st_size)
