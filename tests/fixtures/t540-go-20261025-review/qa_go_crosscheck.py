import sys,os,json,hashlib,sqlite3,stat,subprocess
from pathlib import Path
from decimal import Decimal
from dataclasses import replace
from datetime import datetime
from zoneinfo import ZoneInfo
MAIN=Path('/home/duckcy/work/live-assistant')
ROOT=MAIN/'data/t540/20261025-000724-preflight'
EXPECTED_HEAD='e45601112f88699bae874306ff0b35f716031f83'
PLAN_SHA='bd904b3d8ea54afa255b3c0c2b4bf33a6ae08f9ae10cb7efdd1121c43554f22f'
GO_SHA='a8411809faf4ac34c6a01b1f966f046891a379c1eda66c9ba97bec4dbede8e8d'
PRICE_SHA='8f2d5aafdd94defc1ad02c5fc1c6e91fb8c816257a2dae828dff1cb975f1857c'
blocked=[]
def audit(event,args):
    deny=False
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        deny=Path(os.fsdecode(args[0])).absolute().is_relative_to(Path('/home/duckcy/.config/shopaikey'))
    elif event in ('socket.connect','socket.connect_ex','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg'):deny=True
    elif event=='subprocess.Popen':deny=Path(os.fsdecode(args[1][0])).name!='git'
    if deny:blocked.append(event);raise RuntimeError('QA_IO_BLOCKED')
sys.addaudithook(audit)
sys.path.insert(0,str(MAIN))
from unittest.mock import patch
from server.brain import probe_t540 as p
from server.brain import t540_guards as g
from server.brain.t570_approval import unique_object
from server.brain.credentials import model_key_path
head=lambda:subprocess.check_output(['git','-C',str(MAIN),'rev-parse','HEAD'],text=True).strip()
assert head()==EXPECTED_HEAD

def read(name):
    path=ROOT/name;before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid()
    assert stat.S_IMODE(before.st_mode)==0o600
    raw=path.read_bytes();assert path.stat().st_mtime_ns==before.st_mtime_ns
    return raw
raw_plan=read('plan-final.json');raw_go=read('go-draft.json');raw_price=read('pricing.raw.json');raw_preflight=read('preflight-final.json')
plan=json.loads(raw_plan,object_pairs_hook=unique_object);go=json.loads(raw_go,object_pairs_hook=unique_object);pre=json.loads(raw_preflight,object_pairs_hook=unique_object)
assert p.sha(raw_go)==GO_SHA and p.sha(raw_price)==PRICE_SHA
assert p.sha(p.canonical({k:v for k,v in plan.items() if k!='plan_sha256'}))==plan['plan_sha256']==PLAN_SHA
assert pre['plan_file_sha256']==p.sha(raw_plan) and pre['go_draft_sha256']==GO_SHA and pre['pricing_sha256']==PRICE_SHA
with patch.object(p,'BudgetLedger',side_effect=AssertionError('No runtime ledger construction')), \
     patch.object(p,'PinnedKey',side_effect=AssertionError('No credential reader construction')), \
     patch.object(p.httpx,'AsyncClient',side_effect=AssertionError('No HTTP client construction')):
    rebuilt,images,cfg=p.build_plan(MAIN,pricing_file=ROOT/'pricing.raw.json',output=plan['run_paths']['output'],fence=plan['run_paths']['fence'])
    assert rebuilt==plan
    from server.brain.t540_pricing import selected_binding,parse_pricing,binding_sha256,configured_group,PIN_KIND
    binding=selected_binding(parse_pricing(raw_price),model=p.MODEL,group=configured_group(cfg,p.MODEL))
    assert plan['pricing_pin_kind']==PIN_KIND=='selected_rates_v1'
    assert binding==plan['pricing_binding']==pre['pricing_binding']
    assert binding_sha256(binding)==plan['pricing_binding_sha256']==pre['pricing_binding_sha256']=='5f20050b2ca02240517a94c714513456b2593266276fa99f85c6ee2225b2a671'
    assert binding['group']=={'name':'claude_code_max','ratio':'2'}
    assert binding['pricing_version']=='a42d372ccf0b5dd13ecf71203521f9d2'
    assert plan['run_paths']==pre['run_paths']=={'output':str(ROOT/'report-20261025.json'),'fence':str(ROOT/'started-20261025.json')}
    assert g.verify_run_paths(plan,cfg)==(ROOT/'report-20261025.json',ROOT/'started-20261025.json')
    assert stat.S_IMODE(ROOT.stat().st_mode)==0o700
    for name in ('README.md','snapshot-meta.json'):
        read(name)
    old_hashes={name:p.sha((MAIN/name).read_bytes()) for name in pre['old_artifacts_read_only_sha256']}
    assert old_hashes==pre['old_artifacts_read_only_sha256']
    g.verify_plan(plan,images,cfg)
    fields={'version','task','decision','approved_by','day','plan_sha256','max_run_vnd','requests','key_path','go_ref'}
    assert set(go)==fields and type(go['version']) is int and go['version']==1
    assert (go['task'],go['decision'],go['approved_by'])==('T5.40','GO','la-lead')
    assert go['day']==datetime.now(ZoneInfo('Asia/Bangkok')).date().isoformat()=='2026-10-25'
    assert go['plan_sha256']==PLAN_SHA and go['key_path']==p.KEY_PATH=='~/.config/shopaikey/live-assistant.key'
    assert model_key_path(p.MODEL,cfg.brain['model_key_paths'])==p.KEY_PATH
    assert go['go_ref']=='la-lead T5.40 cache 2026-10-25 e4560111'
    assert type(go['requests']) is int and go['requests']==plan['requests']==3
    assert Decimal(go['max_run_vnd'])==Decimal(plan['max_run_vnd'])==60
    assert [r['case'] for r in plan['rows']]==['D02','D02','D03']
    assert plan['max_tokens']==60 and plan['history']==[] and plan['thinking']=={'type':'disabled'}
    assert plan['cache_control']=={'type':'ephemeral','ttl':'5m'}
    policy=replace(cfg.policy,light_model=p.MODEL,light_hedge_model=p.MODEL,heavy_model=p.MODEL,heavy_hedge_model=p.MODEL,hedge_enabled=False,max_output_tokens=60)
    assert policy.hedge_enabled is False and policy.max_output_tokens==60
    pricing=json.loads(raw_price)
    rates,groups=p.resolve_model_rates(replace(cfg,policy=policy),pricing)
    rate=rates[p.MODEL];assert groups[p.MODEL]=='claude_code_max'
    assert tuple(Decimal(str(rate[k])) for k in ('input','completion','cacheRead','cacheWrite','adjustment'))==(Decimal('1'),Decimal('5'),Decimal('0.25'),Decimal('1.25'),Decimal('1'))
    reserve=[Decimal(p.reserve_request(rate,row['prompt'],plan['system'],images[row['ordinal']],(),60,cfg.cost['credit_to_vnd'])) for row in plan['rows']]
    assert reserve==[Decimal('19.6421875'),Decimal('19.6421875'),Decimal('19.5')]
    assert all(Decimal(row['reserve_vnd'])==value for row,value in zip(pre['rows'],reserve))
    # Oracle Decimal độc lập từ input bound và giá bảo thủ max(input/read/write).
    for row,value in zip(pre['rows'],reserve):
        bound=(Decimal(row['input_bound'])*Decimal('1.25')+Decimal(60)*Decimal(5))/Decimal(1000000)*Decimal(3250)
        assert bound==value
    total=sum(reserve);assert total==Decimal(pre['total_reserve_vnd'])==Decimal('58.784375')<=60
    assert Decimal(60)-total==Decimal(pre['reserve_slack_vnd'])==Decimal('1.215625')
    assert plan['prefix_measurement']['utf8_bytes']==len(plan['system'].encode())==2341
    assert plan['prefix_measurement']['estimated_tokens']==781 and plan['prefix_measurement']['actual_tokens'] is None
    assert plan['prefix_measurement']['cache_eligible_confirmed'] is None
    assert plan['settle_s']==[0,30,120] and plan['shared_slot']=='data/api-run-slot.json'
    assert len(plan['source_code_pins'])==380
