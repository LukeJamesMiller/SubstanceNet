"""Private, create-only Google Drive delivery using the installed Drive account."""
import hashlib
import http.client
import json
import os
import re
import shutil
import time
import urllib.parse

from master_volumes import MIB, encoded, one_file, require, save

HOST = 'www.googleapis.com'
REMOTE = 'substancenet_drive'
CHUNK = 32*MIB
RETRY = (408,429,500,502,503,504)
FOLDER = 'application/vnd.google-apps.folder'


def private(adapter, info):
    active = [p for p in adapter._permissions(info) if not p.get('deleted') and p.get('view')!='metadata']
    require(not info.get('trashed') and info.get('ownedByMe') and active and
            all(p['type']=='user' and p['role']=='owner' for p in active),
            'Destination is not verified owner-only. Nothing further will be sent.')


def new_id(adapter):
    [identity] = adapter._request('GET','/files/generateIds',parameters={'count':1,'space':'drive'})['ids']
    require(re.fullmatch(r'[-_a-zA-Z0-9]+',identity),'Unexpected Drive object ID')
    return identity


def reserved(adapter,path):
    if not path.exists():
        save(path,{'id':new_id(adapter)})
    return json.loads(path.read_bytes())['id']


def existing(adapter,identity):
    try:
        return adapter._metadata(identity)
    except RuntimeError as error:
        if getattr(error,'status',None)==404:
            return None
        raise


def drive_connection(home, directory):
    from substancenet_master_catalog import DRIVE_ROOT
    import substancenet_storage_finish as storage
    storage.load_embedded_modules()
    import substancenet_drive_transfer as drive
    if not shutil.which('rclone') and (home/'.local/bin/rclone').is_file():
        os.environ['PATH']=str(home/'.local/bin')+os.pathsep+os.environ.get('PATH','')
    adapter = drive.DriveTransfer(REMOTE,DRIVE_ROOT,directory)
    adapter.folder_info()
    return adapter


def destination(adapter, name, plan_id, directory):
    """A dedicated child only. Never patch an existing folder or the configured root."""
    root = adapter.folder_id
    state = directory/'destination.json'
    found = adapter._find_named(root,name)
    require(len(found)<=1,'Duplicate master folders on Drive. Stopping.')
    key = directory/'folder.reserved'
    if not found and key.exists():
        recovered = existing(adapter,reserved(adapter,key))
        if recovered:
            found.append(recovered)
    if not found:
        request = {'id':reserved(adapter,key),'name':name,'mimeType':FOLDER,'parents':[root],
                   'appProperties':{'substanceNetMaster':plan_id}}
        require(not state.exists(),'Prior destination missing or moved. Check the saved Drive folder.')
        adapter._request('POST','/files',parameters={'fields':'id'},body=request)
        identity = request['id']
        info = adapter._metadata(identity)
        if info['capabilities'].get('canDisableInheritedPermissions') and not info.get('inheritedPermissionsDisabled'):
            adapter._request('PATCH','/files/'+identity,parameters={'fields':'id'},
                             body={'inheritedPermissionsDisabled':True})
    else:
        identity = found[0]['id']
    info = adapter._metadata(identity)
    check_folder(adapter,info,name,plan_id)
    record = dict(folder=identity,plan=plan_id,name=name)
    if state.exists():
        require(json.loads(state.read_bytes())==record,'Master destination changed. No upload.')
    else:
        save(state,record)
    return identity


def check_folder(adapter, info, name, plan_id):
    require(info['name']==name and info['mimeType']==FOLDER and info.get('parents')==[adapter.folder_id]
            and info.get('capabilities',{}).get('canAddChildren')
            and info.get('appProperties',{}).get('substanceNetMaster')==plan_id,
            'Drive folder is unrelated, changed or no longer writable. No overwrite.')
    private(adapter,info)


def chunks(obj):
    block = bytearray()
    for data in obj.chunks():
        block.extend(data)
        while len(block)>=CHUNK:
            yield bytes(block[:CHUNK])
            del block[:CHUNK]
    if block:
        yield bytes(block)


