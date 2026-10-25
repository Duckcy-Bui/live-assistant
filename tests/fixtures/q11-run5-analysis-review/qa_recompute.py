"""Recompute Q11 run5 from pinned Git artifacts; no blind map, live DB or network."""
import sys,os,math,json,gzip,hashlib,subprocess,statistics,types,importlib.util,csv,io
from pathlib import Path
from decimal import Decimal
from datetime import datetime
REV='65e8d9c330b64442e9b8aa2ab2b0503de8ca7291'
BASE='server/brain/reviews/q11-run5-20261025/'
OWN=Path('/home/duckcy/work/live-assistant/.worktrees/la-qa')
BLOCKED=[]
def audit(event,args):
    bad=event.startswith('socket.') and event not in ('socket.__new__',)
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).absolute();s=str(p)
        bad=bad or '/.config/shopaikey/' in s or 'mapping-private' in s or 'blind-mapping' in s
        mode=args[1];flags=args[2]
        writing=isinstance(mode,str) and any(k in mode for k in 'wax+') or isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)
        bad=bad or bool(writing) and p.is_relative_to(Path('/home/duckcy/work/live-assistant')) and not p.is_relative_to(OWN)
    if event=='sqlite3.connect':bad=True
    if event=='subprocess.Popen':
        cmd=args[1];bad=bad or not isinstance(cmd,(list,tuple)) or Path(str(cmd[0])).name!='git' or 'show' not in cmd
    if bad:BLOCKED.append(event);raise RuntimeError('QA forbidden IO')
sys.addaudithook(audit);sys.dont_write_bytecode=True
def blob(p):
    assert 'blind' not in p and 'mapping' not in p
    return subprocess.check_output(['git','show',REV+':'+p])
def sha(b):return hashlib.sha256(b).hexdigest()
def doc(p):return json.loads(blob(p))
def one(items):
    assert len(items)==1,len(items)
    return items[0]
def dist(vals):
    vals=sorted(vals)
    return dict(n=len(vals),p50=statistics.median(vals) if vals else None,p90=vals[math.ceil(len(vals)*.9)-1] if vals else None,max=max(vals) if vals else None)
def close(a,b):
    if isinstance(a,dict):assert set(a)==set(b);return all(close(v,b[k]) for k,v in a.items())
    if isinstance(a,list):assert len(a)==len(b);return all(close(x,y) for x,y in zip(a,b))
    if type(a) in (int,float) and type(b) in (int,float):assert abs(a-b)<.000001,(a,b)
    else:assert a==b,(a,b)
    return True

