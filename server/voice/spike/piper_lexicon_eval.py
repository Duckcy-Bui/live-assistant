"""T4.35: đo WER hồ sơ NestWidget khi Piper (vais1000) đọc, với các biến thể từ điển phiên âm. Offline, GPU cho Whisper.

Bộ câu: W09–W16 (docs/spec/g2-wer-script.tsv) + câu trả lời mẫu N01, N03, N04 (tests/fixtures/g2/cases.json).
Whisper dùng initial_prompt của hồ sơ nestwidget như khi chạy thật. Piper có yếu tố ngẫu nhiên nên đo lặp --runs lần.

  .venv/bin/python -m server.voice.spike.piper_lexicon_eval --variant base --runs 5
  .venv/bin/python -m server.voice.spike.piper_lexicon_eval --variant v2 --runs 5 --json out.json
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics as st
import tomllib
from collections import Counter

import numpy as np

from server.voice.config import MAIN_ROOT, REPO_ROOT, TtsConfig
from server.voice.stt import Stt
from server.voice.tts import piper_lexicon as L
from server.voice.tts.piper import PiperTts, resample_int16
from server.voice.wer import misheard_terms, score

TERMS = ['NestWidget', 'Brand Context', 'Outfy', 'Shot', 'AI Generation', 'Brief', 'Canvas', 'Clip versions', 'Merge',
         'Enhance', 'Video workflow', 'UGC', 'Shopify', 'shoppable', 'Instagram', 'Assistant', 'Import', 'Reject',
         'Regenerate', 'runtime', 'model', 'Widget']

VARIANTS = {
    'off': None,                       # không từ điển
    'base': {},                        # bảng hiện tại
    'v2': {                            # thử cách viết khác cho các từ còn sai nhiều
        'Brief': 'bờ ríp', 'AI Generation': 'ây ai, gien nơ rây sần', 'Brand Context': 'bờ ren, con tếch',
        'Shot': 'sốt', 'Canvas': 'ken vớt', 'Clip versions': 'cờ líp vơ sừn', 'Merge': 'mớc giơ',
        'Enhance': 'in hen', 'Video workflow': 'vi đi ô, uốc phờ lâu', 'UGC': 'diu, gi, xi',
        'Shopify': 'sóp pờ phai', 'shoppable': 'sóp pờ bồ', 'Instagram': 'in xờ ta grăm', 'Assistant': 'ờ xít xừn',
        'Outfy': 'ao phai',
    },
}


def sentences() -> list[tuple[str, str]]:
    out = [(r['id'], r['reference']) for r in csv.DictReader(open(MAIN_ROOT / 'docs/spec/g2-wer-script.tsv',
                                                                  encoding='utf-8'), delimiter='\t')
           if r['profile'] == 'nestwidget']
    cases = {c['id']: c for c in json.load(open(REPO_ROOT / 'tests/fixtures/g2/cases.json'))['guidance']}
    out += [(f'{i}-answer', cases[i]['expected']) for i in ('N01', 'N03', 'N04')]
    return out


def run(variant: str, runs: int, listener: str = 'profile') -> dict:
    """listener='profile': prompt thật của hồ sơ; 'vocab': prompt gồm đủ TERMS, giả lập người nghe quen tên sản phẩm
    (chỉ để đánh giá độ dễ nghe, không phải cấu hình chạy thật)."""
    prompt = tomllib.load(open(MAIN_ROOT / 'profiles/manifest.toml', 'rb'))['profiles']['nestwidget']['initial_prompt']
    if listener == 'vocab':
        prompt = ', '.join(TERMS) + '.'
    v = VARIANTS[variant]
    if v is not None:
        L.set_lexicon({**L.LEXICON, **v})
    eng = PiperTts(TtsConfig(engine='piper', model='vi_VN-vais1000-medium', piper_lexicon=v is not None))
    stt = Stt()
    pad = np.zeros(8000, np.float32)
    wers, miss = [], Counter()
    for _ in range(runs):
        n = e = 0
        for sid, text in sentences():
            pcm = resample_int16(eng._synth_sync(text), 24000, 16000)
            x = np.frombuffer(pcm, '<i2').astype(np.float32) / 32768
            h = stt.transcribe_sync(np.concatenate([pad, x, pad]), prompt)
            sc = score(text, h.text)
            n, e = n + sc.n, e + sc.errors
            miss.update(misheard_terms(text, h.text, TERMS))
        wers.append(round(e / n, 4))
    L.set_lexicon(L.LEXICON)
    return {'variant': variant, 'listener': listener, 'runs': wers, 'mean': round(st.mean(wers), 4), 'misheard_per_run': {
        k: round(c / runs, 2) for k, c in miss.most_common()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--variant', default='base', choices=VARIANTS)
    ap.add_argument('--runs', type=int, default=5)
    ap.add_argument('--listener', default='profile', choices=['profile', 'vocab'])
    ap.add_argument('--json')
    a = ap.parse_args(argv)
    r = run(a.variant, a.runs, a.listener)
    print(json.dumps(r, ensure_ascii=False))
    if a.json:
        open(a.json, 'w').write(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
