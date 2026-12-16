"""One read-only SubstanceNet evidence snapshot for the retained 2026-12-15 run.

Linux, Python 3 stdlib. Pipe this text to python3 -I -B - over the owner's SSH.
Stdout is one base64-encoded ZIP. No on-server archive is created. No app imports,
API calls, process control, git operations, fixes, installs or direct database writes.
Changed selected source modules and bounded metadata projections are returned.
If a database has a non-empty WAL, a bounded temporary snapshot may be used in
/tmp. The original file and its WAL and shared memory are never opened for writes.
Secret-pattern screening of changed source is best effort. Inspect before sharing.
Keep the output private. No source rows, data samples, transcripts or raw ledger.
"""
import base64, collections, datetime, hashlib, io, json, os, re, sqlite3, sys, zipfile
import tempfile, shutil
from pathlib import Path

RUN = '20261215T192551Z-parquet-master-118f5e67'
TASK = '517bfebe48b5ebafe1c6'
REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
EPOCH = 'parquet-master-v1'
START = '2026-12-16T07:03'
ACS = {"2017":["ac982a853aeb48a464320e132abe039447245cedab5162538363732bde9a63e8","c6589811bbd5178c2b9db43e4b7ef127576bbeb6c22a70b6c516a8ae75a64cda","5cf6123778de7b7c703feebcf353b111568ab6186847d89973b0ac757cf7c7bb","49ae1571722c1680214d24defbc13cf36e952c8fa05858c9c4c960d19a8dada5","29e7090535ef8c9c45bfe43bce1aa45cb6c3a79d69c69e5b735b2fe8420f58f2"],"2018":["300cd29148ef64ea0246c0ca2acfd4606427ee9182cce6bf76b0ab35228bc487","8963ff5086925c08489759c0f8e7dc0bd37d15224e28632d34fe1460d6adb45f","5b5b861eb6ca351514d6b3d7b716a464c1bac787aa275734304f2652388a6daf","179fdaf84c6f9aecc7813ad87be7044a944e3b170f0a8962825402ca432f1e9c","3d62ecf3b949b6b72b22a6901f4512f6053aeb1529398293b2d36d5adf92d093"]}
# File hashes from the archived installation plus supplied recovery deltas.
KNOWN = {
  "SubstanceNet/substancenet": "9d28e58eed6ce0e819c6d25d30173a1182a2fb98f680b77ac160df887b914231",
  "SubstanceNet/substancenet_master.py": "dfb0b6b141bf96c299cc68f0e1f6e989bbfad13bdf596be66d2b9db3b0168f95",
  "SubstanceNet/substancenet_master_acs_2024_native.py": "0f18d6a6c9c82b511decc01b8f1aacaa54092e5748db98123dffb3c38f8da681",
  "SubstanceNet/substancenet_master_acs_inventory.py": "2929a89694ff4efd54dc98cdfc3ca3592a62a471bd7b657364dc887e0bbe2083",
  "SubstanceNet/substancenet_master_acs_lineage.py": "98056f6e3e3943fc9a2c7e5e403e57b6c75720d646f10dc866579af0f55db061",
  "SubstanceNet/substancenet_master_acs_restore.py": "6cdad4db09a05ca30b665e93504d32456204cde838e8801c9076c0e75c763d57",
  "SubstanceNet/substancenet_master_acs_selectors.py": "824829f20df6ca1d0b3f992afc6679a065e44a5a1416d6c99f5b6e33e73652ab",
  "SubstanceNet/substancenet_master_acs_sequence.py": "5ab15f202e85ec429ec0cdc8931b4ba80479fa3ca55c65bb648773f83900f051",
  "SubstanceNet/substancenet_master_arcgis.py": "6453a2486022185b055ae3f6e91ee2fcefdce91e150176c146091c91a44babd4",
  "SubstanceNet/substancenet_master_asr.py": "be4e90f600a8ddcce09afe304d662419c409d6c05732c875fe97cbd39d703a20",
  "SubstanceNet/substancenet_master_batch.py": "fda3f99c40b44fa0b948234d31f7961ce9ebb872e4ccf66adb3007eabd1b4bfa",
  "SubstanceNet/substancenet_master_catalog.py": "c6947ebbee8e93a4ba134d6f07598f7ac5dc2bead9092d2b221c6f8fc7315f91",
  "SubstanceNet/substancenet_master_cms_lineage.py": "8b2fdc32b25f021d719f5c981ca82df10a05eb81070b1a1efbd00020671b82b7",
  "SubstanceNet/substancenet_master_cms_qies_pages.py": "8852e261c0b54d5510224b20796eedfc60dc2632c5b2610cc43d94e8c6920887",
  "SubstanceNet/substancenet_master_control.py": "3145aa7052ad65662caef821e58d1b964366b3759880b2f99306ad6fe4baa86c",
  "SubstanceNet/substancenet_master_controls.py": "fb43c5973114382879d5f1a4fffc82cb029420f12aa7b4a4b071e1a57248eb94",
  "SubstanceNet/substancenet_master_coverage.py": "661014f842fa55cdc231013ff775eb59776ce1f23b173ee297b9404390d3612b",
  "SubstanceNet/substancenet_master_data.py": "8eb203b971bf680ffad6b99b16790dcbf43bc66ad5abcc5e6f7e68d0aacc4a38",
  "SubstanceNet/substancenet_master_ddl_bind.py": "63bca3d75e0ca7e8d6953cad97af3eada78f6e7affc4ef62e9bd274857830fdd",
  "SubstanceNet/substancenet_master_ddl_fields.py": "083540d4abb067bd62327f3d38fdad3167c9b3bdde3c10386e3146c5e5fba4a6",
  "SubstanceNet/substancenet_master_ddl_inventory.py": "ea17b982ce46bcc310e4ba3bbaa01e8b4298d827f7e59ca8291c8bf5012ce748",
  "SubstanceNet/substancenet_master_ddl_package.py": "bb75a875c4f5e0f2aff11b0f3da0ecd4e2a1316608e5064ec7e02e3e6a5b21a9",
  "SubstanceNet/substancenet_master_dispatch.py": "997d65b82d437123f3f687ea34d3c8290863f768c9c25a351be4da16d5de8d2e",
  "SubstanceNet/substancenet_master_duplicates.py": "4fb379bee231e0fe75a51886a2bf761c78d9476fbd573dbda03818ce4c9d03ab",
  "SubstanceNet/substancenet_master_eviction_metadata.py": "3c6efa5930848e332d4d6939e3cdb9ad1a0db1e37cddc4919e36f814352bc50e",
  "SubstanceNet/substancenet_master_fcc_terminal.py": "5e3f47ebf09cd1f891c8d2bc2e98631e06af23bef99aeb6e7d7df04e2f8bbe3d",
  "SubstanceNet/substancenet_master_history.py": "70eb719609502e7e2d0d703848a359f8a38d1b0972210bc549fa71adf1c846b7",
  "SubstanceNet/substancenet_master_irs_xls.py": "ae1c8f3e88b50fe5e415e59b6beb032fcb043f346ec2a79014c4d49f84522a42",
  "SubstanceNet/substancenet_master_lehd.py": "e6d28ea7806e740d512ea47b6be2724119d5d3f1e36c3b9d02059bee3ef627ef",
  "SubstanceNet/substancenet_master_lehd_bundle.py": "f52f6117e610d651d107375ae435a192feb4790ed5258eca02bc1ae65d907334",
  "SubstanceNet/substancenet_master_lehd_integrate.py": "00bc318aa289513b17eed2458dd0863218b79a13ab3e819a880fbb6e0c8f4eba",
  "SubstanceNet/substancenet_master_lehd_inventory.py": "1b1371eb59529849d84c5980cb27c916aec48ab4acf430447901a3e3a0648dad",
  "SubstanceNet/substancenet_master_lehd_offsets.py": "0e193a0138f296b15dda9b496fb07090486d01865c9cd81acee7b90b00f5a9dd",
  "SubstanceNet/substancenet_master_lehd_original_links.py": "d775da9960c1b5699db4621f0054227a65eb2c898f7b4bca7afbc0533be1c38c",
  "SubstanceNet/substancenet_master_lehd_source_pairs.py": "f6ca7472ec6512320a3c261cebca2eb0ab7f09591ecec67adc2b26bdd1c95083",
  "SubstanceNet/substancenet_master_lehd_stage.py": "fa7952bdc42cb7cedc3261c3c1d341d56484d8c12f458be3bf23bbcbbdbf28fa",
  "SubstanceNet/substancenet_master_lehd_verify.py": "f1429dafc99a3d633fb6a10620432ad97ba392d485728172fabb127cbaabf157",
  "SubstanceNet/substancenet_master_lehd_wide_bind.py": "84f7e629117ecd9a3bd50725f9534e8b8fa0d47399114586d7bd012bc71cae22",
  "SubstanceNet/substancenet_master_memory.py": "66f404e43f209ad34cc58e70a38463362ae4c755e7f3c68e1bebb999502f302e",
  "SubstanceNet/substancenet_master_origin_index.py": "b2f40ed74012b2541d445bb473f4f1ed888198ac91dd5aeb20a5b879437a3819",
  "SubstanceNet/substancenet_master_origin_receipts.py": "8a7aa67de7113b39fbd13b29b181581a78a43b735ec2c56590c22c59b56ca72e",
  "SubstanceNet/substancenet_master_outcomes.py": "88c734389e427e586a90e13cfc4cefdc8b3f75a26a23c43dbb94ade7c8211524",
  "SubstanceNet/substancenet_master_parallel.py": "29501fb22e40e4ebe8f57b35fe93ba2d5e06e4e08f9e0bdc9eb6226093d7001d",
  "SubstanceNet/substancenet_master_pending.py": "ed6994024c5043c908f93a64a4a019c7afdf820c69822a469b7e7d42b5ea0b11",
  "SubstanceNet/substancenet_master_population_lineage.py": "e803503ec3fdb65e0d60cfd3e858ca2ad8461837579853b4df354eb844369eb5",
  "SubstanceNet/substancenet_master_population_link.py": "41b691e2fb2f5017ba4ed51f7e679f4d029e05759409e58708a2f9766f2d74e1",
  "SubstanceNet/substancenet_master_reader_map.py": "31d790a639ea925b690c23758e5cd59b3c64ac1ae06debfcffd6d5ce751143e0",
  "SubstanceNet/substancenet_master_receipt_bind.py": "38d91a43447ab0c06d122ee91785c32969118cc211bb6ec02273838735389140",
  "SubstanceNet/substancenet_master_reconcile.py": "9a5fc915ce182143288b9fcac681ee06f1fe9c491c64bc10bc903e691e51fb7c",
  "SubstanceNet/substancenet_master_repairs.py": "294961c8bc231fc22d72ce7042088571765ffb5b5580b7aecd5a4b032543723b",
  "SubstanceNet/substancenet_master_reporting.py": "e48b415760c3a68c6905e1af0295c855596c8ac0c41390b065d4aeb6aeab39d4",
  "SubstanceNet/substancenet_master_resume_parallel.py": "819b69d3d3827340def2ff9d4adac09b0b9d47599b344421cd3633bd3f2fea53",
  "SubstanceNet/substancenet_master_select.py": "82ba2403182ec322a5c739827135039f1c7e3a2eee3739c417124a714f96763d",
  "SubstanceNet/substancenet_master_snapshot.py": "47c0463a00b5a9ea2986e0b80000a4f78b13c4a7e114fd3e58f99f94a5cc097d",
  "SubstanceNet/substancenet_master_sources.py": "d570c2d8591b2bbbcbede259ec077ba5f01067c5b6c3ed93f9f96dec4641bed8",
  "SubstanceNet/substancenet_master_workflow.py": "99341763f80c0e5c875a09acd2fdf792fb463163a07746697d6f5ff9dde117cd",
  "SubstanceNet/substancenet_master_xlsx.py": "b6ea3479e1e8b748c5a8b85e76d6fc60fc0ccf0760753294a42f590e9c33fbad",
  "SubstanceNet_Next_Review_04/AGENTS.md": "0a1d2036bdd14a4041e38faa5b6ff7827461ec0c463670d313dd7134234d56bd",
  "SubstanceNet_Next_Review_04/next_agent/__init__.py": "4862a89a6871660fb41e0e755cbe07a31f7f3b1a9c5aba1ef0839ce571bb62b4",
  "SubstanceNet_Next_Review_04/next_agent/agent.py": "6bed1bcb83896ef1b957437c24f56bcaada491978ab2e7c2e783f04ca225f816",
  "SubstanceNet_Next_Review_04/next_agent/demo.py": "9d62124f68579ebf78ee798a04a1e1334040d51300768782e0d3aa5e0fe1f093",
  "SubstanceNet_Next_Review_04/next_agent/engine_overlay.py": "c33e9a5459f39b30b0a523873e80619ae8c1c082faeb83429c11fd62d2079a2e",
  "SubstanceNet_Next_Review_04/next_agent/install.py": "cda28c91d397d7b5340150c9fac5d0772fa8e69573b4e455ff83147f19baf384",
  "SubstanceNet_Next_Review_04/next_agent/job_worker.py": "83ac36c7dcde469a4a5863ead680389b4df34deacd18a5340e1c7df468a00bc0",
  "SubstanceNet_Next_Review_04/next_agent/jobs.py": "a418589effa0965c99890fd5a53924037765e345b31653bdfa84788f108f99c9",
  "SubstanceNet_Next_Review_04/next_agent/models.py": "2d67e1e349cfb8027b9e95185a1355f2ba5339dca3500349f6a192ef9a932bf5",
  "SubstanceNet_Next_Review_04/next_agent/owner.py": "b36bcdc2d90a7490117f879db8161874fc9d92fbe8cc7194745bf9774d1815fb",
  "SubstanceNet_Next_Review_04/next_agent/problem_policy.py": "cfc5696a64c9dbed3d7adb2a23dcb2be39b615084501a29e26f46179cfbaca43",
  "SubstanceNet_Next_Review_04/next_agent/problems.py": "c00570c9e6ec1c52365f0e2725b125815cde21e12f708a5b96a7e7904c695e86",
  "SubstanceNet_Next_Review_04/next_agent/production.py": "15774e1f1827a6a3c8f6e71bc6306add159511f98c6ab6528b96aa322545d4eb",
  "SubstanceNet_Next_Review_04/next_agent/provider_usage.py": "314ea2db32b74869efb872cfbe3a4c8d78d4b15dfe9853108de8be43f99a137a",
  "SubstanceNet_Next_Review_04/next_agent/repair_admission.py": "9c0d21782bd7b8ab8c224aaa2f5242235c58dcba4ea3713623b66b91a390beb0",
  "SubstanceNet_Next_Review_04/next_agent/reporting.py": "8661a8f7790ac894fc90c6d7bb179ae8d40f8d03a17acb1f2a0962a10f670266",
  "SubstanceNet_Next_Review_04/next_agent/retained.py": "8c24a36e57350334258ffe11e174bfff0cb54286cb193b77c2464e0ef2a78fe3",
  "SubstanceNet_Next_Review_04/next_agent/state.py": "a0e00d0f85c17272de6224ff6695d268677456984bb6b3308b68721bfecfbbf9",
  "SubstanceNet_Next_Review_04/next_agent/storage.py": "a71f23ee12db8a921ed776c33519375b75f186b407db5c2dcb6c557f5bc8ca91",
  "SubstanceNet_Next_Review_04/next_agent/supervisor.py": "1852c9d0ee1c90787d84945a5d6b76163abc4bb5cbbcadc2edd240f0c98d78d6",
  "SubstanceNet_Next_Review_04/tests/test_recovery.py": "915b2d910e9d7e8953af2c5203fafce15404ab2542e4cea0f58003385b5cf197",
  "substancenet-runtime/substancenet_budget.py": "b525ad384e90016b6f367e0d53428752a9b1ac20902c2ecceeae3340f3a52d0d",
  "substancenet-runtime/substancenet_census_controls.py": "12c801c626561a03978b850ec9b2ce7f2e70da94dea9b3c9437f638fa21d6051",
  "substancenet-runtime/substancenet_census_readers.py": "cfdde9af5f93bf6276a82aedb06da3e17c2a36135e1c8fd831a3f036ab8fa021"
}
MB = 1024**2
HOME = Path.home()
STATE = HOME / '.substancenet-runtime/e9ec1268e482f85d'
MASTER = STATE / 'parquet-master'
AGENT = MASTER / TASK / 'next-agent'
WORK = Path('/mnt/substancenet_data/parquet-master') / TASK
errors = collections.Counter()

