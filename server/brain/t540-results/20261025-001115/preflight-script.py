"""Bước b chỉ sau 00:00 và HEAD lead chốt. Một GET public; tuyệt đối không POST/key/usage."""
import argparse,datetime,hashlib,json,os,sqlite3,subprocess,sys,tomllib
from pathlib import Path
from decimal import Decimal
from dataclasses import replace
from zoneinfo import ZoneInfo
ROOT=Path('/home/duckcy/work/live-assistant')
sys.path.insert(0,str(ROOT))
p=argparse.ArgumentParser();p.add_argument('--expected-head',required=True);args=p.parse_args()
def now():return datetime.datetime.now(ZoneInfo('Asia/Bangkok'))
def head():return subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
assert now().date().isoformat()=='2026-10-25','wrong_day_no_GET'
assert head()==args.expected_head,'wrong_HEAD_no_GET'
os.umask(0o077)
blocked=[];network_allowed=True
private=Path.home()/'.config/shopaikey'
def audit(ev,a):
    if ev=='open' and isinstance(a[0],(str,bytes,os.PathLike)):
        path=os.path.abspath(os.fsdecode(a[0]))
        if path==str(private) or path.startswith(str(private)+'/'):
            blocked.append('key');raise AssertionError('key_forbidden')
    if not network_allowed and ev in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto','socket.sendmsg'):
        blocked.append(ev);raise AssertionError('network_after_snapshot_forbidden')
