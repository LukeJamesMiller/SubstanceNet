"""Offline transfer tests. No droplet, Drive credentials or network required."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import master_drive as drive
from master_volumes import one_file


class Missing(RuntimeError):
    status = 404


class Drive:
    folder_id = 'ROOT'
    available = 1000000000
    shared = False
    def __init__(self):
        self.storage = {}
        self.uploads = []
        self.identities = 0

    def add(self,meta,data=None):
        item = dict(meta,ownedByMe=True,trashed=False,capabilities={'canAddChildren':True,
                    'canDisableInheritedPermissions':True})
        if data is not None:
            item.update(size=str(len(data)),sha256Checksum=hashlib.sha256(data).hexdigest(),
                        md5Checksum=hashlib.md5(data,usedforsecurity=False).hexdigest())
            self.uploads.append((item['name'],bytes(data)))
        self.storage[item['id']] = item
        return item

    def _metadata(self,identity):
        if identity not in self.storage:
            raise Missing('object absent')
        return self.storage[identity]

    def _permissions(self,info):
        permissions = [dict(type='user',role='owner')]
        if self.shared:
            permissions.append(dict(type='user',role='reader'))
        return permissions

    def _small_rclone(self,args):
        return json.dumps(dict(free=self.available))

    def _find_named(self,parent,name):
        return [x for x in self.storage.values() if x['name']==name and x['parents']==[parent]]

    def _request(self,method,path,parameters,body=None):
        if path=='/files/generateIds':
            self.identities+=1
            return dict(ids=[str(self.identities)])
        if method=='POST':
            return self.add(body)
        if method=='PATCH':
            item = self.storage[path.split('/')[-1]]
            if item.get('inheritedPermissionsDisabled'):
                raise AssertionError('Attempted changes to existing permissions')
            item.update(body)
            return item
        if method=='GET' and path=='/files':
            return {'files':[x for x in self.storage.values() if x['parents']!=['ROOT']]}
        raise AssertionError('unexpected Drive request')


class FakeSession:
    def __init__(self,adapter):
        self.drive = adapter
        self.data = bytearray()
    def start(self,meta,size):
        self.meta = meta
        self.size = size
    def put(self,offset,data):
        assert offset==len(self.data)
        self.data.extend(data)
        if len(self.data)==self.size:
            self.drive.add(self.meta,self.data)
    def close(self):
        pass


class Delivery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.adapter = Drive()
        for name in ('a','b'):
            (self.root/name).write_bytes(name.encode()*1000)
        self.objects = [one_file(self.root/name) for name in ('a','b')]
        self.guard = lambda:None

    def send(self):
        with patch.object(drive,'Session',FakeSession),patch.object(drive,'CHUNK',256),redirect_stdout(io.StringIO()):
            drive.deliver(self.adapter,self.root,'master','plan',self.objects,{'run':'run'},self.guard)

    def test_resume_after_process_exit(self):
        def stop():
            if len(self.adapter.uploads)==1:
                raise InterruptedError()
        self.guard = stop
        with self.assertRaises(InterruptedError):
            self.send()
        self.guard = lambda:None
        self.send()
        self.send()
        self.assertEqual([u[0] for u in self.adapter.uploads],['a','b','COMPLETE.json'])
        self.assertEqual(json.loads(self.adapter.uploads[-1][1])['verified_bytes'],2000)

    def test_lost_reply(self):
        real = FakeSession.put
        def lose(session,offset,data):
            real(session,offset,data)
            if len(session.data)==session.size:
                raise ConnectionError('Lost final reply')
        find = self.adapter._find_named
        self.adapter._find_named = lambda p,n: find(p,n) if p=='ROOT' else []
        with patch.object(FakeSession,'put',lose),patch.object(drive.time,'sleep'):
            self.send()
        self.assertEqual(len(self.adapter.uploads),3)
        self.assertEqual(self.adapter.identities,4)

    def test_changed_digest(self):
        def damage():
            if len(self.adapter.uploads)==1:
                self.adapter._find_named('1','a')[0]['sha256Checksum']='bad'
        self.guard = damage
        with self.assertRaisesRegex(ValueError,'checksum mismatch'):
            self.send()
        self.assertNotIn('COMPLETE.json',dict(self.adapter.uploads))

    def test_shared_folder(self):
        self.adapter.shared=True
        with self.assertRaisesRegex(ValueError,'owner-only'):
            self.send()
        self.assertFalse(self.adapter.uploads)

    def test_no_space(self):
        self.adapter.available=1024
        with self.assertRaisesRegex(ValueError,'Insufficient Drive'):
            self.send()
        self.assertFalse(self.adapter.uploads)

    def test_missing_verified_object(self):
        self.send()
        del self.adapter.storage['2']
        with self.assertRaisesRegex(ValueError,'lost a file'):
            self.send()
        self.assertEqual(len(self.adapter.uploads),3)

    def test_unknown_object(self):
        self.adapter.available=0
        with self.assertRaises(ValueError):
            self.send()
        self.adapter.available=100000000
        self.adapter.add(dict(name='a',id='other',parents=['1']))
        with self.assertRaisesRegex(ValueError,'Unrecognized'):
            self.send()
        self.assertFalse(self.adapter.uploads)


class Wire(unittest.TestCase):
    @patch.object(drive.time,'sleep')
    def test_partial_ack_and_status(self,sleep):
        s = drive.Session(None)
        responses = iter([(200,'https://www.googleapis.com/upload/drive/v3/files?test=1',None),
                          (503,None,None),(308,None,'bytes=0-2'),(308,None,'bytes=0-5'),(200,None,None)])
        calls = []
        def send(method,url,body,headers):
            calls.append((body,headers.get('Content-Range')))
            return next(responses)
        s.http = send
        s.start({},10)
        s.put(0,b'abcdef')
        s.put(6,b'ghij')
        self.assertEqual(calls[1:],[(b'abcdef','bytes 0-5/10'),(b'','bytes */10'),
                                    (b'def','bytes 3-5/10'),(b'ghij','bytes 6-9/10')])

    def test_unexpected_host(self):
        s = drive.Session(None)
        s.http = lambda *args:(200,'https://other.invalid/upload/drive/v3/files',None)
        with self.assertRaisesRegex(ValueError,'destination'):
            s.start({},100)


if __name__=='__main__':
    unittest.main()

