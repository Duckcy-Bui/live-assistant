"""T4.40 (L-37): engine vieneu_local + worker riêng. Chạy worker ở chế độ --fake bằng python hiện tại: không GPU,
không model, không mạng, không tốn tiền."""
import asyncio
import json
import os
import shutil
import struct
import sys
import tempfile
import threading
import time

import pytest
from server.voice.tests.wait_helpers import Signals, TEST_WAIT_S

from server.voice.config import TtsConfig
from server.voice.tests.test_speaker import Delayed, run_hedge
from server.voice.tts import TtsError
from server.voice.tts import vieneu_local as vl
from server.voice.tts.vieneu_local import VieneuLocalTts, VieneuSupervisor

OUT_RATE = 24000


@pytest.fixture
def sockdir():
    d = tempfile.mkdtemp(prefix='lav-', dir='/tmp')   # đường dẫn Unix socket phải ngắn (<108 ký tự)
    yield d
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture
def worker(sockdir, monkeypatch):
    """Tạo supervisor chạy worker --fake; tự dọn sau test."""
    made = []

    def make(name='w', env=None, python=sys.executable, start=True, wait=True):
        path = os.path.join(sockdir, f'{name}.sock')
        cfg = TtsConfig(engine='vieneu_local', model='vieneu-v3-turbo', voice='Ngọc Huyền', worker_python=python,
                        worker_socket=path, worker_device='cpu', worker_args=('--fake',))
        sup = VieneuSupervisor(python, path, 'cpu', 'Ngọc Huyền', ('--fake',), env=env or {})
        monkeypatch.setitem(vl._SUPERVISORS, path, sup)
        made.append(sup)
        if start:
            sup.start()
            if wait:
                assert sup.wait_ready(20), sup.health()
        return cfg, sup
    yield make
    for s in made:
        s.stop()


async def worker_health(path: str) -> dict:
    r, w = await asyncio.open_unix_connection(path)
    w.write(b'{"op": "health"}\n')
    await w.drain()
    head = await r.readexactly(5)
    body = await r.readexactly(struct.unpack('<I', head[1:])[0])
    w.close()
    assert head[:1] == b'M'
    return json.loads(body)


def fake_bytes(text: str) -> int:
    return int(len(text) * 0.07 * OUT_RATE) * 2


def test_worker_ready_and_health(worker):
    cfg, sup = worker()
    h = sup.health()
    assert h['state'] == 'ready' and h['pid'] and h['restarts'] == 0 and h['ready_ms'] is not None
    assert oct(os.stat(cfg.worker_socket).st_mode & 0o777) == '0o600'        # chỉ user hiện tại mở được
    info = asyncio.run(worker_health(cfg.worker_socket))
    assert info['ok'] and info['backend'] == 'fake' and info['pid'] == h['pid']
    assert 'Ngọc Huyền' in info['voices'] and info['synth'] == 0


def test_worker_env_offline(worker):
    _, sup = worker()
    env = open(f'/proc/{sup.health()["pid"]}/environ', 'rb').read().split(b'\0')
    assert b'HF_HUB_OFFLINE=1' in env


def test_stream_full_bytes_and_zero_cost(worker):
    cfg, _ = worker()
    eng = VieneuLocalTts(cfg)
    text = 'Xin chào, mình là trợ lý.'

    async def go():
        meta, chunks = {}, []
        async for c in eng.synth(text, meta):
            chunks.append(c)
        return meta, chunks
    meta, chunks = asyncio.run(go())
    assert len(chunks) > 1                                    # ra theo dòng chảy, không gom cả câu
    assert sum(map(len, chunks)) == fake_bytes(text)
    assert meta['engine'] == 'vieneu_local' and meta['cost_final'] is True
    assert eng.cost_vnd(text, 5000) == 0.0 and eng.cancel_billing == 'free'


def test_cancel_midway_stops_worker(worker):
    cfg, _ = worker()
    eng = VieneuLocalTts(cfg)

    async def go():
        it = eng.synth('Một câu rất dài để còn nhiều tiếng chưa sinh ra. ' * 4).__aiter__()
        await anext(it)
        await anext(it)
        await it.aclose()                                     # cuộc đua huỷ bản thua
        for _ in range(100):
            info = await worker_health(cfg.worker_socket)
            if info['cancelled']:
                return info
            await asyncio.sleep(0.02)
        return info
    info = asyncio.run(go())
    assert info['synth'] == 1 and info['cancelled'] == 1


def test_worker_dies_then_restarts(worker, monkeypatch):
    monkeypatch.setattr(vl, 'RESTART_BACKOFF_S', (0.05,))
    cfg, sup = worker(env={'LA_FAKE_DIE_AFTER_REQUESTS': '1'})
    pid0 = sup.health()['pid']
    eng = VieneuLocalTts(cfg)

    async def go():
        async for _ in eng.synth('Câu làm worker chết.'):
            pass
    with pytest.raises(TtsError) as ei:
        asyncio.run(go())
    assert ei.value.retryable                                 # tầng sau vẫn được thử
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and not (sup.restarts == 1 and sup.state == 'ready'):
        time.sleep(0.02)
    h = sup.health()
    assert h['state'] == 'ready' and h['restarts'] == 1 and h['pid'] not in (None, pid0), h
    assert 'mã 3' in h['last_error']
    assert asyncio.run(worker_health(cfg.worker_socket))['ok']


def test_missing_python_marks_failed_and_raises_unavailable(worker):
    cfg, sup = worker(python='/khong-co/venv/bin/python', wait=False)
    sup.wait_ready(0.5)
    for _ in range(100):
        if sup.state == 'failed':
            break
        time.sleep(0.01)
    assert sup.state == 'failed' and 'không thấy python' in sup.health()['last_error']
    eng = VieneuLocalTts(cfg)

    async def go():
        async for _ in eng.synth('Xin chào.'):
            pass
    t = time.monotonic()
    with pytest.raises(TtsError) as ei:
        asyncio.run(go())
    assert ei.value.kind == 'unavailable' and ei.value.retryable and time.monotonic() - t < 0.2


def test_not_ready_engine_starts_worker_but_does_not_wait(worker):
    cfg, sup = worker(start=False)
    eng = VieneuLocalTts(cfg)

    async def go():
        async for _ in eng.synth('Xin chào.'):
            pass
    with pytest.raises(TtsError) as ei:
        asyncio.run(go())
    assert ei.value.kind == 'unavailable'
    assert sup.wait_ready(20) and sup.state == 'ready'       # lần synth đầu đã khởi động worker