class Session:
    def __init__(self,adapter):
        self.adapter = adapter
        self.connection = http.client.HTTPSConnection(HOST,timeout=180)

    def close(self):
        self.connection.close()

    def http(self,method,path,data,headers):
        token = self.adapter._authorization()
        headers = {**headers,'Authorization':'Bearer '+token,'Content-Length':str(len(data))}
        try:
            self.connection.request(method,path,body=data,headers=headers)
            reply = self.connection.getresponse()
            result = reply.status,reply.getheader('Location'),reply.getheader('Range')
            body = reply.read()
        except (OSError,http.client.HTTPException):
            self.close()
            return 503,None,None
        status = result[0]
        if status==403:
            try:
                reason = json.loads(body)['error']['errors'][0]['reason']
            except (ValueError,IndexError,KeyError,TypeError):
                reason = 'forbidden'
            if reason in ('rateLimitExceeded','userRateLimitExceeded'):
                return 429,None,None
            if reason in ('storageQuotaExceeded','dailyLimitExceeded','insufficientPermissions'):
                raise RuntimeError('Drive upload refused. '+reason)
        return result

    def start(self,metadata,size):
        code,url,_ = self.http('POST','/upload/drive/v3/files?uploadType=resumable&fields=id',
                     encoded(metadata),{'Content-Type':'application/json; charset=UTF-8',
                     'X-Upload-Content-Type':'application/octet-stream','X-Upload-Content-Length':str(size)})
        if code!=200:
            raise ConnectionError('Drive upload initiation returned HTTP '+str(code))
        uri = urllib.parse.urlsplit(url or '')
        require(uri.scheme=='https' and uri.netloc==HOST and uri.path.startswith('/upload/drive/'),
                'Unexpected Drive upload destination')
        self.path = uri.path+'?'+uri.query
        self.size = size

    def put(self,offset,data):
        end = offset+len(data)
        status_only = False
        for attempt in range(8):
            if attempt:
                time.sleep(min(2**(attempt-1),30))
            content = b'' if status_only else data
            position = '*' if status_only else f'{offset}-{end-1}'
            code,_,ack = self.http('PUT',self.path,content,{'Content-Range':f'bytes {position}/{self.size}',
                                                    'Content-Type':'application/octet-stream'})
            if code in (200,201):
                require(end==self.size,'Early Drive completion')
                return
            if code in RETRY:
                status_only = True
                continue
            if code!=308:
                raise ConnectionError('Drive upload returned HTTP '+str(code))
            match = re.fullmatch(r'bytes=0-(\d+)',ack or '')
            require(match or not ack,'Invalid Drive byte range')
            next_byte = int(match[1])+1 if match else 0
            require(offset<=next_byte<=end,'Drive position outside the current chunk')
            if next_byte==end and end<self.size:
                return
            data = data[next_byte-offset:]
            offset = next_byte
            status_only = next_byte==self.size
        raise ConnectionError('Drive did not confirm the current upload chunk')


def check_remote(adapter,info,parent,receipt):
    private(adapter,info)
    key = receipt['name']
    require(info['name']==key and info['id']==receipt['id'] and info['parents']==[parent]
            and int(info.get('size',-1))==receipt['bytes']
            and info.get('appProperties',{}).get('substanceNetMaster')==receipt['plan'],
            'Unexpected Drive file or size for '+key)
    require(info.get('sha256Checksum') or info.get('md5Checksum'),'No Drive digest for '+key)
    for algorithm in ('sha256','md5'):
        actual = info.get(algorithm+'Checksum')
        if actual:
            require(actual==receipt[algorithm],'Drive checksum mismatch for '+key)


def transfer(obj,adapter,folder,plan_id,directory,guard,progress):
    """Resume only a matching object. Never replace an existing Drive file."""
    local = directory/(obj.name+'.receipt')
    known = json.loads(local.read_bytes()) if local.exists() else None
    if known:
        require(known['plan']==plan_id and known['name']==obj.name and known['bytes']==obj.size,
                'Local transfer receipt changed '+obj.name)
        guard()
        check_remote(adapter,adapter._metadata(known['id']),folder,known)
        return known
    key = directory/(obj.name+'.reserved')
    for attempt in range(4):
        guard()
        hits = adapter._find_named(folder,obj.name)
        require(len(hits)<=1,'Duplicate name in transfer folder '+obj.name)
        if not hits and key.exists():
            recovered = existing(adapter,reserved(adapter,key))
            if recovered:
                hits.append(recovered)
        if hits:
            private(adapter,hits[0])
            require(hits[0]['name']==obj.name and hits[0]['parents']==[folder] and
                    hits[0].get('appProperties',{}).get('substanceNetMaster')==plan_id,
                    'Unrecognized object on Drive '+obj.name)
        # If the process exited between the final PUT and recording its receipt,
        # reconstruct the digest once from local bytes. Never trust the name alone.
        identity = hits[0]['id'] if hits else reserved(adapter,key)
        session = None if hits else Session(adapter)
        sha,md5 = hashlib.sha256(),hashlib.md5(usedforsecurity=False)
        sent = 0
        try:
            if session:
                session.start({'id':identity,'name':obj.name,'parents':[folder],
                              'appProperties':{'substanceNetMaster':plan_id}},obj.size)
            for data in chunks(obj):
                guard()
                sha.update(data)
                md5.update(data)
                if session:
                    session.put(sent,data)
                sent += len(data)
                progress(sent)
            require(sent==obj.size,'Wrong byte count for '+obj.name)
            receipt = dict(name=obj.name,plan=plan_id,id=identity,bytes=sent,
                           sha256=sha.hexdigest(),md5=md5.hexdigest())
            check_remote(adapter,adapter._metadata(identity),folder,receipt)
            save(local,receipt)
            return receipt
        except ConnectionError as e:
            if attempt==3:
                raise
            print(f'{e}. Checking {obj.name} before retry {attempt+1}.',flush=True)
            time.sleep(5*(attempt+1))
        finally:
            if session:
                session.close()
    raise RuntimeError('Drive upload stopped')


