"""Test TTS plug-in. Không gọi API thật: engine openai chạy trên httpx.MockTransport."""
import asyncio
import json

import numpy as np

import httpx
import pytest
from server.voice.tests.wait_helpers import completed

from server.voice.config import TtsConfig, VoiceConfig
from server.voice.tts import FakeTts, FallbackTts, TtsError, make_engine
from server.voice.tts.base import SAMPLE_RATE, TtsEngine
from server.voice.tts.openai import OpenAiTts

SECRET = 'sk-test-KHONG-DUOC-LO'


def collect(engine, text='Xin chào.', meta=None):
    async def go():
        return [c async for c in engine.synth(text, meta)]
    return asyncio.run(go())


# ---------- fake + registry ----------

def test_fake_length_and_format():
    e = FakeTts(ms_per_char=50)
    chunks = collect(e, 'abcdefghij')  # 10 ký tự -> 500 ms
    pcm = b''.join(chunks)
    assert len(pcm) == 500 * SAMPLE_RATE // 1000 * 2
    assert all(len(c) % 2 == 0 for c in chunks)
    assert isinstance(e, TtsEngine)


def test_registry_default_is_openai_coral_with_fallback():
    from server.voice.tts.vieneu_local import VieneuLocalTts
    cfg = VoiceConfig().tts
    assert (cfg.engine, cfg.voice) == ('vieneu_local', 'Ngọc Huyền')                  # L-37
    assert (cfg.fallback.engine, cfg.fallback.model, cfg.fallback.voice) == ('openai', 'gpt-4o-mini-tts', 'coral')
    e = make_engine(cfg, key_provider=lambda: SECRET)
    assert isinstance(e, FallbackTts) and isinstance(e.primary, VieneuLocalTts)
    assert isinstance(e.fallback.primary, OpenAiTts) and e.fallback.fallback.name == 'piper'


def test_registry_fake_and_unknown():
    assert isinstance(make_engine(TtsConfig(engine='fake')), FakeTts)
    with pytest.raises(ValueError):
        make_engine(TtsConfig(engine='khong-co'))


def test_config_from_dict():
    cfg = VoiceConfig.from_dict({'tts': {'engine': 'fake', 'voice': 'x', 'la': 1,
                                         'fallback': {'engine': 'fake'}}, 'vad': {'end_silence_ms': 800}})
    assert cfg.tts.engine == 'fake' and cfg.tts.fallback.engine == 'fake' and cfg.vad.end_silence_ms == 800
    assert cfg.half_duplex is True  # L-09


# ---------- fallback ----------

def test_fallback_on_error_before_first_byte():
    reasons = []
    fb = FallbackTts(FakeTts(fail='before_first'), FakeTts(ms_per_char=10), on_fallback=reasons.append)
    meta = {}
    pcm = b''.join(collect(fb, 'abc', meta))
    assert len(pcm) == 30 * SAMPLE_RATE // 1000 * 2
    assert reasons and 'fallback_reason' in meta


def test_fallback_on_first_byte_timeout():
    fb = FallbackTts(FakeTts(fail='hang'), FakeTts(ms_per_char=10), first_byte_timeout_s=0.05)
    assert b''.join(collect(fb, 'abc'))


def test_no_fallback_after_first_byte():
    primary, backup = FakeTts(fail='after_first'), FakeTts()
    with pytest.raises(TtsError):
        collect(FallbackTts(primary, backup), 'abcdefghijklmnop')
    assert backup.calls == []


def test_no_fallback_on_auth_error():
    primary, backup = FakeTts(fail='before_first', fail_status=401), FakeTts()
    primary_err = TtsError('x', status=401, retryable=False)

    async def boom(text, meta=None):
        raise primary_err
        yield b''
    primary.synth = boom
    with pytest.raises(TtsError):
        collect(FallbackTts(primary, backup))
    assert backup.calls == []


def test_cancel_stops_engine():
    async def go():
        e = FakeTts(ms_per_char=1000, chunk_ms=20)
        got = []
        received, release = asyncio.Event(), asyncio.Event()

        async def consume():
            async for c in e.synth('abcdefghij'):
                got.append(c)
                received.set()
                await release.wait()
        t = asyncio.create_task(consume())
        await completed(received.wait())
        t.cancel()
        with pytest.raises(asyncio.CancelledError):
            await t
        return got
    got = asyncio.run(go())
    assert 0 < len(got) < 500  # dừng giữa chừng, không chạy hết 10 s audio