# ---------- cuộc đua L-29 với mốc thật của L-37 (1,0 s / 2,8 s) ----------

def l37_cfg(cfg: TtsConfig) -> TtsConfig:
    cfg.hedge_first_s, cfg.hedge_rest_s, cfg.timeout_s = (1.0, 2.8), (-0.5, 1.5), 5.0
    return cfg


def test_race_vieneu_fast_wins_no_shop(worker):
    cfg, _ = worker()
    o, p = Delayed('openai', 0.0), Delayed('piper', 0.0)
    h, res, timing, _ = run_hedge([VieneuLocalTts(cfg), o, p], cfg=l37_cfg(cfg))
    assert res.completed and o.calls == [] and p.calls == []
    cost = h.ev('voice.cost')
    assert [(c['engine'], c['vnd'], c['cost_status']) for c in cost] == [('vieneu_local', 0.0, 'final')]
    assert timing['tts_api_first_byte_ms'] - timing['tts_request_ms'] < 500


def test_race_vieneu_slow_shop_hedge_at_1_0s(worker):
    cfg, _ = worker(env={'LA_FAKE_FIRST_DELAY': '1.5'})
    o, p = Delayed('openai', 0.1), Delayed('piper', 0.0)
    h, res, timing, _ = run_hedge([VieneuLocalTts(cfg), o, p], cfg=l37_cfg(cfg))
    lat = (timing['tts_api_first_byte_ms'] - timing['tts_request_ms']) / 1000
    assert 1.05 <= lat <= 1.45, lat                           # shop bắt đầu ở 1,0 s, byte đầu sau 0,1 s
    assert res.completed and p.calls == [] and h.ev('voice.notice')[0]['engine'] == 'openai'
    v = [c for c in h.ev('voice.cost') if c['engine'] == 'vieneu_local']
    assert v and all(c['vnd'] == 0.0 and c['cost_status'] == 'final' for c in v)   # bản thua trong máy: 0đ


def test_race_vieneu_unavailable_moves_on_immediately(worker):
    cfg, _ = worker(python='/khong-co/venv/bin/python', wait=False)
    o, p = Delayed('openai', 0.1), Delayed('piper', 0.0)
    h, res, timing, _ = run_hedge([VieneuLocalTts(cfg), o, p], cfg=l37_cfg(cfg))
    lat = (timing['tts_api_first_byte_ms'] - timing['tts_request_ms']) / 1000
    assert lat < 0.5, lat                                     # không chờ mốc 1,0 s
    assert res.completed and p.calls == [] and h.ev('voice.notice')[0]['engine'] == 'openai'


# ---------- T4.40 sửa: mốc hedge không tính xếp hàng; seg ≥1 theo lúc câu trước phát xong ----------

class Rec:
    """Engine giả ghi giờ loop lúc bị gọi. plan[i] cho lần gọi thứ i: (trễ báo bắt đầu | None, trễ byte đầu | None
    = treo, số mẫu audio)."""
    sample_rate = OUT_RATE
    cancel_billing = 'free'

    def __init__(self, name, plan, reports_start=False, sends_text_out=False):
        self.name, self.plan = name, list(plan)
        self.reports_start, self.sends_text_out = reports_start, sends_text_out
        self.calls = []

    async def synth(self, text, meta=None):
        loop = asyncio.get_running_loop()
        self.calls.append(loop.time())
        start_s, first_s, samples = self.plan[min(len(self.calls) - 1, len(self.plan) - 1)]
        if meta is not None:
            meta.update(engine=self.name, model=self.name, cost_final=True)
        if start_s is not None:
            await asyncio.sleep(start_s)
            meta['on_start']()
        await asyncio.sleep(first_s if first_s is not None else 3600)
        for i in range(0, samples, 2400):
            yield b'\x01\x00' * min(2400, samples - i)

    def cost_vnd(self, *_a, **_k):
        return 0.0


