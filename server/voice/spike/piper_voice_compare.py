"""T4.23: so các giọng Piper vi_VN bằng cách cho Whisper nghe lại bộ 30 câu WER (docs/spec/g2-wer-script.tsv).

Bước 1 (CPU, miễn phí): Piper đọc 30 câu cho mỗi giọng, lưu <out>/<giọng>/<id>.wav.
Bước 2 (GPU): chạy chế độ WER cục bộ trên từng thư mục (--speaker tts), so WER tổng và theo hồ sơ.
Không gọi API ngoài.

  .venv/bin/python -m server.voice.spike.piper_voice_compare synth --out DIR
  .venv/bin/python -m server.voice.spike.piper_voice_compare wer --out DIR --json kết_quả.json
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from server.voice.config import MAIN_ROOT
from server.voice.wer import load_tsv

VOICES = ('vi_VN-vais1000-medium', 'vi_VN-25hours_single-low', 'vi_VN-vivos-x_low')
PIPER_DIR = Path(os.path.expanduser('~/.cache/piper'))
TSV = MAIN_ROOT / 'docs/spec/g2-wer-script.tsv'


def synth(out: Path) -> dict:
    from piper import PiperVoice
    items = load_tsv(TSV)
    rep = {}
    for v in VOICES:
        d = out / v
        d.mkdir(parents=True, exist_ok=True)
        voice = PiperVoice.load(str(PIPER_DIR / f'{v}.onnx'))
        t0 = time.monotonic()
        dur = 0.0
        for it in items:
            pcm, rate = [], None
            for ch in voice.synthesize(it.reference):
                pcm.append(np.frombuffer(ch.audio_int16_bytes, '<i2'))
                rate = ch.sample_rate
            x = np.concatenate(pcm)
            sf.write(d / f'{it.id}.wav', x, rate)
            dur += len(x) / rate
        rep[v] = {'files': len(items), 'audio_s': round(dur, 1), 'synth_s': round(time.monotonic() - t0, 1)}
        print(v, rep[v], flush=True)
    return rep


def wer(out: Path, json_out: Path | None) -> dict:
    from server.voice.wer_session import main as wer_main
    res = {}
    for v in VOICES:
        o = out / f'{v}.wer.json'
        wer_main(['--speaker', 'tts', '--files-dir', str(out / v), '--out', str(o), '--auto-next-s', '0'])
        s = json.loads(o.read_text())['summary']
        res[v] = {'overall': s['overall'], 'by_profile': {k: x['wer'] for k, x in s['by_profile'].items()},
                  'misheard_terms': s['misheard_terms']}
    if json_out:
        json_out.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    for v, r in res.items():
        print(f"{v:28} WER {r['overall']['wer']:.1%}  theo hồ sơ {r['by_profile']}")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('step', choices=['synth', 'wer'])
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--json', type=Path)
    a = ap.parse_args(argv)
    synth(a.out) if a.step == 'synth' else wer(a.out, a.json)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