# Chỉ SQL SELECT trên URI mode=ro, không khởi tạo BudgetLedger/migrate.
ledger=Path(cfg.cost['ledger_path']).resolve()
with sqlite3.connect(ledger.as_uri()+'?mode=ro',uri=True) as conn:
    reserved_all=conn.execute("SELECT count(*) FROM requests WHERE status='reserved'").fetchone()[0]
    amounts=conn.execute('SELECT amount FROM requests WHERE day=?',('2026-10-25',)).fetchall()
assert reserved_all==0
accounted=sum((Decimal(x[0]) for x in amounts),Decimal(0));assert accounted==0 and len(amounts)==0
absent={str(path.relative_to(MAIN)):not path.exists() and not path.is_symlink() for path in [MAIN/'data/api-run-slot.json',Path(plan['run_paths']['fence']),Path(plan['run_paths']['output'])]}
assert all(absent.values())
lines={line.strip() for line in (MAIN/'status/lead-checks.md').read_text().splitlines()}
published=('T5.40 GO-SHA256: '+GO_SHA) in lines;revoked=('T5.40 REVOKE-SHA256: '+GO_SHA) in lines
assert not revoked
assert head()==EXPECTED_HEAD and p.sha((ROOT/'go-draft.json').read_bytes())==GO_SHA
assert pre['team_budget']['team_used_vnd']=='0' and pre['team_budget']['other_open_GO'] is False
assert Decimal(pre['team_budget']['remaining_after_allocating_60_vnd'])==20000-60==19940
assert {name:p.sha((MAIN/name).read_bytes()) for name in old_hashes}==old_hashes
assert blocked==[]
print(json.dumps(dict(verdict='PASS_DRAFT_NOT_AUTHORIZATION',head=EXPECTED_HEAD,plan_sha256=PLAN_SHA,go_sha256=GO_SHA,pricing_sha256=PRICE_SHA,source_pins=380,pricing_binding_sha256=binding_sha256(binding),run_paths=plan['run_paths'],old_artifacts_unchanged=True,team_budget_basis='la-lead00:07 confirmed0/nootherGO, not shopGET',team_after_allocation_vnd='19940',reserve_vnd=list(map(str,reserve)),total_vnd=str(total),slack_vnd=str(60-total),day=go['day'],key_path=p.KEY_PATH,ledger_mode='ro',ledger_rows=len(amounts),ledger_reserved_all=reserved_all,ledger_accounted_vnd=str(accounted),absent=absent,go_published=published,go_revoked=revoked,blocked_attempts=blocked,http_client_constructions=0,key_reads=0,post_count=0,physical_model_hitproof=False),ensure_ascii=False,indent=2))
