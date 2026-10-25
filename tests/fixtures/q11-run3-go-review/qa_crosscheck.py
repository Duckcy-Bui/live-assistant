"""Kiểm GO NHÁP Q11 lượt 3: artifact/source, dựng preflight, SELECT ledger RO.

Không chạy harness, đọc key, mở mạng, tạo slot hoặc sửa dữ liệu main.
"""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

MAIN=Path('/home/duckcy/work/live-assistant')
OWN=MAIN/'.worktrees/la-qa'
ART=MAIN/'data/t570/20261025-161749-l65-q11-run3-preflight'
REV='0c1082a96da92ad37866a5383986ba7e70e4d055'
PLAN='94103b5a7d7c9afb8391f46d75decf45cc1a89823a7f6284064a88a57fbf43f7'
GO='53104066f95e7b4232eee223adb119997cf67979a418186088d32cab7d77cc74'
RAW='c1439df2d2b1b615b37e14fc4759f8d69ab36547c1e62f7706b95987a44327bd'
BIND='5f20050b2ca02240517a94c714513456b2593266276fa99f85c6ee2225b2a671'
BLOCKED=[]
RO_URI=None


def sha(raw):return hashlib.sha256(raw).hexdigest()


def audit(event,args):
    bad=event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg')
    if event=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute()
        bad=bad or p.is_relative_to(Path.home()/'.config/shopaikey')
        mode=args[1] if len(args)>1 else None
        flags=args[2] if len(args)>2 else 0
        writing=(isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)))
        bad=bad or writing and p.is_relative_to(MAIN) and not p.is_relative_to(OWN)
    if event=='sqlite3.connect':bad=bad or RO_URI is None or args[0]!=RO_URI
    if event=='subprocess.Popen':
        cmd=args[1]
        bad=bad or not isinstance(cmd,(list,tuple)) or Path(str(cmd[0])).name!='git' or '-w' in cmd or not any(x in cmd for x in ('rev-parse','ls-files','hash-object','show'))
    if bad:
        BLOCKED.append(event)
        raise RuntimeError('QA forbidden IO')


sys.addaudithook(audit)
sys.path.insert(0,str(MAIN))
sys.dont_write_bytecode=True
from server.brain.config import load_config
from server.brain.t570_plan import build_plan,verify_pins,canonical,digest
from server.brain.t570_preflight import build_preflight
from server.brain.t570_pricing import verify_price_plan,artifact_paths,price_fields
from server.brain.t570_startup import harness_config,HARNESS_LLM_OVERRIDE,HARNESS_FEATURE_OVERRIDE,HARNESS_TTS_OVERRIDE
from server.brain.t570_entrypoint import execution_plan
from server.brain.t570_approval import validate_approval,ApprovalFile,unique_object
from server.brain.t570_study import validate_study,definition,conditions
from server.brain.t570_provider_policy import POLICY
from server.brain import runtime,ledger


def head():return subprocess.check_output(['git','-C',str(MAIN),'rev-parse','HEAD'],text=True).strip()


def read(path,private=True):
    s=os.lstat(path)
    assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid()
    if private:assert stat.S_IMODE(s.st_mode)==0o600
    return Path(path).read_bytes()


