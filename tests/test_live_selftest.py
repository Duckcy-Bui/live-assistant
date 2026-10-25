"""Kiểm công cụ live bằng dữ liệu giả; không mở WS/GPU/Piper/API."""
from server.app.tests.waits import WAIT_S
import sqlite3
import asyncio
import datetime
from contextlib import asynccontextmanager
import hashlib
import io
import json
from types import SimpleNamespace
import wave

import pytest
from PIL import Image

from bench import live_selftest as live
from bench.live_selftest import Page, parse_plan, spent, summarize, case_pause_s
from server.app import protocol as P


def test_plan_rejects_nonfixture_and_unknown_mode_before_connect():
    assert parse_plan('C01:key,G01:silence') == [('C01', 'key'), ('G01', 'silence')]
    for value in ('../personal:key', 'C01:live', 'C01:key:extra', ''):
        with pytest.raises(ValueError):
            parse_plan(value)


def test_summary_8_each_mode_preserves_missing_timing_and_true_failed_segments():
    rows = []
    for mode in ('key', 'silence'):
        for i in range(8):
            rows.append({'mode': mode, 'answer': 'fixture', 'ms': {'final_to_tts_first_byte': (i+1)*100},
                         'sentences_total': 3, 'sentences_played': 1, 'failed_segs': [1] if i == 0 else [],
                         'seg_status': ['played', 'failed' if i == 0 else 'unacked', 'unacked'],
                         'deferred': 1, 'notices': [{'code': 'tts_fallback_local'}] if i == 0 else []})
    rows[-1]['ms']['final_to_tts_first_byte'] = None
    before = {'day': '2026-10-22', 'total_vnd': 327, 'unknown_vnd': 10}
    result = summarize(rows, before, {**before, 'total_vnd': 1000, 'unknown_vnd': 40})
    key, silence = result['by_mode']['key'], result['by_mode']['silence']
    assert key['p50_final_to_tts_first_byte_ms'] == 450
    assert key['p90_final_to_tts_first_byte_ms'] == 800
    assert silence['p50_final_to_tts_first_byte_ms'] == 400
    assert silence['p90_final_to_tts_first_byte_ms'] == 700
    assert silence['n_timing'] == 7 and silence['n_missing_or_invalid_timing'] == 1
    # total-played=2 không có nghĩa mất2câu; chỉ failed_segs[1] là bằng chứng.
    assert key['lost_sentences'] == 1 and key['fallback_count'] == 1
    assert key['deferred_sentences'] == 8
    assert result['ledger_delta_vnd'] == 673 and result['unknown_delta_vnd'] == 30


def test_cancelled_sentences_are_counted_but_missing_ack_is_separate():
    rows = [
        {'mode': 'key', 'answer': '', 'interrupted': True, 'sentences_total': 3, 'sentences_played': 0,
         'failed_segs': [], 'seg_status': ['cancelled'] * 3, 'reason': 'final_audio_timeout'},
        {'mode': 'key', 'answer': 'fixture', 'sentences_total': 2, 'sentences_played': 1,
         'failed_segs': [], 'seg_status': ['played', 'unacked']},
    ]
    snapshot = {'day': 'a', 'total_vnd': 10, 'unknown_vnd': 2}
    result = summarize(rows, snapshot, snapshot)['by_mode']['key']
    assert result['lost_sentences'] == 3 and result['tts_failed_sentences'] == 0
    assert result['unacked_sentences'] == 1 and result['unplayed_sentences'] == 4
    assert result['interrupted_turns'] == 1 and result['missing_turns'] == 1


