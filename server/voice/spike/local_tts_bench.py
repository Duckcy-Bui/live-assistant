"""T4.37: đo TTS tiếng Việt chạy trong máy (GPU), chạy bằng python của venv riêng từng model (không dùng .venv chung).

Không phụ thuộc server/: chỉ cần numpy, soundfile và gói của model. Mỗi câu trong TSV:
byte đầu (stream đầu tiên nếu model có streaming, không thì = tổng), tổng thời gian, thời lượng audio, RTF.
Ghi WAV (tần số gốc của model) + rows.json để `.venv/bin/python -m server.voice.wer_session --files-dir` nghe lại.
Không gọi API trả tiền; model tải từ Hugging Face lần đầu rồi chạy với HF_HUB_OFFLINE=1.

  ~/.cache/la-voice-ttsr/venv-vieneu/bin/python server/voice/spike/local_tts_bench.py vieneu --voice "Ngọc Huyền" --out DIR
  ~/.cache/la-voice-ttsr/venv-f5/bin/python server/voice/spike/local_tts_bench.py f5 --ref REF.wav --ref-text "…" --out DIR
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import time
from pathlib import Path

import numpy as np
import soundfile as sf

MAIN = Path('/home/duckcy/work/live-assistant')
TSV = MAIN / 'docs/spec/g2-wer-script.tsv'


def gpu_proc_mib() -> int | None:
    import os
    r = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,used_memory', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        p = [x.strip() for x in line.split(',')]
        if p[0] == str(os.getpid()):
            return int(p[1])
    return None


class VieNeu:
    def __init__(self, a):
        from vieneu import Vieneu
        t = time.monotonic()
        self.tts = Vieneu(mode='v3turbo', device=a.device)
        self.load_s = time.monotonic() - t
        self.voice = self.tts.get_preset_voice(a.voice) if a.voice else None
        self.sr = self.tts.sample_rate
        self.voices = [v[0] if isinstance(v, (tuple, list)) else v for v in self.tts.list_preset_voices()]

    def synth(self, text):
        t0 = time.monotonic()
        first = None
        parts = []
        for chunk in self.tts.infer_stream(text, voice=self.voice):
            first = first if first is not None else time.monotonic() - t0
            parts.append(np.asarray(chunk, dtype=np.float32).reshape(-1))
        return np.concatenate(parts), first, time.monotonic() - t0


class F5:
    def __init__(self, a):
        from f5_tts.api import F5TTS
        t = time.monotonic()
        self.tts = F5TTS(model='F5TTS_Base', ckpt_file=a.ckpt, vocab_file=a.vocab, device=a.device)
        self.load_s = time.monotonic() - t
        self.ref, self.ref_text = a.ref, a.ref_text
        self.sr = 24000
        self.voices = []

    def synth(self, text):
        t0 = time.monotonic()
        wav, sr, _ = self.tts.infer(ref_file=self.ref, ref_text=self.ref_text, gen_text=text.lower(),
                                    remove_silence=False, speed=1.0, show_info=lambda *a, **k: None)
        self.sr = sr
        dt = time.monotonic() - t0
        return np.asarray(wav, dtype=np.float32).reshape(-1), dt, dt   # không stream: byte đầu = tổng


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('engine', choices=['vieneu', 'f5'])
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--device', default='cuda')
    ap.add_argument('--voice')
    ap.add_argument('--ref')
    ap.add_argument('--ref-text')
    ap.add_argument('--ckpt')
    ap.add_argument('--vocab')
    ap.add_argument('--only', help='mã câu, ngăn bằng dấu phẩy')
    ap.add_argument('--warmup', default='Xin chào, đây là câu khởi động.')
    a = ap.parse_args()
    items = [(r['id'], r['reference']) for r in csv.DictReader(open(TSV, encoding='utf-8'), delimiter='\t')]
    if a.only:
        keep = set(a.only.split(','))
        items = [x for x in items if x[0] in keep]
    eng = (VieNeu if a.engine == 'vieneu' else F5)(a)
    import torch
    torch.cuda.reset_peak_memory_stats() if torch.cuda.is_available() else None
    eng.synth(a.warmup)
    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for sid, text in items:
        wav, first, total = eng.synth(text)
        sf.write(a.out / f'{sid}.wav', wav, eng.sr)
        dur = len(wav) / eng.sr
        rows.append({'id': sid, 'chars': len(text), 'first_s': round(first, 3), 'total_s': round(total, 3),
                     'audio_s': round(dur, 2), 'rtf': round(total / dur, 3) if dur else None})
        print(json.dumps(rows[-1]), flush=True)
    peak = torch.cuda.max_memory_allocated() / 2**20 if torch.cuda.is_available() else None
    summary = {'engine': a.engine, 'voice': a.voice, 'load_s': round(eng.load_s, 1), 'sample_rate': eng.sr,
               'torch_peak_alloc_mib': round(peak) if peak else None, 'nvidia_smi_proc_mib': gpu_proc_mib(),
               'first_s_p50': float(np.median([r['first_s'] for r in rows])),
               'first_s_max': max(r['first_s'] for r in rows),
               'rtf_p50': float(np.median([r['rtf'] for r in rows])), 'voices': eng.voices}
    print(json.dumps({k: v for k, v in summary.items() if k != 'voices'}, ensure_ascii=False))
    (a.out / 'rows.json').write_text(json.dumps({'summary': summary, 'rows': rows}, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