def main():
    global RO_URI
    assert head()==REV and datetime.now().astimezone().date().isoformat()=='2026-10-25'
    assert not ART.is_symlink() and stat.S_IMODE(ART.stat().st_mode)==0o700
    raws={p.name:read(p) for p in ART.iterdir()}
    plan=json.loads(raws['plan-final.json'],object_pairs_hook=unique_object)
    go=json.loads(raws['go-draft.json'],object_pairs_hook=unique_object)
    raw=raws['pricing.raw.json'];pricing=json.loads(raw)
    assert sha(raws['go-draft.json'])==GO and sha(raw)==RAW
    assert digest(canonical({k:v for k,v in plan.items() if k!='sha256'}))==plan['sha256']==PLAN
    assert plan['measurement_revision']==REV and validate_study(plan)=='q11'
    assert plan['study']==definition('q11') and len(plan['pairs'])==21 and len(plan['warmups'])==2
    assert len({p['case_id'] for p in plan['pairs']})==21
    assert all(p['mode']=='key' and sorted(p['order'])==['B2','BCH'] for p in plan['pairs'])
    assert [p['case_id'] for p in plan['pairs'] if p['comparison']=='extra_C04']==['C04']
    assert sum(p['comparison']=='common_Q8_20' for p in plan['pairs'])==20
    assert plan['provider_error_policy']==POLICY and POLICY['retry'] is False
    assert plan['first_clause_min_chars']==25 and plan['first_clause_any_comma'] is False
    validate_approval(go,plan,'2026-10-25')
    publication=(MAIN/'status/lead-checks.md').read_text().splitlines()
    assert 'T5.70 GO-SHA256: '+GO not in map(str.strip,publication)
    assert 'T5.70 REVOKE-SHA256: '+GO not in map(str.strip,publication)
    try:ApprovalFile(ART/'go-draft.json',GO,MAIN).verify(plan,'2026-10-25')
    except ValueError as exc:assert str(exc)=='GO_not_published_or_revoked'
    else:raise AssertionError('Draft must not authorize execution')
    cfg=load_config(MAIN/'config/config.toml')
    verify_pins(MAIN,plan)
    assert len(plan['source_code_pins'])==477
    verify_price_plan(cfg,plan,raw,pricing)
    assert price_fields(cfg,raw,pricing)['pricing_binding_sha256']==BIND
    assert plan['execution']['settle_s']==[0,30,120] and plan['execution']['shared_slot']=='data/api-run-slot.json'
    effective=harness_config(cfg)
    assert effective.policy.hedge_enabled is effective.brain['policy']['hedge_enabled'] is False
    assert plan['harness_llm_override']==HARNESS_LLM_OVERRIDE=={'hedge_enabled':False}
    assert plan['harness_feature_override']==HARNESS_FEATURE_OVERRIDE
    assert all(getattr(effective.session_policy,k) is False and effective.brain['policy'][k] is False for k in HARNESS_FEATURE_OVERRIDE)
    assert plan['harness_tts_override']==HARNESS_TTS_OVERRIDE
    assert len(effective.tts['chain'])==1 and effective.tts['chain'][0]['engine']=='vieneu_local'
    assert effective.tts.get('fallback') is None and effective.tts['chain'][0].get('fallback') is None
    assert effective.tts['hedge_first_s']==effective.tts['hedge_rest_s']==[]
    assert plan['history_policy']==dict(mode='product_unchanged',max_history_turns=4,max_context_chars=12000)
    assert cfg.policy.light_model==cfg.policy.light_hedge_model=='claude-haiku-5-5' and cfg.policy.max_output_tokens==240
    key_path='~/.config/shopaikey/live-assistant.key'
    assert cfg.brain['key_path']==cfg.tts['key_path']==key_path and all(v==key_path for v in cfg.brain['model_key_paths'].values())
    assert (plan['max_run_vnd'],plan['max_arm_vnd'])==(2500,1250)
    expected={'BCH':dict(prompt='B',cache_system_prompt=True,stt_hint_ms=250,max_output_tokens=240),
        'B2':dict(prompt='B2',cache_system_prompt=True,stt_hint_ms=250,max_output_tokens=320)}
    assert conditions(plan)==expected
    base,cats=build_plan(MAIN,study='q11')
    overlay=json.loads((MAIN/'server/brain/t581-b2.json').read_bytes())
    po=subprocess.check_output(['git','-C',str(MAIN),'show',overlay['po_commit']+':'+overlay['po_document']])
    assert sha(po)==overlay['po_document_sha256'] and overlay['po_commit']=='fdd6421194873eacae79cd4f8a625d851c54b6aa'
    assert all(sha(v['text'].encode())==v['b2_sha256'] for v in overlay['overlays'].values())
    assert base['sha256']==plan['preflight']['source_plan_sha256']
    with patch.object(runtime,'RuntimeFactory',side_effect=AssertionError('no factory')),patch.object(ledger,'BudgetLedger',side_effect=AssertionError('no ledger constructor')),patch('httpx.AsyncClient',side_effect=AssertionError('no HTTP')):
        pf=asyncio.run(build_preflight(cfg,base,cats,raw))
    assert pf==plan['preflight']==json.loads(raws['preflight.json'])
    from types import SimpleNamespace
    from server.brain import t570_binding
    bindings={};hints=[]
    class Factory:
        def __init__(self,selected_config,pricing,ledger,trace,provider_factory):
            prefixes=provider_factory()
            bindings[ledger]=dict(cache=selected_config.brain['cache_system_prompt'],
                tokens=selected_config.policy.max_output_tokens,raw_tokens=selected_config.brain['policy']['max_output_tokens'],
                hedge=selected_config.policy.hedge_enabled,raw_hedge=selected_config.brain['policy']['hedge_enabled'],
                prefix_sha256=[digest(p.encode()) for p in prefixes])
    def voice_factory(hint):hints.append(hint);return lambda hooks:None
    with patch.object(t570_binding,'RuntimeFactory',Factory):
        t570_binding.RuntimeBinding(effective,pricing,SimpleNamespace(arm=lambda arm:arm),cats,
            lambda hooks:None,provider_factory=lambda *,system_cache_prefixes:system_cache_prefixes,
            study=plan['study'],voice_condition_factory=voice_factory)
    assert hints==[250,250]
    for arm,cap in [('BCH',240),('B2',320)]:
        assert bindings[arm]==dict(cache=True,tokens=cap,raw_tokens=cap,hedge=False,raw_hedge=False,
            prefix_sha256=[digest(p.system_prompt.encode()) for p in cats[arm].profiles.values()])
    assert bindings['BCH']['prefix_sha256']!=bindings['B2']['prefix_sha256']
    base['preflight']=pf
    assert execution_plan(base,port=plan['execution']['port'],settle_s=plan['execution']['settle_s'],pricing=pricing,pricing_raw=raw,config=cfg,output=plan['run_paths']['output'],fence=plan['run_paths']['fence'])==plan
    rows=pf['rows'];assert len(rows)==50 and pf['hedge_enabled'] is False and pf['attempts_per_draft_max']==1
    counts={a:{k:sum(r['arm']==a and r['kind']==k for r in rows) for k in ('scored','prelude','warmup')} for a in expected}
    assert counts==dict.fromkeys(expected,dict(scored=21,prelude=3,warmup=1))
    assert {r['case_id'] for r in rows if r['kind']=='prelude'}=={'C05','L02','L03'}
    assert [(r['arm'],r['case_id']) for r in rows if r['kind']=='warmup']==[('BCH','D02'),('B2','D02')]
    totals={a:{b:Decimal(0) for b in ('min','max')} for a in expected}
    for r in rows:
        assert r['max_tokens']==expected[r['arm']]['max_output_tokens'] and r['mode']=='key'
        for b in ('min','max'):
            cost=(Decimal(r['input_bound_'+b])*Decimal('1.25')+r['max_tokens']*Decimal('5'))/1000000*Decimal('3250')
            assert Decimal(r['primary_reserve_'+b+'_vnd'])==cost
            totals[r['arm']][b]+=cost
    assert totals=={'BCH':{'min':Decimal('542.66062500'),'max':Decimal('1129.91531250')},'B2':{'min':Decimal('626.08406250'),'max':Decimal('1213.33875000')}}
    upper=sum(t['max'] for t in totals.values());assert upper==Decimal('2343.25406250')<2500 and all(t['max']<1250 for t in totals.values())
    output,fence=artifact_paths(cfg,plan,plan['run_paths']['output'],plan['run_paths']['fence'])
    paths=[output,fence,Path(str(output)+'.startup.json'),Path(str(output)+'.parent.json'),MAIN/'data/api-run-slot.json',MAIN/'data'/('t570-'+PLAN[:12])]
    assert all(not os.path.lexists(p) for p in paths)
    oldart=MAIN/'data/t570/20261025-160557-l65-q11-run2-preflight'
    baseline=json.loads((OWN/'bench/results/q11-run2-go-review/check.json').read_bytes())
    old_hashes=baseline['artifact_sha256']
    assert all(sha(read(oldart/n))==h for n,h in old_hashes.items())
    oldplan=json.loads(read(oldart/'plan-final.json'))
    assert set(plan['run_paths'].values()).isdisjoint(oldplan['run_paths'].values())
    assert 'T5.70 REVOKE-SHA256: '+baseline['go_raw_sha256'] in map(str.strip,publication)
    lines='\n'.join(publication)
    assert '16:17 Q11 lượt 2 REVOKE + release' in lines and 'SLOT_RELEASED' in lines
    old_result_raw=read(oldart/'result-q11-run2-20261025.json')
    assert sha(old_result_raw)=='3795be6c3b0f31e669ce1ae0734d7ba00ec3625cee4b754bbda16dc217a94f6f'
    old_result=json.loads(old_result_raw)
    assert old_result['plan']['sha256']==baseline['plan_sha256']
    final=old_result['financial_finalization']
    assert final['state']=='SNAPSHOTS_COMPLETE' and [r['offset_s'] for r in final['snapshots']]==[0,30,120]
    assert final['unknown_count']==1 and Decimal(final['unknown_vnd'])==Decimal('25.17531250')
    assert final['drain']['pending_ids']==[] and final['drain']['reserved_count']==0
    assert final['shutdown']['stopped'] and final['shutdown']['child_exit']==0
    # Only finalizer evidence and lead release record are read; no process/GPU probing or release.
    RO_URI=Path(cfg.cost['ledger_path']).resolve().as_uri()+'?mode=ro'
    with sqlite3.connect(RO_URI,uri=True) as conn:
        conn.execute('PRAGMA query_only=ON')
        used=sum((Decimal(r[0]) for r in conn.execute('SELECT amount FROM requests WHERE day=?',('2026-10-25',))),Decimal(0))
        reserved=conn.execute("SELECT count(*) FROM requests WHERE status='reserved'").fetchone()[0]
        count=conn.execute('SELECT count(*) FROM requests').fetchone()[0]
        unknown=conn.execute('SELECT status,amount,reserved,day FROM requests WHERE id=?',('800cb685-7e05-4c78-b2af-8d8ca25a203b',)).fetchone()
        unknown_all=conn.execute("SELECT id,amount FROM requests WHERE status='unknown' AND day='2026-10-25'").fetchall()
    before=json.loads(raws['ledger-before-preflight.json'])
    assert used==Decimal(before['day_total_vnd'])==Decimal('1127.51437500') and reserved==before['reserved_all_count']==0 and count==before['total_rows']==2079
    assert unknown[0]=='unknown' and Decimal(unknown[1])==Decimal(unknown[2])==Decimal('25.17531250') and unknown[3]=='2026-10-25'
    assert unknown_all==[('800cb685-7e05-4c78-b2af-8d8ca25a203b','25.17531250')]
    assert Decimal(before['run2_unknown_retained_vnd'])==Decimal('25.17531250')
    run2_exposure=used-Decimal('1053.33393750')
    assert run2_exposure==Decimal(before['q11_run2_ledger_with_unknown_vnd'])==Decimal('74.18043750')
    team=Decimal('1082.96')+run2_exposure
    assert team==Decimal(before['conservative_team_exposure_vnd'])==Decimal('1157.14043750')
    assert Decimal(before['conservative_team_headroom_vnd'])==20000-team==Decimal('18842.85956250')
    assert Decimal(before['headroom_after_run_cap_vnd'])==20000-team-2500==Decimal('16342.85956250')
    assert all(sha(read(oldart/n))==h for n,h in old_hashes.items())
    assert sha(read(oldart/'result-q11-run2-20261025.json'))==sha(old_result_raw)
    assert head()==REV and all(read(ART/n)==body for n,body in raws.items()) and not BLOCKED
    return dict(state='DRAFT_CROSSCHECK_PASS_NOT_GO',checked_at=datetime.now().astimezone().isoformat(),head=REV,
        plan_sha256=PLAN,go_raw_sha256=GO,pricing_raw_sha256=RAW,pricing_binding_sha256=BIND,
        artifact_sha256={n:sha(v) for n,v in raws.items()},source_pins=477,canonical_rebuild_equal=True,
        counts=counts,conditions=expected,binding=bindings,reserve_intervals=totals,upper_vnd=str(upper),slack_vnd=str(2500-upper),
        ledger=dict(mode='ro',rows=count,day_vnd=str(used),reserved_all=reserved),team_before_q11_lead_vnd='1082.96',conservative_team_vnd=str(team),
        team_headroom_vnd='18842.85956250',team_queried_independently=False,absent_paths=list(map(str,paths)),
        file_modes='0600',folder_mode='0700',go_published=False,approval_file_rejected_as_unpublished=True,
        old_run2_artifact_sha256=old_hashes,old_run2_result_sha256=sha(old_result_raw),
        old_go_revoked=True,lead_recorded_slot_released=True,run_paths_disjoint=True,
        retained_unknown=dict(request_id='800cb685-7e05-4c78-b2af-8d8ca25a203b',amount_vnd=str(Decimal(unknown[1])),reserve_vnd=str(Decimal(unknown[2])),status=unknown[0]),
        run2_exposure_vnd=str(run2_exposure),headroom_after_run_cap_vnd='16342.85956250',
        blocked_attempts=BLOCKED,no_GET_POST_key_GPU_ADB_slot=True)

if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False,indent=2,default=str))