def test_text_sent_to_shop_is_counted_even_if_local_voice_wins():
    rows = [{'session_id':'s1','turn':1,'mode':'key','notices':[]},
            {'session_id':'s1','turn':2,'mode':'key','notices':[{'code':'tts_fallback_local'}]},
            {'session_id':'s2','turn':1,'mode':'key','notices':[{'code':'tts_text_sent'}]}]
    def event(sid, turn, flag):
        return {'session_id':sid,'message':{'type':'cost','last':{'turn':turn,'tts_text_sent':flag}}}
    report = {'results':rows, 'prelude_results':[], 'cost_events':[
        event('s1',1,False),event('s1',1,True),event('s1',1,True),event('s1',1,False),
        event('s1',2,False),event('s2',1,'true'),
        {'session_id':'s2','message':{'type':'cost','last':None,
            'rows':[{'turn':1,'tts_text_sent':True}]}}]}
    live.apply_cost_evidence(report)
    snapshot = {'day':'fake','total_vnd':0,'unknown_vnd':0}
    result = summarize(rows,snapshot,snapshot)['by_mode']['key']
    assert [r['tts_text_sent'] for r in rows] == [True, False, None]
    assert rows[0]['cost_event_indices'] == [0,1,2,3]
    assert result['tts_text_sent_turns']==1 and result['tts_text_sent_unknown_turns']==1
    assert result['tts_text_sent_source']=='cost.last.tts_text_sent'
    assert 'tts_text_sent_notices' not in result
    assert result['fallback_count']==1 # gửi chữ không có nghĩa shop thắng hedge


def test_cost_events_keep_prelude_and_other_session_separate_from_scored_turn():
    scored = {'session_id':'s2','turn':2,'mode':'key'}
    prelude = {'session_id':'s2','turn':1,'mode':'key'}
    report = {'results':[scored], 'prelude_results':[prelude], 'cost_events':[
        {'session_id':'s1','message':{'type':'cost','last':{'turn':2,'tts_text_sent':True}}},
        {'session_id':'s2','message':{'type':'cost','last':{'turn':1,'tts_text_sent':True}}},
        {'session_id':'s2','message':{'type':'cost','last':{'turn':2}}},
        {'session_id':'s2','message':{'type':'cost','last':{'turn':True,'tts_text_sent':True}}}]}
    live.apply_cost_evidence(report)
    assert prelude['tts_text_sent'] is True and scored['tts_text_sent'] is None
    snapshot = {'day':'fake','total_vnd':0,'unknown_vnd':0}
    summary = summarize([scored],snapshot,snapshot)['by_mode']['key']
    assert summary['tts_text_sent_turns']==0 and summary['tts_text_sent_unknown_turns']==1


def test_ws_reader_records_cost_after_done_and_during_stop_without_real_network(monkeypatch):
    sockets=[]
    class Socket:
        def __init__(self): self.inbox=asyncio.Queue()
        async def send(self, raw):
            if isinstance(raw, bytes): return
            message=json.loads(raw)
            if message['type']=='hello':
                for value in (
                    {'type':'welcome','session_id':'fixture-cost','session':'active',
                     'resumed':False,'profile':{'id':'chung'}},
                    {'type':'cost','last':{'turn':1,'tts_text_sent':False}}):
                    await self.inbox.put(json.dumps(value))
            elif message['type']=='session_stop':
                await self.inbox.put(json.dumps({'type':'cost','last':{'turn':1,'tts_text_sent':True},
                                                'rows':None,'today':20}))
                await self.inbox.put(json.dumps({'type':'session_stop'}))
        def __aiter__(self): return self
        async def __anext__(self): return await self.inbox.get()
    @asynccontextmanager
    async def connect(*args,**kwargs):
        socket=Socket();sockets.append(socket);yield socket
    monkeypatch.setattr(live,'connect',connect)
    report={'session_ids':[],'health_not_ready':[],'microphone_packets_sent':0,'ack_callback_errors':[],
            'results':[],'prelude_results':[]}
    async def scenario():
        async with live.page_connection(report) as connection:
            cost=await asyncio.wait_for(connection.inbox.get(),WAIT_S)
            assert cost['type']=='cost'
            report['results'].append({'session_id':connection.session_id,'turn':1,'mode':'key'})
            await sockets[0].inbox.put(json.dumps({'type':'assistant_done','turn':1}))
            assert (await asyncio.wait_for(connection.inbox.get(),WAIT_S))['type']=='assistant_done'
        live.apply_cost_evidence(report)
    asyncio.run(scenario())
    events=report['cost_events']
    assert len(events)==2 and all(e['session_id']=='fixture-cost' for e in events)
    assert all(type(e['received_at_ms']) in (int,float) for e in events)
    assert [e['message']['last']['tts_text_sent'] for e in events]==[False,True]
    assert events[1]['message']['today']==20 # giữ tin cost gốc, không chỉ một cờ
    assert report['results'][0]['tts_text_sent'] is True


