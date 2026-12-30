"""Build an executable FBI ZIP from the runtime subtree, including source modules and installer."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
from hashlib import sha256
import json

def build():
    runtime = Path(__file__).resolve().parents[1]
    tools = runtime/'tools'
    path = runtime/'SubstanceNet_FBI.zip'
    data = {}
    for name in ('fbi_bindings','fbi_ordinals','fbi_links','coverage','sources'):
        key = 'runtime/SubstanceNet/substancenet_master_'+name+'.py'
        data[key] = (runtime.parent/key).read_bytes()
    key = 'runtime/SubstanceNet_Next_Review_04/next_agent/original_outcomes.py'
    data[key] = (runtime.parent/key).read_bytes()
    data['FBI_MANIFEST.json'] = json.dumps({k:sha256(v).hexdigest() for k,v in data.items()},sort_keys=True).encode()
    for name in ('apply_fbi','apply_format_support','apply_drain','fbi_update','fbi_source_update','fbi_inputs'):
        data[name+'.py'] = (tools/(name+'.py')).read_bytes()
    data['substancenet_master_fcc_bindings.py'] = (runtime/'SubstanceNet/substancenet_master_fcc_bindings.py').read_bytes()
    data['__main__.py'] = b'from apply_fbi import main\nraise SystemExit(main())\n'
    with ZipFile(path,'w') as archive:
        for name,source in sorted(data.items()):
            if name.endswith('.py'):
                compile(source,name,'exec')
            info = ZipInfo(name,(2026,12,18,0,0,0))
            info.external_attr = 0o100644<<16
            archive.writestr(info,source,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(path) as archive:
        assert not archive.testzip()
    print(sha256(path.read_bytes()).hexdigest(),path.name,path.stat().st_size)

if __name__=='__main__':
    build()
