"""T5.67: một dòng/ngày GĐ4 từ health/turns/trial + bằng chứng QA. Chỉ đọc, không mạng/model."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
from server.app import health_report as H

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT.parents[1] if ROOT.parent.name=='.worktrees' else ROOT
TRIAL_EVENTS={'use_start','use_stop','rescue','rescue_none','incident'}
RESCUES={'ctrl_c','restart_service','reboot','reload_page','reopen_firefox','other'}
QUESTIONS=('Q1','Q2','Q3','Q4','Q5')
G3=('latency','correctness','barge_in','cost','privacy','state_restored')


def finite(x):return type(x) in (int,float) and math.isfinite(x)

def union(intervals):
    out=[]
    for a,b in sorted(intervals):
        if not(finite(a) and finite(b)) or b<=a:continue
        if out and a<=out[-1][1]:out[-1][1]=max(out[-1][1],b)
        else:out.append([a,b])
    return out

def subtract(intervals,holes):
    out=union(intervals)
    for left,right in union(holes):
        parts=[]
        for a,b in out:
            if right<=a or left>=b:parts.append([a,b]);continue
            if a<left:parts.append([a,left])
            if right<b:parts.append([right,b])
        out=parts
    return out

def clipped(intervals,day):
    a,b=H.day_bounds(day)
    return union((max(a,x),min(b,y)) for x,y in intervals if y>a and x<b)

def seconds(intervals):return sum(b-a for a,b in union(intervals))/1000

def read_logs(folder,prefix):
    """Chỉ file ngày chuẩn; không nhập file .test-... hoặc .backup vô tình."""
    events=[];bad=[];sources={}
    for path in sorted(Path(folder).glob(f'{prefix}-*.jsonl')):
        if not re.fullmatch(rf'{prefix}-\d{{4}}-\d{{2}}-\d{{2}}\.jsonl',path.name):continue
        data=path.read_bytes();sources[path.name]=hashlib.sha256(data).hexdigest()
        for line_number,line in enumerate(data.splitlines(keepends=True),1):
            try:e=json.loads(line) if line.endswith(b'\n') else None
            except (ValueError,RecursionError):e=None
            ok=isinstance(e,dict) and type(e.get('v')) is int and e['v']==1 and finite(e.get('at_ms'))
            if ok and prefix=='trial':
                ok=e.get('event') in TRIAL_EVENTS and (e['event']!='rescue' or e.get('rescue') in RESCUES)
            if ok and prefix=='turns':ok=e.get('type') in ('assistant_done','cost') and isinstance(e.get('session_id'),str)
            if not ok:bad.append(dict(file=path.name,line=line_number));continue
            events.append(e)
    events.sort(key=lambda e:e['at_ms'])
    return events,bad,sources

def read_health(folder):
    events=[];bad=[];sources={}
    for path in sorted(Path(folder).glob('health-*.jsonl')):
        if not re.fullmatch(r'health-\d{4}-\d{2}-\d{2}\.jsonl',path.name):continue
        rows,n=H.read_events(path);events.extend(rows)
        if n:bad.append(dict(file=path.name,bad_lines=n))
        sources[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    events.sort(key=lambda e:e['at_ms'])
    return events,bad,sources


def trial_day(events,day,review):
    d0,d1=H.day_bounds(day);opened={};intervals=[];vision=False;issues=[]
    allowed=review.get('session_ids')
    scope=set(allowed) if isinstance(allowed,list) and all(isinstance(x,str) for x in allowed) else None
    for e in events:
        sid=e.get('session_id')
        if not isinstance(sid,str) or not sid or (scope is not None and sid not in scope):continue
        if e['event']=='use_start':opened.setdefault(sid,e)
        elif e['event']=='use_stop' and sid in opened:
            start=opened.pop(sid)
            if e['at_ms']>start['at_ms']:
                intervals.append(dict(session_id=sid,start=start['at_ms'],end=e['at_ms']))
                if (start.get('vision')=='on' or e.get('vision')=='on') and e['at_ms']>d0 and start['at_ms']<d1:vision=True
            else:issues.append('inverted_use_interval')
    open_ids=[sid for sid,e in opened.items() if e['at_ms']<d1]
    for sid in open_ids:issues.append('unclosed_use_interval')
    relevant=[e for e in events if d0<=e['at_ms']<d1 and (scope is None or e.get('session_id') in scope)]
    rescue=Counter(e['rescue'] for e in relevant if e['event']=='rescue')
    none=[e['at_ms'] for e in relevant if e['event']=='rescue_none']
    prior=[e['at_ms'] for e in relevant if e['event']=='rescue']
    if none and prior and max(none)>min(prior):issues.append('rescue_none_conflicts_with_recorded_rescue')
    zero_checked=bool(none) and not prior
    have=bool(relevant) or any(x['end']>d0 and x['start']<d1 for x in intervals)
    return dict(status='OBSERVED' if have else 'UNRUN',intervals=intervals,
        closed_use=clipped([(x['start'],x['end']) for x in intervals],day),open_sessions=open_ids,
        manual_server_restarts=sum(rescue[k] for k in ('ctrl_c','restart_service')) if prior or zero_checked else None,
        reboot_rescues=rescue['reboot'] if prior or zero_checked else None,
        other_interventions=sum(rescue[k] for k in ('reload_page','reopen_firefox','other')) if prior or zero_checked else None,
        rescues_by_kind=dict(rescue),zero_checked=zero_checked,
        trial_incidents=sum(e['event']=='incident' for e in relevant),vision_observed=vision,issues=issues)


def turns_day(events,day,intervals):
    d0,d1=H.day_bounds(day);rows={};daily_cost=[]
    selected={r['session_id'] for r in intervals}
    for e in events:
        sid,turn=e.get('session_id'),e.get('turn')
        if not isinstance(sid,str) or sid not in selected:continue
        if e['type']=='cost' and isinstance(e.get('cost'),dict) and d0<=e['at_ms']<d1:
            daily_cost.append((e['at_ms'],e['cost']))
        if type(turn) is not int or turn<=0:continue
        row=rows.setdefault((sid,turn),dict(session_id=sid,turn=turn,first_at=e['at_ms'],final=None,done=None,last=None,timing={}))
        for key in ('timing','turn_timing'):
            t=e.get(key)
            if isinstance(t,dict):row['timing'].update({k:v for k,v in t.items() if finite(v)})
        row['final']=row['timing'].get('turn_final_ms')
        if e['type']=='assistant_done':row['done']=e
        else:
            cost=e.get('cost')
            if not isinstance(cost,dict):continue
            last=cost.get('last')
            if isinstance(last,dict) and last.get('turn')==turn:row['last']=last
    asked=[];excluded=Counter();candidates=0
    for r in rows.values():
        done=r['done'] or {};timing=r['timing'];final=r['final']
        if str(done.get('model','')).lower()=='fake' or (r['last'] or {}).get('llm_model')=='fake':
            excluded['fake']+=1;continue
        if 'observe_eligible_ms' in timing or done.get('source')=='observe':excluded['observe']+=1;continue
        if not finite(final):
            if done and d0<=done['at_ms']<d1:candidates+=1
            else:excluded['draft_or_cost_only']+=1
            continue
        if not(d0<=final<d1 and any(iv['session_id']==r['session_id'] and iv['start']<=final<iv['end'] for iv in intervals)):
            excluded['outside_confirmed_use']+=1;continue
        asked.append(r)
    replies=errors=interrupted=incomplete=0
    for r in asked:
        done=r['done']
        if not done:incomplete+=1;continue
        if (finite(done.get('sentences_played')) and done['sentences_played']>0) or finite(r['timing'].get('playback_start_ms')):replies+=1
        interrupted+=done.get('interrupted') is True
        reason=str(done.get('reason') or '')
        if done.get('failed_segs') or any(code in reason for code in ('timeout','failed','error','budget')):errors+=1
        elif done.get('sentences_played') is None and not finite(r['timing'].get('playback_start_ms')):incomplete+=1
    latest=max(daily_cost,key=lambda x:x[0]) if daily_cost else None
    money=dict(app_today_vnd=None,unknown_today_vnd=None,observed_at_ms=None,unreconciled_turns=0)
    if latest:
        money.update(app_today_vnd=latest[1].get('today') if finite(latest[1].get('today')) else None,
            unknown_today_vnd=latest[1].get('unknown_vnd') if finite(latest[1].get('unknown_vnd')) else None,observed_at_ms=latest[0])
    money['unreconciled_turns']=sum(not r['last'] or r['last'].get('unknown') is not False for r in asked)
    return dict(real_asked=len(asked),with_audio_reply=replies,turn_errors=errors,interrupted=interrupted,
        with_frame=sum((r['done'] or {}).get('with_frame') is True for r in asked),
        incomplete=incomplete,ambiguous_without_final=candidates,excluded=dict(excluded),money=money)


def policy_state(policy):
    required={'Q1':('working_days',),'Q2':('rescue_reboot_fails','allow_normal_reboot'),
              'Q3':('max_other_interventions',),'Q4':('allow_registered_changes',),
              'Q5':('max_disruptions','max_single_downtime_s','max_total_downtime_s','allow_severe')}
    decisions={};unresolved=[]
    for q in QUESTIONS:
        value=policy.get(q)
        valid=isinstance(value,dict) and value.get('confirmed') is True and bool(value.get('evidence'))
        valid=valid and all(k in value for k in required[q])
        if valid:
            if q=='Q1':valid=isinstance(value['working_days'],list) and all(isinstance(d,str) for d in value['working_days'])
            if q=='Q2':valid=all(type(value[k]) is bool for k in required[q])
            if q=='Q3':valid=type(value['max_other_interventions']) is int and value['max_other_interventions']>=0
            if q=='Q4':valid=type(value['allow_registered_changes']) is bool
            if q=='Q5':valid=type(value['max_disruptions']) is int and all(finite(value[k]) and value[k]>=0 for k in required[q][:-1]) and type(value['allow_severe']) is bool
        decisions[q]=value if valid else 'chưa chốt'
        if not valid:unresolved.append(q)
    return decisions,unresolved


def daily(day,health_events,trial_events,turn_events,review=None,policy=None,bad=None):
    review=review or {};policy=policy or {};bad=bad or []
    decisions,unresolved=policy_state(policy);missing=[];failed=[]
    if unresolved:missing.append('unchosen_policy:'+','.join(unresolved))
    if not review.get('confirmed'):missing.append('day_review_not_confirmed')
    tr=trial_day(trial_events,day,review)
    if tr['status']=='UNRUN':missing.append('trial_UNRUN')
    missing.extend(tr['issues'])
    intervals=tr['intervals'];sids={x['session_id'] for x in intervals}
    runs={H.run_key(e) for e in health_events if e.get('session_id') in sids}
    he=[e for e in health_events if H.run_key(e) in runs and (not e.get('session_id') or e.get('session_id') in sids)]
    health=H.summarize_day(he,H.timeline(he,None),day)
    if health['no_data']:missing.append('health_UNRUN')
    if sids-{e.get('session_id') for e in he if isinstance(e.get('session_id'),str)}:missing.append('health_missing_session_scope')
    if bad:missing.append('invalid_source_lines')
    turns=turns_day(turn_events,day,intervals)
    if not turns['real_asked']:missing.append('no_confirmed_real_turns')
    if not review.get('turns_complete'):missing.append('turn_coverage_unconfirmed')
    if turns['incomplete'] or turns['ambiguous_without_final']:missing.append('incomplete_turn_evidence')
    d0,d1=H.day_bounds(day)
    disruptions=[e for e in review.get('disruptions',[]) if e.get('confirmed') is True and finite(e.get('at_ms')) and d0<=e['at_ms']<d1]
    spans=[];unknown=0;automatic=0;net_recovery=[];unknown_recovery=0
    for e in disruptions:
        at=e.get('at_ms')
        if not finite(at) or not d0<=at<d1:continue
        automatic+=e.get('automatic') is True
        start,end=e.get('started_ms'),e.get('ended_ms')
        if finite(start) and finite(end) and end>=start:spans.append((start,end))
        else:unknown+=1
        if e.get('kind')=='network':
            available=e.get('network_available_ms');restored=e.get('restored_ms')
            if finite(available) and finite(restored) and restored>=available:
                recovery=(restored-available)/1000;net_recovery.append(recovery)
                if recovery>30:failed.append('network_recovery_over_30s')
            else:unknown_recovery+=1
        if e.get('state_restored') is False:failed.append('state_not_restored')
    spans=clipped(spans,day)
    use=subtract(tr['closed_use'],spans)
    minutes=seconds(use)/60 if tr['closed_use'] or review.get('usage_complete') is True else None
    if tr['status']=='UNRUN':minutes=None
    if not review.get('usage_complete'):missing.append('usage_coverage_unconfirmed')
    if not review.get('manual_actions_complete'):missing.append('manual_coverage_unconfirmed')
    if not review.get('incidents_complete'):missing.append('incident_coverage_unconfirmed')
    if unknown or unknown_recovery:missing.append('unknown_disruption_duration_or_recovery')
    if (health['errors'] or health['unclean_restarts'] or health['heartbeat_gaps']) and review.get('health_signals_reviewed') is not True:
        missing.append('health_signals_not_classified')
    if tr['trial_incidents'] and review.get('trial_notes_reviewed') is not True:missing.append('trial_incident_impact_unclassified')
    if (tr['manual_server_restarts'] or 0)>0:failed.append('confirmed_manual_server_restart')
    if tr['manual_server_restarts'] is None:missing.append('manual_restart_zero_not_confirmed')
    if decisions['Q1']!='chưa chốt' and day not in decisions['Q1']['working_days']:missing.append('day_not_registered')
    if decisions['Q2']!='chưa chốt':
        if tr['reboot_rescues'] and decisions['Q2']['rescue_reboot_fails']:failed.append('rescue_reboot')
        if health['reboots']:
            reboots=review.get('reboots',[])
            if len(reboots)<health['reboots']:missing.append('reboot_purpose_unclassified')
            for e in reboots:
                if e.get('confirmed') is not True:missing.append('reboot_not_confirmed');continue
                if e.get('purpose')=='rescue' and decisions['Q2']['rescue_reboot_fails']:failed.append('rescue_reboot')
                elif e.get('purpose')=='normal':
                    if not decisions['Q2']['allow_normal_reboot']:failed.append('normal_reboot_breaks_trial')
                    elif e.get('automatic_restore') is not True:missing.append('normal_reboot_restore_not_proven')
                else:missing.append('reboot_purpose_unclassified')
    if decisions['Q3']!='chưa chốt' and (tr['other_interventions'] or 0)>decisions['Q3']['max_other_interventions']:
        failed.append('other_interventions_over_selected_limit')
    changes=review.get('planned_changes',[])
    if len(health['commits'])>1 and not changes:missing.append('version_change_unclassified')
    if changes and decisions['Q4']!='chưa chốt':
        if not decisions['Q4']['allow_registered_changes']:failed.append('version_or_config_changed')
        elif any(e.get('registered') is not True or e.get('confirmed') is not True for e in changes):missing.append('change_not_registered')
    if decisions['Q5']!='chưa chốt':
        q=decisions['Q5'];durations=[(e['ended_ms']-e['started_ms'])/1000 for e in disruptions
            if finite(e.get('started_ms')) and finite(e.get('ended_ms')) and e['ended_ms']>=e['started_ms']]
        if len(disruptions)>q['max_disruptions'] or seconds(spans)>q['max_total_downtime_s'] or any(x>q['max_single_downtime_s'] for x in durations):
            failed.append('disruptions_over_selected_limit')
        if not q['allow_severe'] and any(e.get('severe') is True for e in disruptions):failed.append('severe_disruption')
    vision=review.get('vision_work_confirmed') is True and (tr['vision_observed'] or turns['with_frame']>0)
    if not vision:missing.append('real_vision_work_not_confirmed')
    if minutes is None or minutes<60 or turns['real_asked']<30:missing.append('insufficient_60min_30turn_sample')
    for criterion in G3:
        value=review.get('g3',{}).get(criterion)
        if value is False:failed.append('inherited_'+criterion)
        elif value is not True:missing.append('unassessed_'+criterion)
    financial=review.get('financial',{});money=turns['money']
    if money['unreconciled_turns']:missing.append('turn_money_unsettled_or_missing')
    money.update(shop_delta_vnd=None,ledger_final_vnd=None,unknown_final_vnd=None,within_10pct=None,status='chưa đối soát')
    if (financial.get('confirmed') is True and financial.get('after_drain') is True and financial.get('day')==day
            and financial.get('evidence') and all(finite(financial.get(k)) and financial[k]>=0 for k in ('ledger_vnd','shop_vnd','unknown_vnd'))):
        ledger,shop=financial['ledger_vnd'],financial['shop_vnd']
        within=abs(ledger-shop)<=shop*.1 if shop>0 else ledger==0
        money.update(shop_delta_vnd=shop,ledger_final_vnd=ledger,unknown_final_vnd=financial['unknown_vnd'],within_10pct=within,
                     status='đã đối soát' if within and financial['unknown_vnd']==0 else 'chưa đối soát')
        if not within:failed.append('money_difference_over_10pct')
        if financial['unknown_vnd']>0:missing.append('unsettled_money')
    else:missing.append('money_not_reconciled_after_drain')
    status='không đạt' if failed else 'chưa đủ bằng chứng' if missing else 'đạt'
    turns_known=bool(turns['real_asked']) or bool(turn_events and sids and review.get('turns_complete'))
    return dict(schema_version=1,day=day,status=status,scope='một ngày; không thay nghiệm thu ba ngày',
        real_use_minutes=round(minutes,3) if minutes is not None else None,real_use_intervals=use,
        real_turns=turns['real_asked'] if turns_known else None,with_reply=turns['with_audio_reply'] if turns_known else None,
        turn_errors=turns['turn_errors'] if turns_known else None,interrupted_turns=turns['interrupted'] if turns_known else None,
        turn_counts=turns,manual_restart_confirmed=tr['manual_server_restarts'],reboot_rescues=tr['reboot_rescues'],
        other_manual_interventions=tr['other_interventions'],automatic_recoveries=automatic if review.get('incidents_complete') else None,
        downtime_known_s=round(seconds(spans),3) if spans or review.get('incidents_complete') else None,
        downtime_unknown=unknown if review.get('incidents_complete') else None,unknown_network_recovery=unknown_recovery,
        health_signals=dict(app_errors=health['errors'] if not health['no_data'] else None,
            unclean_restarts=health['unclean_restarts'] if not health['no_data'] else None,
            ws_reconnects=health['ws_reconnects'] if not health['no_data'] else None,
            heartbeat_gaps=health['heartbeat_gaps'] if not health['no_data'] else None,no_data=health['no_data']),
        money=money,trial_status=tr['status'],policies=decisions,missing=sorted(set(missing)),failed=sorted(set(failed)),
        limitations=['Có đáp dựa trên ACK/mốc phát, không tự chấm nội dung đúng.',
                     'ws_reconnect không tự chứng minh phục hồi tự động hoặc mốc mạng có lại.',
                     'Phút dùng thật lấy từ trial đã đóng, trừ gián đoạn có bằng chứng; không lấy uptime.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--logs-dir',type=Path,required=True);parser.add_argument('--day',action='append',required=True)
    parser.add_argument('--evidence',type=Path);parser.add_argument('--policy',type=Path)
    parser.add_argument('--format',choices=('jsonl','text'),default='jsonl');parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    review=json.loads(args.evidence.read_text()) if args.evidence else {}
    policy=json.loads(args.policy.read_text()) if args.policy else {}
    he,hbad,hsrc=read_health(args.logs_dir)
    te,tbad,tsrc=read_logs(args.logs_dir,'trial');ue,ubad,usrc=read_logs(args.logs_dir,'turns')
    sources={**hsrc,**tsrc,**usrc}
    lines=[]
    for day in args.day:
        row=daily(day,he,te,ue,review.get('days',{}).get(day,{}),policy,
                  tbad+ubad+hbad)
        row['sources_sha256']=sources
        if args.format=='jsonl':lines.append(json.dumps(row,ensure_ascii=False,allow_nan=False))
        else:
            value=lambda x:'UNRUN' if x is None else str(x)
            lines.append(f"{day} | phút thật={value(row['real_use_minutes'])} | lượt/đáp/lỗi={value(row['real_turns'])}/{value(row['with_reply'])}/{value(row['turn_errors'])} | restart tay={value(row['manual_restart_confirmed'])} | tay khác={value(row['other_manual_interventions'])} | tự phục hồi={value(row['automatic_recoveries'])} | gián đoạn biết/chưa biết={row['downtime_known_s']}s/{value(row['downtime_unknown'])} | app/unknown={value(row['money']['app_today_vnd'])}/{value(row['money']['unknown_today_vnd'])}đ | {row['status']} | Q1–Q5="+','.join(q+':'+('chưa chốt' if row['policies'][q]=='chưa chốt' else 'đã nhập') for q in QUESTIONS))
    text='\n'.join(lines)+'\n'
    if args.out:
        path=args.out.absolute()
        if not path.parent.resolve().is_relative_to(PROJECT.resolve()):parser.error('Output chỉ trong project')
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w') as file:file.write(text)
    else:print(text,end='')

if __name__=='__main__':main()
