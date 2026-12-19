"""Extend the installed source map in place, retaining every local modification."""
import json
from contextlib import closing
import sqlite3
from pathlib import Path
import stat
import tempfile

from apply_format_support import Change, checked, commit, current, digest
from master_volumes import local, readonly, require, save
import substancenet_master_cms_links as cms

SOURCES = 'substancenet_master_sources.py'
LINKS = 'substancenet_master_cms_links.py'
# Original anchor, inserted code, and whether the insertion precedes its anchor.
EDITS = (
    ('        signatures = _source_signatures(work, active_bindings)',
     '''        import substancenet_master_cms_links as cms_links
        cms_parts = cms_links.bindings(work) if input_revision == EVIDENCE_REVISION else {}
        if cms_parts:
            signatures[cms_links.KEY] = cms_links.signature(cms_parts)
''',False),
    ('''                index.execute("INSERT INTO metadata VALUES ('input_revision',?)", (_json(input_revision),))''',
     '''                if cms_parts:
                    if cms_links.bindings(work) != cms_parts:
                        raise MasterDataError("CMS occurrence identities changed during assembly")
                    cms_links.connect(index, cms_parts, attach=True)
''',True),
    ('        manifest = {"version": VERSION, "kind": "private_master_source_documents", "generation": generation,',
     '''        if cms_parts:
            result["counts"]["cms_occurrence_associations"] = len(cms_parts)
''',True),
    ('            mapped.update(_fbi_archives(work, index))',
     '''            import substancenet_master_cms_links as cms_links
            mapped.update(cms_links.connect(index, cms_links.bindings(work)))
''',False),
    ('                found = index.execute("SELECT payload FROM tables WHERE table_id=? OR master_table_id=?", (identifier, identifier)).fetchall()',
     '''                if not found and self.manifest["counts"].get("cms_occurrence_associations"):
                    from substancenet_master_cms_links import read as read_cms_links
                    association = read_cms_links(index).get(identifier)
                    if association:
                        found = index.execute("SELECT payload FROM tables WHERE table_id=? AND record_namespace=?",
                                              (association["table_id"], association["record_namespace"])).fetchall()
''',False),
    ('        result["source_document"] = document',
     '''        if locator.get("cms_occurrence"):
            result["cms_occurrence"] = locator["cms_occurrence"]
''',False),
)


def update(source):
    text = source.decode('utf-8')
    # Only the reviewed insertion points qualify. Do not replace surrounding code.
    original = text
    if 'substancenet_master_cms_links' in text:
        for _,extra,_ in EDITS:
            require(text.count(extra)==1,'Existing CMS update is partial or edited. Local code retained.')
            text = text.replace(extra,'',1)
    for anchor,extra,before in EDITS:
        anchor+='\n'
        require(text.count(anchor)==1,'Cannot identify source map step '+anchor.strip()[:70])
        text = text.replace(anchor,extra+anchor if before else anchor+extra,1)
    if 'substancenet_master_cms_links' in original:
        require(original==text,'CMS insertions differ. Local code retained.')
    compile(text,SOURCES,'exec')
    return text.encode('utf-8')


def preflight(work,required,entry):
    """Identify the actual IDs missing from the old map before installing any code."""
    with readonly(local(work,entry['files']['index']['path'])) as index:
        physical = {k for k, in index.execute("SELECT table_id FROM tables")}
        fbi = set(json.loads(index.execute("SELECT value FROM metadata WHERE key='fbi_archive_links'").fetchone()[0]))
        old = cms.read(index)
        aliases = required-physical-fbi
        print(f'Coverage | {len(required):,} credited | {len(physical):,} scan tables | {len(fbi)} FBI links '
              f'| {len(aliases)} other occurrences',flush=True)
        expected = {r[0] for r in cms.PAIRS}
        if aliases!=expected:
            print('Unexpected gaps |',sorted(aliases-expected)[:8],flush=True)
            print('Expected occurrences absent from gap |',sorted(expected-aliases)[:8],flush=True)
        require(aliases==expected and not (physical&fbi) and len(fbi)==8 and (physical|fbi)<=required,
                'The difference is not exactly the 20 CMS catalog occurrences. Kept the previous map.')
        links = cms.bindings(work)
        require(set(links)==aliases,'The installed occurrence resolver did not confirm the 20 CMS IDs.')
        # Exercise attachment on a small, private in-memory copy of the 20 target rows.
        if old:
            cms.connect(index,links)
        else:
            with closing(sqlite3.connect(':memory:')) as stage:
                stage.executescript("""CREATE TABLE tables(table_id TEXT PRIMARY KEY,source_document_id TEXT,payload TEXT);
                     CREATE TABLE documents(source_document_id TEXT PRIMARY KEY,payload TEXT);
                     CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);""")
                for item in links.values():
                    task = item['table_id']
                    found = index.execute("""SELECT t.table_id,t.source_document_id,t.payload,d.payload
                            FROM tables t JOIN documents d USING(source_document_id) WHERE t.table_id=?""",
                            (task,)).fetchone()
                    require(found,'Missing CMS scan table '+task)
                    stage.execute('INSERT INTO tables VALUES (?,?,?)',found[:3])
                    stage.execute('INSERT OR IGNORE INTO documents VALUES (?,?)',(found[1],found[3]))
                cms.connect(stage,links,attach=True)
                cms.connect(stage,links)
        print(f'CMS | {len(links)} occurrence links | {sum(x["rows"] for x in links.values()):,} existing rows | 0 rows added',flush=True)


def install(home,package,active):
    repo = home/'SubstanceNet'
    old = checked(repo/SOURCES).read_bytes()
    source = update(old)
    companion = package.read(LINKS)
    compile(companion,LINKS,'exec')
    changes = []
    for name,new in ((LINKS,companion),(SOURCES,source)):
        path = checked(repo/name)
        raw = current(path)
        if raw==new:
            continue
        require((name==LINKS and raw is None) or (name==SOURCES and raw==old),
                'Local source changed during staging. Kept '+name)
        mode = stat.S_IMODE(path.stat().st_mode) if raw is not None else 0o600
        changes.append(Change(name,path,raw,new,mode))
    if not changes:
        return
    active()
    backup = Path(tempfile.mkdtemp(prefix='substancenet-map-backup-',dir=home))
    for item in changes:
        if item.old is not None:
            (backup/item.key).write_bytes(item.old)
            require((backup/item.key).read_bytes()==item.old,'Failed to back up '+item.key)
    save(backup/'changes.json',{i.key:dict(before=digest(i.old),after=digest(i.new)) for i in changes})
    print('Source map backup |',backup,flush=True)
    done = []
    try:
        for item in changes:
            active()
            commit(item)
            done.append(item)
        active()
    except BaseException:
        for item in reversed(done):
            commit(item.reverse())
        raise