# ---------- openai (mock HTTP) ----------

def mock_engine(handler, **cfg_kw):
    cfg = TtsConfig(**cfg_kw)
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return OpenAiTts(cfg, key_provider=lambda: SECRET, client=client)


def test_openai_request_and_streaming_odd_chunks():
    seen = {}

    async def body():
        for part in (b'\x01', b'\x02\x03', b'\x04\x05\x06', b'\x07'):  # cắt lẻ byte
            yield part

    def handler(req: httpx.Request):
        seen['url'] = str(req.url)
        seen['auth'] = req.headers['authorization']
        seen['body'] = json.loads(req.content)
        return httpx.Response(200, headers={'content-type': 'audio/pcm'}, content=body())

    e = mock_engine(handler)
    meta = {}
    chunks = collect(e, 'Bạn mở file README nhé.', meta)
    assert seen['url'] == 'https://api.shopaikey.com/v1/audio/speech'
    assert seen['auth'] == 'Bearer ' + SECRET
    assert seen['body'] == {'model': 'gpt-4o-mini-tts', 'input': 'Bạn mở file README nhé.', 'voice': 'coral',
                            'response_format': 'pcm',
                            'instructions': TtsConfig().instructions}
    assert all(len(c) % 2 == 0 for c in chunks)
    assert b''.join(chunks) == bytes(range(1, 7))  # byte lẻ cuối cùng bị bỏ
    assert meta == {'engine': 'openai', 'model': 'gpt-4o-mini-tts'}


def test_openai_tts1_has_no_instructions():
    seen = {}

    def handler(req):
        seen['body'] = json.loads(req.content)
        return httpx.Response(200, headers={'content-type': 'audio/pcm'}, content=b'\x00\x00')
    collect(mock_engine(handler, model='tts-1', voice='alloy'))
    assert 'instructions' not in seen['body']


@pytest.mark.parametrize('status,retryable', [(500, True), (429, True), (401, False)])
def test_openai_http_error(status, retryable):
    e = mock_engine(lambda req: httpx.Response(status, json={'error': {'message': 'lỗi'}}))
    with pytest.raises(TtsError) as ei:
        collect(e)
    assert ei.value.status == status and ei.value.retryable is retryable
    assert SECRET not in str(ei.value)


def test_openai_json_200_is_error():
    e = mock_engine(lambda req: httpx.Response(200, json={'error': 'model không có'}))
    with pytest.raises(TtsError) as ei:
        collect(e)
    assert 'không phải audio' in str(ei.value) and SECRET not in str(ei.value)


def test_openai_first_byte_timeout():
    async def slow():
        await asyncio.sleep(1)
        yield b'\x00\x00'
    e = mock_engine(lambda req: httpx.Response(200, headers={'content-type': 'audio/pcm'}, content=slow()),
                    timeout_s=0.05)
    with pytest.raises(TtsError, match='byte đầu'):
        collect(e)


def test_openai_network_error():
    def handler(req):
        raise httpx.ConnectError('không nối được')
    with pytest.raises(TtsError) as ei:
        collect(mock_engine(handler))
    assert ei.value.retryable and SECRET not in str(ei.value)


def test_openai_cost():
    from server.voice.tts.openai import SHOP_GROUP_FACTOR
    mini = OpenAiTts(TtsConfig(), key_provider=lambda: SECRET)
    # T4.22: hiệu chỉnh theo số shop tính thật ở nhóm cheap (voice.md mục 10): phần giá gốc lệch ≤10%.
    # T4.93b: từ khi key sang nhóm claude_code_max, ước tính nhân thêm hệ số nhóm tạm.
    text = 'Bạn mở file README rồi chạy lệnh npm install nhé.'
    for audio_ms, shop_vnd in ((4700, 4.882), (4600, 4.882), (3300, 3.945)):
        base = mini.cost_vnd(text, audio_ms) / SHOP_GROUP_FACTOR
        assert abs(base - shop_vnd) <= 0.10 * shop_vnd, (audio_ms, base)
    # giá đủ ước tính khi không có audio (request bị huỷ): 70 ms/ký tự
    assert mini.full_cost_vnd(text) == pytest.approx(mini.cost_vnd(text, len(text) * 70))
    assert mini.cancel_billing == 'full'
    tts1 = OpenAiTts(TtsConfig(model='tts-1'), key_provider=lambda: SECRET)
    assert tts1.cost_vnd('x' * 1000, 0) == pytest.approx(1000 * 18 / 1e6 * 3250 * SHOP_GROUP_FACTOR)


