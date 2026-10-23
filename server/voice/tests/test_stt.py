import asyncio
import re
from pathlib import Path
import unicodedata
from types import SimpleNamespace

import numpy as np
import pytest
from conftest import has_gpu, load16k

from server.voice.config import SttConfig
from server.voice.stt import SegStat, Stt, judge

CFG = SttConfig()


def seg(text, lp=-0.2, ns=0.0, cr=1.0, start=0.0, end=2.0):
    return SegStat(text, start, end, lp, ns, cr)


# ---------- luật chặn (không cần GPU) ----------

def test_judge_accepts_normal():
    assert judge([seg('Bạn mở file README nhé.')], 2000, CFG)[-1] is None


@pytest.mark.parametrize('segs,audio_ms,reason', [
    ([], 2000, 'empty'),
    ([seg('  ...  ')], 2000, 'empty'),
    ([seg('ừ')], 200, 'too_short'),
    ([seg('ừm', lp=-1.5, ns=0.9)], 2000, 'no_speech'),
    ([seg('Que API nèi chávei son', lp=-1.16)], 4000, 'low_confidence'),
    ([seg('Hãy subscribe cho kênh La La School')], 3000, 'hallucination'),
    ([seg('Cảm ơn các bạn đã theo dõi.')], 3000, 'hallucination'),
    ([seg('Từ từ, từ, từ, từ, từ.')], 2000, 'hallucination'),
    ([seg('abc abc abc', cr=2.8)], 2000, 'hallucination'),
    ([seg('về sản phẩm sản phẩm sản phẩm sản phẩm sản phẩm')], 3000, 'hallucination'),
])
def test_judge_rejects(segs, audio_ms, reason):
    assert judge(segs, audio_ms, CFG)[-1] == reason


def test_judge_prompt_echo():
    prompt = 'Người dùng nói tiếng Việt về sản phẩm NestWidget, có xen các từ: Brief, Shot.'
    echo = [seg('Người dùng nói tiếng Việt về sản phẩm.')]
    assert judge(echo, 3000, CFG, prompt)[-1] == 'hallucination'
    ok = [seg('Đọc Brief rồi tạo Shot mới trong NestWidget.')]
    assert judge(ok, 3000, CFG, prompt)[-1] is None
    assert judge(echo, 3000, CFG, None)[-1] is None  # không có prompt thì không áp luật này


def test_judge_weights_logprob_by_duration():
    segs = [seg('a b c', lp=-0.1, start=0, end=4), seg('d', lp=-2.0, start=4, end=4.4)]
    text, lp, ns, cr, rej = judge(segs, 4400, CFG)
    assert text == 'a b c d'
    assert -0.4 < lp < -0.2 and rej is None


class FakeModel:
    def __init__(self, segs):
        self.segs = segs
        self.kw = None

    def transcribe(self, audio, **kw):
        self.kw = kw
        return iter([SimpleNamespace(text=s.text, start=s.start, end=s.end, avg_logprob=s.avg_logprob,
                                     no_speech_prob=s.no_speech_prob, compression_ratio=s.compression_ratio)
                     for s in self.segs]), None


def test_stt_passes_prompt_and_config():
    m = FakeModel([seg('Bạn chạy npm install nhé.')])
    stt = Stt(CFG, model=m)
    r = asyncio.run(stt.transcribe(np.zeros(16000, np.float32), prompt='npm install'))
    assert r.text == 'Bạn chạy npm install nhé.' and r.rejected is None and r.audio_ms == 1000
    assert m.kw['initial_prompt'] == 'npm install' and m.kw['language'] == 'vi'
    assert m.kw['beam_size'] == 5 and m.kw['condition_on_previous_text'] is False
    assert tuple(m.kw['temperature']) == (0.0,)


def test_stt_too_short_skips_model():
    m = FakeModel([seg('x')])
    r = Stt(CFG, model=m).transcribe_sync(np.zeros(1600, np.float32))
    assert r.rejected == 'too_short' and m.kw is None


# ---------- Whisper thật trên GPU ----------

PROMPT = ('Trợ lý lập trình. Từ hay gặp: README, npm install, node_modules, PATH, config, VS Code, handleSubmit, '
          'commit, push, branch, pull request, GitHub, Docker, container, crash, RAM, memory limit, API, JSON, '
          'parse, response, data.')


def norm(s):
    s = unicodedata.normalize('NFC', s.lower())
    s = re.sub(r'[^\w\s]|_', ' ', s)
    s = re.sub(r'\b2\s?gb\b', 'hai gigabyte', s)
    return s.split()


def wer(ref, hyp):
    import jiwer
    return jiwer.wer(' '.join(norm(ref)), ' '.join(norm(hyp)))


@pytest.fixture(scope='module')
def real_stt():
    if not has_gpu():
        pytest.skip('không có GPU')
    return Stt(SttConfig())