def main():
    manifests={};checked=0
    for name in ('SHA256.json','ANALYSIS-SHA256.json'):
        m=doc(BASE+name);manifests[name]=sha(blob(BASE+name))
        for p,h in m['files'].items():assert sha(blob(BASE+p))==h;checked+=1
    raw=gzip.decompress(blob(BASE+'result.json.gz'));oldraw=gzip.decompress(blob('server/brain/reviews/q8-20261025/result.json.gz'))
    assert sha(raw)=='8599ab5847ef1f73a18aa0796bd59e210ddeea699cb094ea90b43df202fe9547'
    assert sha(oldraw)=='729c94e1c66acb003a16e893bb90997cac686149521f45cc82c062b7b426f36d'
    r=json.loads(raw);old=json.loads(oldraw);owner=doc(BASE+'analysis/latency-phases-cost.json')
    assert len(r['results'])==42 and all(x['status']=='DONE' for x in r['results'])
    assert len(r['prelude_results'])==6 and len(r['warmup_results'])==2
    idx={(x['case_id'],x['arm']):x for x in r['results']};assert len(idx)==42
    common={p['case_id'] for p in old['plan']['pairs']};assert len(common)==20 and set(c for c,a in idx)==common|{'C04'}
    ends={};starts={};phases={}
    for ev in r['attempt_trace']:
        rid=ev.get('attempt_id')
        if ev['type']=='attempt_end':assert rid not in ends;ends[rid]=ev
        if ev['type']=='attempt_start':assert rid not in starts;starts[rid]=ev
        if ev['type']=='attempt_transport_phase':phases.setdefault(rid,[]).append(ev)
    assert len(ends)==len(starts)==len(phases)==50 and sum(map(len,phases.values()))==500
    calc={};joins={};phase_results={};allresidual=[]
    for rid,events in phases.items():
        assert len(events)==10
        keys={(e['phase'],e['phase_state']):e for e in events};assert len(keys)==10
        prev=-1;metrics={}
        for p in ('connect_tcp','tls','request_headers','request_body','response_headers'):
            a,b=(keys[p,s] for s in ('started','complete'))
            assert prev<=a['elapsed_ms']<=b['elapsed_ms'];prev=b['elapsed_ms']
            assert abs(b['elapsed_ms']-a['elapsed_ms']-b['phase_ms'])<.01
            metrics[p+'_ms']=b['phase_ms']
            assert a['session_id']==b['session_id']==ends[rid]['session_id'] and a['turn']==b['turn']==ends[rid]['turn']
        body=keys['request_body','complete']['elapsed_ms'];hdr=keys['response_headers','complete']['elapsed_ms']
        metrics.update(provider_start_to_body_sent_ms=body,body_sent_to_headers_complete_ms=hdr-body,provider_start_to_headers_complete_ms=hdr)
        phase_results[rid]=metrics
    for key,row in idx.items():
        t=row['timing'];events=[e for batch in r['telemetry'] for e in batch['events'] if e.get('session_id')==row['session_id'] and e.get('turn_id')==row['turn']]
        seg=one([e for e in events if e['ev']=='segment' and not e.get('skipped_empty') and e['t_ms']==t['first_sentence_ready_ms']]);rid=seg['winner_attempt_id']
        end,start=ends[rid],starts[rid];p=one([p for p in r['request_payloads'] if p['attempt_id']==rid]);sel=one([e for e in r['attempt_trace'] if e['type']=='attempt_selected' and e['attempt_id']==rid])
        assert all(e['session_id']==row['session_id'] and e['turn']==row['turn'] for e in (start,end,sel))
        assert p['session_id']==row['session_id'] and p['arm']==row['arm'] and p['case_id']==row['case_id']
        assert sel['revision']==seg['revision'] and row['seg_status'] and set(row['seg_status'])=={'played'}
        assert all(type(t[k]) in (int,float) and math.isfinite(t[k]) for k in ('turn_final_ms','llm_first_text_ms','first_sentence_ready_ms','tts_first_byte_ms','playback_start_ms','stt_done_ms'))
        metrics=dict(final_to_first_text_ms=t['llm_first_text_ms']-t['turn_final_ms'],request_to_first_text_ms=end['ttft_ms'],text_to_segment_ms=t['first_sentence_ready_ms']-t['llm_first_text_ms'],final_to_tts_ms=t['tts_first_byte_ms']-t['turn_final_ms'],final_to_playback_proxy_ms=t['playback_start_ms']-t['turn_final_ms'],final_to_stt_ms=t['stt_done_ms']-t['turn_final_ms'],final_to_request_ms=start['at_ms']-t['turn_final_ms'],request_to_header_ms=end['header_ms'],header_to_first_text_ms=end['ttft_ms']-end['header_ms'],segment_to_tts_ms=t['tts_first_byte_ms']-t['first_sentence_ready_ms'])
        metrics['clock_join_residual_ms']=metrics['final_to_tts_ms']-sum(metrics[k] for k in ('final_to_request_ms','request_to_header_ms','header_to_first_text_ms','text_to_segment_ms','segment_to_tts_ms'))
        allresidual.append(abs(metrics['clock_join_residual_ms']));metrics.update(phase_results[rid]);metrics['header_boundary_residual_ms']=metrics['request_to_header_ms']-metrics['provider_start_to_headers_complete_ms']
        calc[key]=metrics;joins[key]=p
        owned=one([p for p in owner['pairs'] if p['case_id']==key[0]])['metrics'][key[1]];close(metrics,owned)
    confounded=[]
    for c in common:
        a,b=(idx[c,arm] for arm in ('BCH','B2'));pa,pb=(joins[c,arm] for arm in ('BCH','B2'))
        mismatches=[k+'_mismatch' for k in ('model','image_sha256','history_sha256','prompt_sha256') if pa[k]!=pb[k]]
        mismatches += [k+'_mismatch' for k in ('stt','actual_setup') if a.get(k)!=b.get(k)]
        assert mismatches==one([p for p in owner['pairs'] if p['case_id']==c])['confounds']
        if mismatches:confounded.append(c)
    assert set(confounded)=={'C05','L02','L03'}
    summaries={}
    for label,cases in [('common20',sorted(common)),('matched17',sorted(common-set(confounded))),('C04',['C04'])]:
        target=owner['groups']['C04_separate' if label=='C04' else 'common_Q8_20']['matched_provenance' if label=='matched17' else 'both_DONE']['all']
        summary={arm:{m:dist([calc[c,arm][m] for c in cases]) for m in next(iter(calc.values()))} for arm in ('BCH','B2')}
        for arm in ('BCH','B2'):
            summary[arm]['tts_proxy_le_3500']=dict(passed=sum(calc[c,arm]['final_to_tts_ms']<=3500 for c in cases),n=len(cases));close(summary[arm],target[arm])
        summary['B2_minus_BCH']={m:dist([calc[c,'B2'][m]-calc[c,'BCH'][m] for c in cases]) for m in next(iter(calc.values()))};close(summary['B2_minus_BCH'],target['B2_minus_BCH'])
        summaries[label]=summary
    usage={}
    for arm in ('BCH','B2'):
        es=[e for e in ends.values() if e['arm']==arm];assert len(es)==25
        usage[arm]=dict(requests=len(es),max_output_tokens=max(e['usage']['output_tokens'] for e in es),output_gt_240=sum(e['usage']['output_tokens']>240 for e in es),stop_end_turn=sum(e.get('stop_reason')=='end_turn' for e in es),cache_read_requests=sum(e['usage']['cache_read_tokens']>0 for e in es),**{k:sum(e['usage'][k] for e in es) for k in ('input_tokens','output_tokens','cache_read_tokens','cache_write_tokens')})
        for k in ('requests','max_output_tokens','cache_read_requests','input_tokens','output_tokens','cache_read_tokens','cache_write_tokens'):assert usage[arm][k]==owner['usage'][arm]['all_payloads'][k]
        assert usage[arm]['output_gt_240']==0 and usage[arm]['stop_end_turn']==25
        assert sum(x['arm']==arm and x['timing']['stt_hint_used'] is True for x in idx.values())==21
    assert set(r['budget_state']['owners'])==set(r['ledger_requests']) and set(ends)<=set(r['ledger_requests'])
    assert all(Decimal(r['ledger_requests'][rid]['vnd'])==0 and r['ledger_requests'][rid]['status']=='final' for rid in set(r['ledger_requests'])-set(ends))
    costs={arm:sum((Decimal(r['ledger_requests'][rid]['vnd']) for rid in r['ledger_requests'] if r['budget_state']['owners'][rid]==arm),Decimal(0)) for arm in ('BCH','B2')}
    assert {a:str(v) for a,v in costs.items()}==owner['cost_vnd'];assert sum(costs.values())==Decimal(r['financial_finalization']['ledger_vnd'])
    history_metrics={};history_confounds=[]
    oldidx={(x['case_id'],x['arm']):x for x in old['results']}
    for c in sorted(common):
        row=oldidx[c,'BCH'];t=row['timing'];assert row['status']=='DONE'
        seg=one([e for b in old['telemetry'] for e in b['events'] if e['ev']=='segment' and not e.get('skipped_empty') and e.get('session_id')==row['session_id'] and e.get('turn_id')==row['turn'] and e['t_ms']==t['first_sentence_ready_ms']])
        rid=seg['winner_attempt_id'];end=one([e for e in old['attempt_trace'] if e['type']=='attempt_end' and e['attempt_id']==rid]);start=one([e for e in old['attempt_trace'] if e['type']=='attempt_start' and e['attempt_id']==rid]);pay=one([x for x in old['request_payloads'] if x['attempt_id']==rid])
        hm=dict(final_to_first_text_ms=t['llm_first_text_ms']-t['turn_final_ms'],request_to_first_text_ms=end['ttft_ms'],text_to_segment_ms=t['first_sentence_ready_ms']-t['llm_first_text_ms'],final_to_tts_ms=t['tts_first_byte_ms']-t['turn_final_ms'],final_to_playback_proxy_ms=t['playback_start_ms']-t['turn_final_ms'],final_to_stt_ms=t['stt_done_ms']-t['turn_final_ms'],final_to_request_ms=start['at_ms']-t['turn_final_ms'],request_to_header_ms=end['header_ms'],header_to_first_text_ms=end['ttft_ms']-end['header_ms'],segment_to_tts_ms=t['tts_first_byte_ms']-t['first_sentence_ready_ms'])
        hm['clock_join_residual_ms']=hm['final_to_tts_ms']-sum(hm[k] for k in ('final_to_request_ms','request_to_header_ms','header_to_first_text_ms','text_to_segment_ms','segment_to_tts_ms'))
        assert start['session_id']==end['session_id']==pay['session_id']==row['session_id'] and start['turn']==end['turn']==row['turn']
        for k,v in hm.items():close(v,one([x for x in owner['historical_Q8_BCH']['pairs'] if x['case_id']==c])['metrics']['Q8_BCH'][k])
        mismatch=[k+'_mismatch' for k in ('model','image_sha256','history_sha256','prompt_sha256','system_sha256','cache_prefix_sha256','max_tokens','stt_hint_ms') if pay[k]!=joins[c,'BCH'][k]]
        mismatch += [k+'_mismatch' for k in ('stt','actual_setup') if row.get(k)!=idx[c,'BCH'].get(k)]
        assert mismatch==one([x for x in owner['historical_Q8_BCH']['pairs'] if x['case_id']==c])['confounds']
        if mismatch:history_confounds.append(c)
        history_metrics[c]=hm
    assert set(history_confounds)=={'L02','L03','C05'}
    for label,cases in [('all_DONE',sorted(common)),('matched_provenance',sorted(common-set(history_confounds)))]:
        g=owner['historical_Q8_BCH']['groups'][label]
        for metric in history_metrics[cases[0]]:
            close(dist([history_metrics[c][metric] for c in cases]),g['Q8_BCH'][metric])
            close(dist([calc[c,'BCH'][metric]-history_metrics[c][metric] for c in cases]),g['Q11_BCH_minus_Q8_BCH'][metric])
        assert g['Q8_BCH']['tts_proxy_le_3500']==dict(passed=sum(history_metrics[c]['final_to_tts_ms']<=3500 for c in cases),n=len(cases))
    phase_wait_ratios={arm:statistics.median(100*calc[c,arm]['body_sent_to_headers_complete_ms']/calc[c,arm]['request_to_header_ms'] for c in common) for arm in ('BCH','B2')}
    # Byte-rebuild owner checker only AFTER independent recomputation; no private mapping operation.
    pkg='qa_owner_analysis';package=types.ModuleType(pkg);package.__path__=[];sys.modules[pkg]=package
    for short in ('analyze_t570_run3','analyze_q11_run5'):
        name=pkg+'.'+short;m=types.ModuleType(name);m.__package__=pkg;sys.modules[name]=m
        exec(compile(blob('server/brain/reviews/'+short+'.py'),'<pinned '+short+'>','exec'),m.__dict__)
    out=OWN/'.scratch'/('q11-run5-analysis-owner-rebuild-'+datetime.now().strftime('%H%M%S%f'));out.mkdir(exist_ok=False)
    m.export(raw,oldraw,out)
    for name in ('latency-phases-cost.json','latency.csv'):assert (out/name).read_bytes()==blob(BASE+'analysis/'+name)
    assert not BLOCKED
    return dict(verdict='PASS_OFFLINE_ANALYSIS_NOT_QUALITY_OR_AUDIO_ACCEPTANCE',checked_at=datetime.now().astimezone().isoformat(),review_pin=REV,artifacts_verified=checked,manifest_sha256=manifests,raw_sha256=sha(raw),q8_raw_sha256=sha(oldraw),counts=dict(scored=42,prelude=6,warmup=2,attempts=50,transport_phase_events=500),summary=summaries,confounded_case_ids=sorted(confounded),historical_confounded_case_ids=sorted(history_confounds),phase_post_body_ratio_percent=phase_wait_ratios,usage=usage,cost_vnd={a:str(v) for a,v in costs.items()},max_clock_residual_ms=max(allresidual),owner_export_json_csv_byteequal=True,private_mapping_opened=False,po_contacted=False,blocked_attempts=BLOCKED)
if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False,indent=2))