# ---------- gemini (mock HTTP) ----------

from server.voice.tts.gemini import GeminiTts  # noqa: E402


def gem_engine(handler, **kw):
    cfg = TtsConfig(engine='gemini', model='gemini-2.5-flash-preview-tts', voice='Kore', **kw)
    return GeminiTts(cfg, key_provider=lambda: SECRET, client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))


def sse(*events):
    import base64 as b64
    out = []
    for e in events:
        if isinstance(e, bytes):
            e = {'candidates': [{'content': {'parts': [{'inlineData': {'mimeType': 'audio/L16;codec=pcm;rate=24000',
                                                                       'data': b64.b64encode(e).decode()}}]}}]}
        out.append(('data: ' + json.dumps(e) + '\r\n\r\n').encode())
    return b''.join(out)


def test_gemini_request_stream_and_usage():
    seen = {}

    def handler(req):
        seen['url'] = str(req.url)
        seen['key'] = req.headers['x-goog-api-key']
        seen['body'] = json.loads(req.content)
        return httpx.Response(200, headers={'content-type': 'text/event-stream'},
                              content=sse(b'\x01\x02\x03', b'\x04\x05',
                                          {'usageMetadata': {'promptTokenCount': 12, 'candidatesTokenCount': 100}}))
    meta = {}
    chunks = collect(gem_engine(handler), 'Xin chào.', meta)
    assert seen['url'] == ('https://api.shopaikey.com/v1beta/models/gemini-2.5-flash-preview-tts'
                           ':streamGenerateContent?alt=sse')
    assert seen['key'] == SECRET
    assert seen['body']['generationConfig']['speechConfig']['voiceConfig']['prebuiltVoiceConfig']['voiceName'] == 'Kore'
    assert seen['body']['generationConfig']['responseModalities'] == ['AUDIO']
    assert b''.join(chunks) == bytes(range(1, 5)) and all(len(c) % 2 == 0 for c in chunks)
    assert meta['usage']['candidatesTokenCount'] == 100 and meta['engine'] == 'gemini'
    e = gem_engine(handler)
    assert e.cost_vnd('x', 4000, meta['usage']) == pytest.approx((12 * 3 + 100 * 52.5) / 1e6 * 3250)


@pytest.mark.parametrize('resp,match', [
    (lambda: httpx.Response(503, json={'error': {'message': 'overloaded'}}), 'HTTP 503'),
    (lambda: httpx.Response(200, content=sse({'error': {'message': 'quota'}})), 'quota'),
    (lambda: httpx.Response(200, content=sse({'candidates': []})), 'không có audio'),
])
def test_gemini_errors(resp, match):
    with pytest.raises(TtsError, match=match) as ei:
        collect(gem_engine(lambda req: resp()))
    assert SECRET not in str(ei.value)


def test_gemini_registered():
    assert isinstance(make_engine(TtsConfig(engine='gemini', voice='Kore'), key_provider=lambda: SECRET), GeminiTts)


# ---------- piper (cục bộ) ----------

import os  # noqa: E402

from server.voice.tts.piper import PiperTts, resample_int16  # noqa: E402

PIPER_MODEL = os.path.expanduser('~/.cache/piper/vi_VN-vais1000-medium.onnx')


def test_resample_length_and_identity():
    pcm = (np.sin(np.arange(22050) / 10) * 10000).astype('<i2').tobytes()
    out = resample_int16(pcm, 22050, 24000)
    assert len(out) // 2 == 24000
    assert resample_int16(pcm, 24000, 24000) == pcm


