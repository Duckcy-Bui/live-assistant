"""Đồng hồ/brain/WS giả để kiểm pacing, cap và không mở lại phiên; không phải soak600s."""
import asyncio
from contextlib import asynccontextmanager
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from bench import live_selftest as live
from tests.test_live_selftest import seed_ledger

PLAN=json.loads((live.ROOT/'bench/plans/t4.56-continuous-30.json').read_text())


@pytest.mark.parametrize('failure',[None,'connection_closed','shop_run_cap','prelude_failed',
                                  'last_case_error','last_case_no_audio'])
def test_30_turns_keep_one_connection_and_fake_clock_pacing(tmp_path, monkeypatch, failure):
    ledger,out=tmp_path/'ledger',tmp_path/'out.json';seed_ledger(ledger,10)
    state={'t':0.0,'opens':0,'turns':0,'gets':0,'pauses':[], 'connected':False}
    @asynccontextmanager
    async def connection(report):
        state['opens']+=1
        report['session_ids'].append('one-session')
        report.setdefault('connections',[]).append({'session_id':'one-session','resumed':False})
        state['t']+=10 # welcome/handshake không nằm trong600s giữ WS
        state['connected']=True
        async def send(msg): pass
        try:
            yield SimpleNamespace(session_id='one-session',page=SimpleNamespace(send=send))
        finally:
            state['connected']=False
            state['closed_at']=state['t']
            state['t']+=90 # cleanup/drain ngoài WS không được bù thời lượng
    async def run(c,case,mode,report,**kwargs):
        state['turns']+=1;state['t']+=1
        if failure=='connection_closed' and state['turns']==14: raise ConnectionError
        if failure=='last_case_error' and state['turns']==30:
            state['t']+=50 # đủ600s/số ca nhưng ca cuối vẫn lỗi
            raise ConnectionError
        if failure=='prelude_failed' and state['turns']==5:
            return {'id':case['id'],'mode':mode,'status':'UNRUN','error':'prelude_failed',
                    'no_target_turn':True,'scored':False}
        row={'id':case['id'],'mode':mode,'session_id':c.session_id,'turn':state['turns'],
             'answer':'fake','scored':True,'sentences_total':1,'sentences_played':1,'seg_status':['played']}
        if failure=='last_case_no_audio' and state['turns']==30:
            row.update(sentences_played=0,seg_status=['unacked'])
        return row
    async def sleep(seconds):
        assert state['connected'], 'Không bù thời lượng sau khi WS đã đóng'
        state['pauses'].append(seconds);state['t']+=seconds
    def snapshot():
        state['gets']+=1
        return {'at':'fake','vnd':1000 if failure=='shop_run_cap' and state['turns']==5 else 0}
    monkeypatch.setattr(live,'page_connection',connection)
    monkeypatch.setattr(live,'run_guidance_case',run)
    asyncio.run(live.main(out,live.parse_plan(PLAN['cli_plan']),suite='continuous',audio_source='coral',
        ledger=ledger,min_duration_s=630,turn_interval_s=20,shop_before={'at':'fake','vnd':0},
        shop_snapshotter=snapshot,max_run_vnd=1000,clock=lambda:state['t'],sleeper=sleep))
    r=json.loads(out.read_text());c=r['continuity']
    assert state['opens']==1 and c['session_count']==c['connection_count']==1
    assert r['financial_finalization']=='PENDING_POST_SHUTDOWN_SNAPSHOT_AND_DIFF'
    assert r['shop_usage_after_scope']=='after_last_case_or_prelude_before_shutdown'
    if failure is None:
        assert len(r['results'])==state['turns']==30 and c['time_and_count_met']
        assert r['connected_s']==c['elapsed_s']==630 and r['session_elapsed_s']==730
        assert state['closed_at']==640 and 'stopped' not in r
        assert c['all_ok'] and c['successful_cases']==30
        assert len({x['turn'] for x in r['results']})==30
        assert all(x['session_id']=='one-session' for x in r['results'])
        assert state['gets']==30 and all(x==19 for x in state['pauses'][:30])
        assert state['pauses'][-1]==30 # phần bù thời lượng phải khi WS còn mở
    elif failure=='prelude_failed':
        assert len(r['results'])==30 and 'stopped' not in r
        assert c['executed_cases']==29 and c['unrun_cases']==1
        assert not c['time_and_count_met'] # 30 dòng không có nghĩa 30 lượt đã hỏi
        assert not c['all_ok']
    elif failure in ('last_case_error','last_case_no_audio'):
        assert len(r['results'])==c['executed_cases']==30 and not c['all_ok']
        assert c['successful_cases']==29
        assert c['time_and_count_met'] # điều kiện số ca/thời gian không che lỗi
    else:
        assert r['stopped']==failure and not c['time_and_count_met']
        assert state['turns']==(14 if failure=='connection_closed' else 5)
        assert r['connected_s']<600 # không chờ đủ600 để che lỗi/đánh dấu đạt


@pytest.mark.parametrize('change',[{'plan':[('C01','key')]*29},{'min_duration_s':599},
    {'turn_interval_s':19},{'fresh_session_per_case':True},{'audio_source':'piper'}])
def test_continuous_rejects_short_or_reconnecting_plan_before_money_or_network(tmp_path,monkeypatch,change):
    args=dict(plan=[('C01','key')]*30,min_duration_s=600,turn_interval_s=20,
              fresh_session_per_case=False,audio_source='coral')
    args.update(change)
    monkeypatch.setattr(live,'spent',lambda *a:pytest.fail('không đọc ledger trước khi plan hợp lệ'))
    with pytest.raises(ValueError,match='continuous'):
        asyncio.run(live.main(tmp_path/'out.json',suite='continuous',**args))


def test_paid_plans_are_pinned_and_limits_cannot_run_as_guidance(tmp_path):
    assert len(PLAN['turns'])==30 and PLAN['fresh_session_per_case'] is False
    assert {m:sum(x['mode']==m for x in PLAN['turns']) for m in ['key','silence']}=={'key':15,'silence':15}
    assert live.preload_audio(live.parse_plan(PLAN['cli_plan']),'coral')
    with pytest.raises(ValueError,match='suite'):
        asyncio.run(live.main(tmp_path/'out.json',[('L01','key')]))


def test_limits_keeps_optional_run_duration_without_claiming_continuity(tmp_path,monkeypatch):
    # --min-duration-s trước đây dùng được cho các suite khác; không mất khi sửa continuous.
    from bench import limits_selftest
    ledger,out=tmp_path/'ledger',tmp_path/'out.json';seed_ledger(ledger,10)
    clock=[0.0]
    async def run(*args,**kwargs): return {'id':'L01','mode':'key','answer':'fake'}
    async def sleep(seconds): clock[0]+=seconds
    monkeypatch.setattr(limits_selftest,'run_limit_case',run)
    monkeypatch.setattr(live,'page_connection',lambda *a,**kw:pytest.fail('WS fake không mở'))
    asyncio.run(live.main(out,[('L01','key')],suite='limits',ledger=ledger,min_duration_s=20,
        shop_before={'at':'fake','vnd':0},shop_snapshotter=lambda:{'at':'fake','vnd':0},
        clock=lambda:clock[0],sleeper=sleep))
    report=json.loads(out.read_text())
    assert clock[0]==report['session_elapsed_s']==20 and 'continuity' not in report
