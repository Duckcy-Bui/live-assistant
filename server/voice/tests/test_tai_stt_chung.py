"""Test CPU harness server/voice/spike/tai_stt_chung.py (--mock): hai VoiceSession dùng chung một model giả có khoá
chung → lần Whisper chồng nhau phải chờ nhau; một phiên thì không. VAD thật, không GPU/cổng/API. Chạy nhanh (tăng tốc)."""
import json

from server.voice.spike import tai_stt_chung as T


def test_mock_hai_phien_chung_model_xep_hang(tmp_path):
    ra = tmp_path / 'tai.json'
    assert T.main(['--mock', '--he-so', '0.4', '--so-cau', '1', '--enter-s', '0.8', '--nghi-s', '0.6',
                   '--tang-toc', '4', '--hint', '0', '--lech', 'none', '0', '--ra', str(ra)]) == 0
    d = json.loads(ra.read_text())
    mot, hai = d['kich_ban']['hint0_mot_phien'], d['kich_ban']['hint0_hai_phien_lech0.0']
    assert mot['tom_tat']['co_utt'] == 1 and hai['tom_tat']['co_utt'] == 2
    don = 0.4 * 476
    assert all(g['ms'] < don * 1.6 for g in mot['goi']), 'một phiên: không chờ ai'
    # hai phiên cùng lúc: model giả chỉ chạy một lần một lúc → lần chạy sau dài hơn (gồm thời gian chờ)
    goi = sorted(hai['goi'], key=lambda g: g['t0'])
    assert {g['phien'] for g in goi} == {'pc', 'dt'}
    assert max(g['ms'] for g in goi) > don * 1.4
    assert all(set(c) >= {'phien', 'preview_ms', 'enter_ms', 'stt_source', 'co_utt'} for c in hai['cau'])
    assert 'Câu giả' not in json.dumps(d['kich_ban']['hint0_mot_phien']['tom_tat'], ensure_ascii=False)


def test_gpu_khong_cho_tang_toc(tmp_path, capsys):
    assert T.main(['--gpu', '--tang-toc', '2', '--ra', str(tmp_path / 'x.json')]) == 2


def test_mock_khoa_chung_lap_va_ghi_tung_kich_ban(tmp_path):
    ra = tmp_path / 'tai.json'
    assert T.main(['--mock', '--he-so', '0.3', '--so-cau', '1', '--enter-s', '0.8', '--nghi-s', '0.5', '--tang-toc', '4',
                   '--hint', '0', '--lech', '0', '--lap', '2', '--khoa-chung', '--ra', str(ra)]) == 0
    d = json.loads(ra.read_text())
    assert d['khoa_chung'] is True and set(d['kich_ban']) == {'hint0_hai_phien_lech0.0_lan1', 'hint0_hai_phien_lech0.0_lan2'}
    for k in d['kich_ban'].values():
        t = k['tom_tat']
        assert t['co_utt'] == 2 and t['stt_timeout'] == 0 and t['voice_error'] == 0
        assert all({'bat_dau', 'ket_thuc', 'ms'} <= set(g) for g in k['goi'])


def test_feed_error_always_closes_session(monkeypatch):
    import asyncio
    import numpy as np
    import pytest
    closed=[]
    class Voice:
        def __init__(self,*a,**kw):pass
        def set_stt_prompt(self,p):pass
        async def feed_mic(self,b):raise RuntimeError('fixture')
        async def close(self):closed.append(True)
    monkeypatch.setattr(T,'VoiceSession',Voice)
    monkeypatch.setattr(T,'Stt',lambda *a,**kw:object())
    with pytest.raises(RuntimeError):
        asyncio.run(T.mot_phien('pc',None,[],0,[np.zeros(1600)],0,.8,0,1,None,[]))
    assert closed==[True]


def test_one_peer_error_cancels_and_awaits_other_peer(monkeypatch):
    import asyncio
    import pytest
    peer_started=None;closed=[]
    async def fake(name,*a):
        try:
            if name=='pc':
                await peer_started.wait()
                raise RuntimeError('fixture')
            peer_started.set()
            await asyncio.Future()
        finally:
            await asyncio.sleep(0)  # cleanup có await, phải drain chứ không chỉ cancel
            closed.append(name)
    monkeypatch.setattr(T,'mot_phien',fake)
    async def go():
        nonlocal peer_started
        peer_started=asyncio.Event()
        with pytest.raises(RuntimeError):await T.kich_ban(None,0,1,[],[],.8,3,1,None)
        assert set(closed)=={'pc','dt'}
        assert not [t for t in asyncio.all_tasks() if t is not asyncio.current_task() and not t.done()]
    asyncio.run(go())


def test_harness_error_stops_before_next_scenario(tmp_path,monkeypatch):
    import numpy as np
    calls=[]
    async def fail(*a,**kw):
        calls.append(1)
        raise RuntimeError('fixture')
    monkeypatch.setattr(T,'kich_ban',fail)
    monkeypatch.setattr(T,'tai',lambda f:np.zeros(16000,np.float32))
    ra=tmp_path/'failed.json'
    assert T.main(['--mock','--hint','0','--lech','none','1','--lap','3','--ra',str(ra)])==1
    d=json.loads(ra.read_text())
    assert calls==[1] and d['stopped_after_error'] is True and len(d['kich_ban'])==1
    assert next(iter(d['kich_ban'].values()))['tom_tat']['loi_harness']=='RuntimeError'