def test_piper_missing_model_not_retryable(tmp_path):
    e = PiperTts(TtsConfig(engine='piper', model='khong-co', local_dir=str(tmp_path)))
    with pytest.raises(TtsError) as ei:
        collect(e)
    assert ei.value.retryable is False


@pytest.mark.skipif(not os.path.exists(PIPER_MODEL), reason='chưa tải model Piper')
def test_piper_real_synth():
    e = make_engine(TtsConfig(engine='piper', model='vi_VN-vais1000-medium'))
    meta = {}
    pcm = b''.join(collect(e, 'Hồ sơ việc hiện tại là Chung.', meta))
    assert 1.0 < len(pcm) / 2 / 24000 < 4.0
    assert meta['engine'] == 'piper' and meta['cost_final'] and e.cost_vnd('x', 1000) == 0


# ---------- config.toml (L-24) ----------

def test_example_toml_matches_defaults():
    from server.voice.config import REPO_ROOT, load_voice_config
    cfg = load_voice_config(REPO_ROOT / 'server/voice/config.example.toml')
    d = VoiceConfig()
    assert cfg.speculative_stt and cfg.end_of_turn_silence_ms == 5000 and cfg.half_duplex
    assert cfg.vad == d.vad and cfg.stt.model == d.stt.model
    chain = []
    t = cfg.tts
    while t:
        chain.append((t.engine, t.model, t.voice, t.key_path))
        t = t.fallback
    assert [c[:2] for c in chain] == [('vieneu_local', 'vieneu-v3-turbo'), ('openai', 'gpt-4o-mini-tts'),
                                      ('piper', 'vi_VN-vais1000-medium')]
    assert all(c[3] == d.tts.key_path == '~/.config/shopaikey/live-assistant.key' for c in chain)   # L-42, mọi tầng
    assert cfg.tts.voice == 'Ngọc Huyền' and cfg.tts.fallback.instructions.startswith('Nói tiếng Việt')
    assert (cfg.tts.hedge_first_s, cfg.tts.hedge_rest_s) == ([1.0, 2.8], [-0.5, 1.5])   # L-37, T4.40