def play_realtime(engines, cfg, text):
    """SpeechStream + trang giả phát đúng thời gian thực: câu sau phát ngay khi câu trước xong."""
    from server.voice.speaker import SpeechStream
    from server.voice.tests.test_speaker import chain

    async def go():
        loop = asyncio.get_running_loop()
        events, controls, head, starts = [], [], [loop.time()], {}
        st = None

        async def emit(e):
            events.append(e)

        async def ctl(m):
            controls.append((loop.time(), m))
            if m['type'] == 'tts_start':
                starts[m['seg']] = s = max(loop.time(), head[0])
                loop.call_at(s, st.on_client, {'type': 'tts_state', 'turn': 1, 'seg': m['seg'], 'state': 'start'})
            elif m['type'] == 'tts_end':
                head[0] = e = starts[m['seg']] + m['samples'] / OUT_RATE
                loop.call_at(e, st.on_client, {'type': 'tts_state', 'turn': 1, 'seg': m['seg'], 'state': 'end',
                                               'played_ms': m['samples'] * 1000 // OUT_RATE})

        async def aud(a):
            pass
        st = SpeechStream(1, chain(*engines), cfg, send_audio=aud, send_control=ctl, emit=emit)
        t0 = loop.time()
        st.feed(text)
        st.end()
        res = await asyncio.wait_for(st.done(), 60)
        return res, events, t0, starts
    return asyncio.run(go())


def rest_cfg(**kw):
    return TtsConfig(engine='fake', timeout_s=8.0, hedge_first_s=(1.0, 2.8), hedge_rest_s=(-0.5, 1.5), **kw)


def test_five_long_sentences_all_vieneu_zero_shop_calls(worker):
    """la-lead 23:22: chuỗi 5 câu dài chạy hết qua VieNeu (RTF 0,6 như GPU thật), 0 lần gọi shop."""
    cfg, _ = worker(env={'LA_FAKE_RTF': '0.6'})
    rc = rest_cfg(worker_socket=cfg.worker_socket)
    shop = Rec('openai', [(None, 0.1, 2400)], sends_text_out=True)
    piper = Rec('piper', [(None, 0.0, 2400)])
    text = ' '.join(f'Câu số {n} nói về cách mở cửa sổ mới.' for n in ('một', 'hai', 'ba', 'bốn', 'năm'))
    res, events, t0, starts = play_realtime([VieneuLocalTts(cfg), shop, piper], rc, text)
    assert res.completed and res.sentences_played == 5
    costs = [(e["seg"], e["engine"], e.get("cost_status")) for e in events if e["type"] == "voice.cost"]
    assert shop.calls == [] and piper.calls == [], ([c - t0 for c in shop.calls], costs)
    assert {e['engine'] for e in events if e['type'] == 'voice.cost'} == {'vieneu_local'}
    assert not [e for e in events if e['type'] == 'voice.notice']
    gaps = [starts[k] - starts[k - 1] for k in range(1, 5)]   # phát liền mạch: câu sau không phải chờ
    assert all(g > 1.5 for g in gaps), gaps


def test_rest_seg_shop_opens_half_second_before_previous_ends():
    v = Rec('vieneu_local', [(None, 0.0, 3 * OUT_RATE), (None, None, 0)])      # câu 1 phát 3,0 s; câu 2 treo
    shop = Rec('openai', [(None, None, 0)], sends_text_out=True)               # shop cũng treo
    piper = Rec('piper', [(None, 0.0, 2400)])
    res, events, t0, starts = play_realtime([v, shop, piper], rest_cfg(), 'Câu một ở đây. Câu hai ở đây.')
    end0 = starts[0] + 3.0
    assert len(shop.calls) == 1 and abs(shop.calls[0] - (end0 - 0.5)) < 0.15, (shop.calls[0] - t0, end0 - t0)
    assert len(piper.calls) == 1 and abs(piper.calls[0] - (end0 + 1.5)) < 0.15
    assert res.completed and [e['engine'] for e in events if e['type'] == 'voice.notice'
                              and e['code'] == 'provider_fallback'] == ['piper']


def test_seg0_queue_wait_not_counted():
    v = Rec('vieneu_local', [(1.5, 0.2, 2400)], reports_start=True)   # xếp hàng 1,5 s, rồi byte đầu sau 0,2 s
    shop = Rec('openai', [(None, 0.1, 2400)], sends_text_out=True)
    res, events, t0, _ = play_realtime([v, shop, Rec('piper', [(None, 0.0, 2400)])], rest_cfg(), 'Một câu.')
    assert res.completed and shop.calls == []
    assert not [e for e in events if e['type'] == 'voice.notice']


def test_seg0_hedge_counts_from_worker_start():
    v = Rec('vieneu_local', [(1.5, None, 0)], reports_start=True)     # bắt đầu lúc 1,5 s rồi treo
    shop = Rec('openai', [(None, 0.1, 2400)], sends_text_out=True)
    res, events, t0, _ = play_realtime([v, shop, Rec('piper', [(None, 0.0, 2400)])], rest_cfg(), 'Một câu.')
    assert len(shop.calls) == 1 and 2.4 <= shop.calls[0] - t0 <= 2.7, shop.calls[0] - t0   # 1,5 + 1,0
    assert res.completed


# ---------- T5.23: tín hiệu chữ đã gửi sang shop; worker tự dậy báo trang ----------

def test_tts_text_sent_notice_even_when_vieneu_wins():
    v = Rec('vieneu_local', [(None, 1.3, 2400)])
    shop = Rec('openai', [(None, 0.5, 2400)], sends_text_out=True)
    h, res, _, _ = run_hedge([v, shop, Rec('piper', [(None, 0.0, 2400)])], cfg=rest_cfg())
    assert res.completed
    sent = [e for e in h.ev('voice.notice') if e['code'] == 'tts_text_sent']
    assert len(sent) == 1 and sent[0]['engine'] == 'openai' and sent[0]['turn_id'] == 1 and sent[0]['seg'] == 0
    assert 'text' not in sent[0] and not any('Một câu' in str(x) for x in sent[0].values())
    cost = {c['engine']: c for c in h.ev('voice.cost')}
    assert cost['openai']['tts_request_id'] == sent[0]['tts_request_id'] and cost['openai']['text_sent'] is True
    assert 'text_sent' not in cost['vieneu_local']
    assert not [e for e in h.ev('voice.notice') if e['code'] == 'provider_fallback']   # VieNeu vẫn thắng
    assert h.events.index(sent[0]) < h.events.index(cost['openai'])


def test_listener_recovering_then_ready(worker, monkeypatch):
    monkeypatch.setattr(vl, 'RESTART_BACKOFF_S', (0.05,))
    got = []
    vl.add_listener(lambda code, info: got.append((code, info['restarts'])))
    try:
        cfg, sup = worker(env={'LA_FAKE_DIE_AFTER_REQUESTS': '1'})
        assert got == []                                       # lần sẵn sàng đầu không báo

        async def go():
            async for _ in VieneuLocalTts(cfg).synth('Câu làm worker chết.'):
                pass
        with pytest.raises(TtsError):
            asyncio.run(go())
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline and len(got) < 2:
            time.sleep(0.02)
        assert got == [('tts_local_recovering', 1), ('tts_local_ready', 1)]
    finally:
        vl._LISTENERS.clear()


def test_bridge_forwards_local_tts_notices():
    import threading
    from server.voice.bridge import VoiceBridge
    from server.voice.config import SttConfig, VoiceConfig
    from server.voice.stt import Stt
    from server.voice.tests.test_session import ScriptedModel
    from server.voice.tts import FakeTts

    class Hooks:
        def __init__(self):
            self.controls, self.events = [], []
            self.signals = Signals()

        async def send_audio(self, a):
            pass

        async def send_control(self, m):
            self.controls.append(m)
            self.signals.changed.set()

        async def emit(self, e):
            self.events.append(e)
            self.signals.changed.set()

    async def go():
        hk = Hooks()
        b = VoiceBridge(hk, VoiceConfig(), stt=Stt(SttConfig(), model=ScriptedModel(['x'])), engine=FakeTts())
        th = threading.Thread(target=vl._notify, args=('tts_local_recovering', {'restarts': 1, 'exit_code': -9}))
        th.start()
        th.join()
        await hk.signals.until(lambda: len(hk.events) == 1 and len(hk.controls) == 1)
        vl._notify('tts_local_ready', {'restarts': 1, 'ready_ms': 6000})
        await hk.signals.until(lambda: len(hk.events) == 2 and len(hk.controls) == 2)
        await b.close()
        vl._notify('tts_local_ready', {'restarts': 2, 'ready_ms': 1})   # đã đóng: không nhận nữa
        assert vl._LISTENERS == []
        return hk
    hk = asyncio.run(go())
    notes = [(m['code'], m['level']) for m in hk.controls if m['type'] == 'notice']
    assert notes == [('tts_local_recovering', 'warn'), ('tts_local_ready', 'info')]
    assert [e['code'] for e in hk.events if e.get('type') == 'voice.notice'] == ['tts_local_recovering',
                                                                                 'tts_local_ready']
    assert vl._LISTENERS == []


def test_rest_seg_short_previous_waits_for_vieneu_1s():
    """Đo GPU 23:33 (W09): câu trước ngắn, mốc "phát xong − 0,5 s" đã qua, nhưng VieNeu vừa bắt đầu câu sau và
    ra tiếng sau 0,3 s: không mở shop (shop cần ~1 s mới có tiếng, không giúp gì)."""
    v = Rec('vieneu_local', [(0.0, 0.0, OUT_RATE // 2), (0.0, 0.3, OUT_RATE)], reports_start=True)
    shop = Rec('openai', [(None, 0.1, 2400)], sends_text_out=True)
    res, events, t0, starts = play_realtime([v, shop, Rec('piper', [(None, 0.0, 2400)])], rest_cfg(),
                                            'Câu một ở đây. Câu hai ở đây.')
    assert res.completed and shop.calls == []
    assert not [e for e in events if e['type'] == 'voice.notice']


def test_rest_seg_vieneu_started_but_silent_opens_shop_after_1s():
    v = Rec('vieneu_local', [(0.0, 0.0, OUT_RATE // 2), (0.0, None, 0)], reports_start=True)   # câu 2 treo
    shop = Rec('openai', [(None, 0.1, 2400)], sends_text_out=True)
    res, events, t0, starts = play_realtime([v, shop, Rec('piper', [(None, 0.0, 2400)])], rest_cfg(),
                                            'Câu một ở đây. Câu hai ở đây.')
    assert len(shop.calls) == 1 and 0.95 <= shop.calls[0] - t0 <= 1.2, shop.calls[0] - t0
    assert res.completed


# ---------- T5.24: danh sách giọng và đổi giọng lúc chạy ----------

def _bridge(engine_factory):
    from server.voice.bridge import VoiceBridge
    from server.voice.config import SttConfig, VoiceConfig
    from server.voice.stt import Stt
    from server.voice.tests.test_session import ScriptedModel

    class Hooks:
        async def send_audio(self, a):
            pass

        async def send_control(self, m):
            pass

        async def emit(self, e):
            pass
    return VoiceBridge(Hooks(), VoiceConfig(), stt=Stt(SttConfig(), model=ScriptedModel(['x'])), engine=engine_factory())


def _local_chain(path):
    from server.voice.tests.test_speaker import chain
    cfg = TtsConfig(engine='vieneu_local', voice='Ngọc Huyền', worker_python='/khong-co/python', worker_socket=path)
    return lambda: chain(VieneuLocalTts(cfg), Rec('openai', [(None, 0.1, 2400)]), Rec('piper', [(None, 0.0, 2400)]))


def test_catalog_matches_doc_table(sockdir):
    from pathlib import Path
    doc = Path(__file__).resolve().parents[3] / 'docs/spike/vieneu-voices.md'
    rows = [ln.split('|')[2].split('`')[1 if '`' in ln.split('|')[2] else 0].strip() for ln in doc.read_text(encoding='utf-8').splitlines()
            if ln.startswith('|') and not ln.startswith('|---')]
    assert rows[1:] == list(vl.VOICES) and len(set(vl.VOICES)) == 25          # rows[0] là dòng tiêu đề
    assert 'Minh Quân' not in vl.VOICES and vl.DEFAULT_VOICE in vl.VOICES

    async def go():
        b = _bridge(_local_chain(os.path.join(sockdir, 'c.sock')))
        cat = b.voice_catalog()
        await b.close()
        return cat
    cat = asyncio.run(go())
    assert [c['id'] for c in cat] == list(vl.VOICES) and all(c['name'] == c['id'] for c in cat)


def test_catalog_empty_without_vieneu():
    from server.voice.tts import FakeTts

    async def go():
        b = _bridge(FakeTts)
        r = (b.voice_catalog(), b.apply_settings({'tts_voice': 'Mai Anh'}))
        await b.close()
        return r
    assert asyncio.run(go()) == ([], set())


def test_apply_settings_per_session_and_validation(sockdir):
    path = os.path.join(sockdir, 'a.sock')

    async def go():
        b1, b2 = _bridge(_local_chain(path)), _bridge(_local_chain(path))
        e1, e2 = b1._local_engines()[0], b2._local_engines()[0]
        out = [b1.apply_settings({'tts_voice': 'Mai Anh'}), (e1.current_voice, e2.current_voice)]
        out.append(b1.apply_settings({'tts_voice': 'Không có giọng này'}))      # ID lạ: không áp, giữ giọng cũ
        out.append(e1.current_voice)
        out.append(b1.apply_settings({'tts_voice': None, 'khac': 1}))           # None = giọng config
        out.append(e1.current_voice)
        await b1.close()
        await b2.close()
        return out
    out = asyncio.run(go())
    assert out == [{'tts_voice'}, ('Mai Anh', 'Ngọc Huyền'), set(), 'Mai Anh', {'tts_voice'}, 'Ngọc Huyền']


def test_new_voice_applies_from_next_sentence(sockdir):
    """Worker giả nhỏ ghi giọng của từng yêu cầu: câu đang đọc giữ giọng cũ, câu sau dùng giọng mới."""
    path = os.path.join(sockdir, 'v.sock')
    cfg = TtsConfig(engine='vieneu_local', voice='Ngọc Huyền', worker_python='/khong-co/python', worker_socket=path)
    sup = VieneuSupervisor('/khong-co/python', path)
    sup.state = 'ready'                                        # không bật tiến trình thật

    async def go():
        seen = []

        async def handle(r, w):
            req = json.loads(await r.readline())
            seen.append(req['voice'])
            w.write(b'M' + struct.pack('<I', 2) + b'{}')
            for _ in range(3):
                w.write(b'A' + struct.pack('<I', 4800) + b'\x01\x00' * 2400)
                await w.drain()
                await asyncio.sleep(0.02)
            w.write(b'E' + struct.pack('<I', 2) + b'{}')
            await w.drain()
            w.close()
        srv = await asyncio.start_unix_server(handle, path=path)
        eng = VieneuLocalTts(cfg)
        meta = {}
        it = eng.synth('Câu đang đọc.', meta).__aiter__()
        await anext(it)
        eng.voice = 'Thục Đoan'                               # đổi giữa câu
        async for _ in it:
            pass
        async for _ in eng.synth('Câu sau.'):
            pass
        srv.close()
        return seen, meta
    vl._SUPERVISORS[path] = sup
    try:
        seen, meta = asyncio.run(go())
    finally:
        vl._SUPERVISORS.pop(path, None)
    assert seen == ['Ngọc Huyền', 'Thục Đoan'] and meta['voice'] == 'Ngọc Huyền'


# ---------- T4.43: tắt worker khi máy chủ chết, dọn worker cũ, không bao giờ 2 worker ----------

SERVER_PY = r'''
import os, sys
sys.path.insert(0, {root!r})
import uvicorn
from starlette.applications import Starlette
from server.voice.config import TtsConfig
from server.voice.tts.vieneu_local import supervisor_for
sup = supervisor_for(TtsConfig(engine='vieneu_local', worker_python=sys.executable, worker_socket=sys.argv[1],
                               worker_device='cpu', worker_args=('--fake',)))
sup.start()
assert sup.wait_ready(20)
print('WORKER', sup.health()['pid'], flush=True)
uvicorn.run(Starlette(), host='127.0.0.1', port=0, log_level='warning')
'''


def _workers_for(sock):
    out = []
    for d in os.listdir('/proc'):
        if d.isdigit() and vl._alive(int(d)) and vl._is_our_worker(int(d), sock):
            out.append(int(d))
    return out


def _start_server(tmpdir, sock):
    import subprocess
    from pathlib import Path
    script = Path(tmpdir) / 'srv.py'
    script.write_text(SERVER_PY.format(root=str(Path(__file__).resolve().parents[3])))
    p = subprocess.Popen([sys.executable, str(script), sock], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, env={**os.environ, 'CUDA_VISIBLE_DEVICES': ''})
    for line in p.stdout:
        if line.startswith('WORKER'):
            return p, int(line.split()[1])
    raise AssertionError(f'máy chủ thử không lên (mã {p.wait()})')


def _gone_within(pid, s):
    deadline = time.monotonic() + s
    while time.monotonic() < deadline:
        if not vl._alive(pid):
            return True
        time.sleep(0.02)
    return False


@pytest.mark.parametrize('sig', ['SIGTERM', 'SIGKILL'])
def test_server_death_stops_worker_within_5s(sockdir, sig):
    """RETRY1 T5.20: uvicorn phát lại SIGTERM sau khi tắt êm -> atexit không chạy -> worker mồ côi giữ VRAM."""
    import signal
    sock = os.path.join(sockdir, 's.sock')
    p, wpid = _start_server(sockdir, sock)
    try:
        t = time.monotonic()
        p.send_signal(getattr(signal, sig))
        p.wait(10)
        assert _gone_within(wpid, 5.0), f'worker {wpid} còn sống sau {sig}'
        assert time.monotonic() - t <= 5.0
        if sig == 'SIGTERM':
            assert p.returncode == -signal.SIGTERM                  # vẫn chết đúng như SIG_DFL (mã 143)
            assert not os.path.exists(sock) and not os.path.exists(vl.pidfile_for(sock))
    finally:
        if p.poll() is None:
            p.kill()
        if vl._alive(wpid):
            os.kill(wpid, 9)


def test_fast_restart_never_two_workers(sockdir):
    import signal
    import subprocess
    sock = os.path.join(sockdir, 'r.sock')
    seen_max, procs, wpids = 0, [], []
    stop = threading.Event()

    def sample():
        nonlocal seen_max
        while not stop.is_set():
            seen_max = max(seen_max, len(_workers_for(sock)))
            time.sleep(0.01)
    th = threading.Thread(target=sample, daemon=True)
    th.start()
    try:
        p, w = _start_server(sockdir, sock)
        procs.append(p)
        wpids.append(w)
        for _ in range(3):                                      # SIGTERM rồi mở lại ngay, không chờ
            procs[-1].send_signal(signal.SIGTERM)
            p, w = _start_server(sockdir, sock)
            procs.append(p)
            wpids.append(w)
        assert len(set(wpids)) == 4 and _workers_for(sock) == [wpids[-1]]
    finally:
        stop.set()
        th.join(2)
        for p in procs:
            if p.poll() is None:
                p.kill()
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                pass
        for w in wpids:
            if vl._alive(w):
                os.kill(w, 9)
    assert seen_max == 1, f'có lúc {seen_max} worker cùng socket'


def _dead_pid():
    import subprocess
    p = subprocess.Popen(['true'])
    p.wait()
    return p.pid


def _orphan_worker(sock):
    """Worker --fake chạy ngoài supervisor (giả lập worker cũ còn sót), kèm PID file có cha đã chết."""
    import subprocess
    w = subprocess.Popen([sys.executable, str(vl.WORKER), '--socket', sock, '--device', 'cpu', '--fake'],
                         stdout=subprocess.PIPE, text=True)
    assert '"ready": true' in w.stdout.readline()
    with open(vl.pidfile_for(sock), 'w') as f:
        json.dump({'pid': w.pid, 'parent': _dead_pid(), 'socket': sock}, f)
    return w


def test_start_cleans_stale_worker_same_socket(worker):
    cfg, sup = worker(start=False)
    old = _orphan_worker(cfg.worker_socket)
    try:
        sup.start()
        assert sup.wait_ready(20)
        assert old.wait(TEST_WAIT_S) is not None                          # worker cũ đã bị giết trước khi mở cái mới
        assert _workers_for(cfg.worker_socket) == [sup.health()['pid']] != [old.pid]
        assert 'đã dọn worker cũ' in sup.health()['last_error']
        assert json.load(open(vl.pidfile_for(cfg.worker_socket)))['pid'] == sup.health()['pid']
    finally:
        if old.poll() is None:
            old.kill()


def test_cleanup_orphans_in_default_dir_only_when_parent_dead(sockdir, monkeypatch):
    monkeypatch.setenv('XDG_RUNTIME_DIR', sockdir)
    orphan = _orphan_worker(os.path.join(sockdir, f'{vl.SOCKET_PREFIX}111.sock'))
    alive_sock = os.path.join(sockdir, f'{vl.SOCKET_PREFIX}222.sock')
    alive = _orphan_worker(alive_sock)
    with open(vl.pidfile_for(alive_sock), 'w') as f:            # cha còn sống (chính tiến trình test)
        json.dump({'pid': alive.pid, 'parent': os.getppid(), 'socket': alive_sock}, f)
    try:
        killed = vl.cleanup_stale(os.path.join(sockdir, 'moi.sock'))
        assert killed == [orphan.pid] and orphan.wait(TEST_WAIT_S) is not None
        assert alive.poll() is None and os.path.exists(alive_sock)   # của máy chủ khác còn sống: không đụng
        assert not os.path.exists(os.path.join(sockdir, f'{vl.SOCKET_PREFIX}111.sock'))
    finally:
        for w in (orphan, alive):
            if w.poll() is None:
                w.kill()


def test_cleanup_never_kills_unrelated_process(sockdir):
    import subprocess
    sock = os.path.join(sockdir, 'x.sock')
    other = subprocess.Popen(['sleep', '30'])                     # PID trong file không phải vieneu_worker.py
    try:
        with open(vl.pidfile_for(sock), 'w') as f:
            json.dump({'pid': other.pid, 'parent': _dead_pid(), 'socket': sock}, f)
        assert vl.cleanup_stale(sock) == [] and other.poll() is None
    finally:
        other.kill()


def test_socket_path_not_a_socket_is_never_deleted(sockdir):
    import subprocess
    path = os.path.join(sockdir, 'thuong.sock')
    open(path, 'w').write('dữ liệu')
    assert vl.remove_socket_safely(path) is False and os.path.exists(path)
    r = subprocess.run([sys.executable, str(vl.WORKER), '--socket', path, '--device', 'cpu', '--fake'],
                       capture_output=True, text=True, timeout=20)
    assert r.returncode != 0 and 'không phải socket' in r.stderr and open(path).read() == 'dữ liệu'


def test_worker_exits_when_socket_removed(worker, monkeypatch):
    monkeypatch.setattr(vl, 'RESTART_BACKOFF_S', (30.0,))
    cfg, sup = worker()
    pid = sup.health()['pid']
    os.unlink(cfg.worker_socket)
    assert _gone_within(pid, 3.0)


def test_supervisor_stop_escalates_to_sigkill(worker, monkeypatch):
    """Worker bỏ qua SIGTERM (giả lập treo trong CUDA) -> SIGKILL sau STOP_GRACE_S."""
    import signal
    monkeypatch.setattr(vl, 'STOP_GRACE_S', 0.5)
    cfg, sup = worker()
    pid = sup.health()['pid']
    os.kill(pid, signal.SIGSTOP)                                  # dừng hẳn: không xử lý được SIGTERM
    t = time.monotonic()
    sup.stop()
    assert not vl._alive(pid) and 0.4 <= time.monotonic() - t <= 3.0


def test_cleanup_removes_dead_servers_default_sockets_only(sockdir, monkeypatch):
    import socket as so
    monkeypatch.setenv('XDG_RUNTIME_DIR', sockdir)
    dead = os.path.join(sockdir, f'{vl.SOCKET_PREFIX}{_dead_pid()}.sock')
    live = os.path.join(sockdir, f'{vl.SOCKET_PREFIX}{os.getppid()}.sock')
    plain = os.path.join(sockdir, f'{vl.SOCKET_PREFIX}{_dead_pid()}x.sock')
    for path in (dead, live):
        s = so.socket(so.AF_UNIX)
        s.bind(path)
        s.close()
    open(plain, 'w').close()
    vl.cleanup_stale(os.path.join(sockdir, 'moi.sock'))
    assert not os.path.exists(dead) and os.path.exists(live) and os.path.exists(plain)


# ---------- L-47 (review T4.85): hết trần ngày, chỉ khoản 0đ qua ngân sách ----------

class _OnlyFree:
    """Ngân sách đã chạm trần ngày theo L-47: khoản 0đ qua, khoản dương bị từ chối."""

    def __init__(self):
        self.log = []

    async def reserve(self, rid, upper):
        self.log.append(upper)
        return upper == 0

    def settle(self, *_):
        pass

    def mark_unknown(self, *_):
        pass


class _Paid(Rec):
    def cost_vnd(self, *_a, **_k):
        return 5.0


def _run_budget(engines, text='Đã tới giới hạn tiền API.'):
    from server.voice.speaker import SpeechStream
    from server.voice.tests.test_speaker import chain

    async def go():
        events, st = [], None

        async def emit(e):
            events.append(e)

        async def ctl(m):
            if m['type'] == 'tts_end':
                st.on_client({'type': 'tts_state', 'turn': 1, 'seg': m['seg'], 'state': 'start'})
                st.on_client({'type': 'tts_state', 'turn': 1, 'seg': m['seg'], 'state': 'end', 'played_ms': 100})

        async def aud(a):
            pass
        budget = _OnlyFree()
        st = SpeechStream(1, chain(*engines), rest_cfg(), send_audio=aud, send_control=ctl, emit=emit, budget=budget)
        st.feed(text)
        st.end()
        return await asyncio.wait_for(st.done(), 20), events, budget
    return asyncio.run(go())


def test_day_cap_vieneu_slow_still_speaks_without_false_budget_error():
    v = Rec('vieneu_local', [(None, 1.5, 2400)])
    shop, piper = _Paid('openai', [(None, 0.1, 2400)]), Rec('piper', [(None, 0.0, 2400)])
    res, events, budget = _run_budget([v, shop, piper])
    assert res.completed and res.sentences_played == 1 and shop.calls == [] and piper.calls == []
    assert not [e for e in events if e['type'] == 'voice.error'], events
    assert 5.0 in budget.log                                   # shop có xin, bị từ chối, không gọi API


def test_day_cap_vieneu_dead_falls_to_piper_immediately():
    """Trước khi sửa: shop bị từ chối đặt race.stop nên Piper không bao giờ được thử, câu báo hết tiền im lặng."""
    class Dead(Rec):
        async def synth(self, text, meta=None):
            self.calls.append(0)
            await asyncio.sleep(1.5)
            raise TtsError('worker chết', kind='network')
            yield b''
    v = Dead('vieneu_local', [(None, 0, 0)])
    shop, piper = _Paid('openai', [(None, 0.1, 2400)]), Rec('piper', [(None, 0.0, 2400)])
    res, events, _ = _run_budget([v, shop, piper])
    assert res.sentences_played == 1 and len(piper.calls) == 1 and shop.calls == []
    assert [e['code'] for e in events if e['type'] == 'voice.error'] == []
    assert [e['engine'] for e in events if e['type'] == 'voice.notice' and e['code'] == 'provider_fallback'] == ['piper']


def test_day_cap_all_paid_tiers_denied_reports_budget_once():
    a, b = _Paid('openai', [(None, 0.1, 2400)]), _Paid('gemini', [(None, 0.1, 2400)])
    res, events, _ = _run_budget([a, b])
    errs = [e for e in events if e['type'] == 'voice.error']
    assert [e['code'] for e in errs] == ['budget'] and a.calls == [] and b.calls == []
    assert res.failed_segs == [0] and res.sentences_played == 0


# ---------- T4.93: coral bị shop từ chối (key đổi sang nhóm Claude Code Max, coral chỉ có ở nhóm cheap) ----------

class _LogBudget:
    def __init__(self):
        self.settled, self.unknown = {}, []

    async def reserve(self, rid, upper):
        return True

    def settle(self, rid, vnd, status):
        self.settled[rid] = (vnd, status)

    def mark_unknown(self, rid):
        self.unknown.append(rid)


class _DeadVieneu(Rec):
    async def synth(self, text, meta=None):
        self.calls.append(0)
        await asyncio.sleep(1.2)
        raise TtsError('worker chết', kind='network')
        yield b''


def _coral(status, body, ctype='application/json', hang=False):
    import httpx
    from server.voice.tts.openai import OpenAiTts
    seen = []

    async def hang_body():
        await asyncio.sleep(3600)
        yield b''

    def handler(req):
        seen.append(req.url.path)
        if hang:
            return httpx.Response(200, headers={'content-type': 'audio/pcm'}, content=hang_body())
        return httpx.Response(status, headers={'content-type': ctype}, content=body)
    eng = OpenAiTts(TtsConfig(engine='openai', model='gpt-4o-mini-tts', voice='coral', timeout_s=5.0),
                    key_provider=lambda: 'fixture-key', client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    return eng, seen


def _run_chain(engines, budget):
    from server.voice.speaker import SpeechStream
    from server.voice.tests.test_speaker import chain

    async def go():
        events, st = [], None

        async def emit(e):
            events.append(e)

        async def ctl(m):
            if m['type'] == 'tts_end':
                st.on_client({'type': 'tts_state', 'turn': 1, 'seg': m['seg'], 'state': 'start'})
                st.on_client({'type': 'tts_state', 'turn': 1, 'seg': m['seg'], 'state': 'end', 'played_ms': 100})

        async def aud(a):
            pass
        st = SpeechStream(1, chain(*engines), rest_cfg(), send_audio=aud, send_control=ctl, emit=emit, budget=budget)
        st.feed('Một câu trả lời ngắn.')
        st.end()
        t0 = asyncio.get_running_loop().time()
        res = await asyncio.wait_for(st.done(), 20)
        return res, events, asyncio.get_running_loop().time() - t0
    return asyncio.run(go())


GROUP_ERR = b'{"error":{"message":"model gpt-4o-mini-tts is not available for group claude_code_max","type":"new_api_error"}}'


@pytest.mark.parametrize('status,body,ctype', [
    (403, GROUP_ERR, 'application/json'),                # sai nhóm/không có quyền model
    (401, GROUP_ERR, 'application/json'),
    (503, b'{"error":{"message":"no available channel for model gpt-4o-mini-tts under group claude_code_max"}}',
     'application/json'),
    (400, b'{"error":{"message":"invalid model"}}', 'application/json'),
    (200, GROUP_ERR, 'application/json'),                # 200 nhưng là JSON lỗi
])
def test_coral_rejected_falls_to_piper_and_costs_zero(status, body, ctype):
    """VieNeu chết lúc 1,2 s; coral mở lúc 1,0 s rồi bị shop từ chối -> Piper phát ngay, không treo; ledger 0đ."""
    coral, seen = _coral(status, body, ctype)
    piper = Rec('piper', [(None, 0.0, 2400)])
    budget = _LogBudget()
    res, events, took = _run_chain([_DeadVieneu('vieneu_local', [(None, 0, 0)]), coral, piper], budget)
    assert seen == ['/v1/audio/speech']                                   # đúng 1 request, không thử lại
    assert res.sentences_played == 1 and len(piper.calls) == 1 and took < 2.0, took
    assert not [e for e in events if e['type'] == 'voice.error'], [e for e in events if e['type'] == 'voice.error']
    cost = [e for e in events if e['type'] == 'voice.cost' and e['engine'] == 'openai']
    assert len(cost) == 1 and cost[0]['vnd'] == 0 and cost[0]['cost_status'] == 'final', cost
    assert cost[0].get('rejected') is True and budget.unknown == []
    assert [e['code'] for e in events if e['type'] == 'voice.notice'].count('tts_text_sent') == 1   # chữ vẫn đã gửi đi


def test_coral_hangs_piper_at_mark_no_hang():
    coral, seen = _coral(200, b'', hang=True)
    piper = Rec('piper', [(None, 0.0, 2400)])
    res, events, took = _run_chain([_DeadVieneu('vieneu_local', [(None, 0, 0)]), coral, piper], _LogBudget())
    assert res.sentences_played == 1 and len(piper.calls) == 1 and took < 4.0, took   # Piper ở mốc 2,8 s
    cost = [e for e in events if e['type'] == 'voice.cost' and e['engine'] == 'openai']
    assert cost and cost[0]['cost_status'] == 'estimated'          # đã gửi, không biết shop có tính: giữ giá đủ


# ---------- T4.100: lần đo I — câu sau xếp hàng sau câu dài bị timeout byte đầu rồi rơi xuống coral ----------

def _qcfg(timeout_s=1.0):
    return TtsConfig(engine='fake', timeout_s=timeout_s, hedge_first_s=(1.0, 2.8), hedge_rest_s=(-0.5, 1.5))


def test_queue_wait_not_counted_in_first_byte_timeout():
    """Như C02 seg3: câu trước dài (3 s audio), câu sau xếp hàng 1,5 s > timeout_s=1,0 s rồi ra tiếng ngay.
    Trước khi sửa: timeout_first_byte -> chuyển coral (tốn tiền, gửi chữ ra ngoài)."""
    v = Rec('vieneu_local', [(0.0, 0.0, 3 * OUT_RATE), (1.5, 0.1, 2400)], reports_start=True)
    shop = Rec('openai', [(None, 0.1, 2400)], sends_text_out=True)
    res, events, t0, starts = play_realtime([v, shop, Rec('piper', [(None, 0.0, 2400)])], _qcfg(),
                                            'Câu một khá dài ở đây. Câu hai.')
    assert res.completed and res.sentences_played == 2 and shop.calls == []
    assert not [e for e in events if e['type'] in ('voice.error', 'voice.notice')]


def test_started_but_silent_still_times_out_from_start():
    v = Rec('vieneu_local', [(0.3, None, 0)], reports_start=True)          # bắt đầu lúc 0,3 s rồi treo
    piper = Rec('piper', [(None, 0.0, 2400)])
    res, events, t0, _ = play_realtime([v, piper], _qcfg(), 'Một câu.')
    assert len(piper.calls) == 1 and 1.25 <= piper.calls[0] - t0 <= 1.6, piper.calls[0] - t0   # 0,3 + 1,0
    assert res.sentences_played == 1


def test_queue_wait_has_its_own_cap(monkeypatch):
    from server.voice import speaker as sp
    monkeypatch.setattr(sp, 'QUEUE_MAX_S', 0.6)
    v = Rec('vieneu_local', [(None, None, 0)], reports_start=True)         # không bao giờ tới lượt
    piper = Rec('piper', [(None, 0.0, 2400)])
    res, events, t0, _ = play_realtime([v, piper], _qcfg(timeout_s=5.0), 'Một câu.')
    assert len(piper.calls) == 1 and 0.55 <= piper.calls[0] - t0 <= 1.0, piper.calls[0] - t0
    assert res.sentences_played == 1


def test_worker_drops_request_closed_while_queued(worker):
    """Bản soạn bị huỷ khi còn xếp hàng: worker không sinh câu đó, nhường GPU cho câu đang cần."""
    cfg, _ = worker(env={'LA_FAKE_RTF': '0.5'})

    async def go():
        async def req(text):
            r, w = await asyncio.open_unix_connection(cfg.worker_socket)
            w.write((json.dumps({'op': 'synth', 'text': text}, ensure_ascii=False) + '\n').encode())
            await w.drain()
            return r, w
        ra, wa = await req('Câu đang đọc khá dài để còn chiếm worker một lúc.')
        await asyncio.sleep(0.2)
        rb, wb = await req('Câu của bản soạn bị huỷ.')
        await asyncio.sleep(0.1)
        wb.close()                                        # huỷ khi B còn xếp hàng
        while True:                                       # đọc hết A
            head = await ra.readexactly(5)
            n = struct.unpack('<I', head[1:])[0]
            await ra.readexactly(n)
            if head[:1] == b'E':
                break
        wa.close()
        for _ in range(100):
            info = await worker_health(cfg.worker_socket)
            if info['dropped_queued']:
                return info
            await asyncio.sleep(0.02)
        return info
    info = asyncio.run(go())
    assert info['synth'] == 1 and info['dropped_queued'] == 1


def test_worker_stops_when_client_closes_mid_synth(worker):
    cfg, _ = worker(env={'LA_FAKE_RTF': '0.5'})

    async def go():
        r, w = await asyncio.open_unix_connection(cfg.worker_socket)
        w.write((json.dumps({'op': 'synth', 'text': 'Một câu rất dài. ' * 10}) + '\n').encode())
        await w.drain()
        await r.readexactly(5)
        w.close()                                         # không đọc tiếp, đóng ngay
        t = time.monotonic()
        for _ in range(200):
            info = await worker_health(cfg.worker_socket)
            if info['cancelled']:
                return info, time.monotonic() - t
            await asyncio.sleep(0.02)
        return info, time.monotonic() - t
    info, took = asyncio.run(go())
    assert info['cancelled'] == 1 and took < 1.0, (info, took)   # câu dài ~6 s audio, dừng ngay khi client đóng


def test_tts_text_sent_reaches_hooks_through_voice_bridge():
    """T4.100: tts_text_sent phải tới hooks.emit (app chuyển cho brain -> cost.last.tts_text_sent)."""
    from server.voice.bridge import VoiceBridge
    from server.voice.config import SttConfig, VoiceConfig
    from server.voice.stt import Stt
    from server.voice.tests.test_session import ScriptedModel
    from server.voice.tests.test_speaker import chain
    coral, seen = _coral(200, b'\x01\x00' * 4800, 'audio/pcm')

    class Hooks:
        def __init__(self):
            self.events, self.st = [], None

        async def send_audio(self, a):
            pass

        async def send_control(self, m):
            if m['type'] == 'tts_end':
                self.st.on_client({'type': 'tts_state', 'turn': 1, 'seg': m['seg'], 'state': 'start'})
                self.st.on_client({'type': 'tts_state', 'turn': 1, 'seg': m['seg'], 'state': 'end', 'played_ms': 100})

        async def emit(self, e):
            self.events.append(e)

    async def go():
        hk = Hooks()
        cfg = VoiceConfig()
        cfg.tts = rest_cfg()
        b = VoiceBridge(hk, cfg, stt=Stt(SttConfig(), model=ScriptedModel(['x'])),
                        engine=chain(_DeadVieneu('vieneu_local', [(None, 0, 0)]), coral, Rec('piper', [(None, 0.0, 2400)])))
        hk.st = b.speak(1)
        hk.st.feed('Một câu trả lời.')
        hk.st.end()
        await asyncio.wait_for(hk.st.done(), 20)
        await b.close()
        return hk.events
    events = asyncio.run(go())
    sent = [e for e in events if e.get('type') == 'voice.notice' and e.get('code') == 'tts_text_sent']
    assert len(sent) == 1 and sent[0]['turn_id'] == 1 and sent[0]['engine'] == 'openai' and seen
    cost = [e for e in events if e.get('type') == 'voice.cost' and e.get('engine') == 'openai']
    assert cost and cost[0]['text_sent'] is True and cost[0]['tts_request_id'] == sent[0]['tts_request_id']


def test_tune_stream_scheduler_only_with_env(monkeypatch):
    """T5.58: không có biến môi trường thì không đụng gói; có thì ghi đè leadin/decode_frames khi tạo scheduler."""
    import types
    from server.voice import vieneu_worker as w

    class S:
        def __init__(self, be, *, max_streams=16, decode_frames=4, leadin_frames=2):
            self.args = (be, max_streams, decode_frames, leadin_frames)
    mod = types.ModuleType('vieneu.v3_turbo_serve.stream')
    mod.V3TurboStreamScheduler = S
    for name in ('vieneu', 'vieneu.v3_turbo_serve'):
        monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
    monkeypatch.setitem(sys.modules, 'vieneu.v3_turbo_serve.stream', mod)
    orig = S.__init__
    assert w.tune_stream_scheduler({}) == {}
    assert S.__init__ is orig
    assert w.tune_stream_scheduler({'LA_VIENEU_LEADIN_FRAMES': '1'}) == {'leadin_frames': 1}
    assert S('be', max_streams=8).args == ('be', 8, 4, 1)
