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
    rc = main(['--speaker', 'tts', '--files-dir', str(files), '--tsv', str(tmp_path / 'set.tsv'),
               '--manifest', str(tmp_path / 'm.toml'), '--out', str(out), '--auto-next-s', '0'])
    assert rc == 0
    res = json.loads(out.read_text())
    assert res['speaker'] == 'tts' and res['audio_saved'] is False
    assert [r['id'] for r in res['rows']] == ['T0', 'T1', 'T2']
    assert all(r['hypothesis'] for r in res['rows'])
    assert res['summary']['overall']['wer'] <= 0.1
    assert not list(tmp_path.glob('**/*.wav')), 'không được lưu âm thanh khi không bật --save-audio'
