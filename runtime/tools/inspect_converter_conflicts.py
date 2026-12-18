"""Read only the converter edits needed to reconcile the native readers.

Use the verified installation ZIP already downloaded on the droplet. No network,
Git operations, source execution, checkout writes or model calls are needed.
"""
from collections import Counter
from difflib import SequenceMatcher
from hashlib import sha256
import io
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ARCHIVE = 'SubstanceNet_Agent_Install.zip'
ARCHIVE_DIGEST = 'd4f14060bda63e754db84d34c7611a6c7048288236e2e3ce0b5f9267d011812d'
MODULES = ('batch', 'coverage', 'data', 'dispatch')
MAX_BYTES = 1024 * 1024
SENSITIVE = re.compile(
    r'(?i)-----BEGIN .*?PRIVATE KEY|(?:sk-|gh[pousr]_|github_pat_|AIza|AKIA)[\w-]{12,}'
    r'|(?:password|passwd|api[_-]?key|cookie|authorization|secret|credential|access[_-]?token|bearer|private[_-]?key)'
    r'|(?:https?|ssh|s3|postgres(?:ql)?|mysql)://|[?&](?:token|sig|key|X-Amz-Signature)='
    r'|[A-Za-z0-9_+/-]{45,}={0,2}|[\w.+-]+@[\w.-]+\.[A-Za-z]+|(?:\d{1,3}\.){3}\d{1,3}'
    r'|[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]')


def safe_read(path):
    if path.resolve() != path or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError('Use a regular file at the expected location.')
    return path.read_bytes()


def package(home):
    # No archive paths are extracted or executed. Ignore previous attempts.
    for path in sorted(home.glob('substancenet-install.*/'+ARCHIVE)):
        try:
            content = safe_read(path)
        except (ValueError, OSError):
            continue
        if sha256(content).hexdigest() == ARCHIVE_DIGEST:
            return content
    raise ValueError('Could not find the verified GitHub install ZIP under this home directory.')


def lines(raw):
    return raw.decode('utf-8-sig').replace('\r\n','\n').splitlines(keepends=True)


def changes(base, new):
    return [(a,b,c,d) for tag,a,b,c,d in SequenceMatcher(None,base,new,autojunk=False).get_opcodes()
            if tag != 'equal']


def weight(edits):
    return sum(b-a+d-c for a,b,c,d in edits)


def show(line):
    if SENSITIVE.search(line.rstrip('\n')):
        return '[sensitive or long literal withheld]'
    return line.rstrip('\n')[:450]


def inspect_module(name, installed, archive):
    key = 'runtime/SubstanceNet/substancenet_master_' + name + '.py'
    live = lines(installed)
    target = lines(archive.read(key))
    sources = []
    for label in ('base','root-base'):
        basis = lines(archive.read(label+'/'+key))
        delta = changes(basis,live)
        sources.append((weight(delta),label,basis,delta))
    count,label,base,delta = min(sources,key=lambda x:x[0])
    proposed = changes(base,target)
    print('\n'+name,sha256(installed).hexdigest(),label,'hunks',len(delta))
    # Select every local edit touching an incoming edit, including neighboring
    # insertions. Include small independent edits when the full patch is short.
    overlapping,other = [],[]
    for edit in delta:
        a,b,c,d = edit
        if any(a <= j+2 and i <= b+2 for i,j,_,_ in proposed):
            overlapping.append(edit)
        else:
            other.append(edit)
    print('Overlaps',len(overlapping),'other edits',len(other))
    if not delta:
        print('Only encoding or newline differences.')
    selected = overlapping + (other if count <= 75 and len(delta)<=25 else [])
    if not selected and delta:
        selected = sorted(delta,key=lambda edit:min(
            (min(abs(edit[0]-j),abs(edit[1]-i)) for i,j,_,_ in proposed),default=0))[:5]
    remaining = 6100
    budget = max(200, remaining // max(1,len(selected)))
    skipped = Counter()
    for a,b,c,d in selected:
        if remaining <= 0:
            skipped['hunks']+=1
            continue
        print(f'@@ old {a+1},{b-a} live {c+1},{d-c} @@')
        # The old lines are recoverable from the pinned ZIP. Only new lines
        # are needed to reconstruct an edit. Never display unrelated context.
        added=live[c:d]
        if not added:
            print('[deletion]')
            continue
        used=0
        for index,line in enumerate(added):
            printed='+'+show(line)
            if used > budget and len(added)-index>2:
                skipped['lines']+=1
                continue
            if remaining < len(printed):
                skipped['lines']+=1
                continue
            print(printed)
            remaining-=len(printed)+1
            used+=len(printed)+1
    if skipped:
        print('Withheld for length',dict(skipped))


def main():
    home = Path.home().resolve()
    folder=home/'SubstanceNet'
    print('BEGIN SUBSTANCENET CONVERTER REPORT')
    with ZipFile(io.BytesIO(package(home))) as archive:
        for name in MODULES:
            raw=safe_read(folder / ('substancenet_master_'+name+'.py'))
            inspect_module(name,raw,archive)
    print('END SUBSTANCENET CONVERTER REPORT')


if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError,KeyError) as exc:
        sys.exit('Read-only check stopped. '+str(exc))