def utc(ts=None):
    return (datetime.datetime.now(datetime.timezone.utc) if ts is None else
            datetime.datetime.fromtimestamp(ts, datetime.timezone.utc)).isoformat()

def h(b):
    return hashlib.sha256(b).hexdigest()

def short(x):
    return h(str(x).encode())[:20]

def tag(s):
    if s is None or isinstance(s,(bool,float,int)):
        return s
    return s if isinstance(s,str) and re.fullmatch(r'[\w.:+T-]{1,96}',s) else None

def subset(d, fields):
    return {k:tag(d[k]) for k in fields.split() if isinstance(d,dict) and k in d}

def safe(p):
    return p.is_file() and not p.is_symlink() and p.resolve()==p

def read(p, limit=8*MB):
    if not safe(p):
        return {}
    try:
        if p.stat().st_size>limit:
            errors['oversize_'+p.suffix]+=1
            return {}
        x=json.loads(p.read_bytes())
        return x if isinstance(x,dict) else {}
    except Exception as e:
        errors['json_'+type(e).__name__]+=1
        return {}

def section(label, fn, *args):
    try:
        report[label]=fn(*args)
    except Exception as e:
        errors[label+'_'+type(e).__name__]+=1

def database(p, fn):
    # A live WAL read can modify shared-memory read marks even in mode=ro.
    # Open sealed databases immutable. Only replay a WAL in a private temporary copy.
    if not safe(p):
        return {'unavailable':True}
    wal=Path(str(p)+'-wal')
    journal=Path(str(p)+'-journal')
    if wal.is_symlink() or journal.is_symlink() or (journal.exists() and journal.stat().st_size):
        return {'unsafe_or_busy':True}
    def stamp():
        return [(q.stat().st_size,q.stat().st_mtime_ns,q.stat().st_ino) if q.exists() else None for q in (p,wal,journal)]
    def query(uri):
        db=sqlite3.connect(uri,uri=True,timeout=10)
        try:
            db.execute('pragma query_only=on')
            db.execute('pragma trusted_schema=off')
            db.execute('pragma temp_store=memory')
            db.execute('begin')
            return fn(db)
        finally:
            db.close()
    before=stamp()
    if before[1] and before[1][0]:
        size=before[0][0]+before[1][0]
        if not safe(wal) or size>512*MB or shutil.disk_usage('/tmp').free<size+1024*MB:
            return {'wal_snapshot_skipped_bytes':size}
        with tempfile.TemporaryDirectory(dir='/tmp') as temp:
            local=Path(temp)/'audit.sqlite3'
            shutil.copyfile(p,local)
            shutil.copyfile(wal,str(local)+'-wal')
            if before!=stamp():return {'changed_during_read':True}
            return query(local.as_uri()+'?mode=ro')
    result=query(p.as_uri()+'?mode=ro&immutable=1')
    return result if before==stamp() else {'changed_during_read':True}

