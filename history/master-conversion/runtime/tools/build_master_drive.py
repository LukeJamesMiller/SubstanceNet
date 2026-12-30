"""Build a deterministic executable ZIP. Include the additive CMS source-map repair."""
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def build():
    tools = Path(__file__).resolve().parent
    target = tools.parent/'SubstanceNet_Master_Drive.zip'
    paths = {'__main__.py':'finalize_master.py','README.txt':'master_drive_readme.txt'}
    paths['substancenet_master_cms_links.py']='../SubstanceNet/substancenet_master_cms_links.py'
    for name in ('cms_source_update','master_drive','master_volumes','read_master','apply_format_support'):
        paths[name+'.py'] = name+'.py'
    with ZipFile(target,'w') as z:
        for name,source in sorted(paths.items()):
            data = (tools/source).read_bytes()
            if name.endswith('.py'):
                compile(data,name,'exec')
            item = ZipInfo(name,(2026,12,18,0,0,0))
            item.external_attr = 0o100644 << 16
            z.writestr(item,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(target) as z:
        if z.testzip() or set(z.namelist())!=set(paths):
            raise ValueError('Failed to build the private master transfer ZIP')
    print(hashlib.sha256(target.read_bytes()).hexdigest(),target.name,target.stat().st_size)


if __name__=='__main__':
    build()