def test_key_path_from_config(tmp_path):
    k = tmp_path / 'k'
    k.write_text(SECRET + '\n')
    seen = {}

    def handler(req):
        seen['auth'] = req.headers['authorization']
        return httpx.Response(200, headers={'content-type': 'audio/pcm'}, content=b'\x00\x00')
    e = OpenAiTts(TtsConfig(key_path=str(k)), client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    collect(e)
    assert seen['auth'] == 'Bearer ' + SECRET



# ---------- T4.20 / L-31: không có Gemini trong chuỗi khi chạy ----------

from server.voice.config import REPO_ROOT, VoiceConfigError, check_tts_chain, load_voice_config, tts_chain  # noqa: E402


def test_project_config_has_no_gemini_and_new_marks():
    cfg = load_voice_config(REPO_ROOT / 'config/config.toml')
    assert [c.engine for c in tts_chain(cfg.tts)] == ['vieneu_local', 'openai', 'piper']        # L-37
    assert list(cfg.tts.hedge_first_s) == [1.0, 2.8] and list(cfg.tts.hedge_rest_s) == [-0.5, 1.5]
    assert isinstance(check_tts_chain(cfg), list)           # không ném lỗi
    d = VoiceConfig()
    assert [c.engine for c in tts_chain(d.tts)] == ['vieneu_local', 'openai', 'piper'] and d.tts.hedge_first_s == (1.0, 2.8)


def test_gemini_in_chain_refused_at_startup():
    from server.voice.bridge import make_voice_factory
    from server.voice.health import warmup
    cfg = VoiceConfig.from_toml({'tts': {'chain': [{'engine': 'openai'}, {'engine': 'gemini', 'voice': 'Kore'},
                                                   {'engine': 'piper'}]}})
    with pytest.raises(VoiceConfigError, match='gemini'):
        check_tts_chain(cfg)
    with pytest.raises(VoiceConfigError):
        make_voice_factory(cfg, load_models=False)
    with pytest.raises(VoiceConfigError):
        warmup(cfg)
    cfg_ok = VoiceConfig.from_toml({'tts': {'allow_gemini_tts': True,
                                            'chain': [{'engine': 'openai'}, {'engine': 'gemini'}]}})
    check_tts_chain(cfg_ok)                                 # bật rõ cờ thì cho phép


def test_run_with_project_config_never_calls_gemini():
    """VieNeu chưa sẵn sàng, openai treo -> Piper thắng ở mốc thứ hai (rút ngắn cho test); không có request nào tới Gemini."""
    from server.voice.speaker import SpeechStream
    from server.voice.tts import make_engine
    cfg = load_voice_config(REPO_ROOT / 'config/config.toml').tts
    cfg.hedge_first_s, cfg.hedge_rest_s = (0.05, 0.1), (0.05, 0.1)
    cfg.worker_python = '/khong-co/python'              # không bật worker VieNeu thật trong test -> tầng sau ngay
    seen = []

    async def hang():
        await asyncio.sleep(3600)
        yield b''

    def handler(req):
        seen.append(req.url.path)
        return httpx.Response(200, headers={'content-type': 'audio/pcm'}, content=hang())

    class PiperFake(FakeTts):
        name = 'piper'

    async def go():
        eng = make_engine(cfg, key_provider=lambda: SECRET,
                          client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
        eng.fallback.fallback = PiperFake(ms_per_char=5)     # Piper thật không cần cho test này
        events, controls = [], []

        async def emit(e): events.append(e)

        async def ctl(m): controls.append(m)

        async def aud(a): pass
        st = SpeechStream(1, eng, cfg, send_audio=aud, send_control=ctl, emit=emit)
        st.feed('Câu một. Câu hai.')
        st.end()
        await completed(st.done())  # chờ đường fallback hoàn tất, không đoán 0,5s
        await st.cancel('test_cleanup')
        return events, st
    events, st = asyncio.run(go())
    assert seen and all(p == '/v1/audio/speech' for p in seen), seen
    assert not any('gemini' in p for p in seen)
    costs = [e for e in events if e['type'] == 'voice.cost']
    assert {e['engine'] for e in costs} <= {'vieneu_local', 'openai', 'piper'}
    assert all(e['vnd'] == 0 for e in costs if e['engine'] == 'vieneu_local')   # trong máy: 0đ
    assert [x.name for x in st.engines] == ['vieneu_local', 'openai', 'piper']


# ---------- T4.27: từ điển phiên âm Piper ----------

from server.voice.tts.piper_lexicon import apply as lex  # noqa: E402


@pytest.mark.parametrize('src,want', [
    ('Bạn mở file README rồi chạy npm install nhé.', 'Bạn mở phai rít mi rồi chạy en pi em in xtôn nhé.'),
    ('Trong Google Docs, mở NestWidget.', 'Trong gu gồ đóc, mở nét uýt dịt.'),
    ('Dùng github và GIT.', 'Dùng ghít hắp và ghít.'),          # không phân biệt hoa thường, cụm dài trước
    ('Gitlab và APIs không đổi.', 'Gitlab và APIs không đổi.'),    # đúng ranh giới từ
    ('Câu thuần Việt giữ nguyên.', 'Câu thuần Việt giữ nguyên.'),
])
def test_piper_lexicon(src, want):
    assert lex(src) == want


def test_piper_uses_lexicon_only_when_enabled(monkeypatch):
    from server.voice.tts import piper as P
    seen = []

    class V:
        def synthesize(self, text):
            seen.append(text)
            return []
    monkeypatch.setattr(P, '_load', lambda path: V())
    monkeypatch.setattr(P.os.path, 'exists', lambda p: True)
    P.PiperTts(TtsConfig(engine='piper'))._synth_sync('Mở README.')
    P.PiperTts(TtsConfig(engine='piper', piper_lexicon=False))._synth_sync('Mở README.')
    assert seen == ['Mở rít mi.', 'Mở README.']



def test_credit_rate_from_shared_config():
    from server.voice.tts import base as B
    from server.voice.tts.openai import OpenAiTts as O
    e = O(TtsConfig(model='tts-1'), key_provider=lambda: SECRET)
    try:
        VoiceConfig.from_toml({'cost': {'credit_to_vnd': 4000}})
        assert B.credit_to_vnd() == 4000
        from server.voice.tts.openai import SHOP_GROUP_FACTOR
        assert e.cost_vnd('x' * 1000, 0) == pytest.approx(1000 * 18 / 1e6 * 4000 * SHOP_GROUP_FACTOR)
    finally:
        B.set_credit_to_vnd(3250)
    cfg = load_voice_config(REPO_ROOT / 'config/config.toml')
    assert B.credit_to_vnd() == 3250 and cfg.tts.engine == 'vieneu_local'



def test_piper_lexicon_nestwidget_answer_terms():
    # T4.35: các từ có trong câu trả lời mẫu của ca NestWidget
    assert lex('Kiểm tra Reject trước; Regenerate còn chờ, Import chưa chạy, runtime chưa có model.') == \
        'Kiểm tra ri dếch trước; ri gien nơ rết còn chờ, im pọt chưa chạy, ran tai chưa có mô đồ.'


# ---------- T4.93: spike coral_probe (offline: HTTP giả, usage giả) ----------

@pytest.mark.parametrize('status,body,ctype,ok', [
    (200, b'\x01\x00' * 4800, 'audio/pcm', True),
    (403, b'{"error":{"message":"model not available for group claude_code_max"}}', 'application/json', False),
])
def test_coral_probe_one_request_no_key_leak(tmp_path, monkeypatch, capsys, status, body, ctype, ok):
    from server.voice.spike import coral_probe as CP
    from server.voice.tts.openai import OpenAiTts
    seen = []

    def handler(req):
        seen.append((req.url.path, json.loads(req.content)['input']))
        return httpx.Response(status, headers={'content-type': ctype}, content=body)
    monkeypatch.setattr(CP, 'OpenAiTts', lambda cfg: OpenAiTts(cfg, key_provider=lambda: SECRET,
                        client=httpx.AsyncClient(transport=httpx.MockTransport(handler))))
    snaps = iter([{'at': 'a', 'vnd': 100.0}, {'at': 'b', 'vnd': 100.4 if ok else 100.0}])
    monkeypatch.setattr(CP, 'snapshot', lambda ledger_path=None: next(snaps))
    out = tmp_path / 'p.json'
    assert CP.main(['--max-run-vnd', '2', '--settle-s', '0', '--out', str(out)]) == 0
    rep = json.loads(out.read_text())
    assert seen == [('/v1/audio/speech', 'Xin chào.')]                       # đúng 1 request, câu cố định
    assert rep['request']['ok'] is ok and rep['request']['voice'] == 'coral'
    if not ok:
        assert rep['request']['status'] == 403 and 'claude_code_max' in rep['request']['error']
    assert SECRET not in out.read_text() and SECRET not in capsys.readouterr().out
    with pytest.raises(SystemExit):
        CP.main(['--max-run-vnd', '10', '--out', str(out)])                # trần quá 5đ bị từ chối


def test_t493b_coral_estimate_never_below_shop_with_max_group_key():
    """T4.93b: 1 request đo thật 23/10 09:07 (key nhóm claude_code_max): 'Xin chào.', 1,25 s audio, shop tính 1,937đ.
    Ước tính (gồm cả chữ instructions) không được thấp hơn, và không cao vô lý (≤ 1,5 lần)."""
    from server.voice.config import REPO_ROOT, load_voice_config, tts_chain
    from server.voice.tts.openai import SHOP_GROUP_FACTOR
    cfg = next(c for c in tts_chain(load_voice_config(REPO_ROOT / 'config/config.toml').tts) if c.engine == 'openai')
    est = OpenAiTts(cfg, key_provider=lambda: SECRET).cost_vnd('Xin chào.', 1250)
    assert 1.937 <= est <= 1.5 * 1.937, est
    assert SHOP_GROUP_FACTOR == pytest.approx(2 / 1.2)          # TẠM: hệ số nhóm Max / hệ số nhóm cheap
    no_instr = OpenAiTts(TtsConfig(instructions=''), key_provider=lambda: SECRET).cost_vnd('Xin chào.', 1250)
    assert est > no_instr                                        # chữ instructions được tính vào token chữ vào
