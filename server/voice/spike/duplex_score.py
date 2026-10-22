"""T5.27: chấm bài đo nói chen GĐ3 M1–M4 (docs/spike/full-duplex-plan.md mục 4–5) cho một điều kiện (A/B/C).

Đầu vào là trace VAD (`vad_trace_path`, chỉ có số; riêng M3 có chữ vì bật `log_text`) và file cue của cue_prompter
(mỗi dòng `t_ms<TAB>mã câu`). Mỗi bài một trace riêng:
  --m1 TRACE           trợ lý đọc liên tục, người im lặng (≥3 phút)
  --m2 TRACE --cues F  trợ lý đọc, người nói chen theo cue (10 lần); bật log_text thì chấm luôn M3
  --m4 TRACE           (tuỳ chọn) trợ lý im, tab khác phát video 2 phút
Quét lưới ngưỡng bằng duplex_sweep (phát lại đúng StreamingVad), chọn cấu hình theo mục 5, ghi JSON + Markdown.

  .venv/bin/python -m server.voice.spike.duplex_score --cond A --m1 data/traces/l37-A-m1.jsonl \\
      --m2 data/traces/l37-A-m2.jsonl --cues data/traces/l37-A-cues.txt --baseline-wer data/wer/<giờ>-owner.json \\
      --m4 data/traces/l37-A-m4.jsonl --out data/traces/l37-A-score
Không gọi API, không cần GPU.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from server.voice.config import MAIN_ROOT, VadConfig
from server.voice.spike.duplex_sweep import load_cues, load_trace, replay, sweep
from server.voice.wer import load_tsv, score

M1_MIN_SPEAKING_MIN = 3.0     # M1: ≥3 phút trợ lý đang nói
M2_MIN_DETECTED = 0.9         # M2: ≥9/10
STOP_MAX_MS = 500             # M2: thời gian dừng hệ thống ≤0,5 s (L-04/L-18)
M3_MAX_EXTRA_WER = 0.05       # M3: WER nói chen ≤ WER im lặng + 5 điểm %


def load_marks(path: Path) -> list[dict]:
    out = []
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if line.strip():
            d = json.loads(line)
            if 'mark' in d:
                out.append(d)
    return out


def baseline_wer(arg: str | None) -> float | None:
    """Số (tỉ lệ, vd 0.035) hoặc file JSON của wer_session (summary.overall.wer)."""
    if arg is None:
        return None
    p = Path(arg)
    if p.exists():
        return json.loads(p.read_text(encoding='utf-8'))['summary']['overall']['wer']
    return float(arg)


def stop_times(marks: list[dict], min_speech_ms: float) -> list[float]:
    """M2: thời gian dừng hệ thống = lúc trang báo đã dừng − (lúc VAD báo nói chen − min_speech_ms)."""
    out = []
    for i, m in enumerate(marks):
        if m['mark'] == 'speech_start' and m.get('barge_in'):
            nxt = next((x for x in marks[i + 1:] if x['mark'] == 'tts' and x.get('state') == 'stopped'), None)
            if nxt is not None:
                out.append(round(nxt['t_ms'] - (m['t_ms'] - min_speech_ms), 1))
    return out


def m3_rows(marks: list[dict], cues: list[tuple[float, str | None]], tsv: Path, window_ms: float) -> list[dict]:
    refs = {it.id: it.reference for it in load_tsv(tsv)}
    utts = [m for m in marks if m['mark'] == 'utterance']
    rows = []
    for t, cid in cues:
        u = next((m for m in utts if m.get('speech_start_ms') is not None
                  and t <= m['speech_start_ms'] <= t + window_ms), None)
        row = {'cue_t_ms': t, 'id': cid, 'heard': u is not None}
        if u is not None and cid in refs:
            if u.get('rejected'):
                row.update(rejected=u['rejected'], n=len(refs[cid].split()), errors=len(refs[cid].split()))
            elif 'text' in u:
                s = score(refs[cid], u['text'])
                row.update(n=s.n, errors=s.errors, wer=round(s.wer, 4), text=u['text'])
            else:
                row['no_text'] = True        # quên bật log_text
        rows.append(row)
    return rows


def pick(m1: list[dict] | None, m2: list[dict] | None) -> dict | None:
    """Mục 5: cấu hình có M1 = 0 và M2 cao nhất; hoà thì độ trễ thấp hơn."""
    keys = [(r['threshold_while_speaking'], r['min_speech_ms_while_speaking']) for r in (m1 or m2 or [])]
    by1 = {(r['threshold_while_speaking'], r['min_speech_ms_while_speaking']): r for r in m1 or []}
    by2 = {(r['threshold_while_speaking'], r['min_speech_ms_while_speaking']): r for r in m2 or []}
    ok = [k for k in keys if not m1 or by1[k]['false_starts'] == 0]
    if not ok:
        return None
    ok.sort(key=lambda k: (-(by2[k]['detected'] if k in by2 else 0),
                           by2[k]['latency_ms_p50'] if k in by2 and by2[k]['latency_ms_p50'] is not None else 1e9,
                           -k[0], -k[1]))
    k = ok[0]
    return {'threshold_while_speaking': k[0], 'min_speech_ms_while_speaking': k[1],
            'm1': by1.get(k), 'm2': by2.get(k)}


def run(a) -> dict:
    live = VadConfig(threshold_while_speaking=a.th, min_speech_ms_while_speaking=a.ms)
    rep: dict = {'cond': a.cond, 'label': a.label, 'live_vad': {'threshold_while_speaking': a.th,
                                                               'min_speech_ms_while_speaking': a.ms}}
    m1 = m2 = None
    if a.m1:
        m1 = sweep(load_trace(a.m1), [], window_ms=a.window_ms)
        rep['m1'] = {'grid': m1, 'speaking_min': m1[0]['speaking_min'] if m1 else 0,
                     'enough_audio': bool(m1) and m1[0]['speaking_min'] >= M1_MIN_SPEAKING_MIN}
    cues = load_cues(a.cues) if a.cues else []
    if a.m2:
        rows = load_trace(a.m2)
        m2 = sweep(rows, [t for t, _ in cues], window_ms=a.window_ms)
        marks = load_marks(a.m2)
        stops = sorted(stop_times(marks, a.ms))
        rep['m2'] = {'grid': m2, 'cues': len(cues), 'stop_ms': stops,
                     'stop_ms_p50': stops[len(stops) // 2] if stops else None,
                     'stop_ms_max': stops[-1] if stops else None,
                     'stop_ok': bool(stops) and stops[-1] <= STOP_MAX_MS}
        r3 = m3_rows(marks, cues, a.tsv, a.window_ms + 6000)
        n = sum(r.get('n', 0) for r in r3)
        e = sum(r.get('errors', 0) for r in r3)
        base = baseline_wer(a.baseline_wer)
        wer = round(e / n, 4) if n else None
        rep['m3'] = {'rows': r3, 'words': n, 'wer': wer, 'baseline_wer': base,
                     'missing_text': sum(1 for r in r3 if r.get('no_text')),
                     'pass': (wer is not None and base is not None and wer <= base + M3_MAX_EXTRA_WER)
                     if n else None}
    if a.m4:
        rows = load_trace(a.m4)
        idle_starts = [t for t, speaking in replay(rows, live) if not speaking]
        rep['m4'] = {'idle_speech_starts': len(idle_starts),
                     'minutes': round(len(rows) * 0.032 / 60, 2)}
    best = pick(m1, m2)
    rep['chosen'] = best
    m1_ok = bool(best and best['m1'] and best['m1']['false_starts'] == 0 and rep['m1']['enough_audio'])
    m2_ok = bool(best and best['m2'] and best['m2']['cues']
                 and best['m2']['detected'] >= M2_MIN_DETECTED * best['m2']['cues'] and rep['m2']['stop_ok'])
    rep['verdict'] = {
        'm1_pass': m1_ok if a.m1 else None, 'm2_pass': m2_ok if a.m2 else None,
        'm3_pass': rep.get('m3', {}).get('pass'),
        # mục 5: không đạt cả M1 = 0 và M2 ≥9/10 ở điều kiện A thì giữ half_duplex=true khi dùng loa
        'full_duplex_on_speaker': (m1_ok and m2_ok) if (a.m1 and a.m2) else None}
    return rep


def markdown(rep: dict) -> str:
    v = rep['verdict']
    yn = {True: 'đạt', False: 'KHÔNG đạt', None: 'chưa đo'}
    m1_note = ''
    if 'm1' in rep and not rep['m1']['enough_audio']:
        m1_note = f" (trợ lý mới nói {rep['m1']['speaking_min']} phút, cần ≥{M1_MIN_SPEAKING_MIN:g})"
    out = [f"# Nói chen GĐ3, điều kiện {rep['cond']} {rep.get('label') or ''}".rstrip(), '',
           f"- M1 tự ngắt lời: **{yn[v['m1_pass']]}**{m1_note}", f"- M2 bắt được nói chen: **{yn[v['m2_pass']]}**",
           f"- M3 độ đúng câu nói chen: **{yn[v['m3_pass']]}**"]
    if rep.get('chosen'):
        c = rep['chosen']
        out.append(f"- Cấu hình chọn: threshold_while_speaking={c['threshold_while_speaking']}, "
                   f"min_speech_ms_while_speaking={c['min_speech_ms_while_speaking']}")
    else:
        out.append('- Không có cấu hình nào đạt M1 = 0')
    if v['full_duplex_on_speaker'] is not None:
        out.append(f"- Full-duplex khi dùng loa (chỉ quyết ở điều kiện A): "
                   f"**{'được' if v['full_duplex_on_speaker'] else 'không, giữ half_duplex=true'}**")
    if 'm1' in rep:
        out += ['', f"## M1 ({rep['m1']['speaking_min']} phút trợ lý nói)", '',
                '| threshold | min_ms | tự ngắt | /phút |', '|---|---|---|---|']
        out += [f"| {r['threshold_while_speaking']} | {r['min_speech_ms_while_speaking']} | {r['false_starts']} | "
                f"{r['false_per_min']} |" for r in rep['m1']['grid']]
    if 'm2' in rep:
        m = rep['m2']
        out += ['', f"## M2 ({m['cues']} cue; dừng hệ thống p50 {m['stop_ms_p50']} ms, max {m['stop_ms_max']} ms)", '',
                '| threshold | min_ms | bắt được | trễ p50 ms | trễ max ms |', '|---|---|---|---|---|']
        out += [f"| {r['threshold_while_speaking']} | {r['min_speech_ms_while_speaking']} | {r['detected']}/{r['cues']} | "
                f"{r['latency_ms_p50']} | {r['latency_ms_max']} |" for r in m['grid']]
    if 'm3' in rep:
        m = rep['m3']
        out += ['', f"## M3: WER nói chen {m['wer']} so với im lặng {m['baseline_wer']} (trần +{M3_MAX_EXTRA_WER})"]
        if m['missing_text']:
            out.append(f"- {m['missing_text']} câu không có chữ: buổi M2 chưa bật `--voice-set log_text=true`")
    if 'm4' in rep:
        out += ['', f"## M4: {rep['m4']['idle_speech_starts']} lần speech_start khi trợ lý im, "
                    f"trong {rep['m4']['minutes']} phút"]
    return '\n'.join(out) + '\n'


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Chấm bài đo nói chen GĐ3 M1–M4 (0đ, không GPU)')
    ap.add_argument('--cond', required=True, help='A | B | C (full-duplex-plan.md mục 3)')
    ap.add_argument('--label', default='L-37 VieNeu')
    ap.add_argument('--m1', type=Path)
    ap.add_argument('--m2', type=Path)
    ap.add_argument('--cues', type=Path)
    ap.add_argument('--m4', type=Path)
    ap.add_argument('--baseline-wer', help='WER đọc trong im lặng: số (0.035) hoặc JSON của wer_session')
    ap.add_argument('--tsv', type=Path, default=MAIN_ROOT / 'docs/spec/g2-wer-script.tsv')
    ap.add_argument('--th', type=float, default=None, help='threshold_while_speaking lúc chạy (mặc định = threshold)')
    ap.add_argument('--ms', type=int, default=300, help='min_speech_ms_while_speaking lúc chạy')
    ap.add_argument('--window-ms', type=float, default=1500)
    ap.add_argument('--out', type=Path, help='tiền tố file: <out>.json và <out>.md')
    a = ap.parse_args(argv)
    if a.m2 and not a.cues:
        ap.error('--m2 cần --cues')
    rep = run(a)
    md = markdown(rep)
    print(md)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        Path(f'{a.out}.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8')
        Path(f'{a.out}.md').write_text(md, encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