def locked(path):
    if not safe(path):
        return None
    try:
        s=path.stat()
        for line in Path('/proc/locks').read_text().splitlines():
            a=line.split()
            if len(a)>5 and a[1]=='FLOCK':
                major,minor,inode=a[5].split(':')
                if (int(major,16),int(minor,16),int(inode))==(os.major(s.st_dev),os.minor(s.st_dev),s.st_ino):
                    return True
        return False
    except (ValueError,OSError):
        return None

def status():
    current=read(MASTER/'latest.json',32*MB)
    a=read(AGENT/'STATUS.json')
    loc=read(MASTER/'owner-controls.json')
    text=read(STATE/'census/owner-controls.json')
    ack=read(STATE/'census/instructions-applied.json')
    keys='action budget_usd project_budget_usd requested_workers max_workers max_model_calls shell_seconds github_seconds'
    return dict(supervisor_lock_observed=locked(STATE/'supervisor.lock'),
        controller_lock_observed=locked(AGENT/'controller.lock'),latest=subset(current,'run_id task_key input_revision budget_epoch state updated_utc'),
        last_report=subset(a,'state updated_utc observed_utc run_id worker_checkpoint_utc'),
        stop_marker=(MASTER/'stop.json').exists(),local=subset(loc.get('settings'),keys),
        settings=subset(a.get('settings'),keys),control_revision=tag(loc.get('revision')),
        local_prose=subset(text,'updated_utc revision'),has_instruction=bool(text.get('instructions')),
        has_accounting_answer=bool((text.get('answers') or {}).get('Q-059')),
        review=subset(ack,'revision updated_utc worker_revision state'),
        task_matches=current.get('run_id')==RUN and current.get('input_revision')==REV
            and current.get('task_key')==TASK and current.get('budget_epoch')==EPOCH)

