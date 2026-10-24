"""GO NHÁP T570: đọc artifact+source ghim, chỉ SELECT SQLite RO; tuyệt đối không chạy harness."""
import asyncio,copy,hashlib,json,os,sqlite3,stat,subprocess,sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
MAIN=Path('/home/duckcy/work/live-assistant')
OWN=MAIN/'.worktrees/la-qa'
ART=MAIN/'data/t570/20261025-024559-run3-preflight'
REV='b8dcf0817d9affd54b2e15625682b22b451527ec'
PLAN_SHA='3202356cf746d51c3d76f1980feeba72caef2a4de6d5db2e843402a1834317ea'
GO_SHA='8191b8b87e03d5cddb65f41b2d68c85ef305ad738c8c31de7f6b6e39c04ee4b1'
RAW_SHA='f6857e6198c32c1816d66bc17b68cd637c61fe029e23c040c69317aebde555e3'
BIND_SHA='5f20050b2ca02240517a94c714513456b2593266276fa99f85c6ee2225b2a671'
BLOCKED=[];RO_URI=None

def sha(raw):return hashlib.sha256(raw).hexdigest()
def audit(event,args):
    bad=event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg')
    if event=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute()
        bad=bad or p.is_relative_to(Path('/home/duckcy/.config/shopaikey'))
        mode=args[1] if len(args)>1 else None;flags=args[2] if len(args)>2 else 0
        writing=(isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)))
        bad=bad or writing and p.is_relative_to(MAIN) and not p.is_relative_to(OWN)
    if event=='sqlite3.connect':bad=bad or RO_URI is None or args[0]!=RO_URI
    if event=='subprocess.Popen':
        cmd=args[1]
        bad=bad or not isinstance(cmd,(list,tuple)) or Path(str(cmd[0])).name!='git' or '-w' in cmd or not any(x in cmd for x in ('rev-parse','ls-files','hash-object'))
    if bad:BLOCKED.append(event);raise RuntimeError('QA forbidden IO')
sys.addaudithook(audit)
sys.path.insert(0,str(MAIN));sys.dont_write_bytecode=True
from server.brain.config import load_config
from server.brain.t570_plan import build_plan,verify_pins,canonical,digest
from server.brain.t570_preflight import build_preflight
from server.brain.t570_pricing import verify_price_plan,artifact_paths,price_fields
from server.brain.t570_startup import harness_config,HARNESS_LLM_OVERRIDE,HARNESS_FEATURE_OVERRIDE,HARNESS_TTS_OVERRIDE
from server.brain.t570_entrypoint import execution_plan
from server.brain.t570_approval import validate_approval
from server.brain import runtime,ledger

def head():return subprocess.check_output(['git','-C',str(MAIN),'rev-parse','HEAD'],text=True).strip()
def read(path,private=True):
    meta=os.lstat(path)
    assert stat.S_ISREG(meta.st_mode) and meta.st_nlink==1 and meta.st_uid==os.getuid()
    if private:assert stat.S_IMODE(meta.st_mode)==0o600
    return Path(path).read_bytes()