def test_main_checkpoint_revises_old_turn_for_late_cost_after_case(tmp_path,monkeypatch):
    ledger,out=tmp_path/'ledger',tmp_path/'report.json';seed_ledger(ledger,10)
    @asynccontextmanager
    async def connection(report):
        report['session_ids'].append('late')
        report['cost_events'].append({'session_id':'late','message':{'type':'cost',
            'last':{'turn':1,'tts_text_sent':False}}})
        yield SimpleNamespace(session_id='late',page=object())
        report['cost_events'].append({'session_id':'late','message':{'type':'cost',
            'last':{'turn':1,'tts_text_sent':True}}})
    async def run(*args,**kwargs):
        return {'id':'C01','mode':'key','session_id':'late','turn':1,'answer':'Mẫu.'}
    async def sleep(*args): pass
    monkeypatch.setattr(live,'page_connection',connection)
    monkeypatch.setattr(live,'run_guidance_case',run)
    monkeypatch.setattr(live.asyncio,'sleep',sleep)
    asyncio.run(live.main(out,[('C01','key')],ledger=ledger,fresh_session_per_case=True,
        shop_before={'at':'fixture','vnd':10},shop_snapshotter=lambda:{'at':'fixture','vnd':10}))
    result=json.loads(out.read_text())
    assert result['schema_version']==6 and len(result['cost_events'])==2
    assert result['results'][0]['tts_text_sent'] is True
    assert result['results'][0]['cost_event_indices']==[0,1]
    assert result['summary']['by_mode']['key']['tts_text_sent_turns']==1


def test_think_route_counts_only_observed_sonnet_and_pacing_preserves_time():
    snapshot = {'day': 'a', 'total_vnd': 10, 'unknown_vnd': 2}
    result = summarize([{'mode': 'think', 'model': 'claude-sonnet-5-5'},
                        {'mode': 'think', 'model': 'claude-haiku-4-5'}], snapshot, snapshot)
    assert result['by_mode']['think']['think_route_confirmed'] == 1
    assert case_pause_s(8, 20) == 12
    assert case_pause_s(30, 20) == 1.5


def test_missing_sentence_metadata_is_unknown_and_day_rollover_has_no_delta():
    row = {'mode': 'key', 'answer': 'fixture', 'ms': {'final_to_tts_first_byte': -1}}
    result = summarize([row], {'day': 'a', 'total_vnd': 10, 'unknown_vnd': 2},
                       {'day': 'b', 'total_vnd': 0, 'unknown_vnd': 0})
    assert result['by_mode']['key']['lost_sentences'] is None
    assert result['by_mode']['key']['sentence_loss_unknown_turns'] == 1
    assert result['by_mode']['key']['n_timing'] == 0
    assert result['ledger_delta_vnd'] is None


def test_missing_ledger_does_not_create_an_empty_database(tmp_path):
    path = tmp_path / 'missing.sqlite3'
    with pytest.raises(sqlite3.OperationalError):
        spent(path)
    assert not path.exists()


def test_playback_end_uses_segment_sample_rate():
    page = Page(None)
    page.rates[(1, 0)] = 16000
    page.seg_start[(1, 0)] = 1000
    scheduled = []
    page.later = lambda when, msg: scheduled.append((when, msg))
    page.on_tts_end({'turn': 1, 'seg': 0, 'samples': 1600})
    assert page.cursor == 1100
    assert scheduled[0][0] == 1100 and scheduled[0][1]['played_ms'] == 100


def test_client_counts_audio_samples_from_packets_without_saving_pcm():
    page = Page(None)
    scheduled = []
    page.later = lambda when, msg: scheduled.append(msg)
    packet = P.TtsOut(seq=0, t_ms=1000, turn=1, seg=0, rate=16000, pcm=b'\0' * 8)
    page.on_tts(packet)
    page.on_tts(packet)
    assert page.received_samples[(1, 0)] == 8
    assert len(scheduled) == 1