def ledger(db):
    totals=db.execute("""select sum(charge_usd),sum(case when run_id=? then charge_usd else 0 end),
        sum(case when state='pending' then reservation_usd else 0 end),
        sum(case when state='pending' and run_id=? then reservation_usd else 0 end)
        from requests""",(RUN,RUN)).fetchone()
    rows=[]
    for rid,role,model,state,t,end,res,cost,u in db.execute("""select request_id,role,model,state,
        started_utc,finished_utc,reservation_usd,charge_usd,usage_json from requests
        where run_id=? and (started_utc>=? or state='pending') order by started_utc limit 10000""",(RUN,START)):
        try:
            v=json.loads(u or '{}') or {}
        except ValueError:
            v={}
        rows.append([short(rid),tag(role),tag(model),tag(state),tag(t),tag(end),res,cost,
            *[tag(v.get(k)) for k in ('input_tokens','output_tokens')],
            *[tag((v.get('input_tokens_details') or {}).get(k)) for k in ('cached_tokens','cache_write_tokens')]])
    return dict(totals_project_run_projectpending_runpending=totals,
        columns='id_hash role model state start end reserved charged input output cached cache_write',requests=rows)

def sessions():
    result=[]
    for p in sorted((AGENT/'sessions').glob('*/session.json'))[:400]:
        x=read(p,16*MB)
        row=subset(x,'model effort role state model_calls segment resumed_utc owner_directions_revision')
        row['id']=short(p.parent.name)
        row['last_issue_retained']=bool(x.get('last_request_issue'))
        row['pending_tools']=len(x.get('pending') or [])
        row['requests']=[]
        row['tools']=[]
        for key in ('calls','requests'):
            for q in sorted((p.parent/key).glob('*.json'))[:10000]:
                if 'incomplete' in q.name or utc(q.stat().st_mtime) < START:
                    continue
                e=read(q,2*MB)
                t=tag(e.get('recorded_utc'))
                if not t or t<START:
                    continue
                if key=='calls':
                    row['tools'].append([t,tag(e.get('name')),q.stat().st_size])
                else:
                    row['requests'].append([t,tag(e.get('model')),tag(e.get('effort')),
                        short((e.get('receipt') or {}).get('reservation'))])
        row['tools'].sort()
        result.append(row)
    return result

