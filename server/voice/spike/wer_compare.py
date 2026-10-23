"""T5.71: so hai file kết quả WER (wer_session, vd giọng chủ dự án: lần cũ và lần đọc lại).

CHỈ IN SỐ VÀ MÃ CÂU: không in câu mẫu, chữ Whisper nghe được hay cặp từ sai (bản ghi giọng chủ dự án chỉ ở
data/wer, 0600). Ngoại lệ duy nhất là tên từ kỹ thuật bị nghe sai, vốn lấy từ danh sách từ của hồ sơ.
Tính lại mọi số từ `rows` (không tin `summary`, vì file cũ thiếu overall_as_app/rejected).

  .venv/bin/python -m server.voice.spike.wer_compare data/wer/20261023-111832-owner.json data/wer/<mới>-owner.json
  ... [--json /tmp/x.json]   # thêm bản JSON (cũng chỉ có số và mã câu)
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from server.voice.config import SttConfig
from server.voice.mic_level import EXPECTED, TOLERANCE, parse_wpctl
from server.voice.stt import _norm
from server.voice.wer import summarize

AUTO_PREFIX = 'stt_tu_choi:'     # T5.45: lượt STT loại, wer_session tự mời đọc lại


def _errs(r: dict) -> int:
    return r['s'] + r['d'] + r['i']


def _rate(r: dict) -> float | None:
    """Từ/giây của chữ Whisper nghe được (như luật max_words_per_s của judge)."""
    if not r.get('audio_ms'):
        return None
    return len(_norm(r.get('hypothesis') or '').split()) / (r['audio_ms'] / 1000)


def load(path: Path) -> dict:
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(d, dict) or not isinstance(d.get('rows'), list):
        raise SystemExit(f'{path}: không phải file kết quả wer_session')
    return d


def describe(d: dict, max_wps: float) -> dict:
    """Số của một file. `rejected_recorded`: file có ghi kết quả judge (bản wer_session từ T5.45) hay không."""
    rows = d['rows']
    scored = [r for r in rows if not r.get('skipped')]
    rejected = [r['id'] for r in scored if r.get('rejected')]
    # File cũ (trước T5.45) không có attempts kèm lý do stt_tu_choi và rejected luôn null: ước lượng câu app sẽ loại
    # bằng luật tốc độ nói (> max_words_per_s là ảo giác, T5.45/T5.53). Chỉ để đối chiếu, không thay judge.
    fast = [r['id'] for r in scored if (_rate(r) or 0) > max_wps]
    reasons: Counter = Counter()
    for r in rows:
        for a in r.get('attempts') or []:
            reasons[a.get('reason') or 'khong_ro'] += 1
    auto = sum(v for k, v in reasons.items() if k.startswith(AUTO_PREFIX))
    vol_raw = (d.get('config') or {}).get('capture_volume')
    vol, muted = parse_wpctl(vol_raw)
    s_all = summarize(rows)
    s_app = summarize([r for r in rows if not r.get('rejected')])
    s_est = summarize([r for r in rows if not r.get('rejected') and r.get('id') not in fast])
    return {
        'started': d.get('started'), 'ended': d.get('ended'), 'speaker': d.get('speaker'),
        'voice_commit': d.get('voice_commit'), 'source': d.get('source'),
        'tsv_sha256_16': d.get('tsv_sha256_16'), 'manifest_sha256_16': d.get('manifest_sha256_16'),
        'model': (d.get('config') or {}).get('model'),
        'capture_volume': {'raw': vol_raw, 'volume': vol, 'muted': muted, 'expected': EXPECTED,
                           'ok': None if vol is None else abs(vol - EXPECTED) <= TOLERANCE and not muted},
        'sentences': len(scored), 'skipped': s_all['skipped'],
        'overall': s_all['overall'], 'overall_as_app': s_app['overall'],
        'overall_without_too_fast': s_est['overall'],      # bỏ thêm câu quá max_words_per_s (ước lượng cho file cũ)
        'by_profile': s_all['by_profile'],
        # Có kết quả judge khi: có câu mang rejected, hoặc file từ T5.45 (luôn có summary.overall_as_app). Không có cả
        # hai thì không biết (rejected null có thể chỉ là bản cũ không ghi).
        'rejected_recorded': bool(rejected) or 'overall_as_app' in (d.get('summary') or {}),
        'rejected': rejected, 'too_fast_ids': fast,
        'redo': {'total': sum(reasons.values()), 'auto_stt_rejected': auto, 'by_owner': sum(reasons.values()) - auto,
                 'sentences_with_redo': sum(1 for r in rows if r.get('attempts')), 'by_reason': dict(reasons)},
        'misheard_terms': s_all['misheard_terms'],
    }


def compare(old: dict, new: dict, max_wps: float | None = None) -> dict:
    max_wps = max_wps if max_wps is not None else SttConfig().max_words_per_s
    a, b = describe(old, max_wps), describe(new, max_wps)
    ra = {r['id']: r for r in old['rows'] if not r.get('skipped')}
    rb = {r['id']: r for r in new['rows'] if not r.get('skipped')}
    better, worse, same = [], [], []
    for i in [x for x in ra if x in rb]:
        x, y = ra[i], rb[i]
        row = {'id': i, 'profile': y.get('profile'), 'errors_old': _errs(x), 'errors_new': _errs(y), 'words': y['n'],
               'wer_old': x['wer'], 'wer_new': y['wer']}
        (better if row['errors_new'] < row['errors_old'] else worse if row['errors_new'] > row['errors_old']
         else same).append(row)
    better.sort(key=lambda r: r['errors_new'] - r['errors_old'])
    worse.sort(key=lambda r: r['errors_old'] - r['errors_new'])
    ta, tb = a['misheard_terms'], b['misheard_terms']
    terms = {t: {'old': ta.get(t, []), 'new': tb.get(t, [])} for t in sorted(set(ta) | set(tb))}
    profiles = sorted(set(a['by_profile']) | set(b['by_profile']))

    def delta(x, y):
        return None if x is None or y is None else round(y - x, 4)
    return {
        'same_script': a['tsv_sha256_16'] == b['tsv_sha256_16'] and a['manifest_sha256_16'] == b['manifest_sha256_16'],
        'max_words_per_s': max_wps, 'old': a, 'new': b,
        'wer_delta': delta(a['overall']['wer'], b['overall']['wer']),
        'wer_as_app_delta': delta(a['overall_as_app']['wer'], b['overall_as_app']['wer']),
        'by_profile': {p: {'old': a['by_profile'].get(p, {}).get('wer'), 'new': b['by_profile'].get(p, {}).get('wer'),
                           'delta': delta(a['by_profile'].get(p, {}).get('wer'), b['by_profile'].get(p, {}).get('wer'))}
                       for p in profiles},
        'sentences': {'better': better, 'worse': worse, 'same': len(same),
                      'only_old': sorted(set(ra) - set(rb)), 'only_new': sorted(set(rb) - set(ra))},
        'terms': {'fixed': [t for t, v in terms.items() if v['old'] and not v['new']],
                  'new': [t for t, v in terms.items() if v['new'] and not v['old']],
                  'still': [t for t, v in terms.items() if v['old'] and v['new']], 'detail': terms},
    }


def _pct(x) -> str:
    return '—' if x is None else f'{x:.1%}'


def _pp(x) -> str:
    return '—' if x is None else f'{x * 100:+.1f} điểm'


def text(c: dict) -> str:
    a, b = c['old'], c['new']
    out = []
    if not c['same_script']:
        out.append('CẢNH BÁO: hai lần đọc khác bộ câu (tsv/manifest khác sha), số so sánh chỉ để tham khảo.')
    for name, x in (('Cũ', a), ('Mới', b)):
        v = x['capture_volume']
        vol = ('không đọc được' if v['volume'] is None else
               f"{v['volume']:.0%}" + (' (tắt tiếng)' if v['muted'] else '')
               + ('' if v['ok'] else f" — KHÁC quy định {v['expected']:.0%}"))
        out.append(f"{name}: {x['started']} · {x['sentences']} câu · mức thu {vol} · commit {x['voice_commit']}"
                   + ('' if x['ended'] else ' · buổi không kết thúc sạch (ended=null)'))
    o, n = a['overall'], b['overall']
    out.append(f"WER tổng: {_pct(o['wer'])} → {_pct(n['wer'])} ({_pp(c['wer_delta'])}); "
               f"lỗi {o['sub'] + o['del'] + o['ins']}/{o['words']} → {n['sub'] + n['del'] + n['ins']}/{n['words']} từ")
    out.append(f"WER như app (bỏ câu STT loại): {_pct(a['overall_as_app']['wer'])} → "
               f"{_pct(b['overall_as_app']['wer'])} ({_pp(c['wer_as_app_delta'])})")
    for name, x in (('cũ', a), ('mới', b)):
        rj = ', '.join(x['rejected']) or 'không'
        note = '' if x['rejected_recorded'] else ' (file bản cũ không ghi kết quả judge)'
        fast = ', '.join(x['too_fast_ids'])
        out.append(f"  STT loại ({name}): {rj}{note}"
                   + (f"; quá {c['max_words_per_s']:g} từ/giây: {fast} (bỏ thêm các câu này: "
                      f"{_pct(x['overall_without_too_fast']['wer'])})" if fast else ''))
        if x['skipped']:
            out.append(f"  Bỏ qua ({name}): {', '.join(x['skipped'])}")
    out.append('Theo hồ sơ:')
    for p, v in c['by_profile'].items():
        out.append(f"  {p:16} {_pct(v['old'])} → {_pct(v['new'])} ({_pp(v['delta'])})")
    for name, x in (('cũ', a), ('mới', b)):
        r = x['redo']
        out.append(f"Đọc lại ({name}): {r['total']} lượt ở {r['sentences_with_redo']} câu; tự mời (STT loại) "
                   f"{r['auto_stt_rejected']}, người đọc chọn {r['by_owner']}"
                   + (f" — {json.dumps(r['by_reason'], ensure_ascii=False)}" if r['by_reason'] else ''))
    t = c['terms']
    out.append(f"Từ kỹ thuật nghe sai: hết sai {t['fixed'] or '—'}; vẫn sai {t['still'] or '—'}; sai mới {t['new'] or '—'}")
    for term, v in t['detail'].items():
        out.append(f"  {term}: {', '.join(v['old']) or '—'} → {', '.join(v['new']) or '—'}")
    s = c['sentences']
    def line(r):
        return f"{r['id']} ({r['profile']}) {r['errors_old']}→{r['errors_new']}/{r['words']} từ"
    out.append(f"Câu tốt lên ({len(s['better'])}): " + ('; '.join(map(line, s['better'])) or '—'))
    out.append(f"Câu xấu đi ({len(s['worse'])}): " + ('; '.join(map(line, s['worse'])) or '—'))
    out.append(f"Không đổi: {s['same']} câu"
               + (f"; chỉ có ở lần cũ: {', '.join(s['only_old'])}" if s['only_old'] else '')
               + (f"; chỉ có ở lần mới: {', '.join(s['only_new'])}" if s['only_new'] else ''))
    return '\n'.join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='So hai file WER (chỉ in số và mã câu)')
    ap.add_argument('old', type=Path)
    ap.add_argument('new', type=Path)
    ap.add_argument('--json', type=Path, help='ghi thêm bản JSON (chỉ số và mã câu)')
    a = ap.parse_args(argv)
    c = compare(load(a.old), load(a.new))
    print(text(c))
    if a.json:
        a.json.write_text(json.dumps(c, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
