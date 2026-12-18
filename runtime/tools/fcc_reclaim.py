"""Release only completed, independently materialized ACS cache assemblies.

The caller holds the master stop, controller and workspace locks. The local
catalog, source mapping, receipts and all remote release parts stay in place.
"""
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from http.client import HTTPException
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from apply_format_support import STATE, TASK
from fcc_space import _readonly
from substancenet_master_fcc_bindings import REV
from transport_release import (_exclusive_part, _identity, _plain, _reader_conflict,
                               _registered, _require, _sync, _validate, _write)

REPO = 'LukeJamesMiller/SubstanceNet'


def part_record(part, year, filename):
    """Read only public release metadata and probe one byte of the named payload."""
    number = part['release_asset_id']
    _require(type(number) is int and number > 0, 'Invalid ACS asset number')
    url = f'https://api.github.com/repos/{REPO}/releases/assets/{number}'
    public = f'https://github.com/{REPO}/releases/download/first-2025-12-acs-summary-{year}/{filename}'
    headers = {'User-Agent':'SubstanceNet-retained-input', 'Accept':'application/vnd.github+json'}
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers=headers),timeout=15) as response:
                _require(response.status == 200, 'Release metadata unavailable')
                item = json.loads(response.read(65536))
            _require((item['id'],item['name'],item['state'],item['size'],item.get('digest'),item['browser_download_url'])
                     == (number,filename,'uploaded',part['size'],'sha256:'+part['sha256'],public),
                     'Release part differs from retained digest, length, name or ID')
            request = Request(public, headers={'Range':'bytes=0-0','Accept-Encoding':'identity',
                                              'User-Agent':'SubstanceNet-retained-input'})
            with urlopen(request,timeout=20) as response:
                size = part['size']
                valid = ((response.status == 206 and response.headers.get('Content-Range') == f'bytes 0-0/{size}')
                         or (response.status == 200 and response.headers.get('Content-Length') == str(size)))
                _require(valid and response.geturl().startswith('https://') and len(response.read(1))==1,
                         'Verified release bytes not available')
            return public
        except (HTTPError, URLError, TimeoutError, ConnectionError, HTTPException) as error:
            if attempt == 2 or (isinstance(error, HTTPError) and error.code not in (429,500,502,503,504)):
                raise ValueError('GitHub release accessibility could not be confirmed') from None
            time.sleep(2**attempt)


def recovery(home,route):
    """Pin the concatenation order using the same approved split restoration records."""
    year = route['year']
    raw = subprocess.check_output(['git','-C',str(home/'SubstanceNet'),'cat-file','blob',
                                   REV+':'+route['sidecar']],stderr=subprocess.DEVNULL,timeout=20)
    _require(hashlib.sha256(raw).hexdigest()==route['sidecar_sha256'], 'Frozen sidecar differs')
    doc = json.loads(raw)
    _require((doc['year'],doc['sha256'],doc['file_bytes'],len(doc['parts'])) ==
             (year,route['sha256'],route['size'],4),'Original archive binding changed')
    urls = []
    for i,(source,part) in enumerate(zip(doc['parts'],route['parts']),1):
        name = doc['file_name']+f'.part{i:04d}'
        _require((source['sha256'],source['file_bytes'],source['release_asset_id'],source['release_asset_name']) ==
                 (part['sha256'],part['size'],part['release_asset_id'],name), 'Different split recovery order')
        urls.append(part_record(part,year,name))
    return urls


def _release(home,work,marker,cache,route,unchanged):
    import acs_dependencies
    store = work/'inputs/cache'
    key = route['sha256']
    path = cache/key
    if not os.path.lexists(path):
        print('ACS',route['year'],'| no primary assembly to release',flush=True)
        return 0
    _require(not os.path.lexists(store/'objects'/key),'Other cache location present')
    lock = _plain(store/'locks'/(key+'.lock'))
    with lock.open('rb') as handle, _readonly(store/'cache.sqlite3') as db:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        identity = _registered(db,cache,route,part=True)
        count = acs_dependencies.verify(work,route,path,identity)
        _require(type(count) is int and count>0,'No independently saved output')
        unchanged()
        print('ACS',route['year'],'| checking four GitHub recovery parts for',
              f"{route['size']:,} cached bytes",flush=True)
        urls = recovery(home,route)
        # The cache identity, frozen sidecar, validated local output and each
        # live release digest are now known. Keep an independent recovery log.
        root = home/STATE/'parquet-master'/TASK/'next-agent/storage'
        _require(root.resolve()==root,'Unexpected storage receipt location')
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        record = root/f"acs-assembly-{route['year']}-{stamp}.json"
        _require(not os.path.lexists(record), 'Record already exists')
        free = shutil.disk_usage(cache).free
        evidence = dict(verified_utc=stamp, cache=str(path), revision=REV, recovery=route,
                        urls=urls, identity=identity, independent_outputs=count, released=False)
        _write(record,evidence)
        with _exclusive_part(path,identity) as guard:
            stat = path.lstat()
            _require(_identity(stat)==identity and stat.st_nlink==1 and path.resolve()==path,
                     'Cache identity changed')
            _plain(marker)
            unchanged()
            _require(not _reader_conflict(*guard),'Archive still in use or exclusive access unavailable')
            path.unlink()
        _sync(cache)
        delta = shutil.disk_usage(cache).free-free
        _write(record,dict(evidence,released=True,allocated=stat.st_blocks*512,free_change=delta))
        print(f"ACS {route['year']} | {count} independent outputs | released {stat.st_blocks*512:,} bytes "
              f"| free change {delta:+,}",flush=True)
        return stat.st_blocks*512


def reclaim(home,work,marker,routes,unchanged):
    _validate(routes)
    cache = home/'.substancenet-runtime'/('master-cache-'+hashlib.sha256(str(work).encode()).hexdigest()[:20])
    _require(cache.resolve()==cache and cache.is_dir(),'Unexpected primary cache')
    for route in routes:
        unchanged()
        try:
            _release(home,work,marker,cache,route,unchanged)
        except (ValueError,OSError,TypeError,KeyError,IndexError,sqlite3.Error,subprocess.SubprocessError) as error:
            reason = str(error)[:160] if type(error) is ValueError else type(error).__name__
            print('ACS', route['year'], '| no confirmed release |', reason,flush=True)