def convert():
    out=[]
    for p in sorted((AGENT/'conversion-calls').glob('*.json'))[:3000]:
        x=read(p)
        if x.get('requested_utc','')<START and x.get('state') not in ('queued','running'):
            continue
        obj=subset(x,'state requested_utc started_utc finished_utc retry workers returncode outcome_recorded')
        obj.update(id=short(p.stem),table_ids=[short(i) for i in (x.get('table_ids') or [])[:3000]],
            counts=subset(x.get('invocation'),'validated_tables resumed_tables adopted_tables failed_tables held_tables interrupted_tables recovered_tables'))
        out.append(obj)
    return out

def problems():
    book=read(AGENT/'problems.json',32*MB).get('problems',{})
    fixes=read(AGENT/'repair-admission.json',16*MB)
    groups=[]
    for name,x in book.items():
        msg=x.get('signature','')
        category=next((k for k in ('object metadata','Expected JSON token','JSON properties','does not match its native schema','header','fields; expected','preservation receipt','delimiter') if k in msg),'other')
        refs=x.get('tables') or []
        groups.append(dict(id=short(name),state=tag(x.get('state')),family=tag(x.get('family')),
            symptom=category,tables=[short(k) for k in refs[:2000]],
            attempts=[subset(z,'state started_utc finished_utc') for z in x.get('attempts',[])],
            failed=tag(x.get('failed_attempts')),question=tag(x.get('question_id'))))
    pending=[dict(id=short(k),integrated=bool(f.get('integrated')),problems=[short(x) for x in f.get('problems',[])],
            tables=[short(x) for x in f.get('tables',[])[:2000]]) for k,f in fixes.get('fixes',{}).items() if not f.get('closed')]
    return dict(groups=groups,policy=subset(fixes,'mode received_utc transitioned_utc directions_revision'),pending=pending)