def test_l30_mic_waits_for_full_packet_and_timestamps_at_send(monkeypatch):
    clock, sent = [1000.0], []
    class StopMic(Exception):
        pass
    class Socket:
        async def send(self, packet):
            sent.append((clock[0], P.decode_binary(packet)))
            if len(sent) == 2:
                raise StopMic()
    async def sleep(seconds):
        clock[0] += seconds * 1000
    monkeypatch.setattr(P, 'now_ms', lambda: clock[0])
    monkeypatch.setattr(live.asyncio, 'sleep', sleep)
    with pytest.raises(StopMic):
        asyncio.run(Page(Socket()).mic())
    assert [t for t, _ in sent] == [1020, 1040]
    assert [packet.t_ms for _, packet in sent] == [1020, 1040]
    assert [packet.seq for _, packet in sent] == [0, 1]
    assert all(len(packet.pcm) == 640 for _, packet in sent)


def seed_ledger(path, amount):
    with sqlite3.connect(path) as conn:
        conn.execute('CREATE TABLE requests(day TEXT, amount TEXT, status TEXT)')
        conn.execute('INSERT INTO requests VALUES (?,?,?)', (datetime.date.today().isoformat(), str(amount), 'unknown'))


def test_daily_cap_stops_before_websocket_or_creating_report(tmp_path, monkeypatch):
    ledger, output = tmp_path / 'ledger.sqlite3', tmp_path / 'report.json'
    seed_ledger(ledger, 20000)
    def forbidden(*args, **kwargs):
        raise AssertionError('Không được nối WS khi đã chạm trần ngày')
    monkeypatch.setattr(live, 'connect', forbidden)
    with pytest.raises(RuntimeError, match='trần ngày'):
        asyncio.run(live.main(output, [('C01', 'key')], ledger=ledger))
    assert not output.exists()


def test_existing_report_is_not_overwritten_or_used_for_another_paid_run(tmp_path, monkeypatch):
    ledger, output = tmp_path / 'ledger.sqlite3', tmp_path / 'report.json'
    seed_ledger(ledger, 327)
    output.write_text('original evidence')
    monkeypatch.setattr(live, 'connect', lambda *a, **kw: pytest.fail('Không được nối WS'))
    with pytest.raises(FileExistsError):
        asyncio.run(live.main(output, [('C01', 'key')], ledger=ledger))
    assert output.read_text() == 'original evidence'