sys.addaudithook(audit)
sha=lambda b:hashlib.sha256(b).hexdigest()
oldpaths=[ROOT/'server/brain/runtime-data/t5.40-cache.started.json', ROOT/'server/brain/t5.40-cache-probe.json']
oldhash={str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in oldpaths}
folder=ROOT/'data/t540'/now().strftime('%Y%m%d-%H%M%S-preflight')
folder.mkdir(mode=0o700)
def write(name,value,raw=False):
    b=value if raw else (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
    fd=os.open(folder/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    return sha(b)
cfgraw=tomllib.loads((ROOT/'config/config.toml').read_text())
url=cfgraw['cost']['pricing_url'];assert url=='https://api.shopaikey.com/pricing'
import httpx
sent=now().isoformat()
with httpx.Client(trust_env=False,follow_redirects=False,timeout=15) as client:
    response=client.get(url)
    response.raise_for_status()
    raw=response.content
received=now().isoformat();network_allowed=False
write('pricing.raw.json',raw,True)
write('snapshot-meta.json',dict(url=url,requested_at=sent,received_at=received,http_status=response.status_code,bytes=len(raw),pricing_sha256=sha(raw),auth=False,retries=0))
assert head()==args.expected_head,'HEAD_changed_after_GET'
from server.brain import probe_t540 as P
from server.brain.usage_estimation import request_input_bound
from unittest.mock import patch
output=folder/'report-20261025.json';fence=folder/'started-20261025.json'
with patch.object(P,'BudgetLedger',side_effect=AssertionError('ledger_init_forbidden')),patch.object(P,'PinnedKey',side_effect=AssertionError('key_reader_forbidden')):
    plan,images,cfg=P.build_plan(ROOT,pricing_file=folder/'pricing.raw.json',output=output,fence=fence)
    P.guards.verify_plan(plan,images,cfg)
    pricing=json.loads(raw)
    assert P.selected_binding(pricing,model=P.MODEL,group=P.configured_group(cfg,P.MODEL))==plan['pricing_binding']
    policy=replace(cfg.policy,light_model=P.MODEL,light_hedge_model=P.MODEL,heavy_model=P.MODEL,heavy_hedge_model=P.MODEL,hedge_enabled=False,max_output_tokens=60)
    rates,groups=P.resolve_model_rates(replace(cfg,policy=policy),pricing)
    rows=[]
    for row in plan['rows']:
        img=images[row['ordinal']]
        rows.append(dict(ordinal=row['ordinal'],case=row['case'],input_bound=request_input_bound(row['prompt'],plan['system'],img,()),max_output_tokens=60,reserve_vnd=str(P.reserve_request(rates[P.MODEL],row['prompt'],plan['system'],img,(),60,cfg.cost['credit_to_vnd'])),image_sha256=row['image_sha256']))
total=sum(Decimal(r['reserve_vnd']) for r in rows);assert total<=60
path=Path(cfg.cost['ledger_path']).expanduser().resolve()
with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db:
    pending=db.execute("SELECT count(*) FROM requests WHERE status='reserved'").fetchone()[0]
    ledgerrows=db.execute('SELECT amount,status FROM requests WHERE day=?',('2026-10-25',)).fetchall()
used=sum((Decimal(r[0]) for r in ledgerrows),Decimal(0));cap=Decimal(str(cfg.cost['daily_vnd']))
ledger=dict(mode='ro',path=str(path),day='2026-10-25',rows=len(ledgerrows),accounted_vnd=str(used),pending_all_days=pending,local_remaining_vnd=str(cap-used),team_headroom='lead00:07 confirmed team0 on2026-10-25; no open GO')
write('ledger-before-preflight.json',ledger)
assert pending==0 and cap-used>=60,'ledger_admission_blocked'
absent={str(f.relative_to(ROOT)):not(f.exists() or f.is_symlink()) for f in [ROOT/P.guards.SHARED_SLOT,output,fence]}
assert all(absent.values()),'slot_or_artifact_exists'
plan_file_sha=write('plan-final.json',plan)
go_ref='la-lead T5.40 cache 2026-10-25 '+args.expected_head[:8]
go=dict(version=1,task='T5.40',decision='GO',approved_by='la-lead',day='2026-10-25',plan_sha256=plan['plan_sha256'],max_run_vnd='60',requests=3,key_path=P.KEY_PATH,go_ref=go_ref)
go_sha=write('go-draft.json',go)
assert {str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in oldpaths}==oldhash
assert head()==args.expected_head
team_budget=dict(source='la-lead 2026-10-25 00:07',day='2026-10-25',team_used_vnd='0',other_open_GO=False,day_cap_vnd='20000',remaining_before_probe_vnd='20000',remaining_after_allocating_60_vnd='19940')
assert used==0, 'ledger_does_not_match_lead_day_baseline'
preflight=dict(team_budget=team_budget,state='OFFLINE_PREFLIGHT_NOT_GO',at=now().isoformat(),main_commit=head(),pricing_sha256=sha(raw),pricing_binding_sha256=plan['pricing_binding_sha256'],pricing_binding=plan['pricing_binding'],plan_sha256=plan['plan_sha256'],plan_file_sha256=plan_file_sha,go_draft_sha256=go_sha,go_ref=go_ref,group=groups[P.MODEL],rate=rates[P.MODEL],credit_to_vnd=str(cfg.cost['credit_to_vnd']),rows=rows,total_reserve_vnd=str(total),cap_vnd='60',reserve_slack_vnd=str(60-total),prefix_measurement=plan['prefix_measurement'],run_paths=plan['run_paths'],ledger=ledger,absent_before=absent,old_artifacts_read_only_sha256=oldhash,source_pin_count=len(plan['source_code_pins']),blocked_IO_attempts=blocked,POST_count=0,key_reads=0,usage_GET_count=0,public_pricing_GET_count=1,GO_authorized=False)
write('preflight-final.json',preflight)
write('preflight-script.py',Path(__file__).read_bytes(),True)
summary=dict(folder=str(folder),head=head(),plan_sha256=plan['plan_sha256'],go_draft_sha256=go_sha,pricing_sha256=sha(raw),pricing_binding_sha256=plan['pricing_binding_sha256'],total_reserve_vnd=str(total),ledger=ledger,run_paths=plan['run_paths'],GO_authorized=False)
write('summary.json',summary)
print(json.dumps(summary,ensure_ascii=False,indent=2))