def main():
    global RO_URI
    assert head()==REV
    assert not ART.is_symlink() and stat.S_IMODE(ART.stat().st_mode)==0o700 and ART.stat().st_uid==os.getuid()
    raws={p.name:read(p) for p in ART.iterdir()}
    plan=json.loads(raws['plan-final.json']);go=json.loads(raws['go-draft.json']);raw=raws['pricing.raw.json'];pricing=json.loads(raw)
    assert sha(raws['go-draft.json'])==GO_SHA and sha(raw)==RAW_SHA
    assert digest(canonical({k:v for k,v in plan.items() if k!='sha256'}))==plan['sha256']==PLAN_SHA
    assert plan['measurement_revision']==REV
    assert datetime.now().astimezone().date().isoformat()=='2026-10-25'
    validate_approval(go,plan,'2026-10-25')
    publication=(MAIN/'status/lead-checks.md').read_text().splitlines()
    assert 'T5.70 GO-SHA256: '+GO_SHA not in map(str.strip,publication)
    assert 'T5.70 REVOKE-SHA256: '+GO_SHA not in map(str.strip,publication)
    from server.brain.t570_provider_policy import POLICY
    assert plan['provider_error_policy']==POLICY=={'max_failed_turns':3,'retry':False,'scope':'all_turns_including_warmup_and_prelude','continue_only_after_clean_drain_and_usage':True}
    assert 't570_provider_policy.py' in plan['runner_pins']
    cfg=load_config(MAIN/'config/config.toml');verify_pins(MAIN,plan)
    assert len(plan['source_code_pins'])==417
    verify_price_plan(cfg,plan,raw,pricing)
    assert price_fields(cfg,raw,pricing)['pricing_binding_sha256']==BIND_SHA
    assert plan['execution']['settle_s']==[0,30,120]
    assert plan['execution']['shared_slot']=='data/api-run-slot.json'
    effective=harness_config(cfg)
    assert effective.policy.hedge_enabled is False and effective.brain['policy']['hedge_enabled'] is False
    assert plan['harness_llm_override']==HARNESS_LLM_OVERRIDE=={'hedge_enabled':False}
    assert plan['harness_feature_override']==HARNESS_FEATURE_OVERRIDE
    assert all(getattr(effective.session_policy,k) is False and effective.brain['policy'][k] is False for k in HARNESS_FEATURE_OVERRIDE)
    assert plan['harness_tts_override']==HARNESS_TTS_OVERRIDE
    assert len(effective.tts['chain'])==1
    assert effective.tts['chain'][0]['engine']=='vieneu_local'
    assert effective.tts.get('fallback') is None
    assert effective.tts['chain'][0].get('fallback') is None
    assert effective.tts['hedge_first_s']==effective.tts['hedge_rest_s']==[]
    assert plan['history_policy']=={'mode':'product_unchanged','max_history_turns':cfg.session_policy.max_history_turns,'max_context_chars':cfg.session_policy.max_context_chars}
    assert all(getattr(effective.session_policy,k)==getattr(cfg.session_policy,k) for k in ('max_history_turns','max_context_chars'))
    assert cfg.policy.light_model==cfg.policy.light_hedge_model=='claude-haiku-5-5' and cfg.policy.max_output_tokens==240
    KEY='~/.config/shopaikey/live-assistant.key'
    assert cfg.brain['key_path']==cfg.tts['key_path']==KEY and all(p==KEY for p in cfg.brain['model_key_paths'].values())
    assert (plan['max_arm_vnd'],plan['max_run_vnd'])==(939,1878)
    base,cats=build_plan(MAIN)
    assert base["sha256"]==plan["preflight"]["source_plan_sha256"]
    # source_plan_sha256 ghim base do build_plan sinh trước override cap; final SHA ghim cả cap mới.
    base.update(max_arm_vnd=939,max_run_vnd=1878)
    # Chỉ capture payload trước generate; bất kỳ factory/ledger/HTTP nào là lỗi.
    with patch.object(runtime,'RuntimeFactory',side_effect=AssertionError('no RuntimeFactory')),patch.object(ledger,'BudgetLedger',side_effect=AssertionError('no ledger constructor')),patch('httpx.AsyncClient',side_effect=AssertionError('no HTTP')):
        pf=asyncio.run(build_preflight(cfg,base,cats,raw))
    assert pf==plan['preflight'], {k:(pf[k],plan['preflight'].get(k)) for k in pf if pf[k]!=plan['preflight'].get(k)}
    base['preflight']=pf
    rebuilt=execution_plan(base,port=plan['execution']['port'],settle_s=plan['execution']['settle_s'],pricing=pricing,pricing_raw=raw,config=cfg,output=plan['run_paths']['output'],fence=plan['run_paths']['fence'])
    assert rebuilt==plan
    rows=pf['rows'];assert len(rows)==69
    counts={a:sum(r['arm']==a for r in rows) for a in 'AB'};assert counts=={'A':35,'B':34}
    kinds={k:sum(r['kind']==k for r in rows) for k in ('scored','prelude','warmup')};assert kinds=={'scored':60,'prelude':8,'warmup':1}
    assert pf['hedge_enabled'] is False and pf['attempts_per_draft_max']==1 and pf['hedge_columns_basis']=='counterfactual_only_not_executed'
    totals={a:{x:Decimal(0) for x in ('min','max')} for a in 'AB'}
    for r in rows:
        assert r['max_tokens']==240
        for b in ('min','max'):
            cost=(Decimal(r['input_bound_'+b])*Decimal('1.25')+240*Decimal(5))/1000000*3250
            assert Decimal(r['primary_reserve_'+b+'_vnd'])==cost
            assert Decimal(r['primary_plus_hedge_'+b+'_vnd'])==2*cost
            totals[r['arm']][b]+=cost
    assert totals=={'A':{'min':Decimal('742.97031250'),'max':Decimal('1525.97656250')},'B':{'min':Decimal('747.19937500'),'max':Decimal('1530.20562500')}}
    output,fence=artifact_paths(cfg,plan,plan['run_paths']['output'],plan['run_paths']['fence'])
    paths=[output,fence,Path(str(output)+'.startup.json'),Path(str(output)+'.parent.json'),MAIN/'data/api-run-slot.json',MAIN/'data'/('t570-'+PLAN_SHA[:12])]
    assert all(not os.path.lexists(p) for p in paths)
    RO_URI=Path(cfg.cost['ledger_path']).resolve().as_uri()+'?mode=ro'
    with sqlite3.connect(RO_URI,uri=True) as conn:
        conn.execute('PRAGMA query_only=ON')
        amounts=conn.execute('SELECT amount,status FROM requests WHERE day=?',('2026-10-25',)).fetchall()
        reserved=conn.execute("SELECT count(*) FROM requests WHERE status='reserved'").fetchone()[0]
        count=conn.execute('SELECT count(*) FROM requests').fetchone()[0]
    used=sum((Decimal(a) for a,_ in amounts),Decimal(0));cap=Decimal(str(cfg.cost['daily_vnd']));remaining=cap-used
    assert used==Decimal('137.08337500') and cap==20000 and reserved==0 and remaining>=1878
    before=json.loads(raws['ledger-before-preflight.json']);assert Decimal(before['day_amount_vnd'])==used and before['reserved_count_all']==reserved and before['row_count_all']==count
    assert Decimal(before['lead_team_used_vnd'])==Decimal('137.09')
    assert Decimal(before['lead_team_headroom_vnd'])==Decimal('19862.91')>=1878
    history=json.loads(raws['historical-sha-before.json']);assert len(history)==26
    old_dirs=[MAIN/'data/t570/20261025-014253-preflight',MAIN/'data/t570/20261025-021029-run2-preflight']
    assert all(Path(n).parent in old_dirs and sha(read(Path(n),private=False))==h for n,h in history.items())
    for old in old_dirs:
        previous=json.loads(read(old/'plan-final.json'))
        assert set(plan['run_paths'].values()).isdisjoint(previous['run_paths'].values())
    assert head()==REV and all(sha(read(ART/name))==sha(body) for name,body in raws.items())
    assert all(not os.path.lexists(p) for p in paths)
    return {'state':'DRAFT_CROSSCHECK_PASS_NOT_GO','checked_at':datetime.now().astimezone().isoformat(timespec='seconds'),'head':REV,'plan_sha256':PLAN_SHA,'go_raw_sha256':GO_SHA,'pricing_raw_sha256':RAW_SHA,'pricing_binding_sha256':BIND_SHA,'artifact_sha256':{k:sha(v) for k,v in raws.items()},'source_pins':417,'canonical_rebuild_equal':True,'provider_error_policy':POLICY,'run_paths_disjoint_from_runs_1_2':True,'historical_files_unchanged':history,'counts_by_arm':counts,'counts_by_kind':kinds,'reserve_interval':totals,'ledger':{'mode':'ro','day':'2026-10-25','rows_all':count,'reserved_all':reserved,'day_vnd':str(used),'cap_vnd':str(cap),'headroom_vnd':str(remaining),'lead_team_used_reported':'137.09','team_usage_independently_queried':False},'absent_paths':list(map(str,paths)),'go_published':False,'go_revoked':False,'qa_GET_POST_key_gpu':False,'blocked_attempts':BLOCKED,'limits':['Không xác minh GPU/listener thật; chỉ paths/slot theo yêu cầu.','Số GET1 là provenance của brain, QA không gọi GET.','Không bảo đảm đủ69 lượt; runtime giữ cap/stop/UNRUN/no retry.']}
if __name__=='__main__':
    print(json.dumps(main(),ensure_ascii=False,indent=2,default=str))
