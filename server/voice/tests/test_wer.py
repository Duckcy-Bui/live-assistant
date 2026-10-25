import json

import pytest
from conftest import FIX, has_gpu

from server.voice.config import MAIN_ROOT
from server.voice.wer import (Item, Profile, align, load_profiles, load_tsv, misheard_terms, normalize, score,
                              score_row, summarize, tech_terms)

TSV = MAIN_ROOT / 'docs/spec/g2-wer-script.tsv'
MANIFEST = MAIN_ROOT / 'profiles/manifest.toml'


# ---------- chấm điểm (theo g2-owner-session.md mục 3) ----------

def test_normalize_rules():
    # NFC (chữ tổ hợp -> dựng sẵn), viết thường, bỏ dấu câu, gộp khoảng trắng, giữ dấu tiếng Việt
    decomposed = 'Mở  Terminal,\tđọc lỗi “Python”!'.replace('ở', 'ở')
    assert normalize(decomposed) == ['mở', 'terminal', 'đọc', 'lỗi', 'python']
    assert normalize('Tôi') != normalize('Toi')


def test_align_counts():
    sc = score('a b c d', 'a x c d e')
    assert (sc.n, sc.s, sc.d, sc.i) == (4, 1, 0, 1)
    sc = score('a b c', '')
    assert (sc.s, sc.d, sc.i, sc.wer) == (0, 3, 0, 1.0)
    sc = score('Bạn mở file README.', 'bạn mở file readme')
    assert sc.errors == 0


def test_align_ops_trace():
    sc = align(['một', 'hai', 'ba'], ['một', 'ba'])
    assert [o[0] for o in sc.ops] == ['ok', 'del', 'ok']


def test_summary_is_total_errors_over_total_words_not_mean():
    rows = [score_row(Item('A', 'p', 'một hai'), 'một', None),                       # 1/2 = 50%
            score_row(Item('B', 'q', 'a b c d e f g h'), 'a b c d e f g h', None)]   # 0/8
    s = summarize(rows)
    assert s['overall']['wer'] == pytest.approx(1 / 10)   # không phải (0,5 + 0) / 2
    assert s['by_profile']['p']['wer'] == 0.5 and s['by_profile']['q']['wer'] == 0.0


def test_summary_skips_and_misheard():
    prof = Profile('code', 'Code', 'Python, Git, pytest, FastAPI.')
    rows = [score_row(Item('W1', 'code', 'Sửa lỗi Python trong Git.'), 'sửa lỗi pai thon trong git', prof),
            {'id': 'W2', 'profile': 'code', 'reference': 'x', 'skipped': 'skip'}]
    s = summarize(rows)
    assert s['skipped'] == ['W2'] and s['overall']['sentences'] == 1
    assert s['misheard_terms'] == {'python': ['W1']}


def test_tech_terms_only_from_profile():
    terms = tech_terms('Trong Google Docs, mở file README.', ['Google Docs', 'Markdown', 'README'])
    assert terms == ['google docs', 'readme']  # 'trong', 'file' không phải mục trong hồ sơ
    assert misheard_terms('Trong Google Docs nhé', 'trong gu gồ đốc nhé', ['Google Docs']) == ['google docs']


# ---------- dữ liệu thật của buổi GĐ2 ----------

needs_spec = pytest.mark.skipif(not (TSV.exists() and MANIFEST.exists()), reason='chưa có TSV/manifest ở cây chính')


@needs_spec
def test_spec_tsv_and_manifest_consistent():
    items = load_tsv(TSV)
    profiles = load_profiles(MANIFEST)
    assert len(items) == 30 and len({i.id for i in items}) == 30
    assert {i.profile for i in items} <= set(profiles)
    for it in items:
        p = profiles[it.profile].initial_prompt
        assert p and it.reference not in p, 'câu chuẩn không được nằm trong initial_prompt'


# ---------- chạy trọn công cụ bằng file (GPU) ----------

@pytest.mark.gpu
def test_wer_session_with_files(tmp_path, manifest):
    if not has_gpu():
        pytest.skip('không có GPU')
    from server.voice.wer_session import main
    import shutil
    pick = [r for r in manifest if r['model'] == 'gemini-2.5-flash-preview-tts' and r['voice'] == 'Kore']
    files = tmp_path / 'audio'; files.mkdir()
    lines = ['id\tprofile\treference']
    for k, r in enumerate(pick[:3]):
        shutil.copy(FIX / r['file'], files / f'T{k}.mp3')
        lines.append(f'T{k}\tcode\t{r["text"]}')
    (tmp_path / 'set.tsv').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (tmp_path / 'm.toml').write_text('version = 1\n[profiles.code]\nname = "Code"\n'
                                     'initial_prompt = "README, npm install, PATH, VS Code, handleSubmit, commit."\n',
                                     encoding='utf-8')
    out = tmp_path / 'r.json'
    # Test kiểm luồng file, không kiểm cổng VRAM: chạy cả bộ thì các test GPU trước đã nạp Whisper trong cùng tiến
    # trình (cache _models), GPU còn < 2600 MiB dù không có ai khác (la-lead 16:19).
    rc = main(['--speaker', 'tts', '--files-dir', str(files), '--tsv', str(tmp_path / 'set.tsv'),
               '--manifest', str(tmp_path / 'm.toml'), '--out', str(out), '--auto-next-s', '0',
               '--min-free-mib', '0'])
    assert rc == 0
    res = json.loads(out.read_text())
    assert res['speaker'] == 'tts' and res['audio_saved'] is False
    assert [r['id'] for r in res['rows']] == ['T0', 'T1', 'T2']
    assert all(r['hypothesis'] for r in res['rows'])
    assert res['summary']['overall']['wer'] <= 0.1
    assert not list(tmp_path.glob('**/*.wav')), 'không được lưu âm thanh khi không bật --save-audio'


