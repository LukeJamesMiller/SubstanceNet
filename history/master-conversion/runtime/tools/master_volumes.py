"""Select only mapped members and stream deterministic, independent TAR volumes."""
from contextlib import closing
import csv
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import tarfile

MIB = 2**20
HASH = re.compile('[0-9a-f]{64}')
COLUMNS = ('source_row','table_id','record_namespace','source_document_id','alternate',
           'table_rows','manifest_archive','manifest_member','file_number','archive',
           'member','size_bytes','sha256')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def encoded(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()


def save(path, value):
    part = path.with_suffix(path.suffix+'.tmp')
    with part.open('wb') as f:
        f.write(encoded(value))
        f.flush()
        os.fsync(f.fileno())
    part.replace(path)


def readonly(path):
    return closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=30))


def signature(st):
    require(stat.S_ISREG(st.st_mode),'Expected a regular master file')
    return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)


def local(work, relative):
    require(relative and not Path(relative).is_absolute() and '..' not in Path(relative).parts,
            'Invalid master-relative file')
    p = work/relative
    require(p.resolve()==p,'Unexpected link in master file path')
    return p


@dataclass(frozen=True,slots=True)
class Member:
    path: Path
    name: str
    identity: tuple
    sha256: str = ''

    @property
    def size(self):
        return self.identity[2]

    def header(self):
        item = tarfile.TarInfo(self.name)
        item.size, item.mode, item.mtime = self.size,0o600,0
        return item.tobuf(format=tarfile.GNU_FORMAT)

    def chunks(self):
        with os.fdopen(os.open(self.path,os.O_RDONLY|os.O_NOFOLLOW),'rb') as f:
            require(signature(os.fstat(f.fileno()))==self.identity,'File changed before transfer '+self.name)
            sha = hashlib.sha256()
            if self.sha256:
                require(f.read(4)==b'PAR1','Invalid selected Parquet payload '+self.name)
                f.seek(0)
            while data:=f.read(2*MIB):
                if self.sha256:
                    sha.update(data)
                yield data
            require(signature(os.fstat(f.fileno()))==self.identity,'File changed during transfer '+self.name)
            require(not self.sha256 or sha.hexdigest()==self.sha256,'Parquet receipt mismatch '+self.name)