def audio_manifest(tmp_path, case=None, mode='key'):
    case = case or live.CASES['C01']
    audio_id = {'C04': 'C04-nghi-ky', 'N04': 'N04-nghi-ki'}.get(case['id']) if mode == 'think' else case['id']
    data = io.BytesIO()
    with wave.open(data, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(b'\1\0'*640)
    file = tmp_path/(audio_id+'.wav'); file.write_bytes(data.getvalue())
    item = {'id': audio_id, 'source': case['id'], 'text': live.question_text(case, mode, 'coral'),
            'file': file.name, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest(),
            'model': 'gpt-4o-mini-tts', 'voice': 'coral', 'format': 'wav pcm_s16le mono 16000 Hz'}
    manifest = tmp_path/'manifest.json'
    manifest.write_text(json.dumps({'items': [item]}))
    return manifest, item, file


@pytest.mark.parametrize('cid,mode', [('C01','key'), ('C04','think'), ('N04','think')])
def test_coral_reads_pinned_wav_pcm_without_header_or_synthesis(tmp_path, cid, mode):
    case = live.CASES[cid]
    manifest, item, _ = audio_manifest(tmp_path, case, mode)
    pcm, pin = live.coral_audio(case, mode, manifest)
    assert pcm == b'\1\0'*640 and not pcm.startswith(b'RIFF')
    assert pin['id'] == item['id'] and pin['sha256'] == item['sha256']


@pytest.mark.parametrize('bad', ['text','source','sha256','missing','duplicate','path','rate','voice'])
def test_coral_rejects_wrong_or_missing_fixture(tmp_path, bad):
    manifest, item, file = audio_manifest(tmp_path)
    if bad in {'text', 'source', 'sha256', 'voice'}:
        item[bad] = 'wrong'
    if bad == 'path': item['file'] = '../outside.wav'
    if bad == 'rate':
        with wave.open(str(file), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
            w.writeframes(b'\0'*1280)
        item['sha256'] = hashlib.sha256(file.read_bytes()).hexdigest()
    items = [] if bad == 'missing' else [item, item] if bad == 'duplicate' else [item]
    manifest.write_text(json.dumps({'items': items}))
    with pytest.raises(ValueError):
        live.coral_audio(live.CASES['C01'], 'key', manifest)


def test_coral_preflight_failure_never_connects_or_creates_report(tmp_path, monkeypatch):
    ledger, out = tmp_path/'ledger', tmp_path/'out.json'
    seed_ledger(ledger, 10)
    monkeypatch.setattr(live, 'coral_audio', lambda *a: (_ for _ in ()).throw(ValueError('thiếu fixture')))
    monkeypatch.setattr(live, 'connect', lambda *a, **kw: pytest.fail('Không được nối WS'))
    with pytest.raises(ValueError, match='thiếu fixture'):
        asyncio.run(live.main(out, [('C01','key')], ledger=ledger, audio_source='coral'))
    assert not out.exists()


@pytest.mark.parametrize('cid', ['C05', 'G05'])
@pytest.mark.parametrize('quality', [80, 90])
def test_l33_previous_image_gets_own_turn_in_same_session_before_scored_b(tmp_path, monkeypatch, cid, quality):
    calls, connection = [], SimpleNamespace(page=object(), profile=['chung'], inbox=object(), session_id='fresh-1')
    async def run(page, case, mode, profile, inbox, **kwargs):
        calls.append((page,case,mode,profile,inbox,kwargs))
        return {'id':case['id'], 'mode':mode, 'turn':len(calls), 'answer':'Mô tả mẫu.'}
    monkeypatch.setattr(live,'run_case',run)
    report={'prelude_results':[]}
    result=asyncio.run(live.run_guidance_case(connection,live.CASES[cid],'silence',report,
                                           audio_source='coral',audio_cache={},admitted=lambda:True,
                                           jpeg_quality=quality))
    assert [c[1]['image'] for c in calls] == [live.CASES[cid]['previous_image'], live.CASES[cid]['image']]
    assert calls[0][1]['question'] == live.PREVIOUS_QUESTION
    assert calls[0][2] == 'key' and calls[1][2] == 'silence'
    assert all(c[0] is connection.page and c[3] is connection.profile for c in calls)
    assert [c[5]['jpeg_quality'] for c in calls] == [quality, quality]
    assert report['prelude_results'][0]['scored'] is False
    assert report['prelude_results'][0]['session_id'] == result['session_id'] == 'fresh-1'
    assert result['scored'] is True and result['context_prelude_turn'] == 1


def test_l33_budget_after_prelude_stops_before_second_paid_turn(monkeypatch):
    calls=[]
    async def run(*args, **kwargs):
        calls.append(args[1]['image'])
        return {'turn':1,'answer':'Ảnh A.'}
    monkeypatch.setattr(live,'run_case',run)
    connection=SimpleNamespace(page=None,profile=[],inbox=None,session_id='new')
    report={'prelude_results':[]}
    result=asyncio.run(live.run_guidance_case(connection,live.CASES['C05'],'key',report,
                                            audio_source='coral',audio_cache={},admitted=lambda:False))
    assert calls == [live.CASES['C05']['previous_image']]
    assert result['error'] == 'budget_after_prelude' and len(report['prelude_results']) == 1


@pytest.mark.parametrize('fresh,expected_sessions',[ (False,1),(True,2)])
def test_fresh_session_per_case_isolates_context_and_records_session_ids(tmp_path, monkeypatch, fresh, expected_sessions):
    ledger,out=tmp_path/'ledger',tmp_path/'out.json'
    seed_ledger(ledger,10)
    connections=[]
    @asynccontextmanager
    async def page(report):
        c=SimpleNamespace(session_id=f's{len(connections)}', page=object())
        connections.append(c)
        report['session_ids'].append(c.session_id)
        yield c
    async def run(c, case, mode, report, **kwargs):
        return {'id':case['id'],'mode':mode,'session_id':c.session_id,'answer':'Mẫu.'}
    async def sleep(*args): pass
    monkeypatch.setattr(live,'page_connection',page)
    monkeypatch.setattr(live,'run_guidance_case',run)
    monkeypatch.setattr(live.asyncio,'sleep',sleep)
    asyncio.run(live.main(out,[('C01','key'),('G01','silence')],ledger=ledger,fresh_session_per_case=fresh,
                         shop_before={'at':'fixture','vnd':1000},
                         shop_snapshotter=lambda:{'at':'fixture','vnd':1000}))
    report=json.loads(out.read_text())
    assert len(connections) == expected_sessions
    assert len(set(r['session_id'] for r in report['results'])) == expected_sessions
    assert report['fresh_session_per_case'] is fresh


@pytest.mark.parametrize('invalid', [None, 'resumed', 'reused', 'missing_id'])
@pytest.mark.parametrize('historical_disconnect', [False, True])
def test_connection_sends_no_resume_and_waits_for_stop_before_release(monkeypatch, invalid, historical_disconnect):
    sockets=[]
    class Socket:
        def __init__(self): self.messages=[]; self.inbox=asyncio.Queue()
        async def send(self, raw):
            if isinstance(raw, bytes): return
            msg=json.loads(raw); self.messages.append(msg)
            if msg['type']=='hello':
                await self.inbox.put(json.dumps({'type':'welcome','session':'active','profile':{'id':'chung'},
                    'session_id':None if invalid=='missing_id' else 'fixture-1','resumed':invalid=='resumed'}))
            elif msg['type']=='session_stop':
                await self.inbox.put(json.dumps({'type':'session_stop'}))
        def __aiter__(self): return self
        async def __anext__(self): return await self.inbox.get()
    @asynccontextmanager
    async def connect(*args, **kwargs):
        s=Socket(); sockets.append(s); yield s
    monkeypatch.setattr(live,'connect',connect)
    report={'session_ids':['fixture-1'] if invalid=='reused' else [], 'health_not_ready':[],
            'connection_closed_early':historical_disconnect,'microphone_packets_sent':0,'ack_callback_errors':[]}
    async def scenario():
        async with live.page_connection(report) as c:
            assert c.session_id == 'fixture-1'
    if invalid:
        with pytest.raises(RuntimeError): asyncio.run(scenario())
    else:
        asyncio.run(scenario())
        assert sockets[0].messages[-1]['type']=='session_stop'
        assert not report.get('cleanup_error')
        assert report['connection_closed_early'] is historical_disconnect
    assert sockets[0].messages[0]['type']=='hello'
    assert 'resume' not in sockets[0].messages[0]


def test_missing_shop_baseline_stops_before_any_websocket_or_usage_get(tmp_path, monkeypatch):
    ledger,out=tmp_path/'ledger',tmp_path/'out.json';seed_ledger(ledger,10)
    monkeypatch.setattr(live,'connect',lambda *a,**kw:pytest.fail('Không được nối WS'))
    with pytest.raises(ValueError,match='shop_usage before'):
        asyncio.run(live.main(out,[('C01','key')],ledger=ledger))
    assert not out.exists()


def test_shop_guard_records_actual_case_and_run_delta_then_stops_at_cap():
    calls=[];totals=iter([1100,3000])
    def snapshot():
        calls.append(1)
        return {'at':'fixture','vnd':next(totals)}
    guard=live.ShopGuard({'at':'fixture','vnd':1000},2000,snapshot)
    async def scenario():
        a,b={},{}
        assert await guard.after_case(a)
        assert not await guard.after_case(b)
        assert a['shop_delta_case_vnd']==100 and a['shop_delta_run_vnd']==100
        assert b['shop_delta_case_vnd']==1900 and b['shop_delta_run_vnd']==2000
        assert b['error']=='shop_run_cap'
    asyncio.run(scenario())
    assert len(calls)==guard.calls==2


@pytest.mark.parametrize('bad',['http','nan','negative','regress','wrong_type'])
def test_shop_guard_failure_stops_without_retry_or_exposing_http_body(bad):
    calls=[]
    def snapshot():
        calls.append(1)
        if bad=='http': raise RuntimeError('fixture-private-http-body-not-for-report')
        return {'at':'fixture','vnd':{'nan':float('nan'),'negative':-1,'regress':999,
                                    'wrong_type':'not-a-number'}[bad]}
    guard=live.ShopGuard({'at':'fixture','vnd':1000},2000,snapshot)
    row={}
    assert not asyncio.run(guard.after_case(row))
    assert len(calls)==1 and row['error'] in {'shop_usage_unavailable','shop_counter_regressed'}
    assert 'private' not in json.dumps(row) and guard.delta_vnd==0


def test_real_usage_module_makes_exactly_one_mock_get_per_shop_sample():
    import httpx
    from server.voice.spike.shop_usage import snapshot
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(200,json={'total_usage':100})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        guard=live.ShopGuard({'at':'fixture','vnd':3250},2000,
            lambda:snapshot(client=client,key_provider=lambda:'fixture-not-a-secret',ledger_path=None))
        assert asyncio.run(guard.after_case({}))
    assert len(calls)==1 and calls[0].method=='GET'
    assert calls[0].url.path=='/v1/dashboard/billing/usage'


def test_shop_spike_halts_before_next_case_despite_unchanged_low_ledger(tmp_path, monkeypatch):
    ledger,out=tmp_path/'ledger',tmp_path/'out.json';seed_ledger(ledger,10)
    paid=[];snapshots=[]
    class Page:
        async def send(self,msg): pass
    @asynccontextmanager
    async def connection(report):
        yield SimpleNamespace(session_id='fake',page=Page())
    async def run(c,case,mode,report,**kwargs):
        paid.append(case['id'])
        return {'id':case['id'],'mode':mode,'answer':'Fixture'}
    def snapshot():
        snapshots.append(1)
        return {'at':'fixture','vnd':7800}
    monkeypatch.setattr(live,'page_connection',connection)
    monkeypatch.setattr(live,'run_guidance_case',run)
    asyncio.run(live.main(out,[('C01','key'),('G01','silence')],ledger=ledger,
        shop_before={'at':'fixture','vnd':1000},shop_snapshotter=snapshot,fresh_session_per_case=True))
    data=json.loads(out.read_text())
    assert paid==['C01'] and len(snapshots)==1
    assert data['stopped']=='shop_run_cap' and data['shop_delta_run_vnd']==6800
    assert data['summary']['ledger_delta_vnd']==0
    assert data['results'][0]['shop_delta_case_vnd']==6800


def test_prelude_shop_spike_stops_b_without_duplicate_get(monkeypatch):
    paid=[];calls=[]
    async def run(*args,**kwargs):
        paid.append(args[1]['id']);return {'answer':'Ảnh A.','turn':1}
    def snapshot():
        calls.append(1);return {'at':'fixture','vnd':4000}
    guard=live.ShopGuard({'at':'fixture','vnd':1000},2000,snapshot)
    monkeypatch.setattr(live,'run_case',run)
    connection=SimpleNamespace(page=None,profile=[],inbox=None,session_id='fake')
    report={'prelude_results':[]}
    row=asyncio.run(live.run_guidance_case(connection,live.CASES['C05'],'key',report,
        audio_source='coral',audio_cache={},admitted=lambda:True,after_prelude=guard.after_case))
    assert paid==['previous-image'] and len(calls)==1 and row['no_target_turn']
    assert row['error']=='shop_run_cap'
    assert report['prelude_results'][0]['shop_delta_case_vnd']==3000


@pytest.mark.parametrize('failure', ['interrupted', 'provider_error', 'missing_answer', 'timeout', 'connection_closed'])
def test_failed_prelude_is_unrun_then_next_case_uses_fresh_session(tmp_path, monkeypatch, failure):
    ledger, out = tmp_path/'ledger', tmp_path/'report.json'
    seed_ledger(ledger, 10)
    calls, sessions, gets = [], [], []
    class Page:
        async def send(self, msg):
            pytest.fail('UNRUN prelude không cần gửi interrupt lần nữa')
    @asynccontextmanager
    async def connection(report):
        sid = f'fixture-{len(sessions)}'
        sessions.append(sid); report['session_ids'].append(sid)
        yield SimpleNamespace(session_id=sid, page=Page(), profile=[], inbox=None)
    async def run(page, case, mode, profile, inbox, **kwargs):
        calls.append((case['id'], kwargs['jpeg_quality']))
        if case['id'] == 'previous-image':
            if failure == 'timeout': raise TimeoutError
            if failure == 'connection_closed': raise ConnectionError
            return {'id':case['id'], 'mode':mode, 'answer':'' if failure == 'missing_answer' else 'Ảnh A.',
                    'interrupted':failure == 'interrupted',
                    'error':'provider_error' if failure == 'provider_error' else None}
        return {'id':case['id'], 'mode':mode, 'answer':'Câu trả lời mẫu.'}
    def snapshot():
        gets.append(1)
        return {'at':'fixture', 'vnd':1000+len(gets)*3}
    async def sleep(*args): pass
    monkeypatch.setattr(live, 'page_connection', connection)
    monkeypatch.setattr(live, 'run_case', run)
    monkeypatch.setattr(live.asyncio, 'sleep', sleep)
    asyncio.run(live.main(out, [('C05','key'),('N04','think')], ledger=ledger, jpeg_quality=90,
                         fresh_session_per_case=True, shop_before={'at':'fixture','vnd':1000},
                         shop_snapshotter=snapshot))
    data = json.loads(out.read_text())
    assert calls == [('previous-image',90),('N04',90)] # không gửi ảnh B, không gọi bù
    assert sessions == ['fixture-0','fixture-1']
    assert data['results'][0]['status'] == 'UNRUN' and data['results'][0]['scored'] is False
    assert data['results'][0]['error'] == 'prelude_failed'
    assert data['results'][1]['scored'] is True and data['results'][1]['session_id'] == 'fixture-1'
    assert 'stopped' not in data and len(data['prelude_results']) == 1
    assert data['shop_gets_after_cases'] == len(gets) == 2 # prelude + ca sau, không GET trùng cho B
    assert data['jpeg_quality'] == 90


@pytest.mark.parametrize('failure', ['cap', 'usage_unavailable'])
def test_failed_prelude_still_stops_run_when_money_guard_fails(tmp_path, monkeypatch, failure):
    ledger, out = tmp_path/'ledger', tmp_path/'report.json'; seed_ledger(ledger,10)
    calls, gets = [], []
    class Page:
        async def send(self, msg): pass
    @asynccontextmanager
    async def connection(report):
        yield SimpleNamespace(session_id='fixture',page=Page(),profile=[],inbox=None)
    async def run(page, case, mode, profile, inbox, **kwargs):
        calls.append(case['id'])
        return {'id':case['id'],'mode':mode,'answer':'Ảnh A.','interrupted':True}
    def snapshot():
        gets.append(1)
        if failure == 'usage_unavailable': raise RuntimeError('fake HTTP unavailable')
        return {'at':'fixture','vnd':2000}
    monkeypatch.setattr(live,'page_connection',connection)
    monkeypatch.setattr(live,'run_case',run)
    asyncio.run(live.main(out,[('C05','key'),('N04','think')],ledger=ledger,max_run_vnd=1000,
                         fresh_session_per_case=True,shop_before={'at':'fixture','vnd':1000},
                         shop_snapshotter=snapshot))
    data=json.loads(out.read_text())
    assert calls == ['previous-image'] and len(gets) == 1
    assert data['stopped'] == ('shop_run_cap' if failure == 'cap' else 'shop_usage_unavailable')
    assert len(data['results']) == 1 and data['results'][0].get('status') != 'UNRUN'


def test_jpeg_quality_changes_actual_fixture_encoding_preserves_default_80():
    png=live.G2/live.CASES['C01']['image']
    default,w,h=live.jpeg_of(png)
    q80,w80,h80=live.jpeg_of(png,80)
    q90,w90,h90=live.jpeg_of(png,90)
    assert default == q80 and q80 != q90
    with Image.open(io.BytesIO(q80)) as a, Image.open(io.BytesIO(q90)) as b:
        assert a.size == b.size == (w,h) == (w80,h80) == (w90,h90)
        assert a.quantization != b.quantization


@pytest.mark.parametrize('quality', [0,101,True,90.0,'90',None])
def test_invalid_jpeg_quality_rejected_before_ledger_network_or_report(tmp_path, monkeypatch, quality):
    out=tmp_path/'report.json'
    monkeypatch.setattr(live,'spent',lambda *a:pytest.fail('Không đọc ledger khi chất lượng sai'))
    with pytest.raises(ValueError,match='jpeg-quality'):
        asyncio.run(live.main(out,[('C01','key')],jpeg_quality=quality))
    assert not out.exists()