# ---------- T4.70: đúng các bước WER của g2-owner-session.md (offline: Whisper giả, phím giả) ----------

class _FakeStt:
    prompts: list = []

    def __init__(self, cfg):
        _FakeStt.prompts = []
        self.texts = {}

    def transcribe_sync(self, audio, prompt):
        from types import SimpleNamespace
        _FakeStt.prompts.append(prompt)
        n = len(_FakeStt.prompts)
        text = ['Mở terminal và đọc giúp tôi dòng lỗi.', 'Mở terminal và đọc giúp tôi dòng lỗi Python đang được chọn.',
                'Trong traceback này, tên hàm nào xuất hiện ở dòng cuối cùng?'][min(n - 1, 2)]
        return SimpleNamespace(text=text, audio_ms=len(audio) // 16, stt_ms=5, avg_logprob=-0.2, rejected=None)


class _ScriptKeys:
    """poll() trả lần lượt các phím đã định (None = không bấm)."""
    script: list = []

    def __init__(self):
        self.tty = True

    def poll(self, timeout=0.0):
        return _ScriptKeys.script.pop(0) if _ScriptKeys.script and timeout else None

    def close(self):
        pass


def _run_wer(tmp_path, monkeypatch, args, keys=(), free=6000):
    import server.voice.wer_session as W
    monkeypatch.setattr(W, 'Stt', _FakeStt)
    monkeypatch.setattr(W, 'Keys', _ScriptKeys)
    monkeypatch.setattr(W, 'gpu_free_mib', lambda: free)
    monkeypatch.setattr(W, 'capture_volume', lambda t: 'Volume: 0.50')
    _ScriptKeys.script = list(keys)
    out = tmp_path / 'r.json'
    rc = W.main(['--tsv', str(TSV), '--manifest', str(MANIFEST), '--out', str(out), '--auto-next-s', '0.01',
                 '--timeout-s', '5', *args])
    return rc, out


def test_wer_redo_keeps_previous_attempt_with_reason(tmp_path, monkeypatch, capsys):
    """Mục 2–3: đọc lại phải ghi lý do và giữ kết quả cũ; WER chỉ tính lượt cuối."""
    files = FIX / 'g2'
    rc, out = _run_wer(tmp_path, monkeypatch, ['--speaker', 'tts', '--files-dir', str(files), '--only', 'W01,W02'],
                       keys=['r', '1', None, None])
    assert rc == 0
    res = json.loads(out.read_text())
    w1, w2 = res['rows']
    assert [a['reason'] for a in w1['attempts']] == ['doc_vap'] and w1['attempts'][0]['wer'] > 0
    assert w1['wer'] == 0 and w1['redo'] == 1 and w2['attempts'] == []
    assert res['summary']['redo_total'] == 1 and res['summary']['overall']['sentences'] == 2
    assert res['config']['capture_volume'] is None                     # nguồn file: không đọc mức thu micro
    assert oct(out.stat().st_mode & 0o777) == '0o600'                 # bản chép: chỉ user này đọc được
    profiles = load_profiles(MANIFEST)
    items = {i.id: i for i in load_tsv(TSV)}
    assert _FakeStt.prompts == [profiles[items['W01'].profile].initial_prompt] * 2 + \
        [profiles[items['W02'].profile].initial_prompt]                # gợi ý theo hồ sơ của từng câu
    assert all(items[i].reference not in p for p in _FakeStt.prompts for i in ('W01', 'W02'))
    assert not list(tmp_path.glob('**/*.wav'))


def test_wer_hidden_result_mode_does_not_print_hypothesis(tmp_path, monkeypatch, capsys):
    rc, out = _run_wer(tmp_path, monkeypatch, ['--speaker', 'agent', '--files-dir', str(FIX / 'g2'), '--only', 'W02',
                                               '--show-result', 'no'])
    text = capsys.readouterr().out
    assert rc == 0 and 'Đã ghi.' in text
    body = text.split('=' * 60)[0]                                     # trước phần tổng kết cuối
    assert 'Nghe được' not in body and 'WER câu' not in body
    assert json.loads(out.read_text())['config']['show_result'] is False


def test_wer_owner_cannot_use_prerecorded_files(tmp_path, monkeypatch):
    rc, out = _run_wer(tmp_path, monkeypatch, ['--speaker', 'owner', '--files-dir', str(FIX / 'g2')])
    assert rc == 2 and not out.exists()


def test_wer_refuses_when_gpu_busy(tmp_path, monkeypatch, capsys):
    rc, out = _run_wer(tmp_path, monkeypatch, ['--speaker', 'tts', '--files-dir', str(FIX / 'g2'), '--only', 'W01'],
                       free=1500)
    assert rc == 3 and 'Dừng máy chủ Live Assistant' in capsys.readouterr().err and not out.exists()



# ---------- T5.45: thu hỏng (STT loại) thì mời đọc lại, giữ lượt cũ; WER như app; đóng pw-record ----------

class _RejectFirstStt(_FakeStt):
    def transcribe_sync(self, audio, prompt):
        from types import SimpleNamespace
        _FakeStt.prompts.append(prompt)
        if len(_FakeStt.prompts) == 1:
            return SimpleNamespace(text='Hãy subscribe cho kênh La La School', audio_ms=1600, stt_ms=5,
                                   avg_logprob=-0.28, rejected='hallucination')
        return SimpleNamespace(text='Mở terminal và đọc giúp tôi dòng lỗi Python đang được chọn.', audio_ms=4900,
                               stt_ms=5, avg_logprob=-0.2, rejected=None)


def test_wer_rejected_capture_asks_reread_and_keeps_attempt(tmp_path, monkeypatch, capsys):
    import server.voice.wer_session as W
    monkeypatch.setattr(W, 'Stt', _RejectFirstStt)
    monkeypatch.setattr(W, 'Keys', _ScriptKeys)
    monkeypatch.setattr(W, 'gpu_free_mib', lambda: 6000)
    monkeypatch.setattr(W, 'capture_volume', lambda t: None)
    _ScriptKeys.script = []
    out = tmp_path / 'r.json'
    assert W.main(['--tsv', str(TSV), '--manifest', str(MANIFEST), '--out', str(out), '--auto-next-s', '0.01',
                   '--speaker', 'tts', '--files-dir', str(FIX / 'g2'), '--only', 'W01']) == 0
    res = json.loads(out.read_text())
    row = res['rows'][0]
    assert row['wer'] == 0 and row['redo'] == 1 and row['rejected'] is None
    assert [a['reason'] for a in row['attempts']] == ['stt_tu_choi:hallucination']
    assert row['attempts'][0]['hypothesis'].startswith('Hãy subscribe')            # lượt hỏng vẫn được giữ
    assert res['summary']['overall_as_app']['sentences'] == 1 and res['summary']['rejected'] == []
    assert res['ended'] is not None and 'Chưa nghe rõ' in capsys.readouterr().out


def test_wer_summary_as_app_excludes_rejected_rows():
    from server.voice.wer import Item, score_row, summarize
    a = score_row(Item('A', 'code', 'một hai ba'), 'một hai ba', None)
    b = score_row(Item('B', 'code', 'bốn năm sáu'), 'Có.', None)
    b['rejected'] = 'low_confidence'
    kept = [r for r in (a, b) if not r.get('rejected')]
    assert summarize([a, b])['overall']['wer'] > 0 and summarize(kept)['overall']['wer'] == 0


def test_mic_close_kills_when_terminate_ignored(monkeypatch):
    import subprocess
    import time
    import server.voice.wer_session as W
    src = W.MicSource.__new__(W.MicSource)
    src.proc = subprocess.Popen(['bash', '-c', 'trap "" TERM; echo READY; exec sleep 30'], stdout=subprocess.PIPE)
    from select import select
    from server.voice.tests.wait_helpers import TEST_WAIT_S
    try:
        assert select([src.proc.stdout], [], [], TEST_WAIT_S)[0], 'shell fixture chưa cài trap'
        assert src.proc.stdout.readline() == b'READY\n'  # exec giữ PID/trạng thái bỏ TERM.
        t = time.monotonic()
        src.close()                                 # trước đây: TimeoutExpired và mất 'ended'
        assert src.proc.poll() is not None and time.monotonic() - t < 5
    finally:
        src.close()
        src.proc.stdout.close()


def test_wer_saves_ended_even_if_source_close_fails(tmp_path, monkeypatch):
    import server.voice.wer_session as W

    def boom(self):
        raise RuntimeError('đóng nguồn lỗi')
    monkeypatch.setattr(W.FileSource, 'close', boom)
    with pytest.raises(RuntimeError):
        _run_wer(tmp_path, monkeypatch, ['--speaker', 'tts', '--files-dir', str(FIX / 'g2'), '--only', 'W02'])
    res = json.loads((tmp_path / 'r.json').read_text())
    assert res['ended'] is not None and [r['id'] for r in res['rows']] == ['W02']
