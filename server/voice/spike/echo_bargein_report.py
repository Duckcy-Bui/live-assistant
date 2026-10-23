"""T1.1 (la-lead 18:45): đếm nói chen GIẢ do tiếng loa vọng vào micro, từ log phiên có sẵn sau buổi G2 bù. Offline, 0đ.

Nguồn: trace voice (`[voice].vad_trace_path`, chỉ số liệu, không audio), các mốc `mark`:
- `tts` start/end/stopped (trang báo câu nào đang ra loa) → khoảng loa đang phát;
- `speech_start` {barge_in, turn} → VAD bắt đầu nghe thấy tiếng;
- `utterance` {turn, rejected} → kết quả STT của đoạn đó (rejected khác null = không thành câu hỏi);
- `half_duplex` {on} → đổi loa (on=true) / tai nghe (on=false) giữa phiên;
- `session_start` {half_duplex} → phiên mới (nối lại thì số lượt đếm lại từ 1) và chế độ lúc đầu phiên.
Tuỳ chọn: turn log (`data/logs/turns-*.jsonl`) để đếm câu trả lời bị ngắt theo lý do.

Một `speech_start` lúc loa đang phát (hoặc barge_in=true), hoặc trong đuôi vọng (≤ echo_tail_ms sau khi câu dừng), là
"nói chen giả" nếu đoạn đó không thành câu của người: STT từ chối (rejected) hoặc không có mốc utterance nào. Đây là
ước lượng từ log, không nghe lại: không ghi âm, không đọc chữ. Trường `text` (chỉ có khi bật log_text) bị bỏ qua, không
bao giờ in ra.

    .venv/bin/python -m server.voice.spike.echo_bargein_report data/traces/<buổi>.jsonl [--turns data/logs/turns-….jsonl]
        [--mode-mac-dinh loa|tai_nghe] [--echo-tail-ms 300] [--json]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

MODES = ('loa', 'tai_nghe', 'chua_ro')


def load_marks(path: Path) -> list[dict]:
    """Chỉ giữ dòng có `mark` (bỏ dòng xác suất 32 ms) và bỏ hẳn trường `text`."""
    out = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict) and 'mark' in d and isinstance(d.get('t_ms'), (int, float)):
                d.pop('text', None)
                out.append(d)
    out.sort(key=lambda d: d['t_ms'])
    return out


def classify(marks: list[dict], *, default_mode: str = 'chua_ro', echo_tail_ms: float = 300.0) -> dict:
    """Đếm theo chế độ (loa / tai nghe). Trả dict số, không chứa chữ."""
    mode = default_mode
    playing: dict[tuple, float] = {}          # (turn, seg) → t_ms start, câu đang ra loa
    last_stop = None                          # t_ms câu cuối dừng/hết
    # Thời gian loa phát (review la-qa R4): HỢP các khoảng đang có câu ra loa (câu chồng nhau không cộng hai lần), cắt
    # đúng tại mốc đổi chế độ. Khoảng chưa có end/stopped (mất kết nối, hết trace) không tính: bỏ cả đoạn đang mở.
    play_ms = Counter()                       # đã chốt
    run_ms = Counter()                        # đoạn đang phát liên tục, chốt khi không còn câu nào ra loa
    last_t = None
    starts: list[dict] = []
    utts: dict = {}                           # (phiên, turn) → rejected
    phien = None                              # khoá phiên hiện tại (None: trước mốc session_start đầu tiên)
    so_moc = 0
    for m in marks:
        k, t = m['mark'], m['t_ms']
        if playing and last_t is not None:
            run_ms[mode] += t - last_t
        last_t = t
        if k == 'session_start':
            # khoá phiên = session_id của app (lead 22:15); trace cũ không có thì dùng số thứ tự mốc
            so_moc += 1
            phien = m['session_id'] if isinstance(m.get('session_id'), str) else f'#{so_moc}'
            mode = 'loa' if m.get('half_duplex') else 'tai_nghe'
            playing.clear()
            run_ms.clear()
            last_stop = None
        elif k == 'half_duplex':
            mode = 'loa' if m.get('on') else 'tai_nghe'
        elif k == 'tts':
            key = (m.get('turn'), m.get('seg'))
            if m.get('state') == 'start':
                playing[key] = t
            elif m.get('state') in ('end', 'stopped'):
                playing.pop(key, None)
                if not playing:
                    play_ms.update(run_ms)
                    run_ms.clear()
                last_stop = t
        elif k == 'speech_start':
            # Chỉ tính "lúc phát" khi trang đã báo có câu đang ra loa (tts start chưa end/stopped). barge_in=true cũng
            # có khi voice ở state thinking (chưa có tiếng), lúc đó không thể là tiếng loa vọng (review la-qa).
            if playing:
                ctx = 'dang_phat'
            elif last_stop is not None and t - last_stop <= echo_tail_ms:
                ctx = 'duoi_vong'
            else:
                ctx = 'im'
            starts.append({'key': (phien, m.get('turn')), 'ctx': ctx, 'mode': mode, 'barge_in': m.get('barge_in') is True})
        elif k == 'utterance':
            utts.setdefault((phien, m.get('turn')), m.get('rejected'))
    res = {md: {'speech_start': 0, 'dang_phat': 0, 'duoi_vong': 0, 'im': 0, 'barge_in_mark': 0,
                'gia_dang_phat': 0, 'that_dang_phat': 0, 'gia_duoi_vong': 0, 'that_duoi_vong': 0,
                'ly_do_gia': Counter(), 'loa_phat_s': round(play_ms[md] / 1000, 1)} for md in MODES}
    for s in starts:
        r = res[s['mode']]
        r['speech_start'] += 1
        r[s['ctx']] += 1
        r['barge_in_mark'] += s['barge_in']
        if s['ctx'] == 'im':
            continue
        if s['key'] in utts and utts[s['key']] is None:
            r[f"that_{s['ctx']}"] += 1
        else:
            r[f"gia_{s['ctx']}"] += 1
            r['ly_do_gia'][str(utts[s['key']]) if s['key'] in utts else 'khong_co_utterance'] += 1
    for r in res.values():
        nghi = r['dang_phat'] + r['duoi_vong']
        gia = r['gia_dang_phat'] + r['gia_duoi_vong']
        r['ti_le_gia'] = round(gia / nghi, 3) if nghi else None
        r['gia_moi_phut_loa'] = round(gia / (r['loa_phat_s'] / 60), 2) if r['loa_phat_s'] else None
        r['ly_do_gia'] = dict(sorted(r['ly_do_gia'].items()))
    out = {md: r for md, r in res.items() if r['speech_start'] or r['loa_phat_s']}
    return out


def dem_phien(marks: list[dict]) -> int:
    """Số mốc session_start (0 với trace cũ chưa có mốc này)."""
    return sum(1 for m in marks if m['mark'] == 'session_start')


def turn_interrupts(path: Path) -> dict:
    """Từ turn log: số câu trả lời xong / bị ngắt theo `reason` (không có chữ trong turn log)."""
    done, why = 0, Counter()
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if not isinstance(d, dict) or d.get('type') != 'assistant_done':
                continue
            done += 1
            if d.get('interrupted'):
                why[str(d.get('reason'))] += 1
    return {'assistant_done': done, 'bi_ngat': sum(why.values()), 'ly_do': dict(sorted(why.items()))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('trace', type=Path, nargs='+')
    ap.add_argument('--turns', type=Path, nargs='*', default=[])
    ap.add_argument('--mode-mac-dinh', choices=MODES, default='chua_ro',
                    help='chế độ trước mốc half_duplex đầu tiên (mặc định chưa rõ)')
    ap.add_argument('--echo-tail-ms', type=float, default=300.0)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    marks = sorted((m for p in a.trace for m in load_marks(p)), key=lambda d: d['t_ms'])
    out = {'theo_che_do': classify(marks, default_mode=a.mode_mac_dinh, echo_tail_ms=a.echo_tail_ms),
           'so_phien': dem_phien(marks), 'echo_tail_ms': a.echo_tail_ms}
    if a.turns:
        tot = Counter()
        why = Counter()
        for p in a.turns:
            t = turn_interrupts(p)
            tot['assistant_done'] += t['assistant_done']
            tot['bi_ngat'] += t['bi_ngat']
            why.update(t['ly_do'])
        out['turn_log'] = {**tot, 'ly_do': dict(sorted(why.items()))}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    for md, r in out['theo_che_do'].items():
        print(f"{md}: loa phát {r['loa_phat_s']} s; speech_start {r['speech_start']} (lúc phát {r['dang_phat']}, "
              f"đuôi vọng {r['duoi_vong']}, lúc im {r['im']}); giả {r['gia_dang_phat'] + r['gia_duoi_vong']} "
              f"/ thật {r['that_dang_phat'] + r['that_duoi_vong']}; tỉ lệ giả {r['ti_le_gia']}; "
              f"giả mỗi phút loa {r['gia_moi_phut_loa']}; lý do {r['ly_do_gia']}")
    print(f"số phiên (mốc session_start): {out['so_phien']}")
    if 'turn_log' in out:
        print(f"turn log: {out['turn_log']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
