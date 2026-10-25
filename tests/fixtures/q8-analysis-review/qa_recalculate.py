"""Tính lại raw Q8; không mở private mapping, không xuất bảng nhãn PQR→arm."""
import collections
import csv
from decimal import Decimal
from datetime import datetime
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import sys

ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve()
assert ROOT.name=='laqa-q8-analysis-461fe39'
OWN=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa')
blocked=[]


def audit(event,args):
    bad=event.startswith('socket.') or event=='subprocess.Popen'
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute();mode=args[1];flags=args[2] if len(args)>2 else 0
        bad=bad or p.name=='blind-mapping-private.json' or p.is_relative_to(Path.home()/'.config/shopaikey') or p.is_relative_to(Path('/home/duckcy/work/live-assistant/data'))
        writing=isinstance(mode,str) and any(x in mode for x in 'wax+') or isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)
        bad=bad or writing and not p.is_relative_to(OWN)
    if bad:blocked.append(event);raise RuntimeError('QA_forbidden_IO')


sys.addaudithook(audit)
sha=lambda b:hashlib.sha256(b).hexdigest()
encoded=lambda v:(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
B=ROOT/'server/brain/reviews/q8-20261025'
raw=gzip.decompress((B/'result.json.gz').read_bytes())
assert sha(raw)=='729c94e1c66acb003a16e893bb90997cac686149521f45cc82c062b7b426f36d'
r=json.loads(raw);a=json.loads((B/'analysis/latency-cache-cost.json').read_bytes())
shas=json.loads((B/'ANALYSIS-SHA256.json').read_bytes())
for rel,h in shas.items():assert sha((B/rel).read_bytes())==h
raw_manifest=json.loads((B/'SHA256.json').read_bytes())
for rel,h in raw_manifest['files'].items():assert sha((B/rel).read_bytes())==h
assert raw_manifest['raw_report_sha256']==sha(raw)
ARMS=('B','BC','BCH')
rows={(v['pair'],v['arm']):v for v in r['results']}
assert len(rows)==len(r['results'])==60 and len(r['prelude_results'])==9 and len(r['warmup_results'])==3
trace={kind:{e['attempt_id']:e for e in r['attempt_trace'] if e['type']==kind}
       for kind in ('attempt_start','attempt_selected','attempt_end')}
assert all(len(v)==72 for v in trace.values()) and all(set(v)==set(trace['attempt_start']) for v in trace.values())
payload={p['attempt_id']:p for p in r['request_payloads']};assert len(payload)==72
events=[e for batch in r['telemetry'] for e in batch['events']]
pairs=[];joined={};blind_expected={}
for plan_pair in r['plan']['pairs']:
    pair={k:plan_pair[k] for k in ('pair','case_id','suite','mode')}
    pair.update(statuses={},metrics={},confounds=[],excluded=None)
    for arm in ARMS:
        row=rows[plan_pair['pair'],arm];t=row['timing']
        assert row['status']=='DONE' and row['mode']=='key'
        es=[e for e in events if e.get('session_id')==row['session_id'] and e.get('turn_id')==row['turn']]
        first=[e for e in es if e['ev']=='segment' and not e.get('skipped_empty') and e['t_ms']==t['first_sentence_ready_ms']]
        assert len(first)==1
        f=first[0];rid=f['winner_attempt_id'];p=payload[rid];end=trace['attempt_end'][rid];sel=trace['attempt_selected'][rid]
        assert all(x['session_id']==row['session_id'] and x['arm']==arm for x in (p,end,sel))
        assert sel['turn']==end['turn']==row['turn'] and sel['revision']==end['revision']==f['revision']
        assert row['seg_status'] and all(s=='played' for s in row['seg_status'])
        for k in ('turn_final_ms','llm_first_text_ms','first_sentence_ready_ms','tts_first_byte_ms','playback_start_ms','stt_done_ms','stt_wait_ms'):
            assert type(t[k]) in (int,float) and math.isfinite(t[k])
        metrics=dict(final_to_first_text_ms=t['llm_first_text_ms']-t['turn_final_ms'],
            request_to_first_text_ms=end['ttft_ms'],text_to_segment_ms=t['first_sentence_ready_ms']-t['llm_first_text_ms'],
            final_to_tts_ms=t['tts_first_byte_ms']-t['turn_final_ms'],
            final_to_playback_proxy_ms=t['playback_start_ms']-t['turn_final_ms'],
            header_ms=end['header_ms'],final_to_stt_ms=t['stt_done_ms']-t['turn_final_ms'],
            stt_wait_ms=t['stt_wait_ms'],segment_to_tts_ms=t['tts_first_byte_ms']-t['first_sentence_ready_ms'])
        assert all(v>=0 for v in metrics.values())
        pair['metrics'][arm]=metrics;pair['statuses'][arm]=row['status']
        joined[plan_pair['pair'],arm]=dict(payload=p,end=end,first=f)
        segments=[e for e in es if e['ev']=='segment' and e['stream_id']==f['stream_id']]
        entry={k:row.get(k) for k in ('status','question','stt','answer','model','image','fixture_setup','actual_setup','with_frame','reason','unrun_reason','sentences_total','sentences_played','seg_status','failed_segs','unplayed_segs','interrupted')}
        entry['source']=dict(session_id=row['session_id'],turn=row['turn'],row_sha256=sha(encoded(row)),
            attempt_ids=[e['attempt_id'] for e in r['attempt_trace'] if e['type']=='attempt_start' and e['session_id']==row['session_id'] and e.get('turn')==row['turn']])
        entry['segments']=[{k:e.get(k) for k in ('piece','seg','raw','say','skipped_empty')} for e in segments]
        entry['first_segment']={k:f.get(k) for k in ('piece','seg','raw','say')}
        entry['history_context']=[{k:h.get(k) for k in ('question','stt','answer','image','turn','status','error','actual_setup')} for h in r['prelude_results'] if h.get('session_id')==row['session_id']]
        entry['input_hashes']={k:p[k] for k in ('image_sha256','history_sha256')}
        entry['grades']=dict.fromkeys(('ideas','critical','case_pass','first_segment_useful','label_number_unit_cut','truncated','markdown','intonation','error_class','evidence','D05_strict'))
        blind_expected[sha(encoded(row))]=entry
    selected={arm:rows[plan_pair['pair'],arm] for arm in ARMS}
    for k in ('stt','actual_setup'):
        if any(selected[arm].get(k)!=selected['B'].get(k) for arm in ARMS):pair['confounds'].append(k+'_mismatch')
    for k in ('model','image_sha256','history_sha256','prompt_sha256','system_sha256'):
        if len({joined[plan_pair['pair'],arm]['payload'][k] for arm in ARMS})!=1:pair['confounds'].append(k+'_mismatch')
    pairs.append(pair)
assert pairs==a['pairs'] and len(pairs)==20
assert {p['case_id'] for p in pairs if p['confounds']}=={'L02','L03','C05','N04'}


def dist(v):
    v=sorted(v);n=len(v)
    return dict(n=n,p50=(v[n//2] if n%2 else (v[n//2-1]+v[n//2])/2) if n else None,
                p90=v[(9*n+9)//10-1] if n else None,max=v[-1] if n else None)


groups={};distribution_count=0
for cohort in ('all_DONE','matched_provenance'):
    groups[cohort]={}
    for suite in ('all','guidance','limits'):
        planned=[p for p in pairs if suite=='all' or p['suite']==suite]
        used=[p for p in planned if not p['excluded'] and (cohort=='all_DONE' or not p['confounds'])]
        g=dict(planned=len(planned),n=len(used),excluded_case_ids=[p['case_id'] for p in planned if p not in used])
        metrics=list(used[0]['metrics']['B'])
        for arm in ARMS:
            g[arm]={m:dist([p['metrics'][arm][m] for p in used]) for m in metrics}
            distribution_count+=len(metrics)
            g[arm]['tts_proxy_le_3500']=dict(passed=sum(p['metrics'][arm]['final_to_tts_ms']<=3500 for p in used),n=len(used))
        for later,earlier in (('BC','B'),('BCH','BC'),('BCH','B')):
            g[later+'_minus_'+earlier]={m:dist([p['metrics'][later][m]-p['metrics'][earlier][m] for p in used]) for m in metrics}
            distribution_count+=len(metrics)
        groups[cohort][suite]=g
assert groups==a['groups'] and distribution_count==324
assert [groups['all_DONE']['all'][arm]['tts_proxy_le_3500']['passed'] for arm in ARMS]==[6,7,9]
assert [groups['matched_provenance']['all'][arm]['tts_proxy_le_3500']['passed'] for arm in ARMS]==[6,4,6]
cache={};cost={};hint={};scored_ids={j['end']['attempt_id'] for j in joined.values()}
assert len(scored_ids)==60
for arm in ARMS:
    cache[arm]={}
    for cohort in ('all_payloads','scored'):
        es=[e for rid,e in trace['attempt_end'].items() if e['arm']==arm and (cohort=='all_payloads' or rid in scored_ids)]
        fields=('input_tokens','output_tokens','cache_read_tokens','cache_write_tokens')
        assert all(type(e['usage'][k]) is int and e['usage'][k]>=0 for e in es for k in fields)
        cache[arm][cohort]=dict(requests=len(es),read_requests=sum(e['usage']['cache_read_tokens']>0 for e in es),write_requests=sum(e['usage']['cache_write_tokens']>0 for e in es),**{k:sum(e['usage'][k] for e in es) for k in fields})
    cost[arm]=sum((Decimal(row['vnd']) for rid,row in r['ledger_requests'].items() if r['budget_state']['owners'][rid]==arm),Decimal(0))
    rr=[row for row in rows.values() if row['arm']==arm]
    hint[arm]=dict(scored=len(rr),used_true=sum(row['timing'].get('stt_hint_used') is True for row in rr),source_counts=dict(collections.Counter(row['timing']['stt_source'] for row in rr)))
assert cache==a['cache'] and {k:str(v) for k,v in cost.items()}==a['cost_vnd'] and hint==a['hint']
assert all(row['status'] not in ('reserved','unknown') for row in r['ledger_requests'].values())
for rid,end in trace['attempt_end'].items():
    u=end['usage']
    actual=(Decimal(u['input_tokens'])+5*Decimal(u['output_tokens'])+Decimal('.25')*u['cache_read_tokens']+Decimal('1.25')*u['cache_write_tokens'])*3250/1000000
    assert actual==Decimal(end['cost']['vnd'])==Decimal(r['ledger_requests'][rid]['vnd'])
assert sum(cost.values())==Decimal('450.30537500')
f=r['financial_finalization'];shop=Decimal(f['final_delta_vnd']);total=sum(cost.values())
assert shop==Decimal('450.339500') and abs((total-shop)/shop*100-Decimal(f['diff_pct']))<Decimal('1e-24')
assert f['unknown_count']==0 and f['within_10pct_arithmetic'] is True and f['warnings'][0]['code']=='usage_decreased'
fixtures=json.loads((ROOT/'tests/fixtures/g2/cases.json').read_bytes())
fixture_by_id={c['id']:c for c in fixtures['guidance']+fixtures['observation_limits']}
for p in r['request_payloads']:
    assert p['condition']==p['arm'] and p['cache_system_prompt'] is (p['arm']!='B')
    assert p['stt_hint_ms']==(250 if p['arm']=='BCH' else 0)
    if p['arm']=='B':assert p['cache_prefix_sha256'] is None and p['cache_prefix_bytes']==0
    else:
        # Frame-unavailable instructions follow the cacheable base prefix.
        # The full request system SHA may differ for L01/L02/L03.
        profile=fixture_by_id[p['case_id']]['profile']
        assert p['cache_prefix_bytes']>0 and p['cache_prefix_sha256']==r['plan']['catalogs'][p['arm']][profile]
csvrows=list(csv.DictReader(io.StringIO((B/'analysis/latency.csv').read_text())))
assert len(csvrows)==60
for x in csvrows:
    pair=next(p for p in pairs if p['pair']==int(x['pair']));metrics=pair['metrics'][x['arm']]
    assert x['case_id']==pair['case_id'] and x['confounds']==';'.join(pair['confounds'])
    assert all(float(x[k])==v for k,v in metrics.items())

blind=B/'analysis/blind';packet_raw=(blind/'packet.json').read_bytes();packet=json.loads(packet_raw)
commit=json.loads((blind/'commitment.json').read_bytes())
assert commit['mapping_sha256']==packet['mapping_commitment_sha256']=='60afb8be9fbec512759fd2b8ba0eb7d562c42ade4c7839e1d52ba4a17d524078'
assert sha(packet_raw)==commit['packet_sha256']=='1af3ef8685735c971454595d25ff244a6ce26ae0f5199640932a815318a689ca'
assert commit['report_sha256']==packet['report_sha256']==sha(raw) and commit['release_only_after_PO_score_SHA'] is True
assert packet['scores_locked'] is False and packet['quality']=='UNASSESSED'
assert packet['rubric_commit']=='d69eefc3192556b0ecae5920a5a497afa5107cc1'
assert packet['rubric_sha256']==sha((blind/'rubric.md').read_bytes())==sha((ROOT/'docs/spec/t5.70-quality-rubric.md').read_bytes())
assert packet['cases_sha256']==sha((ROOT/'tests/fixtures/g2/cases.json').read_bytes())
assert len(packet['cases'])==20 and [c['case_id'] for c in packet['cases']]==sorted(p['case_id'] for p in pairs)
forbidden={'arm','condition','pair','timing','t_ms','t_ns','stream_id','winner_attempt_id','cache_system_prompt','cache_prefix_sha256','stt_hint_ms','stt_hint_used','stt_wait_ms','model_requests','pricing_sha256','prompt_sha256','system_sha256','cost','cost_vnd','ttft_ms','header_ms'}


def check_keys(value):
    if isinstance(value,dict):
        assert not forbidden.intersection(value)
        for k,v in value.items():
            assert not k.endswith(('_ms','_ns','_vnd'))
            check_keys(v)
    elif isinstance(value,list):
        for v in value:check_keys(v)


seen=set()
for c in packet['cases']:
    assert {k for k in c if k in ('P','Q','R')}=={'P','Q','R'}
    hashes=set()
    for label in ('P','Q','R'):
        v=c[label];check_keys(v)
        h=v['source']['row_sha256'];assert h not in seen
        assert v==blind_expected[h] and all(x is None for x in v['grades'].values())
        hashes.add(h);seen.add(h)
    expected={sha(encoded(row)) for row in rows.values() if row['case_id']==c['case_id']}
    assert hashes==expected
assert len(seen)==60
md=(blind/'packet.md').read_text()
blocks=[json.loads(s) for s in re.findall(r'```json\n(.*?)\n```',md,re.S)]
assert blocks==[c[label] for c in packet['cases'] for label in ('P','Q','R')]
assert len(blocks)==60
for name,item in packet['fixture_png_sources'].items():
    assert Path(name).name==name and (blind/item['path']).read_bytes()==(ROOT/'tests/fixtures/g2'/name).read_bytes()
    assert sha((blind/item['path']).read_bytes())==item['sha256']
assert a['quality']=='UNASSESSED' and a['device_roundtrip_ms'] is None and a['playback_simulated'] is True
assert not blocked
summary=dict(state='PASS_Q8_RECALCULATION_NOT_QUALITY_ACCEPTANCE',checked_at=datetime.now().astimezone().isoformat(),peer='461fe399fe75fd125142d2b75f0ff8b39c640402',raw_report_sha256=sha(raw),artifact_hashes_verified=len(shas),winner_joins=60,triples=20,matched_triples=16,distribution_count=distribution_count,
    groups=groups,cache=cache,cost_vnd={k:str(v) for k,v in cost.items()},hint=hint,
    csv_rows_verified=60,packet_sha256=sha(packet_raw),mapping_commitment_sha256=commit['mapping_sha256'],
    blind_answers=60,blind_markdown_blocks_equal_json=60,blind_grades_all_null=True,blind_forbidden_fields_absent=True,
    private_mapping_read=False,mapping_digest_not_independently_read=True,
    packet_not_sent_to_PO=True,blocked_attempts=blocked)
OUT.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k not in ('groups','cache')},ensure_ascii=False))