@pytest.mark.gpu
def test_gpu_clear_voices_wer(real_stt, manifest):
    """Giọng đọc chuẩn (Gemini 2.5 flash, tts-1-hd): WER trung bình ≤ 0,1, mỗi câu ≤ 1 s."""
    rows = [r for r in manifest if r['model'] in ('gemini-2.5-flash-preview-tts', 'tts-1-hd')]
    assert len(rows) >= 10
    ws = []
    for r in rows:
        res = real_stt.transcribe_sync(load16k(r['file']), PROMPT)
        assert res.rejected is None, (r['file'], res)
        assert res.stt_ms <= 1000, (r['file'], res.stt_ms)
        ws.append(wer(r['text'], res.text))
    assert sum(ws) / len(ws) <= 0.1, ws


@pytest.mark.gpu
def test_gpu_rejects_garbage_and_noise(real_stt):
    assert real_stt.transcribe_sync(load16k('tts-1__nova__s5.mp3'), PROMPT).rejected is not None
    noise = np.random.default_rng(0).normal(0, 0.03, 32000).astype(np.float32)
    assert real_stt.transcribe_sync(noise, PROMPT).rejected is not None


# ---------- nạp model không ra mạng (lỗi bản thật: GET huggingface.co lúc khởi động) ----------

def test_models_path_relative_to_repo_root():
    from server.voice.config import MAIN_ROOT
    assert SttConfig().models_path() == MAIN_ROOT / 'models'
    assert SttConfig(models_dir='/tmp/x').models_path().as_posix() == '/tmp/x'
    assert SttConfig().local_files_only is True


def test_missing_model_gives_clear_error_without_network(tmp_path, monkeypatch):
    import socket

    def no_net(*a, **k):
        raise AssertionError('không được kết nối mạng khi nạp model')
    monkeypatch.setattr(socket.socket, 'connect', no_net)
    from server.voice import stt as S
    cfg = SttConfig(models_dir=str(tmp_path / 'trong'), device='cpu', compute_type='int8')
    with pytest.raises(RuntimeError, match='server.voice.stt --download'):
        S.get_model(cfg)


def test_resolve_installed_model_offline(monkeypatch):
    """Bước làm lộ GET huggingface.co là download_model(); với local_files_only nó phải tìm thấy model trong models/
    mà không mở socket nào. Không cần GPU (không nạp model lên card)."""
    import socket
    from faster_whisper.utils import download_model
    cfg = SttConfig()
    if not (cfg.models_path() / 'models--mobiuslabsgmbh--faster-whisper-large-v3-turbo').exists():
        pytest.skip('máy này chưa có model trong models/')

    def no_net(*a, **k):
        raise AssertionError(f'kết nối mạng khi nạp model: {a!r}')
    monkeypatch.setattr(socket.socket, 'connect', no_net)
    monkeypatch.setattr(socket, 'create_connection', no_net)
    path = download_model(cfg.model, cache_dir=str(cfg.models_path()), local_files_only=True)
    assert (Path(path) / 'model.bin').exists()


# ---------- T5.45: buổi G2 giọng thật (W12 ảo giác, W17 thu hỏng) ----------

def _seg(text, lp=-0.28, ns=0.0, cr=1.2, end=1.6):
    return SegStat(text, 0.0, end, lp, ns, cr)


def test_g2_w12_youtube_outro_rejected():
    text = 'Hãy subscribe cho kênh La La School Để không bỏ lỡ những video hấp dẫn'
    assert judge([_seg(text)], 1600, SttConfig())[-1] == 'hallucination'


@pytest.mark.parametrize('text', ['Đừng quên bấm chuông thông báo nhé', 'Vietsub bởi nhóm dịch',
                                  'Subscribe cho kênh của mình nhé'])
def test_new_outro_phrases_rejected(text):
    assert judge([_seg(text, end=3.0)], 3000, SttConfig())[-1] == 'hallucination'


def test_impossible_speaking_rate_rejected_even_without_known_phrase():
    """Câu dài lạ (không nằm trong danh sách) bịa từ đoạn audio ngắn: >7 từ/giây là không thể."""
    text = 'Một hai ba bốn năm sáu bảy tám chín mười mười một mười hai'
    assert judge([_seg(text, end=1.6)], 1600, SttConfig())[-1] == 'hallucination'
    # câu đọc thật nhanh nhất của buổi G2: 13 từ trong 4,2 s (W08) vẫn được nhận
    real = 'Đừng chạy lệnh hồ tôi hay đọc rõ từng bước cần làm thêm nữa'
    assert judge([_seg(real, lp=-0.1, end=4.2)], 4192, SttConfig())[-1] is None


def test_hotwords_off_by_default_and_passed_when_enabled():
    seen = []

    class M:
        def transcribe(self, audio, **kw):
            seen.append(kw)
            return iter([SimpleNamespace(text='Giải thích commit và branch trong Git.', start=0.0, end=3.0,
                                         avg_logprob=-0.2, no_speech_prob=0.0, compression_ratio=1.1)]), None
    audio = np.zeros(16000 * 3, np.float32)
    Stt(SttConfig(), model=M()).transcribe_sync(audio, 'Git, commit, branch.')
    Stt(SttConfig(hotwords=True), model=M()).transcribe_sync(audio, 'Git, commit, branch.')
    assert 'hotwords' not in seen[0] and seen[1]['hotwords'] == 'Git, commit, branch.'
    assert seen[0]['initial_prompt'] == seen[1]['initial_prompt'] == 'Git, commit, branch.'
