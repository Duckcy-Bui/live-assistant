"""T5.71: so hai file WER bằng file giả (tests/fixtures/wer-compare, câu tự viết, không phải giọng ai)."""
import json

from server.voice.config import REPO_ROOT
from server.voice.spike import wer_compare as wc

FIX = REPO_ROOT / 'tests/fixtures/wer-compare'


def both():
    return wc.load(FIX / 'old.json'), wc.load(FIX / 'new.json')


def test_numbers_overall_profile_redo_volume():
    old, new = both()
    c = wc.compare(old, new, max_wps=7)
    a, b = c['old'], c['new']
    assert (a['overall']['words'], a['overall']['sub'] + a['overall']['del'] + a['overall']['ins']) == (34, 13)
    assert (b['overall']['words'], b['sentences'], b['skipped']) == (28, 4, ['X05'])
    assert c['wer_delta'] == round(b['overall']['wer'] - a['overall']['wer'], 4) < 0
    # mới: X04 bị STT loại -> WER như app bỏ câu đó
    assert b['rejected'] == ['X04'] and b['rejected_recorded'] is True
    assert b['overall_as_app']['words'] == 28 - 8
    # cũ: file bản cũ, rejected không đáng tin; X03 quá 7 từ/giây (ảo giác) được chỉ ra
    assert a['rejected_recorded'] is False and a['too_fast_ids'] == ['X03']
    assert a['overall_without_too_fast']['words'] == 34 - 7
    assert c['by_profile']['viet-tai-lieu']['new'] is None and c['by_profile']['code']['delta'] > 0
    assert b['redo'] == {'total': 3, 'auto_stt_rejected': 1, 'by_owner': 2, 'sentences_with_redo': 2,
                         'by_reason': {'doc_vap': 1, 'stt_tu_choi:hallucination': 1, 'doc_lai_giua_chung': 1}}
    assert (a['capture_volume']['volume'], a['capture_volume']['ok']) == (1.0, False)
    assert (b['capture_volume']['volume'], b['capture_volume']['ok']) == (0.5, True)
    assert c['same_script'] is True


def test_sentences_and_terms():
    c = wc.compare(*both(), max_wps=7)
    s = c['sentences']
    assert [r['id'] for r in s['better']] == ['X03', 'X01']          # cải thiện nhiều nhất trước
    assert [r['id'] for r in s['worse']] == ['X02', 'X04']
    assert s['only_old'] == ['X05'] and s['only_new'] == []
    assert c['terms']['fixed'] == ['git', 'heading'] and c['terms']['new'] == ['branch', 'commit']
    assert c['terms']['still'] == []


def test_output_has_only_numbers_and_ids_no_sentence_text(tmp_path, capsys):
    """Không in câu mẫu, chữ nghe được hay cặp từ sai (kể cả trong attempts), ở cả bản chữ lẫn JSON."""
    old, new = both()
    out_json = tmp_path / 'c.json'
    assert wc.main([str(FIX / 'old.json'), str(FIX / 'new.json'), '--json', str(out_json)]) == 0
    printed = capsys.readouterr().out
    dumped = out_json.read_text(encoding='utf-8')
    texts = [t for d in (old, new) for r in d['rows'] for t in (r.get('reference'), r.get('hypothesis')) if t]
    texts += [a['hypothesis'] for d in (old, new) for r in d['rows'] for a in r.get('attempts', []) if a.get('hypothesis')]
    trigrams = {' '.join(w[k:k + 3]) for t in texts for w in [t.split()] for k in range(len(w) - 2)}
    misheard = {'gịt', 'hát', 'đinh', 'bờ', 'ranh', 'mít', 'đăng', 'kênh'}   # chữ nghe sai trong file giả
    for blob in (printed, dumped):
        assert not [g for g in trigrams if g in blob], 'lộ câu'
        assert not [w for w in misheard if w in blob], 'lộ cặp từ sai'
    assert 'X03' in printed and 'WER tổng' in printed and 'KHÁC quy định 50%' in printed


def test_different_script_warns(tmp_path):
    old, new = both()
    new['tsv_sha256_16'] = 'khac'
    p_old, p_new = tmp_path / 'o.json', tmp_path / 'n.json'
    p_old.write_text(json.dumps(old, ensure_ascii=False))
    p_new.write_text(json.dumps(new, ensure_ascii=False))
    c = wc.compare(wc.load(p_old), wc.load(p_new))
    assert c['same_script'] is False and wc.text(c).startswith('CẢNH BÁO')