def deliver(adapter,directory,folder_name,plan_id,objects,summary,guard):
    guard()
    folder = destination(adapter,folder_name,plan_id,directory)
    print('Google Drive | https://drive.google.com/drive/folders/'+folder,flush=True)
    def active():
        guard()
        check_folder(adapter,adapter._metadata(folder),folder_name,plan_id)
    def confirm(receipts):
        active()
        for receipt in receipts:
            check_remote(adapter,adapter._metadata(receipt['id']),folder,receipt)
    def locate():
        entries = {}
        token = None
        while True:
            opts = {'q':f"'{folder}' in parents and trashed = false",'pageSize':1000,
                    'fields':'nextPageToken,files(id,name,size,parents,appProperties,trashed,ownedByMe,sha256Checksum,md5Checksum,permissions(type,role,view,deleted))'}
            if token:
                opts['pageToken']=token
            page = adapter._request('GET','/files',parameters=opts)
            for item in page.get('files',[]):
                require(item['name'] not in entries,'Duplicate remote file '+item['name'])
                entries[item['name']]=item
            token = page.get('nextPageToken')
            if not token:
                return entries
    entries = locate()
    names = {o.name for o in objects}
    require(len(names)==len(objects) and not (entries.keys()-names-{'COMPLETE.json'}),
            'Duplicate or unrelated objects in master transfer')
    require('COMPLETE.json' not in entries or names<=entries.keys(),'Previously finished upload lost a file')
    todo = sum(o.size for o in objects if o.name not in entries)
    quota = json.loads(adapter._small_rclone(['about',REMOTE+':','--json']))
    free = quota.get('free')
    capacity = f'{free:,} bytes free' if free is not None else 'quota unspecified by Drive'
    print(f'Drive | {todo:,} bytes outstanding | {capacity}',flush=True)
    if free is not None and 'COMPLETE.json' not in entries:
        require(free>=todo+MIB,'Insufficient Drive storage. Local master retained.')
    total = sum(o.size for o in objects)
    finished,receipts = 0,[]
    last = time.monotonic()
    for number,obj in enumerate(objects,1):
        def progress(sent):
            nonlocal last
            if time.monotonic()-last>=45:
                print(f'Drive | {(finished+sent)/total:.1%} | {obj.name} | {sent:,}/{obj.size:,} bytes',flush=True)
                last=time.monotonic()
                active()
        active()
        receipt = transfer(obj,adapter,folder,plan_id,directory,guard,progress)
        receipts.append(receipt)
        finished+=obj.size
        print(f'Drive | {number}/{len(objects)} | {finished/total:.1%} | {obj.name} verified',flush=True)
    active()
    entries = locate()
    require(set(entries)-{'COMPLETE.json'}==names,'Missing or unexpected remote files before completion')
    for receipt in receipts:
        check_remote(adapter,entries[receipt['name']],folder,receipt)
    final = directory/'COMPLETE.json'
    save(final,dict(summary,plan=plan_id,verified_files=receipts,verified_bytes=total,
                    state='complete',method='Local stream digests matched Drive metadata'))
    last_receipt = transfer(one_file(final),adapter,folder,plan_id,directory,guard,lambda n: None)
    confirm([last_receipt])
    print(f'COMPLETE | {len(receipts)+1} Drive files | {total+last_receipt["bytes"]:,} bytes | controller stopped',flush=True)
    print('Google Drive | https://drive.google.com/drive/folders/'+folder,flush=True)

