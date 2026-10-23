"""T5.53: phân bố số từ/giây của câu THẬT để kiểm luật `max_words_per_s` (T5.45: >7 từ/giây là ảo giác).

Chỉ in SỐ (không in chữ nghe được). Từ đếm như `judge()`: sau `_norm` (NFC, viết thường, bỏ dấu câu), tách khoảng trắng.
Nguồn:
  - wer:      data/wer/*.json, câu không bị judge loại; audio_ms = đoạn VAD đưa Whisper (gồm im lặng cuối), giống app.
  - bench:    bench/results/*.json, cột results[].stt (chữ Whisper nghe câu hỏi fixture) / audio_ms của file câu hỏi.
  - fixture:  chữ chuẩn / thời lượng file audio của tests/fixtures/tts/{g2,g2-vieneu,g2-questions} (không có im lặng
              thêm như VAD, nên là trường hợp KHẮT KHE hơn app).

  .venv/bin/python -m server.voice.spike.speech_rate [--threshold 7]
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from pathlib import Path

from server.voice.config import MAIN_ROOT, REPO_ROOT, SttConfig
from server.voice.stt import _norm


def words(text: str | None) -> int:
    return len(_norm(text or '').split())


def duration_s(path: Path) -> float | None:
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def from_wer() -> list[tuple[str, float]]:
    out = []
    for f in sorted((MAIN_ROOT / 'data/wer').glob('*.json')):
        d = json.loads(f.read_text())
        for r in d.get('rows', []):
            if r.get('skipped') or r.get('rejected') or not r.get('audio_ms'):
                continue
            out.append((f'wer:{d.get("speaker")}', words(r.get('hypothesis')) / (r['audio_ms'] / 1000)))
    return out


def from_bench() -> list[tuple[str, float]]:
    out, seen = [], set()
    for f in sorted((MAIN_ROOT / 'bench/results').glob('*.json')):
        try:
            d = json.loads(f.read_text())
        except (ValueError, UnicodeDecodeError):
            continue
        rows = (d.get('results') or []) + (d.get('prelude_results') or []) if isinstance(d, dict) else []
        for r in rows:
            if not isinstance(r, dict) or not r.get('stt') or not r.get('audio_ms') or r.get('dropped'):
                continue
            key = (r.get('stt'), r.get('audio_ms'))
            if key in seen:                       # cùng câu hỏi fixture lặp ở nhiều lần chạy: đếm một lần
                continue
            seen.add(key)
            out.append(('bench:stt/fixture', words(r['stt']) / (r['audio_ms'] / 1000)))
    return out


def from_fixtures() -> list[tuple[str, float]]:
    out = []
    root = REPO_ROOT / 'tests/fixtures/tts'
    for name in ('g2', 'g2-vieneu'):
        tsv = root / name / 'texts.tsv'
        if not tsv.exists():
            continue
        for row in csv.DictReader(open(tsv, encoding='utf-8'), delimiter='\t'):
            p = root / name / f'{row["id"]}.mp3'
            dur = duration_s(p) if p.exists() else None
            if dur:
                out.append((f'fixture:{name}', words(row['reference']) / dur))
    man = root / 'g2-questions/manifest.json'
    if man.exists():
        for it in json.loads(man.read_text())['items']:
            if it.get('audio_s'):
                out.append(('fixture:g2-questions', words(it['text']) / it['audio_s']))
    return out


def pct(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, round(q * (len(xs) - 1)))]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--threshold', type=float, default=SttConfig().max_words_per_s)
    a = ap.parse_args(argv)
    rows = from_wer() + from_bench() + from_fixtures()
    groups: dict[str, list[float]] = {}
    for src, v in rows:
        groups.setdefault(src, []).append(v)
    groups['TẤT CẢ'] = [v for _, v in rows]
    report = {src: {'n': len(v), 'p50': round(pct(v, .5), 2), 'p90': round(pct(v, .9), 2),
                    'p99': round(pct(v, .99), 2), 'max': round(max(v), 2),
                    'over_threshold': sum(x > a.threshold for x in v)} for src, v in groups.items()}
    print(json.dumps({'threshold': a.threshold, 'groups': report}, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
