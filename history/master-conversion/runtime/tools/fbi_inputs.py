"""Read pinned FBI inputs from the checkout, both existing caches, Git or GitHub.

The caller holds the stopped controller and coordinator locks. A temporary
download lives only for the lifetime of its context. Never mutate the cache.
"""
from contextlib import ExitStack, contextmanager
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from substancenet_master_fbi_bindings import (BINDINGS, HELP_NAME, HELP_SHA256,
                                               HELP_SIZE, PREFIX, REV)

REPO = 'LukeJamesMiller/SubstanceNet'
MIB = 2**20


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def _trusted(url):
    target = urlsplit(url)
    return target.scheme == 'https' and target.netloc in {
        'github.com','api.github.com','raw.githubusercontent.com',
        'release-assets.githubusercontent.com','objects.githubusercontent.com',
        'github-releases.githubusercontent.com'}


class _Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require(_trusted(newurl), 'Unexpected GitHub download host')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def _identity(path):
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _check_binding(b):
    _require(BINDINGS.get(b.asset_id) == b, 'Expected a frozen FBI selector')


class Inputs:
    def __init__(self, home, work, unchanged=None):
        self.home, self.work = Path(home).resolve(), Path(work).resolve()
        self.repo = self.home/'SubstanceNet'
        self.unchanged = unchanged or (lambda: None)
        key = hashlib.sha256(str(self.work).encode()).hexdigest()[:20]
        self.caches = (self.home/'.substancenet-runtime'/('master-cache-'+key),
                       self.work/'inputs/cache/objects')

    def _space(self, size):
        path = self.work/'parallel_controls.json'
        reserve = 512*MIB
        if os.path.lexists(path):
            _require(path.resolve()==path and path.is_file(),'Unexpected master controls')
            reserve = max(reserve,int(json.loads(path.read_bytes()).get('disk_reserve_bytes',reserve)))
        _require(shutil.disk_usage(self.home).free >= size+reserve+128*MIB,
                 f'Insufficient primary space for {size:,} FBI input bytes plus reserve')

    def _read(self, src, size, dest=None):
        digest, total = hashlib.sha256(), 0
        while total <= size:
            self.unchanged()
            block = src.read(min(MIB, size-total+1))
            if not block:
                break
            total += len(block)
            _require(total <= size, 'Oversized FBI input')
            digest.update(block)
            if dest is not None:
                dest.write(block)
        return total, digest.hexdigest()

    def _git(self, path, rel, size, sha):
        # Never substitute the current branch for the pinned input revision.
        if self.repo.resolve()!=self.repo or not (self.repo/'.git').is_dir():
            return False
        spec = REV+':'+rel
        cmd = ['git','-C',str(self.repo),'cat-file']
        opts = dict(stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45,
                    env=dict(os.environ,GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0'))
        info = subprocess.run(cmd+['-s',spec],stdout=subprocess.PIPE,**opts)
        if info.returncode:
            return False
        _require(info.stdout.strip()==str(size).encode(), 'Frozen Git object size differs for '+rel)
        self.unchanged()
        with path.open('xb') as dest:
            result = subprocess.run(cmd+['blob',spec],stdout=dest,**opts)
        if result.returncode:
            return False
        with path.open('rb') as src:
            _require(self._read(src,size)==(size,sha),'Frozen Git digest differs for '+rel)
        return True

    def _remote(self, path, urls, size, sha):
        opener = build_opener(_Redirect)
        for attempt in range(3):
            self.unchanged()
            self._space(size)
            url = urls[min(attempt,len(urls)-1)]
            _require(_trusted(url), 'Unexpected GitHub input URL')
            request = Request(url,headers={'User-Agent':'SubstanceNet-FBI',
                              'Accept':'application/octet-stream','Accept-Encoding':'identity'})
            try:
                with opener.open(request,timeout=45) as response, path.open('wb') as dest:
                    _require(response.status==200 and _trusted(response.geturl()),
                             'Expected a complete GitHub source object')
                    length = response.headers.get('Content-Length')
                    _require(length is None or int(length)==size, 'GitHub length differs for '+path.name)
                    length, value = self._read(response,size,dest)
                    if length < size:
                        raise ConnectionError('Short GitHub response')
                    _require(value==sha, 'GitHub digest differs for '+path.name)
                return
            except (URLError, TimeoutError, ConnectionError, HTTPException) as error:
                status = error.code if isinstance(error,HTTPError) else None
                if isinstance(error,HTTPError):
                    error.close()
                if attempt==2 or (status in (400,401,403,404) and attempt+1>=len(urls)):
                    reason = f'HTTP {status}' if status else type(error).__name__
                    raise ValueError(f'GitHub retrieval failed for {path.name} ({reason})') from None
                time.sleep(2**attempt)

    @contextmanager
    def _input(self, rel, size, sha, release=None):
        self.unchanged()
        _require(rel.startswith(PREFIX) and '..' not in Path(rel).parts and not Path(rel).is_absolute(),
                 'Unexpected FBI input path')
        for source in (self.repo/rel, *(root/sha for root in self.caches)):
            if source.resolve()!=source or not source.is_file() or source.stat().st_size!=size:
                continue
            before = _identity(source)
            with source.open('rb') as src:
                if self._read(src,size)!=(size,sha):
                    continue
            _require(_identity(source)==before, 'FBI input changed during verification')
            yield source
            self.unchanged()
            _require(source.resolve()==source and _identity(source)==before,'FBI input changed during use')
            return
        self._space(size)
        with TemporaryDirectory(prefix='.substancenet-fbi-',dir=self.home) as folder:
            path = Path(folder)/Path(rel).name
            if release is not None:
                # The catalog predates publication of the named release tags.
                urls = (f'https://github.com/{REPO}/releases/download/first-2025-12-fbi-{release.label.lower()}/{release.name}',
                        f'https://api.github.com/repos/{REPO}/releases/assets/{release.release_id}')
                print(f'FBI input | GitHub release {release.name} | {size:,} bytes',flush=True)
                self._remote(path,urls,size,sha)
            elif not self._git(path,rel,size,sha):
                self._remote(path,(f'https://raw.githubusercontent.com/{REPO}/{REV}/{rel}',),size,sha)
            before = _identity(path)
            self.unchanged()
            yield path
            self.unchanged()
            _require(_identity(path)==before,'Temporary FBI input changed during use')

    def archive(self,b):
        _check_binding(b)
        _require(b.version==1, 'Only legacy FBI records need an original ZIP')
        return self._input(b.source,b.archive_size,b.archive_sha256,b)

    def checks(self,b):
        _check_binding(b)
        with self._input(b.checks,b.checks_size,b.checks_sha256) as path:
            return path.read_bytes()

    @contextmanager
    def parts(self,b):
        _check_binding(b)
        with ExitStack() as stack:
            yield tuple(stack.enter_context(self._input(p.path,p.size,p.sha256)) for p in b.parts)

    def layout(self):
        return self._input(PREFIX.rstrip('/')+'/'+HELP_NAME,HELP_SIZE,HELP_SHA256)


def archive(home,work,b,unchanged=None):
    return Inputs(home,work,unchanged).archive(b)


def parts(home,work,b,unchanged=None):
    return Inputs(home,work,unchanged).parts(b)


def checks(home,b,unchanged=None):
    return Inputs(home,home/'.substancenet-runtime/parquet-master',unchanged).checks(b)


def help_bytes(home,work,unchanged=None):
    with Inputs(home,work,unchanged).layout() as path:
        return path.read_bytes()