@dataclass
class Object:
    name: str
    members: list = field(default_factory=list)
    length: int = 0

    @property
    def size(self):
        if self.name.endswith('.tar'):
            return ((self.length+1024+10239)//10240)*10240
        return self.length

    def chunks(self):
        if not self.name.endswith('.tar'):
            yield from self.members[0].chunks()
            return
        for m in self.members:
            yield m.header()
            yield from m.chunks()
            yield bytes(-m.size%512)
        yield bytes(self.size-self.length)


def one_file(path, name=None):
    name = name or path.name
    m = Member(path,name,signature(path.lstat()))
    require(m.size>0,'Unexpected empty file '+name)
    return Object(name,[m],m.size)


class Volumes:
    def __init__(self):
        self.groups = {}
        self.objects = []

    def add(self, group, item, target):
        length = len(item.header()) + item.size + (-item.size%512)
        parts = self.groups.setdefault(group,[])
        if not parts or parts[-1].length+length+10240>target:
            name = group+('-'+str(len(parts)+1).zfill(4) if group!='source-map-extras' else '')+'.tar'
            obj = Object(name)
            parts.append(obj)
            self.objects.append(obj)
        obj = parts[-1]
        obj.members.append(item)
        obj.length += length
        return obj.name, item.name


def resolve_payload(home,work,locator,member):
    key = member['sha256']
    require(isinstance(key,str) and HASH.fullmatch(key),'Missing Parquet digest '+locator['table_id'])
    if member.get('path'):
        p = local(work,member['path'])
    else:
        p = Path(member['external_path'])
        roots = (work,home/'.substancenet-runtime',home/'.substancenet-private',
                 home/'SubstanceNet',home/'.substancenet-drive')
        require(locator['reader']['format']=='parquet' and p.is_absolute() and p.resolve()==p
                and any(p.is_relative_to(base) for base in roots)
                and (p.name==key or p.suffix.lower() in ('.parquet','.pq')),
                'Review external Parquet location for '+locator['table_id'])
    info = signature(p.lstat())
    require(info[2]==member['size_bytes'] and info[2]>=8,'Missing or truncated payload '+locator['table_id'])
    return p,info,key


def prepare(home,work,directory,entry,required,checkpoint,*,include_report=True):
    """Use the source map as an allowlist. Count rows in scan namespaces only."""
    volumes = Volumes()
    meta = entry['files']
    index = local(work,meta['index']['path'])
    totals = dict(tables=0,alternate_namespaces=0,rows=0,parquet_members=0,parquet_bytes=0,
                  manifest_bytes=0,referenced_members=0)
    objects = []
    for key,item in sorted(meta.items()):
        p = local(work,item['path'])
        info = signature(p.lstat())
        require(info[2]==item['size_bytes'],'Truncated source map member '+key)
        if key in ('index','documents_csv'):
            objects.append(one_file(p))
        else:
            require(key in ('locators','documents','unresolved','fbi_ddl_schema_reference_inventory'),
                    'Unexpected source map attachment '+key)
            volumes.add('source-map-extras',Member(p,item['path'],info),2**62)
    for name in ('master-entrypoint.json','acs-2016-alaska-county-reference.json',
                 'fbi-archive-associations-v1.json','master-product-verification.json'):
        p = local(work,name)
        if name=='master-product-verification.json' and (not include_report or not p.is_file()):
            continue
        volumes.add('source-map-extras',Member(p,name,signature(p.lstat())),2**62)
    mapped = set()
    csv_path = directory/'members.csv'
    temp = directory/'members.csv.new'
    with readonly(index) as db, temp.open('w',encoding='utf-8',newline='') as f:
        details = {k:json.loads(v) for k,v in db.execute('SELECT key,value FROM metadata')}
        require(details['generation']==entry['generation'] and details['input_revision']==entry['input_revision'],
                'Master and source map disagree')
        direct = details['fbi_archive_links']
        cms = details.get('cms_occurrence_links',{})
        attached = {}
        require(len(cms)==entry['counts'].get('cms_occurrence_associations',0),
                'Wrong number of CMS occurrence links')
        require(len(direct)==8 and sum(len(parts) for parts in direct.values())==15,
                'Expected 8 FBI archive links to 15 existing parts')
        out = csv.writer(f,lineterminator='\n')
        out.writerow(COLUMNS)
        last_id,parts = None,{}
        query = """SELECT table_id,payload,0 AS alt FROM tables
                   UNION ALL SELECT table_id,payload,1 FROM alternate_namespaces ORDER BY 1,3"""
        for n,(task,raw,alt) in enumerate(db.execute(query)):
            if not n%10000:
                checkpoint()
                print(f'Index | {n:,} namespaces located',flush=True)
            loc = json.loads(raw)
            row,namespace = int(loc['source_row']),loc['record_namespace']
            require(HASH.fullmatch(namespace) and task==loc['table_id'] and loc['data_files'],
                    'Invalid namespace or table '+task)
            if not alt:
                mapped.add(task)
                link = loc.get('cms_occurrence')
                if link:
                    alias = link['occurrence_table_id']
                    require(alias not in attached and link==cms.get(alias) and row==18
                            and link['record_namespace']==namespace and link['table_id']==task
                            and link['source_document_id']==loc['source_document_id']
                            and link['rows']==loc['row_count'] and link['first_native_ordinal']==loc['first_native_ordinal']
                            and link['private_sha256']==link['source_sha256'],
                            'CMS link does not resolve to the accepted part '+task)
                    attached[alias]=link
                last_id,parts = task,{}
                totals['tables']+=1
                totals['rows']+=loc['row_count']
            else:
                require(task==last_id,'Unpaired alternate '+task)
                totals['alternate_namespaces']+=1
            path = local(work,loc['table_manifest'])
            identity = signature(path.lstat())
            require(path.name=='TABLE.json' and list(identity)==loc['manifest_signature'],
                    'Changed table manifest '+task)
            manifest = Member(path,'manifests/'+namespace+'.json',identity)
            meta_archive,meta_member = volumes.add('manifests',manifest,256*MIB)
            totals['manifest_bytes']+=manifest.size
            for number,item in enumerate(loc['data_files'],1):
                p,info,key = resolve_payload(home,work,loc,item)
                if not alt:
                    name = f'data/{namespace}-{number:05d}.parquet'
                    member = Member(p,name,info,key)
                    archive,file = volumes.add(f'row-{row:02d}-part',member,2048*MIB)
                    parts[number] = archive,file,member.size,key
                    totals['parquet_bytes']+=member.size
                    totals['parquet_members']+=1
                    totals['referenced_members']+=int(bool(item.get('external_path')))
                archive,file,size,sha = parts[number]
                require((size,sha)==(info[2],key),'Alternate payload differs '+task)
                out.writerow((row,task,namespace,loc['source_document_id'],alt,loc['row_count'],
                              meta_archive,meta_member,number,archive,file,size,sha))
        require(all(set(tasks)<=mapped for tasks in direct.values()) and not (mapped & direct.keys()),
                'Incomplete or duplicate FBI link')
        require(all(totals[k]==entry['counts'][k] for k in ('tables','alternate_namespaces'))
                and totals['parquet_members']==entry['counts']['data_files'],'Map counts changed')
        require(attached==cms and not (cms.keys() & (mapped|direct.keys())) and cms.keys()<=required,
                'Missing, extra or duplicate CMS association')
        totals['cms_occurrence_associations']=len(cms)
        if cms:
            report = directory/'cms-occurrences.csv'
            with report.open('w',encoding='utf-8',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=sorted(next(iter(cms.values()))),lineterminator='\n')
                writer.writeheader()
                writer.writerows(cms[k] for k in sorted(cms))
            objects.append(one_file(report))
        missing = required-mapped-direct.keys()-cms.keys()
        require(not missing,f'{len(missing)} converted tables missing from map. First IDs {sorted(missing)[:4]}')
        require(not (mapped-required) and set(direct)<=required,'Uncredited table in map. No Drive upload.')
        totals['mapped_catalog_ids']=len(required)
        totals['fbi_archive_associations']=len(direct)
    temp.replace(csv_path)
    objects.append(one_file(csv_path))
    return totals,objects+sorted(volumes.objects,key=lambda o:o.name)