def coverage(db):
    rows=db.execute("""select source_row,state,count(*),sum(required_tables),sum(completed_tables),
        sum(blocked_tables),sum(pending_tables),sum(no_reader_tables),sum(table_count=0)
        from assets where state not in ('completed','non_data_reference') group by source_row,state""").fetchall()
    miss=db.execute("""select a.source_row, t.schema_complete,count(*) from tables t
        left join assets a on a.asset_id=t.asset_id left join journal_tables j on j.table_id=t.table_id
        left join linked_tables l on l.table_id=t.table_id
        where j.table_id is null and not coalesce(l.complete,0) and not coalesce(l.reference,0)
        group by a.source_row,t.schema_complete""").fetchall()
    acs=db.execute("""select asset_id,state,required_tables,completed_tables,pending_tables,blocked_tables
        from assets where asset_id in ('row-47-asset-39e5fc8152191dfb1dae8da4','row-47-asset-06e92a1af307f783ce77cee2')""").fetchall()
    saved={}
    if db.execute("select 1 from sqlite_master where type='table' and name='metadata'").fetchone():
        rec=db.execute("select value from metadata where key='summary'").fetchone()
        if rec:
            v=json.loads(rec[0])
            saved=dict(as_of=tag(v.get('as_of')),tables=subset(v.get('tables'),'catalog_table_ids with_output_evidence non_data_references blocked adopted_outputs direct_output_links pending without_matching_asset conflicting_asset_ids completed_journal_ids_outside_catalog direct_link_ids_outside_catalog'),
                 files=subset(v.get('files'),'total completed pending partial blocked missing_reader_or_table_mapping without_table_entries'),
                 journal=subset(v.get('journal'),'canonical_job_rows ignored_pilot_rows'))
    return dict(measured=saved,columns='source state files required complete blocked pending missing_reader no_tables',
        assets=rows,without_journal_or_direct_by_source_and_schema=miss,acs=acs,
        inventory=db.execute('select count(*),sum(required_tables),sum(completed_tables),sum(reference_tables) from assets').fetchone())

