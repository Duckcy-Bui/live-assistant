"""GĐ3 đo nói chen: in "NÓI CHEN NGAY" trong terminal ở các thời điểm ngẫu nhiên, ghi giờ (ms Unix, cùng đồng hồ
máy chủ) vào file cue để duplex_sweep.py chấm. Người đọc đọc câu hiện ra (lấy từ TSV WER), không đọc mã câu.

Chạy: .venv/bin/python -m server.voice.spike.cue_prompter --out cues.txt [--n 10] [--min-s 4] [--max-s 9]
"""
from __future__ import annotations

import argparse
import random
import time

from server.voice.config import MAIN_ROOT
from server.voice.wer import load_tsv


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--n', type=int, default=10)
    ap.add_argument('--min-s', type=float, default=4.0)
    ap.add_argument('--max-s', type=float, default=9.0)
    ap.add_argument('--tsv', default=str(MAIN_ROOT / 'docs/spec/g2-wer-script.tsv'))
    ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args(argv)
    rnd = random.Random(a.seed)
    items = load_tsv(a.tsv)[:a.n]
    print('Khi trợ lý đang nói, đợi chữ NÓI CHEN NGAY rồi đọc câu bên dưới.')
    with open(a.out, 'a', encoding='utf-8') as f:
        for it in items:
            time.sleep(rnd.uniform(a.min_s, a.max_s))
            t = time.time() * 1000
            f.write(f'{t:.1f}\t{it.id}\n'); f.flush()   # T5.27: kèm mã câu để chấm M3
            print(f'\n>>> NÓI CHEN NGAY [{it.id}]:  {it.reference}', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
