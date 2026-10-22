"""GĐ3: quét ngưỡng VAD cho chế độ full-duplex từ trace xác suất (docs/spike/full-duplex-plan.md).

Đầu vào: JSONL do VoiceSession ghi khi bật [voice].vad_trace_path. Mỗi khối 32 ms có một dòng {t_ms, p, state, turn},
cộng các dòng mốc {t_ms, mark}. Trace không có audio và không có chữ.
Tuỳ chọn: file cue (mỗi dòng một t_ms Unix) = lúc trang bảo người đọc "nói chen ngay".

Với mỗi cặp (threshold_while_speaking, min_speech_ms_while_speaking), phát lại chuỗi xác suất qua đúng bộ máy
trạng thái của StreamingVad (replay) và đếm:
  - false_per_min: speech_start trong lúc trợ lý đang nói mà không có cue trong [cue, cue+window] (tự ngắt lời);
  - detected / cues, latency_ms (speech_start − cue).

Chạy: .venv/bin/python -m server.voice.spike.duplex_sweep TRACE.jsonl [--cues CUES.txt] [--json OUT]
"""
from __future__ import annotations

import argparse
import itertools
import json
from dataclasses import replace
from pathlib import Path

from server.voice.config import VadConfig
from server.voice.vad import CHUNK_MS, StreamingVad

THRESHOLDS = (0.5, 0.6, 0.7, 0.8, 0.9)
MIN_SPEECH = (200, 300, 400, 500)


def load_trace(path: Path) -> list[dict]:
    rows = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                d = json.loads(line)
                if 'p' in d:
                    rows.append(d)
    return rows


def load_cues(path: Path) -> list[tuple[float, str | None]]:
    """File cue: mỗi dòng `t_ms` hoặc `t_ms<TAB>mã câu` (cue_prompter từ T5.27)."""
    out = []
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        parts = line.split()
        if parts:
            out.append((float(parts[0]), parts[1] if len(parts) > 1 else None))
    return out


def replay(rows: list[dict], cfg: VadConfig) -> list[tuple[float, bool]]:
    """Trả [(t_ms, đang_nói)] cho mỗi speech_start khi phát lại trace với cfg."""
    v = StreamingVad(cfg, model=False)
    out = []
    for r in rows:
        speaking = r['state'] in ('thinking', 'speaking')
        v.set_speaking(speaking)
        ev = v.replay(r['p'])
        if ev and ev.kind == 'speech_start':
            out.append((r['t_ms'], speaking))
    return out


def evaluate(rows: list[dict], cues: list[float], cfg: VadConfig, window_ms: float = 1500) -> dict:
    starts = replay(rows, cfg)
    speak_ms = sum(CHUNK_MS for r in rows if r['state'] == 'speaking')
    hits, lat = set(), []
    false = 0
    for t, speaking in starts:
        cue = next((c for c in cues if c <= t <= c + window_ms), None)
        if cue is not None:
            if cue not in hits:
                hits.add(cue)
                lat.append(t - cue)
        elif speaking:
            false += 1
    lat.sort()
    return {'false_starts': false, 'speaking_min': round(speak_ms / 60000, 2),
            'false_per_min': round(false / (speak_ms / 60000), 3) if speak_ms else None,
            'cues': len(cues), 'detected': len(hits),
            'latency_ms_p50': round(lat[len(lat) // 2]) if lat else None, 'latency_ms_max': round(lat[-1]) if lat else None}


def sweep(rows, cues, base: VadConfig | None = None, window_ms: float = 1500) -> list[dict]:
    base = base or VadConfig()
    out = []
    for th, ms in itertools.product(THRESHOLDS, MIN_SPEECH):
        cfg = replace(base, threshold_while_speaking=th, min_speech_ms_while_speaking=ms,
                      end_silence_ms=base.end_silence_ms)
        out.append({'threshold_while_speaking': th, 'min_speech_ms_while_speaking': ms,
                    **evaluate(rows, cues, cfg, window_ms)})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('trace', type=Path)
    ap.add_argument('--cues', type=Path)
    ap.add_argument('--window-ms', type=float, default=1500)
    ap.add_argument('--json', type=Path)
    a = ap.parse_args(argv)
    rows = load_trace(a.trace)
    cues = [t for t, _ in load_cues(a.cues)] if a.cues else []
    res = sweep(rows, cues, window_ms=a.window_ms)
    print(f'{"th":>4} {"ms":>4} {"tự ngắt/phút":>13} {"bắt được":>9} {"p50 ms":>7} {"max ms":>7}')
    for r in res:
        print(f'{r["threshold_while_speaking"]:>4} {r["min_speech_ms_while_speaking"]:>4} {r["false_per_min"]!s:>13} '
              f'{r["detected"]:>4}/{r["cues"]:<4} {r["latency_ms_p50"]!s:>7} {r["latency_ms_max"]!s:>7}')
    if a.json:
        a.json.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