def jobs(db):
    recent=db.execute("""select family,task_id,state,rows,bytes,updated_utc,disposition from jobs where
        state!='validated' or updated_utc>=? or family='row-47-acs-native-sequence' limit 6000""",(START,))
    sample=[[tag(f),short(t),tag(s),n,b,tag(u),tag(d)] for f,t,s,n,b,u,d in recent]
    staged=db.execute("""select count(distinct a.task_id) from jobs a where a.state='validated'
        and a.family like '%-private-unresolved' and not exists
        (select 1 from jobs b where b.task_id=a.task_id and b.state='validated'
        and b.family not like '%-private-pilot' and b.family not like '%-private-unresolved')""").fetchone()[0]
    return dict(columns='family table_hash state rows bytes updated disposition',sample=sample,
        unadopted_private_unresolved=staged,totals=db.execute('select state,count(*),count(distinct task_id) from jobs group by state').fetchall())

def storage():
    out={}
    for name,root in [('primary',HOME),('journal',WORK)]:
        if root.exists():
            s=os.statvfs(root)
            out[name]=dict(device=root.stat().st_dev,free=s.f_bavail*s.f_frsize)
    pointer=read(WORK/'master-entrypoint.json')
    out['manifest']=subset(pointer,'generation created_utc version input_revision')
    out['counts']=subset(pointer.get('counts'),'documents tables data_files unresolved_tables ignored_outside_catalog alternate_namespaces')
    generations={}
    for folder in (HOME/'.substancenet-private'/('master-'+TASK+'-source-map'), WORK/'source-map'):
        if not folder.is_dir() or folder.is_symlink():continue
        for sub in folder.iterdir():
            if not re.fullmatch('[a-f0-9]{32}',sub.name) or sub.is_symlink() or not sub.is_dir():continue
            stats=[p.stat() for p in sub.iterdir() if not p.is_symlink() and p.is_file()]
            generations[sub.name]=dict(current=sub.name==pointer.get('generation'),files=len(stats),
                modified=utc(sub.stat().st_mtime),allocated=sum(s.st_blocks*512 for s in stats))
    out['generations']=generations
    found=[]
    for where,root in [('primary',HOME/'.substancenet-runtime'/('master-cache-'+h(str(WORK).encode())[:20])),('journal',WORK/'inputs/cache/objects')]:
        for year,hashes in ACS.items():
            for i,digest in enumerate(hashes):
                path=root/digest
                if safe(path):
                    s=path.stat()
                    found.append([where,year,i,s.st_size,s.st_blocks*512,s.st_nlink,utc(s.st_mtime)])
    out['acs_stat_location_year_part0assembled_logical_allocated_links_mtime']=found
    return out

def sources(z):
    result={}
    selected=[HOME/'SubstanceNet/substancenet',HOME/'SubstanceNet_Next_Review_04/AGENTS.md',
              HOME/'substancenet-runtime/substancenet_budget.py',HOME/'substancenet-runtime/substancenet_census_controls.py']
    selected.append(HOME/'substancenet-runtime/substancenet_census_readers.py')
    selected.extend((HOME/'SubstanceNet_Next_Review_04/next_agent').glob('*.py'))
    selected.extend((HOME/'SubstanceNet').glob('substancenet_master*.py'))
    cred=re.compile(rb'(?i)(?:\b(?:sk-|gh[pousr]_|github_pat_|AIza|AKIA)[a-z0-9_-]{14,}|-----BEGIN [^\n]*PRIVATE KEY|(?:api_key|password|secret|access_token|authorization|bearer)\s*[:=]\s*["\x27][^"\x27\n]{6,}|https?://[^\s/]+:[^\s/]+@|[?&](?:token|sig|key|X-Amz-Signature)=.{10})')
    for p in selected:
        if not safe(p) or p.stat().st_size>512*1024 or not re.fullmatch(r'[a-zA-Z_0-9.]+',p.name):continue
        name=p.relative_to(HOME).as_posix()
        data=p.read_bytes()
        digest=h(data)
        record={'sha256':digest,'modified':utc(p.stat().st_mtime)}
        result[name]=record
        if KNOWN.get(name)==digest:
            record['content']='known'
        elif cred.search(data) or b'\0' in data:
            record['content']='withheld'
        else:
            record['content']='changed'
            z.writestr('changed/'+name,data)
    return result

def main():
    if not report['initial']['task_matches']:
        sys.exit('No matching retained run. No archive written.')
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        section('source',sources,z)
        section('ledger',database,MASTER/'accounting'/EPOCH/'spending.sqlite3',ledger)
        section('sessions',sessions)
        section('conversions',convert)
        section('problems',problems)
        section('file_coverage',database,WORK/'file-coverage.sqlite3',coverage)
        section('batch',database,WORK/'parallel_batches.sqlite3',jobs)
        section('storage',storage)
        report.update(end=utc(),final=status(),errors=dict(errors))
        z.writestr('evidence.json',json.dumps(report,ensure_ascii=True,indent=1))
    if buf.tell()>10*MB:
        sys.exit('Archive exceeds 10 MiB. No archive written.')
    print(base64.b64encode(buf.getvalue()).decode('ascii'))

if __name__=='__main__':
    report={'start':utc(),'initial':status()}
    main()
